"""Pre-analysis check of a drop photo, in plain language.
Runs on a small grey thumbnail with Pillow only (no numpy), so it takes well under a
second even on a Pi 3B+.  It looks for the things that make the analysis fail:
exposure, contrast, focus, drop size, whether the *surface* is visible under the drop
(the engine needs it to find the baseline), and substrate tilt.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

from PIL import Image, ImageOps

OK, WARN, BAD = "ok", "warn", "bad"


@dataclass
class Item:
    level: str           # ok | warn | bad
    code: str
    text: str


@dataclass
class Report:
    metrics: Dict[str, float] = field(default_factory=dict)
    items: List[Item] = field(default_factory=list)

    @property
    def worst(self) -> str:
        levels = {i.level for i in self.items}
        return BAD if BAD in levels else WARN if WARN in levels else OK

    @property
    def ok_to_analyse(self) -> bool:
        return self.worst != BAD

    def has(self, code: str) -> bool:
        return any(i.code == code for i in self.items)

    def lines(self, only_problems: bool = False) -> List[str]:
        mark = {OK: "✓", WARN: "!", BAD: "✗"}
        return [f"{mark[i.level]} {i.text}" for i in self.items if not only_problems or i.level != OK]


def load_thumb(src: Union[str, Path, Image.Image], width: int = 320) -> Image.Image:
    """Grey thumbnail, EXIF-rotated, loaded with JPEG draft mode for speed."""
    if isinstance(src, Image.Image):
        im = src
    else:
        im = Image.open(src)
        try:
            im.draft("L", (width * 2, width * 2))
        except Exception:  # noqa: BLE001
            pass
    im = ImageOps.exif_transpose(im).convert("L")
    h = max(1, round(im.height * width / im.width))
    return im.resize((width, h), Image.BOX if im.width >= width else Image.BILINEAR)


def _percentile(hist: Sequence[int], p: float) -> int:
    total, acc = sum(hist), 0
    for v, c in enumerate(hist):
        acc += c
        if acc >= p * total:
            return v
    return 255


def _otsu(hist: Sequence[int]) -> int:
    total = sum(hist)
    sum_all = sum(i * c for i, c in enumerate(hist))
    best_t, best_var, w0, s0 = 0, -1.0, 0, 0.0
    for t in range(256):
        w0 += hist[t]
        if w0 == 0:
            continue
        w1 = total - w0
        if w1 == 0:
            break
        s0 += t * hist[t]
        m0, m1 = s0 / w0, (sum_all - s0) / w1
        var = w0 * w1 * (m0 - m1) ** 2
        if var > best_var:
            best_var, best_t = var, t
    return best_t


def _mean(a: Sequence[float]) -> float:
    return sum(a) / len(a) if a else 0.0


def _find_edge(rows: Sequence[float], lo: int, strength: float) -> Optional[int]:
    """Row of the strongest horizontal brightness step (either direction), or None."""
    n, best, best_y = len(rows), 0.0, None
    for y in range(max(lo, 5), n - 5):
        step = abs(_mean(rows[y + 2:y + 6]) - _mean(rows[y - 5:y - 1]))
        if step > best:
            best, best_y = step, y
    return best_y if best_y is not None and best >= strength else None


def _edge_width(g: Image.Image, y: int, x0: int, x1: int, ref: float) -> Optional[float]:
    """10-90 %-style edge width (px) across the drop's left and right edges on row y."""
    row = list(g.crop((0, y, g.width, y + 1)).getdata())
    widths = []
    for x_edge in (x0, x1):
        a, b = max(1, x_edge - 12), min(len(row) - 2, x_edge + 12)
        seg = row[a:b + 1]
        if len(seg) < 5:
            continue
        grad = max(abs(seg[i + 1] - seg[i - 1]) / 2.0 for i in range(1, len(seg) - 1))
        depth = max(abs(ref - min(seg)), abs(max(seg) - ref))
        if grad > 0 and depth > 20:
            widths.append(depth / grad)
    return _mean(widths) if widths else None


def analyse(src: Union[str, Path, Image.Image], current_shutter_us: Optional[int] = None,
            width: int = 320) -> Report:
    g = load_thumb(src, width)
    W, H = g.size
    rep = Report()
    m = rep.metrics
    add = lambda lvl, code, text: rep.items.append(Item(lvl, code, text))  # noqa: E731

    hist = g.histogram()
    npx = W * H
    p5, p95 = _percentile(hist, 0.01), _percentile(hist, 0.95)   # 1st percentile: a small drop may cover only a few % of the pixels
    rng = p95 - p5
    clipped = sum(hist[250:]) / npx
    m.update(p5=float(p5), p95=float(p95), contrast=float(rng), clipped_fraction=clipped, background=float(p95))

    # ---- exposure / contrast (absolute brightness differs between rigs, so judge range) ----
    if rng < 40:
        add(BAD, "no_contrast", f"Almost no contrast (range {rng}/255). Light the drop from behind with a diffuse panel and "
                                "set a shutter time that is neither black nor all white.")
    elif rng < 70:
        add(WARN, "low_contrast", f"Contrast is low (range {rng}/255). A brighter backlight or longer shutter will help.")
    else:
        add(OK, "contrast", f"Contrast good (range {rng}/255).")
    if clipped > 0.05:
        # Measured on simulated captures: once more than a few % of the picture is pure white, the glow
        # (bloom) eats into the drop edge and the angle can be wrong by tens of degrees or fail outright,
        # while correctly exposed images have ~0 % clipped pixels.
        add(BAD, "saturated", f"Backlight is saturated ({clipped * 100:.0f}% of the picture is pure white). The glow hides "
                              "the drop edge and the angle will be wrong. Lower the Shutter, the LED brightness or the "
                              "Gain (or press Tune) until the background is light grey, not white.")
    elif p95 < 90 and rng >= 40:
        add(WARN, "dark", f"Image is dim (brightest areas {p95}/255). A longer shutter or brighter backlight gives cleaner edges.")
    if current_shutter_us and clipped > 0.05:
        m["suggested_shutter_us"] = float(max(100, round(current_shutter_us * 0.4)))
    elif current_shutter_us and (p95 < 150 or p95 >= 252):
        m["suggested_shutter_us"] = float(max(100, min(200000, round(current_shutter_us * 235.0 / max(p95, 30)))))
    if rng < 25:
        return rep

    # ---- surface (substrate) edge: a long horizontal edge on BOTH sides of the picture ----
    def strip_rows(a: float, b: float) -> List[float]:
        return list(g.crop((int(W * a), 0, int(W * b), H)).resize((1, H), Image.BOX).getdata())

    def steps(rows: Sequence[float]) -> List[float]:
        return [abs(_mean(rows[y + 2:y + 7]) - _mean(rows[y - 6:y - 1])) if 6 <= y < H - 7 else 0.0 for y in range(H)]

    left, right = strip_rows(0.03, 0.22), strip_rows(0.78, 0.97)
    sl, sr = steps(left), steps(right)
    lo = int(H * 0.08)
    window = max(3, int(0.08 * H))
    best, y_c = 0.0, None
    for y in range(lo, H - 7):
        v = min(max(sl[max(0, y - window):y + window + 1]), max(sr[max(0, y - window):y + window + 1]))
        if v > best:
            best, y_c = v, y
    sub_y, tilt = None, None
    if y_c is not None and best >= 0.20 * rng:
        yl = max(range(max(lo, y_c - window), min(H - 7, y_c + window + 1)), key=lambda y: sl[y])
        yr = max(range(max(lo, y_c - window), min(H - 7, y_c + window + 1)), key=lambda y: sr[y])
        sub_y = y_c
        tilt = math.degrees(math.atan2(yr - yl, 0.56 * W))
        m["tilt_deg"] = tilt

    # ---- the drop: whatever differs from each row's median (removes bands and gradients) ----
    med = bytes(int(sorted(g.crop((0, y, W, y + 1)).getdata())[W // 2]) for y in range(H))
    bgimg = Image.frombytes("L", (1, H), med).resize((W, H))
    from PIL import ImageChops
    resid = ImageChops.difference(g, bgimg)
    thr_r = max(18, int(0.30 * rng))
    mask = resid.point(lambda v: 255 if v > thr_r else 0)
    cols = [c * H / 255.0 for c in mask.resize((W, 1), Image.BOX).getdata()]
    need = max(2.0, 0.012 * H)
    best_run, run_start, best_sum, cur_sum = None, None, 0.0, 0.0
    for x, c in enumerate(cols + [0.0]):
        if c >= need:
            if run_start is None:
                run_start, cur_sum = x, 0.0
            cur_sum += c
        elif run_start is not None:
            if cur_sum > best_sum:
                best_sum, best_run = cur_sum, (run_start, x - 1)
            run_start = None
    drop_found = best_run is not None and best_sum > 0.003 * W * H
    if drop_found:
        x0, x1 = best_run
        bb = mask.crop((x0, 0, x1 + 1, H)).getbbox()
        y0, y1 = (bb[1], bb[3] - 1) if bb else (0, H - 1)
        dw = (x1 - x0 + 1) / W
        m.update(drop_width_fraction=dw, drop_left=float(x0), drop_right=float(x1), drop_top=float(y0), drop_bottom=float(y1))
        if x0 <= 1 or x1 >= W - 2:
            add(BAD, "drop_cut", "The drop touches the side of the picture. Move the camera back or centre the drop.")
        elif dw < 0.07:
            add(WARN, "drop_small", f"Drop is small in the frame ({dw * 100:.0f}% of the width). Move closer; aim for 20-50%.")
        elif dw > 0.65:
            add(WARN, "drop_large", f"Drop fills {dw * 100:.0f}% of the width. Leave some margin (aim for 20-50%).")
        else:
            add(OK, "drop_size", f"Drop size good ({dw * 100:.0f}% of the width).")
    else:
        add(BAD, "no_drop", "No drop found. Put the drop in front of the backlight, in the middle of the picture.")

    # ---- surface verdict ---------------------------------------------------
    if sub_y is None:
        add(BAD, "no_substrate",
            "Surface not visible. The angle is measured against the surface line, so the camera must look along the "
            "surface and show it as a band or sharp edge beside the drop, with the drop touching it.")
    else:
        add(OK, "substrate", "Surface edge found.")

    # ---- focus (from the drop's edge) --------------------------------------
    if drop_found:
        ymid = max(0, min(H - 1, (y0 + y1) // 2))
        ew = _edge_width(g, ymid, x0, x1, float(med[ymid]))
        if ew is not None:
            m["edge_width_px"] = ew
            if ew > 5.5:
                add(BAD, "blurry", "Drop edge is blurry. Refocus on the drop (use the live view) and keep the camera still.")
            elif ew > 3.2:
                add(WARN, "soft", "Drop edge is slightly soft. Fine-tune the focus in the live view.")
            else:
                add(OK, "focus", "Focus good.")
    return rep


def focus_index(src: Union[str, Path, Image.Image], width: int = 640) -> float:
    """Focus-assist number: strength of the sharpest edges relative to the picture's contrast.

    Higher = sharper. Only meaningful for comparing frames of the SAME scene while turning the lens ring
    (the absolute value depends on the scene). Works on a downscaled grey copy using Pillow only.
    """
    from PIL import ImageFilter
    g = load_thumb(src, width)
    hist = g.histogram()
    contrast = max(20.0, _percentile(hist, 0.99) - _percentile(hist, 0.01))
    e = g.filter(ImageFilter.FIND_EDGES)
    eh = e.histogram()
    n = sum(eh)
    acc, thr = 0, 0
    for v, c in enumerate(eh):
        acc += c
        if acc >= 0.997 * n:
            thr = v
            break
    return 100.0 * thr / contrast


def live_summary(rep: Report, focus: Optional[float] = None, best: Optional[float] = None) -> str:
    """One short line for the status bar while the live view is running."""
    m = rep.metrics
    parts = [f"bg {int(m.get('background', 0))}"]
    bg = m.get("background", 0)
    if rep.has("saturated") or bg >= 235:
        parts.append("TOO BRIGHT: lower Gain/Shutter or press Tune")
    elif bg < 40:
        parts.append("too dark: raise Shutter or press Tune")
    if "edge_width_px" in m:
        r = m["edge_width_px"]
        word = "good" if r <= 3.2 else "soft" if r <= 5.5 else "BLURRY"
        parts.append(f"focus {word}" + (f" {focus:.0f} (best {best:.0f})" if focus is not None and best is not None else ""))
    parts.append("surface " + ("ok" if not rep.has("no_substrate") and not rep.has("no_drop") else "NOT VISIBLE"))
    return "Live: " + ", ".join(parts)


def score_for_tuning(rep: Report) -> float:
    """Higher is better: widest brightness range without saturating the background."""
    m = rep.metrics
    if rep.has("no_contrast"):
        return -1e6 + m.get("contrast", 0)
    p95, rng = m.get("p95", 0.0), m.get("contrast", 0.0)
    s = rng / 255.0
    clip = m.get("clipped_fraction", 0.0)
    if clip > 0.01:
        # A saturated back-light blooms into the drop edge and hides it, even when the white
        # patch is only part of the frame, so any real clipping is penalised hard.
        s -= 0.5 + 4.0 * clip
    if p95 < 150:
        s -= 0.5 * (150 - p95) / 150
    if "edge_width_px" in m:
        s -= 0.1 * m["edge_width_px"]
    return s


def choose_shutter(results: Sequence[Tuple[int, Report]]) -> Optional[Tuple[int, Report]]:
    """From (shutter_us, report) pairs return the best pair, or None if all are unusable."""
    usable = [(us, r) for us, r in results if score_for_tuning(r) > -1e5]
    return max(usable, key=lambda t: score_for_tuning(t[1])) if usable else None

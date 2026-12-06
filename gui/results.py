"""Formatting of engine results for display (no Tk imports)."""
from __future__ import annotations

from typing import Dict, List, Optional


def num(r: Dict, key: str) -> Optional[float]:
    v = r.get(key)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def fmt(v: Optional[float], digits: int = 1, unit: str = "") -> str:
    return "—" if v is None else f"{v:.{digits}f}{unit}"


def headline(r: Dict) -> str:
    a = num(r, "angle_numeric")
    u = num(r, "uncertainty_numeric")
    if a is None:
        return "No angle could be measured"
    return f"{a:.1f}° ± {u:.1f}°" if u is not None else f"{a:.1f}°"


def hysteresis(r: Dict) -> Optional[float]:
    l, rr = num(r, "angle_left"), num(r, "angle_right")
    return abs(l - rr) if l is not None and rr is not None else None


def warnings_for(r: Dict) -> List[str]:
    """Plain-language cautions the operator should see next to the number."""
    out: List[str] = []
    flags = r.get("quality_flags") or []
    out += [str(f) for f in flags]
    h = hysteresis(r)
    if h is not None and h > 8:
        out.append(f"Left and right angles differ by {h:.1f}° — check the drop is "
                   "level and the region box contains only the drop.")
    tilt = num(r, "baseline_tilt")
    if tilt is not None and abs(tilt) > 2.0:
        out.append(f"Surface tilt is {tilt:+.1f}\u00b0 - level the stage or camera if you can.")
    if r.get("scale_is_calibrated") is False:
        out.append("Pixel size is not calibrated (assumed 10 µm/px): angles are "
                   "unaffected, but radius and Bond number are only indicative.")
    return out


def detail_lines(r: Dict) -> List[str]:
    rows = [
        ("Contact angle", headline(r)),
        ("Left / right", f"{fmt(num(r,'angle_left'))}° / {fmt(num(r,'angle_right'))}°"),
        ("Left–right difference", fmt(hysteresis(r), 1, "°")),
        ("Circle fit", fmt(num(r, "theta_circle"), 1, "°")),
        ("Ellipse fit", fmt(num(r, "theta_ellipse"), 1, "°")),
        ("Polynomial/tangent", fmt(num(r, "theta_poly"), 1, "°")),
        ("Young–Laplace", fmt(num(r, "theta_young_laplace"), 1, "°")),
        ("Surface type", str(r.get("surface_type", "—"))),
        ("Drop radius", fmt(num(r, "drop_radius_mm"), 3, " mm")),
        ("Bond number (physical)", fmt(num(r, "bond_number_physical"), 4)),
        ("Pixel size", fmt(num(r, "pixel_size_um"), 2, " µm")),
        ("Calibration profile", str(r.get("angle_calibration_source", "—"))),
        ("Analysis time", fmt(num(r, "elapsed_seconds"), 1, " s")),
    ]
    w = max(len(k) for k, _ in rows)
    return [f"{k.ljust(w)}  {v}" for k, v in rows]


def compact_lines(r: Dict) -> List[str]:
    """Five short lines that fit the 800x480 result strip."""
    h = hysteresis(r)
    return [
        f"Left / right  {fmt(num(r,'angle_left'))}° / {fmt(num(r,'angle_right'))}°   (Δ {fmt(h)}°)",
        f"Circle {fmt(num(r,'theta_circle'))}°    Ellipse {fmt(num(r,'theta_ellipse'))}°",
        f"Poly   {fmt(num(r,'theta_poly'))}°    Y-L     {fmt(num(r,'theta_young_laplace'))}°",
        f"{r.get('surface_type', '—')}   R {fmt(num(r,'drop_radius_mm'), 2)} mm",
        f"Time {fmt(num(r,'elapsed_seconds'))} s   Scale {'calibrated' if r.get('scale_is_calibrated') else 'not calibrated'}",
    ]


def caution_line(r: Dict, max_len: int = 92) -> str:
    w = warnings_for(r)
    if not w:
        return ""
    s = w[0] + (f"  (+{len(w) - 1} more)" if len(w) > 1 else "")
    return s if len(s) <= max_len else s[: max_len - 1] + "…"

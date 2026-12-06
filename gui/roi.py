"""Pure coordinate maths for the drop-region selector (no Tk imports)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class Viewport:
    """Maps between image pixels and canvas pixels for a fitted, centred image."""
    img_w: int
    img_h: int
    canvas_w: int
    canvas_h: int

    @property
    def scale(self) -> float:
        if self.img_w <= 0 or self.img_h <= 0:
            return 1.0
        return min(self.canvas_w / self.img_w, self.canvas_h / self.img_h)

    @property
    def offset(self) -> Tuple[float, float]:
        s = self.scale
        return ((self.canvas_w - self.img_w * s) / 2.0,
                (self.canvas_h - self.img_h * s) / 2.0)

    def to_image(self, cx: float, cy: float) -> Tuple[float, float]:
        ox, oy = self.offset
        s = self.scale
        return ((cx - ox) / s, (cy - oy) / s)

    def to_canvas(self, ix: float, iy: float) -> Tuple[float, float]:
        ox, oy = self.offset
        s = self.scale
        return (ix * s + ox, iy * s + oy)

    def canvas_box_to_roi(self, x0: float, y0: float, x1: float, y1: float,
                          min_size: int = 20) -> Optional[Tuple[int, int, int, int]]:
        """Canvas drag rectangle -> clamped (L,T,R,B) image box, or None if tiny."""
        ax, ay = self.to_image(min(x0, x1), min(y0, y1))
        bx, by = self.to_image(max(x0, x1), max(y0, y1))
        l = int(max(0, min(self.img_w, round(ax))))
        t = int(max(0, min(self.img_h, round(ay))))
        r = int(max(0, min(self.img_w, round(bx))))
        b = int(max(0, min(self.img_h, round(by))))
        if r - l < min_size or b - t < min_size:
            return None
        return (l, t, r, b)

    def roi_to_canvas_box(self, roi: Tuple[int, int, int, int]):
        l, t, r, b = roi
        x0, y0 = self.to_canvas(l, t)
        x1, y1 = self.to_canvas(r, b)
        return (x0, y0, x1, y1)

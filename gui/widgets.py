"""Touch-friendly value selectors (no typing needed).

``StepModel`` is the pure logic (testable without a display); ``Stepper`` is the
Tk widget: big [-] / [+] buttons with press-and-hold repeat, plus mouse wheel.
"""
from __future__ import annotations

from typing import Any, Callable, List, Optional, Sequence


class StepModel:
    def __init__(self, values: Sequence[Any], labels: Optional[Sequence[str]] = None, index: int = 0):
        if not values:
            raise ValueError("values must not be empty")
        self.values: List[Any] = list(values)
        self.labels: List[str] = list(labels) if labels else [str(v) for v in values]
        if len(self.labels) != len(self.values):
            raise ValueError("labels and values differ in length")
        self.index = max(0, min(len(self.values) - 1, index))

    @property
    def value(self) -> Any:
        return self.values[self.index]

    @property
    def label(self) -> str:
        return self.labels[self.index]

    def step(self, n: int) -> bool:
        """Move by n entries (clamped). Returns True if the selection changed."""
        new = max(0, min(len(self.values) - 1, self.index + n))
        changed = new != self.index
        self.index = new
        return changed

    def set_nearest(self, v: Any) -> None:
        numeric = [x for x in self.values if isinstance(x, (int, float))]
        if v in self.values or not numeric or not isinstance(v, (int, float)):
            if v in self.values:
                self.index = self.values.index(v)
            return
        best = min(numeric, key=lambda x: abs(x - v))
        self.index = self.values.index(best)


try:  # Tk is only needed for the widget class
    import tkinter as tk
    from tkinter import ttk
except Exception:  # pragma: no cover - headless unit tests without tkinter
    tk = ttk = None  # type: ignore


if tk is not None:

    class Stepper(ttk.Frame):
        """[-]  value  [+]  - hold a button to repeat (faster the longer you hold)."""

        def __init__(self, master, values, labels=None, index=0,
                     command: Optional[Callable[[Any], None]] = None, width: int = 9):
            super().__init__(master)
            self.model = StepModel(values, labels, index)
            self.command = command
            self._job = None
            self._ticks = 0
            self.minus = tk.Button(self, text="−", width=3, font=("TkDefaultFont", 12, "bold"),
                                   padx=2, pady=5, relief="raised")
            self.plus = tk.Button(self, text="+", width=3, font=("TkDefaultFont", 12, "bold"),
                                  padx=2, pady=5, relief="raised")
            self.var = tk.StringVar(value=self.model.label)
            self.display = tk.Label(self, textvariable=self.var, width=width, relief="sunken",
                                    bg="white", anchor="center")
            self.minus.pack(side="left")
            self.display.pack(side="left", fill="x", expand=True, padx=2, ipady=3)
            self.plus.pack(side="left")
            for btn, d in ((self.minus, -1), (self.plus, 1)):
                btn.bind("<ButtonPress-1>", lambda e, d=d: self._press(d))
                btn.bind("<ButtonRelease-1>", lambda e: self._release())
            for w in (self, self.display, self.minus, self.plus):
                w.bind("<MouseWheel>", self._wheel)
                w.bind("<Button-4>", lambda e: self._bump(1))
                w.bind("<Button-5>", lambda e: self._bump(-1))

        # public API
        def get(self) -> Any:
            return self.model.value

        def set(self, v: Any) -> None:
            self.model.set_nearest(v)
            self.var.set(self.model.label)

        # internals
        def _bump(self, n: int) -> None:
            if self.model.step(n):
                self.var.set(self.model.label)
                if self.command:
                    self.command(self.model.value)

        def _wheel(self, e) -> None:
            self._bump(1 if e.delta > 0 else -1)

        def _press(self, d: int) -> None:
            self._ticks = 0
            self._repeat(d)

        def _repeat(self, d: int) -> None:
            self._bump(d * (1 if self._ticks < 6 else 3 if self._ticks < 20 else 8))
            delay = 450 if self._ticks == 0 else 110
            self._ticks += 1
            self._job = self.after(delay, lambda: self._repeat(d))

        def _release(self) -> None:
            if self._job is not None:
                self.after_cancel(self._job)
                self._job = None


# --- choices offered by the window ----------------------------------------
SHUTTER_US = [None, 500, 1000, 2000, 3000, 4000, 6000, 8000, 12000, 16000, 24000, 33000, 50000, 66000]
SHUTTER_LABELS = ["Auto"] + [f"{v} µs" for v in SHUTTER_US[1:]]

# None = uncalibrated (engine assumes 10 um/px)
SCALE_UM = [None] + [round(1.0 + 0.5 * i, 1) for i in range(0, 19)] \
    + list(range(11, 31)) + list(range(32, 101, 2))
SCALE_LABELS = ["Off (10)"] + [f"{v:g} µm/px" for v in SCALE_UM[1:]]

MAX_WIDTHS = [800, 1000, 1200, 1600, 0]
MAX_WIDTH_LABELS = ["800 px", "1000 px", "1200 px", "1600 px", "Full size"]

RESOLUTIONS = ["1280x720", "1920x1080", "1640x1232", "2592x1944", "3280x2464", "4056x3040"]
RESOLUTION_LABELS = ["1280×720  16:9", "1920×1080  16:9", "1640×1232  4:3",
                     "2592×1944  4:3", "3280×2464  4:3", "4056×3040  4:3"]

"""Touch-only file/folder picker (no keyboard, no tiny scrollbars).

Big rows, [Page up]/[Page down] buttons, shortcuts for Home and USB sticks.
``list_dir`` / ``page_slice`` / ``usb_roots`` are pure functions (unit tested).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Tuple

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def list_dir(path: Path, exts=IMAGE_EXTS) -> Tuple[List[Path], List[Path]]:
    """(sub-folders, image files) of ``path``, hidden entries skipped, sorted by name."""
    dirs: List[Path] = []
    files: List[Path] = []
    try:
        for p in path.iterdir():
            if p.name.startswith("."):
                continue
            try:
                if p.is_dir():
                    dirs.append(p)
                elif p.suffix.lower() in exts:
                    files.append(p)
            except OSError:
                continue
    except OSError:
        pass
    key = lambda p: p.name.lower()  # noqa: E731
    return sorted(dirs, key=key), sorted(files, key=key)


def page_slice(total: int, page: int, per_page: int) -> Tuple[int, int, int]:
    """Clamp ``page`` and return (page, start, end) for a list of ``total`` rows."""
    pages = max(1, -(-total // max(1, per_page)))
    page = max(0, min(pages - 1, page))
    return page, page * per_page, min(total, (page + 1) * per_page)


def usb_roots(user: Optional[str] = None, bases: Sequence[str] = ("/media", "/run/media")) -> List[Path]:
    """Mounted removable drives (Raspberry Pi OS mounts them under /media/<user>/<label>)."""
    user = user or os.environ.get("USER") or os.environ.get("LOGNAME") or ""
    out: List[Path] = []
    for base in bases:
        user_dir = Path(base) / user if user else None
        root = user_dir if user_dir is not None and user_dir.is_dir() else Path(base)
        try:
            if root.is_dir():
                out += [p for p in sorted(root.iterdir()) if p.is_dir() and not p.name.startswith(".")]
        except OSError:
            continue
        if out:
            break
    return out


try:
    import tkinter as tk
    from tkinter import ttk
except Exception:  # pragma: no cover
    tk = ttk = None  # type: ignore


if tk is not None:

    class PickerDialog(tk.Toplevel):
        """Modal picker. ``mode`` is 'file' (tap an image, then Open) or 'folder' (Use this folder)."""

        ROW_H = 32

        def __init__(self, master, mode: str = "file", start: Optional[Path] = None, title: str = "Select"):
            super().__init__(master)
            self.mode = mode
            self.result: Optional[Path] = None
            self.cwd = Path(start or Path.home())
            if not self.cwd.is_dir():
                self.cwd = Path.home()
            self.page = 0
            self.selected: Optional[Path] = None
            self.rows: List[Path] = []
            self.title(title)
            self.transient(master)
            sw, sh = master.winfo_screenwidth(), master.winfo_screenheight()
            w, h = min(800, sw), min(480, sh)
            self.geometry(f"{w}x{h}+0+0")
            self.resizable(False, False)
            if master.attributes("-fullscreen"):
                self.attributes("-fullscreen", True)

            top = ttk.Frame(self)
            top.pack(fill="x", padx=4, pady=3)
            for text, cmd in (("↑ Up", self._up), ("Home", lambda: self._go(Path.home())), ("USB", self._usb)):
                ttk.Button(top, text=text, style="Pick.TButton", command=cmd).pack(side="left", padx=(0, 4))
            self.path_var = tk.StringVar()
            ttk.Label(top, textvariable=self.path_var, anchor="w").pack(side="left", fill="x", expand=True)

            bottom = ttk.Frame(self)
            bottom.pack(side="bottom", fill="x", padx=4, pady=3)
            ttk.Button(bottom, text="Cancel", style="Pick.TButton", command=self.destroy).pack(side="left")
            self.ok_btn = ttk.Button(bottom, text="Open", style="Pick.TButton", command=self._ok)
            self.ok_btn.pack(side="right")
            self.info = tk.StringVar()
            ttk.Label(bottom, textvariable=self.info, anchor="center").pack(side="left", fill="x", expand=True)

            body = ttk.Frame(self)
            body.pack(fill="both", expand=True, padx=4)
            side = ttk.Frame(body)
            side.pack(side="right", fill="y", padx=(4, 0))
            ttk.Button(side, text="▲\nPage\nup", style="Pick.TButton", width=6,
                       command=lambda: self._turn(-1)).pack(fill="both", expand=True, pady=(0, 4))
            ttk.Button(side, text="▼\nPage\ndown", style="Pick.TButton", width=6,
                       command=lambda: self._turn(1)).pack(fill="both", expand=True)
            self.list = tk.Listbox(body, font=("TkDefaultFont", 16), activestyle="none", exportselection=False,
                                   selectbackground="#2a6fb0", selectforeground="white")
            self.list.pack(side="left", fill="both", expand=True)
            self.list.bind("<ButtonRelease-1>", self._tap)
            self.after(50, self._refresh)
            self.grab_set()

        # -- navigation
        def _per_page(self) -> int:
            return max(3, (self.list.winfo_height() or 300) // self.ROW_H)

        def _go(self, p: Path) -> None:
            if p.is_dir():
                self.cwd, self.page, self.selected = p, 0, None
                self._refresh()

        def _up(self) -> None:
            self._go(self.cwd.parent)

        def _usb(self) -> None:
            roots = usb_roots()
            if not roots:
                self.info.set("No USB drive found")
                return
            self._go(roots[0])

        def _turn(self, d: int) -> None:
            self.page += d
            self._refresh()

        # -- content
        def _refresh(self) -> None:
            dirs, files = list_dir(self.cwd)
            self.rows = dirs + ([] if self.mode == "folder" else files)
            pp = self._per_page()
            self.page, a, b = page_slice(len(self.rows), self.page, pp)
            self.list.delete(0, "end")
            for p in self.rows[a:b]:
                self.list.insert("end", ("▸ " + p.name + "/") if p.is_dir() else ("    " + p.name))
            self.shown = self.rows[a:b]
            txt = str(self.cwd)
            self.path_var.set(txt if len(txt) <= 42 else "\u2026" + txt[-41:])
            n_img = len(files)
            if self.mode == "folder":
                self.ok_btn.config(text=f"Use this folder ({n_img} images)")
                self.info.set("")
            else:
                self.ok_btn.config(text="Open")
                self.ok_btn.state(["disabled" if not self.selected else "!disabled"])
                self.info.set(f"{len(self.rows)} items  •  page {self.page + 1}")

        def _tap(self, _e) -> None:
            sel = self.list.curselection()
            if not sel or sel[0] >= len(self.shown):
                return
            p = self.shown[sel[0]]
            if p.is_dir():
                self._go(p)
            else:
                self.selected = p
                self.ok_btn.state(["!disabled"])
                self.info.set(p.name)

        def _ok(self) -> None:
            if self.mode == "folder":
                self.result = self.cwd
            elif self.selected:
                self.result = self.selected
            else:
                return
            self.destroy()

    def pick(master, mode: str, start: Optional[Path] = None, title: str = "Select") -> Optional[Path]:
        d = PickerDialog(master, mode, start, title)
        master.wait_window(d)
        return d.result

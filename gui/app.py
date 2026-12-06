"""Contact Angle Analyzer - Tkinter desktop window for Raspberry Pi.

Designed for the official 800x480 touch screen: everything is visible at once,
nothing scrolls, values are chosen with [-]/[+] steppers (no typing), and the
camera preview is drawn inside the window.
"""
from __future__ import annotations

import io
import queue
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Dict, List, Optional

from PIL import Image, ImageOps, ImageTk

from . import __version__, camera, capture_check as cc, engine_client as ec, results as rs
from .export import export_csv
from .filepicker import pick
from .preview import LivePreview, build_stream_command
from .roi import Viewport
from . import camera_controls as ccs
from .widgets import MAX_WIDTH_LABELS, MAX_WIDTHS, SCALE_LABELS, SCALE_UM, Stepper

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
SESSION_DIR = Path.home() / "contact_angle_sessions"
LEFT_W = 250


class App(tk.Tk):
    def __init__(self, fullscreen: Optional[bool] = None) -> None:
        super().__init__()
        self.title(f"Contact Angle Analyzer {__version__}")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        small = sw <= 820 and sh <= 500
        self._fullscreen = small if fullscreen is None else fullscreen
        if self._fullscreen:
            self.geometry(f"{sw}x{sh}+0+0")
            self.attributes("-fullscreen", True)
        else:
            self.geometry("800x480")
            self.resizable(False, False)
        self.bind("<Escape>", lambda e: self._toggle_fullscreen())

        tkfont.nametofont("TkDefaultFont").configure(size=9)
        tkfont.nametofont("TkTextFont").configure(size=9)
        st = ttk.Style(self)
        st.configure("TLabelframe", padding=3)
        st.configure("TLabelframe.Label", font=("TkDefaultFont", 8, "bold"))
        st.configure("TButton", padding=(4, 8))
        st.configure("Big.TButton", padding=(4, 12), font=("TkDefaultFont", 12, "bold"))
        st.configure("TRadiobutton", padding=(8, 8))
        st.configure("Toolbutton", padding=(8, 8))
        st.configure("Pick.TButton", padding=(10, 10), font=("TkDefaultFont", 11, "bold"))

        self.session = SESSION_DIR / time.strftime("%Y%m%d_%H%M%S")
        self.session.mkdir(parents=True, exist_ok=True)
        self.csv_path = self.session / "results.csv"

        self.files: List[Path] = []
        self.index = -1
        self.pil_image: Optional[Image.Image] = None
        self.ann_image: Optional[Image.Image] = None
        self.live_image: Optional[Image.Image] = None
        self.roi: Optional[tuple] = None
        self.results: Dict[str, Dict] = {}
        self.queue: "queue.Queue" = queue.Queue()
        self.handle: Optional[ec.RunHandle] = None
        self.preview = LivePreview()
        self.backends = camera.available_backends()
        self._photo = None
        self._drag = None

        self._build()
        self._set_view("image")
        self.after(100, self._poll)
        self.after(120, self._poll_preview)
        self.protocol("WM_DELETE_WINDOW", self._close)
        try:
            ec.find_engine()
        except ec.EngineNotFound as e:
            self.status.set(str(e))

    # ------------------------------------------------------------------ layout
    def _build(self) -> None:
        # status bar first so it always keeps its space at the bottom
        bar = ttk.Frame(self)
        bar.pack(side="bottom", fill="x")
        self.status = tk.StringVar(value="Open or capture an image to begin.")
        ttk.Label(bar, textvariable=self.status, relief="sunken", anchor="w").pack(side="left", fill="x", expand=True)
        ttk.Button(bar, text="Exit", width=5, command=self._close).pack(side="right")
        self.progress = ttk.Progressbar(bar, mode="determinate", length=110)
        self.progress.pack(side="right", padx=4)

        left = ttk.Frame(self, width=LEFT_W)
        left.pack(side="left", fill="y", padx=(3, 0), pady=2)
        left.pack_propagate(False)
        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True, padx=3, pady=2)

        # --- Image source
        f = ttk.Frame(left)
        f.pack(fill="x")
        ttk.Button(f, text="Open image", command=self.open_image).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Open folder", command=self.open_folder).pack(side="left", fill="x", expand=True, padx=(3, 0))

        # --- Camera
        ttk.Separator(left).pack(fill="x", pady=3)
        f = ttk.Frame(left)
        f.pack(fill="x")
        short = {"csi": "Pi camera", "fswebcam": "USB cam (fswebcam)", "ffmpeg": "USB cam (ffmpeg)"}
        self.cam = Stepper(f, self.backends or [None], [short.get(b.key, b.label) for b in self.backends] or ["No camera"],
                           width=14)
        self.cam.pack(fill="x")
        self.controls = ccs.load()
        self.res = Stepper(f, [m[1] for m in ccs.OV5647_MODES], [m[0] for m in ccs.OV5647_MODES],
                           index=self.controls.mode_index, width=14, command=lambda v: self._mode_changed())
        self.res.pack(fill="x", pady=3)
        row = ttk.Frame(f)
        row.pack(fill="x")
        self.prev_btn = ttk.Button(row, text="Live preview", command=self.toggle_preview)
        self.prev_btn.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Capture", command=self.capture_image).pack(side="left", fill="x", expand=True, padx=(3, 0))
        self.cam_btn = ttk.Button(f, text="Camera sliders \u25b8", command=self._toggle_cam_panel)
        self.cam_btn.pack(fill="x", pady=(3, 0))

        # --- Analysis settings
        ttk.Separator(left).pack(fill="x", pady=3)
        f = ttk.Frame(left)
        f.pack(fill="x")
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text="Scale", width=7).pack(side="left")
        self.scale = Stepper(row, SCALE_UM, SCALE_LABELS, index=0, width=8)
        self.scale.pack(side="left", fill="x", expand=True)
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(3, 0))
        ttk.Label(row, text="Max size", width=7).pack(side="left")
        self.maxw = Stepper(row, MAX_WIDTHS, MAX_WIDTH_LABELS, index=3, width=8)
        self.maxw.pack(side="left", fill="x", expand=True)
        self.cal_var = tk.BooleanVar(value=True)
        self.cal_btn = tk.Checkbutton(f, variable=self.cal_var, indicatoron=False, selectcolor="#bfe3bf",
                                      pady=5, command=self._cal_text)
        self.cal_btn.pack(fill="x", pady=(3, 0))
        self._cal_text()

        # --- Run
        row = ttk.Frame(left)
        row.pack(fill="x", pady=(4, 0))
        self.run_btn = ttk.Button(row, text="ANALYSE", style="Big.TButton", command=self.analyse_current)
        self.run_btn.pack(side="left", fill="x", expand=True)
        self.batch_btn = ttk.Button(row, text="All", width=4, command=self.analyse_batch)
        self.batch_btn.pack(side="left", fill="y", padx=(3, 0))
        row = ttk.Frame(left)
        row.pack(fill="x", pady=(3, 0))
        ttk.Button(row, text="Cancel", command=self.cancel).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Export CSV", command=self.export_csv).pack(side="left", fill="x", expand=True, padx=(3, 0))

        # --- Right: view switch + image navigation
        top = ttk.Frame(right)
        top.pack(fill="x")
        self.view = tk.StringVar(value="image")
        for text, val in (("Image", "image"), ("Analysed", "analysed"), ("Live", "live")):
            ttk.Radiobutton(top, text=text, value=val, variable=self.view, style="Toolbutton",
                            command=lambda: self._set_view(self.view.get())).pack(side="left")
        ttk.Button(top, text="Check", width=6, command=self.check_current).pack(side="left", padx=(8, 0))
        ttk.Button(top, text="Tune", width=5, command=self.tune_capture).pack(side="left", padx=(3, 0))
        ttk.Button(top, text=">", width=3, command=lambda: self._nav(1)).pack(side="right")
        self.nav_label = ttk.Label(top, text="no image", anchor="center", width=15)
        self.nav_label.pack(side="right")
        ttk.Button(top, text="<", width=3, command=lambda: self._nav(-1)).pack(side="right")

        # --- Right bottom: results strip (fixed height) packed before the canvas
        res = self.res_strip = ttk.Frame(right, height=146)
        res.pack(side="bottom", fill="x", pady=(3, 0))
        res.pack_propagate(False)
        hdr = ttk.Frame(res)
        hdr.pack(side="top", fill="x")
        self.headline = tk.Label(hdr, text="—", font=("TkDefaultFont", 18, "bold"), anchor="w", fg="#0b5394")
        self.headline.pack(side="left", fill="x", expand=True)
        ttk.Button(hdr, text="Clear box", command=self.clear_roi).pack(side="right")
        self.roi_label = ttk.Label(hdr, text="Box: whole image")
        self.roi_label.pack(side="right", padx=6)
        self.caution = tk.Label(res, text="", fg="#b00020", anchor="w", justify="left", wraplength=520,
                                font=("TkDefaultFont", 8))
        self.caution.pack(side="bottom", fill="x")
        self.detail = tk.Label(res, text="", anchor="nw", justify="left", wraplength=520,
                               font=("TkFixedFont", 8))
        self.detail.pack(side="top", fill="both", expand=True)

        self._build_cam_panel(right)

        self.canvas = tk.Canvas(right, bg="#222", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, pady=(3, 0))
        self.canvas.bind("<Configure>", lambda e: self._redraw())
        self.canvas.bind("<ButtonPress-1>", self._drag_start)
        self.canvas.bind("<B1-Motion>", self._drag_move)
        self.canvas.bind("<ButtonRelease-1>", self._drag_end)

    def _cal_text(self) -> None:
        self.cal_btn.config(text="ImageJ calibration: " + ("ON" if self.cal_var.get() else "OFF"))

    def _toggle_fullscreen(self) -> None:
        self._fullscreen = not self._fullscreen
        self.attributes("-fullscreen", self._fullscreen)

    # -------------------------------------------------------------- image list
    def _load_pil(self, path: Path) -> None:
        im = ImageOps.exif_transpose(Image.open(path))  # same orientation the engine uses
        self.pil_image = im.convert("RGB")
        self.roi = None
        self.roi_label.config(text="Box: whole image")
        self.ann_image = None
        r = self.results.get(str(path))
        if r:
            self._show_result(r, switch=False)
        else:
            self._clear_result()
        self._update_nav()
        self.status.set(f"{path.name}  ({im.width}×{im.height})")
        if self.view.get() != "image" and not (self.view.get() == "analysed" and self.ann_image):
            self._set_view("image")
        else:
            self._redraw()

    def _set_files(self, files: List[Path], select: int = 0) -> None:
        self.files = list(files)
        self.index = select
        self._load_pil(self.files[self.index])

    def _append_file(self, p: Path) -> None:
        if p not in self.files:
            self.files.append(p)
        self.index = self.files.index(p)
        self._load_pil(p)

    def _nav(self, d: int) -> None:
        if not self.files:
            return
        self.index = (self.index + d) % len(self.files)
        try:
            self._load_pil(self.files[self.index])
        except Exception as e:  # noqa: BLE001
            self.status.set(f"Cannot open {self.files[self.index].name}: {e}")

    def _update_nav(self) -> None:
        if not self.files:
            self.nav_label.config(text="no image")
            return
        name = self.files[self.index].name
        name = name if len(name) <= 11 else name[:4] + "…" + name[-6:]
        self.nav_label.config(text=f"{name} {self.index + 1}/{len(self.files)}")

    def _last_dir(self) -> Path:
        if self.files:
            return self.files[self.index].parent
        cap = self.session / "captures"
        return cap if cap.is_dir() else Path.home()

    def open_image(self) -> None:
        p = pick(self, "file", self._last_dir(), "Open image")
        if p:
            self._append_file(p)

    def open_folder(self) -> None:
        d = pick(self, "folder", self._last_dir(), "Choose folder of images")
        if not d:
            return
        files = sorted(p for p in Path(d).iterdir() if p.suffix.lower() in IMAGE_EXTS)
        if not files:
            messagebox.showinfo("No images", "No image files found in that folder.")
            return
        self._set_files(files)

    # ------------------------------------------------------------------ camera
    # ---------------------------------------------------------- camera sliders
    def _build_cam_panel(self, right) -> None:
        """Slider panel; replaces the result strip while open (same fixed height)."""
        self.cam_panel = ttk.Frame(right, height=146)
        self.cam_panel.pack_propagate(False)
        self._scales = {}
        self._val_labels = {}
        self._pages = []
        for page in (0, 1):
            g = ttk.Frame(self.cam_panel)
            self._pages.append(g)
            self._fill_slider_grid(g, [sp for sp in ccs.SLIDERS if sp.page == page])
        self._page = 0
        self._pages[0].pack(side="top", fill="both", expand=True)
        self.cam_hint = tk.Label(self.cam_panel, text="Touch a slider to see what it does.", anchor="w",
                                 fg="#444", font=("TkDefaultFont", 8), wraplength=520, justify="left")
        self.cam_hint.pack(side="top", fill="x")
        row = ttk.Frame(self.cam_panel)
        row.pack(side="bottom", fill="x")
        ttk.Button(row, text="Reset sliders", command=self._reset_sliders).pack(side="left")
        self.page_btn = ttk.Button(row, text="Zoom / pan \u25b8", command=self._flip_page)
        self.page_btn.pack(side="left", padx=6)
        ttk.Button(row, text="Close", command=self._toggle_cam_panel).pack(side="right")
        self._restart_job = None

    def _flip_page(self) -> None:
        self._pages[self._page].pack_forget()
        self._page = 1 - self._page
        self._pages[self._page].pack(side="top", fill="both", expand=True, before=self.cam_hint)
        self.page_btn.config(text="Zoom / pan \u25b8" if self._page == 0 else "\u25c2 Exposure")

    def _fill_slider_grid(self, grid, specs) -> None:
        for i, spec in enumerate(specs):
            col, r = divmod(i, 3)
            ttk.Label(grid, text=spec.label, width=9, font=("TkDefaultFont", 8)).grid(
                row=r, column=col * 3, sticky="w", padx=(14 if col else 0, 0))
            var = tk.IntVar(value=ccs.value_to_pos(spec, getattr(self.controls, spec.key)))
            sc = tk.Scale(grid, from_=0, to=ccs.POS_MAX, orient="horizontal", showvalue=False, variable=var,
                          sliderlength=34, width=22, length=110, highlightthickness=0, bd=1,
                          command=lambda v, sp=spec: self._slider_moved(sp, int(float(v))))
            sc.grid(row=r, column=col * 3 + 1, sticky="ew", padx=2, pady=1)
            sc.bind("<ButtonRelease-1>", lambda e: self._slider_released())
            lab = ttk.Label(grid, text="", width=9, anchor="e", font=("TkFixedFont", 8))
            lab.grid(row=r, column=col * 3 + 2, sticky="e")
            self._scales[spec.key], self._val_labels[spec.key] = sc, lab
            self._show_slider_value(spec)
        for c in (1, 4):
            grid.columnconfigure(c, weight=1)

    def _toggle_cam_panel(self) -> None:
        if self.cam_panel.winfo_ismapped():
            self.cam_panel.pack_forget()
            self.res_strip.pack(side="bottom", fill="x", pady=(3, 0), before=self.canvas)
            self.cam_btn.config(text="Camera sliders \u25b8")
        else:
            self.res_strip.pack_forget()
            self.cam_panel.pack(side="bottom", fill="x", pady=(3, 0), before=self.canvas)
            self.cam_btn.config(text="Camera sliders \u25be")

    def _show_slider_value(self, spec) -> None:
        self._val_labels[spec.key].config(text=ccs.format_value(spec, getattr(self.controls, spec.key)))

    def _slider_moved(self, spec, pos: int) -> None:
        setattr(self.controls, spec.key, ccs.pos_to_value(spec, pos))
        self._show_slider_value(spec)
        self.cam_hint.config(text=f"{spec.label}: {spec.hint}")

    def _slider_released(self) -> None:
        ccs.save(self.controls)
        if self.preview.running:            # rpicam-vid cannot change settings while running
            if self._restart_job:
                self.after_cancel(self._restart_job)
            self._restart_job = self.after(600, self._restart_preview)

    def _restart_preview(self) -> None:
        self._restart_job = None
        if self.preview.running:
            self._stop_preview()
            self.after(250, self.toggle_preview)

    def _set_slider(self, key: str, value) -> None:
        spec = ccs.SPEC[key]
        setattr(self.controls, key, value)
        self._scales[key].set(ccs.value_to_pos(spec, value))
        self._show_slider_value(spec)

    def _reset_sliders(self) -> None:
        d = ccs.CameraControls()
        for spec in ccs.SLIDERS:
            self._set_slider(spec.key, getattr(d, spec.key))
        ccs.save(self.controls)
        self._slider_released()

    def _mode_changed(self, *_a) -> None:
        self.controls.mode_index = self.res.model.index
        ccs.save(self.controls)
        self._slider_released()

    def _backend(self) -> Optional[camera.Backend]:
        return self.cam.get()

    def _settings(self) -> camera.CaptureSettings:
        self.controls.mode_index = self.res.model.index
        return self.controls.to_capture_settings()

    def toggle_preview(self) -> None:
        if self.preview.running:
            self._stop_preview()
            return
        b = self._backend()
        cmd = build_stream_command(b, self._settings()) if b else None
        if not cmd:
            messagebox.showinfo("Preview", "No camera tool found for live preview.\n"
                                "Install rpicam-apps (Pi camera) or ffmpeg (USB webcam).")
            return
        try:
            self.preview.start(cmd)
        except OSError as e:
            messagebox.showerror("Preview", str(e)[:200])
            return
        self.live_image = None
        self._live_n = 0
        self._live_rep = None
        self._focus_best = 0.0
        self.prev_btn.config(text="Stop preview")
        self._set_view("live")
        self.status.set("Live preview: adjust focus until it says focus good, then Capture.")

    def _stop_preview(self) -> None:
        self.preview.stop()
        self.prev_btn.config(text="Live preview")

    def _poll_preview(self) -> None:
        if self.preview.running or self.preview.frames:
            data = self.preview.latest()
            if data:
                try:
                    self.live_image = Image.open(io.BytesIO(data)).convert("RGB")
                    self._live_n = getattr(self, "_live_n", 0) + 1
                    if self._live_n % 3 == 1:       # cheap focus number, refreshed often while turning the lens
                        self._focus_now = cc.focus_index(self.live_image)
                        self._focus_best = max(getattr(self, "_focus_best", 0.0), self._focus_now)
                    if self._live_n % 8 == 1:
                        self._live_rep = cc.analyse(self.live_image)
                    if self._live_n % 3 == 1 and getattr(self, "_live_rep", None) is not None:
                        self.status.set(cc.live_summary(self._live_rep, self._focus_now, self._focus_best))
                    if self.view.get() == "live":
                        self._redraw()
                except Exception:  # noqa: BLE001 - a torn frame; skip it
                    pass
        if self.prev_btn["text"] == "Stop preview" and not self.preview.running:
            self.prev_btn.config(text="Live preview")
            self.status.set(self.preview.error or "Preview stopped.")
            if self.view.get() == "live":
                self._redraw()
        self.after(100, self._poll_preview)

    def capture_image(self) -> None:
        b = self._backend()
        if not b:
            messagebox.showwarning("No camera", "No camera tool detected.\nSee docs/INSTALL.md (camera section).")
            return
        self._stop_preview()  # the camera can only be used by one program at a time
        out = camera.next_capture_path(self.session / "captures")
        self.status.set("Capturing…")
        self.update_idletasks()
        settings = self._settings()

        def work():
            try:
                camera.capture(b, out, settings)
                self.queue.put(("captured", out))
            except Exception as e:  # noqa: BLE001
                self.queue.put(("error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    # --------------------------------------------------------------------- ROI
    def _viewport(self) -> Optional[Viewport]:
        if not self.pil_image:
            return None
        return Viewport(self.pil_image.width, self.pil_image.height,
                        max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height()))

    def _drag_start(self, e) -> None:
        if self.view.get() == "image":
            self._drag = [e.x, e.y, e.x, e.y]

    def _drag_move(self, e) -> None:
        if self._drag:
            self._drag[2:] = [e.x, e.y]
            self._redraw()

    def _drag_end(self, e) -> None:
        if not self._drag:
            return
        self._drag[2:] = [e.x, e.y]
        vp = self._viewport()
        box = vp.canvas_box_to_roi(*self._drag) if vp else None
        self._drag = None
        if box:
            self.roi = box
            self.roi_label.config(text="Box: %d,%d–%d,%d" % box)
        self._redraw()

    def clear_roi(self) -> None:
        self.roi = None
        self.roi_label.config(text="Box: whole image")
        self._redraw()

    # ----------------------------------------------------------------- drawing
    def _set_view(self, v: str) -> None:
        self.view.set(v)
        self._redraw()

    def _redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        v = self.view.get()
        img = {"image": self.pil_image, "analysed": self.ann_image, "live": self.live_image}[v]
        if img is None:
            msg = {"image": "Open or capture an image",
                   "analysed": "Run ANALYSE to see the fitted result",
                   "live": self.preview.error or "Press 'Live preview' to start the camera"}[v]
            c.create_text(10, 10, anchor="nw", fill="#bbb", text=msg, width=max(100, c.winfo_width() - 20))
            return
        vp = Viewport(img.width, img.height, max(1, c.winfo_width()), max(1, c.winfo_height()))
        w, h = max(1, int(img.width * vp.scale)), max(1, int(img.height * vp.scale))
        self._photo = ImageTk.PhotoImage(img.resize((w, h), Image.BILINEAR))
        ox, oy = vp.offset
        c.create_image(ox, oy, anchor="nw", image=self._photo)
        if v == "image":
            if self._drag:
                c.create_rectangle(*self._drag, outline="#ffcc00", width=2, dash=(4, 3))
            elif self.roi:
                c.create_rectangle(*vp.roi_to_canvas_box(self.roi), outline="#00e0ff", width=2)

    # ---------------------------------------------------------------- analysis
    def _analysis_options(self) -> ec.AnalysisOptions:
        return ec.AnalysisOptions(out_dir=self.session / "annotated", csv_path=self.csv_path,
                                  use_calibration=self.cal_var.get(),
                                  um_per_px=self.scale.get(), max_width=int(self.maxw.get()))

    def analyse_current(self) -> None:
        if not self.files:
            messagebox.showinfo("No image", "Open or capture an image first.")
            return
        o = self._analysis_options()
        o.roi = self.roi
        self._run([self.files[self.index]], o)

    def analyse_batch(self) -> None:
        if not self.files:
            messagebox.showinfo("No images", "Use Open folder first.")
            return
        self._run(list(self.files), self._analysis_options())  # whole images, no box

    def _run(self, files: List[Path], o: ec.AnalysisOptions) -> None:
        if self.handle:
            return
        self._stop_preview()  # free CPU/camera
        self.run_btn.state(["disabled"])
        self.batch_btn.state(["disabled"])
        self.progress.config(maximum=len(files), value=0)
        self.status.set("Analysing… (Pi 3B+: roughly 15–40 s per image)")
        self.handle = ec.RunHandle()
        h = self.handle

        def work():
            try:
                ec.run_analysis(files, o, handle=h,
                                on_progress=lambda i, n, p: self.queue.put(("progress", i, n, p)),
                                on_result=lambda r: self.queue.put(("result", r)))
                self.queue.put(("done", h.cancelled))
            except Exception as e:  # noqa: BLE001
                self.queue.put(("error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def cancel(self) -> None:
        if self.handle:
            self.handle.cancel()
            self.status.set("Cancelling…")

    def _finish_run(self) -> None:
        self.handle = None
        self.run_btn.state(["!disabled"])
        self.batch_btn.state(["!disabled"])

    def _poll(self) -> None:
        try:
            while True:
                msg = self.queue.get_nowait()
                kind = msg[0]
                if kind == "captured":
                    self._append_file(msg[1])
                    self._set_view("image")
                    self.status.set(f"Captured {msg[1].name}.")
                    self._show_check(msg[1])
                elif kind == "progress":
                    _, i, n, p = msg
                    self.progress.config(value=i - 1)
                    self.status.set(f"Analysing {i}/{n}: {Path(p).name}")
                elif kind == "result":
                    self._add_result(msg[1])
                elif kind == "tune_progress":
                    _, i, n, us, rp = msg
                    self.status.set(f"Tuning {i}/{n}: {us} µs  (range {int(rp.metrics.get('contrast', 0))}, "
                                    f"brightest {int(rp.metrics.get('p95', 0))})")
                elif kind == "tuned":
                    _, us, path, rp = msg
                    self._set_slider("shutter_us", float(us))
                    self._set_slider("gain", 1.0)
                    ccs.save(self.controls)
                    self._finish_tune()
                    self._append_file(path)
                    self._set_view("image")
                    self._show_check(path, rp, prefix=f"Shutter set to {us} µs. ")
                elif kind == "tune_fail":
                    self._finish_tune()
                    self.status.set("Tuning could not find a usable exposure.")
                    if msg[1] is not None:
                        self._show_report(msg[1], "Tuning failed")
                elif kind == "done":
                    self.progress.config(value=self.progress["maximum"])
                    self.status.set("Cancelled." if msg[1] else "Done. Saved in " + str(self.session))
                    self._finish_run()
                elif kind == "error":
                    self._finish_run()
                    self.status.set("Error")
                    messagebox.showerror("Error", msg[1][-350:])
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _add_result(self, r: Dict) -> None:
        src = Path(str(r.get("source_path") or r.get("filename", "")))
        self.results[str(src)] = r
        if src in self.files:
            self.index = self.files.index(src)
            self._update_nav()
        self._show_result(r, switch=True)
        if rs.num(r, "angle_numeric") is None and src.exists():
            self._show_check(src, prefix="No angle found. ")

    # ----------------------------------------------------------------- results
    def _clear_result(self) -> None:
        self.headline.config(text="—")
        self.detail.config(text="")
        self.caution.config(text="")

    def _show_result(self, r: Dict, switch: bool) -> None:
        self.headline.config(text=rs.headline(r))
        self.detail.config(text="\n".join(rs.compact_lines(r)))
        self.caution.config(text=rs.caution_line(r))
        ap = r.get("annotated_path")
        if ap and Path(ap).exists():
            self.ann_image = Image.open(ap).convert("RGB")
            if switch:
                self._set_view("analysed")
            else:
                self._redraw()

    # ------------------------------------------------- photo check and exposure tuning
    def check_current(self) -> None:
        if not self.files:
            messagebox.showinfo("No image", "Open or capture an image first.")
            return
        self._show_check(self.files[self.index])

    def _show_check(self, path: Path, rep: Optional["cc.Report"] = None, prefix: str = "") -> None:
        try:
            rep = rep or cc.analyse(path, self.controls.shutter_us)
        except Exception as e:  # noqa: BLE001
            self.status.set(f"Check failed: {e}")
            return
        self._show_report(rep, "Photo check", prefix)

    def _show_report(self, rep: "cc.Report", title: str, prefix: str = "") -> None:
        problems = [i for i in rep.items if i.level != cc.OK]
        if not problems:
            self.headline.config(text="Photo check: OK", fg="#1b7f3b")
            self.detail.config(text="\n".join(rep.lines()[:5]))
            self.caution.config(text="")
            self.status.set(prefix + "Photo looks good. Press ANALYSE.")
            return
        bad = rep.worst == cc.BAD
        self.headline.config(text="Photo check: fix first" if bad else "Photo check: usable, can improve",
                             fg="#b00020" if bad else "#b36b00")
        self.detail.config(text="\n".join(rep.lines(only_problems=True)))
        sug = rep.metrics.get("suggested_shutter_us")
        self.caution.config(text=f"Try a shutter of about {int(sug)} µs, or press Tune." if sug else "")
        self.status.set(prefix + ("Fix the points above, then capture again." if bad else "You can analyse, but see the notes."))

    def tune_capture(self) -> None:
        b = self._backend()
        if not b or b.key != "csi":
            messagebox.showinfo("Tune", "Auto-tune works with the Pi camera.\nWith a USB webcam, use Live preview and\n"
                                "adjust the webcam's brightness/exposure instead.")
            return
        if self.handle or getattr(self, "_tuning", False):
            return
        self._tuning = True
        self._stop_preview()
        self.status.set("Tuning exposure: keep the drop in view and the light on…")
        final = self._settings()
        out_dir = self.session / "captures"
        out_dir.mkdir(parents=True, exist_ok=True)

        def work():
            import tempfile
            ladder = [300, 600, 1000, 2000, 4000, 8000, 12000, 16000, 24000, 33000, 50000]
            results = []
            try:
                with tempfile.TemporaryDirectory() as td:
                    for i, us in enumerate(ladder, 1):
                        s = camera.CaptureSettings(width=1280, height=720, shutter_us=us, gain=1.0, warmup_ms=400)
                        f = Path(td) / f"t{us}.jpg"
                        camera.capture(b, f, s, timeout=25)
                        rp = cc.analyse(f, us)
                        results.append((us, rp))
                        self.queue.put(("tune_progress", i, len(ladder), us, rp))
                        if rp.metrics.get("clipped_fraction", 0) > 0.05:
                            break  # already saturated; longer shutters only get brighter
                best = cc.choose_shutter(results)
                if best is None:
                    self.queue.put(("tune_fail", results[-1][1] if results else None))
                    return
                us = best[0]
                final.shutter_us, final.gain = us, 1.0
                out = camera.next_capture_path(out_dir, "tuned")
                camera.capture(b, out, final)
                self.queue.put(("tuned", us, out, cc.analyse(out, us)))
            except Exception as e:  # noqa: BLE001
                self.queue.put(("error", str(e)))
                self.queue.put(("tune_fail", None))
        threading.Thread(target=work, daemon=True).start()

    def _finish_tune(self) -> None:
        self._tuning = False

    # -------------------------------------------------------------------- misc
    def export_csv(self) -> None:
        if not self.csv_path.exists():
            messagebox.showinfo("Nothing to export", "Run an analysis first.")
            return
        try:
            dest, where = export_csv(self.csv_path)
        except OSError as e:
            messagebox.showerror("Export failed", str(e)[:200])
            return
        where_txt = "the USB drive" if where == "usb" else "your home folder"
        self.status.set("Exported to " + str(dest))
        messagebox.showinfo("Exported", f"Saved to {where_txt}:\n{dest.name}")

    def _close(self) -> None:
        self.preview.stop()
        if self.handle:
            self.handle.cancel()
        self.destroy()


def main(argv: Optional[List[str]] = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    fs = True if "--fullscreen" in argv else False if "--windowed" in argv else None
    App(fullscreen=fs).mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())

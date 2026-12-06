"""Capture a still image on a Raspberry Pi (CSI camera) or a USB webcam.

Everything that builds a command line is a pure function so it can be unit
tested without hardware.  Real capture needs one of: rpicam-still /
libcamera-still (CSI cameras), fswebcam or ffmpeg (USB/UVC cameras).
"""
from __future__ import annotations

import glob
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class CaptureSettings:
    width: int = 1920
    height: int = 1080
    device: str = "/dev/video0"      # USB cameras
    warmup_ms: int = 2000            # CSI auto-exposure settle time
    shutter_us: Optional[int] = None # fixed exposure (CSI) – best for repeatability
    gain: Optional[float] = None
    lens_position: Optional[float] = None  # CSI autofocus cameras: dioptres (0 = infinity)
    skip_frames: int = 15            # USB: frames to discard while exposure settles
    brightness: float = 0.0          # CSI image controls (rpicam): -1..1, default 0
    contrast: float = 1.0            # default 1
    sharpness: float = 1.0           # default 1, 0 = off
    ev: float = 0.0                  # exposure compensation (auto exposure only)
    roi: Optional[Tuple[float, float, float, float]] = None  # CSI sensor zoom window x,y,w,h (0..1 of the sensor)


@dataclass
class Backend:
    key: str
    label: str
    exe: str


def available_backends() -> List[Backend]:
    found: List[Backend] = []
    for exe in ("rpicam-still", "libcamera-still"):
        if shutil.which(exe):
            found.append(Backend("csi", f"Pi camera ({exe})", exe))
            break
    if shutil.which("fswebcam") and glob.glob("/dev/video*"):
        found.append(Backend("fswebcam", "USB webcam (fswebcam)", "fswebcam"))
    if shutil.which("ffmpeg") and glob.glob("/dev/video*"):
        found.append(Backend("ffmpeg", "USB webcam (ffmpeg)", "ffmpeg"))
    return found


def image_control_args(s: CaptureSettings) -> List[str]:
    """rpicam options for the image controls, only when they differ from the camera defaults."""
    out: List[str] = []
    if abs(s.brightness) > 1e-6:
        out += ["--brightness", f"{s.brightness:g}"]
    if abs(s.contrast - 1.0) > 1e-6:
        out += ["--contrast", f"{s.contrast:g}"]
    if abs(s.sharpness - 1.0) > 1e-6:
        out += ["--sharpness", f"{s.sharpness:g}"]
    if abs(s.ev) > 1e-6:
        out += ["--ev", f"{s.ev:g}"]
    if s.roi is not None:
        # Force the full-resolution sensor mode, otherwise libcamera picks a binned mode for a small
        # output size and the zoom window would be an upsampled crop of fewer real pixels.
        out += ["--mode", "2592:1944", "--roi", ",".join(f"{v:.4f}" for v in s.roi)]
    return out


def build_capture_command(backend: Backend, out_path: Path,
                          s: CaptureSettings) -> List[str]:
    out = str(out_path)
    if backend.key == "csi":
        cmd = [backend.exe, "-n", "-t", str(max(1, s.warmup_ms)),
               "--width", str(s.width), "--height", str(s.height),
               "--quality", "95", "-o", out]
        if s.shutter_us:
            cmd += ["--shutter", str(int(s.shutter_us))]
        if s.gain:
            cmd += ["--gain", str(s.gain)]
        if s.lens_position is not None:
            cmd += ["--autofocus-mode", "manual", "--lens-position", str(s.lens_position)]
        cmd += image_control_args(s)
        return cmd
    if backend.key == "fswebcam":
        return ["fswebcam", "-d", s.device, "-r", f"{s.width}x{s.height}",
                "--no-banner", "-S", str(s.skip_frames), "--jpeg", "95", out]
    if backend.key == "ffmpeg":
        return ["ffmpeg", "-y", "-loglevel", "error", "-f", "v4l2",
                "-video_size", f"{s.width}x{s.height}", "-i", s.device,
                "-vf", f"select=gte(n\\,{s.skip_frames})", "-frames:v", "1",
                "-q:v", "2", out]
    raise ValueError(f"unknown backend {backend.key}")


def next_capture_path(folder: Path, prefix: str = "capture") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}.jpg"


def capture(backend: Backend, out_path: Path, s: CaptureSettings,
            timeout: float = 30.0) -> Path:
    cmd = build_capture_command(backend, out_path, s)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0 or not out_path.exists() or out_path.stat().st_size == 0:
        raise RuntimeError("Camera capture failed:\n" + (p.stderr or p.stdout or "no output")[-600:])
    return out_path

"""Live camera preview drawn *inside* the window.

A camera tool (rpicam-vid / libcamera-vid for the Pi camera, ffmpeg for USB
webcams) streams MJPEG to stdout; we cut the stream into JPEG frames and hand
the newest one to the GUI.  No separate preview window is ever opened.
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import threading
from typing import Callable, Iterator, List, Optional, Tuple

from .camera import Backend, CaptureSettings

SOI = b"\xff\xd8"
EOI = b"\xff\xd9"


def split_mjpeg(chunks: Iterator[bytes]) -> Iterator[bytes]:
    """Yield complete JPEG frames from an iterator of raw byte chunks."""
    buf = bytearray()
    for chunk in chunks:
        buf += chunk
        while True:
            s = buf.find(SOI)
            if s < 0:
                del buf[:-1]  # keep 1 byte: a marker may be split across chunks
                break
            e = buf.find(EOI, s + 2)
            if e < 0:
                if s > 0:
                    del buf[:s]
                break
            yield bytes(buf[s:e + 2])
            del buf[:e + 2]
        if len(buf) > 8_000_000:  # runaway garbage
            buf.clear()


def preview_size(s: CaptureSettings, width: int = 640) -> Tuple[int, int]:
    """Preview resolution with the same aspect ratio as the chosen capture size."""
    h = int(round(width * s.height / max(1, s.width) / 2.0)) * 2
    return width, max(2, h)


def build_stream_command(backend: Backend, s: CaptureSettings, fps: int = 8) -> Optional[List[str]]:
    """Command that streams MJPEG frames to stdout, or None if the tool is missing."""
    override = os.environ.get("CONTACT_ANGLE_PREVIEW_CMD")  # tests / debugging
    if override:
        return shlex.split(override)
    w, h = preview_size(s)
    if backend.key == "csi":
        exe = backend.exe.replace("still", "vid")
        if not shutil.which(exe):
            return None
        cmd = [exe, "-t", "0", "-n", "--codec", "mjpeg", "--width", str(w), "--height", str(h),
               "--framerate", str(fps), "--quality", "60", "-o", "-"]
        if s.shutter_us:
            cmd += ["--shutter", str(int(s.shutter_us))]
        if s.gain:
            cmd += ["--gain", str(s.gain)]
        if s.lens_position is not None:
            cmd += ["--autofocus-mode", "manual", "--lens-position", str(s.lens_position)]
        from .camera import image_control_args
        cmd += image_control_args(s)
        return cmd
    if backend.key in ("fswebcam", "ffmpeg"):
        if not shutil.which("ffmpeg"):
            return None
        return ["ffmpeg", "-loglevel", "error", "-f", "v4l2", "-video_size", f"{w}x{h}",
                "-framerate", str(fps), "-i", s.device, "-f", "mjpeg", "-q:v", "7", "-"]
    return None


class LivePreview:
    """Runs the streaming command in the background; ``latest()`` returns the newest frame."""

    def __init__(self) -> None:
        self.proc: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()
        self._frame: Optional[bytes] = None
        self._thread: Optional[threading.Thread] = None
        self.error: str = ""
        self.frames = 0

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, cmd: List[str]) -> None:
        self.stop()
        self.error, self.frames, self._frame = "", 0, None
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        self._thread = threading.Thread(target=self._pump, args=(self.proc,), daemon=True)
        self._thread.start()

    def _pump(self, proc: subprocess.Popen) -> None:
        def chunks():
            while True:
                data = proc.stdout.read(65536)  # type: ignore[union-attr]
                if not data:
                    return
                yield data
        try:
            for frame in split_mjpeg(chunks()):
                with self._lock:
                    self._frame = frame
                    self.frames += 1
        except Exception as e:  # noqa: BLE001
            self.error = str(e)
        rc = proc.wait()
        if rc not in (0, -15):  # not a normal stop
            try:
                err = proc.stderr.read().decode(errors="replace")[-400:]  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001
                err = ""
            self.error = f"camera stopped (exit {rc}). {err}".strip()

    def latest(self) -> Optional[bytes]:
        with self._lock:
            f, self._frame = self._frame, None
        return f

    def stop(self) -> None:
        p, self.proc = self.proc, None
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None

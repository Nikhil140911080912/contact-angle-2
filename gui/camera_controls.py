"""Camera controls (sliders) for the Raspberry Pi Camera Module Rev 1.3 (OV5647, 5 MP, fixed focus).

Pure logic (no Tk): slider definitions, value<->position mapping, persistence.
The values are turned into rpicam-still / rpicam-vid options by ``camera.build_*_command``.

OV5647 facts used here: still modes 2592x1944 (4:3, full field of view), 1296x972 (2x2 binned,
full field of view), 1920x1080 (16:9, cropped), 640x480 (binned); analogue gain 1-16; the
lens is fixed-focus (focus is set by turning the lens, not by software).
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .camera import CaptureSettings

# Resolutions this sensor can really deliver (label, "WxH")
OV5647_MODES = [
    ("640×480  4:3", "640x480"),
    ("1296×972  4:3", "1296x972"),
    ("1280×720  16:9", "1280x720"),
    ("1920×1080  16:9", "1920x1080"),
    ("2592×1944  4:3", "2592x1944"),
]
SENSOR = (2592, 1944)
DEFAULT_MODE_INDEX = 4  # full sensor: most pixels on the drop

CONFIG_PATH = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "contact_angle" / "camera_settings.json"


@dataclass(frozen=True)
class SliderSpec:
    key: str
    label: str
    lo: float
    hi: float
    default: Optional[float]      # None = "Auto" (slider at the far left)
    step: float
    log: bool = False
    unit: str = ""
    decimals: int = 0
    auto_label: str = "Auto"
    hint: str = ""
    page: int = 0                 # which slider page it lives on (0 = exposure, 1 = zoom)


SLIDERS: List[SliderSpec] = [
    SliderSpec("shutter_us", "Shutter", 200, 66000, None, 1, log=True, unit=" µs",
               hint="Exposure time. Auto = camera decides. Shorter = darker, sharper; longer = brighter."),
    SliderSpec("gain", "Gain", 1.0, 16.0, 1.0, 0.1, log=True, decimals=1,
               hint="Analogue gain (ISO). 1 = cleanest picture. Raise only if the shutter alone is too dark."),
    SliderSpec("brightness", "Brightness", -0.5, 0.5, 0.0, 0.05, decimals=2,
               hint="Adds/subtracts brightness after capture. 0 = none."),
    SliderSpec("contrast", "Contrast", 0.5, 2.0, 1.0, 0.05, decimals=2,
               hint="1 = normal. Higher separates the drop from the background more."),
    SliderSpec("sharpness", "Sharpness", 0.0, 4.0, 1.0, 0.25, decimals=2,
               hint="Edge enhancement in the camera. 0 = off (most faithful edges), 1 = default."),
    SliderSpec("ev", "Exp. comp.", -3.0, 3.0, 0.0, 0.25, decimals=2,
               hint="Only with Auto shutter: positive = brighter, negative = darker."),
    SliderSpec("zoom", "Zoom", 1.0, 8.0, 1.0, 0.1, decimals=1, unit="\u00d7", page=1,
               hint="Magnifies the centre of the sensor (not a crop of the saved picture): 2x uses 2x more pixels across the drop."),
    SliderSpec("pan_x", "Pan X", 0.0, 1.0, 0.5, 0.01, decimals=2, page=1,
               hint="Moves the zoomed window sideways. 0.50 = centre."),
    SliderSpec("pan_y", "Pan Y", 0.0, 1.0, 0.5, 0.01, decimals=2, page=1,
               hint="Moves the zoomed window up/down. 0.50 = centre. Put the drop and the surface line mid-window."),
]
SPEC: Dict[str, SliderSpec] = {s.key: s for s in SLIDERS}
POS_MAX = 1000  # integer slider positions 0..POS_MAX


def value_to_pos(spec: SliderSpec, value: Optional[float]) -> int:
    """Value -> integer slider position. ``None`` (Auto) is position 0 for sliders that have an Auto end."""
    if spec.default is None and value is None:
        return 0
    if value is None:
        value = spec.default if spec.default is not None else spec.lo
    value = max(spec.lo, min(spec.hi, float(value)))
    if spec.log:
        frac = (math.log(value) - math.log(spec.lo)) / (math.log(spec.hi) - math.log(spec.lo))
    else:
        frac = (value - spec.lo) / (spec.hi - spec.lo)
    if spec.default is None:                    # reserve pos 0 for Auto
        return 1 + int(round(frac * (POS_MAX - 1)))
    return int(round(frac * POS_MAX))


def pos_to_value(spec: SliderSpec, pos: int) -> Optional[float]:
    pos = max(0, min(POS_MAX, int(pos)))
    if spec.default is None:
        if pos == 0:
            return None
        frac = (pos - 1) / (POS_MAX - 1)
    else:
        frac = pos / POS_MAX
    if spec.log:
        v = math.exp(math.log(spec.lo) + frac * (math.log(spec.hi) - math.log(spec.lo)))
    else:
        v = spec.lo + frac * (spec.hi - spec.lo)
    v = round(v / spec.step) * spec.step
    v = max(spec.lo, min(spec.hi, v))
    return round(v, spec.decimals) if spec.decimals else float(int(round(v)))


def format_value(spec: SliderSpec, value: Optional[float]) -> str:
    if value is None:
        return spec.auto_label
    return f"{value:.{spec.decimals}f}{spec.unit}"


@dataclass
class CameraControls:
    """Everything the user can set for capture. ``None`` shutter = Auto."""
    mode_index: int = DEFAULT_MODE_INDEX
    shutter_us: Optional[float] = None
    gain: float = 1.0
    brightness: float = 0.0
    contrast: float = 1.0
    sharpness: float = 1.0
    ev: float = 0.0
    zoom: float = 1.0
    pan_x: float = 0.5
    pan_y: float = 0.5

    def size(self) -> tuple:
        w, h = OV5647_MODES[max(0, min(len(OV5647_MODES) - 1, self.mode_index))][1].split("x")
        return int(w), int(h)

    def to_capture_settings(self, base: Optional[CaptureSettings] = None) -> CaptureSettings:
        s = base or CaptureSettings()
        s.width, s.height = self.size()
        s.shutter_us = int(self.shutter_us) if self.shutter_us else None
        # With a fixed shutter the gain is passed explicitly so brightness is repeatable; with Auto
        # shutter, gain 1.0 is the default and the camera's auto-exposure may raise it.
        s.gain = float(self.gain) if (self.shutter_us or abs(self.gain - 1.0) > 1e-6) else None
        s.brightness, s.contrast, s.sharpness, s.ev = self.brightness, self.contrast, self.sharpness, self.ev
        s.roi = self.roi()
        if self.zoom > 1.0 + 1e-6:
            # The sensor window only holds SENSOR_W/zoom real pixels across; asking for more just
            # upsamples. Cap the output so the file is honest and analysis is faster.
            cw = SENSOR[0] / self.zoom
            if s.width > cw:
                ratio = s.height / s.width
                s.width = max(320, int(round(cw / 2.0)) * 2)
                s.height = max(240, int(round(s.width * ratio / 2.0)) * 2)
        return s

    def roi(self):
        """Sensor window (x, y, w, h), each 0..1 of the full sensor, with the output aspect ratio; None = no zoom."""
        if self.zoom <= 1.0 + 1e-6:
            return None
        ow, oh = self.size()
        cw = SENSOR[0] / self.zoom
        ch = cw * oh / ow
        if ch > SENSOR[1]:                       # 16:9 etc. can never be taller than the sensor
            ch = float(SENSOR[1]); cw = ch * ow / oh
        w, h = cw / SENSOR[0], ch / SENSOR[1]
        x = (1.0 - w) * max(0.0, min(1.0, self.pan_x))
        y = (1.0 - h) * max(0.0, min(1.0, self.pan_y))
        return (x, y, w, h)

    def reset(self) -> None:
        self.__dict__.update(asdict(CameraControls(mode_index=self.mode_index)))


def load(path: Path = CONFIG_PATH) -> CameraControls:
    try:
        data = json.loads(path.read_text())
        known = {k: v for k, v in data.items() if k in asdict(CameraControls())}
        c = CameraControls(**known)
        for spec in SLIDERS:                       # clamp anything out of range
            v = getattr(c, spec.key)
            if v is not None:
                setattr(c, spec.key, max(spec.lo, min(spec.hi, v)))
        c.mode_index = max(0, min(len(OV5647_MODES) - 1, int(c.mode_index)))
        return c
    except Exception:  # noqa: BLE001 - missing/corrupt file: use defaults
        return CameraControls()


def save(c: CameraControls, path: Path = CONFIG_PATH) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(c), indent=1))
    except OSError:
        pass

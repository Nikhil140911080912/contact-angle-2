"""CSV export without a file dialog: to a USB stick if one is mounted, else the home folder."""
from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Optional, Tuple

from .filepicker import usb_roots


def export_csv(src: Path, home: Optional[Path] = None, usb: Optional[list] = None) -> Tuple[Path, str]:
    """Copy ``src`` to a timestamped file. Returns (destination, where) with where in {'usb', 'home'}."""
    name = f"contact_angle_results_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    drives = usb_roots() if usb is None else usb
    for d in drives:
        try:
            dest = Path(d) / name
            shutil.copyfile(src, dest)
            return dest, "usb"
        except OSError:
            continue  # read-only or full stick: try the next, then fall back to home
    dest = (home or Path.home()) / name
    shutil.copyfile(src, dest)
    return dest, "home"

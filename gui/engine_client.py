"""Runs the Dart command-line engine and parses its output.

The GUI never analyses images itself: it calls ``contact_angle analyze --json``
and reads one JSON object per line from stdout.  Progress lines
(``PROGRESS i/n path``) arrive on stderr.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class EngineNotFound(RuntimeError):
    pass


def find_engine(root: Path = PROJECT_ROOT) -> List[str]:
    """Return the command prefix that starts the engine.

    Order: $CONTACT_ANGLE_ENGINE, the compiled ``build/contact_angle`` binary,
    then ``dart run`` on the source (slower start-up, needs ``dart`` on PATH).
    """
    env = os.environ.get("CONTACT_ANGLE_ENGINE")
    if env:
        return env.split()
    exe = root / "build" / "contact_angle"
    if exe.is_file() and os.access(exe, os.X_OK):
        return [str(exe)]
    kernel = root / "build" / "contact_angle.dill"
    dart = shutil.which("dart") or str(root / "dart-sdk" / "bin" / "dart")
    if kernel.is_file() and Path(dart).exists():
        return [dart, str(kernel)]
    if Path(dart).exists() and (root / "bin" / "contact_angle.dart").is_file():
        return [dart, "run", str(root / "bin" / "contact_angle.dart")]
    raise EngineNotFound(
        "Analysis engine not built. Run scripts/build_engine.sh (see docs/INSTALL.md)."
    )


@dataclass
class AnalysisOptions:
    roi: Optional[Tuple[int, int, int, int]] = None  # L,T,R,B in original px
    um_per_px: Optional[float] = None
    scale_uncertainty: float = 0.0
    max_width: int = 1600
    use_calibration: bool = True
    out_dir: Optional[Path] = None
    csv_path: Optional[Path] = None


def build_command(prefix: Sequence[str], paths: Sequence[os.PathLike],
                  opts: AnalysisOptions) -> List[str]:
    cmd = list(prefix) + ["analyze"] + [str(p) for p in paths] + ["--json"]
    if opts.roi is not None:
        l, t, r, b = (int(round(v)) for v in opts.roi)
        cmd += ["--roi", f"{l},{t},{r},{b}"]
    if opts.um_per_px:
        cmd += ["--scale-um-per-px", repr(float(opts.um_per_px))]
        if opts.scale_uncertainty:
            cmd += ["--scale-uncertainty", repr(float(opts.scale_uncertainty))]
    cmd += ["--max-width", str(int(opts.max_width))]
    if not opts.use_calibration:
        cmd.append("--no-calibration")
    if opts.out_dir is not None:
        cmd += ["--out-dir", str(opts.out_dir)]
    if opts.csv_path is not None:
        cmd += ["--csv", str(opts.csv_path)]
    return cmd


def parse_result_lines(text: str) -> List[Dict]:
    """Parse NDJSON engine output, ignoring blank or non-JSON lines."""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def parse_progress(line: str) -> Optional[Tuple[int, int, str]]:
    """``PROGRESS 2/5 /path/x.jpg`` -> (2, 5, '/path/x.jpg')."""
    if not line.startswith("PROGRESS "):
        return None
    try:
        frac, path = line[9:].split(" ", 1)
        i, n = frac.split("/")
        return int(i), int(n), path.strip()
    except ValueError:
        return None


@dataclass
class RunHandle:
    process: Optional[subprocess.Popen] = None
    cancelled: bool = False
    stderr_tail: List[str] = field(default_factory=list)

    def cancel(self) -> None:
        self.cancelled = True
        if self.process and self.process.poll() is None:
            self.process.terminate()


def run_analysis(paths: Sequence[os.PathLike], opts: AnalysisOptions,
                 on_progress: Optional[Callable[[int, int, str], None]] = None,
                 on_result: Optional[Callable[[Dict], None]] = None,
                 handle: Optional[RunHandle] = None,
                 prefix: Optional[Sequence[str]] = None) -> List[Dict]:
    """Blocking call; run it in a worker thread. Returns all result dicts."""
    prefix = list(prefix) if prefix is not None else find_engine()
    handle = handle or RunHandle()
    cmd = build_command(prefix, paths, opts)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, cwd=str(PROJECT_ROOT))
    handle.process = proc
    results: List[Dict] = []

    def pump_stderr():
        for line in proc.stderr:  # type: ignore[union-attr]
            line = line.rstrip("\n")
            p = parse_progress(line)
            if p and on_progress:
                on_progress(*p)
            else:
                handle.stderr_tail = (handle.stderr_tail + [line])[-40:]

    t = threading.Thread(target=pump_stderr, daemon=True)
    t.start()
    for line in proc.stdout:  # type: ignore[union-attr]
        for r in parse_result_lines(line):
            results.append(r)
            if on_result:
                on_result(r)
    proc.wait()
    t.join(timeout=2)
    if handle.cancelled:
        return results
    if proc.returncode not in (0, 1) or (not results and proc.returncode):
        raise RuntimeError("Engine failed (exit %s):\n%s"
                           % (proc.returncode, "\n".join(handle.stderr_tail[-15:])))
    return results

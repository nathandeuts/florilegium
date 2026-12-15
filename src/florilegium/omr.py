"""Optical music recognition: page image → MusicXML.

Engines are pluggable. `homr` (open source, ONNX models, runs on CPU) is the
default. Audiveris is supported when it is installed (it needs Java), and is
usually stronger on clean printed editions. Symbolic files (MusicXML, MEI,
Humdrum, ABC) skip OMR entirely.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".pdf"}
SYMBOLIC_EXT = {".musicxml", ".xml", ".mxl", ".mei", ".krn", ".abc"}


@dataclass
class OMRResult:
    musicxml: Path
    engine: str
    seconds: float
    source_image: Path | None


def is_image(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_EXT


def recognise(path: Path, workdir: Path, engine: str = "homr") -> OMRResult:
    path = path.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() in SYMBOLIC_EXT:
        return OMRResult(path, "none (symbolic input)", 0.0, None)
    if not is_image(path):
        raise ValueError(f"Don't know how to read {path.suffix} files")
    t0 = time.time()
    if engine == "homr":
        out = _homr(path, workdir)
    elif engine == "audiveris":
        out = _audiveris(path, workdir)
    else:
        raise ValueError(f"Unknown OMR engine {engine!r} (choose homr or audiveris)")
    return OMRResult(out, engine, time.time() - t0, path)


def _homr(image: Path, workdir: Path) -> Path:
    # homr writes <image>.musicxml next to its input, so work on a copy.
    local = workdir / f"page{image.suffix.lower()}"
    shutil.copy(image, local)
    exe = Path(sys.executable).with_name("homr")
    cmd = [str(exe) if exe.exists() else "homr", "--no-title", str(local)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = local.with_suffix(".musicxml")
    if proc.returncode != 0 or not out.exists():
        raise RuntimeError(f"homr failed (exit {proc.returncode}):\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}")
    return out


def _audiveris(image: Path, workdir: Path) -> Path:
    exe = shutil.which("audiveris") or shutil.which("Audiveris")
    mac_app = Path("/Applications/Audiveris.app/Contents/MacOS/Audiveris")
    if exe is None and mac_app.exists():
        exe = str(mac_app)
    if exe is None:
        raise RuntimeError("Audiveris not found. Install it (https://github.com/Audiveris/audiveris) or use --engine homr.")
    out_dir = workdir / "audiveris"
    proc = subprocess.run([exe, "-batch", "-export", "-output", str(out_dir), str(image)],
                          capture_output=True, text=True)
    found = sorted(out_dir.rglob("*.mxl")) + sorted(out_dir.rglob("*.musicxml"))
    if proc.returncode != 0 or not found:
        raise RuntimeError(f"Audiveris failed (exit {proc.returncode}):\n{proc.stderr[-2000:]}")
    return found[0]

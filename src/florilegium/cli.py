"""Command line: `florilegium <image-or-score> [-o OUT] [--part N] [--bpm X]`."""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

from .pipeline import run, slug


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="florilegium",
        description="Read a page of sheet music (image or MusicXML/MEI) and explore interpretive options for the solo line.",
    )
    ap.add_argument("source", type=Path, help="PNG/JPG/TIFF/PDF page image, or a MusicXML/MXL/MEI/Humdrum file")
    ap.add_argument("-o", "--out", type=Path, help="output folder (default: out/<name>)")
    ap.add_argument("--engine", default="homr", choices=["homr", "audiveris"], help="OMR engine for images")
    ap.add_argument("--part", type=int, help="which part to treat as the solo line (1 = top; default 1)")
    ap.add_argument("--bpm", type=float, help="starting tempo in beats per minute")
    ap.add_argument("--bars", help="only use this bar range, e.g. 5-39 (to skip the end of a previous piece)")
    ap.add_argument("--open", action="store_true", help="open the report in your browser when done")
    a = ap.parse_args(argv)

    if not a.source.exists():
        ap.error(f"{a.source} does not exist")
    bars = None
    if a.bars:
        try:
            lo, hi = (int(x) for x in a.bars.split("-"))
            bars = (lo, hi)
        except ValueError:
            ap.error("--bars must look like 5-39")
    out = a.out or Path("out") / slug(a.source.stem)
    try:
        report = run(a.source, out, engine=a.engine, part=(a.part - 1) if a.part else None, bpm=a.bpm, bars=bars)
    except Exception as exc:  # surface a readable message, not a traceback wall
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"\nReport: {report.resolve()}")
    if a.open:
        webbrowser.open(report.resolve().as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""image or score file → OMR → MEI/MusicXML → analysis → readings → report."""

from __future__ import annotations

import base64
import json
import mimetypes
import re
from importlib import resources
from pathlib import Path

from . import omr
from .analysis import analyse
from .readings import all_readings
from .render import engrave, write_midi
from .score import load


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "score"


def run(source: Path, out: Path, *, engine: str = "homr", part: int | None = None,
        bpm: float | None = None, bars: tuple[int, int] | None = None, log=print) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    work = out / "work"

    log(f"[1/5] Reading notation from {source.name} ({'OMR: ' + engine if omr.is_image(source) else 'symbolic file'})…")
    rec = omr.recognise(source, work, engine=engine)

    log("[2/5] Extracting the solo line…")
    from_image = rec.source_image is not None
    # OMR output has no reliable title, so name the piece after the file.
    title = source.stem.replace("_", " ") if from_image else None
    piece = load(rec.musicxml, part=part, bars=bars, title=title)
    if from_image and piece.part_name in ("Voice", "Part 1", ""):
        piece.part_name = "Solo line"
        piece.parts = ["Solo line"] + piece.parts[1:]
    if bpm:
        piece.bpm, piece.bpm_source = float(bpm), "set by you"

    log("[3/5] Analysing phrases, peaks, cadences, ornaments…")
    an = analyse(piece)

    log("[4/5] Engraving with Verovio and building readings…")
    eng = engrave(piece, work)
    (out / "score.mei").write_text(eng["mei"], encoding="utf-8")
    (out / "score.musicxml").write_bytes(Path(eng["musicxml"]).read_bytes())
    readings = all_readings(piece, an)
    mid_dir = out / "midi"
    mid_dir.mkdir(exist_ok=True)
    for r in readings:
        write_midi(piece, r, mid_dir / f"{r.key}.mid")

    data = {
        "meta": piece.meta(),
        "omr": {"engine": rec.engine, "seconds": round(rec.seconds, 2)},
        "events": [e.to_dict() for e in piece.events],
        "analysis": an.to_dict(),
        "readings": [r.to_dict() for r in readings],
        "pages": eng["pages"],
        "unmatched": eng["unmatched"],
        "downloads": [["MEI", "score.mei"], ["MusicXML", "score.musicxml"], ["Analysis (JSON)", "analysis.json"]]
                     + [[f"MIDI · {r.name}", f"midi/{r.key}.mid"] for r in readings],
        "original": _data_uri(rec.source_image) if rec.source_image and rec.source_image.suffix.lower() != ".pdf" else None,
    }
    (out / "analysis.json").write_text(json.dumps({k: data[k] for k in ("meta", "omr", "events", "analysis", "readings")},
                                                  indent=1, ensure_ascii=False), encoding="utf-8")

    log("[5/5] Writing report…")
    template = resources.files("florilegium").joinpath("templates/report.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = template.replace("__TITLE__", _esc(piece.title)).replace("__DATA__", payload)
    report = out / "index.html"
    report.write_text(html, encoding="utf-8")
    return report


def _data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

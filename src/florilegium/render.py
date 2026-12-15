"""Engraving (Verovio), MEI export, and performance rendering (timing + MIDI)."""

from __future__ import annotations

from pathlib import Path

import mido
import verovio
from music21 import stream

from .readings import Reading
from .score import Piece

VEROVIO_OPTIONS = {
    "pageWidth": 2100,
    "pageMarginLeft": 60,
    "pageMarginRight": 60,
    "scale": 42,
    "adjustPageHeight": True,
    "footer": "none",
    "header": "auto",
    "breaks": "auto",
    "svgViewBox": True,
    "svgHtml5": True,
}


def engrave(piece: Piece, workdir: Path) -> dict:
    """Render the solo part to SVG pages, export MEI, and attach Verovio ids to events.

    Returns {"pages": [svg, ...], "mei": str, "musicxml": path, "unmatched": int}.
    """
    workdir.mkdir(parents=True, exist_ok=True)
    xml_path = workdir / "part.musicxml"
    part = piece.source_part if piece.source_part is not None else piece.part_stream
    sc = stream.Score([part])
    sc.insert(0, _metadata(piece))
    sc.write("musicxml", str(xml_path))

    tk = verovio.toolkit()
    tk.setOptions(VEROVIO_OPTIONS)
    if not tk.loadFile(str(xml_path)):
        raise RuntimeError("Verovio could not load the MusicXML")
    pages = [tk.renderToSVG(k) for k in range(1, tk.getPageCount() + 1)]
    mei = tk.getMEI()

    # Match events to Verovio element ids by (onset in quarters, pitch).
    notes_at: dict[float, list[tuple[int, str]]] = {}
    rests_at: dict[float, list[str]] = {}
    for entry in tk.renderToTimemap({"includeRests": True}):
        q = round(float(entry["qstamp"]), 3)
        for vid in entry.get("on", []):
            midi = tk.getMIDIValuesForElement(vid).get("pitch")
            notes_at.setdefault(q, []).append((midi, vid))
        for vid in entry.get("restsOn", []):
            rests_at.setdefault(q, []).append(vid)

    unmatched = 0
    for e in piece.events:
        q = round(e.onset, 3)
        if e.kind == "note":
            cands = notes_at.get(q, [])
            hit = next((v for m, v in cands if m == e.midi), None)
            e.vid = hit
        else:
            e.vid = (rests_at.get(q) or [None])[0]
        if e.kind == "note" and e.vid is None:
            unmatched += 1
    return {"pages": pages, "mei": mei, "musicxml": str(xml_path), "unmatched": unmatched}


def _metadata(piece: Piece):
    from music21 import metadata

    md = metadata.Metadata()
    md.title = piece.title
    return md


# ---------------------------------------------------------------------------
# Performance timing: the same arithmetic the browser player uses.
# ---------------------------------------------------------------------------

def perform(piece: Piece, r: Reading, bpm: float | None = None, intensity: float = 1.0) -> list[dict]:
    """Convert a reading into timed notes: [{start, dur, midi, vel, ...}] in seconds."""
    bpm = bpm or piece.bpm
    spq = 60.0 / bpm / piece.beat_ql  # seconds per quarter note
    t = 0.0
    out = []
    evs = piece.events
    for k, e in enumerate(evs):
        tau = 1 + (r.tempo[e.i] - 1) * intensity
        nxt = evs[k + 1].onset if k + 1 < len(evs) else e.onset + e.dur
        span = (nxt - e.onset) * spq / tau
        if e.kind == "note":
            dyn = 0.55 + (r.dyn[e.i] - 0.55) * intensity
            art = 1 + (r.art[e.i] - 1) * min(1.0, intensity)
            out.append({
                "start": t, "dur": e.dur * spq / tau * art, "midi": e.midi,
                "vel": max(1, min(127, int(20 + dyn * 105))),
                "orn": r.orn[e.i], "upper": e.upper_neighbor, "i": e.i,
            })
        t += span
    return out


def write_midi(piece: Piece, r: Reading, path: Path, bpm: float | None = None, program: int = 41) -> None:
    """Expressive MIDI file (default instrument: viola, GM program 42 → index 41)."""
    tpq = 480
    bpm_q = 120.0  # fixed MIDI clock; all expression is baked into tick positions
    to_ticks = lambda s: int(round(s * bpm_q / 60 * tpq))  # noqa: E731
    msgs = []
    for n in perform(piece, r, bpm):
        if n["orn"] == "trill" and n["upper"]:
            # Upper-note-start trill, ~8 notes per second, ending on the main note.
            step = 1 / 8
            k, s = 0, n["start"]
            while s + step < n["start"] + n["dur"]:
                m = n["upper"] if k % 2 == 0 else n["midi"]
                msgs += [(to_ticks(s), "on", m, n["vel"]), (to_ticks(s + step * 0.95), "off", m, 0)]
                s += step
                k += 1
            msgs += [(to_ticks(s), "on", n["midi"], n["vel"]),
                     (to_ticks(n["start"] + n["dur"]), "off", n["midi"], 0)]
            continue
        msgs.append((to_ticks(n["start"]), "on", n["midi"], n["vel"]))
        msgs.append((to_ticks(n["start"] + n["dur"]), "off", n["midi"], 0))
    msgs.sort(key=lambda m: (m[0], m[1] == "on"))

    mf = mido.MidiFile(ticks_per_beat=tpq)
    tr = mido.MidiTrack()
    mf.tracks.append(tr)
    tr.append(mido.MetaMessage("track_name", name=f"{piece.title} - {r.name}".encode("latin-1", "replace").decode("latin-1")))
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm_q)))
    tr.append(mido.Message("program_change", program=program))
    last = 0
    for tick, kind, note, vel in msgs:
        tr.append(mido.Message("note_on" if kind == "on" else "note_off", note=note, velocity=vel, time=tick - last))
        last = tick
    mf.save(str(path))

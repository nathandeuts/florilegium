"""Load a score and reduce the solo part to a flat list of events.

An *event* is one sounding note (ties merged, chords reduced to the top
voice) or one rest. Everything downstream (analysis, readings, playback,
score highlighting) works on this list, so it is the project's lingua franca.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

from music21 import (
    articulations,
    converter,
    dynamics,
    expressions,
    key as m21key,
    meter,
    spanner,
    stream,
    tempo,
)

DYNAMIC_LEVELS = {
    "ppp": 0.15, "pp": 0.25, "p": 0.38, "mp": 0.48,
    "mf": 0.58, "f": 0.72, "ff": 0.85, "fff": 0.95,
    "sf": 0.75, "sfz": 0.78, "fp": 0.4,
}
DEFAULT_DYNAMIC = 0.55


@dataclass
class Event:
    i: int
    kind: str  # "note" | "rest"
    onset: float  # quarter lengths from start
    dur: float  # quarter lengths (ties merged)
    measure: int
    beat: float
    strength: float  # music21 beatStrength, 1.0 = downbeat
    midi: int | None = None
    dnn: int | None = None  # diatonic note number (for comparing shapes by scale step)
    name: str | None = None
    degree: int | None = None  # scale degree 1-7 in the global key, None if chromatic
    chromatic: bool = False
    chord_size: int = 1
    slur: str | None = None  # "start" | "mid" | "end"
    staccato: bool = False
    accent: bool = False
    fermata: bool = False
    dyn_mark: str | None = None  # dynamic marking that begins on this event
    base_dyn: float = DEFAULT_DYNAMIC  # level implied by the composer's markings
    upper_neighbor: int | None = None  # diatonic step above (for trills)
    vid: str | None = None  # Verovio element id, filled in by render.py

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Piece:
    title: str
    part_name: str
    part_index: int
    parts: list[str]
    key: str
    key_confidence: float
    key_signature: str | None
    time_signature: str
    beat_ql: float  # beat length in quarter lengths (1.5 in 6/8)
    bar_ql: float
    bpm: float  # beats per minute (in beat units above)
    bpm_source: str
    clef: str
    events: list[Event]
    warnings: list[str] = field(default_factory=list)
    part_stream: stream.Part | None = None  # ties merged (for analysis)
    source_part: stream.Part | None = None  # as notated (for engraving)
    key_obj: m21key.Key | None = None

    @property
    def notes(self) -> list[Event]:
        return [e for e in self.events if e.kind == "note"]

    def meta(self) -> dict:
        notes = self.notes
        lo = min(notes, key=lambda e: e.midi) if notes else None
        hi = max(notes, key=lambda e: e.midi) if notes else None
        return {
            "title": self.title,
            "part_name": self.part_name,
            "part_index": self.part_index,
            "parts": self.parts,
            "key": self.key,
            "key_confidence": round(self.key_confidence, 3),
            "key_signature": self.key_signature,
            "time_signature": self.time_signature,
            "beat_ql": self.beat_ql,
            "bar_ql": self.bar_ql,
            "bpm": self.bpm,
            "bpm_source": self.bpm_source,
            "clef": self.clef,
            "range": f"{lo.name}–{hi.name}" if lo else "",
            "n_notes": len(notes),
            "n_measures": max((e.measure for e in self.events), default=0),
            "warnings": self.warnings,
        }


def load(path: str | Path, part: int | None = None, bars: tuple[int, int] | None = None,
         title: str | None = None) -> Piece:
    """Parse MusicXML / MXL / MEI / Humdrum / ABC and extract the solo part.

    `bars` restricts the analysis to a bar range (inclusive), e.g. to skip the
    end of the previous piece at the top of a scanned page.
    """
    score = converter.parse(str(path))
    if isinstance(score, stream.Part):
        score = stream.Score([score])
    parts = list(score.parts)
    if not parts:
        raise ValueError(f"No parts found in {path}")

    names = [p.partName or f"Part {k + 1}" for k, p in enumerate(parts)]
    if part is None:
        # Default: the first part (solo lines are almost always on top).
        part = 0
    if not 0 <= part < len(parts):
        raise ValueError(f"Part {part} out of range (score has {len(parts)} parts: {names})")
    p = parts[part]
    if bars is not None:
        p = p.measures(bars[0], bars[1])
        if not p.getElementsByClass(stream.Measure):
            raise ValueError(f"No bars {bars[0]}–{bars[1]} in this score")

    if title is None:
        title = score.metadata.title if score.metadata and score.metadata.title else Path(path).stem
    return _from_part(p, title=title, part_index=part, part_names=names)


def _from_part(p: stream.Part, title: str, part_index: int, part_names: list[str]) -> Piece:
    warnings: list[str] = []
    notated = p
    p = p.stripTies(inPlace=False)
    measures = list(p.getElementsByClass(stream.Measure))
    if not measures:
        p = p.makeMeasures()
        measures = list(p.getElementsByClass(stream.Measure))

    # Time signature in force at each bar; the most common one sets the beat.
    ts_at: list[meter.TimeSignature] = []
    cur_ts = None
    for m in measures:
        cur_ts = m.timeSignature or cur_ts
        ts_at.append(cur_ts)
    if ts_at and ts_at[0] is None:
        first = next((t for t in ts_at if t is not None), None)
        if first is None:
            first = meter.TimeSignature("4/4")
            warnings.append("No time signature found; assuming 4/4.")
        ts_at = [t or first for t in ts_at]
    counts = Counter(t.ratioString for t in ts_at)
    main_ts = next(t for t in ts_at if t.ratioString == counts.most_common(1)[0][0])
    beat_ql = float(main_ts.beatDuration.quarterLength)
    bar_ql = float(main_ts.barDuration.quarterLength)

    keys_at = _section_keys(measures)
    clef = next(iter(p.recurse().getElementsByClass("Clef")), None)
    bpm, bpm_source = _tempo(p, beat_ql)

    # Map slur membership: first/middle/last note of each slur.
    slur_role: dict[int, str] = {}
    for sl in p.spannerBundle.getByClass(spanner.Slur):
        members = [n for n in sl.getSpannedElements() if n.isNote or n.isChord]
        for j, n in enumerate(members):
            role = "start" if j == 0 else "end" if j == len(members) - 1 else "mid"
            slur_role.setdefault(id(n), role)

    flat = p.flatten()
    dyn_marks = sorted(
        (float(d.getOffsetBySite(flat)), d.value)
        for d in flat.getElementsByClass(dynamics.Dynamic)
    )

    events: list[Event] = []
    for mi, m in enumerate(measures):
        expected = float(ts_at[mi].barDuration.quarterLength)
        actual = float(m.highestTime)
        # Pickups and final bars are legitimately short; flag overfull bars and
        # underfull interior bars, the typical symptoms of OMR rhythm errors.
        is_edge = mi == 0 or mi == len(measures) - 1
        if actual > expected + 1e-6 or (actual < expected - 1e-6 and not is_edge):
            warnings.append(
                f"m. {m.number}: contents last {actual:g} quarters but the bar should last {expected:g}. "
                "Check this bar against the original (a typical OMR rhythm error)."
            )
        k = keys_at[mi]
        container = m.voices[0] if m.hasVoices() else m
        for n in container.notesAndRests:
            if n.duration.isGrace or n.quarterLength == 0:
                continue
            ev = Event(
                i=len(events),
                kind="rest" if n.isRest else "note",
                onset=round(float(m.offset + n.offset), 6),
                dur=round(float(n.quarterLength), 6),
                measure=int(m.number) if m.number is not None else mi + 1,
                beat=round(float(n.beat), 4),
                strength=round(float(n.beatStrength), 4),
            )
            if not n.isRest:
                top = max(n.pitches, key=lambda x: x.midi) if n.isChord else n.pitch
                ev.midi = int(top.midi)
                ev.dnn = int(top.diatonicNoteNum)
                ev.name = _pname(top.nameWithOctave)
                ev.chord_size = len(n.pitches) if n.isChord else 1
                ev.degree = degree_of(top.pitchClass, k)
                ev.chromatic = ev.degree is None
                ev.upper_neighbor = upper_neighbor(ev.midi, k)
                ev.slur = slur_role.get(id(n))
                arts = n.articulations
                ev.staccato = any(isinstance(a, (articulations.Staccato, articulations.Staccatissimo)) for a in arts)
                ev.accent = any(isinstance(a, (articulations.Accent, articulations.StrongAccent)) for a in arts)
            ev.fermata = any(isinstance(x, expressions.Fermata) for x in n.expressions)
            events.append(ev)

    if not any(e.kind == "note" for e in events):
        raise ValueError("The selected part contains no notes.")

    # Composer's dynamics → a stepwise base level, plus the mark itself.
    level = DEFAULT_DYNAMIC
    di = 0
    for ev in events:
        while di < len(dyn_marks) and dyn_marks[di][0] <= ev.onset + 1e-6:
            off, val = dyn_marks[di]
            level = DYNAMIC_LEVELS.get(val, level)
            if abs(off - ev.onset) < 1e-6 or ev.dyn_mark is None:
                ev.dyn_mark = val
            di += 1
        ev.base_dyn = level

    # Describe the key(s): "B minor → D major (from m. 13)".
    sections, prev = [], None
    for mi, k in enumerate(keys_at):
        if prev is None or k.name != prev.name:
            sections.append((k, measures[mi].number))
        prev = k
    key_text = " → ".join(
        f"{_kname(k)}" + (f" (m. {num})" if j else "") for j, (k, num) in enumerate(sections)
    )
    main_key = Counter(k.name for k in keys_at).most_common(1)[0][0]
    key_obj = next(k for k in keys_at if k.name == main_key)
    ks = next(iter(p.recurse().getElementsByClass(m21key.KeySignature)), None)
    ts_text = " → ".join(dict.fromkeys(t.ratioString for t in ts_at))

    return Piece(
        title=title,
        part_name=part_names[part_index],
        part_index=part_index,
        parts=part_names,
        key=key_text,
        key_confidence=float(getattr(key_obj, "correlationCoefficient", 0.0) or 0.0),
        key_signature=str(ks.asKey()) if ks is not None else None,
        time_signature=ts_text,
        beat_ql=beat_ql,
        bar_ql=bar_ql,
        bpm=bpm,
        bpm_source=bpm_source,
        clef=clef.name if clef is not None else "treble",
        events=events,
        warnings=warnings,
        part_stream=p,
        source_part=notated,
        key_obj=key_obj,
    )


def _pname(s: str) -> str:
    return s.replace("-", "♭").replace("#", "♯")


def _kname(k: m21key.Key) -> str:
    return f"{_pname(k.tonic.name)} {k.mode}"


def _section_keys(measures: list[stream.Measure]) -> list[m21key.Key]:
    """Key for each bar: one analysis per key-signature section.

    Within a section the choice is restricted to the two keys the signature
    allows (major or its relative minor) and decided by music21's default
    key-finding on that section's notes: Krumhansl-Schmuckler correlation
    with Aarden-Essen key profiles. Without a signature, analyse freely.
    """
    bounds: list[tuple[int, m21key.KeySignature | None]] = []
    cur = None
    for mi, m in enumerate(measures):
        ks = m.keySignature
        if mi == 0 or (ks is not None and (cur is None or ks.sharps != cur.sharps)):
            bounds.append((mi, ks if ks is not None else cur))
            cur = ks if ks is not None else cur
    out: list[m21key.Key] = []
    for j, (start, ks) in enumerate(bounds):
        end = bounds[j + 1][0] if j + 1 < len(bounds) else len(measures)
        sec = stream.Stream()
        for m in measures[start:end]:
            for n in m.recurse().notes:
                sec.append(n.__deepcopy__())
        try:
            found = sec.analyze("key")
            options = [found] + list(found.alternateInterpretations)
        except Exception:
            options = []
        k = None
        if ks is not None:
            allowed = {ks.asKey("major").name, ks.asKey("minor").name}
            k = next((o for o in options if o.name in allowed), None) or ks.asKey("major")
        elif options:
            k = options[0]
        out.extend([k or m21key.Key("C")] * (end - start))
    return out


MAJOR = (0, 2, 4, 5, 7, 9, 11)
NATURAL_MINOR = (0, 2, 3, 5, 7, 8, 10)


def _scale_pcs(k: m21key.Key, extended: bool) -> list[int]:
    t = k.tonic.pitchClass
    steps = NATURAL_MINOR if k.mode == "minor" else MAJOR
    pcs = [(t + s) % 12 for s in steps]
    if extended and k.mode == "minor":
        pcs += [(t + 9) % 12, (t + 11) % 12]  # raised 6th and 7th are diatonic in practice
    return pcs


def degree_of(pc: int, k: m21key.Key) -> int | None:
    t = k.tonic.pitchClass
    natural = _scale_pcs(k, extended=False)
    if pc in natural:
        return natural.index(pc) + 1
    if k.mode == "minor" and pc == (t + 9) % 12:
        return 6
    if k.mode == "minor" and pc == (t + 11) % 12:
        return 7
    return None


def upper_neighbor(midi: int, k: m21key.Key) -> int:
    for pcs in (_scale_pcs(k, False), _scale_pcs(k, True)):
        for step in (1, 2):
            if (midi + step) % 12 in pcs:
                return midi + step
    return midi + 2


TEMPO_WORDS = {
    "grave": 40, "largo": 46, "larghetto": 56, "lento": 52, "adagio": 60,
    "andante": 76, "andantino": 84, "moderato": 96, "allegretto": 104,
    "allegro": 126, "vivace": 140, "presto": 168, "prestissimo": 190,
}


def _tempo(p: stream.Part, beat_ql: float) -> tuple[float, str]:
    for mm in p.recurse().getElementsByClass(tempo.MetronomeMark):
        if mm.number:
            # Convert to the beat unit of the meter.
            qpm = mm.number * float(mm.referent.quarterLength)
            return round(qpm / beat_ql, 1), f"metronome mark ({mm.text or mm.number})"
    for tt in p.recurse().getElementsByClass((tempo.TempoText, expressions.TextExpression)):
        text = (getattr(tt, "text", None) or getattr(tt, "content", "") or "").lower()
        for word, bpm in TEMPO_WORDS.items():
            if word in text:
                return float(bpm), f"tempo word “{word}”"
    # Fall back to note density: busy lines get a slower beat.
    durs = sorted(float(n.quarterLength) for n in p.flatten().notes if n.quarterLength > 0)
    median = durs[len(durs) // 2] if durs else 1.0
    bpm = 66.0 if median <= 0.25 * beat_ql else 80.0 if median <= 0.5 * beat_ql else 92.0
    return bpm, "guessed from note values — set your own"

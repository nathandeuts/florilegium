"""Interpretive readings: different, defensible ways to shape the same notes.

Each reading turns the analysis into per-event performance parameters:

    tempo   local tempo multiplier (1 = nominal, <1 = broaden, >1 = press on)
    dyn     loudness 0..1, built on the composer's own markings
    art     articulation: sounding fraction of the written length (1 = legato)
    vib     vibrato amount 0..1
    swell   1 = shape this note as a messa di voce (grow, then fade)
    orn     "trill" or None

plus a list of *choices*: the decisions the reading made, in words, so the
player can see why it sounds the way it does and disagree with any of them.

The aim is not to model "the correct performance" but to make contrasting
options audible and comparable. Every parameter is deliberately moderate;
the report's intensity slider scales them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .analysis import Analysis
from .score import Piece


@dataclass
class Reading:
    key: str
    name: str
    summary: str
    sources: list[str]
    tempo: list[float]
    dyn: list[float]
    art: list[float]
    vib: list[float]
    swell: list[int]
    orn: list[str | None]
    choices: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {k: getattr(self, k) for k in (
            "key", "name", "summary", "sources", "tempo", "dyn", "art", "vib", "swell", "orn", "choices")}

    def choose(self, events: list[int], text: str, phrase: int | None = None) -> None:
        self.choices.append({"events": events, "text": text, "phrase": phrase})


def _blank(piece: Piece, key: str, name: str, summary: str, sources: list[str],
           art: float = 0.92, vib: float = 0.0) -> Reading:
    n = len(piece.events)
    arts = []
    for e in piece.events:
        a = art
        if e.staccato:
            a = min(a, 0.5)
        elif e.slur in ("start", "mid"):
            a = 1.0
        arts.append(a)
    return Reading(
        key=key, name=name, summary=summary, sources=sources,
        tempo=[1.0] * n, dyn=[e.base_dyn for e in piece.events], art=arts,
        vib=[vib] * n, swell=[0] * n, orn=[None] * n,
    )


def _clamp(x: float, lo: float = 0.05, hi: float = 0.98) -> float:
    return max(lo, min(hi, x))


def _final_ritard(piece: Piece, r: Reading, depth: float, bars: float = 1.5) -> None:
    """Friberg & Sundberg (1999) 'stopping runner' curve over the last bars."""
    end = piece.events[-1].onset + piece.events[-1].dur
    start = end - bars * piece.bar_ql
    q, w = 3.0, 1 - depth  # w = final tempo as a fraction of the initial tempo
    for e in piece.events:
        if e.onset >= start:
            x = (e.onset - start) / (end - start)
            r.tempo[e.i] *= (1 + (w ** q - 1) * x) ** (1 / q)


def _arch(piece: Piece, an: Analysis) -> list[float]:
    """0 at phrase start/end, 1 at the phrase's climax (piecewise-linear in time)."""
    out = [0.0] * len(piece.events)
    for ph in an.phrases:
        t0 = piece.events[ph.first].onset
        tc = piece.events[ph.climax].onset
        t1 = piece.events[ph.last].onset + piece.events[ph.last].dur
        for i in range(ph.first, ph.span_end + 1):
            t = piece.events[i].onset
            if t <= tc:
                out[i] = (t - t0) / (tc - t0) if tc > t0 else 1.0
            else:
                out[i] = max(0.0, 1 - (t - tc) / (t1 - tc)) if t1 > tc else 0.0
    return out


# ---------------------------------------------------------------------------

def deadpan(piece: Piece, an: Analysis) -> Reading:
    r = _blank(
        piece, "deadpan", "As written",
        "Strict tempo, the printed dynamics only, no shaping. Not a recommendation: it is the "
        "baseline that makes every interpretive decision in the other readings audible by contrast.",
        ["Palmer, C. (1997). Music performance. Annual Review of Psychology 48: mechanical renderings as "
         "the reference against which expressive deviation is measured."],
    )
    r.choose([], "Every note at its written length and the marked dynamic; nothing added.")
    return r


def arch(piece: Piece, an: Analysis) -> Reading:
    r = _blank(
        piece, "arch", "Phrase arch",
        "The mainstream modern approach: each phrase grows towards its peak and relaxes away "
        "from it, in tempo as well as in volume, with a broadening at each phrase end that "
        "matches how final the ending is. Higher notes sing out a little more. Legato line, "
        "continuous vibrato.",
        [
            "Todd, N. P. McA. (1992). The dynamics of dynamics: a model of musical expression. JASA 91(6).",
            "Friberg, Bresin & Sundberg (2006). Overview of the KTH rule system for musical performance. "
            "Advances in Cognitive Psychology 2.",
            "Friberg & Sundberg (1999). Does music performance allude to locomotion? A model of final "
            "ritardandi derived from measurements of stopping runners. JASA 105(3).",
        ],
        art=0.97, vib=0.75,
    )
    shape = _arch(piece, an)
    for ph in an.phrases:
        notes = [e for e in piece.events[ph.first:ph.last + 1] if e.kind == "note"]
        mean = sum(e.midi for e in notes) / len(notes)
        for i in range(ph.first, ph.span_end + 1):
            e = piece.events[i]
            hi = 0.06 * (e.midi - mean) / 6 if e.midi is not None else 0
            r.dyn[i] = _clamp(e.base_dyn + 0.22 * (shape[i] - 0.45) + hi)
            r.tempo[i] = 1 + 0.05 * (shape[i] - 0.5)
        # Phrase-final broadening, scaled by how strong the boundary is.
        depth = 0.06 + 0.12 * ph.boundary_strength + (0.06 if ph.ending == "close" else 0)
        end_t = piece.events[ph.last].onset
        for i in range(ph.first, ph.last + 1):
            dist = (end_t - piece.events[i].onset) / piece.beat_ql
            if dist <= 1.0:
                r.tempo[i] *= 1 - depth * (1 - dist)
        c = piece.events[ph.climax]
        r.choose([ph.climax],
                 f"Phrase {ph.n}: grow towards {c.name} (m. {c.measure}) and relax afterwards; "
                 f"broaden {'strongly' if depth > 0.15 else 'slightly'} into the {ph.ending}.", ph.n)
    _final_ritard(piece, r, depth=0.35)
    r.choose([piece.notes[-1].i], "Final ritardando shaped like a runner coming to a stop (Friberg & Sundberg 1999).")
    return r


def rhetorical(piece: Piece, an: Analysis) -> Reading:
    r = _blank(
        piece, "rhetorical", "Rhetorical (18th-century)",
        "Shaping from inside the bar rather than across the phrase, after the 18th-century "
        "treatises: metrically 'good' notes slightly weighted and lengthened, every appoggiatura "
        "leaned on and released, long notes given a messa di voce, a speaking non-legato "
        "articulation outside slurs, echoes on repetitions, cadential trills. Steady tempo; "
        "vibrato only as an ornament on long notes.",
        [
            "Quantz, J. J. (1752). Versuch einer Anweisung die Flöte traversiere zu spielen. "
            "Ch. VIII (appoggiaturas), IX (trills), XI (good and bad notes), XIV (the Adagio, messa di voce).",
            "Mozart, L. (1756). Versuch einer gründlichen Violinschule. Ch. V (tone), VII (bowing), "
            "IX (appoggiaturas), X (trills), XI (tremolo/vibrato), XII (good execution).",
            "Geminiani, F. (1751). The Art of Playing on the Violin (swelling and softening the tone).",
            "Brown, C. (1999). Classical and Romantic Performing Practice 1750–1900. OUP.",
        ],
        art=0.8, vib=0.0,
    )
    events = piece.events
    sub = piece.beat_ql / 2
    for e in events:
        if e.kind != "note":
            continue
        r.dyn[e.i] = _clamp(e.base_dyn + 0.1 * (e.strength - 0.5))
        if e.slur == "start":
            r.dyn[e.i] = _clamp(r.dyn[e.i] + 0.05)
        if e.slur == "end":
            r.dyn[e.i] = _clamp(r.dyn[e.i] - 0.06)
            r.art[e.i] = 0.7

    # Good and bad notes: in pairs of quick notes, lengthen the good one and
    # take the time back from the bad one, so the beat itself stays steady.
    pairs = 0
    for a, b in zip(events, events[1:]):
        if (a.kind == b.kind == "note" and a.dur == b.dur and a.dur <= sub + 1e-6
                and a.strength > b.strength and abs(b.onset - a.onset - a.dur) < 1e-6):
            g = 0.94  # good note played at 94% tempo = slightly longer
            r.tempo[a.i] = g
            r.tempo[b.i] = 1 / (2 - 1 / g)
            pairs += 1
    if pairs:
        r.choose([], f"{pairs} pairs of quick notes: the metrically 'good' note gets slightly more "
                     "time and weight than its 'bad' partner (Quantz XI §12). Subtle, never dotted.")

    for f in an.of_kind("appoggiatura"):
        a, b = f.events[0], f.events[-1]
        if a == b or "Falling third" in f.label:
            continue
        r.dyn[a] = _clamp(r.dyn[a] + 0.14)
        r.dyn[b] = _clamp(r.dyn[b] - 0.08)
        r.art[b] = min(r.art[b], 0.72)
        r.tempo[a] *= 0.96
        r.choose([a, b], f"{f.label}: lean on the first note, release the second softer and shorter "
                         "(L. Mozart IX).", f.phrase)

    for f in an.of_kind("long"):
        i = f.events[0]
        r.swell[i] = 1
        r.vib[i] = 0.5
        r.choose([i], f"{f.label}: messa di voce, growing and then fading, with a touch of "
                      "vibrato at the peak as an ornament, not a default (L. Mozart XI).", f.phrase)

    for f in an.of_kind("trill"):
        i = f.events[0]
        r.orn[i] = "trill"
        r.choose([i], f"{f.label.replace(' option', '')}: trill from the upper note (Quantz IX).", f.phrase)

    for f in an.of_kind("repeat"):
        half = len(f.events) // 2
        for i in f.events[half:]:
            r.dyn[i] = _clamp(r.dyn[i] - 0.15)
        r.choose(f.events[half:half + 1], f"{f.label}: play the repetition as an echo.", f.phrase)

    for f in an.of_kind("sequence"):
        bars = sorted({events[i].measure for i in f.events})
        for i in f.events:
            r.dyn[i] = _clamp(r.dyn[i] + 0.05 * bars.index(events[i].measure))
        r.choose(f.events[:1], f"{f.label}: intensify link by link (gradatio).", f.phrase)

    # Broaden only at real closes; the final cadence more.
    for ph in an.phrases:
        if ph.ending == "close" and ph.boundary_strength > 0.4:
            r.tempo[ph.last] *= 0.9
            prev = ph.last - 1
            if prev >= ph.first:
                r.tempo[prev] *= 0.95
    _final_ritard(piece, r, depth=0.2, bars=1.0)
    return r


def inward(piece: Piece, an: Analysis) -> Reading:
    r = _blank(
        piece, "inward", "Held back",
        "A counter-reading that inverts the expected arch: each phrase begins with presence and "
        "draws inward towards its peak, which arrives softly and is given time rather than "
        "volume. Phrase ends keep moving instead of broadening, so phrases flow into each "
        "other. Useful for discovering whether the 'obvious' shaping is really the one you want.",
        [
            "Experimental contrast, not a historical style. Compare the soft, time-taking peak with "
            "the discussions of agogic accent in Brown (1999), and with the expressive-timing "
            "variety documented across recorded performances (e.g. Cook 2014, Beyond the Score).",
        ],
        art=0.95, vib=0.3,
    )
    shape = _arch(piece, an)
    for ph in an.phrases:
        for i in range(ph.first, ph.span_end + 1):
            r.dyn[i] = _clamp(piece.events[i].base_dyn + 0.06 - 0.2 * shape[i])
        c = ph.climax
        r.tempo[c] *= 0.82
        if c + 1 <= ph.last:
            r.tempo[c + 1] *= 0.93
        r.vib[c] = 0.0
        for i in range(ph.first, ph.last + 1):
            dist = (piece.events[ph.last].onset - piece.events[i].onset) / piece.beat_ql
            if dist <= 1.0 and ph.n < len(an.phrases):
                r.tempo[i] *= 1.03
        r.choose([c], f"Phrase {ph.n}: arrive at {piece.events[c].name} quietly, without vibrato, and "
                      "take time there; keep moving through the phrase end.", ph.n)
    _final_ritard(piece, r, depth=0.25)
    return r


READINGS = [deadpan, arch, rhetorical, inward]


def all_readings(piece: Piece, an: Analysis) -> list[Reading]:
    out = []
    for fn in READINGS:
        r = fn(piece, an)
        r.tempo = [round(x, 4) for x in r.tempo]
        r.dyn = [round(x, 4) for x in r.dyn]
        r.art = [round(x, 3) for x in r.art]
        out.append(r)
    return out

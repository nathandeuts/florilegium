"""Symbolic MIR on a solo line: the "places where a choice lives".

None of this is meant as the truth about the piece. Each finding is a
*candidate* for interpretive attention, with the evidence that produced it,
so a player can agree, disagree, or notice something new.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from music21 import key as m21key, note as m21note, stream

from .score import Event, Piece, degree_of

DEGREE_NAMES = {1: "tonic", 2: "supertonic", 3: "mediant", 4: "subdominant",
                5: "dominant", 6: "submediant", 7: "leading note"}


@dataclass
class Phrase:
    n: int
    first: int  # event index of first note
    last: int  # event index of last note
    span_end: int  # last event index including trailing rests
    start_measure: int
    end_measure: int
    climax: int  # event index
    boundary_strength: float  # LBDM strength of the boundary that ends it (1.0 = end of piece)
    ending: str  # "close" | "half-close" | "open"
    local_key: str
    ending_text: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Finding:
    kind: str  # climax | cadence | trill | appoggiatura | long | leap | chromatic | sequence | repeat
    events: list[int]
    label: str
    detail: str
    phrase: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Analysis:
    boundary: list[float]  # LBDM strength per note-to-next-note interval, indexed by event
    phrases: list[Phrase]
    findings: list[Finding] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "boundary": self.boundary,
            "phrases": [p.to_dict() for p in self.phrases],
            "findings": [f.to_dict() for f in self.findings],
        }

    def of_kind(self, kind: str) -> list[Finding]:
        return [f for f in self.findings if f.kind == kind]


# ---------------------------------------------------------------------------
# Phrase segmentation: Local Boundary Detection Model (Cambouropoulos 2001)
# ---------------------------------------------------------------------------

def lbdm(notes: list[Event]) -> list[float]:
    """Boundary strength for each gap between consecutive notes (len = n-1)."""
    if len(notes) < 2:
        return []
    pitch = [abs(b.midi - a.midi) for a, b in zip(notes, notes[1:])]
    ioi = [b.onset - a.onset for a, b in zip(notes, notes[1:])]
    rest = [max(0.0, b.onset - (a.onset + a.dur)) for a, b in zip(notes, notes[1:])]

    def profile(x: list[float]) -> list[float]:
        def r(a: float, b: float) -> float:
            return abs(a - b) / (a + b) if a + b > 0 else 0.0

        s = []
        for k, v in enumerate(x):
            left = r(x[k - 1], v) if k > 0 else 0.0
            right = r(v, x[k + 1]) if k + 1 < len(x) else 0.0
            s.append(v * (left + right))
        top = max(s) or 1.0
        return [v / top for v in s]

    sp, si, sr = profile(pitch), profile(ioi), profile(rest)
    return [0.25 * a + 0.5 * b + 0.25 * c for a, b, c in zip(sp, si, sr)]


def segment(piece: Piece, strengths: list[float]) -> list[tuple[int, int]]:
    """Split the note sequence into phrase-sized units (positions in `notes`).

    Hard breaks at rests of a beat or more and at fermatas; then any unit longer
    than ~4 bars is split recursively at its strongest LBDM boundary, never
    leaving a fragment shorter than one bar.
    """
    notes = piece.notes
    n = len(notes)
    min_len = piece.bar_ql * (0.99 if piece.bar_ql >= 2 else 1.99)
    max_len = piece.bar_ql * (4 if piece.bar_ql <= 4 else 2) + 1e-6

    def span(a: int, b: int) -> float:  # inclusive note positions
        return notes[b].onset + notes[b].dur - notes[a].onset

    cuts = set()
    for k in range(n - 1):
        gap = notes[k + 1].onset - (notes[k].onset + notes[k].dur)
        if gap >= piece.beat_ql - 1e-6 or notes[k].fermata:
            cuts.add(k)

    def legal(a: int, k: int, b: int) -> bool:
        return span(a, k) >= min_len and span(k + 1, b) >= min_len

    units: list[tuple[int, int]] = []
    start = 0
    for k in sorted(cuts):
        if span(start, k) >= min_len / 2:
            units.append((start, k))
            start = k + 1
    units.append((start, n - 1))

    out: list[tuple[int, int]] = []
    stack = list(reversed(units))
    while stack:
        a, b = stack.pop()
        if span(a, b) <= max_len or b - a < 3:
            out.append((a, b))
            continue
        candidates = [k for k in range(a, b) if legal(a, k, b)]
        if not candidates:
            out.append((a, b))
            continue
        # Prefer strong boundaries; mildly prefer ones that land a new phrase
        # on or just before a strong beat, and ones near the middle.
        mid = (notes[a].onset + notes[b].onset) / 2

        def score(k: int) -> float:
            centre = 1 - min(1.0, abs(notes[k].onset - mid) / (span(a, b) or 1))
            return strengths[k] + 0.15 * notes[k].dur / piece.beat_ql + 0.1 * centre

        k = max(candidates, key=score)
        stack.append((k + 1, b))
        stack.append((a, k))
    return out


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------

def analyse(piece: Piece) -> Analysis:
    notes = piece.notes
    strengths = lbdm(notes)
    units = segment(piece, strengths)

    boundary = [0.0] * len(piece.events)
    for k, s in enumerate(strengths):
        boundary[notes[k].i] = round(s, 4)

    phrases: list[Phrase] = []
    findings: list[Finding] = []
    for n_, (a, b) in enumerate(units, start=1):
        seg = notes[a:b + 1]
        # Climax: highest note; ties broken by length, metric weight, then lateness.
        climax = max(seg, key=lambda e: (e.midi, e.dur, e.strength, e.onset))
        last = seg[-1]
        nxt_start = units[n_][0] if n_ < len(units) else None
        span_end = notes[nxt_start].i - 1 if nxt_start is not None else len(piece.events) - 1
        bstrength = 1.0 if b == len(notes) - 1 else strengths[b]
        lk = _local_key(piece, units, n_ - 1)
        ending, text = _ending(last, piece, lk)
        phrases.append(Phrase(
            n=n_, first=seg[0].i, last=last.i, span_end=span_end,
            start_measure=seg[0].measure, end_measure=last.measure,
            climax=climax.i, boundary_strength=round(bstrength, 3),
            ending=ending, ending_text=text, local_key=f"{_pn(lk.tonic.name)} {lk.mode}",
        ))
        if len(seg) >= 3:
            findings.append(Finding(
                "climax", [climax.i], f"Peak of phrase {n_}: {climax.name}",
                f"Highest note of the phrase (m. {climax.measure}, beat {climax.beat:g}). "
                "Where the line's energy points: arrive on it, hold it back, or pass through it?",
                n_,
            ))
        findings.append(Finding(
            "cadence", [last.i], f"Phrase {n_} ends: {ending}", text, n_,
        ))
        # Cadential trill: the note before a stepwise arrival at a close.
        if len(seg) >= 3 and ending in ("close", "half-close"):
            pen = seg[-2]
            step = pen.midi - last.midi
            if step in (1, 2, -1, -2) and pen.dur >= piece.beat_ql * 0.5 - 1e-6:
                findings.append(Finding(
                    "trill", [pen.i],
                    f"Cadential trill option on {pen.name} (m. {pen.measure})",
                    "Stepwise approach to a cadence on a note long enough to ornament. A trill "
                    "begun from the upper note is the standard 18th-century cadential grace "
                    "(Quantz 1752, ch. IX; L. Mozart 1756, ch. X); playing it plain is also a choice.",
                    n_,
                ))
        # Falling third into the final note: room for a passing appoggiatura.
        if len(seg) >= 2:
            pen = seg[-2]
            if pen.midi - last.midi in (3, 4) and last.dur >= piece.beat_ql - 1e-6:
                findings.append(Finding(
                    "appoggiatura", [pen.i, last.i],
                    f"Falling third into the cadence (m. {last.measure})",
                    "A falling third onto a held final note invites an added appoggiatura that "
                    "fills the gap (Quantz 1752, ch. VIII). Check the style and period before adding one.",
                    n_,
                ))

    for k, e in enumerate(notes):
        nxt = notes[k + 1] if k + 1 < len(notes) else None
        contiguous = nxt is not None and abs(nxt.onset - (e.onset + e.dur)) < 1e-6
        # Leaning pair / appoggiatura-like: stressed note resolving down by step to a weaker one.
        if (contiguous and e.midi - nxt.midi in (1, 2) and e.strength > nxt.strength
                and e.strength >= 0.5 and e.dur >= piece.beat_ql * 0.5 - 1e-6
                and (e.degree not in (1, 3, 5) or e.chromatic or e.dur > nxt.dur)):
            findings.append(Finding(
                "appoggiatura", [e.i, nxt.i],
                f"Leaning pair {e.name}→{nxt.name} (m. {e.measure})",
                "Stressed note falling by step onto a weaker beat: a sigh or appoggiatura figure. "
                "Period sources ask for weight on the first note and a softer, shorter release "
                "(L. Mozart 1756, ch. IX; Quantz 1752, ch. VIII).",
            ))
        # Long notes: room for messa di voce or vibrato as an ornament.
        if e.dur >= max(2 * piece.beat_ql, 1.5) and k < len(notes) - 1:
            findings.append(Finding(
                "long", [e.i], f"Long note {e.name} (m. {e.measure})",
                "A sustained note invites a shape of its own: messa di voce (swell and diminish; "
                "Geminiani 1751; Quantz 1752, ch. XIV), a steady tone, or vibrato as an ornament.",
            ))
        if nxt is not None and abs(nxt.midi - e.midi) >= 7 and contiguous:
            findings.append(Finding(
                "leap", [e.i, nxt.i], f"Leap {e.name}→{nxt.name} (m. {e.measure})",
                "A wide leap gives a choice of timing: take a little extra time to arrive "
                "(cf. KTH 'leap' rules, Friberg et al. 2006), or deliberately keep the pulse strict.",
            ))

    # Chromatic colour, one finding per bar.
    by_bar: dict[int, list[Event]] = {}
    for e in notes:
        if e.chromatic:
            by_bar.setdefault(e.measure, []).append(e)
    for bar, evs in by_bar.items():
        names = list(dict.fromkeys(e.name for e in evs))
        findings.append(Finding(
            "chromatic", [e.i for e in evs], f"Chromatic {'note' if len(names) == 1 else 'notes'} "
            f"{', '.join(names)} (m. {bar})",
            "Outside the prevailing key: a point of colour or tension, or a passing change of key. "
            "Lean into it, or let it pass lightly?",
        ))

    findings += _sequences(piece)

    # Attach phrase numbers to findings that lack them.
    def phrase_of(ev: int) -> int | None:
        for ph in phrases:
            if ph.first <= ev <= ph.span_end:
                return ph.n
        return None

    for f in findings:
        if f.phrase is None:
            f.phrase = phrase_of(f.events[0])
    findings.sort(key=lambda f: (piece.events[f.events[0]].onset, f.kind))
    return Analysis(boundary=boundary, phrases=phrases, findings=findings)


def _pn(s: str) -> str:
    return s.replace("-", "♭").replace("#", "♯")


def _local_key(piece: Piece, units: list[tuple[int, int]], k: int) -> m21key.Key:
    """Key of phrase k judged from the phrase plus its predecessor (where it modulates to)."""
    notes = piece.notes
    a = units[max(0, k - 1)][0]
    b = units[k][1]
    st = stream.Stream()
    for e in notes[a:b + 1]:
        n = m21note.Note(e.midi)
        n.quarterLength = max(e.dur, 0.25)
        st.append(n)
    try:
        found = st.analyze("key")
    except Exception:
        return piece.key_obj
    home = piece.key_obj
    # Only accept the local reading if it is reasonably confident; otherwise stay home.
    conf = float(getattr(found, "correlationCoefficient", 0) or 0)
    return found if conf >= 0.6 else home


def _ending(last: Event, piece: Piece, lk: m21key.Key) -> tuple[str, str]:
    held = last.dur >= piece.beat_ql - 1e-6
    deg = degree_of(last.midi % 12, lk)
    kname = f"{_pn(lk.tonic.name)} {lk.mode}"
    where = f"on {last.name} (m. {last.measure})"
    if deg == 1:
        return "close", f"Comes to rest on the tonic of {kname} {where}" + (": a strong close." if held else ", but only briefly.")
    if deg == 5:
        return "half-close", f"Pauses on the dominant of {kname} {where}: a question waiting for an answer."
    if deg is None:
        return "open", f"Ends on a note outside {kname} {where}: very open, or the harmony is moving."
    return "open", f"Ends on the {DEGREE_NAMES.get(deg, str(deg))} of {kname} {where}: suspended, so the line continues onward."


def _sequences(piece: Piece) -> list[Finding]:
    """Bar-to-bar repetition and transposed repetition (sequences)."""
    by_bar: dict[int, list[Event]] = {}
    for e in piece.notes:
        by_bar.setdefault(e.measure, []).append(e)
    bars = sorted(by_bar)

    def shape(ns: list[Event]) -> tuple:
        return (
            tuple(b.dnn - a.dnn for a, b in zip(ns, ns[1:])),
            tuple(round(x.onset - ns[0].onset, 3) for x in ns),
        )

    out: list[Finding] = []
    k = 0
    while k < len(bars) - 1:
        chain = [bars[k]]
        base = by_bar[bars[k]]
        if len(base) < 3:
            k += 1
            continue
        shift = None
        j = k + 1
        while j < len(bars) and bars[j] == chain[-1] + 1:
            cand = by_bar[bars[j]]
            if len(cand) != len(base) or shape(cand) != shape(base):
                break
            t = cand[0].dnn - by_bar[chain[-1]][0].dnn
            if shift is None:
                shift = t
            elif t != shift:
                break
            chain.append(bars[j])
            j += 1
        if len(chain) >= 2:
            evs = [e.i for b in chain for e in by_bar[b]]
            if shift == 0:
                out.append(Finding(
                    "repeat", evs, f"Repetition, mm. {chain[0]}–{chain[-1]}",
                    "The same bar comes back literally. An echo (second time softer) is the classic "
                    "Baroque answer; a growth in intensity or a varied repeat are others.",
                ))
            else:
                direction = "rising" if shift > 0 else "falling"
                out.append(Finding(
                    "sequence", evs, f"{direction.capitalize()} sequence, mm. {chain[0]}–{chain[-1]}",
                    f"The same figure is restated {len(chain)} times, {direction}. Build intensity link "
                    "by link (the rhetorical *gradatio*), terrace the dynamics, or play it evenly "
                    "and let the harmony speak.",
                ))
            k = j
        else:
            k += 1
    return out

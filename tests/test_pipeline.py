import json
from pathlib import Path

import pytest
from music21 import key

from florilegium.analysis import analyse
from florilegium.evaluate import align
from florilegium.pipeline import run
from florilegium.readings import all_readings
from florilegium.score import degree_of, load, upper_neighbor

EXAMPLE = Path(__file__).parent.parent / "examples" / "handel-lascia-voice.musicxml"


def test_degrees_in_minor_treat_raised_6_and_7_as_diatonic():
    fsharp_minor = key.Key("f#")
    assert degree_of(6, fsharp_minor) == 1  # F#
    assert degree_of(9, fsharp_minor) == 3  # A
    assert degree_of(1, fsharp_minor) == 5  # C#
    assert degree_of(5, fsharp_minor) == 7  # E# (raised 7th)
    assert degree_of(0, fsharp_minor) is None  # C natural: chromatic


def test_upper_neighbor_follows_the_key():
    c = key.Key("C")
    assert upper_neighbor(64, c) == 65  # E -> F (semitone)
    assert upper_neighbor(62, c) == 64  # D -> E (tone)
    a_minor = key.Key("a")
    assert upper_neighbor(68, a_minor) == 69  # G# -> A


@pytest.fixture(scope="module")
def handel():
    piece = load(EXAMPLE)
    return piece, analyse(piece)


def test_sections_and_meters_are_tracked(handel):
    piece, _ = handel
    assert "D major" in piece.key
    assert piece.time_signature == "4/4 → 3/4"
    assert piece.warnings == []  # a correct file must not trigger OMR warnings


def test_phrases_cover_every_note_once(handel):
    piece, an = handel
    covered = []
    for ph in an.phrases:
        covered += [e.i for e in piece.events[ph.first:ph.last + 1] if e.kind == "note"]
    assert covered == [e.i for e in piece.notes]


def test_readings_are_aligned_with_events(handel):
    piece, an = handel
    for r in all_readings(piece, an):
        for arr in (r.tempo, r.dyn, r.art, r.vib, r.swell, r.orn):
            assert len(arr) == len(piece.events)
        assert all(0 < t < 2 for t in r.tempo)
        assert all(0 <= d <= 1 for d in r.dyn)


def test_good_bad_note_pairs_keep_the_beat(handel):
    piece, an = handel
    r = next(r for r in all_readings(piece, an) if r.key == "rhetorical")
    ev = piece.events
    for a, b in zip(ev, ev[1:]):
        if r.tempo[a.i] == pytest.approx(0.94) and a.dur == b.dur:
            # performed length of the pair equals the written length
            assert a.dur / r.tempo[a.i] + b.dur / r.tempo[b.i] == pytest.approx(2 * a.dur, rel=1e-3)


def test_alignment_scoring():
    gt = [(60, 1.0), (62, 1.0), (64, 2.0)]
    assert align(gt, gt) == (3, 3, 3)
    p, r, both = align(gt, [(60, 1.0), (64, 2.0)])  # one note missed
    assert (p, both) == (2, 2)
    p, r, both = align(gt, [(60, 1.0), (63, 1.0), (64, 2.0)])  # one wrong pitch
    assert (p, r, both) == (2, 3, 2)


def test_end_to_end_report(tmp_path):
    report = run(EXAMPLE, tmp_path, bars=(13, 34), log=lambda *_: None)
    html = report.read_text()
    assert "__DATA__" not in html and "Phrase arch" in html
    data = json.loads((tmp_path / "analysis.json").read_text())
    notes = [e for e in data["events"] if e["kind"] == "note"]
    assert notes and all(e["vid"] for e in notes), "every note should link to the engraving"
    assert (tmp_path / "score.mei").read_text().lstrip().startswith("<?xml")
    assert len(list((tmp_path / "midi").glob("*.mid"))) == 4

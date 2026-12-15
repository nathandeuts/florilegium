"""OMR round-trip benchmark: known score → engraved page image → OMR → compare.

    uv run florilegium-eval                 # built-in public-domain test set
    uv run florilegium-eval --degrade       # also test scan-like degraded images

Scores are note-level, after aligning the two note sequences with edit
distance, so one missed note doesn't make everything after it "wrong":

    pitch    share of ground-truth notes recovered with the right pitch
    rhythm   share recovered with the right duration
    both     right pitch *and* duration
"""

from __future__ import annotations

import argparse
import io
import json
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import resvg_py
import verovio
from music21 import corpus, stream
from PIL import Image, ImageFilter

from . import omr
from .score import load

# (label, music21 corpus path, part index, bars)
TEST_SET = [
    ("Corelli Op. 3/1 Grave, violin I", "corelli/opus3no1/1grave", 0, (1, 12)),
    ("Handel, Lascia ch'io pianga (aria)", "handel/rinaldo/Lascia_chio_pianga", 0, (13, 28)),
    ("Mozart K. 155/ii, violin I", "mozart/k155/movement2", 0, (1, 12)),
    ("Haydn Op. 74/1/ii, violin I", "haydn/opus74no1/movement2", 0, (1, 12)),
    ("Beethoven Op. 18/1/ii, viola", "beethoven/opus18no1/movement2", 2, (1, 12)),
]


@dataclass
class Result:
    label: str
    n_gt: int
    n_omr: int
    pitch: float
    rhythm: float
    both: float
    seconds: float
    error: str | None = None


def excerpt_to_musicxml(corpus_path: str, part: int, bars: tuple[int, int], out: Path) -> Path:
    s = corpus.parse(corpus_path)
    p = s.parts[part].measures(bars[0], bars[1])
    # Remove lyrics so the page resembles an instrumental part.
    for n in p.recurse().notes:
        n.lyrics = []
    sc = stream.Score([p])
    sc.write("musicxml", str(out))
    return out


def engrave_page(xml: Path, png: Path, degrade: bool = False, seed: int = 0) -> Path:
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": 2100, "pageHeight": 2970, "scale": 45, "footer": "none",
                   "header": "none", "breaks": "auto", "adjustPageHeight": True})
    tk.loadFile(str(xml))
    svg = tk.renderToSVG(1)
    raw = resvg_py.svg_to_bytes(svg_string=svg, width=1800, background="white")
    img = Image.open(io.BytesIO(bytes(raw))).convert("L")
    if degrade:
        img = _degrade(img, seed)
    img.save(png)
    return png


def _degrade(img: Image.Image, seed: int) -> Image.Image:
    """Approximate a phone photo of a printed page: tilt, blur, uneven light, noise."""
    rng = np.random.default_rng(seed)
    img = img.rotate(float(rng.uniform(-1.2, 1.2)), resample=Image.BICUBIC, expand=True, fillcolor=255)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.9))
    a = np.asarray(img).astype(np.float32)
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    light = 0.82 + 0.18 * (xx / w) * (0.7 + 0.3 * yy / h)
    a = a * light + rng.normal(0, 7, a.shape)
    a = np.clip(a * 0.92 + 12, 0, 255).astype(np.uint8)  # paper is never pure white
    return Image.fromarray(a)


def note_tokens(path: Path) -> list[tuple[int, float]]:
    piece = load(path)
    return [(e.midi, round(e.dur, 3)) for e in piece.notes]


def align(gt: list[tuple[int, float]], hyp: list[tuple[int, float]]) -> tuple[int, int, int]:
    """Edit-distance alignment; returns (#pitch matches, #duration matches, #both) among aligned pairs."""
    n, m = len(gt), len(hyp)
    cost = np.zeros((n + 1, m + 1), dtype=np.float32)
    cost[:, 0] = np.arange(n + 1)
    cost[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            a, b = gt[i - 1], hyp[j - 1]
            sub = 0.0 if a == b else 0.5 if (a[0] == b[0] or a[1] == b[1]) else 1.0
            cost[i, j] = min(cost[i - 1, j] + 1, cost[i, j - 1] + 1, cost[i - 1, j - 1] + sub)
    i, j, p, r, both = n, m, 0, 0, 0
    while i > 0 and j > 0:
        a, b = gt[i - 1], hyp[j - 1]
        sub = 0.0 if a == b else 0.5 if (a[0] == b[0] or a[1] == b[1]) else 1.0
        if abs(cost[i, j] - (cost[i - 1, j - 1] + sub)) < 1e-6:
            p += a[0] == b[0]
            r += a[1] == b[1]
            both += a == b
            i, j = i - 1, j - 1
        elif abs(cost[i, j] - (cost[i - 1, j] + 1)) < 1e-6:
            i -= 1
        else:
            j -= 1
    return p, r, both


def run(degrade: bool, engine: str, keep: Path | None) -> list[Result]:
    results = []
    with tempfile.TemporaryDirectory() as td:
        root = keep or Path(td)
        root.mkdir(parents=True, exist_ok=True)
        for k, (label, cpath, part, bars) in enumerate(TEST_SET):
            name = f"{k + 1:02d}-{cpath.replace('/', '_')}{'-degraded' if degrade else ''}"
            xml = excerpt_to_musicxml(cpath, part, bars, root / f"{name}.musicxml")
            png = engrave_page(xml, root / f"{name}.png", degrade=degrade, seed=k)
            gt = note_tokens(xml)
            try:
                rec = omr.recognise(png, root / f"{name}-omr", engine=engine)
                hyp = note_tokens(rec.musicxml)
                p, r, b = align(gt, hyp)
                results.append(Result(label, len(gt), len(hyp), p / len(gt), r / len(gt), b / len(gt), rec.seconds))
            except Exception as exc:
                results.append(Result(label, len(gt), 0, 0, 0, 0, 0, error=str(exc).splitlines()[0][:120]))
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="florilegium-eval", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--degrade", action="store_true", help="simulate phone-photo conditions")
    ap.add_argument("--engine", default="homr", choices=["homr", "audiveris"])
    ap.add_argument("--keep", type=Path, help="keep the generated images and OMR output in this folder")
    ap.add_argument("--json", type=Path, help="also write results as JSON")
    a = ap.parse_args(argv)

    res = run(a.degrade, a.engine, a.keep)
    print(f"\nOMR round trip · engine={a.engine} · {'degraded (photo-like)' if a.degrade else 'clean'} images\n")
    print(f"{'excerpt':40} {'notes':>6} {'found':>6} {'pitch':>7} {'rhythm':>7} {'both':>7} {'secs':>6}")
    for r in res:
        if r.error:
            print(f"{r.label:40} {r.n_gt:6d}   FAILED: {r.error}")
            continue
        print(f"{r.label:40} {r.n_gt:6d} {r.n_omr:6d} {r.pitch:7.1%} {r.rhythm:7.1%} {r.both:7.1%} {r.seconds:6.1f}")
    ok = [r for r in res if not r.error]
    if ok:
        tot = sum(r.n_gt for r in ok)
        w = lambda f: sum(getattr(r, f) * r.n_gt for r in ok) / tot  # noqa: E731
        print(f"{'weighted mean':40} {tot:6d} {'':6} {w('pitch'):7.1%} {w('rhythm'):7.1%} {w('both'):7.1%}")
    if a.json:
        a.json.write_text(json.dumps([r.__dict__ for r in res], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

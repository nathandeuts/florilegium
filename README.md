# Florilegium

*A gathering of flowers: from a page of sheet music to interpretive options for the solo player.*

Florilegium is a working prototype that combines **optical music recognition (OMR)** and **music information retrieval (MIR)** to help solo instrumentalists explore choices of artistic expression in classical repertoire. Give it a photo or scan of a part, and it:

1. **reads the notation** (OMR → MusicXML, and an **MEI** encoding for use in digital-edition tools);
2. **analyses the solo line**: phrase units, the peak of each phrase, cadences judged against the local key, appoggiaturas and "sighs", long notes, leaps, chromatic colour, sequences and repetitions;
3. **builds contrasting interpretive readings** of the same notes, each with its reasoning and its sources;
4. **writes a self-contained report** (`index.html`, works offline) where you can see the analysis on the engraved score, **hear** each reading, scale its intensity, and compare the readings phrase by phrase.

The readings are not verdicts. They make the *decision points* in the music visible and audible, so the player can notice options, test them by ear, and choose.

## The readings

| Reading | What it does | Grounded in |
|---|---|---|
| **As written** | Strict tempo, printed dynamics only. The baseline that makes every decision in the others audible. | Palmer (1997) |
| **Phrase arch** | Each phrase grows towards its peak and relaxes after it, in tempo and volume; phrase-end broadening scaled by how final the ending is; runner-style final ritardando; legato with continuous vibrato. | Todd (1992); KTH rules (Friberg, Bresin & Sundberg 2006); Friberg & Sundberg (1999) |
| **Rhetorical (18th-century)** | Shaping from inside the bar: "good" notes slightly weighted and lengthened (the beat stays steady), appoggiaturas leaned on and released, messa di voce on long notes, non-legato outside slurs, echoes on repetitions, *gradatio* through sequences, cadential trills from the upper note, vibrato only as an ornament. | Quantz (1752) ch. VIII, IX, XI, XIV; L. Mozart (1756) ch. V, VII, IX–XII; Geminiani (1751); Brown (1999) |
| **Held back** | A counter-reading: peaks arrive softly, without vibrato, and are given *time* rather than volume; phrases flow on instead of broadening. Useful for testing whether the "obvious" shaping is really the one you want. | Experimental contrast |

## Quick start

Requires [uv](https://docs.astral.sh/uv/). The OMR models (~150 MB) download on first use.

```sh
git clone https://github.com/nathandeuts/florilegium && cd florilegium
uv sync

# A photo or scan of a part (PNG/JPG/TIFF/PDF):
uv run florilegium examples/kreutzer-etude-2-gallica.jpg --bars 5-39 --open

# Or a symbolic score (MusicXML/MXL/MEI/Humdrum), which skips OMR:
uv run florilegium examples/handel-lascia-voice.musicxml --open
```

Options: `--part N` (which part is the solo line in a multi-part score), `--bars A-B` (e.g. skip the end of the previous piece at the top of a page), `--bpm X` (starting tempo), `--engine audiveris` (if Audiveris is installed), `-o DIR`.

Output folder: `index.html` (the report), `score.mei`, `score.musicxml`, `analysis.json`, and `midi/<reading>.mid` (expressive MIDI for each reading, to use in a notation program or DAW).

### In the report

- **Reading buttons, Play, Tempo, Intensity**: intensity scales every expressive deviation (0 = deadpan, 2 = exaggerated). Space bar plays or stops. Click any note to play from there.
- **Layer chips** toggle the analysis overlays: phrase arcs, peaks, phrase ends (‖ close, | half-close, › open), trill options, appoggiaturas, long notes, leaps, chromatic notes, sequences.
- **Decision points**: one card per phrase. Play that phrase in each reading back to back, read what each reading decided and why, and click a finding to see it in the score.
- **Things to check in the transcription**: bars whose rhythm doesn't add up, the usual sign of an OMR error. Compare them with the original page (embedded at the bottom of the score).

## How well does the OMR read?

The OMR engine is [homr](https://github.com/liebharc/homr) (open source, runs on a laptop CPU). There's a built-in round-trip benchmark: known public-domain scores are engraved, rasterised, read back and compared note by note.

```sh
uv run florilegium-eval            # clean engraved pages
uv run florilegium-eval --degrade  # tilted, blurred, unevenly lit, noisy "phone photo" pages
```

| Test (Dec 2026, homr 1.0) | Notes | Pitch | Rhythm |
|---|---|---|---|
| Clean modern engraving: Corelli, Handel, Mozart, Haydn, Beethoven (viola, alto clef) | 271 | 100% | 100% |
| Same pages, photo-like degradation | 271 | 100% | 100% |
| **Real scan**: Kreutzer, *Étude ou caprice* no. 2, early-19th-c. print (BnF/Gallica) | 308 | mostly right | rhythm errors in most bars |

In short: **modern editions are read reliably; old prints are not yet.** On the Kreutzer scan the pitches and contour are largely right, but grace notes are read as full notes and the faded first system gives a nonsense time signature. The report flags every bar whose rhythm doesn't add up, so you can see where to distrust it. The practical workflow for old sources is to **correct the MusicXML** in MuseScore (free), then run Florilegium on the corrected file.

## How it works

```
image ──homr──▶ MusicXML ──music21──▶ events ──▶ analysis ──▶ readings ──▶ report
                    └──────Verovio──▶ SVG engraving + MEI     (MIDI, JSON)
```

| Module | Role |
|---|---|
| `omr.py` | Pluggable OMR engines (homr, Audiveris); symbolic files pass through. |
| `score.py` | Solo line as a flat event list (ties merged, chords → top note); key per key-signature section; meter per bar; composer's dynamics, slurs and articulations; OMR sanity checks. |
| `analysis.py` | Phrase segmentation with the Local Boundary Detection Model (Cambouropoulos 2001) under bar-length constraints; phrase peaks; cadences against a windowed local key; appoggiaturas, long notes, leaps, chromaticism; bar-level sequences and repetitions by scale step. |
| `readings.py` | Interpretive readings as per-note tempo, dynamics, articulation, vibrato, messa di voce and ornaments, with the reasoning for each choice. |
| `render.py` | Verovio engraving and MEI export; links each note to its engraved element; expressive MIDI. |
| `templates/report.html` | The report: score overlays, WebAudio playback (with vibrato, swells and trills), reading curves, decision cards. |
| `evaluate.py` | OMR round-trip benchmark. |

```sh
uv run pytest   # tests
```

## Known limitations

- The analysis reads the **solo line alone**: no harmony from an accompaniment yet, so cadences and appoggiaturas are inferred melodically.
- Phrase units are candidates from a perceptual model, not a formal analysis; slurs and text (e.g. *dolce*) are not yet used for phrasing.
- The playback timbre is a simple synthesized string sound, meant for comparing shapes rather than for beauty.
- Only one page per run; no multi-page PDFs yet.

## Directions

- **Your own reading**: mark choices in the report and save them into the MEI (`<annot>`, `<dynam>`, `<hairpin>`, `<choice>`), so a personal interpretation becomes an encoded, shareable layer on the edition, in the spirit of MELD-style linked annotations.
- **Recordings as texts**: align recordings to the score (audio-to-score alignment) and place real performances' tempo and dynamic curves next to the readings.
- **Treatise links**: tie findings to passages in digitised treatises (Quantz, L. Mozart, Geminiani, Tartini), so each choice points to its sources.
- **Accompaniment-aware analysis**: use the bass or piano part when present.
- **Old-print OMR**: Audiveris as a second engine, and fine-tuning on historical engravings.

## References

- Brown, C. (1999). *Classical and Romantic Performing Practice 1750–1900*. Oxford University Press.
- Cambouropoulos, E. (2001). The Local Boundary Detection Model (LBDM) and its application in the study of expressive timing. *Proc. ICMC*.
- Friberg, A., Bresin, R., & Sundberg, J. (2006). Overview of the KTH rule system for musical performance. *Advances in Cognitive Psychology* 2(2–3).
- Friberg, A., & Sundberg, J. (1999). Does music performance allude to locomotion? A model of final ritardandi derived from measurements of stopping runners. *JASA* 105(3).
- Geminiani, F. (1751). *The Art of Playing on the Violin*.
- Mozart, L. (1756). *Versuch einer gründlichen Violinschule*.
- Palmer, C. (1997). Music performance. *Annual Review of Psychology* 48.
- Quantz, J. J. (1752). *Versuch einer Anweisung die Flöte traversiere zu spielen*.
- Todd, N. P. McA. (1992). The dynamics of dynamics: a model of musical expression. *JASA* 91(6).

Built on [homr](https://github.com/liebharc/homr), [music21](https://web.mit.edu/music21/), [Verovio](https://www.verovio.org/) and [MEI](https://music-encoding.org/).

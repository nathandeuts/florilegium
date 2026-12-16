# Florilegium: a concept document

**From notated text to interpretive options: sources, approach and evaluation of the v0.1 prototype**

Version 0.1 · 16 December 2026 · Prepared by Claude (Claude Code, Anthropic) from the project initiator's notes and library, for revision by the initiator.
Companion to the code at tag/commit `33b0e05` (`main`).

---

## Abstract

Florilegium is a project with the objective of helping solo musicians explore artistic possibilities. Notes and markings on a page afford artistic opportunities. The first prototype was build in a single coding session by Claude running on auto in the terminal. The prototype takes a page of classical sheet music for a solo instrument, recognises its notation (optical music recognition, OMR), encodes it (MusicXML, MEI), analyses the melodic line with symbolic music-information-retrieval (MIR) methods, and offers the player several contrasting, audible *readings* of the same notes, each with its reasoning and sources. This document has three aims. First, it traces the project's direction back to its origins in the initiator's own notes and library, so that any later change can be checked against the reasoning that motivated it. Second, it describes the approach taken in the v0.1 build and the specific choices made. Third, it evaluates that approach: technically, against the literature, and against the notes' own critical commitments, several of which the prototype only partly honours. The central claim is that the prototype carries out a defensible reading of the notes' main idea: digital texts should widen a performer's perception of *what a score affords*, not prescribe a correct performance. The evaluation identifies four tensions that should guide the next phase: the fragility of OMR on historical prints, a still score-centred ("work-centred") design, a visual bias in a tool meant to train listening, and the risk of reproducing the very "correctness" the notes criticise.

---

## 1. Purpose and scope

In a medieval *florilegium* a compiler gathered "fine extracts from the body of a larger work" (LQ *Apr 5th, 2026* › opening; KD *1_feeling_my_way.md* › Home page). The name fits a tool whose job is to gather, from a score, the places where interpretive choices lie, and to set those choices beside one another.

The initiator describes the project as a meeting point of artistic research, historically informed performance (HIP) and digital humanities. The writing is from the standpoint of "first and foremost a musician and performer with a mixed methods (largely qualitative) research background and a pragmatist worldview" (LQ *Apr 5th, 2026* › Feeling out (and learning to inhabit) a new discipline). The request that produced v0.1 was for "a working MIR, OMR prototype that works with classical sheet music images to help solo instrumentalists explore options for artistic expression". The present document is the "backtrace" the initiator asked for: an ordered account of the inspirations behind the approach and an assessment of how well the build serves them.

Scope: the solo melodic line in notated Western art music c. 1700–1900, read from images or symbolic files. Ensemble analysis, accompaniment, improvisation and non-notated traditions are out of scope for v0.1, although §5.3 argues that the last of these matters for the project's broader aims.

## 2. Sources and how they are cited

### 2.1 Provenance markers

Every source in the reference list carries one of three provenance markers. This is the main tool for backtracing:

- **[B] Build.** Read and drawn on while building v0.1 (15 December 2026).
- **[C] Convergent.** Found in the initiator's notes or library while writing this document (16 December 2026). It did *not* shape the build, but it bears on it, by confirming, qualifying or contradicting a choice.
- **[G] General.** Drawn from Claude's general knowledge of the literature and **not found in the initiator's library**. These should be checked against the primary source before being cited externally. Chapter numbers for the eighteenth-century treatises are in this category.

### 2.2 The initiator's notes

The notes are cited with sigla and locations:

- **LQ**: the Logseq *database* graph `~/logseq/graphs/Florilegium` (`db.sqlite`; last edited 14 December 2026). This is the canonical, current version of the notes. Citations give the page and then the heading path, e.g. LQ *Apr 5th, 2026* › Graininess vs granularity. The relevant pages are *Apr 5th, 2026* (≈7,900 words, the main essay-in-progress), *MIR tools* (≈1,700 words), *Dec 14th, 2026* (OMR projects to watch) and *References*.
  An older markdown export at `~/Documents/Florilegium` (journals/2026_04_05.md, pages/MIR tools.md) is a backup. **During the build only this backup was read.** Its content matches the database graph except for links and the *Dec 14th, 2026* page, which exists only in the database graph and was not seen until this document was written.
- **KD**: topical drafts in `~/kDrive3TB/Docs/florilegium/papers/`, cited by filename and heading (e.g. KD *performance_assessment.md* › Breakout activity with George Waddell). Much of LQ *Apr 5th, 2026* consolidates these drafts.

### 2.3 The initiator's library

- `~/kDrive3TB/Docs/florilegium/literature/`: 26 PDFs, including 17 chapter files of Brown (1999). Cited by filename.
- **Zotero**, collection *Music* (46 items) and sub-collections *Music / OMR*, *Music / artistic research* and *Music / encoding*, together with the related collections *digital editions* and *affordances*. These were read from a read-only copy of `~/Zotero/zotero.sqlite` taken on 16 December 2026, because the Zotero connector was unavailable in this session. Items are cited by Zotero key and storage path (`~/Zotero/storage/<attachment-key>/…`).

For most library items only the title page, abstract or table of contents was read for this document. Where a claim rests on more than that, the text says so.

---

## 3. Intellectual lineage: what the notes ask for

This section reconstructs, in order of dependency, the ideas in the notes that the prototype tries to put into practice. Each subsection ends with the design principle drawn from it.

### 3.1 The performer as artistic researcher in a text-based tradition

The foundational claim is that common-practice classical music is "better understood as a written heritage, with signs in written music remaining ambiguous and subject to better understanding as evidence emerges" (LQ *Apr 5th, 2026* › Bringing in [colonialism]; KD *decolonising_classical.md* › We are all colonised). Performers become artistic researchers "when they combine types of knowledge, e.g., melodic and harmonic analysis, music history, geographical and cultural context, HIP conventions and research" (LQ *Apr 5th, 2026* › On the potentials of (digital) texts). The notes separate early music as *exploration* from early music as *authenticity*: "taking the term 'authenticity' away and making it clear that early music is … about artistic exploration and research" (LQ *Apr 5th, 2026* › The networked (relational) situation in western music performance).

Gundersen's essay on HIP and artistic research, in the initiator's library, states the same tension with a telling anecdote. Asked why his held notes fluctuated, Frans Brüggen first declined historical justification ("We did it because we felt the whole piece was kind of melting"), then invoked history a moment later about acoustics. Gundersen calls this the "slightly schizophrenic state of HIP: Do we make our choices based on what history tells us, or based on what we find artistically [convincing]?" (Gundersen 2016–17, pp. 1–2) [C].

The notes place the decisive moment at an advanced stage of training. There, "it becomes a matter of bringing in your ideas, personality, enthusiasm for artistic discovery. How to develop approaches and tools to encourage this?" (LQ *Apr 5th, 2026* › An inclusive rationale for tech in music › Problematisation). They are explicit that technology should complement master–apprentice transmission, not replace it: "The claim that texts and digitally linked data can do all the work is obviously an exaggeration, but also claims that traditional conservatory systems … [are sufficient are] false. Need to combine them" (LQ *Apr 5th, 2026* › Working with affordances and perception).

**Design principle 1.** The tool offers *several defensible options with their reasons*, some historical and some frankly artistic. It does not offer a single "correct" rendering, and it is meant for advanced players working alongside, not instead of, teachers.

### 3.2 Access, minimal computing and the encoded edition

The *MIR tools* page is the most directly technical of the notes. It defines accessibility as "not only open and free from IPR, so non-proprietary tools", but also a "level of entry … [that] does not require specialised computer science knowledge, although they should be open ended and extensible". It adopts the "minimal computing" philosophy of Saccomano and Ermolaev (2020), meaning "low entry cost and expertise, using what is already available" (LQ *MIR tools* › Digital tools focused on artistic research and performance) [B].

It chooses MEI over MusicXML because MEI "provides greater affordances for encoding semantically and structurally rich metadata … as well as the ability to identify relationships between music notation and digital images or recordings" (LQ *MIR tools* › MEI) [B]. It names Verovio as the rendering front end ("you can grab something and search for it in a dynamic way") and Meico as a converter (LQ *MIR tools* › Meico; › Other example) [B]. It also names MELD as a framework for "scholarly, performative, and discursive score annotations" (Weigl et al., cited in LQ *MIR tools* › MELD) [B].

The digital Leopold Mozart *Violinschule* edition, which encodes text and notation "as co-equal parts", together with MEI's `<choice>` element for variants, provides the model of an edition that can be "upgraded" later (LQ *MIR tools* › Example 1: Leopold Mozart) [B].

The notes extend "access" beyond downloading a PDF: "having tools to help work with sources … access to a larger and more complex knowledge base". They add an insight credited to the leader of the Tasso project: "**Access can also refer to usability, so listening is hugely important**" (LQ *Apr 5th, 2026* › Access; KD *public_data.md* › Access) [B]. They also observe that digital editions such as MoVi and CRIM do not make it easy to *play* from the score, citing Wiering et al.'s multidimensional model of digital critical editions (LQ ibid.; Zotero 2BSFVWXV) [C]. Finally, a short entry under resources identifies a need to "encode and annotate performance instructions", in the manner of annotated conductors' scores (LQ *Apr 5th, 2026* › Resources that may be of interest for music performance) [B].

**Design principle 2.** Open tools only (MEI, Verovio, music21, open OMR). An output that works offline and can be both listened to and read. Encoding is the long-term substrate on which a player's choices can eventually be recorded.

### 3.3 Perception, affordances and granularity

The notes treat expressive possibility as a matter of *perception*. "Affordances are clues in an environment that indicate possibilities for action. For example, a sign on a score can take on specific meanings in relation to transmission of rules for execution in performance. Our perception of the environment is shaped by learning" (LQ *Apr 5th, 2026* › Working with affordances and perception) [B]. A later passage makes this the core of the project: "Potential is in the perception and action on the object represented to the senses. New uses … are brought out in the process of linking information to an already existing object" (KD *Perception.md* › Potentials as brought out through revised look at perception and affordances; LQ *Apr 5th, 2026* › same heading) [B/C].

The initiator's Zotero library supports this line of thought:
- Windsor and de Bézenac (2012), *Music and affordances* (Zotero 7BJAVNHH).
- McGrenere and Ho's clarification of the concept (Zotero CNFPTHZY).
- An AVANT special issue on affordances (Zotero 7GUBCGTJ).
- Kimmel and Groth's work on affordances and creativity in craft practice (2023; 2024; Zotero 2JMWNZY5, RHPF3945) [C].

A second idea is *granularity*. "When can more granularity (in the data) compete with or rival human perceptive capacities? When can it complement them?" The notes use granular synthesis, with time and frequency independently manipulable, as a metaphor for isolating "instances of musical time or frequency … to help our perception and cognition of music" (LQ *Apr 5th, 2026* › Graininess vs granularity; KD *graininess.md*) [B].

The notes also name the targets of a perceptual training tool: "things that happen fast; things that must happen together; things that may be practically inaudible to the musician" (LQ *Apr 5th, 2026* › Perception/cognition and a new place for tech in musical training) [C].

**Design principle 3.** The analysis should present *affordances*: places in the score where a choice is available, and the evidence that it is. It should not present verdicts. Resolution should be note-level, with the depth of each effect under the player's control.

### 3.4 Critical commitments: correctness, evaluation, decolonisation, technocracy

Four critical threads run through the notes. They set the standard against which §5.3 judges the prototype.

1. **Against correctness.** Teachers "regularly encourage what is collectively held to be 'correct' interpretation", an outcome of vertical transmission "where individual artistic research or exploration is not encouraged" (LQ *Apr 5th, 2026* › Access in musicianship development) [B]. The conference notes record the principle "*Inspiration vs manipulation*": a teacher "should try to inspire an outcome … rather than manipulate, as in telling student what is right or wrong" (KD *performance_assessment.md* › Gary MacPherson) [B].
2. **On evaluation and the senses.** MacPherson's talk stresses that "vision desensitises our listening because of its dominance" (KD *performance_assessment.md* › Non-musical factors) [B]. The panel worried that technology might "make music into something it's not" by "reducing technique to simple variables that can be displayed on the screen and viewed on the score". It also imagined "taking feedback and writing it directly to the score" (ibid. › final thoughts panel › Waddell) [B]. Relatedly, Waddell, Perkins and Williamon's *Evaluation Simulator* is in the library (Zotero A3T4WI5W) [C].
3. **Decolonising the record.** Because "documentary sources are overwhelmingly located in Europe", performance practice "has been largely confined to the West", and students elsewhere "must still make the physical journey" (LQ *Apr 5th, 2026* › Bringing in [colonialism]). The notes add that "valuation of different knowledges in situations of competition" is an obstacle (ibid. › Development thinking …) [B]. In the library, Shelemay (2001) on an ethnomusicology of the early-music movement, Nooshin (2011) on the ethnomusicology of Western art music, and Schuiling (2019) on "notation cultures" support this thread (Zotero ZU55LPNJ, 8IRBH8D4, TF3I4GNJ) [C].
4. **Against technocracy.** In the context of ecological data, the notes remind themselves to "go back to critique of technocratic/engineering-motivated action", immediately followed by "Trying to take the human out of the loop" (LQ *Apr 5th, 2026* › Secondary data issues › Theory on participatory action) [C]. The note concerns biodiversity governance, not music. It applies here by analogy, and it is the right warning for a project that automates reading and proposes interpretations.

The notes also take up Dahlhaus's "primacy of works" and Small's critique of performance as a "one-way street" from composer to listener (LQ *Apr 5th, 2026* › Thoughts for dealing with the primacy of works; KD *graininess.md*) [B]. In the same spirit they recommend Cook's *Beyond the Score* (2014) and Fabian, Timmers and Schubert's *Expressiveness in Music Performance* (2014) (LQ *References*; KD *Perception.md* › Additional reading) [B].

**Design principle 4.** Keep the human in the loop at every stage: checking the transcription, choosing among readings, and eventually authoring a reading of their own. Make listening, not looking, the primary channel. Treat the sources of authority as plural and situated.

---

## 4. The approach as built (v0.1)

### 4.1 Pipeline

v0.1 is a Python package (`src/florilegium/`) with a command-line entry point. It produces a single self-contained HTML report per input:

```
image ─OMR─▶ MusicXML ─music21─▶ event list ─▶ analysis ─▶ readings ─▶ report (HTML)
                 └────Verovio────▶ SVG engraving + MEI            + expressive MIDI, JSON
```

The *event list* is the solo line flattened to notes and rests (ties merged; chords reduced to their top note). Each event carries its metrical weight, scale degree in the locally prevailing key, slur role, articulation and the composer's dynamic level. Every later stage works on this list, and each event is linked to its element in the Verovio engraving so that analysis and playback can be shown on the score.

### 4.2 Optical music recognition

The OMR engine is homr, an open-source transformer system that runs on a laptop CPU [B]. Audiveris is supported through an adapter but was not installed for v0.1. homr was chosen during the build on the grounds of openness, ease of installation and recent activity. It turns out that the initiator had independently listed homr two days earlier among "Projects to watch", together with Legato, the Sheet Music Transformer (SMT) and KobiMusic's *copista* models (LQ *Dec 14th, 2026* › Projects to watch) [C]. The same page points to the OMR research community: Jan Hajič jr. at ÚFAL Prague, omr-research.github.io, and the WoRMS 2026 workshop (ibid. › People and groups; › Resources; › Events) [C].

The surveys of the field (Calvo-Zaragoza, Hajič and Pacha 2020) [G] distinguish OMR on clean engraved scores, which is largely solved for monophonic material, from OMR on historical prints and manuscripts, which is not. v0.1 adds two safeguards that follow from design principle 4. First, a bar-duration check flags every measure whose contents do not add up to its time signature, the commonest symptom of OMR error. Second, the original image is embedded in the report for comparison. A `--bars` option lets the player cut away the end of a previous piece at the top of a page.

### 4.3 Encoding

music21 (Cuthbert and Ariza 2010) [G] parses the OMR output. Verovio (Pugin, Zitellini and Roland 2014) [G] engraves the solo part and exports MEI. This follows the *MIR tools* page directly (§3.2) [B]. MEI is, however, currently an *export*, not the working representation. The analysis runs on music21 objects, and the readings live in JSON. §5.3 returns to this gap.

### 4.4 Analysis: locating affordances

The analysis module describes itself as finding "the places where a choice lives" (`analysis.py`, module docstring). It is the operational form of design principle 3.

- **Phrase units.** The Local Boundary Detection Model (Cambouropoulos 2001) [G] scores each gap between notes by changes in pitch interval, inter-onset interval and rest. Units are formed by hard breaks at rests and fermatas, then by recursively splitting anything longer than about four bars at its strongest boundary, never leaving a fragment shorter than a bar. They are labelled "suggested phrase units".
- **Phrase peaks.** The highest note of each unit, with ties broken by duration, metrical weight and position.
- **Cadences and local key.** Each phrase ending is classified as a close, a half-close or open against a *local* key, estimated from the phrase and its predecessor. Without this, the B section of Handel's *Lascia ch'io pianga* would be described as "ending on the mediant of D major", where a musician hears a close in F♯ minor. Key-finding uses music21's default: Krumhansl–Schmuckler correlation with Aarden–Essen key profiles [G]. Raised sixth and seventh degrees in minor count as diatonic. During the build it emerged that music21's `Key.getScale()` returns a minor key's pitches starting from the relative major. Scale degrees are therefore computed from interval patterns, and a regression test guards this.
- **Local figures.** Leaning pairs (a metrically strong note falling by step onto a weaker one: possible appoggiaturas or sighs), long notes (candidates for messa di voce), wide leaps, chromatic notes (grouped per bar), cadential trill opportunities and falling-third cadential approaches.
- **Repetition.** Bar-to-bar literal repetition and sequences, compared by *scale step* rather than semitone, so that diatonic sequences are recognised.

### 4.5 Readings: contrasting hypotheses made audible

Each reading turns the analysis into per-note tempo multipliers, dynamics, articulation, vibrato, messa di voce and ornaments, plus a list of the choices it made, in words.

| Reading | Main moves | Grounding |
|---|---|---|
| As written | Strict tempo, printed dynamics; a reference, not a recommendation | Palmer 1997 [G] |
| Phrase arch | Dynamics and tempo rise to each phrase peak and relax after it; phrase-end broadening scaled by boundary strength and cadence type; final ritardando modelled on a runner stopping; legato with continuous vibrato | Todd 1992; Friberg, Bresin and Sundberg 2006; Friberg and Sundberg 1999 [G] |
| Rhetorical (18th c.) | Metrical "good" notes weighted and slightly lengthened, with the time returned within the beat; appoggiaturas leaned on and released; messa di voce on long notes; non-legato outside slurs; echoes on repetition; *gradatio* through sequences; cadential trills from the upper note; vibrato only as ornament | Quantz 1752; L. Mozart 1756; Geminiani 1751 [G for chapter numbers]; Brown 1999 [B: title; C: chapter content] |
| Held back | Peaks arrive softly and without vibrato, and are given time rather than volume; phrase ends flow on | Deliberately artistic counter-reading |

The selection of treatise authors traces to the initiator's literature folder. That folder holds Grove articles on Quantz, Geminiani and Muffat, as well as Brown's *Classical and Romantic Performing Practice 1750–1900*, and the notes discuss the Leopold Mozart digital edition [B]. The specific chapter attributions in the code (e.g. Quantz ch. VIII on appoggiaturas, ch. XI on good and bad notes, ch. XIV on the Adagio) are Claude's general knowledge [G] and were not checked against the treatises.

The "Held back" reading is a deliberate echo of the Brüggen position described by Gundersen (§3.1). It is offered as a reasoned *artistic* choice without historical warrant, so that the player has to decide which kind of justification they are relying on.

### 4.6 The report

The report is a single offline HTML file:
- Verovio engraving with toggleable overlays: phrase arcs, peaks, cadence marks, "tr?" trill suggestions and coloured figure types.
- Browser-synthesised playback of any reading. A simple string-like voice renders vibrato, swells and trills, and the score highlights the note being played.
- An **intensity** slider that scales every deviation from 0 (deadpan) to 2 (exaggerated), and a tempo slider.
- "Decision cards", one per phrase, which play the same phrase in each reading and list each reading's choices with sources.

Expressive MIDI files, MEI, MusicXML and the analysis as JSON can be downloaded.

---

## 5. Evaluation

### 5.1 Technical results

**OMR.** A round-trip benchmark (`florilegium-eval`) engraves known public-domain excerpts, rasterises them, recognises them and aligns the result with the source by edit distance. The excerpts are Corelli Op. 3/1, Handel, Mozart K. 155, Haydn Op. 74/1, and the viola part of Beethoven Op. 18/1 in alto clef: 271 notes in all.

- **Clean engraved pages:** 100% pitch and rhythm accuracy.
- **Simulated photo conditions** (tilt, blur, uneven light, noise): also 100%.

This result must be read narrowly. The test images were engraved by Verovio, which is close to the data OMR models are trained on, so they test the *pipeline* more than OMR in the wild.

**Real scans.** Two scans of public-domain editions from BnF/Gallica via Wikimedia Commons were tested:

- **Kreutzer, *Étude ou caprice* no. 2** (early 19th-century print; foxing, a torn margin, grace notes, 8va lines). Pitches and contour were largely right, but grace notes were read as full notes, the first system's time signature was misread as 23/16, and every one of bars 5–39 failed the duration check.
- **Rode, Caprices, ed. Capet** (c. 1900; dense fingerings). 19 of 31 bars failed, and the reading included an impossible C2 for violin.

The duration check caught every problem it was designed to catch. It cannot detect wrong pitches inside a bar of correct length.

**Analysis and readings.** Eight unit tests cover the following:
- scale degrees in minor keys;
- diatonic upper neighbours for trills;
- tracking of key and metre changes, using the Handel aria's 4/4 → 3/4 change;
- complete phrase coverage;
- alignment of the reading arrays with the event list;
- that "good-note" lengthening preserves the beat;
- the OMR alignment metric;
- an end-to-end report.

Musical validity has not been assessed by players. That is the most important missing evaluation (§6).

### 5.2 Against the literature

**Computational models of expressive performance.** Cancino-Chacón, Grachten, Goebl and Widmer (2018) define such models as "attempts at codifying hypotheses about expressive performance in terms of mathematical formulas or computer programs", which can serve "to systematically study certain hypotheses" or "as tools to generate … performances, in artistic or educational contexts" (Zotero HMF4UPVP, p. 1) [C]. v0.1 is in the second, educational category, and it uses *rule-based* rather than data-driven models. That is a defensible choice for a tool whose point is transparency: each choice can be stated in a sentence and traced to a source. The cost is that the rules are coarse. Widmer and Goebl's earlier state-of-the-art review (2004; Zotero 9KVKKVP6) [C] and the KTH rule system [G] show how much finer, and more interacting, real expressive timing is. Data from performance databases such as CrestMuse (Hashida, Matsui and Katayose 2008; Zotero HJQ2KPJ4) [C] could later calibrate the readings without hiding their logic.

**The history of performing practice.** The abstracts of Brown's chapters in the initiator's library line up closely with the analysis and the Rhetorical reading [C]:
- *Accentuation in Practice* (ch. 3) lists the notational features that imply accent: "slurs, dissonant or chromatic notes, high or low pitch, long notes, syncopation, beaming, final notes … varying accentuation on the repetition of a figure". Five of these seven are detected in v0.1 (slurs, chromatic notes, high pitch, long notes, repetition). *Dissonance* cannot be detected from a solo line without harmony, and *syncopation* and *beaming* are not modelled.
- *Tempo Modification* (ch. 12) distinguishes arbitrary changes of speed from "redistributing note values within a fundamentally constant tempo", which Brown identifies as tempo rubato. The Rhetorical reading's beat-preserving good/bad-note inflection is a simple case of the second kind.
- *Vibrato* (ch. 15) documents how radically attitudes to vibrato changed after the nineteenth century, and the ornamental and pulsation-like forms of "wavering".

This last point exposes a weakness. The "Phrase arch" reading is labelled "the mainstream modern approach" and uses continuous vibrato. That is a twentieth-century norm presented as if it were neutral. It should be labelled as historically situated, just as the Rhetorical reading is. Brown's chapters on *String Bowing* (ch. 8) and *Articulation and Phrasing* (ch. 5) suggest that the uniform non-legato of the Rhetorical reading is also too simple for a string player, since bow stroke and bow division vary with period, place and school. (Chapters 14 and 17 of the Brown files could not be opened; see §7.)

**Expressiveness as a historical and cultural category.** The initiator's notes cite Fabian (2017), "Historical and cultural dimensions of interpretation and performance [are] largely ignored by empirical and cognitive investigations", and expressiveness is "a value-laden aesthetic category" with "changing norms" (LQ *Apr 5th, 2026* › Cognition or perception) [B]. The source is Fabian's chapter "Performing Music: Written Traditions" (ch. 23, p. 277) in Ashley and Timmers' *Routledge Companion to Music Cognition* (2017). That book is in `literature/` [C]. In the same volume, Large's opening chapter, "Music from the Air to the Brain and Body", is the "Large, 2017" of the notes [C]. Fabian's monograph on Bach's solo violin works (2015; Zotero QZ8DGX5I) [C] is the nearest model for what Florilegium could become: a musicology of performance grounded in a string repertoire and in many recorded interpretations. v0.1 responds to Fabian's critique by presenting readings as *historically situated* and plural. It does not yet meet her standard of evidence, which comes from recordings and not from treatises and models alone.

**How performers decide.** Bangert, Schubert and Fabian (2014; Zotero W7HXICNE) [C] model musical decision-making as a spiral between intuitive (Type 1) and deliberate (Type 2) processes. Deliberate decisions "gradually become automatic", and "as a performer examines more issues or reconsiders decisions, the spiral motion toward the deliberate side and back to the intuitive is repeated indefinitely". The decision cards serve the *deliberate* turn of that spiral well. Nothing in v0.1 supports the return to intuition: playing, listening without visual analysis, and letting a choice settle. That is a concrete design gap (§6).

**Encoding performance data.** Devaney (2020; Zotero 3JQJF6BS) [C] argues for encoding human performance and response data "explicitly in relation to musical notes" in shared formats rather than project-specific ones. v0.1's JSON readings are exactly the kind of project-specific format she warns against. Meico (Berndt, Waloschek and Hadjakos 2018; Zotero PZGFNSIG) [C], which the initiator's notes already name, belongs to a toolchain that, to Claude's knowledge, includes a *Music Performance Markup* (MPM) for encoding expressive performance alongside MEI [G, to verify]. If confirmed, MPM is the natural home for the readings.

**OMR for historical material.** The library's *Music / OMR* collection contains OCR4all, an open, semi-automatic OCR workflow for *historical printings* that keeps a human correcting in the loop (Reul et al. 2019; Zotero XY8FYFKU) [C]. Its design suggests the right response to the results in §5.1: a correction workflow rather than an expectation of fully automatic recognition. The initiator's 14 December notes record KobiMusic's claim that *copista* is "focused on real scans … strong on authentic scans of 1800s and 1900s editions, where other systems collapse" (LQ *Dec 14th, 2026* › Projects to watch) [C]. This is a vendor's claim. It can now be tested directly with the Kreutzer page and the benchmark harness.

### 5.3 Against the notes' own commitments

1. **Plurality versus correctness (principle 1, §3.4 item 1). Largely met, with a risk.** Four readings, an explicit counter-reading, reasons and sources for every choice, and an intensity slider all work against a single "correct" answer. The risk is that a polished interface, with sources from canonical treatises, *becomes* an authority, the "manipulation" rather than the "inspiration" of the MacPherson distinction. Two remedies would reduce this risk: phrasing the findings as questions (already done, e.g. "Lean into it, or let it pass lightly?") and, above all, letting players author and save their own readings (§6).

2. **Listening first (§3.2; §3.4 item 2). Partly met.** Every reading can be heard and compared phrase by phrase, which honours "access as usability … listening is hugely important". But the report is visually dense: coloured notes, arcs, curves and cards. MacPherson's point that vision "desensitises our listening" applies to the tool itself. A *listening mode* is needed. It would play two readings blind, ask the player which they preferred and why, and only then reveal the analysis.

3. **Minimal computing (principle 2). Partly met.** All components are open and the report works offline. But installation requires a terminal, `uv` and a 150 MB model download, which fails the notes' own test that use should "not require specialised computer science knowledge". A packaged desktop application or a hosted version (with clear handling of copyright for uploaded scores) would be needed to reach conservatoire students.

4. **Encoding as substrate (principle 2; §3.2). Not yet met.** MEI is exported but not used as the working representation. The analysis and the readings are not written into it, so the edition cannot be "upgraded" in the way the notes' Leopold Mozart example describes, and the player's annotations cannot be shared in MELD-style layers.

5. **Work-centrism (§3.4, Dahlhaus/Small; LQ *MIR tools*: "A/V recordings can be coded (as texts)"). Not met.** v0.1 starts from the score and ends with synthesised realisations of it. Performers' *recordings*, the evidence behind Fabian, Cook and Leech-Wilkinson's [G] musicology of performance, play no part yet. The initiator's library already contains the means: audio-to-score alignment for expressive violin recordings (Syue et al., n.d.; `literature/2d13f2e4…pdf`), recorded-performance analysis (Llorens 2017, 2018; `literature/MPR0109Llorens1-31.pdf`, `literature/brahms cello dissertation.pdf`), and violin style analysis (Shih et al. 2017; Zotero TM5B4J6U) [C].

6. **Decolonising the record (§3.4 item 3). Not addressed, and the design must be careful.** The readings draw only on canonical European treatises. A tool that widens access to *those* sources may well help students far from European libraries, which is the access argument of the notes. But on its own it reinforces the centre-periphery structure the notes describe. The notes' own model of collaborative "dynamic editions" (the Gesualdo Online Project; LQ *MIR tools* › Digital, dynamic, social editions) [B], together with Schuiling's "notation cultures" [C], points to readings contributed and credited by communities of players, including readings that draw on other musical traditions' ideas of time, ornament and voice (cf. the notes on Embodiology® and "dynamic rhythm", LQ *Apr 5th, 2026* › Feeling the music) [C].

7. **Technocracy (§3.4 item 4). An active risk.** Automated recognition plus automated interpretation is a textbook case of "trying to take the human out of the loop". v0.1 keeps humans in the loop only by *flagging* uncertainty. The next phase should put humans in charge at each stage: correcting the transcription, choosing and editing readings, and contributing sources.

8. **Perceptual granularity (§3.3). Begun.** The intensity slider is in effect a granularity control: it can magnify micro-deviations until they become audible, then shrink them back. The notes' "things that happen fast … must happen together … practically inaudible" suggest a natural extension: time-stretched playback without pitch change, the granular-synthesis idea itself, for real recordings as well as synthesised readings.

---

## 6. Directions, in priority order

1. **Player evaluation.** A small study with advanced string players to establish whether the decision cards and readings change what players notice and try. Possible designs are think-aloud sessions or a version of Waddell et al.'s simulator approach. Khoury's research-creation dissertation *Improvise* (2017; `literature/Improvise_Research_Creation_of_a_Framewo.pdf`) [C] offers a methodological precedent for evaluating a creative-learning software prototype.
2. **Old-print OMR.** Benchmark *copista*, SMT and Legato (LQ *Dec 14th, 2026*) against homr on real Gallica/IMSLP scans with corrected ground truth. Add a correction step modelled on OCR4all. Consider contributing the corrected pages as a test set to the OMR community (WoRMS; omr-research.github.io).
3. **The player's own reading, encoded.** Let players mark, edit and save choices. Store them in MEI (`<annot>`, `<dynam>`, `<hairpin>`, `<choice>`) and/or MPM, linked at note level as Devaney recommends, and shareable as MELD-style annotation layers.
4. **Recordings as texts.** Align recordings to the encoded score and plot their tempo and dynamic curves beside the readings, so that historical and contemporary interpretations become additional "readings" with real evidence behind them.
5. **Listening-first mode** and **time-stretched listening** (§5.3 items 2 and 8).
6. **Richer historical grounding.** Check the treatise chapter references against primary sources, link findings to specific passages (for example in the digital *Violinschule*), label "Phrase arch" as a twentieth-century norm, and differentiate bowing and articulation by period using Brown chs. 5 and 8.
7. **Accompaniment-aware analysis**, to detect dissonance (Brown ch. 3) and true cadences. The Annotated Beethoven Corpus (Neuwirth et al. 2018; Zotero FMXAP36Q) [C] is a potential source of harmonic ground truth.
8. **Community readings** (§5.3 item 6), with credit and peer review on the dynamic-edition model.

## 7. Limitations of this document

- Most library items were consulted only at the level of title page, abstract or table of contents. Brown's chapters were read at abstract level, and Gundersen at pp. 1–2.
- Several files could not be read: Brown chs. 14 and 17 (corrupt PDFs); `literature/Ingold ch 9.pdf`, `literature/Research-materials-Small-Ross-etc.-2.pdf` and the Zotero item *Leopold_Mozarts_Violinschule_and_the_per* (Z5HQ7GVT) (scanned images without a text layer).
- The Zotero connector was unavailable. The library was read from a database copy, so notes and annotations attached to items were not examined.
- Sources marked [G] should be verified before external citation.
- This document was written by an AI system from the initiator's materials. Its reconstruction of the initiator's intentions is an interpretation and should be corrected where it misreads them.

---

## References

Markers: **[B]** used in the build; **[C]** found in the initiator's materials while writing this document; **[G]** Claude's general knowledge, not in the initiator's library (verify).

### A. The initiator's notes

- [B/C] LQ *Apr 5th, 2026*. Logseq database graph `~/logseq/graphs/Florilegium` (canonical). Main essay-in-progress (headings cited in text). Older markdown backup: `~/Documents/Florilegium/journals/2026_04_05.md` (read during the build).
- [B] LQ *MIR tools* ("Music tools and technologies I: the musician as artistic researcher"). Same graph; backup `~/Documents/Florilegium/pages/MIR tools.md`.
- [C] LQ *Dec 14th, 2026* (Optical Music Recognition; Projects to watch: homr, Legato, SMT, copista; WoRMS 2026; J. Hajič jr.; omr-research.github.io). Database graph only.
- [B] LQ *References* (Cook 2014; Fabian 2017; Fabian, Timmers and Schubert 2014; Ruthmann and Hebert).
- [B] KD `~/kDrive3TB/Docs/florilegium/papers/`: *1_feeling_my_way.md*, *mining_music_data.md*, *performance_assessment.md* (Performance evaluation conference, Ticino, 9–10 April 2021), *INDEX.md*.
- [C] KD same folder: *Perception.md*, *graininess.md*, *decolonising_classical.md*, *public_data.md*, *ethnostuff.md*, *abstract_decolonising.md*.

### B. Literature in the initiator's library

- [C] Ashley, R., and Timmers, R. (eds.) (2017). *The Routledge Companion to Music Cognition*. Routledge. Includes Large, E. W., "Music from the Air to the Brain and Body" (ch. 1), and Fabian, D., "Performing Music: Written Traditions" (ch. 23, p. 277). `literature/Routledge Companion to Music Cognition.pdf`.
- [C] Bangert, D., Schubert, E., and Fabian, D. (2014). A spiral model of musical decision-making. *Frontiers in Psychology* 5:320. Zotero W7HXICNE; `~/Zotero/storage/ME47NEZP/fpsyg-05-00320.pdf`.
- [C] Berndt, A., Waloschek, S., and Hadjakos, A. (2018). Meico: A converter framework for bridging the gap between digital music editions and its applications. *Proc. Audio Mostly 2018*. Zotero PZGFNSIG.
- [C] Borio, G., Giuriati, G., Cecchi, A., and Lutzu, M. (eds.) (2020). *Investigating Musical Performance: Theoretical Models and Intersections*. Routledge. `literature/Investigating Musical Performance.pdf`.
- [B: existence and title; C: chapter abstracts] Brown, C. (1999). *Classical and Romantic Performing Practice 1750–1900*. Oxford University Press. Chs. 2–3 (Accentuation), 5 (Articulation and Phrasing), 8 (String Bowing), 12 (Tempo Modification), 13 (Embellishment), 15 (Vibrato). `literature/Clive brown/acprof-9780198161653-chapter-N.pdf`.
- [C] Cancino-Chacón, C. E., Grachten, M., Goebl, W., and Widmer, G. (2018). Computational models of expressive music performance: A comprehensive and critical review. *Frontiers in Digital Humanities* 5:25. Zotero HMF4UPVP; `~/Zotero/storage/UQQE3IXN/fdigh-05-00025.pdf`.
- [C] Devaney, J. (2020). Using note-level music encodings to facilitate interdisciplinary research on human engagement with music. *TISMIR*. Zotero 3JQJF6BS.
- [C] Fabian, D. (2015). *A Musicology of Performance: Theory and Method Based on Bach's Solos for Violin*. Open Book Publishers. Zotero QZ8DGX5I.
- [C] Gabrielsson, A. (2003). Music performance research at the millennium. *Psychology of Music* 31(3), 221–272. `literature/10.1.1.136.6444.pdf`; Zotero BVSK78MM (Zotero records the year as 2016; the PDF says 2003).
- [B: filename; C: content] Gundersen, J. (2016–17). Essay on the relation between Historically Informed Performance and Artistic Research. University of Bergen, Grieg Academy. `literature/Gundersen_Essay-on-HIP-and-AR_1708.pdf`; Zotero BIX3PWUU.
- [C] Hashida, M., Matsui, T., and Katayose, H. (2008). A new music database describing deviation information of performance expressions. *Proc. ISMIR 2008*. Zotero HJQ2KPJ4.
- [C] Khoury, S. L. (2017). *Improvise: Research-Creation of a Framework and Software Prototype for Creative Music Learning with Technology*. PhD dissertation, McGill University. `literature/Improvise_Research_Creation_of_a_Framewo.pdf`.
- [C] Kimmel, M., and Groth, C. (2023). An "in vivo" analysis of crafts practices and creativity. *Frontiers in Psychology*; (2024). What affords being creative? *Adaptive Behavior*. Zotero 2JMWNZY5, RHPF3945.
- [C] Llorens, A. (2017). Recorded asynchronies, structural dialogues: Brahms's Adagio affettuoso, Op. 99ii, in the hands of Casals and Horszowski. *Music Performance Research*. `literature/MPR0109Llorens1-31.pdf`. Llorens, A. (2018). *Creating Musical Structure through Performance: A Re-interpretation of Brahms's Cello Sonatas*. PhD dissertation, University of Cambridge. `literature/brahms cello dissertation.pdf`.
- [C] McGrenere, J., and Ho, W. (n.d.). Affordances: Clarifying and evolving a concept. Zotero CNFPTHZY.
- [C] Neuwirth, M., Harasim, D., Moss, F. C., and Rohrmeier, M. (2018). The Annotated Beethoven Corpus (ABC). *Frontiers in Digital Humanities* 5:16. Zotero FMXAP36Q.
- [C] Nooshin, L. (2011). Introduction to the special issue: The ethnomusicology of Western art music. *Ethnomusicology Forum*. Zotero 8IRBH8D4.
- [C] Reul, C., et al. (2019). OCR4all: An open-source tool providing a (semi-)automatic OCR workflow for historical printings. *Applied Sciences*. Zotero XY8FYFKU.
- [B] Ruthmann, S. A., and Hebert, D. G. (2012). Music learning and new media in virtual and online environments. In G. E. McPherson and G. F. Welch (eds.), *The Oxford Handbook of Music Education*, vol. 2. `literature/Music_Learning_and_New_Media_in_Virtual.pdf`; Zotero B35SGB94.
- [C] Schuiling, F. (2019). Notation cultures: Towards an ethnomusicology of notation. *Journal of the Royal Musical Association*. Zotero TF3I4GNJ.
- [C] Shelemay, K. K. (2001). Toward an ethnomusicology of the early music movement. *Ethnomusicology*. Zotero ZU55LPNJ.
- [C] Shih, C.-C., Li, P.-C., Lin, Y.-J., Wang, Y.-L., and Su, A. W. Y. (2017). Analysis and synthesis of the violin playing style of Heifetz and Oistrakh. *Proc. DAFx-17*. Zotero TM5B4J6U.
- [C] Syue, J.-L., Su, L., Lin, Y.-J., Li, P.-C., Lu, Y.-K., Wang, Y.-L., and Su, A. W. Y. (n.d.). Accurate audio-to-score alignment for expressive violin recordings. `literature/2d13f2e4da70a30cfcb2a6c761b6341be1e4.pdf` (venue and year not recorded in the file).
- [C] Waddell, G., Perkins, R., and Williamon, A. (2019). The Evaluation Simulator: A new approach to training music performance assessment. *Frontiers in Psychology* 10:557. Zotero A3T4WI5W.
- [C] Widmer, G., and Goebl, W. (2004). Computational models of expressive music performance: The state of the art. *Journal of New Music Research* 33(3). Zotero 9KVKKVP6.
- [C] Wiering, F., Crawford, T., and Lewis, D. (n.d.). Digital critical editions of music: A multidimensional model. Zotero 2BSFVWXV (cited as "Wiering 2009" in LQ *Apr 5th, 2026* › Access).
- [C] Windsor, W. L., and de Bézenac, C. (2012). Music and affordances. *Musicae Scientiae*. Zotero 7BJAVNHH.
- [B: titles only] Grove Music Online articles on Quantz, Geminiani and Muffat: `literature/Quantz-omo-…pdf`, `literature/geminiani_omo-…pdf`, `literature/Muffat_omo-…pdf`.

### C. Sources cited through the initiator's notes

- [B] Cook, N. (2014). *Beyond the Score: Music as Performance*. Oxford University Press. (LQ *References*.)
- [B] Fabian, D., Timmers, R., and Schubert, E. (eds.) (2014). *Expressiveness in Music Performance: Empirical Approaches across Styles and Cultures*. Oxford University Press. (LQ *References*.)
- [B] Saccomano, M., and Ermolaev, N. (2020). MEI and Verovio for MIR: A minimal computing approach. *Music Encoding Conference Proceedings*. (LQ *MIR tools* › References.)
- [B] Weigl, D. M., et al. Interweaving and enriching digital music collections for scholarship, performance, and enjoyment. (MELD; LQ *MIR tools* › References.)
- [B] Digital edition of L. Mozart, *Violinschule*: https://dme.mozarteum.at/digital-editions/violinschule (LQ *MIR tools* › Example 1.)
- [C] OMR projects listed in LQ *Dec 14th, 2026*: homr (github.com/liebharc), Legato (github.com/guang-yng), SMT (github.com/antoniorv6), copista (huggingface.co/kobimusic).

### D. General literature not found in the library (verify before external citation)

- [G] Aarden, B. (2003). *Dynamic Melodic Expectancy*. PhD dissertation, Ohio State University. (Key profiles used by music21's default key-finding.)
- [G] Calvo-Zaragoza, J., Hajič jr., J., and Pacha, A. (2020). Understanding optical music recognition. *ACM Computing Surveys* 53(4).
- [G] Cambouropoulos, E. (2001). The Local Boundary Detection Model (LBDM) and its application in the study of expressive timing. *Proc. ICMC*.
- [G] Cuthbert, M. S., and Ariza, C. (2010). music21: A toolkit for computer-aided musicology and symbolic music data. *Proc. ISMIR*.
- [G] Friberg, A., Bresin, R., and Sundberg, J. (2006). Overview of the KTH rule system for musical performance. *Advances in Cognitive Psychology* 2(2–3).
- [G] Friberg, A., and Sundberg, J. (1999). Does music performance allude to locomotion? A model of final ritardandi derived from measurements of stopping runners. *JASA* 105(3).
- [G] Geminiani, F. (1751). *The Art of Playing on the Violin*. London.
- [G] Leech-Wilkinson, D. (2009). *The Changing Sound of Music: Approaches to Studying Recorded Musical Performance*. CHARM.
- [G] Mozart, L. (1756). *Versuch einer gründlichen Violinschule*. Augsburg. (Chapter attributions in the code to be verified.)
- [G] Palmer, C. (1997). Music performance. *Annual Review of Psychology* 48.
- [G] Pugin, L., Zitellini, R., and Roland, P. (2014). Verovio: A library for engraving MEI music notation into SVG. *Proc. ISMIR*.
- [G] Quantz, J. J. (1752). *Versuch einer Anweisung die Flöte traversiere zu spielen*. Berlin. (Chapter attributions in the code to be verified.)
- [G] Todd, N. P. McA. (1992). The dynamics of dynamics: A model of musical expression. *JASA* 91(6).
- [G] Music Performance Markup (MPM) within the meico/MEI toolchain (A. Berndt and collaborators). Existence and status to be verified.

# NARPS as a second test set: plan (2026-12-20, approved; built 2026-12-22, see the end)

The author: "Do you think we're ready for NARPS?", "Write the plan".

## What NARPS gives us

- **Text.** `analysis_pipelines_full_descriptions.tsv` in Empenn's NARPS Open Pipelines repository
  (`narps_open/data/description/`): 70 teams, one free-text box per question of the NARPS form.
  The preprocessing boxes follow COBIDAS: brain extraction, segmentation, slice timing, motion
  correction, gradient distortion correction, intra-subject coregistration, distortion correction,
  inter-subject registration, intensity correction, intensity normalization, noise removal, volume
  censoring, spatial smoothing; also software, preprocessing order, "used the fMRIPrep data", and
  the analysis boxes. Median about 1,600 characters of preprocessing text per team (188 to about
  11,000). Temporal filtering has no box of its own: it is written under noise removal or, more
  often, in the analysis boxes (the first-level model's high-pass).
- **Structured values, no labelling needed.** `analysis_pipelines_derived_descriptions.tsv`: each
  team's smoothing kernel (`func_fwhm`). The main table's categorised columns: analysis software
  with its version.
- **Code.** 22 of the 70 pipelines reproduced in Python in the same repository (3 more files are
  marked debug; the plan first counted them in and said 25). What those teams ran can be read from the code.
- **Context.** 35 of 70 teams used the fMRIPrep-preprocessed data NARPS supplied,
  so for them most preprocessing is the provider's: "deferred" on our cards.
- Zenodo record 3528329 archives the team results and the pipeline metadata.

## Step 1: a text input path (code; a new freeze)

- `batch.load_text` reads a `.txt` file as the paper's text (text source `plain_text`), so a team
  description runs through `report.py` like a PDF. No supplement, no reference list from GROBID
  (the citation step finds nothing to follow unless the text names a reference).
- Nothing else in the extractor changes. The NARPS run is at its own commit, with a freeze note
  like the held-out one.

## Step 2: the input text (one decision)

Each team becomes one text file, in the form's order. The question is what joins the boxes:

- **A (recommended): the answers only.** Each box's text as its own paragraph, no field names, so
  the extractor has to work out which step a sentence is about, as in a paper. Two exceptions,
  because a bare answer means nothing on its own: "used the fMRIPrep data" becomes one sentence
  ("The fMRIPrep-preprocessed data provided by NARPS were used: <answer>."), and the preprocessing
  order keeps a short lead-in.
- B: field names kept ("Slice time correction: ..."). Every answer arrives pre-sorted; much easier
  than a paper and not a fair test of reading.

Boxes included: software, the preprocessing boxes, and the analysis boxes (they hold most of the
temporal filtering, and they test that first-level model terms are not read as preprocessing).
Left out: team id, links, results comments, region definitions, the categorised columns.

## Step 3: the answer key

- **Labels: model-drafted from each box, author-checked on a sample.** One call per team: the
  model reads the team's boxes, field by field, and writes our card labels (state and values) for
  the cards each box covers, with the box's own wording as the quote. Mapping: noise removal fills
  nuisance regression, CompCor, ICA denoising and despiking; volume censoring fills scrub; motion
  correction fills motion; spatial smoothing fills smoothing; temporal filtering is labelled from
  wherever the team wrote it. Non-steady-state removal and resting-state features have no box
  (labelled only where a team mentions them). The author checks a random sample of 10 teams by
  hand before the extractor runs; if the sample shows systematic errors, the drafting prompt is
  fixed and the sample re-checked. Labels are merged before the first draw.
  - This is weaker than the 17 papers' labels: a model wrote them, and a model of the same family
    is then tested against them. The sample check and the two independent checks below are what
    keep it honest; the paper says so.
- **Independent checks, no model in the key:** smoothing width against `func_fwhm` (70 teams);
  software and version against the categorised software column (70 teams); for the 22 reproduced
  pipelines, a hand-read list of a few settings from the code (smoothing, motion regressors,
  high-pass cut-off), compared with the record.

## Step 4: the run and the scoring

- 70 teams through the frozen extractor (Sonnet 5.5, effort medium, claude -p as before).
  Two draws, not three: with 70 teams, run-to-run noise shows in two.
- Pinned scorers through `score_arms.py`, unchanged, against the merged labels; counts with
  causes, per draw. The second reading as post hoc, as before.
- Reported apart: teams that used the fMRIPrep data and teams that did not.

## Cost and size

- Extraction: team texts are short, so about $0.20 to $0.40 per team per draw at API prices,
  about $15 to $30 per draw, $30 to $60 for two (API-equivalent; run on the author's plan).
- Label drafting: 70 calls, a few dollars. Author time: the 10-team sample check (an evening),
  and the code read for the 22 reproduced pipelines (done by the assistant in the build).
- Build: the text path with its tests, the text builder, the label drafter, the two independent
  checks. No change to the scorers.

## What NARPS can and cannot show

- It shows reading at scale (70 descriptions), the fMRIPrep deferral on 35 teams, and checks
  against values no model wrote (smoothing, software, code).
- It is easier than a paper: short, field-ordered self-reports with no citations to follow. The
  17 papers and the 3 held-out papers stay the test of reading methods sections; NARPS is the test
  of breadth.

## Decisions (the author, 2026-12-20)

1. Input: A, the answers only ("yes").
2. Key: the teams' boxes already say what was done, step by step; the drafting call only
   translates each box into our cards' states and fields (and splits the noise-removal box over
   four cards), which the pinned scorers need. The 10-team hand check stays, to catch the
   translation going wrong.
3. Code check: all the reproduced pipelines (22).
4. Every call on the author's Claude plan through `claude -p`, as since 2026-11-29; no AWS.

## As built (2026-12-22)

- **Text path:** `batch.load_text` reads a `.txt` file as it is (`plain_text`), and
  `find_methods_section` takes its whole text as the methods section (`whole_text`), not as the
  "methods not found" fallback, which would have marked all 70 teams.
- **`extractor_mvp/scripts/narps.py`:** `texts`, `draft`, `sample`, `check`. Source at commit
  `7310c8a` of NARPS Open Pipelines (MIT).
- **Input, one addition to decision 1:** many boxes hold only "None" or "5mm FWHM", which say
  nothing without their question. An answer of five words or fewer is led by its step's name
  ("Slice time correction: None."); longer answers carry no field name. "NA", "?" and empty boxes
  are left out. So are `motion`, `RT_modeling` and `movement_modeling`, which hold NARPS's codes.
- **Labels are drafted by Opus 5.5**, not by the extractor's Sonnet 5.5. The ruling that a
  provider's step is labelled as applied is left out of the prompt: "Deferred" (2026-12-01)
  replaced it. Every file passes `merge_labels.parse`; quotes are looked for in the answers.
- **Code settings:** `ground_truth/narps_code_settings_v1.csv`, read from the 22 pipelines:
  smoothing width, high-pass cut-off, number of motion regressors, other regressors.
  - They are not wholly independent: Empenn wrote the code from the same descriptions, with the
    teams' help where it had it, and a pipeline can leave out what a team did.
  - Neither is NARPS's smoothing column, which was derived from the descriptions. No model of ours
    wrote either.
- **NARPS labels go to workbooks of their own** (`merge_labels.py --*-workbook`, the scorers'
  `--labels`), not into the papers' workbooks. `score_arms.py` needs a pass-through for that.
- **The drafts:** 70 files, 0 refused, a trial merge took all 70; $7.82 API-equivalent. Before any
  author check, the drafted smoothing width equals NARPS's column for 67 of 70 teams. The other
  three (X1Y5, 0C7Q, 3TR7) smoothed contrast or t maps, which the ruling of 2026-11-15 does not
  count; the drafts are right and the check corrects the column (`SERIES_WIDTH`).
- **Next:** the author checks the ten teams in `extractor_mvp/results/narps_2026-12-22/review.md`
  (16IN, 2T6S, 4TQ6, 6VV2, 98BT, I9D6, U26C, UK24, X19V, X1Z4; drawn with a fixed seed); then the
  merge, a freeze commit, and the two draws.

## Results (2026-12-22, frozen at `a808a29`)

Two draws of 70 teams, 140 runs, 0 failed calls, $25.67 and $25.34 API-equivalent on the author's plan.

| | draw 1 | draw 2 |
|---|---|---|
| Label rows agreeing, pinned scorers (of 1,531) | 1,066 | 1,061 |
| teams that used the fMRIPrep data, 36 (of 798) | 540 | 541 |
| teams that did not, 34 (of 733) | 526 | 520 |
| Without the nuisance regression card, post hoc (of 1,460) | 1,054 | 1,049 |

- 59 rows changed verdict between the draws.
- `tally_scores.py` prints 1,601 rows (1,109 and 1,104 agree): it also counts the software report's
  one summary line per paper. The counts here leave those out. The same holds for every tally so
  far: the held-out run is 41, 41 and 43 of 73 label rows (tally: 42, 42, 44 of 76), the
  development papers at the same extractor 264 and 260 of 426 (tally: 272 and 269 of 443).
- Second reading (post hoc), from the same tally, summary lines included: 1,171 of 1,601 in both draws.

**Checks with no model of ours in the key** (same counts in both draws):

- Smoothing width against NARPS's table: 70 of 70 (62 widths equal, 8 with none on either side).
  Against the code of the 22 pipelines: 22 of 22 (19 equal, 3 with none).
- Analysis software and version: 73 of 83 same. Of the other 10, two are real misses (SPM12 left out
  for 3C6G and J7F9); the rest are spellings the check does not join ("6.0" and "6.0.0", "Human
  Connectome Project Workbench"), and NARPS's "other".
- High-pass and motion regressors against the code: these two checks could not test anything. The
  record has no place for a cut-off in seconds (the prompt asks for a band in Hz), and first-level
  motion regressors are out of the extractor's scope. For the 14 of the 22 whose text says
  high-pass, the record names it in 7.

**Rows not agreeing, draw 1 (465), by cause:**

- 93: a step left to the provided fMRIPrep data, labelled deferred, that the record gives otherwise.
- 59: nuisance regression, **mostly an error in the key**. The author's ruling of 2026-11-02 keeps
  first-level covariates out of this card, and the extractor follows it; the assistant's drafting
  prompt told the drafter to label them there. 59 of the 61 labels behind these rows are such
  regressors. The key was frozen before the run and is not changed; the row without the card is
  above.
- 57: reported against partly reported.
- 43: "not done" in the label, "not reported" in the record.
- 41: software.
- 37: other missed rows. 33: other.
- 34: temporal filtering stated in the first-level model, not read.
- 24: record unverifiable or undecided. 22: rows split by part.
- 22: gradient distortion correction credited from a field-map correction, the known fault left
  open on 2026-12-08.

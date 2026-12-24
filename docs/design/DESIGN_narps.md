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
4. Every call on the author's Claude plan through `claude -p`; no AWS and no paid API. (Corrected
   2026-12-23: this said "as since 2026-11-29", but one three-paper test, fix10 of 2026-12-01, ran on
   the paid Anthropic API.)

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

## Re-scored with the nuisance card corrected (post hoc, 2026-12-22)

The author: "Fix and re-score". Same records, no new extraction. The nuisance regression card of all
70 teams was redrafted by Opus 5.5 ($1.95) under the ruling of 2026-11-02, from the teams' answers
alone: no record, score or earlier label was shown to it. The assistant read every row that was not
"not_reported" before scoring and corrected five (four where ICA-AROMA was the only cleanup, which
has its own card; 6FH5, whose answer names only model covariates). No label was changed after the
scores were seen.

| | draw 1 | draw 2 |
|---|---|---|
| Frozen key | 1,066 of 1,531 | 1,061 of 1,531 |
| Corrected key (post hoc) | 1,103 of 1,530 | 1,100 of 1,530 |
| Nuisance regression card, frozen to corrected | 12 of 71 to 49 of 70 | 12 of 71 to 51 of 70 |

- Every other card is the same row for row. One team's two rows became one, hence 1,530.
- **What is left on the card, 21 and 19 rows:** in 11 and 8 of them the record reports nuisance
  regression where the label finds only first-level covariates, so the extractor breaks the ruling
  there too (6VV2, I9D6 and XU70 among them in both draws).
- The CompCor card was not redone. The scope names motion and trend covariates; whether CompCor
  components entered in the model count as CompCor applied has no ruling.
- The drafting prompt in `scripts/narps.py` now states the ruling.

## CompCor and temporal filtering under the same split (post hoc, 2026-12-22)

The author: "Apply to both", after COBIDAS was read again (report v1.0, 2016). Table D.4, Statistical
Modeling, asks for movement regressors, any other nuisance regressors and drift regressors (its
example is SPM's DCT basis with its cut-off) of the first-level model; Table D.3, Preprocessing, has
the noise-removal row (CompCor, ICA, nuisance regression). Neither table states the dividing line;
that a regressor belongs to D.3 when it is removed from the series and to D.4 when it is in the model
is the reading of the two together. Poldrack et al. 2008 lists motion regressors and high-pass
filtering under modelling too. The usage is not universal (Lindquist et al. 2019 call motion
regression preprocessing, mostly for resting-state data).

- The compcor and filtering cards of all 70 teams were redrafted from the answers alone ($2.16); three
  CompCor labels were corrected on reading (9T8E, O21U, B23O: CompCor is never named), before scoring.
- Same records, so this measures the key, not the new prompts:

| Label rows agreeing | draw 1 | draw 2 |
|---|---|---|
| Frozen key (the headline) | 1,066 of 1,531 | 1,061 of 1,531 |
| Nuisance card corrected | 1,103 of 1,530 | 1,100 of 1,530 |
| All three cards | 1,130 of 1,529 | 1,126 of 1,529 |
| Temporal filtering card, frozen to all three | 34 of 71 to 53 of 70 | 33 of 71 to 51 of 70 |
| CompCor card, frozen to all three | 45 of 70 to 53 of 70 | 46 of 70 to 54 of 70 |

- Most of what is left on the filtering card (15 and 16 rows) is the record reporting a filter that
  the team states only for its model.
- **The cost of the ruling:** a report no longer shows a model's motion regressors, CompCor components
  or cut-off anywhere, and a replication needs them.

## The first-level-model prompts on NARPS (post hoc, one draw, 2026-12-23)

The author: "Run one draw". Post hoc: a new extractor version, on the key corrected after the frozen
run; the frozen score stays the headline. One draw of the 70 teams at `e0954ae`, Sonnet 5.5 through
`claude -p` on the author's Claude plan, 1,633 calls, 0 failed. "Old 1 / old 2" are the two draws of
2026-12-22 on the same key. The rows to test were fixed from the old draws before the new one was scored.

| Reported as preprocessing | old 1 | old 2 | new | real steps kept |
|---|---|---|---|---|
| temporal filtering, against the key | 15 | 16 | 6 | 4 of 4 |
| nuisance regression, against the key | 12 | 10 | 7 | 4 of 4 |
| CompCor, against the key | 3 | 3 | 2 | 1 of 1 |

**Filtering by the form alone, no drafted label.** NARPS's form has preprocessing boxes and analysis
boxes, so where a team put its filter can be read without a key (`results/fix21_narps_model_terms_2026-12-23/by_form.py`; the 17 teams with
filter words in a preprocessing box were read one by one):

| | teams | old 1 | old 2 | new |
|---|---|---|---|---|
| Filter only in the model: reported as preprocessing (should be 0) | 28 | 8 | 9 | 0 |
| Filter listed as a preprocessing step: reported (should be 12) | 12 | 11 | 11 | 10 |

- **The wording does what it was written for.** No filter that a team gives only for its model is
  reported as preprocessing any more. 1KB2 and P5F3, which only list "temporal filtering" among their steps,
  are not read; 1KB2 was not read before either.
- **The six filter rows left against the key are the key's fault, not the extractor's.** All six are
  FSL teams that list the filter among their own preprocessing steps (43FJ, 51PW, C22U, I52Y, L9G5, T54A).
  The assistant's drafting prompt said that FEAT's high-pass never counts, which goes beyond the ruling: it
  keeps a filter applied to the series before the model. It is also not how the papers are
  labelled: bassett_2011 and glasser2016_nature filter in FSL, say so as preprocessing, and are labelled
  reported. COBIDAS pulls the other way: Table D.4 gives FSL's detrending of data and regressors as an
  example of a drift model. **Open, for the author.** It touches eight labels (the six, 1KB2, P5F3).
- **Nuisance regression, the seven left:** five teams call it noise removal or say "regressed out" in the
  noise-removal box and name the model elsewhere (0C7Q, 5G9K, 6VV2, I9D6, XU70); 43FJ is a "not removed"
  read as a partial report; VG39 a deferral to fMRIPrep read as reported. The checking pass flags I9D6 and
  XU70 only. CompCor: 0C7Q as above; 08MQ extracts the components and uses them in its model.
- **All rows:** 1,130 of 1,529 agree (old 1,130 and 1,126). The three cards rise from 155 and 156 to 171
  of 210; the other cards together go from 975 and 970 to 959 of 1,319, most of it software (211 and 207 to
  199 of 252). On the 17 papers software did not fall under the same prompts (44 and 43 to 47 and 48 of
  67), so this looks like chance; one draw cannot settle it.

### Decided: a filter the paper lists as preprocessing counts (2026-12-23)

The author: "Yes, count it". The paper's own words decide, whatever the tool. The ruling is in
`merge_labels.ROW_RULINGS`, the labeler, and the README sheets of the author's two label workbooks (backed
up first; every label sheet unchanged).

- **Eight labels rewritten** from the teams' own text, with no drafting call: reported where a cut-off is
  stated (43FJ, 51PW, C22U, I52Y, T54A), partially reported where none is (1KB2, L9G5, P5F3). This was done
  after the scores had been seen, on the author's ruling. Same records, no new run.
- The preprocessing boxes of all 70 teams were searched again with wider words: no other team lists a filter.
  4SZ2 is the one borderline case and stays as it was: it notes 100 Hz temporal filtering under its
  preprocessing comments, and says that the filtering is part of its first-level analysis.
- The prompts are not changed: they go by the text already. Nor are the 20 papers' labels: bassett_2011 and
  glasser2016_nature follow the ruling as they stand, and dimitrova_2002 gives its filter within the
  statistical analysis.

| Key of 2026-12-23 | old 1 | old 2 | new |
|---|---|---|---|
| A model's filter reported as preprocessing | 8 | 9 | 0 |
| Listed filters read (of 12) | 11 | 11 | 10 |
| Temporal filtering card, rows agreeing (of 70) | 57 | 55 | 65 |
| The three cards together (of 210) | 159 | 160 | 174 |
| All label rows (of 1,529) | 1,134 | 1,130 | 1,133 |

The frozen score (1,066 and 1,061 of 1,531) stays the headline. These are post hoc.

## The gradient fix, and a second draw on the current prompts (post hoc, 2026-12-23)

The author: "fix the gradient distortion - then re-run all needed on my claude plan".

- **The fault**, left open on 2026-12-08: the report's two distortion rows read one step of the record, so a
  field-map correction was credited as gradient distortion correction too. The gradient row now counts the
  step's extracted fields only when its source or method names gradient nonlinearity, or when the text says
  no distortion correction was done (`cobidas._gradient_rows`). No prompt changed and no row state reaches a
  prompt, so the stored records were scored again, not run again.
- **Second draw** of the 70 teams at `8f15706` plus this fix, Sonnet 5.5 through `claude -p` on the author's
  Claude plan, 1,633 calls, 0 failed. "Frozen prompts" are the two draws of 2026-12-22, "current" the draw of
  `e0954ae` and this one. All on the key of 2026-12-23.

| | frozen prompts 1 | frozen prompts 2 | current 1 | current 2 |
|---|---|---|---|---|
| All label rows, before the fix (of 1,529) | 1,134 | 1,130 | 1,133 | |
| All label rows, with the fix (of 1,529) | 1,148 | 1,143 | 1,147 | 1,161 |
| Gradient distortion card, before (of 70) | 28 | 28 | 27 | |
| Gradient distortion card, with the fix (of 70) | 42 | 41 | 41 | 40 |
| Steps the text gives that were found (of 643) | 538 | 532 | 527 | 528 |
| Steps it does not give, reported anyway, before (of 653) | 44 | 42 | 29 | |
| Steps it does not give, reported anyway, with the fix (of 653) | 25 | 24 | 10 | 12 |
| Software (of 252) | 211 | 207 | 199 | 201 |

- **Only this card moved** on the stored records, and no row that agreed was lost.
- **What is left on the card**, 29 and 30 rows: in 14 and 17 the team answers the gradient box with fMRIPrep's
  data ("used fmriprep data"), which the key labels deferred; the report says not reported, because
  fMRIPrep does not do the step (the rule of 2026-11-29 as built). The ruling was on a step the paper does
  not mention, so which is right here is **open, for the author**; the key has 25 such labels, 18 on this
  card. In 5 the team says it made no gradient correction, and the record holds another distortion correction
  (from a field map for four of them); its one step has no place for both.
- **Software is lower with the current prompts in both draws**, so the earlier reading, that this looks like
  chance, no longer holds: 41 and 39 packages missed against 31 and 33, four rows lost in both draws and none
  gained. The packages follow no pattern, and the 17 papers go the other way (44 and 43 to 47 and 48 of 67).
  Not explained.
- **Checks with no model of ours in the key**, the same in both current draws: smoothing width 70 of 70 teams
  (62 widths equal, 8 with none on either side) and 22 of 22 reproduced pipelines (19 equal, 3 with none),
  analysis software 73 of 83.

The frozen score (1,066 and 1,061 of 1,531) stays the headline.

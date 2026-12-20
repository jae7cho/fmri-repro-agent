# Freeze for the held-out run, 2026-12-20

The author: "Yes, freeze first", "Commit it here", "Commit the freeze".

This file is committed with the code it freezes. The commit that adds it is the code under test.
Nothing under `src/`, `extractor_mvp/src/` or the scorers changes until the held-out papers are
scored. A change after that is a new version and needs a held-out set of its own.

## What is frozen

- **Code:** the commit that adds this file.
- **Model:** Claude Sonnet 5.5 (`anthropic/claude-sonnet-5-5`, the report's default from this
  commit), effort medium (`extractor.DEFAULT_EFFORT`), the requests adapted as for Opus 5.5 and
  Fable 5.2 (no sampling parameters, tool choice "auto").
- **Transport for the held-out draws:** the `claude -p` transport the development draws used
  (`extractor_mvp/results/run17cc_2026-11-29/setup/`, copied per run), effort medium, from a git
  worktree at this commit with nothing uncommitted, every `tested_lit` folder passed as a corpus,
  GROBID running.
- **Draws:** 3 per paper.
- **Scoring:** the pinned scorers through `extractor_mvp/scripts/score_arms.py` (committed here),
  against the label workbooks as merged before the first draw.

## What is reported

- **Headline:** the pinned scorers' row counts (agree / disagree / missed / collapsed / split),
  per draw, counts only, with the run-to-run spread across the 3 draws.
- **Also reported, and named as post hoc:** the second reading
  (`scripts/posthoc_whole_paper_answer.py`, with the dataset pairs of
  `scripts/posthoc_dataset_pairs.py`) and the model-judged value column
  (`scripts/posthoc_value_judge.py`). Both were built after looking at the 17 development papers'
  results.
- Causes are given with the counts ("missed" split into its causes), as for the development papers.

## The held-out papers

- liu_2005, tang_2025, wheaton_2004 (pre-registration C11/C26). Their quotes and notes stay out of
  the workbooks (`merge_labels.py` writes them to the gitignored side file).
- Before this freeze the three were labelled only on motion, smoothing and filtering. The author
  labels the 15 row cards and software; the assistant checks those labels against the paper.
  - liu_2005 was checked on 2026-12-20, before this commit. No code was changed after that check;
    the changes in this commit (model, effort, the scorer runner) were made before it.
  - tang_2025 and wheaton_2004 are checked after this commit.
  - The rows are merged with the rater "author-ruled, assistant exposure".
- What this run can show: whether the extractor holds up on papers it was not developed on. With
  3 papers and a run-to-run spread of about 20 rows on the 17 development papers, it is a check,
  not a headline estimate; NARPS is meant for that.

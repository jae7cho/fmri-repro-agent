# Freeze for the NARPS run, 2026-12-22

The author: "If you think they're fine then merge labels, freeze commit and run". Plan and build:
`docs/design/DESIGN_narps.md`.

## What is frozen

- **Code:** the commit that adds this file. Nothing under `src/`, `extractor_mvp/src/`, the pinned
  scorers or `scripts/narps.py` changes until both draws are scored.
- **Model and transport:** Claude Sonnet 5.5, effort medium, through `claude -p` on the author's
  plan, from a worktree at this commit with nothing uncommitted.
- **Input:** 70 team texts (`narps.py texts`, source `7310c8a`), answers only.
- **Draws:** 2.
- **Labels:** 70 files merged before the first draw into NARPS's own workbooks
  (`extractor_mvp/results/narps_2026-12-22/ground_truth/`, untracked; sha256 begins
  motion `aec956b7b616de63`, preproc rows `9cbbeacddd69b4aa`, smoothing and filtering `60ce1f5324f97cbf`).

## The labels, as they are

- Drafted by Opus 5.5 from the teams' answers. The author did not check them: the author judged the
  text straightforward and handed the ten-team check to the assistant, who read the ten beside
  their answers and found the drafts sound.
- Three rows were corrected (`label_corrections.json`): 4TQ6 slice timing and VG39 intensity
  correction to deferred, as every other fMRIPrep-data team's empty box is; 98BT gradient distortion
  correction to not_reported (its box points to field-map unwarping).
- So no human has checked this key. It is a model's reading, checked by another model, and the paper
  says so. The checks below do not depend on it.

## What is reported

- **Headline:** the pinned scorers' row counts per draw, counts with causes.
- **Beside it, no model of ours in the key:** `narps.py check`: smoothing width and analysis software
  against NARPS's tables (70 teams), and smoothing, high-pass and motion regressors against the
  code of the 22 reproduced pipelines (written by Empenn from the same descriptions).
- **Post hoc, named so:** the second reading.
- Teams that used the fMRIPrep data and teams that did not, apart.

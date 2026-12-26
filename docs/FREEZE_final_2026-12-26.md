# Freeze for the final run, 2026-12-26

The author: "run the final frozen run and draft the paper without a second person. but create the packet".

## What is frozen

- **Code:** commit `2cb75a9`, the head of main before this note (record schema 0.8.2). It runs from a git
  worktree at that commit with nothing uncommitted, with the knowledge base it pins (`b0f46aa`).
- **Model and transport:** Claude Sonnet 5.5, effort medium, through `claude -p` on the author's plan, with the
  transport of the earlier draws (`cc_transport.py`, sha256 begins `b01bd1787548cd5c`). GROBID 0.9.1 (CRF
  image) is running, and every `tested_lit` folder is passed as a corpus.
- **Draws:** 3 per text, 95 texts, started together. If a model call fails, the texts not yet started in that draw
  are run afterwards. A text with a complete record is never run again.
- **Labels of the 25 papers:** the workbooks of the random five's freeze, unchanged (untracked; sha256 begins motion
  `b2cdb572859d6912`, preproc rows `9a0c9200f0e91f3c`, smoothing and filtering
  `5eb83647c5238c7d`).
- **NARPS key:** version 4 (untracked; sha256 begins motion `89ccfca60d68b37f`, preproc rows
  `f99726282642054d`, smoothing and filtering `8402911346bfed42`).
- **Scoring:** the pinned scorers through `extractor_mvp/scripts/score_arms.py`. Label rows are counted with
  `row_breakdown.py` (untracked; sha256 begins `edb21d326a755cd1`), as for every earlier run.

## The texts

| Set | Texts | Label rows | Before this run |
|---|---|---|---|
| 17 papers | 17 | 426 | the tool was built on them |
| Held-out papers | 3 | 73 | first scored 2026-12-20 at `c954394`: 41, 41 and 43 rows agree |
| Random five | 5 | 112 | first scored 2026-12-24 at `b2549af`: 94, 91 and 91 rows agree |
| NARPS team descriptions | 70 | 1,529 | first scored 2026-12-22 at `a808a29`: 1,066 and 1,061 of the 1,531 rows of the key then |

This run gives one version's counts for every set. It is not a first test of any of them: the results of all four
sets were seen while the tool was changed, and the tool and the NARPS key were corrected after the first scores.
Those first scores stay the blind ones and are reported beside these.

No second person has labeled any of these texts.

## What is reported

- **For each set and draw:** the label rows that agree. Beside it, how many rows the text states and the report
  gives, and how many rows the text does not state and the report gives anyway.
- **Between draws:** the rows whose verdict is not the same in all three.
- **The causes** of the rows that do not agree.
- **NARPS only, keys no model wrote:** smoothing width and software against the table NARPS published, and
  smoothing width, high-pass and motion regressors against the code of the teams that have it
  (`extractor_mvp/scripts/narps.py check`).
- **Post hoc, named so:** any other reading. Counts only.
- Nothing in the tool or the labels changes because of this run before its counts are written down.

## The inputs

`inputs.json` lists the sha256 of all 95 texts (untracked; its own sha256 begins `14494bd8465a9f13`). The 25 PDFs:

| Paper | Set | PDF sha256 |
|---|---|---|
| achuthan_2023 | 17 papers | `6679b3b45061a967` |
| bakker_2012 | 17 papers | `42290ab14e61590c` |
| bassett_2011 | 17 papers | `676ec87c6965bbb9` |
| cattarinussi_2026 | 17 papers | `dd1009210666329e` |
| dimitrova_2002 | 17 papers | `387014341d9151bd` |
| glasser2016_nature | 17 papers | `b1b636ba5c0ac321` |
| greene_2022 | 17 papers | `12ad806aa0b799c6` |
| hermans_2024 | 17 papers | `94c2eb51083222a5` |
| ladouceur_2023 | 17 papers | `0fd93d74f85114fc` |
| li_2024 | 17 papers | `09421626490be83b` |
| maheu_2011 | 17 papers | `b9acf068d2c85668` |
| marek_2022 | 17 papers | `f068d55a3b835a25` |
| schwartz_2018 | 17 papers | `b903e648dd86a57b` |
| silchenko_2023 | 17 papers | `ca6ae3021a49c690` |
| sims_2021 | 17 papers | `a284ee9d49ddecb0` |
| yang_2025 | 17 papers | `5aa75e8c3ac5f700` |
| yassa_2010 | 17 papers | `cffa42fa48afa6c0` |
| liu_2005 | held-out | `fbc23590df61d70c` |
| tang_2025 | held-out | `e64fed081ce26ef2` |
| wheaton_2004 | held-out | `b5bc89a5e9310514` |
| aitken_2022 | random five | `689b81dbe2e886d0` |
| bachtiar_2015 | random five | `6e750cc2534e1e17` |
| jia_2026 | random five | `fb854a5b77c55d4f` |
| pennick_2012 | random five | `0720ccd821fc3005` |
| sajid_2023 | random five | `2da10964359ca2f3` |

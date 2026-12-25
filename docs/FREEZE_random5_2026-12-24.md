# Freeze for the random five, 2026-12-24

The author: "Merge, freeze, run", after "Draft the labels" and "Keep all three".

## What is frozen

- **Code:** commit `b2549af`, the head of main before this note. It was written down as the version to
  score before the methods of these papers were read, and nothing in the tool has changed since. It
  runs from a git worktree at that commit with nothing uncommitted, with the knowledge base it pins
  (`b0f46aa`).
- **Model and transport:** Claude Sonnet 5.5, effort medium, through `claude -p` on the author's plan,
  with the transport of the earlier draws (`cc_transport.py`, sha256 begins `b01bd1787548cd5c`). GROBID
  0.9.1 (CRF image) is running, and every `tested_lit` folder is passed as a corpus.
- **Draws:** 3 per paper. If a model call fails, the papers not yet started in that draw are run
  afterwards. A paper with a complete record is never run again.
- **Labels:** 112 rows, merged into the workbooks before the first draw (untracked; sha256 begins
  motion `b2cdb572859d6912`, preproc rows `9a0c9200f0e91f3c`, smoothing and filtering
  `5eb83647c5238c7d`). The stored draws of the 17 papers and of the three held-out papers score the same
  on these workbooks as before the merge, row for row.
- **Scoring:** the pinned scorers through `extractor_mvp/scripts/score_arms.py`. Label rows are counted
  with `row_breakdown.py` (untracked; sha256 begins `edb21d326a755cd1`), as for the other paper sets.

## The papers

Drawn at random by a rule written before the draw. 16,142 open-access records in Europe PMC match the
query (fMRI in the title or abstract, preprocessing words in the methods, English, 2010 to 2026, no
reviews). They were shuffled with seed 20261224, and the first five that meet the rule are in: human BOLD
fMRI data, in the tool's scope, new to this project, a PDF with a text layer. One paper was passed over, a
VASO method paper. How well the tool reads a paper played no part. The query, the order and the decisions
are in `SELECTION.md`, kept with the PDFs outside git.

| Paper | DOI | PDF sha256 | Label file sha256 | Rows |
|---|---|---|---|---|
| Aitken 2022, with supplement | 10.1038/s41467-022-31040-w | `689b81dbe2e886d0` | `1bef59c527460ee4` | 23 |
| Bachtiar 2015 | 10.7554/eLife.08789 | `6e750cc2534e1e17` | `54ccd0f37929b7c8` | 21 |
| Jia 2026 | 10.1002/cns.71129 | `fb854a5b77c55d4f` | `a64f6e1b8cb53686` | 25 |
| Pennick 2012 | 10.1002/brb3.27 | `0720ccd821fc3005` | `6c9bc5d05e2562f5` | 23 |
| Sajid 2023, with supplement | 10.1038/s42003-023-05515-5 | `2da10964359ca2f3` | `bbaf1f7629449a7d` | 20 |

## The labels, as they are

- The assistant drafted them from the PDFs and supplements, and every quote was found in its PDF. The author
  ruled on the three open calls and kept all three. No second person has labeled these papers.
- The assistant read the papers in full to do this, so the rater is "author-ruled, assistant exposure".
- 62 rows are steps and packages the papers state. 50 are steps a paper does not give (48) or says it did
  not do (2).
- The tool has never been run on these papers. After the five were chosen, its text step ran on the PDFs
  with pypdf and no model call.

## What is reported

- **Headline:** label rows agreeing, of 112, per draw, with the causes of the rest.
- **Beside it:** how many of the 62 stated rows the report gives, and how many of the 50 others it reports
  anyway.
- **Post hoc, named so:** any other reading.
- Counts only. Five papers are a check of the tool on papers nobody picked, and the number is too small for
  an accuracy estimate.
- Nothing in the tool changes because of these papers until all three draws are scored.

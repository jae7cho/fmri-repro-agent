# fmri-repro-agent

`aespa-report` reads the PDF of an fMRI paper and reports which preprocessing steps and settings the paper states, which it defers to a citation or a named pipeline, and which it leaves out. The checklist is Table D.3 (preprocessing) of the [COBIDAS report](https://doi.org/10.1101/054262). Every value read from the paper is shown with the paper's own words, and every value the tool fills in is marked.

> Developed on personal time and equipment. Not affiliated with any employer.

Pre-alpha: the command, its output, and the file layout can change without notice.

## Example

A made-up methods paragraph, saved as `methods.txt`:

> Functional images were preprocessed with SPM12 (version 7771). The first four volumes of each run were discarded. The remaining volumes were corrected for slice timing, realigned to the mean image, and coregistered to each participant's T1-weighted image. The T1-weighted image was segmented, and the resulting deformation field was used to normalize the functional images to MNI space at a resolution of 2 mm. Normalized images were smoothed with a 6 mm FWHM Gaussian kernel. No distortion correction was applied.

`aespa-report methods.txt --output methods.md` made 10 model calls in under a minute. Six of the 15 rows in its report, shortened:

| Row | State | What the report gives |
|---|---|---|
| Software | reported | SPM12 7771 |
| Slice time correction | partially reported | not stated: reference, interpolation |
| Function-structure (intra-subject) coregistration | partially reported | not stated: transform, cost function |
| Spatial smoothing | reported | 6 mm, Gaussian kernel |
| Distortion correction | performed: no | "No distortion correction was applied." |
| Brain extraction | not reported | |

One line of the outline written beside the report, wrapped here:

```text
motion_correction(
    method="realigned to the mean image" [E†],
    tool=spm.Realign [D: manual],
    reference_scan="mean image" [E],
    interpolation="estimate: 2nd degree B-spline; reslice: 4th degree B-spline" [D],
    similarity_metric="least squares" [D],
    susceptibility_correction=? [?])
```

The paragraph gives the realignment target (`[E]`). The interpolation and the similarity metric are the defaults of that SPM release, taken from the knowledge base (`[D]`). Susceptibility correction is not reported (`[?]`).

## Install

`aespa-report` needs Python 3.12 or 3.13, and git.

```bash
uv tool install --python 3.12 "git+https://github.com/jae7cho/fmri-repro-agent"
```

`pipx install` takes the same address, and so does `pip install` inside a virtual environment. The [knowledge base](https://github.com/jae7cho/fmri-defaults-kb) is installed with it, at the commit this version was tested with.

**A model key is required.** Every run sends the paper's text to a language model and is billed to your account. The default model is Claude Sonnet 5.5 through the Anthropic API.

```bash
export ANTHROPIC_API_KEY=your-key
```

**GROBID is recommended.** It reads the PDF's structure, and it is the reader this version was tested with. If no server is running, the PDF is read with pypdf and the run record says so.

```bash
docker run -d --name grobid -p 8070:8070 lfoppiano/grobid:0.9.1-crf
```

## Run

```bash
aespa-report paper.pdf --output paper.md
```

This writes three files:

| File | Contents |
|---|---|
| `paper.md` | The report: every step with its settings, then one state per COBIDAS row |
| `paper.preproc.txt` | An outline of the preprocessing, one line per step, with a tag on every value |
| `paper.record.json` | The run record: every value with its quote's position in the text, and every model call |

- **Supplement.** A supplement saved beside the paper as `paper_supp.pdf` or `paper_SI.pdf` is read with it.
- **Cited papers.** When the paper leaves a step to a citation, the tool looks for the cited paper and reads the step there. It takes a PDF named `<FirstAuthor>_<year>.pdf` from the paper's folder (or from a folder given with `--corpus`), or the open-access text from Europe PMC, which it saves beside the paper. These values are listed apart and never counted as reported.
- **Plain text.** A `.txt` file is read whole, as the methods text. pypdf prints two warnings about it, which can be ignored.
- **Other models.** `--model` takes any [LiteLLM](https://docs.litellm.ai/docs/providers) model id that supports tool calling. Only Claude Sonnet 5.5 has been scored with this version.
- **Cost.** The 20 papers used in development and testing took 9 to 35 calls and one to three minutes each. Their token counts come to $0.31 to $1.01 per paper at the December 2026 price of Claude Sonnet 5.5. The command prints the calls, cost, and time when it finishes.

`aespa-report --help` lists the other options. To run with every library at its tested version, use the lock file:

```bash
git clone https://github.com/jae7cho/fmri-repro-agent
cd fmri-repro-agent/extractor_mvp
uv sync --frozen
uv run aespa-report paper.pdf --output paper.md
```

### What leaves your computer

The text of the paper, its supplement, and any cited paper the tool opens goes to the model provider. DOIs and reference entries go to Crossref, and DOIs to Europe PMC, to find cited papers and publication dates. GROBID receives the PDF, and runs on your own machine unless `AESPA_GROBID_URL` points elsewhere. For a manuscript under review, check first that you may send its text to the provider.

## Reading the report

The report calls the tool AESPA. Each COBIDAS row gets one state:

| State | Meaning |
|---|---|
| reported | The paper states the step |
| partially reported | The paper states the step and omits a detail COBIDAS asks for, which the row names. Checked only for software versions, segmentation, slice timing, coregistration, and intersubject registration |
| performed: no | The paper says the step was not done |
| deferred | The paper leaves the step to a citation, or to a pipeline it names that does the step |
| examined; the extractor could not verify what it found | The model gave an answer whose quote is not in the text or does not support it |
| flagged by the checking pass | The checking pass, a second reading by the model, considers every value in the row wrong |
| not reported | The paper does not mention the step. For Software: no package has a version |

COBIDAS asks for most steps only if they were performed, so "not reported" marks a gap in the description. Software versions are the one unconditional requirement.

A ⚑ marks a single value that the checking pass considers wrong. The bracketed tag after a row's name (`validated against labels` or `unvalidated`) is older than the tests below, which cover every row.

When a paper analyzes two or more datasets, the last section says for each one which steps the study applied and which the data provider had already applied.

In the outline, a tag after each value says where it comes from:

| Tag | Source |
|---|---|
| `[E]` | The paper, with a quote found in its text |
| `[E†]` | The paper, supplied by the checking pass, with a quote found in its text |
| `[D]` | The default of the tool or pipeline the paper names, from the knowledge base. A program's name also shows how it was checked (e.g., `[D: manual]`) |
| `[M]` | The model's inference, unconfirmed |
| `[C]` | A cited paper |
| `[?]` | Not reported |
| `[x]` | The paper says the step was not done |

## How it works

1. GROBID or pypdf turns the PDF into text, and the methods section is found by its heading. If no heading is found, the whole paper is read and the top of the report says so.
2. The model is asked whether the paper has BOLD fMRI data. If it has none, the report says that and the run ends.
3. Four model calls extract the steps, their settings, and the software, each value with a quote. The code then looks for every quote in the paper's text, and a value whose quote is not there is never shown as reported.
4. A checking pass reads the extracted values against the text and marks each one supported, wrong, or missed.
5. Steps the paper leaves to a citation are read in the cited paper.
6. The knowledge base supplies the documented defaults of the tool or pipeline the paper names. It covers 11 pipelines, 11 tools, and 7 released datasets.
7. The report is written from the stored answers with no further model call.

## How well it works

The report is compared with labels, one row per step or software package, with separate rows when a paper has several datasets or analyses. The counts are rows that agree, one count per run:

| Test set | Frozen version | Current version |
|---|---|---|
| 3 held-out papers | 41, 41, 43 of 73 | 42, 42, 41 of 73 |
| 70 NARPS team descriptions | 1,066, 1,061 of 1,531 | 1,147, 1,161 of 1,529 |

The NARPS texts are the answers of 70 teams to a form with one box per step ([Botvinik-Nezer et al., 2020](https://doi.org/10.1038/s41586-020-2314-9)), so they are tidier than a methods section. For the frozen version, the code, the model, and the labels were fixed before the runs. The tool and some NARPS labels were corrected afterward, so only the frozen counts are a blind test. The runs of the current version came before the report gave filter cutoffs stated in seconds, which the scoring does not read.

In the runs of the current version:

- **Reported.** The step was in the text in 527 of 571 and 528 of 574 such NARPS rows. In 34 more per run the text only named the pipeline that does it, and in 10 and 12 the text did not have it. On the held-out papers it was always in the text.
- **Not reported.** The step was in the text in 7 of 480 and 7 of 483 such NARPS rows, and in 1 of 30 in each held-out run. In another 56 and 58 NARPS rows the team had written that it did not do the step.
- **Missing answers are the common failure.** Of the 36 steps and software packages stated in the held-out papers, the report gave 15, 14, and 14. Most of the rest are steps a paper does in more than one way, for two datasets or two analyses, which the report did not keep apart (8, 9, and 9), and steps in one paper whose quotes could not be matched in the PDF's text (6 each). On the NARPS texts the report gave 527 and 528 of 643, and the largest group it missed is software (41 and 39 packages).
- **Runs differ.** Between the two frozen NARPS runs, 59 of 1,531 rows changed.

No second person has labeled either set. The author ruled on the paper labels, two of the three papers from a model's draft. The NARPS labels were drafted and checked by models. The runs reached the model through the Claude Code command line. Runs with an API key use the same prompts and have not been scored. [DESIGN_narps.md](docs/design/DESIGN_narps.md), the [held-out freeze](docs/FREEZE_heldout_2026-12-20.md), and the [DEVLOG](DEVLOG.md) have the methods, the causes, and every earlier count.

## Limits

- With GROBID, the text in tables, figures, and captions is not read, so a setting given only there comes out as not reported.
- The report covers preprocessing. Acquisition parameters, first-level models, and group statistics are left out, and resting-state measures are listed without being counted.
- The tool is meant for BOLD fMRI in people at 1.5T and 3T: task, resting state, or naturalistic. Laminar 7T, other contrasts such as VASO, animal imaging, and clinical decisions are out of scope. The only check it makes is for BOLD fMRI data.

## Repository

| Path | Contents |
|---|---|
| `extractor_mvp/` | The extractor behind `aespa-report`, with its tests, batch configurations, and scoring scripts |
| `src/fmri_repro/` | The data model for a paper's preprocessing, and the lookups in the knowledge base |
| `schema/` | The data model as JSON Schema, one file per version |
| `ground_truth/` | Labels used for scoring. [CORPUS_AND_QUOTATION.md](ground_truth/CORPUS_AND_QUOTATION.md) says what is held back and why |
| `docs/` | Design notes, labeling protocols, and the freeze records of the tests |

[CONTRIBUTING.md](CONTRIBUTING.md) covers the development environment and how to change the knowledge base.

**Planned.** The long-term aim is a replication package built from the extracted steps: BIDS metadata, an fMRIPrep configuration, and a BIDS Stats Models file. The tool produces none of these yet. [ORIGINS.md](docs/ORIGINS.md) has the motivation and the original design.

## Citation

See [CITATION.cff](CITATION.cff).

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

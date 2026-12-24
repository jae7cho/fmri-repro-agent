# extractor_mvp

The extractor behind `aespa-report`. It turns the text of an fMRI paper into preprocessing steps and settings, each with a quote from the paper, and writes the report. The [main README](../README.md) covers installation, use, how to read a report, and the test results.

## Development

The package is built from the folder above, together with `src/fmri_repro`. The `pyproject.toml` here sets up the extractor's development environment:

```bash
cd extractor_mvp
uv sync --all-extras
uv run pytest -m "not live"
```

[CONTRIBUTING.md](../CONTRIBUTING.md) has the details.

## Code

`full_report.py` takes one paper through these modules of `src/extractor_mvp/`, in this order:

| Module | What it does |
|---|---|
| `grobid_source.py`, `pdf_loader.py` | Turn the PDF into text, with GROBID or pypdf |
| `methods_finder.py` | Finds the methods section by its heading |
| `fmri_gate.py` | Asks whether the paper has BOLD fMRI data |
| `extractor.py`, `coverage_extractor.py` | Extract the steps, their settings, and the software, each with a quote |
| `span_resolver.py`, `quote_support.py` | Find each quote in the text, and check that it supports its value |
| `verifier.py` | The checking pass: a second reading of the extracted values |
| `citation_hop.py` | Reads a step in the cited paper it is left to |
| `software_scan.py` | Finds the tools the knowledge base knows, and asks what each was used for |
| `resolution_call.py` | Matches the paper's pipeline and realignment tool to the knowledge base |
| `dataset_steps.py` | Asks which steps were applied to each dataset, and by whom |
| `cobidas.py`, `render.py`, `pseudocode.py` | Write the checklist rows, the report, and the outline |

`scripts/` holds the scorers, which `score_arms.py` runs together, the script that builds the NARPS test (`narps.py`), and one-off checks. `configs/` holds the settings of past batch runs. `results/` is for run output and `citation_cache/` for the batch runner's cited papers. Git ignores the contents of both.

## Text source

`batch.load_text` reads a PDF through GROBID. It falls back to pypdf when no server answers, or when GROBID returns far less text than pypdf. The tested server is the CRF image:

```bash
docker run -d --name grobid -p 8070:8070 lfoppiano/grobid:0.9.1-crf
```

`--text-source pypdf`, or `AESPA_TEXT_SOURCE=pypdf`, reads with pypdf directly. In the run record, `text_source.text_source` names the source used (`grobid-0.9.1-crf` or `pypdf`), and `text_source.text_source_fallback` says why GROBID was not used. [grobid_rerun_v1.md](../docs/findings/grobid_rerun_v1.md) compares the two.

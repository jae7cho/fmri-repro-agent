"""Who applied each preprocessing step, per dataset (the author's words of 2026-12-07: "let's first
fix the multi dataset issue", "Yes, run the check", "Yes, model pairing").

One call per paper, after the resolution call: for each dataset whose fMRI data the study analyses
and each preprocessing step, who applied that step to that dataset's data -- the study, the data
provider (the study used released preprocessed data), not done, or not stated -- with the sentence
that says so. The prompt is the one tested on 2026-12-05 and 2026-12-07
(``results/fix15_dataset_steps_test_2026-12-05``): on marek_2022, greene_2022 and yang_2025 two
draws gave the same answers.

The answer travels beside the schema in the record's own key ``dataset_steps``; it changes no field
of ``preprocessing``. The report shows it after the coverage, not counted. Each quote is checked
against the text the call read (``quote_resolved``). A failed call is a state, never an exception.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

from extractor_mvp.span_resolver import resolve_quote

#: step key -> the words the prompt uses; the keys are the label cards' names (smoothing and
#: filtering apart)
STEPS: dict[str, str] = {
    "motion": "motion correction",
    "slice_time_correction": "slice timing correction",
    "distortion_correction": "susceptibility distortion correction",
    "gradient_distortion_correction": "gradient nonlinearity distortion correction",
    "brain_extraction": "brain extraction (skull stripping)",
    "segmentation": "tissue segmentation",
    "coregistration": "coregistration of functional to anatomical images",
    "intersubject_registration": "registration to a template (normalization)",
    "intensity_correction": "intensity correction or normalization",
    "nonsteadystate_removal": "removal of initial non-steady-state volumes",
    "despike": "despiking",
    "nuisance_regression": "nuisance regression",
    "compcor": "CompCor",
    "ica_denoise": "ICA-based denoising",
    "scrub": "scrubbing or censoring of high-motion volumes",
    "smoothing": "spatial smoothing",
    "filtering": "temporal filtering",
}

Step = Literal[
    "motion",
    "slice_time_correction",
    "distortion_correction",
    "gradient_distortion_correction",
    "brain_extraction",
    "segmentation",
    "coregistration",
    "intersubject_registration",
    "intensity_correction",
    "nonsteadystate_removal",
    "despike",
    "nuisance_regression",
    "compcor",
    "ica_denoise",
    "scrub",
    "smoothing",
    "filtering",
]
Who = Literal["study", "data_provider", "not_done", "not_stated"]

PROMPT = """Below is the text of a study. For each dataset whose fMRI data the study analyses, say,
for each preprocessing step listed, who applied that step to that dataset's data:
- "study": the authors applied it, as the paper describes or cites;
- "data_provider": it was done before the data were released, and the study used the released
  preprocessed data;
- "not_done": the paper says it was not applied to this dataset's data;
- "not_stated": the paper does not say.
Give the dataset in the paper's own words. For every answer other than "not_stated", give the
sentence that supports it, copied exactly from the text.

Steps (key: step):
{steps}

Text:
{text}
"""


class StepAnswer(BaseModel):
    step: Step
    who: Who
    quote: str | None = None


class DatasetAnswer(BaseModel):
    dataset: str
    steps: list[StepAnswer]


class DatasetStepsAnswer(BaseModel):
    datasets: list[DatasetAnswer]


def build_prompt(text: str) -> str:
    return PROMPT.format(steps="\n".join(f"- {k}: {v}" for k, v in STEPS.items()), text=text)


def interpret(answer: DatasetStepsAnswer, text: str) -> dict[str, Any]:
    """The stored form: every dataset and step as answered, each quote checked against ``text``."""
    datasets = []
    for d in answer.datasets:
        steps = []
        for s in d.steps:
            quote = (s.quote or "").strip() or None
            resolved = quote is not None and resolve_quote(quote, text).span is not None
            steps.append({"step": s.step, "who": s.who, "quote": quote, "quote_resolved": resolved})
        datasets.append({"dataset": d.dataset, "steps": steps})
    return {"status": "ok", "datasets": datasets}


def run_dataset_steps(text: str, model: str, *, client: Any, meter: Any = None) -> dict[str, Any]:
    """One metered call; never raises (a failed call is a state)."""
    from extractor_mvp.citation_hop import _create, json_safe

    if meter is not None:
        meter.label = "dataset_steps"
    safe = json_safe(text)
    try:
        answer = _create(client, model, build_prompt(safe), DatasetStepsAnswer)
    except Exception as exc:
        return {"status": "call_failed", "error": f"{type(exc).__name__}: {exc}"[:500]}
    return interpret(answer, safe)


def who(record: dict[str, Any], dataset: str, step: str) -> str:
    """The answer for one dataset and step; "not_stated" when the answer leaves it out."""
    for d in (record.get("dataset_steps") or {}).get("datasets") or []:
        if d.get("dataset") == dataset:
            return next(
                (s["who"] for s in d.get("steps") or [] if s.get("step") == step), "not_stated"
            )
    return "not_stated"


def dataset_steps_block(record: dict[str, Any]) -> str:
    """The report's section, after the coverage (not counted): one line per dataset and step the
    answer says something about. "" when the call found fewer than two datasets or failed."""
    found = record.get("dataset_steps") or {}
    datasets = found.get("datasets") or []
    if found.get("status") != "ok" or len(datasets) < 2:
        return ""
    words = {
        "study": "the study",
        "data_provider": "the data provider (released preprocessed data)",
        "not_done": "not done",
    }
    lines = ["", "## Preprocessing per dataset (who applied each step; not counted above)", ""]
    for d in datasets:
        lines.append(f"- **{d['dataset']}**")
        for s in d.get("steps") or []:
            if s["who"] == "not_stated":
                continue
            unchecked = "" if s.get("quote_resolved") else " (quote not found in the text)"
            lines.append(f"  - {STEPS.get(s['step'], s['step'])}: {words[s['who']]}{unchecked}")
        if all(s["who"] == "not_stated" for s in d.get("steps") or []):
            lines.append("  - nothing stated")
    return "\n".join(lines) + "\n"

"""The per-dataset call, kept beside the schema in the record's own key (the author's words of
2026-12-07: "let's first fix the multi dataset issue", "Yes, model pairing")."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from extractor_mvp.dataset_steps import (
    STEPS,
    DatasetAnswer,
    DatasetStepsAnswer,
    StepAnswer,
    build_prompt,
    dataset_steps_block,
    run_dataset_steps,
    who,
)

TEXT = (
    "We used the HCP minimally preprocessed data. "
    'For the "local" sample, images were realigned with SPM12 and smoothed with a 6 mm kernel.'
)


class _Stub:
    def __init__(self, answer: Any) -> None:
        self.answer = answer
        self.prompts: list[str] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> Any:
        assert kwargs["response_model"] is DatasetStepsAnswer
        self.prompts.append(kwargs["messages"][0]["content"])
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def _answer() -> DatasetStepsAnswer:
    return DatasetStepsAnswer(
        datasets=[
            DatasetAnswer(
                dataset="HCP",
                steps=[
                    StepAnswer(
                        step="motion",
                        who="data_provider",
                        quote="We used the HCP minimally preprocessed data.",
                    ),
                    StepAnswer(step="smoothing", who="not_stated"),
                ],
            ),
            DatasetAnswer(
                dataset="local sample",
                steps=[
                    StepAnswer(step="motion", who="study", quote="images were realigned with SPM9"),
                ],
            ),
        ]
    )


def test_the_prompt_lists_every_step_and_the_text() -> None:
    p = build_prompt("THE TEXT")
    assert all(f"- {k}: {v}" in p for k, v in STEPS.items())
    assert p.rstrip().endswith("THE TEXT")


def test_one_call_each_quote_checked_and_a_failed_call_is_a_state() -> None:
    stub = _Stub(_answer())
    out = run_dataset_steps(TEXT, "m", client=stub)
    assert len(stub.prompts) == 1
    # the text reaches the model with its double quotes made apostrophes (json_safe)
    assert "For the 'local' sample" in stub.prompts[0]
    assert out["status"] == "ok"
    hcp, local = out["datasets"]
    assert hcp["steps"][0] == {
        "step": "motion",
        "who": "data_provider",
        "quote": "We used the HCP minimally preprocessed data.",
        "quote_resolved": True,
    }
    assert hcp["steps"][1]["quote"] is None and not hcp["steps"][1]["quote_resolved"]
    assert local["steps"][0]["quote_resolved"] is False  # SPM9 is not in the text
    failed = run_dataset_steps(TEXT, "m", client=_Stub(RuntimeError("boom")))
    assert failed == {"status": "call_failed", "error": "RuntimeError: boom"}


def test_who_reads_one_dataset_and_step() -> None:
    record = {"dataset_steps": run_dataset_steps(TEXT, "m", client=_Stub(_answer()))}
    assert who(record, "HCP", "motion") == "data_provider"
    assert who(record, "HCP", "despike") == "not_stated"
    assert who(record, "elsewhere", "motion") == "not_stated"


def test_the_report_shows_two_or_more_datasets_only() -> None:
    record = {"dataset_steps": run_dataset_steps(TEXT, "m", client=_Stub(_answer()))}
    block = dataset_steps_block(record)
    assert "## Preprocessing per dataset" in block
    assert (
        "- **HCP**\n  - motion correction: the data provider (released preprocessed data)" in block
    )
    assert "spatial smoothing" not in block  # not stated: not listed
    assert "- **local sample**\n  - motion correction: the study (quote not found in the text)" in (
        block
    )
    one = {"status": "ok", "datasets": record["dataset_steps"]["datasets"][:1]}
    assert dataset_steps_block({"dataset_steps": one}) == ""
    assert dataset_steps_block({"dataset_steps": {"status": "call_failed"}}) == ""
    assert dataset_steps_block({}) == ""

"""The post-hoc second reading of dataset rows (scripts/posthoc_whole_paper_answer.py, 2026-12-01)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from posthoc_whole_paper_answer import (
    PINNED_SCORE_FIELD,
    score_field_whole_paper,
    second_reading,
)

from extractor_mvp import applies_to_scoring as ats
from extractor_mvp.applies_to_scoring import LabelVariant, PredictedVariant


def _eq(pred: object, label: object) -> bool:
    return pred == label


_TWO_DATASETS = [LabelVariant("ABCD", "reported"), LabelVariant("HCP", "deferred")]


def test_a_whole_paper_answer_is_scored_against_every_dataset_row() -> None:
    whole = [PredictedVariant("all", "reported")]
    fs = score_field_whole_paper(_TWO_DATASETS, whole, _eq)
    assert fs.label_classes == [("ABCD", "matched_correct"), ("HCP", "matched_wrong")]
    assert (fs.outcome, fs.matches, fs.spurious) == ("wrong", [0, 0], [])
    same = [LabelVariant("ABCD", "reported"), LabelVariant("HCP", "reported")]
    assert score_field_whole_paper(same, whole, _eq).outcome == "correct"
    # the pinned rule compares none of them: collapsed when one row's value is equal, else missed
    assert PINNED_SCORE_FIELD(_TWO_DATASETS, whole, _eq).outcome == "collapsed"
    other = [PredictedVariant("all", "not_reported")]
    pinned = PINNED_SCORE_FIELD(_TWO_DATASETS, other, _eq)
    assert [c for _, c in pinned.label_classes] == ["missed", "missed"]
    assert [c for _, c in score_field_whole_paper(_TWO_DATASETS, other, _eq).label_classes] == [
        "matched_wrong",
        "matched_wrong",
    ]


def test_everything_else_is_the_pinned_rule() -> None:
    cases = [
        # a label "all" row against a whole-paper answer, and against parts (split)
        ([LabelVariant("all", "reported")], [PredictedVariant("all", "reported")]),
        ([LabelVariant("all", "reported")], [PredictedVariant("ABCD", "reported")]),
        # a record with parts of its own, matched by name
        (_TWO_DATASETS, [PredictedVariant("ABCD", "reported"), PredictedVariant("HCP", "x")]),
        # no prediction
        (_TWO_DATASETS, []),
    ]
    for labels, preds in cases:
        assert score_field_whole_paper(labels, preds, _eq) == PINNED_SCORE_FIELD(labels, preds, _eq)


def test_the_replacement_is_scoped_and_put_back() -> None:
    import preproc_rows_scoring as base
    import score_smoothing_filtering as sf

    before = (ats.score_field, base.score_field, sf.score_field)
    assert before == (PINNED_SCORE_FIELD,) * 3
    with second_reading():
        assert (ats.score_field, base.score_field, sf.score_field) == (score_field_whole_paper,) * 3
    assert (ats.score_field, base.score_field, sf.score_field) == before


def test_software_names_pair_by_the_second_pairing_inside_the_reading() -> None:
    import preproc_rows_scoring_v2 as v2
    from posthoc_whole_paper_answer import PINNED_SAME_PACKAGE, same_package_second

    pairs = [("SPM", "SPM12"), ("Rex", "R package Rex"), ("ICA-FIX", "ICA-FIX denoised release")]
    for a, b in pairs:
        assert not PINNED_SAME_PACKAGE(a, b)
        assert same_package_second(a, b)
    assert not same_package_second("FSL", "AFNI")
    assert v2.same_package is PINNED_SAME_PACKAGE
    with second_reading():
        assert v2.same_package is same_package_second
    assert v2.same_package is PINNED_SAME_PACKAGE


def _motion_record(words: str, base: str | None) -> dict[str, object]:
    method = {"extraction": {"status": "EXTRACTED", "value": {"verbatim": words}}}
    pipeline = {"extraction": {"status": "EXTRACTED", "value": {"name": base}}} if base else {}
    return {
        "preprocessing": {
            "base_pipeline": pipeline,
            "steps": [{"kind": "motion_correction", "method": method}],
        }
    }


def test_a_described_motion_method_is_read_as_the_named_package_inside_the_reading() -> None:
    import score_motion
    from posthoc_whole_paper_answer import PINNED_RECORD_METHOD, record_method_second

    described = _motion_record("realignment", "SPM12")
    assert PINNED_RECORD_METHOD(described).state == "described_only"
    rec = record_method_second(described)
    assert (rec.state, rec.value) == ("named_tool", "SPM12")
    # a listed pipeline is not a package; no base pipeline reads as before
    assert record_method_second(_motion_record("realignment", "CONN toolbox")).state == (
        "described_only"
    )
    assert record_method_second(_motion_record("realignment", None)).state == "described_only"
    # a named tool keeps its own words
    assert record_method_second(_motion_record("MCFLIRT", "FSL")).value == "MCFLIRT"
    assert score_motion.record_method is PINNED_RECORD_METHOD
    with second_reading():
        assert score_motion.record_method is record_method_second
    assert score_motion.record_method is PINNED_RECORD_METHOD


def _ds(name: str, **whos: str) -> dict[str, object]:
    return {"dataset": name, "steps": [{"step": k, "who": v} for k, v in whos.items()]}


def test_a_dataset_row_reads_its_state_from_the_per_dataset_answer() -> None:
    from posthoc_whole_paper_answer import dataset_state

    released = _ds("HCP", motion="data_provider", despike="not_stated", scrub="not_done")
    own = _ds("Yale", motion="study", despike="not_stated")
    silent = _ds("UKB", despike="not_stated")  # no step by the study: came preprocessed
    both = [released, own, silent]
    assert dataset_state(both, ["HCP"], "motion") is None  # described: keeps the reading's
    assert dataset_state(both, ["Yale"], "motion") is None
    assert dataset_state(both, ["HCP"], "despike") == "deferred"
    assert dataset_state(both, ["UKB"], "despike") == "deferred"
    assert dataset_state(both, ["Yale"], "despike") == "not_reported"
    assert dataset_state(both, ["HCP"], "scrub") == "stated_not_performed"
    assert dataset_state(both, ["HCP", "UKB"], "despike") == "deferred"
    assert dataset_state(both, ["HCP", "Yale"], "despike") is None  # they read differently
    assert dataset_state(both, ["elsewhere"], "despike") is None


def test_the_wrapper_sets_paired_dataset_rows_and_lists_unpaired_parts(tmp_path: Path) -> None:
    import json
    from dataclasses import dataclass, field

    import posthoc_whole_paper_answer as pw

    @dataclass
    class Row:
        sheet: str
        paper_id: str
        applies_to: str

    @dataclass
    class Scored:
        row: Row
        outcome: str
        record_state: str | None = None
        values: dict[str, str] = field(default_factory=dict)

    (tmp_path / "papers").mkdir()
    record = {
        "dataset_steps": {
            "status": "ok",
            "datasets": [_ds("HCP release", despike="not_stated", motion="data_provider"),
                         _ds("Yale data", despike="not_stated", motion="study")],
        }
    }  # fmt: skip
    (tmp_path / "papers" / "p.json").write_text(json.dumps(record))
    (tmp_path / pw.PAIRS_STORE).write_text(json.dumps({"p|HCP": ["HCP release"]}))
    rows = [
        Scored(Row("despike", "p", "HCP"), "missed"),
        Scored(Row("despike", "p", "Yale"), "scored", "reported"),
        Scored(Row("despike", "p", "all"), "scored", "reported"),
        Scored(Row("motion", "p", "HCP"), "scored", "named_tool"),
    ]
    wrapped = pw.with_dataset_states(lambda labels, records: rows)
    pw.ARM.update(dir=None, needed=set())
    assert [s.outcome for s in wrapped([], {})] == ["missed", "scored", "scored", "scored"]
    pw.ARM["dir"] = tmp_path
    try:
        out = wrapped([], {})
    finally:
        pw.ARM.update(dir=None)
    assert (out[0].outcome, out[0].record_state) == ("scored", "deferred")
    assert out[1].record_state == "reported"  # not paired yet: as before, and listed
    assert pw.ARM["needed"] == {("p", "Yale")}
    assert out[2].record_state == "reported" and out[3].record_state == "named_tool"
    pw.ARM["needed"] = set()


def test_the_three_score_functions_are_wrapped_inside_the_reading_only() -> None:
    import preproc_rows_scoring as base
    import preproc_rows_scoring_v2 as v2
    import score_smoothing_filtering as sf

    before = (base.score, v2.score, sf.score)
    with second_reading():
        assert all(m.score.__wrapped__ is f for m, f in zip((base, v2, sf), before, strict=True))
    assert (base.score, v2.score, sf.score) == before

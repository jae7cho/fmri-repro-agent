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

"""The author's rule of 2026-11-29 on "deferred" and "not reported" in a paper that names a listed
pipeline (pipeline_steps.py, cobidas._by_pipeline, the two FieldRow fields flatten sets)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

import extractor_mvp.batch as batch
from conftest import _FILLER, _canned_payload, stub_client
from extractor_mvp.cobidas import (
    assess_coverage,
    kind_state,
    mapped_rows,
    pipeline_rule_note,
    row_state,
)
from extractor_mvp.extraction_result import FieldExtractionResult
from extractor_mvp.extractor import extract
from extractor_mvp.pipeline_steps import PIPELINE_STEPS, STEPS, performs, pipelines_named
from extractor_mvp.render import FieldRow, flatten

DEFERRED, MISSING, EXTRACTED = "DEFERRED_TO_CITATION", "MISSING_FROM_PAPER", "EXTRACTED"


def _row(kind: str, name: str, status: str, **kw: Any) -> FieldRow:
    kw.setdefault("left_missing_reason", "not_stated_in_text" if status == MISSING else None)
    return FieldRow(path=f"{kind}.{name}", group=kind, state=status, extraction_status=status, **kw)


def _step(kind: str, status: str, pipelines: tuple[str, ...], to_pipeline: bool = True) -> list:
    """A step with its ``performed`` missing and one more field of ``status``."""
    blanket = status == DEFERRED and to_pipeline
    return [
        _row(kind, "performed", MISSING, pipelines=pipelines),
        _row(kind, "method", status, pipelines=pipelines, deferred_to_pipeline=blanket),
    ]


def test_the_table_has_every_step_for_every_pipeline() -> None:
    assert set(PIPELINE_STEPS) >= {"hcp_minimal", "abcd_daic", "abcd_bids", "conn", "fmriprep"}
    for steps in PIPELINE_STEPS.values():
        assert tuple(steps) == STEPS and set(steps.values()) <= {"yes", "no", "depends"}
    assert PIPELINE_STEPS["hcp_minimal"]["slice_time_correction"] == "no"
    assert PIPELINE_STEPS["conn"]["slice_time_correction"] == "yes"
    # the author's ruling of 2026-12-02
    for step in (
        "coregistration",
        "distortion_correction",
        "gradient_distortion_correction",
        "intensity_correction",
        "nonsteadystate_removal",
        "despike",
    ):
        assert PIPELINE_STEPS["conn"][step] == "yes"
    assert PIPELINE_STEPS["abcd_bids"]["nonsteadystate_removal"] == "yes"


def test_a_name_names_its_listed_pipelines_and_a_package_names_none() -> None:
    assert pipelines_named("HCP minimal preprocessing pipeline") == ("hcp_minimal",)
    assert pipelines_named("Conn toolbox's default preprocessing pipeline") == ("conn",)
    abcd = "ABCD Data Analysis and Informatics Core's standardized pipeline"
    assert pipelines_named(abcd) == ("abcd_daic",)
    three = "HCP minimal preprocessing (HCP-YA, HCP-D); fMRIPrep (EFNY); XCP-D (postprocessing)"
    assert pipelines_named(three) == ("hcp_minimal", "fmriprep", "xcp_d")
    for package in ("SPM99", "AFNI", "FMRIB Software Library", "XCP Engine", "", None):
        assert pipelines_named(package) == ()


def test_several_pipelines_perform_a_step_when_one_does() -> None:
    assert performs(("hcp_minimal",), "slice_time_correction") == "no"
    assert performs(("hcp_minimal", "conn"), "slice_time_correction") == "yes"
    assert performs(("hcp_minimal",), "smoothing") is None  # "depends" rules nothing
    assert performs(("hcp_minimal", "fmriprep"), "slice_time_correction") is None  # no and depends
    assert performs((), "smoothing") is None and performs(("conn",), "motion_correction") is None


def test_a_blanket_deferral_of_a_step_the_pipeline_does_not_perform_is_not_reported() -> None:
    hcp = ("hcp_minimal",)
    assert kind_state(_step("slice_time_correction", DEFERRED, hcp)) == "not_reported"
    assert kind_state(_step("ica_denoise", DEFERRED, ("conn",))) == "not_reported"
    # the pipeline performs it: the deferral stands
    assert kind_state(_step("brain_extraction", DEFERRED, hcp)) == "deferred"
    # the step is deferred to some other source: the paper mentions it, and it stays deferred
    other = _step("slice_time_correction", DEFERRED, hcp, to_pipeline=False)
    assert kind_state(other) == "deferred"


def test_a_step_the_pipeline_performs_is_deferred_where_the_record_states_nothing() -> None:
    assert kind_state(_step("brain_extraction", MISSING, ("conn",))) == "deferred"
    assert kind_state(_step("compcor", MISSING, ("conn",))) == "deferred"
    assert kind_state(_step("ica_denoise", MISSING, ("conn",))) == "not_reported"


def test_depends_no_pipeline_and_a_stated_step_keep_their_states() -> None:
    hcp = ("hcp_minimal",)
    assert kind_state(_step("spatial_smoothing", DEFERRED, hcp)) == "deferred"  # depends
    assert kind_state(_step("spatial_smoothing", MISSING, hcp)) == "not_reported"
    assert kind_state(_step("slice_time_correction", DEFERRED, ())) == "deferred"  # no pipeline
    assert kind_state(_step("brain_extraction", MISSING, ())) == "not_reported"
    stated = [
        _row("slice_time_correction", "performed", EXTRACTED, value=True, pipelines=hcp),
        _row("slice_time_correction", "method", MISSING, pipelines=hcp),
    ]
    assert kind_state(stated) != "not_reported"
    not_run = [_row("slice_time_correction", "performed", EXTRACTED, value=False, pipelines=hcp)]
    assert kind_state(not_run) == "performed_no"  # "we did not run it" is its own state


def test_the_report_rows_follow_and_the_gradient_row_reads_its_own_step() -> None:
    """fMRIPrep: distortion correction depends, gradient distortion correction is not performed;
    both report rows read the one distortion_correction step."""
    rows = _step("distortion_correction", DEFERRED, ("fmriprep",)) + _step(
        "brain_extraction", MISSING, ("fmriprep",)
    )
    cov = {rc.row.row_id: rc for rc in assess_coverage(rows, None)}
    assert row_state(cov["distortion_correction"], rows) == "deferred"
    assert row_state(cov["gradient_distortion_correction"], rows) == "not_reported"
    assert cov["gradient_distortion_correction"].addressed is False
    assert row_state(cov["brain_extraction"], rows) == "deferred"
    assert cov["brain_extraction"].addressed is True


def test_a_field_map_correction_leaves_the_gradient_row_to_the_named_pipeline() -> None:
    """2026-12-23: a paper that reports its field-map correction and names a pipeline. The gradient
    row is read as if the step were silent: deferred where the pipeline corrects for it (HCP), not
    reported where it does not (fMRIPrep)."""
    k = "distortion_correction"
    for pipeline, want, note in (
        (
            "hcp_minimal",
            "deferred",
            "not stated in the paper; the pipeline it names performs this step",
        ),
        ("fmriprep", "not_reported", None),
    ):
        rows = [
            _row(k, "performed", EXTRACTED, value=True, pipelines=(pipeline,)),
            _row(k, "source", EXTRACTED, value=["susceptibility_fieldmap"], pipelines=(pipeline,)),
        ]
        cov = {rc.row.row_id: rc for rc in assess_coverage(rows, None)}
        rc = cov["gradient_distortion_correction"]
        assert row_state(rc, rows) == want and rc.addressed is (want == "deferred")
        assert pipeline_rule_note(want, mapped_rows(rc, rows), rc.row.row_id) == note
        assert row_state(cov[k], rows) == "reported"


def test_a_state_the_rule_decided_says_why_and_any_other_state_says_nothing() -> None:
    down = _step("slice_time_correction", DEFERRED, ("hcp_minimal",))
    assert kind_state(down) == "not_reported"
    assert pipeline_rule_note("not_reported", down) == (
        "the pipeline it is deferred to does not perform this step"
    )
    up = _step("brain_extraction", MISSING, ("conn",))
    assert pipeline_rule_note(kind_state(up), up) == (
        "not stated in the paper; the pipeline it names performs this step"
    )
    for rows in (
        _step("brain_extraction", DEFERRED, ("hcp_minimal",)),  # deferred, and the pipeline does it
        _step("ica_denoise", MISSING, ("conn",)),  # not reported, and the pipeline does not
        _step("slice_time_correction", DEFERRED, ()),  # no listed pipeline
        _step("slice_time_correction", DEFERRED, ("hcp_minimal",), to_pipeline=False),
    ):
        assert pipeline_rule_note(kind_state(rows), rows) is None


def test_flatten_marks_the_step_rows_of_a_paper_that_names_a_listed_pipeline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from fmri_repro.spec.migrations import parse_any_version

    sentence = "Data were preprocessed with the HCP minimal preprocessing pipeline."
    text = f"Methods\n{sentence}\n{_FILLER}\nResults\nFindings.\n{_FILLER}"
    pdf = tmp_path / "p_2020.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    monkeypatch.setattr(batch, "load_pdf_text", lambda p: (text, "pypdf"))

    def fake_extract(paper: Any, model: str, **kw: Any) -> Any:
        payload = _canned_payload()
        payload.base_pipeline_name = FieldExtractionResult(
            status="extracted",
            value="HCP minimal preprocessing pipeline",
            verbatim_quote="preprocessed with the HCP minimal preprocessing pipeline",
        )
        payload.target_space = FieldExtractionResult(
            status="deferred",
            ref_string="(12)",
            deferral_sentence=sentence,
            target_kind="paper",
        )
        payload.resolution_mm = FieldExtractionResult(status="missing")
        return extract(paper, model, client=stub_client(payload))

    monkeypatch.setattr(batch, "extract", fake_extract)
    r = batch.process_paper("p_2020", pdf, "m")
    rows = flatten(parse_any_version(r.extraction_json["preprocessing"]))  # type: ignore[index]
    steps = [x for x in rows if x.group != "base_pipeline"]
    assert steps and all(x.pipelines == ("hcp_minimal",) for x in steps)
    assert all(x.pipelines == () for x in rows if x.group == "base_pipeline")
    target = next(x for x in rows if x.path == "spatial_normalization.target_space")
    # its ref is a citation number, and its sentence is the base pipeline's
    assert target.extraction_status == DEFERRED and target.deferred_to_pipeline is True
    assert not any(x.deferred_to_pipeline for x in steps if x is not target)


def test_a_pipeline_named_only_by_a_deferral_counts_as_named(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """silchenko_2023: the base pipeline is read as a package, and one field is deferred to the
    ICA-FIX denoised HCP dataset. Every step row then carries that pipeline."""
    from fmri_repro.spec.migrations import parse_any_version

    assert pipelines_named("ICA-FIX denoised HCP dataset (Salimi-Khorshidi et al., 2014)") == (
        "hcp_icafix",
    )
    used = "Images were transformed to MNI152 space using the FMRIB Software Library."
    release = "We used the ICA-FIX denoised HCP dataset for every subject."
    text = f"Methods\n{used}\n{release}\n{_FILLER}\nResults\nFindings.\n{_FILLER}"
    pdf = tmp_path / "p_2020.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    monkeypatch.setattr(batch, "load_pdf_text", lambda p: (text, "pypdf"))

    def fake_extract(paper: Any, model: str, **kw: Any) -> Any:
        payload = _canned_payload()
        payload.base_pipeline_name = FieldExtractionResult(
            status="extracted",
            value="FMRIB Software Library",
            verbatim_quote="using the FMRIB Software Library",
        )
        payload.target_space = FieldExtractionResult(
            status="deferred",
            ref_string="ICA-FIX denoised HCP dataset",
            deferral_sentence=release,
            target_kind="pipeline",
        )
        payload.resolution_mm = FieldExtractionResult(status="missing")
        return extract(paper, model, client=stub_client(payload))

    monkeypatch.setattr(batch, "extract", fake_extract)
    r = batch.process_paper("p_2020", pdf, "m")
    rows = flatten(parse_any_version(r.extraction_json["preprocessing"]))  # type: ignore[index]
    steps = [x for x in rows if x.group != "base_pipeline"]
    assert steps and all(x.pipelines == ("hcp_icafix",) for x in steps)
    target = next(x for x in rows if x.path == "spatial_normalization.target_space")
    assert target.deferred_to_pipeline is True
    # a step the record states nothing about: the release's pipeline performs brain extraction,
    # and does not correct slice timing
    brain = [x for x in rows if x.group == "brain_extraction"]
    slice_timing = [x for x in rows if x.group == "slice_time_correction"]
    assert brain and kind_state(brain) == "deferred"
    assert slice_timing and kind_state(slice_timing) == "not_reported"

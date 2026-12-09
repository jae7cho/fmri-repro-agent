"""D4 of DESIGN_prompt_schema_2026-11 (2026-11-26): the term-and-member contract.

The author's ruling C7: for a field that has a list of members the model returns the paper's
words and the member it reads them as, and the alias table checks that member. C22 (built as
recommended, put to the author): a member a block of the field keeps off the words is refused
from the model too. C9: several scrub thresholds in one stated format. Every sentence and wording
here is constructed; none is a paper's.
"""

from __future__ import annotations

import dataclasses
import json
import re
import sys
import typing
import unicodedata
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fmri_repro.spec.preprocessing import SpecifiedTerm

from extractor_mvp import coverage_fields as cf
from extractor_mvp import render
from extractor_mvp.batch import supplement_marker
from extractor_mvp.coverage_extractor import (
    DETREND_RULE_WITHHELD,
    SPATIAL_PROMPT,
    TEMPORAL_VOLUME_PROMPT,
    SpatialExtraction,
    TemporalVolumeExtraction,
    extract_coverage,
)
from extractor_mvp.extraction_result import (
    NO_MEMBER,
    FieldExtractionResult,
    StepFieldResult,
    TermFieldResult,
    TermVariantResult,
    VariantResult,
)
from extractor_mvp.extractor import (
    _FIELD_SPECS,
    EXTRACTION_PROMPT,
    PER_ACQUISITION_EXTRACTION_PROMPT,
    ExtractionDiagnostic,
    PreprocessingExtraction,
    _checked_term,
    _checked_term_list,
    _process_field,
    member_notes,
    member_read,
)
from extractor_mvp.parsed_paper import ParsedPaper
from extractor_mvp.prompt_rules import PREPROCESSING_RULES
from extractor_mvp.quote_support import (
    _unjoined_tokens,
    numbers_stated,
    phrase_in_quote,
    stopped_wording_named,
    term_from_quote,
    tokens,
    words_stand_in,
)
from extractor_mvp.rechecks import recheck_record
from extractor_mvp.verifier import VERIFIER_PROMPT, VerifierExtraction, compact_draft

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import reresolve_terms as rr
import term_audit as ta

SPEC = {s.dotted: s for s in cf.COVERAGE_SPECS}
SPEC_AUDIT = {f.dotted: f for f in ta.vocabulary().values()}
SHARED = {dotted: (field_id, literal, t) for _attr, field_id, dotted, literal, t in _FIELD_SPECS}

CRITERION = "scrub.criterion"
TRANSFORM = "coregistration.transform"
ORDER = "slice_time_correction.relative_to_motion_correction"
PHYSIO = "nuisance_regression.physio_regressors"
TISSUE = "nuisance_regression.tissue_regressors"
SPACE = "spatial_normalization.target_space"

FD = "Volumes with framewise displacement above 0.5 mm were censored."
TISSUES = "Nuisance regressors were white matter, CSF and the global signal."
NON_RIGID = "Functional images were aligned to the T1 with a non-rigid transformation."
AFTER_STC = "Realignment was performed after slice timing correction."
SYMMETRIC = "Images were warped to the MNI152 2009c symmetric template."


def _term(verbatim: str, resolved: str | None, resolution: str) -> SpecifiedTerm[Any]:
    return SpecifiedTerm[str](verbatim=verbatim, resolved=resolved, resolution=resolution)


def _coverage(
    dotted: str,
    value: str,
    quote: str,
    member: str | None = None,
    *,
    cls: type[StepFieldResult] = TermFieldResult,
    text: str | None = None,
) -> tuple[Any, ExtractionDiagnostic | None]:
    """One answer for a coverage field through the extraction's own path."""
    s = SPEC[dotted]
    fe = (
        TermFieldResult(status="extracted", value=value, verbatim_quote=quote, member=member)
        if cls is TermFieldResult
        else cls(status="extracted", value=value, verbatim_quote=quote)
    )
    pf, diag, _ = _process_field(
        s.field_id,
        dotted,
        fe,
        s.literal_type,
        s.t,
        text or quote,
        None,
        use_synonym_table=False,
        value_kind=s.value_kind,
        synonyms=(s.synonyms, s.underspecified) if s.synonyms is not None else None,
    )
    return pf, diag


def _shared(
    dotted: str, value: str, quote: str, member: str | None, context: float | None = None
) -> tuple[Any, ExtractionDiagnostic | None]:
    field_id, literal, t = SHARED[dotted]
    fe = TermFieldResult(status="extracted", value=value, verbatim_quote=quote, member=member)
    pf, diag, _ = _process_field(field_id, dotted, fe, literal, t, quote, context)
    return pf, diag


def _read(pf: Any) -> list[tuple[str | None, str | None, str]]:
    value = pf.extraction.value
    return [
        (t.verbatim, t.resolved, t.resolution)
        for t in (value if isinstance(value, list) else [value])
    ]


def _refused(pf: Any, diag: ExtractionDiagnostic | None) -> None:
    assert pf.extraction.status == "MISSING_FROM_PAPER"
    assert pf.inference.reason == "value_unsupported_by_quote"
    assert diag is not None and diag.failure_reason == "value_unsupported_by_quote"


# --- the answer's shape ---------------------------------------------------------------------------


def test_only_a_field_with_members_has_the_member_slot() -> None:
    """The request schema of every other field is as it was: a number, a boolean, free text and a
    band answer with the older class."""
    for model, specs in (
        (TemporalVolumeExtraction, cf.CALL_T_SPECS),
        (SpatialExtraction, cf.CALL_S_SPECS),
    ):
        for s in specs:
            answer = model.model_fields[s.attr].annotation
            want = TermFieldResult if s.value_kind in ("term", "term_list") else StepFieldResult
            assert answer is want, s.attr
    fields = PreprocessingExtraction.model_fields
    with_members = {attr for attr, _f, _d, literal, _t in _FIELD_SPECS if literal is not None}
    assert with_members == {
        "target_space",
        "surface_registration",
        "target_surface",
        "intensity_convention",
        "temporal_standardization_method",
    }
    for attr, _f, _d, literal, _t in _FIELD_SPECS:
        want = TermFieldResult if literal is not None else StepFieldResult
        assert fields[attr].annotation is want, attr
    for name in ("base_pipeline_name", "base_pipeline_ref", "base_pipeline_version"):
        assert fields[name].annotation is FieldExtractionResult
    assert "member" not in StepFieldResult.model_fields
    assert "member" not in VariantResult.model_fields
    assert "member" not in FieldExtractionResult.model_json_schema()["properties"]
    schema = SpatialExtraction.model_json_schema()["$defs"]
    assert "member" in schema["TermFieldResult"]["properties"]
    assert "member" in schema["TermVariantResult"]["properties"]
    assert "member" not in schema["StepFieldResult"]["properties"]


def test_an_answer_of_the_older_shape_is_read_without_a_member() -> None:
    old = FieldExtractionResult(status="extracted", value="gaussian", verbatim_quote="q")
    new = SpatialExtraction(smoothing_kernel_type=old).smoothing_kernel_type  # type: ignore[attr-defined]
    assert isinstance(new, TermFieldResult) and new.member is None and new.value == "gaussian"
    step = StepFieldResult(
        status="varied",
        variants=[VariantResult(value="gaussian", verbatim_quote="q", applies_to="rest")],
    )
    varied = SpatialExtraction(smoothing_kernel_type=step).smoothing_kernel_type  # type: ignore[attr-defined]
    assert isinstance(varied.variants[0], TermVariantResult) and varied.variants[0].member is None


def test_no_validator_reads_the_member() -> None:
    """The ruling of 2026-10-29: a rule about one field must never be able to remove a paper's
    report. A member on a missing or a deferred answer, or one that is no member at all, parses."""
    assert TermFieldResult(status="missing", member="fd_power").member == "fd_power"
    assert (
        TermFieldResult(
            status="deferred", deferral_sentence="s", ref_string="r", member="nonsense"
        ).status
        == "deferred"
    )
    assert (
        TermFieldResult(status="extracted", value="v", verbatim_quote="q", member="").member == ""
    )


# --- one term: the model's member against the table's reading -------------------------------------


def test_no_member_given_leaves_the_table_s_reading() -> None:
    for table in (
        _term("framewise displacement", "fd_power", "resolved"),
        _term("some measure", None, "unrecognized"),
        _term("MNI", None, "underspecified"),
    ):
        assert _checked_term(CRITERION, table, None, SPEC[CRITERION].literal_type) == (table, None)


def test_the_table_and_the_model_agree() -> None:
    table = _term("framewise displacement", "fd_power", "resolved")
    assert _checked_term(CRITERION, table, "fd_power", SPEC[CRITERION].literal_type) == (
        table,
        None,
    )


def test_the_table_reads_another_member_and_the_words_are_kept() -> None:
    table = _term("framewise displacement", "fd_power", "resolved")
    literal = SPEC[CRITERION].literal_type
    kept = _term("framewise displacement", None, "unrecognized")
    assert _checked_term(CRITERION, table, "dvars", literal) == (
        kept,
        "model_member_differs:dvars!=fd_power",
    )
    # the model read no member where the table reads one: a difference too
    assert _checked_term(CRITERION, table, NO_MEMBER, literal) == (
        kept,
        "model_member_differs:-!=fd_power",
    )
    # and where neither reads one there is nothing to note
    none = _term("some measure", None, "unrecognized")
    assert _checked_term(CRITERION, none, NO_MEMBER, literal) == (none, None)


def test_the_model_s_member_stands_where_the_table_has_none() -> None:
    table = _term("mean volume-to-volume movement", None, "unrecognized")
    got, note = _checked_term(CRITERION, table, "fd_power", SPEC[CRITERION].literal_type)
    assert (got.verbatim, got.resolved, got.resolution) == (
        "mean volume-to-volume movement",
        "fd_power",
        "model_mapped",
    )
    assert note is None


def test_a_family_term_takes_no_member_from_the_model() -> None:
    """The status underspecified exists to refuse that guess ("MNI" is not one of its templates)."""
    table = _term("MNI", None, "underspecified")
    literal = SHARED[SPACE][1]
    assert _checked_term(SPACE, table, "MNI152NLin6Asym", literal) == (
        table,
        "model_member_on_family_term:MNI152NLin6Asym",
    )
    assert _checked_term(SPACE, table, NO_MEMBER, literal) == (table, None)


def test_a_member_the_field_s_block_keeps_off_the_words_is_refused_from_the_model() -> None:
    """C22. The blocks of D2b and D2c keep a member out of the table's reading; without this the
    model's member brought it back."""
    literal = SPEC[TRANSFORM].literal_type
    table = _term("non-rigid", None, "unrecognized")
    assert _checked_term(TRANSFORM, table, "rigid", literal) == (
        table,
        "model_member_blocked:rigid",
    )
    # the block is the member's: another member the model reads stands
    got, note = _checked_term(TRANSFORM, table, "nonlinear", literal)
    assert (got.resolved, got.resolution, note) == ("nonlinear", "model_mapped", None)
    # control: words the block does not read
    plain = _term("a six-parameter fit", None, "unrecognized")
    assert _checked_term(TRANSFORM, plain, "rigid", literal)[0].resolved == "rigid"
    order = _term("after slice timing correction", None, "unrecognized")
    literal = SPEC[ORDER].literal_type
    assert _checked_term(ORDER, order, "after", literal)[1] == "model_member_blocked:after"
    assert _checked_term(ORDER, order, "before", literal)[0].resolved == "before"


def test_a_member_that_is_not_listed_is_no_reading() -> None:
    literal = SPEC[CRITERION].literal_type
    table = _term("framewise displacement", "fd_power", "resolved")
    assert _checked_term(CRITERION, table, "FD", literal) == (table, "model_member_not_listed:FD")
    none = _term("some measure", None, "unrecognized")
    assert _checked_term(CRITERION, none, "power", literal) == (
        none,
        "model_member_not_listed:power",
    )


def test_a_token_a_dated_ruling_sends_elsewhere_is_read_as_the_ruling_reads_it() -> None:
    dotted = "nuisance_regression.motion_expansion"
    literal = SPEC[dotted].literal_type
    table = _term("24 motion regressors", "friston24", "resolved")
    assert _checked_term(dotted, table, "volterra", literal) == (table, None)  # item 3, 2026-10-28
    none = _term("the Volterra expansion", None, "unrecognized")
    assert _checked_term(dotted, none, "volterra", literal)[0].resolved == "friston24"
    # a note names the member as the ruling reads the token
    six = _term("six motion parameters", "6param", "resolved")
    kept, note = _checked_term(dotted, six, "volterra", literal)
    assert kept.resolved is None and note == "model_member_differs:friston24!=6param"


# --- a list: one member per item ------------------------------------------------------------------


def test_the_members_of_a_list_are_paired_with_its_items_in_order() -> None:
    literal = SPEC[TISSUE].literal_type
    tables = [
        _term("white matter", "white_matter", "resolved"),
        _term("the ventricular signal", None, "unrecognized"),
        _term("global signal", "whole_brain", "resolved"),
    ]
    for members in (
        "white_matter; ventricles; whole_brain",
        "white_matter, ventricles ,whole_brain",
    ):
        got, notes = _checked_term_list(TISSUE, tables, members, literal)
        assert [(t.resolved, t.resolution) for t in got] == [
            ("white_matter", "resolved"),
            ("ventricles", "model_mapped"),
            ("whole_brain", "resolved"),
        ]
        assert notes == []
    got, notes = _checked_term_list(TISSUE, tables, "white_matter; -; gray_matter", literal)
    assert [t.resolved for t in got] == ["white_matter", None, None]
    assert notes == [("global signal", "model_member_differs:gray_matter!=whole_brain")]
    # every item's note is returned, each with the words of its item, in the order of the items
    got, notes = _checked_term_list(TISSUE, tables, "gray_matter; -; ventricles", literal)
    assert [t.resolved for t in got] == [None, None, None]
    assert notes == [
        ("white matter", "model_member_differs:gray_matter!=white_matter"),
        ("global signal", "model_member_differs:ventricles!=whole_brain"),
    ]


def test_members_of_another_number_than_the_items_are_not_paired() -> None:
    literal = SPEC[TISSUE].literal_type
    tables = [
        _term("white matter", "white_matter", "resolved"),
        _term("the ventricular signal", None, "unrecognized"),
    ]
    for members in ("white_matter", "white_matter; ventricles; whole_brain"):
        got, notes = _checked_term_list(TISSUE, tables, members, literal)
        assert got == tables
        assert notes == [("", f"model_members_not_aligned:2!={len(members.split(';'))}")]
    for nothing in (None, "", "  "):
        assert _checked_term_list(TISSUE, tables, nothing, literal) == (tables, [])


def test_one_dash_for_a_value_of_several_items_is_a_dash_for_each() -> None:
    """The model reads the whole value as no member of the field. Each item the table resolves
    is kept in the paper's words, with its note."""
    literal = SPEC[TISSUE].literal_type
    tables = [
        _term("white matter", "white_matter", "resolved"),
        _term("the ventricular signal", None, "unrecognized"),
    ]
    got, notes = _checked_term_list(TISSUE, tables, NO_MEMBER, literal)
    assert [(t.verbatim, t.resolved, t.resolution) for t in got] == [
        ("white matter", None, "unrecognized"),
        ("the ventricular signal", None, "unrecognized"),
    ]
    assert notes == [("white matter", "model_member_differs:-!=white_matter")]
    pf, diag = _coverage(TISSUE, "white matter, CSF", TISSUES, NO_MEMBER)
    assert [t.resolved for t in pf.extraction.value] == [None, None]
    assert diag is not None and [note for _part, _words, note in diag.member_notes] == [
        "model_member_differs:-!=white_matter",
        "model_member_differs:-!=ventricles",
    ]


# --- through the extraction's path: the member and the quote ---------------------------------------


def test_the_paper_s_words_and_the_member_are_recorded() -> None:
    pf, diag = _coverage(CRITERION, "framewise displacement above 0.5 mm", FD, "fd_power")
    assert _read(pf) == [("framewise displacement above 0.5 mm", "fd_power", "resolved")]
    assert diag is None
    # the member left out: the table reads the words, as before D4
    pf, diag = _coverage(CRITERION, "framewise displacement above 0.5 mm", FD)
    assert _read(pf) == [("framewise displacement above 0.5 mm", "fd_power", "resolved")]
    assert diag is None


def test_a_value_whose_readings_differ_is_kept_with_its_note() -> None:
    pf, diag = _coverage(CRITERION, "framewise displacement above 0.5 mm", FD, "dvars")
    assert pf.extraction.status == "EXTRACTED"
    assert _read(pf) == [("framewise displacement above 0.5 mm", None, "unrecognized")]
    assert diag is not None
    assert (diag.field, diag.failure_reason) == (CRITERION, "model_member_differs:dvars!=fd_power")
    assert (diag.raw_value, diag.raw_quote, diag.raw_member) == (
        "framewise displacement above 0.5 mm",
        FD,
        "dvars",
    )
    # the note's diagnostic keeps the value's extra quotes
    spec = SPEC["coregistration.transform"]
    first = "Functional images were coregistered to the T1 with FLIRT."
    second = "A rigid transformation was used."
    answer = TermFieldResult(
        status="extracted",
        value="rigid",
        verbatim_quote=first,
        additional_quotes=[second],
        member="affine",
    )
    pf, diag, _ = _process_field(
        spec.field_id,
        spec.dotted,
        answer,
        spec.literal_type,
        spec.t,
        f"{first} {second}",
        None,
        use_synonym_table=False,
        value_kind=spec.value_kind,
        synonyms=(spec.synonyms, spec.underspecified),
    )
    assert _read(pf) == [("rigid", None, "unrecognized")] and diag is not None
    assert diag.failure_reason == "model_member_differs:affine!=rigid"
    assert (diag.raw_quote, diag.raw_more_quotes) == (first, (second,))


def test_a_member_with_no_term_from_the_quote_is_refused() -> None:
    """ "That stops an inference from silence" (C7): a regressor list that names no physiological
    regressor does not say that none was used."""
    silent = "Nuisance regression removed six motion parameters, white matter and CSF signals."
    _refused(*_coverage(PHYSIO, "none", silent, "none"))
    _refused(*_coverage(PHYSIO, "none", silent))  # the member left out: the table reads "none"
    # the text says so, in the table's words or in others
    said = "No physiological regressors were included in the model."
    pf, _ = _coverage(PHYSIO, "No physiological regressors", said, "none")
    assert _read(pf) == [("No physiological regressors", "none", "resolved")]
    pf, _ = _coverage(
        "nuisance_regression.detrend", "No detrending", "No detrending was applied.", "none"
    )
    assert _read(pf) == [("No detrending", "none", "model_mapped")]


def test_a_member_s_token_is_from_the_quote_where_the_quote_names_the_member() -> None:
    """A model may still return the member's token as the value. It is kept where the quote holds
    a name of that member, as a tool name was before D4, and refused where it does not."""
    pf, diag = _coverage(CRITERION, "fd_power", FD, "fd_power")
    assert _read(pf) == [("fd_power", "fd_power", "resolved")] and diag is None
    _refused(*_coverage(CRITERION, "dvars", FD, "dvars"))


def test_the_member_s_own_token_in_the_quote_supports_a_value() -> None:
    """The names of a member are its token and its aliases. The test is lexical: the token of the
    anatomical CompCor is "a", and the word "a" in the quote supports a value that is not in the
    quote itself (a limit the design note states). Without the word nothing in the quote names
    the member."""
    variant = "compcor.variant"
    words = "aCompCor"  # an alias of the member, and not in either quote
    pf, diag = _coverage(variant, words, "Noise was removed with a component-based method.", "a")
    assert _read(pf) == [(words, "a", "resolved")] and diag is None
    _refused(*_coverage(variant, words, "Noise was removed with the component-based method.", "a"))


def test_a_block_counts_only_in_the_quote_that_names_the_member() -> None:
    """A value that is not the paper's words is kept where one of its quotes names the member and
    the field's block does not read that quote. The block's form in another quote of the same
    value does not refuse it."""
    spec = SPEC[MOTION]
    first = "We regressed out six motion parameters"
    second = "the derivatives of the global signal were also regressed"
    answer = TermFieldResult(
        status="extracted",
        value="6param",
        verbatim_quote=first,
        additional_quotes=[second],
        member="6param",
    )
    pf, diag, _ = _process_field(
        spec.field_id,
        MOTION,
        answer,
        spec.literal_type,
        spec.t,
        f"{first}. Then {second}.",
        None,
        use_synonym_table=False,
        value_kind=spec.value_kind,
        synonyms=(spec.synonyms, spec.underspecified),
    )
    assert _read(pf) == [("6param", "6param", "resolved")] and diag is None
    # control: the same form in the quote that names the member refuses the value
    _refused(*_coverage(MOTION, "6param", f"{first} and their derivatives", "6param"))


def test_the_model_s_member_needs_the_paper_s_words_in_the_quote() -> None:
    band = "Data were filtered between 0.01 and 0.1 Hz."
    pf, _ = _coverage("temporal_filtering.pass_type", "between 0.01 and 0.1 Hz", band, "band_pass")
    assert _read(pf) == [("between 0.01 and 0.1 Hz", "band_pass", "model_mapped")]
    # the same member with words that are not the quote's: no name of the member is there
    _refused(*_coverage("temporal_filtering.pass_type", "band-limited", band, "band_pass"))


def test_other_is_a_member_and_needs_the_paper_s_words() -> None:
    quote = "Skull stripping used ROBEX."
    pf, diag = _coverage("brain_extraction.method", "ROBEX", quote, "other")
    assert _read(pf) == [("ROBEX", "other", "model_mapped")] and diag is None
    _refused(*_coverage("brain_extraction.method", "other", quote, "other"))
    _refused(*_coverage("brain_extraction.method", "optiBET", quote, "other"))
    # where the table reads the words as a member, "other" from the model is a difference
    pf, diag = _coverage(
        "brain_extraction.method", "ROBEX (not BET)", "ROBEX (not BET) was used.", "other"
    )
    assert _read(pf) == [("ROBEX (not BET)", None, "unrecognized")]
    assert diag is not None and diag.failure_reason == "model_member_differs:other!=bet"


def test_a_blocked_member_is_refused_from_the_model_on_both_kinds_of_field() -> None:
    pf, diag = _coverage(TRANSFORM, "non-rigid", NON_RIGID, "rigid")
    assert _read(pf) == [("non-rigid", None, "unrecognized")]
    assert diag is not None and diag.failure_reason == "model_member_blocked:rigid"
    pf, diag = _coverage(ORDER, "after slice timing correction", AFTER_STC, "before")
    assert _read(pf) == [("after slice timing correction", "before", "model_mapped")]
    # a field of the shared call: the symmetric template is not the asymmetric member. The
    # block is asked before the family term: the words name a template the block keeps off.
    pf, diag = _shared(SPACE, "MNI152 2009c symmetric", SYMMETRIC, "MNI152NLin2009cAsym")
    assert _read(pf) == [("MNI152 2009c symmetric", None, "underspecified")]
    assert diag is not None
    assert diag.failure_reason == "model_member_blocked:MNI152NLin2009cAsym"


def test_a_token_is_not_supported_by_a_quote_the_field_s_block_reads() -> None:
    """C22's case: the member returned as its token beside "... MNI152 2009c symmetric template".
    Until D4 the alias "MNI152 2009c" in the quote supported it."""
    _refused(*_shared(SPACE, "MNI152NLin2009cAsym", SYMMETRIC, "MNI152NLin2009cAsym"))
    asymmetric = "Images were warped to the MNI152 2009c asymmetric template."
    pf, _ = _shared(SPACE, "MNI152NLin2009cAsym", asymmetric, "MNI152NLin2009cAsym")
    assert _read(pf) == [("MNI152NLin2009cAsym", "MNI152NLin2009cAsym", "resolved")]  # control


def test_the_fields_of_the_shared_call_take_the_member_too() -> None:
    pf, _ = _shared(
        "temporal_standardization.method",
        "z-scored",
        "The time series were z-scored.",
        "voxel_temporal_zscore",
    )
    assert _read(pf) == [("z-scored", "voxel_temporal_zscore", "model_mapped")]
    _refused(
        *_shared(
            "temporal_standardization.method", "other", "The time series were z-scored.", "other"
        )
    )
    scaled = "Each run was scaled to a grand mean of 10000."
    pf, _ = _shared(
        "intensity_normalization.convention",
        "grand mean of 10000",
        scaled,
        "fsl_grand_mean_10000",
        10000.0,
    )
    assert _read(pf) == [("grand mean of 10000", "fsl_grand_mean_10000", "resolved")]
    pf, diag = _shared(SPACE, "MNI", "Data were normalized to MNI space.", "MNI152NLin6Asym")
    assert _read(pf) == [("MNI", None, "underspecified")]
    assert diag is not None and diag.failure_reason == "model_member_on_family_term:MNI152NLin6Asym"


def test_a_list_is_refused_whole_where_one_member_has_no_term_from_the_quote() -> None:
    pf, diag = _coverage(
        TISSUE,
        "white matter; CSF; the global signal",
        TISSUES,
        "white_matter; ventricles; whole_brain",
    )
    assert _read(pf) == [
        ("white matter", "white_matter", "resolved"),
        ("CSF", "ventricles", "resolved"),
        ("the global signal", "whole_brain", "resolved"),
    ]
    assert diag is None
    _refused(*_coverage(TISSUE, "white matter; gray matter", TISSUES, "white_matter; gray_matter"))
    # an item with no member is not asked for its words here, as before D4
    pf, _ = _coverage(TISSUE, "white matter; cerebellar signal", TISSUES, "white_matter; -")
    assert [t[1] for t in _read(pf)] == ["white_matter", None]


def test_an_answer_with_no_member_slot_is_read_as_before() -> None:
    """The two shapes of an answer with no member slot: StepFieldResult, as a value the
    checking pass supplies is built, and FieldExtractionResult, as a stored raw value is. A
    category that is not in its quote is left to the checking pass (2026-11-09). The two
    callers have tests of their own (test_checker_promotion.py;
    test_a_recheck_reads_an_answer_of_d4_with_its_member)."""
    for cls in (StepFieldResult, FieldExtractionResult):
        pf, diag = _coverage("spatial_smoothing.kernel_type", "gaussian", TISSUES, cls=cls)
        assert _read(pf) == [("gaussian", "gaussian", "resolved")] and diag is None
    _refused(
        *_coverage("spatial_smoothing.kernel_type", "gaussian", TISSUES)
    )  # the same, with the slot


def test_the_diagnostic_keeps_what_the_model_wrote_in_member() -> None:
    _pf, diag = _coverage(CRITERION, "dvars", FD, "dvars")
    assert diag is not None and diag.raw_member == "dvars"
    _pf, diag = _coverage(CRITERION, "dvars", FD)  # the slot left empty
    assert diag is not None and diag.raw_member == ""
    _pf, diag = _coverage(CRITERION, "dvars", FD, " dvars ;")  # as written, spaces and all
    assert diag is not None and diag.raw_member == " dvars ;"
    s = SPEC["spatial_smoothing.fwhm_mm"]  # an answer with no slot
    fe = StepFieldResult(status="extracted", value="8", verbatim_quote=FD)
    _pf, diag, _ = _process_field(
        s.field_id,
        s.dotted,
        fe,
        None,
        s.t,
        FD,
        None,
        use_synonym_table=False,
        value_kind=s.value_kind,
    )
    assert diag is not None and diag.raw_member is None


def test_a_variant_carries_its_own_member() -> None:
    text = "For the task data FD above 0.5 mm was used. For the rest data DVARS above 5% was used."
    s = SPEC[CRITERION]
    fe = TermFieldResult(
        status="varied",
        variants=[
            TermVariantResult(
                value="FD above 0.5 mm",
                member="fd_power",
                verbatim_quote="For the task data FD above 0.5 mm was used.",
                applies_to="task data",
            ),
            TermVariantResult(
                value="DVARS above 5%",
                member="fd_power",
                verbatim_quote="For the rest data DVARS above 5% was used.",
                applies_to="rest data",
            ),
        ],
    )
    pf, diag, _ = _process_field(
        s.field_id,
        CRITERION,
        fe,
        s.literal_type,
        s.t,
        text,
        None,
        use_synonym_table=False,
        value_kind=s.value_kind,
        synonyms=(s.synonyms, s.underspecified),
    )
    assert pf.extraction.status == "VARIED"
    assert [(v.applies_to, [t.resolved for t in v.value]) for v in pf.extraction.variants] == [
        ("task data", ["fd_power"]),
        ("rest data", [None]),  # the table reads DVARS: kept in the paper's words
    ]
    assert diag is not None
    assert (diag.field, diag.failure_reason, diag.raw_member) == (
        f"{CRITERION}[rest data]",
        "model_member_differs:fd_power!=dvars",
        "fd_power",
    )


# --- term_from_quote ------------------------------------------------------------------------------


def test_term_from_quote() -> None:
    assert (
        term_from_quote(CRITERION, _term("anything", None, "unrecognized"), "no such words") is True
    )
    assert term_from_quote(CRITERION, _term("framewise displacement", "fd_power", "resolved"), FD)
    assert term_from_quote(
        CRITERION, _term("fd_power", "fd_power", "resolved"), FD
    )  # an alias is there
    assert not term_from_quote(CRITERION, _term("dvars", "dvars", "resolved"), FD)
    # the model's reading: the words alone, whatever the member's aliases
    assert not term_from_quote(CRITERION, _term("head movement", "fd_power", "model_mapped"), FD)
    assert term_from_quote(
        CRITERION, _term("displacement above 0.5 mm", "fd_power", "model_mapped"), FD
    )
    assert not term_from_quote(
        TRANSFORM, _term("other", "other", "resolved"), "Some other transform."
    )
    # a block of the field that reads the quote: the quote names something the member is not
    token = _term("rigid", "rigid", "resolved")
    assert term_from_quote(TRANSFORM, token, "A rigid transformation was used.")
    assert not term_from_quote(TRANSFORM, _term("6 DOF", "rigid", "resolved"), NON_RIGID)
    assert not term_from_quote(
        TRANSFORM, _term("6 DOF", "rigid", "resolved"), "An affine fit was used."
    )


# --- several scrub thresholds (C9) ----------------------------------------------------------------

BOTH = "Volumes with FD > 0.5 mm or DVARS > 5% were censored."


@pytest.mark.parametrize(
    ("value", "want"),
    [
        ("0.5; 5", [0.5, 5.0]),
        ("0.5;5", [0.5, 5.0]),
        ("0.5 mm; 5%", [0.5, 5.0]),
        ("0.5", [0.5]),  # one number, as before
        ("0.5 mm (Power et al., 2012)", [0.5]),  # D3's review: the year is no threshold
        ("0.5 mm, 5 contiguous volumes", [0.5]),  # nor is a count after a comma
        ("0.5; five percent", [0.5]),  # a piece that holds no number: read as before D4
        ("0.5;", [0.5]),
        ("0.5; 5; x", [0.5]),  # one such piece among several numbers: the whole value, as before
        ("0.5;;5", [0.5, 5.0]),  # an empty piece is no piece
        ("0.5; ;5", [0.5, 5.0]),
        ("; 5", [5.0]),  # also before the number: one piece is left, and it is the value
        (";5;", [5.0]),
        ("0.5; nan", [0.5]),  # float() takes "nan" and "inf"; neither is a number of the paper
        ("0.5; inf", [0.5]),
    ],
)
def test_thresholds_are_read_in_the_one_format_the_prompt_states(
    value: str, want: list[float]
) -> None:
    pf, _ = _coverage("scrub.threshold", value, BOTH, cls=StepFieldResult)
    assert pf.extraction.value == want


def test_every_threshold_must_be_in_the_quote() -> None:
    pf, diag = _coverage("scrub.threshold", "0.5; 7", BOTH, cls=StepFieldResult)
    _refused(pf, diag)
    pf, diag = _coverage("scrub.threshold", "FD; DVARS", BOTH, cls=StepFieldResult)
    assert pf.inference.reason == "value_not_numeric"
    # a mark for "no number" is a piece that holds none: the value is read as before D4, by
    # its leading number, and has none
    for marked in ("-; 5", "none; 5"):
        pf, diag = _coverage("scrub.threshold", marked, BOTH, cls=StepFieldResult)
        assert pf.inference.reason == "value_not_numeric", marked


# --- what the checking pass and the report show ---------------------------------------------------


def test_the_notes_for_the_checking_pass() -> None:
    """One sentence per item, under the id of its draft line. A reason that is no note of the
    member check, and the two notes that say nothing about the value's reading, give none."""

    def d(field: str, *notes: tuple[str, str, str], reason: str = "r") -> ExtractionDiagnostic:
        return ExtractionDiagnostic(field, reason, "v", "q", member_notes=notes)

    assert member_notes(
        [
            d("a.x", ("", "FD", "model_member_differs:dvars!=fd_power")),
            d("a.y", ("", "ROBEX", "model_member_differs:-!=bet")),
            d(
                "a.z[task data]",  # the diagnostic is the field's first event; the parts are its own
                ("rest data", "non-rigid", "model_member_blocked:rigid"),
                ("rest data", "affine", "model_member_differs:rigid!=affine"),
                ("task data", "MNI", "model_member_on_family_term:MNI152NLin6Asym"),
            ),
            d("a.w", ("", "grand mean", "model_member_gated:fsl_grand_mean_10000")),
            d("a.v", ("", "BBR", "model_member_not_listed:bbr")),
            d("a.u", ("", "", "model_members_not_aligned:2!=3")),
            d("a.t", reason="value_unsupported_by_quote"),
            d("a.s", reason="detrend_highest_order_named:linear->quadratic"),
        ]
    ) == {
        "a.x": "'FD': the drafter read it as dvars; the alias table reads it as fd_power",
        "a.y": "'ROBEX': the drafter read it as no member; the alias table reads it as bet",
        "a.z[rest data]": (
            "'non-rigid': the drafter read it as rigid; a rule of the field keeps that member "
            "off these words; 'affine': the drafter read it as rigid; the alias table reads it "
            "as affine"
        ),
        "a.z[task data]": "'MNI': the drafter read this family term as MNI152NLin6Asym",
        "a.w": (
            "'grand mean': the drafter read it as fsl_grand_mean_10000; the number that member "
            "stands for is neither the intensity value read beside it nor in these words in digits"
        ),
    }


def test_the_report_marks_the_model_s_reading_and_the_draft_does_not() -> None:
    mapped = _term("between 0.01 and 0.1 Hz", "band_pass", "model_mapped")
    tabled = _term("band-pass", "band_pass", "resolved")
    path = "temporal_filtering.pass_type"
    assert render._fmt_value(mapped, path) == (
        'band_pass (paper: "between 0.01 and 0.1 Hz"; the model\'s reading)'
    )
    assert render._fmt_value(tabled, path) == 'band_pass (paper: "band-pass")'
    assert render._fmt_value(mapped) == 'band_pass (paper: "between 0.01 and 0.1 Hz")'  # the draft
    assert render._fmt_value([tabled, mapped], path).count(render.MODEL_READING) == 1


def test_the_draft_carries_the_note_of_a_disputed_value() -> None:
    from conftest import FULL_TEXT, _canned_payload, stub_client
    from extractor_mvp.extractor import extract_preprocessing
    from extractor_mvp.parsed_paper import ParsedPaper

    text = FULL_TEXT + " " + FD
    answer = TermFieldResult(
        status="extracted",
        value="framewise displacement above 0.5 mm",
        member="dvars",
        verbatim_quote=FD,
    )
    prep, diagnostics, _ = extract_preprocessing(
        ParsedPaper(text=text, source="p"),
        "m",
        client=stub_client(
            _canned_payload(), temporal=TemporalVolumeExtraction(scrub_criterion=answer)
        ),
    )
    notes = member_notes(diagnostics)
    assert notes == {
        CRITERION: (
            "'framewise displacement above 0.5 mm': the drafter read it as dvars; the alias "
            "table reads it as fd_power"
        )
    }
    plain = compact_draft(prep)
    noted = compact_draft(prep, notes)
    line = next(ln for ln in noted.splitlines() if ln.startswith(CRITERION + " | "))
    assert line.endswith("| reason: " + notes[CRITERION])
    assert '| "framewise displacement above 0.5 mm" |' in line  # the paper's words, no member
    # nothing else in the draft changes, and without notes the line has no reason
    assert [a for a, b in zip(plain.splitlines(), noted.splitlines(), strict=True) if a != b] == [
        line[: -len(notes[CRITERION])]
    ]


# --- the second build: what the review of the first found -----------------------------------------

BRAIN = "brain_extraction.method"
MOTION = "nuisance_regression.motion_expansion"
SURFACE = "surface_projection.target_surface"
CONVENTION = "intensity_normalization.convention"
PASS_TYPE = "temporal_filtering.pass_type"
DETREND = "nuisance_regression.detrend"


def test_the_paper_s_words_stand_in_the_quote_by_the_second_reading() -> None:
    """The quote's tokenizer joins a lone letter to a neighbour that holds a digit, and a word
    whose hyphen ends a line. A faithful copy of the paper's words makes neither join, and was
    refused by the first build."""
    article = "Nuisance regression used a 24-parameter model of head motion."
    wrapped = "Functional images were aligned to the T1 with a rigid-\nbody transformation."
    assert words_stand_in("24-parameter model", article)
    assert words_stand_in("rigid-body", wrapped) and words_stand_in("rigid body", wrapped)
    assert words_stand_in("rigidbody", wrapped)  # the tokens' reading, as before
    assert words_stand_in("Rigid-Body", wrapped) and words_stand_in("24-PARAMETER MODEL", article)
    # the second reading: whole pieces, in order, with no other piece between them
    assert not words_stand_in("4-parameter model", article)
    assert not words_stand_in("24-parameter mode", article)
    assert not words_stand_in("parameter 24 model", article)
    assert not words_stand_in("rigid transformation", wrapped)
    assert not words_stand_in("", article)
    pf, diag = _coverage(MOTION, "24-parameter model", article, "friston24")
    assert _read(pf) == [("24-parameter model", "friston24", "resolved")] and diag is None
    pf, diag = _coverage(TRANSFORM, "rigid-body", wrapped, "rigid")
    assert _read(pf) == [("rigid-body", "rigid", "resolved")] and diag is None
    # an alias of a member the table resolved is read the same way
    assert term_from_quote(TRANSFORM, _term("6 DOF", "rigid", "resolved"), "A 6 DOF fit.")
    # one edge is checked in the second reading: half of a word that a line break split is no
    # word of its own. The third build kept bet for "opti-", "BET".
    opti = "Skull stripping was done with opti-\nBET on each image."
    assert not words_stand_in("BET", opti) and not words_stand_in("opti", opti)
    assert words_stand_in("opti-BET", opti) and words_stand_in("optiBET", opti)
    assert not words_stand_in("body", wrapped) and not words_stand_in("rigid", wrapped)
    assert words_stand_in("BET", "Skull stripping used BET -\nand nothing else.")  # no word after
    _refused(*_coverage(BRAIN, "BET", opti, "bet"))
    mc = "Head motion was corrected with MC-\nFLIRT and the mean image was kept."
    _refused(*_coverage("coregistration.method", "FLIRT", mc, "flirt"))
    assert term_from_quote(TRANSFORM, _term("6 DOF", "rigid", "resolved"), wrapped)
    # the split is read in the form the tokenizer joins: spaces or tabs before the line feed,
    # and any run of spaces, tabs and line feeds after it (an indented line, a blank line). The
    # fourth build read one line feed only, and kept bet for "opti-", blank line, "BET".
    for gap in ("-\n", "- \n", "-\t\n", "-\n  ", "-\n\t", "-\n\n", "-\n \n", "- \n\t\n  "):
        split = f"Skull stripping was done with opti{gap}BET on each image."
        assert "optibet" in tokens(split), gap
        assert not words_stand_in("BET", split) and not words_stand_in("opti", split), gap
        assert words_stand_in("opti-BET", split) and words_stand_in("optiBET", split), gap
        _refused(*_coverage(BRAIN, "BET", split, "bet"))


def test_the_edge_of_a_wrapped_word_is_where_the_tokenizer_joins() -> None:
    """The second reading refuses a phrase that begins or ends inside a word the tokens join
    across a line break, and nowhere else. The phrase here is one only that reading finds ("rigid-body" in "rigid-", line break, "body": the tokens read "rigidbody").
    A word stands before it, or after it, with a hyphen and every gap of up to three of
    space, tab, line feed and carriage return, with and without a space before the hyphen.
    Where the tokens join the word to the phrase, the phrase does not stand; where they do
    not, it does, also with another split word right beside it."""
    from itertools import product

    gaps = ["".join(g) for n in range(4) for g in product(" \t\n\r", repeat=n)]
    joined = 0
    for before, gap in product(("", " "), gaps):
        ahead = f"using x{before}-{gap}rigid-\nbody fit"
        behind = f"a rigid-\nbody{before}-{gap}x fit"
        assert not words_stand_in("rigid-body", ahead.replace("-\nbody", " shape"))  # control
        into = "xrigidbody" in tokens(ahead)
        onto = "rigidbodyx" in tokens(behind)
        joined += into + onto
        assert words_stand_in("rigid-body", ahead) == (not into), repr(ahead)
        assert words_stand_in("rigid-body", behind) == (not onto), repr(behind)
    # the gaps of spaces, tabs and line feeds that hold a line feed: 1 of one character, 5 of
    # two, 19 of three, each with the hyphen right after the word, on each side
    assert joined == 50
    # a split word one word away is no edge of the phrase: an edge rule that is too wide would
    # refuse these
    for near in (
        "a b-\nc rigid-\nbody fit",
        "a rigid-\nbody y-\nz fit",
        "a b-\nc rigid-\nbody y-\nz fit",
        "a b-\nc, rigid-\nbody; y-\nz fit",
    ):
        assert "rigidbody" in tokens(near) and words_stand_in("rigid-body", near), near
    # a hyphen that is not the ASCII one is not joined by the tokens, and is no edge here. The
    # fourth and the fifth build read the three Unicode hyphens and dashes as one, and refused
    # a faithful copy beside them (the soft hyphen, which those builds dropped, is a control)
    for hyphen in ("\u2010", "\u2011", "\u2013", "\u00ad"):
        ahead = f"aligned by an MC{hyphen}\nrigid-\nbody step"
        assert "rigidbody" in tokens(ahead) and "mcrigidbody" not in tokens(ahead), hyphen
        assert words_stand_in("rigid-body", ahead), hyphen
        assert words_stand_in("rigid-body", f"a rigid-\nbody{hyphen}\ntransform was used"), hyphen
    pf, diag = _coverage(TRANSFORM, "rigid-body", "By an MC\u2010\nrigid-\nbody step.", "rigid")
    assert _read(pf) == [("rigid-body", "rigid", "resolved")] and diag is None
    # the half of a split word itself, by the same rule
    for gap in ("-\n", "- \n", "-\n\n", "-\n \t\n"):
        split = f"done with opti{gap}BET here"
        assert not words_stand_in("BET", split) and not words_stand_in("opti", split), gap
    assert words_stand_in("BET", "done with opti-\r\nBET here")  # two tokens: not joined
    assert words_stand_in("BET", "done with opti\u2010\nBET here")
    # the first reading keeps its tolerances: a half the tokens match by their own rules
    assert words_stand_in("SPM", "Images were coregistered in SPM-\n12.")
    # the normaliser moves positions (a ligature becomes two letters): the join is asked at
    # the place in the quote as written
    for shifted in (
        "A \ufb01xed step with opti-\nBET here",
        "A pre\u00adset step with opti-\nBET here",
    ):
        assert "optibet" in tokens(shifted)
        assert not words_stand_in("BET", shifted) and not words_stand_in("opti", shifted), shifted
        assert words_stand_in("opti-BET", shifted), shifted
    assert words_stand_in("rigid-body", "A \ufb01xed rigid-\nbody fit")


def test_the_second_reading_reads_letters_as_the_tokens_do() -> None:
    """The second reading cuts the tokenizer's own tokens again at its two joins, so it reads
    every letter as the tokens do. The second to the sixth build read the quote letter by
    letter on the text repair's reading. From the third on, a combining accent ended a word
    there and not in the tokens (in the sixth build a capital whose lower case is two
    characters did too), and half a word was kept with a member. In each of them an accent
    written decomposed in the quote and composed in the value lost a faithful copy."""
    assert _unjoined_tokens("used a 24-parameter model") == (
        ["used", "a", "24", "parameter", "model"],
        [False] * 5,
        [False] * 5,
    )
    assert _unjoined_tokens("a rigid-\nbody fit") == (
        ["a", "rigid", "body", "fit"],
        [False, False, True, False],
        [False, True, False, False],
    )
    # a ligature is read as the tokens read it; the space between a lone letter and a number is
    # cut again wherever the normaliser dropped it ("2 x 2" is the token "2x2")
    assert tokens("\ufb01xed 2 x 2 mm") == ["fixed", "2x2", "mm"]
    assert _unjoined_tokens("\ufb01xed 2 x 2 mm")[0] == ["fixed", "2", "x", "2", "mm"]
    assert _unjoined_tokens("") == ([], [], []) and _unjoined_tokens(" - ") == ([], [], [])
    # the pieces and the two flags of each, exactly: a cut only at one of the two joins (a
    # token with letters and digits is one piece), a cut at each of them (a lone letter before
    # a line feed too), a flag on each half of a split word, also at an end of the text
    for text, pieces, second_half, first_half in (
        ("used opti-\nBET", ["used", "opti", "bet"], [0, 0, 1], [0, 1, 0]),
        ("BET-\nter used", ["bet", "ter", "used"], [0, 1, 0], [1, 0, 0]),
        ("a rigid-\nbody", ["a", "rigid", "body"], [0, 0, 1], [0, 1, 0]),
        ("in a-\nb-\nc now", ["in", "a", "b", "c", "now"], [0, 0, 1, 1, 0], [0, 1, 1, 0, 0]),
        ("used a\n24-parameter", ["used", "a", "24", "parameter"], [0] * 4, [0] * 4),
        ("the SPM12 a priori maps", ["the", "spm12", "a", "priori", "maps"], [0] * 5, [0] * 5),
        ("at 3 T and a T1 w", ["at", "3", "t", "and", "a", "t1", "w"], [0] * 7, [0] * 7),
        ("to MNI152NLin6Asym space", ["to", "mni152nlin6asym", "space"], [0] * 3, [0] * 3),
        ("opti- BET and x - y", ["opti", "bet", "and", "x", "y"], [0] * 5, [0] * 5),
        # a letter that stays outside a-z after the normaliser's folding ends a token
        ("Stra\u00dfe \u03b2 value", ["stra", "e", "value"], [0] * 3, [0] * 3),
    ):
        want = (pieces, [bool(x) for x in second_half], [bool(x) for x in first_half])
        assert _unjoined_tokens(text) == want, text
    # and for any text: the pieces put together are the tokens, and a first half is followed
    # by a second half
    for text in (
        "used a 24-parameter model",
        "a rigid-\nbody fit at 3 T",
        "opti-\n\nBET, MC-\n FLIRT and a 6 mm kernel",
        "BET\u0301ter \u0130BET fre\u0301chet-\nbased",
        "Stra\u00dfe \u03b2 value 2 x 2",
    ):
        pieces, after, before = _unjoined_tokens(text)
        assert all(piece and piece.isascii() and piece.isalnum() for piece in pieces), text
        assert "".join(pieces) == "".join(tokens(text)), text
        assert len(pieces) >= len(tokens(text)), text
        assert not after[0] and not before[-1] and before[:-1] == after[1:], text
    # half a token is no word: a combining mark, a capital whose lower case is two characters
    for quote in ("Skull stripping used BET\u0301ter.", "Skull stripping used \u0130BET."):
        assert not words_stand_in("BET", quote), quote
        _refused(*_coverage(BRAIN, "BET", quote, "bet"))
    # such capitals before a join: the join is found at its place in the lower-cased text,
    # where each of them is two characters
    assert not words_stand_in("BET", "\u0130\u0130\u0130 done with opti-\nBET here")
    assert words_stand_in("rigid-body", "done in K\u0130\u0130 rigid-\nbody fit")
    assert words_stand_in("24-parameter model", "\u0130\u0130 used a 24-parameter model")
    assert words_stand_in("rigid-body", "done in K\u0130-\nrigid-\nbody fit")
    # a ligature inside the phrase, and an accent written decomposed in the quote
    assert words_stand_in("fixed-body", "a \ufb01xed-\nbody fit")
    composed = "Fr\u00e9chet-based alignment"
    quote = unicodedata.normalize("NFD", "Images were aligned by Fr\u00e9chet-\nbased alignment.")
    assert composed not in quote and words_stand_in(composed, quote)
    pf, diag = _coverage("coregistration.method", composed, quote, "other")
    assert _read(pf) == [(composed, "other", "model_mapped")] and diag is None


def test_a_copy_that_crosses_both_joins_stands() -> None:
    """A word that a line break split may be written either way in a faithful copy: with its
    hyphen, or put together again. The seventh build read it only the first way in the second
    reading, and the first reading fails where the run also begins at a lone letter's
    neighbour, so a copy that crossed both joins was refused."""
    mixture = "Tissue was segmented with a 3-class Gaussian mix-\nture model."
    assert words_stand_in("3-class Gaussian mixture model", mixture)
    assert words_stand_in("3-class Gaussian mix-ture model", mixture)  # the hyphen kept
    assert words_stand_in("T1-weighted image", "registered onto a T1-weighted im-\nage")
    assert not words_stand_in("3-class Gaussian mix", mixture)  # the edges still hold
    assert not words_stand_in("ture model", mixture)
    assert not words_stand_in("3-class Gaussian mixing model", mixture)
    pf, diag = _coverage("segmentation.method", "3-class Gaussian mixture model", mixture, "other")
    assert _read(pf) == [("3-class Gaussian mixture model", "other", "model_mapped")]
    assert diag is None
    # the words themselves may hold the joins: a copy with its line break, or "a 24" in it
    wrapped = "Nuisance regression used a 24-\nparameter model."
    assert words_stand_in("a 24-parameter model", wrapped)
    assert words_stand_in("a 24-\nparameter model", wrapped)
    assert words_stand_in("SPM12 a priori", "used b SPM12 a priori maps")
    # two split words in one run, each written its own way
    both = "with a 2 rigid-\nbody mix-\nture fits"
    assert words_stand_in("2 rigid-body mixture fits", both)
    assert words_stand_in("2 rigidbody mix-ture", both)
    assert not words_stand_in("2 rigid-body mix", both)
    # only a word that a line break split is put together again: two words are two words
    assert not words_stand_in("rigidbody", "with a rigid body fit")
    assert not words_stand_in("optibet", "used opti BET here")
    # a lone letter beside a number is joined by the tokenizer itself (the first reading); a
    # hyphen inside a line is no line break, and nothing is put together across it
    assert tokens("a 24") == ["a24"]
    assert words_stand_in("a24", "used a 24-parameter model")
    assert not words_stand_in("a24parameter", "used a 24-parameter model")
    assert not words_stand_in("24parameter", "used a 24-parameter model")
    # a term that ends its quote right after a lone letter's join: the run begins at the
    # quote's last piece (the review of the eighth build: no test reached that start)
    for phrase, ending in (("3dDespike", "Despiking used AFNI's 3dDespike"), ("24", "it had a 24")):
        assert not phrase_in_quote(phrase, ending) and words_stand_in(phrase, ending)
    # and one that begins at the quote's first piece (the review of the ninth build)
    opening = "rigid-\nbody registration was used."
    assert not phrase_in_quote("rigid-body registration", opening)
    assert words_stand_in("rigid-body registration", opening)
    assert words_stand_in("SPM12", "SPM12 a priori maps were used")
    assert not phrase_in_quote("SPM12", "SPM12 a priori maps were used")
    # a word that two line breaks split is three pieces, put together again
    thrice = "Tissue was segmented with a 3-class Gaus-\nsi-\nan mixture model."
    assert words_stand_in("3-class Gaussian mixture model", thrice)
    for part in ("3-class Gaus", "sian mixture", "an mixture model"):
        assert not words_stand_in(part, thrice), part
    # the second half of a split word may be one letter
    one_letter = "segmented with a 3-class Gaussian mixtur-\ne model."
    assert words_stand_in("3-class Gaussian mixture model", one_letter)
    assert not words_stand_in("3-class Gaussian mixtur", one_letter)
    # a line break in the words is read as one in a quote: the word is two pieces there. It
    # stands beside a quote that splits the word there or writes it as two words. Beside a
    # quote that prints the word whole it stands by the first reading only, which joins it
    assert not phrase_in_quote("3 rigid-\nbody fit", "with a 3 rigid body fit")
    assert words_stand_in("3 rigid-\nbody fit", "with a 3 rigid body fit")
    whole = "Tissue was segmented with a 3-class Gaussian mixture model."
    assert words_stand_in("3-class Gaussian mix-\nture model", mixture)
    assert not words_stand_in("3-class Gaussian mix-\nture model", whole)
    assert phrase_in_quote("Gaussian mix-\nture model", whole)


def test_each_quote_is_read_on_its_own() -> None:
    """A term whose first word ends one quote and whose second word begins another stands in
    neither."""
    first, second = "Signals from white", "Matter of fact, CSF too."
    term = _term("white matter", "white_matter", "model_mapped")
    assert term_from_quote(TISSUE, term, f"{first} {second}")  # one text: one run of tokens
    assert not term_from_quote(TISSUE, term, [first, second])
    assert term_from_quote(TISSUE, term, [first, "Then white matter signals."])
    s = SPEC[TISSUE]
    text = "Signals from white tissue were removed. Matter of fact, CSF too."
    fe = TermFieldResult(
        status="extracted",
        value="white matter",
        verbatim_quote=first,
        additional_quotes=[second],
        member="white_matter",
    )
    pf, diag, _ = _process_field(
        s.field_id,
        TISSUE,
        fe,
        s.literal_type,
        s.t,
        text,
        None,
        use_synonym_table=False,
        value_kind=s.value_kind,
        synonyms=(s.synonyms, s.underspecified),
    )
    _refused(pf, diag)
    # a tool-shaped term with no member is read the same way: its words, split where one quote
    # ends and the next begins, stand in neither, and in one quote they stand
    tool = SPEC["brain_extraction.method"]
    wrapped = "Skull stripping used the QXT-\nBRAIN tool."
    halves = ("Skull stripping used the QXT-\n", ["BRAIN tool."])
    for quote, more, kept in ((*halves, False), (wrapped, [], True)):
        for member in ("", "-"):
            fe = TermFieldResult(
                status="extracted",
                value="QXT-BRAIN",
                verbatim_quote=quote,
                additional_quotes=more,
                member=member,
            )
            pf, diag, _ = _process_field(
                tool.field_id,
                tool.dotted,
                fe,
                tool.literal_type,
                tool.t,
                f"{wrapped} Then the data were smoothed.",
                None,
                use_synonym_table=False,
                value_kind=tool.value_kind,
                synonyms=(tool.synonyms, tool.underspecified),
            )
            if kept:
                assert _read(pf) == [("QXT-BRAIN", None, "unrecognized")] and diag is None
            else:
                _refused(pf, diag)


def test_a_block_reads_the_term_and_not_the_sentence_around_it() -> None:
    """A block is written for a term. The second build read it against the quote as well, to
    catch a value cut out of a blocked form, and took a right member off wherever the sentence
    held one of its patterns for another reason. A value cut out of a blocked form keeps the
    member the table gives its words, as before D4: a stated limit."""
    least_squares = "The six motion parameters were regressed out using ordinary least squares."
    pf, diag = _coverage(MOTION, "six motion parameters", least_squares, "6param")
    assert _read(pf) == [("six motion parameters", "6param", "resolved")] and diag is None
    pf, diag = _coverage(MOTION, "six motion parameters", least_squares)
    assert _read(pf) == [("six motion parameters", "6param", "resolved")] and diag is None
    # the limit: the words are cut out of "non-rigid", and the table reads them as rigid
    pf, diag = _coverage(TRANSFORM, "rigid", NON_RIGID, "rigid")
    assert _read(pf) == [("rigid", "rigid", "resolved")] and diag is None
    # the whole form meets the block, from the table and from the model
    pf, diag = _coverage(TRANSFORM, "non-rigid", NON_RIGID)
    assert _read(pf) == [("non-rigid", None, "unrecognized")] and diag is None
    for field in (TRANSFORM, "spatial_normalization.warp"):  # the warp shares the block
        pf, diag = _coverage(field, "non-rigid", NON_RIGID, "rigid")
        assert _read(pf) == [("non-rigid", None, "unrecognized")]
        assert diag is not None and diag.failure_reason == "model_member_blocked:rigid"
        pf, diag = _coverage(field, "non-rigid", NON_RIGID, "nonlinear")
        assert _read(pf) == [("non-rigid", "nonlinear", "model_mapped")] and diag is None


def test_the_older_tool_name_check_does_not_refuse_a_faithful_copy() -> None:
    """The check of 2026-10-26 reads a tool-shaped value by the quote's tokens and runs first.
    For an answer with the member slot its refusal stands only where the term does not come
    from the quote by either reading. An answer of the older shape is read as before."""
    wrapped = "Motion artefacts were removed with ICA-\nAROMA in non-aggressive mode."
    pf, diag = _coverage("ica_denoise.method", "ICA-AROMA", wrapped, "aroma")
    assert _read(pf) == [("ICA-AROMA", "aroma", "resolved")] and diag is None
    _refused(*_coverage("ica_denoise.method", "ICA-AROMA", wrapped, cls=StepFieldResult))
    possessive = "Spikes were removed with AFNI's 3dDespike."
    pf, diag = _coverage("despike.method", "AFNI's 3dDespike", possessive, "afni_3dDespike")
    assert _read(pf) == [("AFNI's 3dDespike", "afni_3dDespike", "resolved")] and diag is None
    # a release with its beta letter, in a short quote: the model agrees with the table
    pf, diag = _coverage("coregistration.method", "SPM12b", "using SPM12b", "spm_coreg")
    assert _read(pf) == [("SPM12b", "spm_coreg", "resolved")] and diag is None
    # a tool the table does not know, wrapped at its hyphen: with a member and without
    hd = "Brains were extracted with HD-\nBET."
    pf, diag = _coverage(BRAIN, "HD-BET", hd, "other")
    assert _read(pf) == [("HD-BET", "other", "model_mapped")] and diag is None
    pf, diag = _coverage(BRAIN, "HD-BET", hd)
    assert _read(pf) == [("HD-BET", None, "unrecognized")] and diag is None
    # controls: words that are in no reading of the quote are refused, as before
    elsewhere = "Brains were extracted with another tool."
    _refused(*_coverage(BRAIN, "HD-BET", elsewhere, "other"))
    _refused(*_coverage(BRAIN, "ROBEX", elsewhere))


def test_each_term_of_a_list_is_read_on_its_own() -> None:
    """Whether a term is looked at does not depend on the other terms of its list. In the third
    build a term with no member was asked for its words only where the older check had refused
    the list, so a line break in another item's tool name decided it."""
    ica = "ica_denoise.method"
    kept = [("ICA-AROMA", "aroma", "resolved"), ("in-house classifier", None, "unrecognized")]
    for quote in (
        "Components were removed with ICA-AROMA.",
        "Components were removed with ICA-\nAROMA.",
    ):
        pf, diag = _coverage(ica, "ICA-AROMA; in-house classifier", quote, "aroma; -")
        assert _read(pf) == kept and diag is None, quote
    # a term with no member that is a tool name is read as before D4: it must be in the quote
    for quote in (
        "Components were removed with ICA-AROMA.",
        "Components were removed with ICA-\nAROMA.",
    ):
        _refused(*_coverage(ica, "ICA-AROMA; HOUSE99", quote, "aroma; -"))
    # ... against the quotes joined, as before D4 (a term that has a member: each on its own)
    s = SPEC["scrub.method"]
    first, second = "Motion outliers were detected with FSL.", "FEAT tools were not used for this."

    def split(member: str) -> Any:
        fe = TermFieldResult(
            status="extracted",
            value="FSL FEAT",
            verbatim_quote=first,
            additional_quotes=[second],
            member=member,
        )
        return _process_field(
            s.field_id,
            s.dotted,
            fe,
            s.literal_type,
            s.t,
            f"{first} {second}",
            None,
            use_synonym_table=False,
            value_kind=s.value_kind,
            synonyms=(s.synonyms, s.underspecified),
        )[:2]

    pf, diag = split(NO_MEMBER)
    assert _read(pf) == [("FSL FEAT", None, "unrecognized")] and diag is None
    _refused(*split("custom"))


def test_a_value_kept_because_the_readings_differ_is_read_as_the_table_read_it() -> None:
    """C7 keeps such a value in the paper's words. The quote holds a term for the table's
    member, as it did before D4, so the value is kept also where it is near the paper's words
    and not a copy of them. Read as a term with no member it was refused whole where the model
    differed and kept where it agreed."""
    coreg = "coregistration.method"
    quote = "Images were aligned with FSL's FLIRT."
    pf, diag = _coverage(coreg, "FSL FLIRT", quote, "flirt")
    assert _read(pf) == [("FSL FLIRT", "flirt", "resolved")] and diag is None
    for member, note in (("ants", "ants!=flirt"), (NO_MEMBER, "-!=flirt")):
        pf, diag = _coverage(coreg, "FSL FLIRT", quote, member)
        assert _read(pf) == [("FSL FLIRT", None, "unrecognized")]
        assert diag is not None and diag.failure_reason == f"model_member_differs:{note}"
    # a quote that holds no term for either reading: refused
    _refused(*_coverage(coreg, "FSL FLIRT", "Images were aligned with another tool.", "ants"))
    order = "temporal_filtering.relative_to_regression"
    both = "The band-pass filter and the nuisance regression were both applied."
    _refused(*_coverage(order, "before", both, "after"))


def test_a_wording_c12_stops_from_resolving_keeps_its_value() -> None:
    """C12 gives up the member of "CONN toolbox (SPM)", and not the value. An answer with no
    member slot (a value the checking pass supplies) is supported as it was while the bare
    alias resolved the wording: by a name of that member in the quote. In the third build it
    was read by its own words alone, and refused whole wherever the sentence words it
    otherwise."""
    for dotted, words, quote in (
        (
            "segmentation.method",
            "CONN toolbox (SPM)",
            "Tissues were segmented in the CONN toolbox running in SPM.",
        ),
        (
            "spatial_smoothing.method",
            "SPM 12 toolbox",
            "Images were smoothed with the toolbox of SPM 12.",
        ),
    ):
        pf, diag = _coverage(dotted, words, quote, cls=StepFieldResult)
        assert _read(pf) == [(words, None, "unrecognized")] and diag is None, words
        pf, diag = _coverage(dotted, words, quote, NO_MEMBER)  # and with the slot, no member
        assert _read(pf) == [(words, None, "unrecognized")] and diag is None, words
        _refused(*_coverage(dotted, words, "The step was run in a toolbox.", cls=StepFieldResult))
    # the member the alias gave such a wording until C12
    stops = cf.member_the_alone_rule_stops
    assert stops("segmentation.method", "CONN toolbox (SPM)") == "spm_segment"
    assert stops("spatial_smoothing.method", "SPM 12 toolbox") == "spm_smooth"
    assert stops("nuisance_regression.method", "run in SPM 12") == "spm"
    # none for a wording the table never resolved: a release inside a longer wording, a
    # number the list lacks, two tools named
    for never in (
        "CONN toolbox (SPM12)",
        "CAT12 (SPM12)",
        "SPM12 in MATLAB",
        "SPM3",
        "SPM96",
        "FAST (SPM)",
        "FSL FAST and SPM",
        "CONN toolbox",
    ):
        assert stops("segmentation.method", never) is None, never
    # none for a wording the resolver resolves still
    for still in ("SPM", "the SPM software", "SPM12", "SPM 12", "spm_segment"):
        assert stops("segmentation.method", still) is None, still
    assert stops(TRANSFORM, "rigid") is None  # a field with no such rule


def test_a_wording_the_table_never_resolved_is_read_by_its_own_words() -> None:
    """A wording that names SPM beside another tool, or by a release inside a longer wording,
    never resolved: its value is read by its own words, as before D4, and a quote that names
    only SPM does not hold it. The fourth build read every wording in which a rule finds a
    member NAMED, and kept these on such a quote."""
    coreg = "coregistration.method"
    spm = "Functional images were coregistered to the T1 in SPM12."
    for words in (
        "FLIRT (SPM)",
        "FLIRT and SPM",
        "bbregister and SPM12",
        "CAT12 (SPM12)",
        "SPM12 in MATLAB",
        "SPM3",
        "SPM96",
    ):
        _refused(*_coverage(coreg, words, spm, cls=StepFieldResult))  # no member slot
        for member in (None, NO_MEMBER, "spm_coreg", "flirt", "other"):
            _refused(*_coverage(coreg, words, spm, member))
        # control: the same wording in its quote is kept
        pf, diag = _coverage(coreg, words, f"Registration used {words}.", cls=StepFieldResult)
        assert _read(pf) == [(words, None, "unrecognized")] and diag is None, words
    # control: the wording C12 stops is kept on the same quote
    pf, diag = _coverage(coreg, "CONN toolbox (SPM)", spm, cls=StepFieldResult)
    assert _read(pf) == [("CONN toolbox (SPM)", None, "unrecognized")] and diag is None
    # and a quote that names no tool, through the alias "coregister" of SPM's member, as
    # while the alias resolved the wording
    assert cf.COREG_METHOD["spm_coreg"] == ["SPM coregister", "coregister", "SPM"]
    verb = "Functional images were coregistered to the T1 image."
    pf, diag = _coverage(coreg, "CONN toolbox (SPM)", verb, cls=StepFieldResult)
    assert _read(pf) == [("CONN toolbox (SPM)", None, "unrecognized")] and diag is None
    _refused(*_coverage(coreg, "FLIRT (SPM)", verb, cls=StepFieldResult))


def test_the_member_the_alias_gave_until_c12_is_supported_as_it_was() -> None:
    """ "CONN toolbox (SPM)" read by the model as SPM's member: the term is the model's
    reading, and its quote is read as it was while the alias resolved the wording, by a name
    of that member. C12 was ruled on the premise that the stricter table costs no value. With
    any other member from the model only the words count."""
    nuisance = "nuisance_regression.method"
    words = "CONN toolbox (SPM)"
    quote = "Regression was done in CONN, which runs on SPM and calls 3dTproject."
    pf, diag = _coverage(nuisance, words, quote, "spm")
    assert _read(pf) == [(words, "spm", "model_mapped")] and diag is None
    # any other member: only the words count, also where the quote names that member
    assert cf.NUISANCE_METHOD["afni_3dtproject"] == ["3dTproject"]
    for member in ("other", "custom", "afni_3dtproject"):
        _refused(*_coverage(nuisance, words, quote, member))
    # the words in the quote: any member stands, as for every term the table leaves unresolved
    literal = "Regression was done in the CONN toolbox (SPM)."
    for member in ("spm", "other", "custom"):
        pf, diag = _coverage(nuisance, words, literal, member)
        assert _read(pf) == [(words, member, "model_mapped")] and diag is None, member
    # a quote that names neither the words nor the member
    _refused(*_coverage(nuisance, words, "Regression was done in a toolbox.", "spm"))
    # a wording the table never resolved (two tools) has no such support
    assert cf.member_the_alone_rule_stops(nuisance, "3dTproject (SPM)") is None
    _refused(*_coverage(nuisance, "3dTproject (SPM)", "Regression was done in SPM.", "spm"))
    # the function both terms are supported by: the member, where the quote names it
    assert stopped_wording_named(nuisance, words, quote) == "spm"
    assert stopped_wording_named(nuisance, words, "Regression was done in a toolbox.") is None
    assert stopped_wording_named(nuisance, "3dTproject (SPM)", quote) is None
    assert stopped_wording_named(TRANSFORM, "rigid", "A rigid fit.") is None
    # term_from_quote itself knows no exception: the model's reading by its words alone
    assert not term_from_quote(nuisance, _term(words, "spm", "model_mapped"), quote)


def test_a_stopped_wording_s_names_are_read_one_way_with_and_without_the_member() -> None:
    """The two terms a stopped wording may end as, one with no member and one with the member
    the alias gave it, have the names of that member read by one function, as the wording was
    read while the alias resolved it. The fifth build read the names another way for the
    second kind, and kept
    "CONN toolbox (SPM)" as SPM's member on a quote that holds the name only with a soft
    hyphen inside it, which the same answer with no member was refused on."""
    coreg = "coregistration.method"
    words = "CONN toolbox (SPM)"
    # each verdict is the one the same value had while the alias resolved the wording
    for quote, kept in (
        ("Functional images were coregistered to the T1 in SPM12.", True),
        ("Functional images were coregistered to the T1 image.", True),
        ("Coregistration used SPM.", True),
        ("Images were aligned in the CONN toolbox (SPM).", True),
        ("Coregistration used S\u00adPM.", False),  # the tokens read "s" and "pm"
        ("Coregistration used the SPM-\ncoregister routine.", False),  # one token
        ("Coregistration used a toolbox.", False),
        ("Images were aligned in CONN, then smoothed.", False),
    ):
        want = "EXTRACTED" if kept else "MISSING_FROM_PAPER"
        without = _coverage(coreg, words, quote, cls=StepFieldResult)[0].extraction.status
        dash = _coverage(coreg, words, quote, NO_MEMBER)[0].extraction.status
        with_it = _coverage(coreg, words, quote, "spm_coreg")[0].extraction.status
        assert (without, dash, with_it) == (want, want, want), quote
    # two quotes: the name of the member in the second only, and the names read in the quotes
    # joined, as while the alias resolved the wording
    s = SPEC[coreg]
    first, second = "Images were aligned in a toolbox.", "The toolbox runs on SPM."
    for answer in (
        StepFieldResult(
            status="extracted", value=words, verbatim_quote=first, additional_quotes=[second]
        ),
        TermFieldResult(
            status="extracted",
            value=words,
            verbatim_quote=first,
            additional_quotes=[second],
            member=NO_MEMBER,
        ),
        TermFieldResult(
            status="extracted",
            value=words,
            verbatim_quote=first,
            additional_quotes=[second],
            member="spm_coreg",
        ),
        TermFieldResult(
            status="extracted",
            value=words,
            verbatim_quote=second,
            additional_quotes=[first],
            member="spm_coreg",
        ),
    ):
        pf, _diag, _ = _process_field(
            s.field_id,
            coreg,
            answer,
            s.literal_type,
            s.t,
            f"{first} {second}",
            None,
            use_synonym_table=False,
            value_kind=s.value_kind,
            synonyms=(s.synonyms, s.underspecified),
        )
        assert pf.extraction.status == "EXTRACTED", answer
    # a name of the member that stands only in the quotes joined: its first word ends one
    # quote and its second begins the other
    seg = "segmentation.method"
    assert "unified segmentation" in cf.SEGMENTATION_METHOD["spm_segment"]
    one, two = "Tissue classes came from the unified", "segmentation of the T1 image."
    spec = SPEC[seg]
    for answer in (
        StepFieldResult(
            status="extracted", value=words, verbatim_quote=one, additional_quotes=[two]
        ),
        TermFieldResult(
            status="extracted",
            value=words,
            verbatim_quote=one,
            additional_quotes=[two],
            member="spm_segment",
        ),
        # an answer with the slot that ends with no member takes a path of its own
        *(
            TermFieldResult(
                status="extracted",
                value=words,
                verbatim_quote=one,
                additional_quotes=[two],
                member=member,
            )
            for member in (NO_MEMBER, "", None)
        ),
    ):
        pf, _diag, _ = _process_field(
            spec.field_id,
            seg,
            answer,
            spec.literal_type,
            spec.t,
            f"{one} {two}",
            None,
            use_synonym_table=False,
            value_kind=spec.value_kind,
            synonyms=(spec.synonyms, spec.underspecified),
        )
        assert pf.extraction.status == "EXTRACTED", answer
    # the words themselves are read as any term's: with the slot also by the second reading,
    # so a copy only that reading finds is kept with the slot and refused without it
    nuisance = "nuisance_regression.method"
    wrapped = "Regression was run in-\nSPM 12 here."
    _refused(*_coverage(nuisance, "run in SPM 12", wrapped, cls=StepFieldResult))
    for member in (NO_MEMBER, "spm"):
        pf, _diag = _coverage(nuisance, "run in SPM 12", wrapped, member)
        assert pf.extraction.status == "EXTRACTED", member


def test_the_words_of_a_term_are_read_whole() -> None:
    """The first five builds cut the words of a term that has a member at an "@", as an alias
    with its @VALUE marker is: "@SSwarper" was checked as nothing and refused, and from the
    third build on "AFNI @ANATICOR" was checked as "AFNI" and kept beside a sentence that
    names only AFNI (the review of the fifth)."""
    nuisance = "nuisance_regression.method"
    afni = "Nuisance signals were regressed out in AFNI."
    for member in ("other", "custom", "afni_3dtproject"):
        _refused(*_coverage(nuisance, "AFNI @ANATICOR", afni, member))
    pf, diag = _coverage(nuisance, "AFNI @ANATICOR", "Regression used AFNI @ANATICOR.", "other")
    assert _read(pf) == [("AFNI @ANATICOR", "other", "model_mapped")] and diag is None
    program = "Skull stripping used the AFNI program @SSwarper."
    pf, diag = _coverage(BRAIN, "@SSwarper", program, "other")
    assert _read(pf) == [("@SSwarper", "other", "model_mapped")] and diag is None
    # a second tool after the "@" is a second tool: no wording C12 alone stops
    coreg = "coregistration.method"
    assert cf.member_the_alone_rule_stops(coreg, "SPM toolbox @ FLIRT") is None
    for member in ("spm_coreg", "flirt", "other"):
        _refused(
            *_coverage(coreg, "SPM toolbox @ FLIRT", "Images were coregistered in SPM.", member)
        )
    assert not term_from_quote(
        coreg, _term("FLIRT @ ANTs", "flirt", "resolved"), "With bbregister."
    )
    # a field of the shared call: a model's reading whose words are not in the quote
    _refused(*_shared(SPACE, "atlas space", "Images were preprocessed.", "Talairach"))


def test_the_member_the_alone_rule_stops_against_the_resolver(monkeypatch: Any) -> None:
    """member_the_alone_rule_stops is checked against the resolver itself, on the six fields
    that have such an alias. With the alone rule lifted (the alias as it was until C12) the
    resolver gives a wording a member; with the rule it gives none: that member is the answer.
    For every other wording here the answer is None (the form "other (phrase)", which the
    resolver reads before the table, is not asked of the function)."""
    from extractor_mvp.extractor import _resolve_term

    fields = sorted(dotted for dotted, rules in cf.TERM_RULES.items() if rules.alone)
    assert len(fields) == 6

    def members(spec: Any, wordings: list[str]) -> dict[str, Any]:
        table = (spec.synonyms, spec.underspecified)
        return {
            w: _resolve_term(w, spec.literal_type, table, spec.dotted).resolved for w in wordings
        }

    for dotted in fields:
        stopped = 0
        spec = SPEC[dotted]
        others = [a for m, aliases in spec.synonyms.items() for a in aliases[:2] if "SPM" not in a]
        wordings = [
            "SPM",
            "the SPM software",
            "SPM12",
            "SPM 12",
            "SPM-8",
            "SPM3",
            "SPM 3",
            "SPM96",
            "run in SPM",
            "run in SPM 12",
            "CONN toolbox (SPM)",
            "CONN toolbox (SPM12)",
            "DPARSF (SPM8)",
            "SPM12 in MATLAB",
            "in-house code (SPM)",
            "toolbox",
            "ANTs symmetric normalization",
            "ANTs (SyN)",
            *typing.get_args(spec.literal_type),
            *(f"{alias} (SPM)" for alias in others),
            *(f"{alias} and SPM 12" for alias in others),
            *(f"SPM, not {alias}" for alias in others),
        ]
        with_rule = members(spec, wordings)
        with monkeypatch.context() as lifted:
            lifted.setitem(
                cf.TERM_RULES, dotted, dataclasses.replace(cf.TERM_RULES[dotted], alone={})
            )
            until_c12 = members(spec, wordings)
        for w in wordings:
            want = until_c12[w] if with_rule[w] is None else None
            assert cf.member_the_alone_rule_stops(dotted, w) == want, (dotted, w)
            stopped += want is not None
        assert stopped >= 4, dotted  # each field has wordings the rule stops


def test_what_stops_the_table_is_asked_in_order(monkeypatch: Any) -> None:
    """table_reading says "alone" only where neither a block nor another named member stands
    against the table's member, so that "alone" means the alias gave the member until C12. No
    field of today's tables has a wording that meets two of the three, so two are made."""
    dotted = "segmentation.method"
    spec = SPEC[dotted]
    words = "CONN toolbox (SPM)"

    def reading() -> tuple[str | None, str | None]:
        resolution, stopped = cf.table_reading(dotted, words, spec.synonyms, spec.underspecified)
        return resolution.resolved, stopped

    assert reading() == ("spm_segment", "alone")
    assert cf.member_the_alone_rule_stops(dotted, words) == "spm_segment"
    rules = cf.TERM_RULES[dotted]
    with monkeypatch.context() as m:
        m.setitem(
            cf.TERM_RULES,
            dotted,
            dataclasses.replace(rules, block={**rules.block, "spm_segment": ("toolbox",)}),
        )
        assert reading() == ("spm_segment", "block")
        assert cf.member_the_alone_rule_stops(dotted, words) is None
    with monkeypatch.context() as m:
        m.setitem(
            cf.TERM_RULES,
            dotted,
            dataclasses.replace(rules, named_by={**rules.named_by, "fsl_fast": ("toolbox",)}),
        )
        assert reading() == ("spm_segment", "named")
        assert cf.member_the_alone_rule_stops(dotted, words) is None
    assert reading() == ("spm_segment", "alone")  # the tables are as they were
    # a wording the table does not resolve has nothing to stop
    resolution, nothing = cf.table_reading(dotted, "FAST (SPM)", spec.synonyms, spec.underspecified)
    assert (resolution.resolved, nothing) == (None, None)


def test_other_needs_its_words_also_where_the_quote_says_other() -> None:
    other = _term("ROBEX", "other", "resolved")
    assert not term_from_quote(BRAIN, other, "Some other tool was used.")
    assert term_from_quote(BRAIN, other, "ROBEX and no other tool was used.")
    # a bare "other" is no term, whatever punctuation stands around the word
    said = "Some other tool was used."
    for bare in ("other", "Other", "other.", "(other)", '"other"', " other ", "other;", "other_"):
        assert not term_from_quote(BRAIN, _term(bare, "other", "model_mapped"), said), bare
    _refused(*_coverage(BRAIN, "other.", said, "other"))
    assert term_from_quote(BRAIN, _term("other tool", "other", "model_mapped"), said)  # control


def test_a_member_the_table_gates_on_a_number_needs_that_number() -> None:
    """The table reads "grand mean" as the 10000 convention only beside 10000. The first build
    took the model's fsl_grand_mean_10000 for it beside 100."""
    at_100 = "Each run was scaled to a grand mean of 100."
    pf, diag = _shared(CONVENTION, "grand mean", at_100, "fsl_grand_mean_10000", 100.0)
    assert _read(pf) == [("grand mean", None, "unrecognized")]
    assert diag is not None and diag.failure_reason == "model_member_gated:fsl_grand_mean_10000"
    # the member whose number is there stands
    pf, diag = _shared(CONVENTION, "grand mean", at_100, "spm_grand_mean_100", 100.0)
    assert _read(pf) == [("grand mean", "spm_grand_mean_100", "model_mapped")] and diag is None
    at_10000 = "Each run was scaled to a grand mean of 10000."
    pf, diag = _shared(CONVENTION, "grand mean", at_10000, "fsl_grand_mean_10000", 10000.0)
    assert _read(pf) == [("grand mean", "fsl_grand_mean_10000", "resolved")] and diag is None
    # no sibling value: the number in the words themselves counts, in digits, however its
    # thousands are set apart
    for number in ("10000", "10,000", "10 000", "10\u2009000"):
        words = f"scaled to a whole-run mean of {number}"
        pf, diag = _shared(CONVENTION, words, f"Each run was {words}.", "fsl_grand_mean_10000")
        assert _read(pf) == [(words, "fsl_grand_mean_10000", "model_mapped")], number
    for words in ("whole-run mean scaling", "scaled to a whole-run mean of ten thousand"):
        pf, diag = _shared(CONVENTION, words, f"Each run: {words}.", "fsl_grand_mean_10000")
        assert _read(pf) == [(words, None, "unrecognized")]
        assert diag is not None
        assert diag.failure_reason == "model_member_gated:fsl_grand_mean_10000"
    assert numbers_stated("a mean of 10 000 and 0.5") == {10000.0, 0.5}  # not 10, not 0
    assert numbers_stated("10\u00a0000") == numbers_stated("10\u202f000") == {10000.0}
    assert numbers_stated("1 0000") == {1.0, 0.0}  # a group of four digits is no thousands
    assert numbers_stated("ten thousand") == set()
    # the pieces of a spaced number meet no gate: "100 000" is not the 100 convention
    words = "grand mean scaling to 100 000"
    pf, diag = _shared(CONVENTION, words, f"Each run: {words}.", "spm_grand_mean_100")
    assert _read(pf) == [(words, None, "unrecognized")]
    assert diag is not None and diag.failure_reason == "model_member_gated:spm_grand_mean_100"
    # a member no alias of which is gated is not asked for a number
    band = "between 0.01 and 0.1 Hz"
    pf, diag = _coverage(PASS_TYPE, band, f"Filtered {band}.", "band_pass")
    assert _read(pf) == [(band, "band_pass", "model_mapped")]


def test_a_gated_alias_in_the_quote_names_its_member_only_beside_its_number() -> None:
    """A value that is the member's token is kept where a quote holds a name of the member. An
    alias tied to a number is such a name only where the number is the sibling value or stands
    in that quote. Until the review of D4 "grand mean" in a sentence that says 100 supported
    the token of the 10000 convention."""
    token = "fsl_grand_mean_10000"
    at_100 = "The grand mean of each run was scaled to 100."
    _refused(*_shared(CONVENTION, token, at_100, token, 100.0))
    for quote, context in (
        ("The grand mean of each run was scaled to 10000.", None),
        ("The grand mean of each run was scaled to 10 000.", None),
        ("The grand mean of each run was scaled.", 10000.0),
    ):
        pf, diag = _shared(CONVENTION, token, quote, token, context)
        assert _read(pf) == [(token, token, "resolved")] and diag is None, quote
    term = _term(token, token, "resolved")
    assert not term_from_quote(CONVENTION, term, at_100, 100.0)
    assert not term_from_quote(CONVENTION, term, at_100)
    assert term_from_quote(CONVENTION, term, at_100, 10000.0)  # the sibling value is the gate
    # an answer of the older shape is read as before: the rule of 2026-10-26 reads no gate
    field_id, literal, t = SHARED[CONVENTION]
    fe = StepFieldResult(status="extracted", value=token, verbatim_quote=at_100)
    pf, diag, _ = _process_field(field_id, CONVENTION, fe, literal, t, at_100, 100.0)
    assert _read(pf) == [(token, token, "resolved")] and diag is None


def test_a_term_that_names_members_without_resolving_keeps_the_model_s_member() -> None:
    """C12 was ruled on this: "a term the table does not resolve keeps the model's member".
    A wording that names SPM inside it, or two tools, leaves the table without a reading, and
    the model's member stands whatever it is. The second build refused every member but the
    SPM one for such a wording, which took ``other`` off a toolbox and ``dartel`` off DARTEL."""
    for dotted, words, member in (
        ("segmentation.method", "CAT12 (SPM12)", "other"),
        ("spatial_normalization.method", "DARTEL (SPM12)", "dartel"),
        ("nuisance_regression.method", "CONN toolbox (SPM)", "other"),
        ("nuisance_regression.method", "CONN toolbox (SPM)", "spm"),
        ("nuisance_regression.method", "SPM12 in MATLAB", "custom"),
        ("coregistration.method", "FLIRT and bbregister", "flirt"),
        ("coregistration.method", "FLIRT and bbregister", "ants"),
    ):
        pf, diag = _coverage(dotted, words, f"The step used {words}.", member)
        assert _read(pf) == [(words, member, "model_mapped")] and diag is None, (words, member)
        # the table alone gives no member for it
        pf, diag = _coverage(dotted, words, f"The step used {words}.")
        assert _read(pf) == [(words, None, "unrecognized")], words


def test_a_member_in_another_case_or_with_spaces_around_it_is_the_member() -> None:
    quote = "Data were warped to Talairach atlas space."
    pf, diag = _shared(SPACE, "Talairach atlas space", quote, "talairach")
    assert _read(pf) == [("Talairach atlas space", "Talairach", "resolved")] and diag is None
    band, filtered = "between 0.01 and 0.1 Hz", "Filtered between 0.01 and 0.1 Hz."
    pf, diag = _coverage(PASS_TYPE, band, filtered, " Band_Pass ")
    assert _read(pf) == [(band, "band_pass", "model_mapped")]
    pf, diag = _coverage(PASS_TYPE, band, filtered, "bandpass")
    assert _read(pf) == [(band, None, "unrecognized")]
    assert diag is not None and diag.failure_reason == "model_member_not_listed:bandpass"
    # a member of spaces alone is an empty slot: no reading, and no note
    pf, diag = _coverage(PASS_TYPE, band, filtered, "  ")
    assert _read(pf) == [(band, None, "unrecognized")] and diag is None
    # a separator left at the end of one member, as the list format has it
    pf, diag = _coverage(PASS_TYPE, band, filtered, "band_pass;")
    assert _read(pf) == [(band, "band_pass", "model_mapped")] and diag is None
    pf, diag = _coverage("coregistration.method", "FLIRT", "Coregistration used FLIRT.", "-;")
    assert _read(pf) == [("FLIRT", None, "unrecognized")]
    assert diag is not None and diag.failure_reason == "model_member_differs:-!=flirt"
    # two members for one term are no member of the field
    pf, diag = _coverage(PASS_TYPE, band, filtered, "band_pass; high_pass")
    assert diag is not None
    assert diag.failure_reason == "model_member_not_listed:band_pass; high_pass"


def test_one_reading_of_what_the_model_wrote_in_member() -> None:
    """The member check and the detrend rule read the same string through one function,
    member_read: what it returns is what the member check does with the string."""
    literal = SPEC[DETREND].literal_type
    table = _term("Drift of order one", None, "unrecognized")
    for written, read in (
        ("none", "none"),
        ("none;", "none"),
        (" ; linear ", "linear"),
        ("Linear", "linear"),
        (NO_MEMBER, NO_MEMBER),
        ("-;", NO_MEMBER),
        (" - ", NO_MEMBER),
        ("", None),
        ("  ", None),
        (None, None),
        ("None", None),
        ("nOne", None),
        ("cubic", None),
        ("cubic;", None),
        ("linear; quadratic", None),
    ):
        assert member_read(written, literal) == read, written
        if written is None or not written.strip():
            continue  # an empty slot reaches the member check as no member at all
        term, note = _checked_term(DETREND, table, written.strip(), literal)
        if read is None:
            shown = "cubic" if written == "cubic;" else written
            assert (term, note) == (table, f"model_member_not_listed:{shown}"), written
        elif read == NO_MEMBER:
            assert term == table and note is None, written
        else:
            assert (term.resolved, term.resolution, note) == (read, "model_mapped", None), written


def test_the_string_none_in_another_case_is_not_the_member_none() -> None:
    """ "None" is how a null is written. Read as the member none it would record that no
    detrending was done for an answer that says nothing about it."""
    quote = "The series were detrended with a polynomial."
    for null in ("None", "NONE"):
        pf, diag = _coverage(DETREND, "detrended with a polynomial", quote, null)
        assert _read(pf) == [("detrended with a polynomial", None, "unrecognized")]
        assert diag is not None and diag.failure_reason == f"model_member_not_listed:{null}"
    pf, diag = _coverage(DETREND, "No detrending", "No detrending was done.", "none")
    assert _read(pf) == [("No detrending", "none", "model_mapped")] and diag is None  # control


def test_the_plain_alias_ants_does_not_take_a_wording_that_names_syn() -> None:
    """ANTs with its SyN transform is the member ants_syn. The first build read "ANTs symmetric
    normalization" as ants and refused the model's ants_syn as differing. A second build
    resolved every wording that holds both names to ants_syn, negated and two-tool wordings
    included. Now a block keeps ants off such a wording, the alias "ANTs SyN" resolves as it
    did, and for every other form the model's member stands."""
    from extractor_mvp.extractor import _resolve_term

    method = "spatial_normalization.method"
    s = SPEC[method]

    def member(words: str, spec: Any = s) -> str | None:
        return _resolve_term(
            words, spec.literal_type, (spec.synonyms, spec.underspecified), spec.dotted
        ).resolved

    assert member("ANTs SyN") == "ants_syn" and member("SyN") == "ants_syn"
    assert member("ANTs") == "ants" and member("synthetic ANTs") == "ants"
    for words in (
        "ANTs symmetric normalization",
        "ANTs symmetric image normalisation",
        "ANTs symmetric diffeomorphic image registration",
        "ANTs SyNQuick",
        "ANTs (SyN)",  # two names, and the table cannot choose
        "ANTs affine, no SyN",
        "FNIRT, not ANTs SyN",
        "DARTEL or ANTs SyN",
        "SPM12 and ANTs SyN",
    ):
        assert member(words) is None, words
    assert member("FNIRT") == "fnirt" and member("SPM12") == "spm_normalise"  # the SPM rule stays
    # the model's member: ants_syn stands, ants is kept off by the block
    for words in ("ANTs symmetric normalization", "ANTs SyNQuick", "ANTs (SyN)"):
        pf, diag = _coverage(method, words, f"Data were normalized with {words}.", "ants_syn")
        assert _read(pf) == [(words, "ants_syn", "model_mapped")] and diag is None, words
    words = "ANTs symmetric normalization"
    pf, diag = _coverage(method, words, f"Data were normalized with {words}.", "ants")
    assert _read(pf) == [(words, None, "unrecognized")]
    assert diag is not None and diag.failure_reason == "model_member_blocked:ants"
    pf, diag = _coverage(method, "FNIRT, not ANTs SyN", "FNIRT, not ANTs SyN, was used.", "fnirt")
    assert _read(pf) == [("FNIRT, not ANTs SyN", "fnirt", "model_mapped")] and diag is None
    # the block's three readings, each from the model's side: the name in its own capitals
    # anywhere, the word in another case, the name spelled out with any joint
    for words in (
        "ANTs (SyN)",
        "ANTs with SyN",
        "ANTs SyNquick",
        "ANTs BSplineSyN",
        "antsRegistrationSyN.sh",
        "ANTs (syn)",
        "ANTs with SYN",
        "ANTs symmetric-diffeomorphic",
        "ANTs Symmetric_Normalization",
    ):
        pf, diag = _coverage(method, words, f"Data were normalized with {words}.", "ants")
        assert _read(pf) == [(words, None, "unrecognized")], words
        assert diag is not None and diag.failure_reason == "model_member_blocked:ants", words
    pf, diag = _coverage(method, "ANTs syn", "Data were normalized with ANTs syn.", "ants")
    assert diag is not None and diag.failure_reason == "model_member_differs:ants!=ants_syn"
    # and what names no SyN: another word that ends so, a name that only begins like it
    for words in (
        "ANTs asymmetric normalization",
        "ANTs asymmetric diffeomorphic registration",
        "ANTs with SynthStrip",
        "synthetic ANTs",
    ):
        pf, diag = _coverage(method, words, f"Data were normalized with {words}.", "ants")
        assert _read(pf) == [(words, "ants", "resolved")] and diag is None, words
    # the coregistration method has no such member, and no such block: ANTs there is ants
    assert member("ANTs (SyN)", SPEC["coregistration.method"]) == "ants"


def test_every_kept_part_keeps_its_notes_under_the_name_the_record_stores() -> None:
    """One diagnostic is returned for a varied field, the first event's. It carries the notes of
    every part that is kept, each under the part's name as stored (stripped), which is the id
    of the part's line in the draft."""
    from conftest import FULL_TEXT, _canned_payload, stub_client
    from extractor_mvp.extractor import extract_preprocessing

    task = "For the task data FD above 0.5 mm was used."
    rest = "For the rest data DVARS above 5% was used."
    answer = TermFieldResult(
        status="varied",
        variants=[
            TermVariantResult(
                value="FD above 0.5 mm", member="fd_power", verbatim_quote=task, applies_to="all"
            ),
            TermVariantResult(
                value="FD above 0.5 mm",
                member="dvars",
                verbatim_quote=task,
                applies_to=" task data ",
            ),
            TermVariantResult(
                value="DVARS above 5%",
                member="fd_power",
                verbatim_quote=rest,
                applies_to="rest data",
            ),
        ],
    )
    prep, diagnostics, _ = extract_preprocessing(
        ParsedPaper(text=f"{FULL_TEXT} {task} {rest}", source="p"),
        "m",
        client=stub_client(
            _canned_payload(), temporal=TemporalVolumeExtraction(scrub_criterion=answer)
        ),
    )
    (diag,) = [d for d in diagnostics if str(d.field).startswith(CRITERION)]
    assert (diag.field, diag.failure_reason) == (
        f"{CRITERION}[all]",
        "varied_variant_applies_to_all",
    )
    assert diag.member_notes == (
        ("task data", "FD above 0.5 mm", "model_member_differs:dvars!=fd_power"),
        ("rest data", "DVARS above 5%", "model_member_differs:fd_power!=dvars"),
    )
    notes = member_notes(diagnostics)
    assert notes == {
        f"{CRITERION}[task data]": (
            "'FD above 0.5 mm': the drafter read it as dvars; the alias table reads it as fd_power"
        ),
        f"{CRITERION}[rest data]": (
            "'DVARS above 5%': the drafter read it as fd_power; the alias table reads it as dvars"
        ),
    }
    lines = {ln.split(" | ", 1)[0]: ln for ln in compact_draft(prep, notes).splitlines()}
    for key, sentence in notes.items():
        assert lines[key].endswith("| reason: " + sentence)
    plain = {ln.split(" | ", 1)[0]: ln for ln in compact_draft(prep).splitlines()}
    assert all(plain[key].endswith("| reason: ") for key in notes)


def test_a_part_whose_words_are_not_in_the_text_keeps_its_note_after_that_reason() -> None:
    from conftest import FULL_TEXT, _canned_payload, stub_client
    from extractor_mvp.extractor import extract_preprocessing

    task = "For the task data FD above 0.5 mm was used."
    rest = "For the rest data DVARS above 5% was used."
    answer = TermFieldResult(
        status="varied",
        variants=[
            TermVariantResult(
                value="FD above 0.5 mm",
                member="dvars",
                verbatim_quote=task,
                applies_to="pilot cohort",
            ),
            TermVariantResult(
                value="DVARS above 5%", member="dvars", verbatim_quote=rest, applies_to="rest data"
            ),
        ],
    )
    prep, diagnostics, _ = extract_preprocessing(
        ParsedPaper(text=f"{FULL_TEXT} {task} {rest}", source="p"),
        "m",
        client=stub_client(
            _canned_payload(), temporal=TemporalVolumeExtraction(scrub_criterion=answer)
        ),
    )
    lines = {
        ln.split(" | ", 1)[0]: ln
        for ln in compact_draft(prep, member_notes(diagnostics)).splitlines()
    }
    assert lines[f"{CRITERION}[pilot cohort]"].endswith(
        "| reason: the words for the part are not in the quote; 'FD above 0.5 mm': the drafter "
        "read it as dvars; the alias table reads it as fd_power"
    )
    assert lines[f"{CRITERION}[rest data]"].endswith("| reason: ")  # verified, and no note


def test_a_list_keeps_a_note_for_each_item() -> None:
    pf, diag = _coverage(TISSUE, "white matter, CSF", TISSUES, "gray_matter; white_matter")
    assert [t.resolved for t in pf.extraction.value] == [None, None]
    assert (
        diag is not None and diag.failure_reason == "model_member_differs:gray_matter!=white_matter"
    )
    assert diag.member_notes == (
        ("", "white matter", "model_member_differs:gray_matter!=white_matter"),
        ("", "CSF", "model_member_differs:white_matter!=ventricles"),
    )
    assert member_notes([diag]) == {
        TISSUE: (
            "'white matter': the drafter read it as gray_matter; the alias table reads it as "
            "white_matter; 'CSF': the drafter read it as white_matter; the alias table reads it "
            "as ventricles"
        )
    }


def _detrend(value: str, quote: str, member: str | None) -> tuple[Any, list[str]]:
    from conftest import stub_client

    answer = TermFieldResult(status="extracted", value=value, verbatim_quote=quote, member=member)
    out = extract_coverage(
        ParsedPaper(text=quote, source="p"),
        "m",
        client=stub_client(None, temporal=TemporalVolumeExtraction(nuisance_detrend=answer)),
    )
    pf = out.fields["nuisance_regression"]["detrend"]
    return out, [(t.verbatim, t.resolved, t.resolution) for t in [pf.extraction.value]] + [
        d.failure_reason for d in out.diagnostics if d.field == DETREND
    ]


def test_the_detrend_rule_gives_no_member_to_a_term_the_member_check_left_without_one() -> None:
    """The highest-order rule runs after the member check. In the first build it gave the term
    back the member the check had just refused: the model read "No linear detrending" as none,
    the table read linear, and the record said linear."""
    negated = "No linear detrending was applied."
    _out, got = _detrend("No linear detrending", negated, "none")
    assert got == [
        ("No linear detrending", None, "unrecognized"),
        "model_member_differs:none!=linear",
        f"{DETREND_RULE_WITHHELD}:linear",
    ]
    # with no member the table's reading stands, as before D4 (the table reads no negation)
    _out, got = _detrend("No linear detrending", negated, None)
    assert got == [("No linear detrending", "linear", "resolved")]
    # the model read the words as no member, and the sentence names an order
    both = "The series were detrended (linear and quadratic terms)."
    out, got = _detrend("detrended", both, NO_MEMBER)
    assert got == [("detrended", None, "unrecognized"), f"{DETREND_RULE_WITHHELD}:quadratic"]
    # its raw value is the term's words, and its raw quote the text of the value's spans (one
    # span here, the quote)
    (withheld,) = out.diagnostics
    assert (withheld.raw_value, withheld.raw_quote) == ("detrended", both)
    _out, got = _detrend("detrended", both, None)  # no member: the rule fills it, as before D4
    assert got == [
        ("detrended", "quadratic", "resolved"),
        "detrend_highest_order_named:None->quadratic",
    ]
    # a term that has a member is raised as before, the model's own included
    _out, got = _detrend("linear", "Linear and quadratic trends were removed.", "linear")
    assert got == [
        ("linear", "quadratic", "resolved"),
        "detrend_highest_order_named:linear->quadratic",
    ]
    drift = "Drift of order one, then quadratic detrending, was removed."
    _out, got = _detrend("Drift of order one", drift, "linear")
    assert got == [
        ("Drift of order one", "quadratic", "resolved"),
        "detrend_highest_order_named:linear->quadratic",
    ]
    _out, got = _detrend("Drift of order one", "Drift of order one was removed.", "linear")
    assert got == [("Drift of order one", "linear", "model_mapped")]
    # the member is read as the member check reads it: a separator around it, spaces
    for written in ("none;", "none,", " none "):
        _out, got = _detrend("No linear detrending", negated, written)
        assert got == [
            ("No linear detrending", None, "unrecognized"),
            "model_member_differs:none!=linear",
            f"{DETREND_RULE_WITHHELD}:linear",
        ], written
    for written in ("-;", " - "):
        _out, got = _detrend("detrended", both, written)
        assert got == [("detrended", None, "unrecognized"), f"{DETREND_RULE_WITHHELD}:quadratic"]
    # a string that is no member of the field is no reading: the answer is treated as one with
    # no member, and the rule fills the term as before D4. The second build withheld the rule
    # for the first three, and read "None" as the member none.
    for no_member in ("cubic", "quadratic.", "linear; quadratic", "None"):
        _out, got = _detrend("detrended", both, no_member)
        assert got == [
            ("detrended", "quadratic", "resolved"),
            f"model_member_not_listed:{no_member}",
            "detrend_highest_order_named:None->quadratic",
        ], no_member


def _stored(out: Any) -> dict[str, Any]:
    """The record the batch would write for a coverage extraction: steps and diagnostics, as
    JSON."""
    steps = [
        {"kind": kind, **{fid: pf.model_dump(mode="json") for fid, pf in by_id.items()}}
        for kind, by_id in out.fields.items()
    ]
    diagnostics = [dataclasses.asdict(d) for d in out.diagnostics]
    return json.loads(json.dumps({"preprocessing": {"steps": steps}, "diagnostics": diagnostics}))


def _stored_detrend(record: dict[str, Any]) -> dict[str, Any]:
    step = next(s for s in record["preprocessing"]["steps"] if s["kind"] == "nuisance_regression")
    return step["detrend"]["extraction"]["value"]


def test_the_scripts_leave_a_term_the_member_check_kept() -> None:
    """reresolve_terms.py and term_audit.py read stored words again with today's table. A term
    kept in the paper's words against the table, or left without a member by the detrend rule
    withheld, is left as stored: the record's diagnostics say which. In the first build the
    first script wrote the refused member back and the second called the record stale."""
    kept = {"verbatim": "No linear detrending", "resolved": None, "resolution": "unrecognized"}
    out, _got = _detrend("No linear detrending", "No linear detrending was applied.", "none")
    record = _stored(out)
    assert _stored_detrend(record) == kept
    check = ta.member_check(record)
    assert check.kept == {
        (DETREND, "", "No linear detrending"): "model_member_differs:none!=linear"
    }
    assert check.withheld == {DETREND}
    assert check.notes == (
        (DETREND, "No linear detrending", "none", "model_member_differs:none!=linear"),
    )
    (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == DETREND]
    assert value.now == ((None, "unrecognized"),)
    assert value.kept == ("model_member_differs:none!=linear",)
    assert sum(rr.reresolve_record(record).values()) == 0 and _stored_detrend(record) == kept
    # control: without its diagnostics the same record is read again, and takes the table's member
    bare = {**json.loads(json.dumps(record)), "diagnostics": []}
    assert rr.reresolve_record(bare)[DETREND] == 1
    assert _stored_detrend(bare)["resolved"] == "linear"
    # the rule withheld alone: the model read the words as no member, the table reads none
    out, _got = _detrend(
        "detrended", "The series were detrended (linear and quadratic terms).", NO_MEMBER
    )
    record = _stored(out)
    assert ta.member_check(record).kept == {} and ta.member_check(record).withheld == {DETREND}
    (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == DETREND]
    assert value.now == ((None, "unrecognized"),) and value.rule_quote is None
    assert sum(rr.reresolve_record(record).values()) == 0
    bare = {**json.loads(json.dumps(record)), "diagnostics": []}
    assert rr.reresolve_record(bare)[DETREND] == 1
    assert _stored_detrend(bare)["resolved"] == "quadratic"
    # a record that holds the rule's order in the term all the same, beside the diagnostic that
    # says the rule was withheld (an earlier build of the script wrote it there): both scripts
    # read the term again without the rule, and it returns to no member
    older = json.loads(json.dumps(record))
    step = next(s for s in older["preprocessing"]["steps"] if s["kind"] == "nuisance_regression")
    step["detrend"]["extraction"]["value"].update(resolved="quadratic", resolution="resolved")
    (value,) = [v for v in ta.iter_values(older, "paper_a") if v.field.dotted == DETREND]
    assert value.now == ((None, "unrecognized"),) and value.rule_quote is None
    assert rr.reresolve_record(older)[DETREND] == 1
    assert _stored_detrend(older) == {
        "verbatim": "detrended",
        "resolved": None,
        "resolution": "unrecognized",
    }


def test_the_audit_reads_a_kept_intensity_term_with_the_number_its_note_names(
    tmp_path: Path,
) -> None:
    """The table reads the intensity convention with the model's intensity value. A record does
    not keep that value where it failed its own check, and holds another where the checking
    pass then supplied one. A term kept against the table holds no member to tell the number.
    Its note names the member the table read, and the term is read with the first of these
    under which today's table still reads that member: what the record holds (its intensity
    value, or no number where it holds none), the number the member's aliases are tied to, no
    number. Where the table reads that member under none of them, the number stays what the
    record holds. Read with no number, with a supplied one, or with the member's number in
    place of the record's own, the term was listed as an unresolved wording beside its own note
    (the reviews of D4's ninth, tenth and eleventh build)."""
    sentence = "Each run was grand mean scaled to 10000 (grand mean scaling)."
    words = "grand mean scaling"
    pf, diag = _shared(CONVENTION, words, sentence, "fsl_grand_mean_10000", 100.0)
    note = "model_member_differs:fsl_grand_mean_10000!=spm_grand_mean_100"
    assert _read(pf) == [(words, None, "unrecognized")]
    assert diag is not None and diag.failure_reason == note
    step = {"kind": "intensity_normalization", "convention": pf.model_dump(mode="json")}
    record = json.loads(
        json.dumps({"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]})
    )
    assert "value" not in step  # the intensity value failed its own check and is not stored
    (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == CONVENTION]
    assert value.value_context == 100.0 and value.kept == (note,)
    assert sum(rr.reresolve_record(json.loads(json.dumps(record))).values()) == 0
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "paper_a.json").write_text(json.dumps(record), encoding="utf-8")
    text = ta.render(ta.audit([tmp_path]), [tmp_path])
    unresolved = text.split("## 3.")[1].split("## 4.")[0]
    assert f"| {words} | (unrecognized) | 1 | kept by the member check |" in text.splitlines()
    assert words not in unresolved
    # control: without its diagnostics the same term is an unresolved wording
    bare = {**record, "diagnostics": []}
    (tmp_path / "papers" / "paper_a.json").write_text(json.dumps(bare), encoding="utf-8")
    text = ta.render(ta.audit([tmp_path]), [tmp_path])
    assert words in text.split("## 3.")[1].split("## 4.")[0]
    # a value the checking pass supplied was never before the member check: no number is
    # taken from a note about the extraction's own answer
    supplied = json.loads(json.dumps(record))
    supplied["preprocessing"]["steps"][0]["convention"]["extraction"]["checker_supplied"] = True
    (value,) = [v for v in ta.iter_values(supplied, "paper_a") if v.field.dotted == CONVENTION]
    assert value.value_context is None and value.kept == (None,)
    # the record holds an intensity value all the same, the model's own or one the checking
    # pass supplied. The record's number is tried first, and the number of the note's member
    # where the table does not read that member at the record's (1000 and 10000 here)
    for stored, is_supplied in ((1000.0, True), (100.0, False), (10000.0, True)):
        other_number = json.loads(json.dumps(record))
        other_number["preprocessing"]["steps"][0]["value"] = {
            "extraction": {
                "status": "EXTRACTED",
                "value": stored,
                "spans": [],
                "checker_supplied": is_supplied,
            }
        }
        (value,) = [
            v for v in ta.iter_values(other_number, "paper_a") if v.field.dotted == CONVENTION
        ]
        assert value.value_context == 100.0 and value.kept == (note,), stored
    # a term that holds a member is not read with the note's number. With no intensity value
    # on the record it is read with the number its own member is tied to, as before D4
    held = json.loads(json.dumps(record))
    held_step = held["preprocessing"]["steps"][0]
    held_step["convention"]["extraction"]["value"].update(
        resolved="fsl_grand_mean_10000", resolution="resolved"
    )
    (value,) = [v for v in ta.iter_values(held, "paper_a") if v.field.dotted == CONVENTION]
    assert value.value_context == 10000.0 and value.kept == (None,)
    # and with the record's own number where the record holds one: the stored member is stale
    # at that number, and both scripts read the term again
    held_step["value"] = {"extraction": {"status": "EXTRACTED", "value": 100.0, "spans": []}}
    (value,) = [v for v in ta.iter_values(held, "paper_a") if v.field.dotted == CONVENTION]
    assert value.value_context == 100.0 and value.now == (("spm_grand_mean_100", "resolved"),)
    assert rr.reresolve_record(held)[CONVENTION] == 1
    assert held_step["convention"]["extraction"]["value"]["resolved"] == "spm_grand_mean_100"
    # the table may have read the note's member through an alias tied to no number: the
    # record's own number is the one it was read with, and the member's number would make
    # another member's alias fire beside it (the review of the eleventh build)
    loose = "median scaling to a global mean intensity to 10,000"
    pf, diag = _shared(
        CONVENTION,
        loose,
        f"Images were multiplied by 100 after {loose}.",
        "fsl_median_10000",
        100.0,
    )
    loose_note = "model_member_differs:fsl_median_10000!=fsl_grand_mean_10000"
    assert diag is not None and diag.failure_reason == loose_note
    field = SPEC_AUDIT[CONVENTION]
    assert ta.resolve(field, [loose], 100.0)[0][0] == "fsl_grand_mean_10000"
    assert ta.resolve(field, [loose], 10000.0)[0][0] is None  # two members at that number
    for stored_value, number in (({"value": 100.0}, 100.0), (None, None)):
        step = {"kind": "intensity_normalization", "convention": pf.model_dump(mode="json")}
        if stored_value is not None:
            step["value"] = {"extraction": {"status": "EXTRACTED", "spans": [], **stored_value}}
        ungated = json.loads(
            json.dumps(
                {"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]}
            )
        )
        (value,) = [v for v in ta.iter_values(ungated, "paper_a") if v.field.dotted == CONVENTION]
        assert value.value_context == number and value.kept == (loose_note,), stored_value

    def stored_with(pf: Any, diag: Any, number: float | None, is_supplied: bool) -> dict[str, Any]:
        step = {"kind": "intensity_normalization", "convention": pf.model_dump(mode="json")}
        if number is not None:
            step["value"] = {
                "extraction": {
                    "status": "EXTRACTED",
                    "value": number,
                    "spans": [],
                    "checker_supplied": is_supplied,
                }
            }
        whole = {"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]}
        return dict(json.loads(json.dumps(whole)))

    def convention(record: dict[str, Any]) -> Any:
        (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == CONVENTION]
        return value

    # no number is the last one tried. At a supplied 10000 or 1000 the table reads no member
    # for these words (at 10000, the number of the note's member, it reads two), and with no
    # number it reads the note's member. The review of the twelfth build: no test needed it
    assert ta.resolve(field, [loose], 1000.0)[0][0] is None
    assert ta.resolve(field, [loose], None)[0][0] == "fsl_grand_mean_10000"
    for stored in (10000.0, 1000.0):
        third = stored_with(pf, diag, stored, True)
        value = convention(third)
        assert value.value_context is None and value.kept == (loose_note,), stored
        (tmp_path / "papers" / "paper_a.json").write_text(json.dumps(third), encoding="utf-8")
        text = ta.render(ta.audit([tmp_path]), [tmp_path])
        assert f"| {loose} | (unrecognized) | 1 | kept by the member check |" in text.splitlines()
        assert loose not in text.split("## 3.")[1].split("## 4.")[0]
    # the order of the three. The record's own number before the member's: an alias tied to
    # no number reads the member at both
    plain = "global mean intensity to 10000"
    pf, diag = _shared(
        CONVENTION, plain, f"Images were scaled to a {plain}.", "spm_grand_mean_100", 100.0
    )
    plain_note = "model_member_differs:spm_grand_mean_100!=fsl_grand_mean_10000"
    assert diag is not None and diag.failure_reason == plain_note
    for number in (100.0, 10000.0, None):
        assert ta.resolve(field, [plain], number)[0][0] == "fsl_grand_mean_10000"
    value = convention(stored_with(pf, diag, 100.0, False))
    assert value.value_context == 100.0 and value.kept == (plain_note,)
    # a record that holds no intensity value holds no number, and that is tried first
    value = convention(stored_with(pf, diag, None, False))
    assert value.value_context is None and value.kept == (plain_note,)
    # and the member's number before none: the table reads the member at both, and not at the
    # record's supplied 1000
    longer = "global mean intensity to 10000 after mode scaling"
    pf, diag = _shared(
        CONVENTION, longer, f"Images were scaled to a {longer}.", "global_mode_1000", 100.0
    )
    longer_note = "model_member_differs:global_mode_1000!=fsl_grand_mean_10000"
    assert diag is not None and diag.failure_reason == longer_note
    assert ta.resolve(field, [longer], 1000.0)[0][0] is None
    for number in (10000.0, None):
        assert ta.resolve(field, [longer], number)[0][0] == "fsl_grand_mean_10000"
    value = convention(stored_with(pf, diag, 1000.0, True))
    assert value.value_context == 10000.0 and value.kept == (longer_note,)
    # a note whose member today's table reads under none of them, as after a change of the
    # table: the number stays what the record holds, and the term is a kept one where the
    # table reads a member for it there. With no number on the record the table reads none,
    # and the term is not a kept one
    pf, diag = _shared(CONVENTION, words, sentence, "fsl_grand_mean_10000", 100.0)
    assert diag is not None and diag.failure_reason == note
    stale = "model_member_differs:fsl_grand_mean_10000!=global_median_1000"
    assert ta.gated_value(field, "global_median_1000") == 1000.0
    for number in (100.0, 1000.0, None):
        assert ta.resolve(field, [words], number)[0][0] != "global_median_1000"
    for stored, context, kept in ((100.0, 100.0, stale), (None, None, None)):
        later = stored_with(pf, diag, stored, False)
        later["diagnostics"][0]["failure_reason"] = stale
        later["diagnostics"][0]["member_notes"] = [["", words, stale]]
        value = convention(later)
        assert value.value_context == context and value.kept == (kept,), stored
    # a part of a varied value: its note stands under the part's name
    task = "For the task runs, each run was grand mean scaled to 10000 (grand mean scaling)."
    rest = "For the rest runs, global scaling was used."
    varied = TermFieldResult(
        status="varied",
        variants=[
            TermVariantResult(
                value=words,
                member="fsl_grand_mean_10000",
                verbatim_quote=task,
                applies_to="task runs",
            ),
            TermVariantResult(value="global scaling", verbatim_quote=rest, applies_to="rest runs"),
        ],
    )
    field_id, literal, t = SHARED[CONVENTION]
    pf, diag, _ = _process_field(field_id, CONVENTION, varied, literal, t, f"{task} {rest}", 100.0)
    assert diag is not None and diag.member_notes == (("task runs", words, note),)
    step = {"kind": "intensity_normalization", "convention": pf.model_dump(mode="json")}
    parted = json.loads(
        json.dumps({"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]})
    )
    by_words = {
        str(v.items[0]["verbatim"]): v
        for v in ta.iter_values(parted, "paper_a")
        if v.field.dotted == CONVENTION
    }
    assert by_words[words].value_context == 100.0 and by_words[words].kept == (note,)
    assert by_words["global scaling"].kept == (None,)
    (tmp_path / "papers" / "paper_a.json").write_text(json.dumps(parted), encoding="utf-8")
    text = ta.render(ta.audit([tmp_path]), [tmp_path])
    assert f"| {words} | (unrecognized) | 1 | kept by the member check |" in text.splitlines()
    assert words not in text.split("## 3.")[1].split("## 4.")[0]


def test_the_audit_asks_the_detrend_rule_about_the_model_s_member(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """A detrend term whose member is the model's reading: the extractor asks the highest-order
    rule about that member, and leaves ``none`` alone. The audit asked the rule about the
    table's empty reading: it showed a stored ``none`` as quadratic, which neither the
    extraction nor reresolve_terms.py gives, and a stored quadratic as the rule's and not the
    model's (the review of D4's eighth build)."""
    both = "Linear and quadratic trends were removed."
    cases = [
        ("linear and quadratic trends", both, "none"),
        (
            "Slow drifts",
            "Slow drifts were removed with linear and quadratic regressors.",
            "quadratic",
        ),
        ("Drift of order one", "Drift of order one was removed.", "linear"),  # no order named
    ]
    records = []
    for i, (words, sentence, member) in enumerate(cases):
        out, got = _detrend(words, sentence, member)
        assert got == [(words, member, "model_mapped")], words
        record = _stored(out)
        records.append(record)
        (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == DETREND]
        assert value.now == ((None, "unrecognized"),), words
        assert sum(rr.reresolve_record(json.loads(json.dumps(record))).values()) == 0
        folder = tmp_path / f"set{i}"
        (folder / "papers").mkdir(parents=True)
        (folder / "papers" / "paper_a.json").write_text(json.dumps(record), encoding="utf-8")
        rows = ta.render(ta.audit([folder]), [folder]).splitlines()
        assert f"| {words} | {member} | 1 | the model's member |" in rows, words
    # a stored member the rule would raise today: the row stands under the rule's order and
    # says what the model read. An extraction does not write such a record (the rule raises
    # the member there); a re-check can, since it does not apply the rule
    raised = json.loads(json.dumps(records[2]))
    step = next(s for s in raised["preprocessing"]["steps"] if s["kind"] == "nuisance_regression")
    (span,) = step["detrend"]["extraction"]["spans"]
    span["text"] = "Drift of order one, then quadratic detrending, was removed."
    (value,) = [v for v in ta.iter_values(raised, "paper_a") if v.field.dotted == DETREND]
    assert value.now == (("quadratic", "resolved"),)
    folder = tmp_path / "raised"
    (folder / "papers").mkdir(parents=True)
    (folder / "papers" / "paper_a.json").write_text(json.dumps(raised), encoding="utf-8")
    rows = ta.render(ta.audit([folder]), [folder]).splitlines()
    assert "| Drift of order one | quadratic | 1 | by rule; the model read linear |" in rows
    # a part of a varied field: the rule never runs on a part, whatever its sentence names
    from conftest import stub_client

    task = "For the task data slow drifts were removed with linear and quadratic regressors."
    rest = "For the rest data slow drifts were removed."
    varied = TermFieldResult(
        status="varied",
        variants=[
            TermVariantResult(
                value="slow drifts", member="linear", verbatim_quote=task, applies_to="task data"
            ),
            TermVariantResult(
                value="slow drifts", member="none", verbatim_quote=rest, applies_to="rest data"
            ),
        ],
    )
    out = extract_coverage(
        ParsedPaper(text=f"{task} {rest}", source="p"),
        "m",
        client=stub_client(None, temporal=TemporalVolumeExtraction(nuisance_detrend=varied)),
    )
    record = _stored(out)
    values = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == DETREND]
    assert [v.now for v in values] == [((None, "unrecognized"),)] * 2
    folder = tmp_path / "varied"
    (folder / "papers").mkdir(parents=True)
    (folder / "papers" / "paper_a.json").write_text(json.dumps(record), encoding="utf-8")
    rows = ta.render(ta.audit([folder]), [folder]).splitlines()
    for member in ("linear", "none"):
        assert f"| slow drifts | {member} | 1 | the model's member |" in rows, member
    # only a member the MODEL read is asked about so: the same stored member with the status
    # "resolved" (an older table's reading of words today's table does not read) is a stale
    # one, and today's reading is the rule's on the table's
    older = json.loads(json.dumps(records[0]))
    step = next(s for s in older["preprocessing"]["steps"] if s["kind"] == "nuisance_regression")
    step["detrend"]["extraction"]["value"]["resolution"] = "resolved"
    (value,) = [v for v in ta.iter_values(older, "paper_a") if v.field.dotted == DETREND]
    assert value.now == (("quadratic", "resolved"),)
    # and only where the table alone reads nothing for the words: under a later table that
    # reads them, today's reading is the table's with the rule, whatever the model read
    later = json.loads(json.dumps(records[1]))  # "Slow drifts", the model's quadratic
    aliases = SPEC[DETREND].synonyms
    assert aliases is not None
    with monkeypatch.context() as patched:
        patched.setitem(aliases, "linear", [*aliases["linear"], "slow drifts"])
        # the table alone reads linear, and the rule raises it to the order the sentence names
        assert ta.resolve(SPEC_AUDIT[DETREND], ["Slow drifts"]) == [("linear", "resolved")]
        (value,) = [v for v in ta.iter_values(later, "paper_a") if v.field.dotted == DETREND]
        assert value.now == (("quadratic", "resolved"),)
        # a stored "none" the model read is the same: the table's reading, then the rule
        none_s = json.loads(json.dumps(records[0]))
        patched.setitem(aliases, "linear", [*aliases["linear"], "linear and quadratic trends"])
        (value,) = [v for v in ta.iter_values(none_s, "paper_a") if v.field.dotted == DETREND]
        assert value.now == (("quadratic", "resolved"),)
    # a term marked as the model's reading that holds no member (the schema allows it; no
    # extraction writes it) is read as any term with no member
    empty = json.loads(json.dumps(records[2]))
    step = next(s for s in empty["preprocessing"]["steps"] if s["kind"] == "nuisance_regression")
    step["detrend"]["extraction"]["value"]["resolved"] = None
    (span,) = step["detrend"]["extraction"]["spans"]
    span["text"] = "Drift of order one was removed by linear detrending."
    (value,) = [v for v in ta.iter_values(empty, "paper_a") if v.field.dotted == DETREND]
    assert value.now == (("linear", "resolved"),)
    # and only on the detrend field: a model's "linear" on another field is no order
    interpolation = "coregistration.interpolation"
    kernel = "Volumes were resampled with a first-order kernel after quadratic detrending."
    pf, diag = _coverage(interpolation, "first-order kernel", kernel, "linear")
    assert _read(pf) == [("first-order kernel", "linear", "model_mapped")] and diag is None
    step = {"kind": "coregistration", "interpolation": pf.model_dump(mode="json")}
    record = json.loads(json.dumps({"preprocessing": {"steps": [step]}, "diagnostics": []}))
    (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == interpolation]
    assert value.now == ((None, "unrecognized"),)


def test_only_a_term_kept_against_the_table_is_left_as_stored(monkeypatch: Any) -> None:
    """Of the six notes only ``model_member_differs`` says the record holds no member where the
    table reads one. After any other note the stored term is the table's own reading, and the
    scripts read it again: under a later table that reads its words it takes the member."""
    out, got = _detrend("Slow drifts", "Slow drifts were removed.", "cubic")
    assert got == [("Slow drifts", None, "unrecognized"), "model_member_not_listed:cubic"]
    record = _stored(out)
    check = ta.member_check(record)
    assert check.kept == {} and [note for *_, note in check.notes] == [got[1]]
    aliases = SPEC[DETREND].synonyms
    assert aliases is not None
    monkeypatch.setitem(aliases, "linear", [*aliases["linear"], "slow drifts"])
    (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == DETREND]
    assert value.now == (("linear", "resolved"),) and value.kept == (None,)
    assert rr.reresolve_record(record)[DETREND] == 1
    assert _stored_detrend(record)["resolved"] == "linear"
    # the same for a member the check refused: through a block, on a family term, by the
    # number it is tied to. Each under a later table that reads the words as a member
    transform = SPEC[TRANSFORM].synonyms
    spaces, _families = cf.SYNONYMS_BY_FIELD[cf.SHARED_VOCABULARY_FIELDS[SPACE]]
    conventions, _none = cf.SYNONYMS_BY_FIELD[cf.SHARED_VOCABULARY_FIELDS[CONVENTION]]
    assert transform is not None
    scaled = "whole-run mean scaling"
    cases = [
        (
            TRANSFORM,
            _coverage(TRANSFORM, "non-rigid", "A non-rigid transformation was used.", "rigid"),
            "model_member_blocked:rigid",
            (transform, "nonlinear", "non-rigid"),
        ),
        (
            SPACE,
            _shared(SPACE, "MNI", "Images were normalized to MNI space.", "MNI152NLin6Asym"),
            "model_member_on_family_term:MNI152NLin6Asym",
            (spaces, "MNI152NLin6Asym", "MNI"),
        ),
        (
            CONVENTION,
            _shared(CONVENTION, scaled, f"Each run used {scaled}.", "fsl_grand_mean_10000"),
            "model_member_gated:fsl_grand_mean_10000",
            (conventions, "fsl_grand_mean_10000", scaled),
        ),
    ]
    for dotted, (pf, diag), note, (table, member, alias) in cases:
        assert diag is not None and diag.failure_reason == note
        kind, field_id = dotted.split(".")
        step = {"kind": kind, field_id: pf.model_dump(mode="json")}
        stored = json.loads(
            json.dumps(
                {"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]}
            )
        )
        assert ta.member_check(stored).kept == {}, note
        (value,) = [v for v in ta.iter_values(stored, "paper_a") if v.field.dotted == dotted]
        assert value.now[0][0] is None and value.kept == (None,), note
        with monkeypatch.context() as later:
            later.setitem(table, member, [*table[member], alias])
            (value,) = [v for v in ta.iter_values(stored, "paper_a") if v.field.dotted == dotted]
            assert value.now == ((member, "resolved"),) and value.kept == (None,), note
            assert rr.reresolve_record(stored)[dotted] == 1, note


def test_the_scripts_leave_a_withheld_term_as_stored_after_a_table_change(
    monkeypatch: Any,
) -> None:
    """The record says the highest-order rule was withheld from a term the member check left
    without a member. A later table that resolves the words must not hand the term to that
    rule: a new extraction under that table keeps the words with no member, since the model
    read them as none. The fourth build read the words again, and the rule then wrote the
    order the record says was withheld."""
    both = "The series were detrended (linear and quadratic terms)."
    out, _got = _detrend("detrended", both, NO_MEMBER)
    record = _stored(out)
    stored = {"verbatim": "detrended", "resolved": None, "resolution": "unrecognized"}
    assert _stored_detrend(record) == stored
    monkeypatch.setitem(cf.DETREND, "linear", [*cf.DETREND["linear"], "detrended"])
    # control: the table reads the words now, and the same record without its diagnostics
    # takes the member and the rule
    bare = {**json.loads(json.dumps(record)), "diagnostics": []}
    assert rr.reresolve_record(bare)[DETREND] == 1
    assert _stored_detrend(bare)["resolved"] == "quadratic"
    assert sum(rr.reresolve_record(record).values()) == 0 and _stored_detrend(record) == stored
    (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == DETREND]
    assert value.now == ((None, "unrecognized"),) and value.kept == (None,)
    # a new extraction under the same table: the readings differ, and the rule is withheld
    _out, got = _detrend("detrended", both, NO_MEMBER)
    assert got == [
        ("detrended", None, "unrecognized"),
        "model_member_differs:-!=linear",
        f"{DETREND_RULE_WITHHELD}:quadratic",
    ]
    # a value the checking pass supplied was never before the member check: it is read
    # again, and its order is raised as a supplied order is
    supplied = json.loads(json.dumps(record))
    step = next(s for s in supplied["preprocessing"]["steps"] if s["kind"] == "nuisance_regression")
    step["detrend"]["extraction"]["checker_supplied"] = True
    (value,) = [v for v in ta.iter_values(supplied, "paper_a") if v.field.dotted == DETREND]
    assert value.now == (("quadratic", "resolved"),)
    assert rr.reresolve_record(supplied)[DETREND] == 1
    assert _stored_detrend(supplied)["resolved"] == "quadratic"


def test_the_scripts_leave_a_kept_part_and_read_the_other_parts_again(tmp_path: Path) -> None:
    from conftest import stub_client

    task = "For the task data FD above 0.5 mm was used."
    rest = "For the rest data FD above 0.5 mm was used."
    words = "FD above 0.5 mm"
    varied = TermFieldResult(
        status="varied",
        variants=[
            TermVariantResult(
                value=words, member="dvars", verbatim_quote=task, applies_to="task data"
            ),
            TermVariantResult(
                value=words, member="fd_power", verbatim_quote=rest, applies_to="rest data"
            ),
        ],
    )
    out = extract_coverage(
        ParsedPaper(text=f"{task} {rest}", source="p"),
        "m",
        client=stub_client(None, temporal=TemporalVolumeExtraction(scrub_criterion=varied)),
    )
    record = _stored(out)
    note = "model_member_differs:dvars!=fd_power"
    assert ta.member_check(record).kept == {(CRITERION, "task data", words): note}
    before = json.loads(json.dumps(record))
    assert sum(rr.reresolve_record(record).values()) == 0 and record == before
    # the same words in the other part are no kept term: a stale member there is read again
    step = next(s for s in record["preprocessing"]["steps"] if s["kind"] == "scrub")
    parts = {v["applies_to"]: v for v in step["criterion"]["extraction"]["variants"]}
    assert [t["resolved"] for t in parts["task data"]["value"]] == [None]
    # (left without a member there, as an older resolver might have left it: only the part
    # the note names is kept)
    parts["rest data"]["value"][0].update(resolved=None, resolution="unrecognized")
    assert rr.reresolve_record(record) == {CRITERION: 1}
    assert [t["resolved"] for t in parts["rest data"]["value"]] == ["fd_power"]
    assert [t["resolved"] for t in parts["task data"]["value"]] == [None]
    # nor is a value the checking pass supplied: it was never before the member check
    supplied = json.loads(json.dumps(before))
    step = next(s for s in supplied["preprocessing"]["steps"] if s["kind"] == "scrub")
    kept_part = step["criterion"]["extraction"]["variants"][0]
    step["criterion"]["extraction"] = {
        "status": "EXTRACTED",
        "value": kept_part["value"],
        "spans": kept_part["spans"],
        "checker_supplied": True,
    }
    supplied["diagnostics"][0]["member_notes"][0][0] = ""  # the note, as an extracted value's
    assert ta.member_check(supplied).kept == {(CRITERION, "", words): note}
    (value,) = [v for v in ta.iter_values(supplied, "paper_a") if v.field.dotted == CRITERION]
    assert value.kept == (None,) and value.now == (("fd_power", "resolved"),)
    assert rr.reresolve_record(supplied) == {CRITERION: 1}
    step["criterion"]["extraction"]["checker_supplied"] = False  # control: the extraction's own
    step["criterion"]["extraction"]["value"][0].update(resolved=None, resolution="unrecognized")
    (value,) = [v for v in ta.iter_values(supplied, "paper_a") if v.field.dotted == CRITERION]
    assert value.kept == (note,) and sum(rr.reresolve_record(supplied).values()) == 0
    # without its diagnostics the kept part is read again too
    bare = {**json.loads(json.dumps(before)), "diagnostics": []}
    assert rr.reresolve_record(bare) == {CRITERION: 1}
    # the audit: the kept term stands in a table of its own, flagged, neither stale nor an
    # unresolved wording; the other part's row is the table's
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "paper_a.json").write_text(json.dumps(before), encoding="utf-8")
    (tmp_path / "papers" / "liu_2005.json").write_text(json.dumps(before), encoding="utf-8")
    a = ta.audit([tmp_path])
    assert set(a.kept_wordings) == {(CRITERION, words, None)}
    assert a.kept_wordings[(CRITERION, words, None)]["flags"] == ["kept by the member check"]
    assert a.kept_wordings[(CRITERION, words, None)]["stale"] == set()
    assert a.wordings[(CRITERION, words, "fd_power")]["papers"] == {"paper_a"}
    text = ta.render(a, [tmp_path])
    assert f"| {words} | (unrecognized) | 1 | kept by the member check |" in text
    unresolved = text.split("## 3. Unresolved wordings", 1)[1].split("## 4.", 1)[0]
    assert words not in unresolved and "stale" not in text
    assert f"| {CRITERION} | {words} | dvars | {note} | paper_a |" in text
    # the held-out copy: counted, the kept term apart from the unresolved ones, nothing shown
    assert (a.held_out["terms"], a.held_out["unresolved"], a.held_out["kept"]) == (2, 0, 1)
    assert "kept by the member check 1." in text and "liu_2005" not in text


def test_the_audit_keeps_a_term_that_is_not_the_first_of_its_list(tmp_path: Path) -> None:
    """A note names its item by the item's own words, so a term kept against the table need not
    be the first of its list. The audit keeps the second item here, and does not show it as
    stale under the member the extraction refused."""
    quote = "Regressors were the white matter and CSF signals"
    pf, diag = _coverage(TISSUE, "white matter, CSF", quote, "white_matter; gray_matter")
    note = "model_member_differs:gray_matter!=ventricles"
    assert _read(pf) == [
        ("white matter", "white_matter", "resolved"),
        ("CSF", None, "unrecognized"),
    ]
    assert diag is not None and diag.member_notes == (("", "CSF", note),)
    step = {"kind": "nuisance_regression", "tissue_regressors": pf.model_dump(mode="json")}
    record = json.loads(
        json.dumps({"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]})
    )
    (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == TISSUE]
    assert value.kept == (None, note)
    assert value.now == (("white_matter", "resolved"), (None, "unrecognized"))
    assert sum(rr.reresolve_record(json.loads(json.dumps(record))).values()) == 0
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "paper_a.json").write_text(json.dumps(record), encoding="utf-8")
    rows = [
        line
        for line in ta.render(ta.audit([tmp_path]), [tmp_path]).splitlines()
        if line.startswith("| CSF |")
    ]
    assert rows == ["| CSF | (unrecognized) | 1 | kept by the member check |"]


def test_the_scripts_keep_one_item_where_the_same_words_stand_twice_in_a_list() -> None:
    """A note names its item by its words. Where the same words stand twice in one list and the
    member check kept one of them, only the item that holds no member is the kept one."""
    quote = "Regressors were the global signal, CSF, and the global signal of the mask."
    out_pf, diag = _coverage(
        TISSUE, "the global signal, CSF, the global signal", quote, "whole_brain; ventricles; -"
    )
    assert [t.resolved for t in out_pf.extraction.value] == ["whole_brain", "ventricles", None]
    step = {"kind": "nuisance_regression", "tissue_regressors": out_pf.model_dump(mode="json")}
    record = json.loads(
        json.dumps({"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]})
    )
    (value,) = ta.iter_values(record, "paper_a")
    assert value.kept == (None, None, "model_member_differs:-!=whole_brain")
    assert sum(rr.reresolve_record(record).values()) == 0
    extraction = record["preprocessing"]["steps"][0]["tissue_regressors"]["extraction"]
    extraction["value"][0]["resolved"] = "gray_matter"  # a stale member on the other item
    assert rr.reresolve_record(record) == {TISSUE: 1}
    assert [t["resolved"] for t in extraction["value"]] == ["whole_brain", "ventricles", None]


def test_a_note_keeps_only_the_item_the_table_reads_a_member_for(monkeypatch: Any) -> None:
    """A note names its item by its words. The same words may stand twice in a list and be
    read as a member only where they borrow the next item's noun ("white" before "gray
    matter"): only that item is kept against the table. The seventh build marked every
    such item that holds no member."""
    quote = "Regressors were white, CSF, and white and gray matter signals."
    pf, diag = _coverage(
        TISSUE, "white, CSF, white and gray matter", quote, "-; ventricles; -; gray_matter"
    )
    assert _read(pf) == [
        ("white", None, "unrecognized"),
        ("CSF", "ventricles", "resolved"),
        ("white", None, "unrecognized"),
        ("gray matter", "gray_matter", "resolved"),
    ]
    assert diag is not None
    assert diag.member_notes == (("", "white", "model_member_differs:-!=white_matter"),)
    step = {"kind": "nuisance_regression", "tissue_regressors": pf.model_dump(mode="json")}
    record = json.loads(
        json.dumps({"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]})
    )
    (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == TISSUE]
    note = "model_member_differs:-!=white_matter"
    assert value.kept == (None, None, note, None)
    assert value.now == (
        (None, "unrecognized"),
        ("ventricles", "resolved"),
        (None, "unrecognized"),
        ("gray_matter", "resolved"),
    )
    assert sum(rr.reresolve_record(record).values()) == 0
    # The limit (C38): the scripts cannot tell the two copies apart but by today's table.
    # Under a later table that reads the bare word as the member, the copy the model declined
    # at extraction is kept with the other one, and is not read again
    # (the control: the same word, declined in a list that kept nothing, and so with no note)
    lone, no_note = _coverage(
        TISSUE, "white, CSF", "Regressors were white and CSF.", "-; ventricles"
    )
    assert no_note is None and _read(lone)[0] == ("white", None, "unrecognized")
    bare = {"kind": "nuisance_regression", "tissue_regressors": lone.model_dump(mode="json")}
    plain = json.loads(json.dumps({"preprocessing": {"steps": [bare]}, "diagnostics": []}))
    with monkeypatch.context() as later:
        aliases = SPEC[TISSUE].synonyms
        assert aliases is not None
        later.setitem(aliases, "white_matter", [*aliases["white_matter"], "white"])
        (value,) = [v for v in ta.iter_values(record, "paper_a") if v.field.dotted == TISSUE]
        assert value.kept == (note, None, note, None)
        assert sum(rr.reresolve_record(json.loads(json.dumps(record))).values()) == 0
        assert rr.reresolve_record(plain)[TISSUE] == 1  # the control is read again
    # the first "white" is read again like any term: under a later table that calls the word
    # a family term it takes that status, and the kept one stays as stored
    key = ("nuisance_regression", "tissue_regressors")
    family = dataclasses.replace(rr.TERM_SPECS[key], underspecified=["white"])
    monkeypatch.setitem(rr.TERM_SPECS, key, family)
    changes: list[Any] = []
    assert rr.reresolve_record(record, changes)[TISSUE] == 1
    stored = step = next(
        s for s in record["preprocessing"]["steps"] if s["kind"] == "nuisance_regression"
    )
    stored = step["tissue_regressors"]["extraction"]["value"]
    assert [(t["resolved"], t["resolution"]) for t in stored] == [
        (None, "underspecified"),
        ("ventricles", "resolved"),
        (None, "unrecognized"),
        ("gray_matter", "resolved"),
    ]


def test_the_audit_names_each_item_s_member_and_reads_the_nested_shape(tmp_path: Path) -> None:
    pf, diag = _coverage(TISSUE, "white matter, CSF", TISSUES, "gray_matter; white_matter")
    step = {"kind": "nuisance_regression", "tissue_regressors": pf.model_dump(mode="json")}
    record = json.loads(
        json.dumps({"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]})
    )
    assert ta.member_check(record).notes == (
        (TISSUE, "white matter", "gray_matter", "model_member_differs:gray_matter!=white_matter"),
        (TISSUE, "CSF", "white_matter", "model_member_differs:white_matter!=ventricles"),
    )
    # a list whose members do not match its items: the whole string the model wrote
    _pf, off = _coverage(TISSUE, "white matter, CSF", TISSUES, "white_matter")
    assert ta.member_check({"diagnostics": [dataclasses.asdict(off)]}).notes == (
        (TISSUE, "", "white_matter", "model_members_not_aligned:2!=1"),
    )
    # an entry that is no diagnostic is passed over
    odd = {"preprocessing": {"steps": []}, "diagnostics": ["a note", None, *record["diagnostics"]]}
    assert ta.member_check(odd) == ta.member_check(record)
    # the older shape, steps and diagnostics under extraction_json: read the same way
    nested = {"extraction_json": record}
    assert ta.member_check(nested) == ta.member_check(record)
    assert sum(rr.reresolve_record(nested).values()) == 0
    # a nested record that also carries a list at its top: the one beside the steps is read
    top = {"field": "x.y", "member_notes": [["", "w", "model_member_blocked:z"]]}
    both_lists = {"extraction_json": record, "diagnostics": [top]}
    assert ta.member_check(both_lists) == ta.member_check(record)
    # and the list at the top only where the nested one is empty
    only_top = {"extraction_json": {**record, "diagnostics": []}, "diagnostics": [top]}
    assert ta.member_check(only_top).notes == (("x.y", "w", "z", "model_member_blocked:z"),)
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "paper_a.json").write_text(json.dumps(record), encoding="utf-8")
    text = ta.render(ta.audit([tmp_path]), [tmp_path])
    assert (
        f"| {TISSUE} | white matter | gray_matter | model_member_differs:gray_matter!=white_matter | paper_a |"
        in text
    )
    assert (
        f"| {TISSUE} | CSF | white_matter | model_member_differs:white_matter!=ventricles | paper_a |"
        in text
    )
    for name in ta.MEMBER_NOTES:
        assert f"`{name}`" in text


def test_the_audit_s_note_cell_cannot_break_its_row(tmp_path: Path) -> None:
    """A note that the member is not listed shows the string the model wrote. A "|" or a line
    break in it is folded as in the other cells of the row (the review of D4's sixth build:
    the note was printed as stored, and such a string added a cell or split the row)."""
    coreg = "coregistration.method"
    pf, diag = _coverage(coreg, "FLIRT", "Coregistration used FLIRT.", "flirt | ants\nmore")
    assert diag is not None
    assert diag.failure_reason == "model_member_not_listed:flirt | ants\nmore"
    step = {"kind": "coregistration", "method": pf.model_dump(mode="json")}
    record = {"preprocessing": {"steps": [step]}, "diagnostics": [dataclasses.asdict(diag)]}
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "paper_b.json").write_text(json.dumps(record), encoding="utf-8")
    text = ta.render(ta.audit([tmp_path]), [tmp_path])
    row = (
        f"| {coreg} | FLIRT | flirt / ants more | "
        "model_member_not_listed:flirt / ants more | paper_b |"
    )
    assert row in text.splitlines()
    # and a long one is cut as the other cells are, to 110 characters
    pf, diag = _coverage(coreg, "FLIRT", "Coregistration used FLIRT.", "x" * 200)
    assert diag is not None
    record["diagnostics"] = [dataclasses.asdict(diag)]
    (tmp_path / "papers" / "paper_b.json").write_text(json.dumps(record), encoding="utf-8")
    note = ("model_member_not_listed:" + "x" * 200)[:107] + "..."
    row = f"| {coreg} | FLIRT | {'x' * 107}... | {note} | paper_b |"
    assert row in ta.render(ta.audit([tmp_path]), [tmp_path]).splitlines()


def test_a_step_stated_as_not_performed_takes_the_notes_of_its_fields_with_it() -> None:
    """A note says why a value that is kept holds no member. Where the step's performed is
    "no", its other fields are emptied, and the note went on standing beside a value the record
    did not hold (the review of D4)."""
    from conftest import stub_client

    text = (
        "No coregistration was performed. Other studies aligned images with FLIRT. "
        "Brains were extracted with BET."
    )
    performed = StepFieldResult(
        status="extracted", value="no", verbatim_quote="No coregistration was performed."
    )
    # a kept value of ANOTHER step, with a note of its own: it stays whatever happens here
    other_step = TermFieldResult(
        status="extracted",
        value="BET",
        member="ants",
        verbatim_quote="Brains were extracted with BET.",
    )
    brain_note = ("brain_extraction.method", "model_member_differs:ants!=bet")
    method = TermFieldResult(
        status="extracted",
        value="FLIRT",
        member="ants",
        verbatim_quote="Other studies aligned images with FLIRT.",
    )

    def run(**fields: Any) -> Any:
        return extract_coverage(
            ParsedPaper(text=text, source="p"),
            "m",
            client=stub_client(
                None,
                spatial=SpatialExtraction(
                    coregistration_method=method, brain_extraction_method=other_step, **fields
                ),
            ),
        )

    out = run(coregistration_performed=performed)
    assert out.fields["coregistration"]["method"].inference.reason == "step_not_performed"
    assert [d for d in out.diagnostics if d.field.startswith("coregistration.method")] == []
    assert [(d.field, d.failure_reason) for d in out.diagnostics] == [brain_note]
    assert ta.member_check(_stored(out)).notes == (
        ("brain_extraction.method", "BET", "ants", "model_member_differs:ants!=bet"),
    )
    # control: with the step performed the value is kept, and so is its note
    out = run()
    (diag,) = [d for d in out.diagnostics if d.field == "coregistration.method"]
    assert diag.failure_reason == "model_member_differs:ants!=flirt"
    # a varied field keeps the diagnostic of its first event, a dropped part, without the notes
    method = TermFieldResult(
        status="varied",
        variants=[
            TermVariantResult(
                value="FLIRT",
                member="flirt",
                verbatim_quote=method.verbatim_quote,
                applies_to="all",
            ),
            TermVariantResult(
                value="FLIRT",
                member="ants",
                verbatim_quote=method.verbatim_quote,
                applies_to="Other studies",
            ),
        ],
    )
    out = run()
    (diag,) = [d for d in out.diagnostics if d.field.startswith("coregistration.method")]
    assert diag.failure_reason == "varied_variant_applies_to_all"
    assert diag.member_notes == (("Other studies", "FLIRT", "model_member_differs:ants!=flirt"),)
    out = run(coregistration_performed=performed)
    (diag,) = [d for d in out.diagnostics if d.field.startswith("coregistration.method")]
    assert (diag.failure_reason, diag.member_notes) == ("varied_variant_applies_to_all", ())


def test_a_kept_part_s_note_does_not_take_the_place_of_a_dropped_part_s_event() -> None:
    """The one diagnostic of a varied field is its first part that was dropped or left
    unverified, as before D4; the notes of kept parts hang on it. In the third build a kept
    part's note came first and took the diagnostic, and the dropped part's reason, value and
    quote were recorded nowhere."""
    task = "For the task data FD above 0.5 mm was used."
    s = SPEC[CRITERION]

    def varied(*variants: TermVariantResult) -> Any:
        fe = TermFieldResult(status="varied", variants=list(variants))
        return _process_field(
            s.field_id,
            CRITERION,
            fe,
            s.literal_type,
            s.t,
            task,
            None,
            use_synonym_table=False,
            value_kind=s.value_kind,
            synonyms=(s.synonyms, s.underspecified),
        )[1]

    kept = TermVariantResult(
        value="FD above 0.5 mm", member="dvars", verbatim_quote=task, applies_to="task data"
    )
    lost = TermVariantResult(
        value="DVARS above 30",
        member="dvars",
        verbatim_quote="A sentence that is not in the text.",
        applies_to="rest data",
    )
    note = ("task data", "FD above 0.5 mm", "model_member_differs:dvars!=fd_power")
    diag = varied(kept, lost)
    assert (diag.field, diag.raw_value, diag.raw_member) == (
        f"{CRITERION}[rest data]",
        "DVARS above 30",
        "dvars",
    )
    assert diag.failure_reason == "extraction_quote_unresolved:quote_not_found"
    assert diag.member_notes == (note,)
    # with no such event the diagnostic is the first noted part's own
    diag = varied(kept)
    assert (diag.field, diag.failure_reason, diag.raw_value, diag.raw_member) == (
        f"{CRITERION}[task data]",
        note[2],
        "FD above 0.5 mm",
        "dvars",
    )
    assert diag.member_notes == (note,)
    # two kept parts, each with a note: the first one's, with the notes of both
    rest = "For the rest data DVARS above 30 was used."
    fe = TermFieldResult(
        status="varied",
        variants=[
            kept,
            TermVariantResult(
                value="DVARS above 30",
                member="fd_power",
                verbatim_quote=rest,
                applies_to="rest data",
            ),
        ],
    )
    diag = _process_field(
        s.field_id,
        CRITERION,
        fe,
        s.literal_type,
        s.t,
        f"{task} {rest}",
        None,
        use_synonym_table=False,
        value_kind=s.value_kind,
        synonyms=(s.synonyms, s.underspecified),
    )[1]
    assert (diag.field, diag.failure_reason, diag.raw_member) == (
        f"{CRITERION}[task data]",
        note[2],
        "dvars",
    )
    assert diag.member_notes == (
        note,
        ("rest data", "DVARS above 30", "model_member_differs:fd_power!=dvars"),
    )


def test_a_dropped_part_s_diagnostic_keeps_what_the_part_wrote_in_member() -> None:
    task = "For the task data FD above 0.5 mm was used."
    s = SPEC[CRITERION]
    for member, wrote in (("dvars", "dvars"), (None, "")):
        fe = TermFieldResult(
            status="varied",
            variants=[
                TermVariantResult(
                    value="FD above 0.5 mm", member=member, verbatim_quote=task, applies_to="all"
                )
            ],
        )
        _pf, diag, _ = _process_field(
            s.field_id,
            CRITERION,
            fe,
            s.literal_type,
            s.t,
            task,
            None,
            use_synonym_table=False,
            value_kind=s.value_kind,
            synonyms=(s.synonyms, s.underspecified),
        )
        assert diag is not None
        assert (diag.field, diag.failure_reason, diag.raw_member) == (
            f"{CRITERION}[all]",
            "varied_variant_applies_to_all",
            wrote,
        )

    # every event that is a part's own keeps what THAT part wrote: a repeated part, a part
    # with no value, a part whose words are not in the text, the compared-models entry
    def first_event(*variants: TermVariantResult) -> ExtractionDiagnostic:
        fe = TermFieldResult(status="varied", variants=list(variants))
        _pf, diag, _ = _process_field(
            s.field_id,
            CRITERION,
            fe,
            s.literal_type,
            s.t,
            task,
            None,
            use_synonym_table=False,
            value_kind=s.value_kind,
            synonyms=(s.synonyms, s.underspecified),
        )
        assert diag is not None
        return diag

    def part(applies_to: str, member: str | None, value: str | None = "FD above 0.5 mm") -> Any:
        return TermVariantResult(
            value=value, member=member, verbatim_quote=task, applies_to=applies_to
        )

    repeated = first_event(part("task data", "fd_power"), part("task data", "dvars"))
    assert (repeated.failure_reason, repeated.raw_member) == ("varied_applies_to_repeated", "dvars")
    valueless = first_event(part("task data", "dvars", value=None))
    assert (valueless.failure_reason, valueless.raw_member) == (
        "varied_variant_without_value",
        "dvars",
    )
    unverified = first_event(part("pilot cohort", "fd_power"))
    assert (unverified.failure_reason, unverified.raw_member) == (
        "applies_to_unverified",
        "fd_power",
    )
    beside = first_event(
        part("task data", "fd_power"), part("varied across compared models", "dvars")
    )
    assert (beside.failure_reason, beside.raw_member) == (
        "varied_compared_entry_beside_described_variants",
        "dvars",
    )
    # the compared-models entry standing alone, its sentence not in the text
    alone = first_event(
        TermVariantResult(
            value=None,
            member="dvars",
            verbatim_quote="A sentence that is not in the text.",
            applies_to="varied across compared models",
        )
    )
    assert (alone.field, alone.failure_reason, alone.raw_member) == (
        f"{CRITERION}[varied across compared models]",
        "varied_variant_without_value",
        "dvars",
    )
    # and not what the field's own slot holds, which a varied answer leaves empty or not
    fe = TermFieldResult(status="varied", variants=[part("all", None)])
    object.__setattr__(fe, "member", "bold_pct")
    _pf, diag, _ = _process_field(
        s.field_id,
        CRITERION,
        fe,
        s.literal_type,
        s.t,
        task,
        None,
        use_synonym_table=False,
        value_kind=s.value_kind,
        synonyms=(s.synonyms, s.underspecified),
    )
    assert diag is not None and diag.raw_member == ""


def _missing_pf(reason: str) -> dict[str, Any]:
    return {
        "field_id": "x",
        "extraction": {
            "status": "MISSING_FROM_PAPER",
            "searched_terms": [],
            "sections_searched": [],
        },
        "inference": {"status": "LEFT_MISSING", "reason": reason},
    }


def _quote_failed(
    dotted: str, value: str, quote: str, member: str | None, text: str, reason: str
) -> dict[str, Any]:
    kind, field_id = dotted.split(".")
    diagnostic: dict[str, Any] = {
        "field": dotted,
        "failure_reason": reason,
        "raw_value": value,
        "raw_quote": quote,
    }
    if member is not None:
        diagnostic["raw_member"] = member
    return {
        "methods": {"start_offset": 0, "end_offset": len(text)},
        "preprocessing": {"steps": [{"kind": kind, field_id: _missing_pf(reason)}]},
        "diagnostics": [diagnostic],
    }


def _rechecked(record: dict[str, Any], text: str) -> tuple[dict[str, Any], dict[str, Any], Any]:
    new, summary = recheck_record(record, text)
    step = new["preprocessing"]["steps"][0]
    (pf,) = [v for k, v in step.items() if k != "kind"]
    return new, summary, pf["extraction"]


def test_a_recheck_reads_an_answer_of_d4_with_its_extra_quotes() -> None:
    """A value may give up to three quotes, and under D4 every term that has a member must stand
    in one of them. The diagnostic keeps the extra quotes (``raw_more_quotes``). The re-check
    rebuilt the answer without them, and refused a value that the extraction keeps (the review
    of D4's eleventh build). An answer with no member slot is rebuilt without them, as before
    D4."""
    unresolved = "extraction_quote_unresolved:quote_not_found"
    main = "Nuisance regression was performed"
    extra = "Regressors were white matter and CSF signals"
    text = f"Methods: {main}. {extra}. End."
    members = "white_matter; ventricles"
    record = _quote_failed(TISSUE, "white matter, CSF", main, members, text, unresolved)
    # control: with the first quote alone the terms stand in no quote
    _new, summary, ext = _rechecked(json.loads(json.dumps(record)), text)
    assert summary["unchanged"] == [TISSUE] and ext["status"] == "MISSING_FROM_PAPER"
    record["diagnostics"][0]["raw_more_quotes"] = [extra]
    _new, summary, ext = _rechecked(json.loads(json.dumps(record)), text)
    assert summary["now_extracted"] == [TISSUE]
    assert [(term["verbatim"], term["resolved"]) for term in ext["value"]] == [
        ("white matter", "white_matter"),
        ("CSF", "ventricles"),
    ]
    assert len(ext["spans"]) == 2
    # the third quote as well: one term in the second, the other in the third
    second, third = "Regressors were white matter signals", "CSF signals were regressed too"
    spread = f"Methods: {main}. {second}. {third}. End."
    three = _quote_failed(TISSUE, "white matter, CSF", main, members, spread, unresolved)
    three["diagnostics"][0]["raw_more_quotes"] = [second, third]
    _new, summary, ext = _rechecked(three, spread)
    assert summary["now_extracted"] == [TISSUE]
    assert [span["text"] for span in ext["spans"]] == [main, second, third]  # in the answer's order
    # a slot the model left empty is a slot: the answer is read with its extra quotes
    record["diagnostics"][0]["raw_member"] = ""
    _new, summary, ext = _rechecked(json.loads(json.dumps(record)), text)
    assert summary["now_extracted"] == [TISSUE] and len(ext["spans"]) == 2
    # an answer with no member slot is rebuilt from its first quote alone, as before D4: a
    # value that is not tool-shaped is not checked there, and one span is kept
    del record["diagnostics"][0]["raw_member"]
    _new, summary, ext = _rechecked(record, text)
    assert summary["now_extracted"] == [TISSUE] and len(ext["spans"]) == 1


def test_a_recheck_reads_an_answer_of_d4_with_its_member() -> None:
    """A stored diagnostic that has ``raw_member`` came from an answer with the member slot. The
    re-check reads it under the same contract, with the member the model wrote."""
    unsupported = "value_unsupported_by_quote"
    unresolved = "extraction_quote_unresolved:quote_not_found"
    # a category whose term is not in the quote: refused under D4, restored without the slot
    order = "temporal_filtering.relative_to_regression"
    quote = "the band-pass filter and the nuisance regression were both applied"
    text = f"Methods: {quote}. End."
    _new, summary, ext = _rechecked(
        _quote_failed(order, "before", quote, "before", text, unsupported), text
    )
    assert summary["unchanged"] == [order] and ext["status"] == "MISSING_FROM_PAPER"
    _new, summary, ext = _rechecked(
        _quote_failed(order, "before", quote, None, text, unsupported), text
    )
    assert summary["now_extracted"] == [order] and ext["value"]["resolved"] == "before"
    # a slot the model left empty is a slot all the same: refused under D4 as with a member
    _new, summary, ext = _rechecked(
        _quote_failed(order, "before", quote, "", text, unsupported), text
    )
    assert summary["unchanged"] == [order] and ext["status"] == "MISSING_FROM_PAPER"
    # the batch stores every key of a diagnostic: an answer with no slot holds ``raw_member``
    # as null, and is read as before D4
    stored = _quote_failed(order, "before", quote, None, text, unsupported)
    stored["diagnostics"][0]["raw_member"] = None
    _new, summary, ext = _rechecked(stored, text)
    assert summary["now_extracted"] == [order] and ext["value"]["resolved"] == "before"
    # a diagnostic that holds no raw value is not re-checked. One whose raw value is empty is
    # re-checked, and is refused here as the same answer is above with its value
    for raw, rechecked in ((None, []), ("", [order])):
        bare = _quote_failed(order, "before", quote, "before", text, unsupported)
        bare["diagnostics"][0]["raw_value"] = raw
        _new, summary, ext = _rechecked(bare, text)
        assert summary["rechecked"] == rechecked and summary["now_extracted"] == []
        assert ext["status"] == "MISSING_FROM_PAPER"
    # the model's member for words the table does not read
    words = "between 0.01 and 0.1 Hz"
    quote = f"data were filtered {words}"
    text = f"Methods: {quote}. End."
    new, summary, ext = _rechecked(
        _quote_failed(PASS_TYPE, words, quote, "band_pass", text, unresolved), text
    )
    assert summary["now_extracted"] == [PASS_TYPE] and new["diagnostics"] == []
    assert (ext["value"]["resolved"], ext["value"]["resolution"]) == ("band_pass", "model_mapped")
    _new, _summary, ext = _rechecked(
        _quote_failed(PASS_TYPE, words, quote, None, text, unresolved), text
    )
    assert (ext["value"]["resolved"], ext["value"]["resolution"]) == (None, "unrecognized")
    _new, _summary, ext = _rechecked(
        _quote_failed(PASS_TYPE, words, quote, "", text, unresolved), text
    )
    assert (ext["value"]["resolved"], ext["value"]["resolution"]) == (None, "unrecognized")


def test_a_recheck_reads_the_intensity_convention_with_the_record_s_intensity_value() -> None:
    """The alias table ties members of the intensity convention to the intensity value, and a
    re-check reads the convention with the value the record holds: beside 100 the table reads
    "grand mean scaling" as the model's member, and with no number on the record it reads no
    member. That number also decides whether the model's member passes the gate: for words
    the table does not read ("proportional scaling") the member stands beside 100, and is
    refused with no number on the record."""
    unresolved = "extraction_quote_unresolved:quote_not_found"
    gated = ["model_member_gated:spm_grand_mean_100"]
    outcomes = {
        ("grand mean scaling", 100.0): ("spm_grand_mean_100", "resolved", []),
        ("grand mean scaling", None): (None, "unrecognized", gated),
        ("proportional scaling", 100.0): ("spm_grand_mean_100", "model_mapped", []),
        ("proportional scaling", None): (None, "unrecognized", gated),
    }
    for (words, number), (member, resolution, notes) in outcomes.items():
        quote = f"each run underwent {words}"
        text = f"Methods: {quote}. End."
        record = _quote_failed(CONVENTION, words, quote, "spm_grand_mean_100", text, unresolved)
        if number is not None:
            record["preprocessing"]["steps"][0]["value"] = {
                "extraction": {"status": "EXTRACTED", "value": number, "spans": []}
            }
        new, summary = recheck_record(record, text)
        value = new["preprocessing"]["steps"][0]["convention"]["extraction"]["value"]
        assert summary["now_extracted"] == [CONVENTION]
        assert (value["resolved"], value["resolution"]) == (member, resolution), (words, number)
        assert [d["failure_reason"] for d in new["diagnostics"]] == notes, (words, number)


def test_a_recheck_reads_an_answer_of_d4_with_the_model_s_intensity_value() -> None:
    """The extraction reads the intensity convention with the model's intensity value. Where both
    fields were refused for their quote, the record holds no intensity value when the
    convention's turn comes, and the value's diagnostic holds the model's. An answer that had
    the member slot is re-read with that number, whichever diagnostic comes first, and comes
    back as the extraction gives it. An answer with no slot is read with the record's value
    alone: with the convention first it comes back with no member."""
    unresolved = "extraction_quote_unresolved:quote_not_found"
    words, quote = "grand mean scaling", "each run underwent grand mean scaling"
    number = "the mean was set to 10000"
    text = f"Methods: {quote}; {number}. End."
    differs = "model_member_differs:other!=fsl_grand_mean_10000"
    of_value = "intensity_normalization.value"
    outcomes = {
        "other": (None, "unrecognized", [differs]),
        "fsl_grand_mean_10000": ("fsl_grand_mean_10000", "resolved", []),
    }
    for model, (member, resolution, notes) in outcomes.items():
        answer, diag = _shared(CONVENTION, words, quote, model, 10000.0)  # the extraction
        assert _read(answer) == [(words, member, resolution)]
        assert ([diag.failure_reason] if diag else []) == notes
        for value_first in (False, True):
            record = _quote_failed(CONVENTION, words, quote, model, text, unresolved)
            value = _quote_failed(of_value, "10000", number, None, text, unresolved)
            step = record["preprocessing"]["steps"][0]
            step["value"] = value["preprocessing"]["steps"][0]["value"]
            pair = [record["diagnostics"][0], value["diagnostics"][0]]
            record["diagnostics"] = pair[::-1] if value_first else pair
            new, _summary = recheck_record(record, text)
            step = new["preprocessing"]["steps"][0]
            term = step["convention"]["extraction"]["value"]
            assert (term["resolved"], term["resolution"]) == (member, resolution), model
            assert step["value"]["extraction"]["value"] == 10000.0
            assert [d["failure_reason"] for d in new["diagnostics"]] == notes, model
    # an answer with no slot, the convention first: read with no number, as before D4
    record = _quote_failed(CONVENTION, words, quote, None, text, unresolved)
    value = _quote_failed(of_value, "10000", number, None, text, unresolved)
    record["preprocessing"]["steps"][0]["value"] = value["preprocessing"]["steps"][0]["value"]
    record["diagnostics"] += value["diagnostics"]
    new, _summary = recheck_record(record, text)
    step = new["preprocessing"]["steps"][0]
    term = step["convention"]["extraction"]["value"]
    assert (term["resolved"], term["resolution"]) == (None, "unrecognized")
    assert step["value"]["extraction"]["value"] == 10000.0 and new["diagnostics"] == []
    # the value's diagnostic is read as the extraction reads the model's value: one that is no
    # number gives none, and the answer comes back as the extraction gives it with no number
    answer, diag = _shared(CONVENTION, words, quote, "other", None)
    assert _read(answer) == [(words, "other", "model_mapped")] and diag is None
    record = _quote_failed(CONVENTION, words, quote, "other", text, unresolved)
    value = _quote_failed(of_value, "10,000", number, None, text, "value_not_numeric")
    record["preprocessing"]["steps"][0]["value"] = value["preprocessing"]["steps"][0]["value"]
    record["diagnostics"] += value["diagnostics"]
    new, _summary = recheck_record(record, text)
    term = new["preprocessing"]["steps"][0]["convention"]["extraction"]["value"]
    assert (term["resolved"], term["resolution"]) == ("other", "model_mapped")
    # a record that holds an intensity value is read with it, also where a diagnostic of that
    # field keeps another number
    record = _quote_failed(CONVENTION, words, quote, "fsl_grand_mean_10000", text, unresolved)
    value = _quote_failed(of_value, "10000", number, None, text, unresolved)
    record["preprocessing"]["steps"][0]["value"] = {
        "extraction": {"status": "EXTRACTED", "value": 100.0, "spans": []}
    }
    record["diagnostics"] += value["diagnostics"]
    new, _summary = recheck_record(record, text)
    term = new["preprocessing"]["steps"][0]["convention"]["extraction"]["value"]
    assert (term["resolved"], term["resolution"]) == (None, "unrecognized")
    notes = [d["failure_reason"] for d in new["diagnostics"]]
    assert "model_member_differs:fsl_grand_mean_10000!=spm_grand_mean_100" in notes


def test_a_recheck_keeps_the_note_of_the_value_it_gives_back() -> None:
    """The first build dropped it with the old diagnostic: the record then held a value with no
    member and nothing that said why, and the scripts read its words again."""
    words = "framewise displacement above 0.5 mm"
    text = f"Methods: {FD} End."
    record = _quote_failed(
        CRITERION, words, FD, "dvars", text, "extraction_quote_unresolved:quote_not_found"
    )
    new, summary, ext = _rechecked(record, text)
    assert summary["now_extracted"] == [CRITERION]
    assert [(t["verbatim"], t["resolved"]) for t in ext["value"]] == [(words, None)]
    note = "model_member_differs:dvars!=fd_power"
    (diagnostic,) = new["diagnostics"]
    assert (diagnostic["field"], diagnostic["failure_reason"], diagnostic["raw_member"]) == (
        CRITERION,
        note,
        "dvars",
    )
    assert diagnostic["member_notes"] == [["", words, note]]
    assert ta.member_check(new).kept == {(CRITERION, "", words): note}
    assert sum(rr.reresolve_record(new).values()) == 0


def test_the_notes_reach_the_checking_pass_through_the_whole_extraction() -> None:
    from conftest import FULL_TEXT, _canned_payload, stub_client
    from extractor_mvp.extractor import extract

    answer = TermFieldResult(
        status="extracted",
        value="framewise displacement above 0.5 mm",
        member="dvars",
        verbatim_quote=FD,
    )
    inner = stub_client(
        _canned_payload(), temporal=TemporalVolumeExtraction(scrub_criterion=answer)
    )
    seen: list[str] = []

    def create(**kw: Any) -> Any:
        if kw.get("response_model") is VerifierExtraction:
            seen.append(kw["messages"][0]["content"])
        return inner.chat.completions.create(**kw)

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    checked: list[Any] = []
    extract(
        ParsedPaper(text=f"{FULL_TEXT} {FD}", source="p"), "m", client=client, verifier_out=checked
    )
    (prompt,) = seen
    (line,) = [ln for ln in prompt.splitlines() if ln.startswith(CRITERION + " | ")]
    assert line.endswith(
        "| reason: 'framewise displacement above 0.5 mm': the drafter read it as dvars; the "
        "alias table reads it as fd_power"
    )


def test_the_descriptions_sent_with_the_request_schema() -> None:
    """A class docstring is sent to the model: the tool's description for the call's own class,
    a description in the schema for a nested one."""
    assert PreprocessingExtraction.__doc__ == (
        "The preprocessing fields of one methods text, one answer per field."
    )
    defs = TemporalVolumeExtraction.model_json_schema()["$defs"]
    for name in ("TermFieldResult", "TermVariantResult"):
        description = " ".join(defs[name]["description"].split())
        assert "written exactly as listed" in description, name
        assert (
            "A list field gives one member per item of value, in the same order, separated by "
            "semicolons." in description
        ), name


# --- the prompts name the vocabulary as it is ------------------------------------------------------


def _line(prompt: str, attr: str, attrs: list[str]) -> str:
    """One field line: from ``attr:`` to the next field line or blank line."""
    start = re.search(rf"(?<![A-Za-z0-9_]){re.escape(attr)}: ", prompt)
    assert start is not None, attr
    rest = prompt[start.end() :]
    ends = [len(rest)]
    for other in attrs:
        if other != attr:
            nxt = re.search(rf"(?<![A-Za-z0-9_]){re.escape(other)}: ", rest)
            if nxt:
                ends.append(nxt.start())
    blank = re.search(r"\n\s*\n|\n## ", rest)
    if blank:
        ends.append(blank.start())
    return rest[: min(ends)]


def _members_named(line: str) -> list[str]:
    """The members a line lists after "members:": glosses in brackets dropped, up to the end of
    the list (a full stop, a semicolon or a dash)."""
    listed = re.split(r"[Mm]embers: ", line, maxsplit=1)
    assert len(listed) == 2, line
    body = listed[1]
    while re.search(r"\([^()]*\)", body):
        body = re.sub(r"\([^()]*\)", "", body)
    body = re.split(r"\.(?:\s|$)|;| -- ", body, maxsplit=1)[0]
    names = [" ".join(part.split()) for part in body.split(",")]
    assert all(re.fullmatch(r"[A-Za-z0-9_]+", n) for n in names), (line, names)
    return names


def test_every_field_line_names_exactly_the_members_of_its_field() -> None:
    """Under C7 the model writes a member exactly as its line lists it. Before D4 eight lines
    differed from the vocabulary (12param, global_signal, flirt_bbr, fieldmap_less and
    study_specific were not offered; "bbr" was offered and is no member)."""
    for prompt, specs in (
        (TEMPORAL_VOLUME_PROMPT, cf.CALL_T_SPECS),
        (SPATIAL_PROMPT, cf.CALL_S_SPECS),
    ):
        attrs = [s.attr for s in specs] + ["step_order", "step_order_parts", "software_mentions"]
        for s in specs:
            line = _line(prompt, s.attr, attrs)
            if s.value_kind in ("term", "term_list"):
                offered = set(typing.get_args(s.literal_type)) - set(cf.NOT_OFFERED.get(s.attr, ()))
                assert sorted(_members_named(line)) == sorted(offered), s.attr
                assert ("a list" in line) is (s.value_kind == "term_list"), s.attr
            else:
                assert "members:" not in line, s.attr
    shared = [attr for attr, *_ in _FIELD_SPECS]
    for attr, _field_id, _dotted, literal, _t in _FIELD_SPECS:
        line = _line(EXTRACTION_PROMPT, attr, shared)
        if literal is None:
            assert "Members:" not in line, attr
        else:
            assert sorted(_members_named(line)) == sorted(typing.get_args(literal)), attr


def test_the_prompts_state_the_contract_and_keep_their_placeholders() -> None:
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT):
        assert 'Fields with members (a field line that says "members:")' in prompt
        assert 'or "-" when they mean\n  none of the listed members' in prompt
        assert "A member needs words in the quote." in prompt
        assert 'the field is "missing" (or "deferred", by the rules above)' in " ".join(
            prompt.split()
        )
        assert re.findall(r"\{[^}]*\}", prompt) == ["{text}"]
        assert "canonical" not in prompt.lower() and "verbatim otherwise" not in prompt
        flat = " ".join(prompt.split())
        assert (
            "the whole phrase that names or describes it, with every word that bears on which "
            "member it is (a count, a qualifier, a negation)" in flat
        )
        assert (
            'A tool or method the list does not name: where "other" is listed, value = the '
            'paper\'s words for it and member = other; where "other" is not listed, member = '
            '"-".' in flat
        )
        assert (
            "A list field: value = the items, each in the paper's words copied from your quote, "
            "separated by semicolons; member = one member per item, in the same order" in flat
        )
    assert "Five fields below have a list of members" in EXTRACTION_PROMPT
    flat = " ".join(EXTRACTION_PROMPT.split())
    assert "the whole phrase that names or describes it, with every word that bears on" in flat
    assert (
        '"other" is the member for a space, tool, surface, convention or method the paper names '
        "that is not among the members listed" in flat
    )
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT, EXTRACTION_PROMPT):
        assert "shortest" not in prompt
    assert re.findall(r"\{[^}]*\}", EXTRACTION_PROMPT) == ["{text}"]
    assert "canonical" not in EXTRACTION_PROMPT.lower()
    assert sorted(set(re.findall(r"\{[^}]*\}", VERIFIER_PROMPT))) == ["{draft}", "{rows}", "{text}"]
    assert "reason: <why it is a gap, or a note on the value>" in VERIFIER_PROMPT
    assert (
        "a value in quotation marks alone is the paper's words, recorded with no member (the "
        "reason slot may say how the drafter read them)." in " ".join(VERIFIER_PROMPT.split())
    )
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT, EXTRACTION_PROMPT, VERIFIER_PROMPT):
        assert "CRITICAL" not in prompt and "2026" not in prompt  # B10


def test_the_rules_every_prompt_shares() -> None:
    step = 'A sentence that names a step as done, without any detail ("the data were denoised"'
    # B13 and B3 in the rulings' own words
    supplement = (
        "When the main text and a supplement's automatically generated pipeline description "
        "disagree about a step, report what the main text states, and quote the main text."
    )
    two_datasets = (
        "- A paper that preprocesses two or more datasets differently gives each dataset its own "
        "value for every field where they differ, even when one dataset's preprocessing is cited "
        "rather than stated. - A step stated as not performed"
    )
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT, EXTRACTION_PROMPT, VERIFIER_PROMPT):
        assert supplement in " ".join(prompt.split())  # B13
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT, EXTRACTION_PROMPT):
        assert two_datasets in " ".join(prompt.split())  # B3: the sentence and no more
    # B7 stands where its ruling places it: the shared rules of calls T and S, in their wording
    # (`<step>_performed`), and the checking pass. Not the shared call, which has no performed
    # field and keeps a generic term for its own fields in the paper's words.
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT):
        assert prompt.count(step) == 1
    assert VERIFIER_PROMPT.count(step) == 1 and step not in EXTRACTION_PROMPT
    datasets = "data types, datasets, cohorts or samples,\nscanners or sites"
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT, EXTRACTION_PROMPT):
        assert datasets in prompt  # B3
        assert "A paper that preprocesses two or more datasets differently" in prompt
    assert "a data type, a dataset, cohort or sample, a\nscanner or site" in VERIFIER_PROMPT
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT):
        assert "A pipeline's defaults: when the text says" in prompt  # B8
    assert "A pipeline's defaults" not in EXTRACTION_PROMPT


def _reworded(sentence: str, *changes: tuple[str, str]) -> str:
    """A ruling's sentence with the listed changes, each of which must find its words once."""
    for old, new in changes:
        assert sentence.count(old) == 1, old
        sentence = sentence.replace(old, new)
    return sentence


def test_b7_and_b8_are_the_rulings_sentences_in_the_prompts_words_for_the_statuses() -> None:
    """B7's and B8's sentences as the design note rules them, and every change the prompts make
    to them: double quotation marks, the prompts' words for a status, the three fields of a
    deferral, a label, a placeholder where the ruling's example names a toolbox, and the two
    clauses the ruling of 2026-11-28 on C41 adds to B7. Nothing else differs (the review of
    D4's seventh build: two connectives did)."""
    b7 = (
        "A sentence that names a step as done, without any detail ('the data were denoised', "
        "'images were coregistered'), states that the step was performed: `<step>_performed` "
        "= yes with that sentence; its parameters are missing."
    )
    b8 = (
        "When the text says preprocessing used a pipeline's default steps or settings ('the "
        "default preprocessing pipeline of CONN'), every parameter the text does not state is "
        'deferred to that pipeline (`target_kind="pipeline"`), and `<step>_performed` is yes '
        "for the steps the text names."
    )
    quotes = (
        "('the data were denoised', 'images were coregistered')",
        '("the data were denoised", "images were coregistered")',
    )
    named = ("was performed:", "was performed, for the step the sentence names:")
    unless = ", unless the sentence attributes the step to a citation or a pipeline."
    b7_calls = _reworded(
        b7,
        quotes,
        named,
        ("= yes with", 'is "yes" with'),
        ("are missing.", 'are "missing"' + unless),
    )
    b7_checking = _reworded(
        b7,
        quotes,
        named,
        ("`<step>_performed` = yes with", 'the step\'s performed is "yes" with'),
        ("are missing.", "are missing" + unless),
    )
    b8_calls = _reworded(
        b8,
        ("When the text says", "A pipeline's defaults: when the text says"),
        (
            "('the default preprocessing pipeline of CONN')",
            '("the default preprocessing pipeline of <toolbox>")',
        ),
        ("is deferred to", 'is "deferred" to'),
        (
            '(`target_kind="pipeline"`)',
            "(deferral_sentence = that sentence; ref_string = the pipeline's name as written; "
            'target_kind = "pipeline")',
        ),
        ("is yes for", 'is "yes" for'),
    )
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT):
        flat = " ".join(prompt.split())
        assert flat.count(b7_calls) == 1
        assert flat.count(b8_calls) == 1
    checking = " ".join(VERIFIER_PROMPT.replace("\n  ", "\n").split())
    assert checking.count("- " + b7_checking) == 1
    assert "pipeline's default" not in VERIFIER_PROMPT  # B8 is ruled for calls T and S


def test_the_prompts_carry_the_sentences_ruled_on_2026_11_28() -> None:
    """C37: calls T and S say that "-" is also for a term that does not say which member, in
    the shared call's words. C36: the warp of a registration in several stages is the class of
    its last stage. C41: the per-acquisition prefix holds over the rule on datasets that are
    preprocessed differently."""
    which = (
        '"-" is also for a term that does not say which one (a generic term, a family name '
        "without its variant)."
    )
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT):
        assert " ".join(prompt.split()).count(which) == 1
    assert which.removeprefix('"-" is also ') in " ".join(EXTRACTION_PROMPT.split())
    stages = "For a registration in several stages, the member is the class of the last stage."
    assert " ".join(SPATIAL_PROMPT.split()).count(stages) == 1
    prefix = PER_ACQUISITION_EXTRACTION_PROMPT[: -len(EXTRACTION_PROMPT)]
    assert "return only what applies to THIS acquisition" in " ".join(prefix.split())


def test_the_scripts_read_the_fifth_member_field_of_the_shared_call(tmp_path: Path) -> None:
    """temporal_standardization.method has members and no alias table (C43, ruled 2026-11-28).
    The two scripts read it by its member tokens: the audit lists a member that is the model's
    reading with that flag, and reresolve_terms.py leaves the record as stored."""
    dotted = "temporal_standardization.method"
    field = ta.vocabulary()[("temporal_standardization", "method")]
    assert field.shared and field.synonyms == {}
    assert ta.resolve(field, ["voxel_temporal_zscore"]) == [("voxel_temporal_zscore", "resolved")]
    assert ta.resolve(field, ["z-scored"]) == [(None, "unrecognized")]
    pf, diag = _shared(
        dotted, "z-scored", "The time series were z-scored.", "voxel_temporal_zscore"
    )
    assert _read(pf) == [("z-scored", "voxel_temporal_zscore", "model_mapped")] and diag is None
    step = {"kind": "temporal_standardization", "method": pf.model_dump(mode="json")}
    record = json.loads(json.dumps({"preprocessing": {"steps": [step]}, "diagnostics": []}))
    assert sum(rr.reresolve_record(json.loads(json.dumps(record))).values()) == 0
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "paper_a.json").write_text(json.dumps(record), encoding="utf-8")
    text = ta.render(ta.audit([tmp_path]), [tmp_path])
    assert "| z-scored | voxel_temporal_zscore | 1 | the model's member |" in text.splitlines()


def test_the_supplement_rule_names_the_line_the_batch_writes() -> None:
    """B13's rule tells the model where the supplement begins: after a line that begins with
    the words the rule quotes. The batch writes that line (`batch.supplement_marker`), and the
    quoted words are its beginning. The two sentences after the ruling's own are written for
    D4, and every prompt that carries the rule carries them."""
    rules = " ".join(PREPROCESSING_RULES.split())
    named = re.search(r'The supplement is the text after a line that begins "([^"]+)"\.', rules)
    assert named is not None
    line = supplement_marker("paper_supp.pdf")
    assert line.startswith("\n\n" + named.group(1) + ",") and line.endswith("]\n")
    after_the_ruling = (
        f'quote the main text. The supplement is the text after a line that begins "{named[1]}". '
        "Detail that only the supplement states is reported as usual."
    )
    for prompt in (TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT, EXTRACTION_PROMPT, VERIFIER_PROMPT):
        assert " ".join(prompt.split()).count(after_the_ruling) == 1


def test_the_lines_the_rulings_name() -> None:
    t, s = TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT
    assert "none (only when the text says no motion regressors were\n  used)" in t  # C9
    assert "none (only when the text says no\n  physiological regressors were used)" in t
    assert "none (only when the text says no detrending was\n  done)" in t
    flat_t = " ".join(t.split())
    assert (
        "scrub_threshold: the threshold numbers the text states for the criteria, in the order "
        'the text gives them, separated by semicolons ("0.5" for "FD > 0.5 mm"; "0.5; 5" for '
        '"FD > 0.5 mm or DVARS > 5%"). Numbers only; the quote carries the units. A criterion the '
        "text gives no number for adds none." in flat_t
    )
    assert "a kernel size alone does not state the approach -> missing" in s  # C10
    # the line of the pass type keeps the two example wordings it had before D4
    assert (
        "filter_pass_type: the band's shape. members: high_pass, low_pass, band_pass "
        '("high-pass", "bandpass", ...).' in flat_t
    )
    count = (
        'A stated count other than 6 or 12 ("9 degrees of freedom") is returned in the paper\'s '
        'words, with member "-".'
    )
    s_attrs = [x.attr for x in cf.CALL_S_SPECS] + ["software_mentions"]
    for attr in ("coregistration_transform", "normalization_warp"):  # B9, and B2's "worded like"
        line = " ".join(_line(s, attr, s_attrs).split())
        assert count in line, attr
        assert "rigid (6 degrees of freedom), affine (12 degrees of freedom), nonlinear." in line
    assert (
        "the\ntemplate the data were registered to, not a coordinate system the results are reported\nin"
        in EXTRACTION_PROMPT
    )
    assert (
        "normalization_method: the TOOL that performed the registration to the template." in s
    )  # B2
    assert "normalization_warp: the class of the transform to the template." in s
    flat = " ".join(s.split())
    # the row's other two fields are the shared call's, which the hop does not make
    assert "its target space and resolution are not asked in this call" in flat
    assert "asked elsewhere" not in s
    assert (
        "answer these two fields from what the text states about the registration to the "
        'template. A field the text does not state is "missing", or "deferred" where the text '
        "attributes it to a citation or a named pipeline without stating it." in flat
    )
    # B4: every line that asks for a step's tool says that a pipeline is not one
    # with the ruling's exception: "unless the text says the step ran in it"
    not_a_tool = (
        "A pipeline or package named for the whole analysis is NOT this field, unless the text "
        "says this step ran in it."
    )
    tools = {
        t: ("stc_method", "despike_method", "scrub_method", "ica_method", "nuisance_method"),
        s: (
            "brain_extraction_method",
            "segmentation_method",
            "coregistration_method",
            "normalization_method",
            "distortion_tool",
            "intensity_correction_method",
            "smoothing_method",
        ),
    }
    for prompt, specs in ((t, cf.CALL_T_SPECS), (s, cf.CALL_S_SPECS)):
        attrs = [x.attr for x in specs] + ["step_order", "step_order_parts", "software_mentions"]
        said = [
            x.attr for x in specs if not_a_tool in " ".join(_line(prompt, x.attr, attrs).split())
        ]
        assert tuple(said) == tools[prompt]
    # the shared call has one field that asks for a tool
    shared = [attr for attr, *_ in _FIELD_SPECS]
    assert [
        attr
        for attr in shared
        if not_a_tool in " ".join(_line(EXTRACTION_PROMPT, attr, shared).split())
    ] == ["surface_registration"]

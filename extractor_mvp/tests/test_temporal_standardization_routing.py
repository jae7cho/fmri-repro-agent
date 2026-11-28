"""Build 2: temporal_standardization routing (OFFLINE — simulated LLM extractions).

Tests that GIVEN an LLM FieldExtractionResult, the temporal_standardization_method
field routes through _process_field (direct Literal validation — no synonym table,
since field_id "method" is not a SYNONYMS_BY_FIELD key) and lands in the assembled
Preprocessing as a temporal_standardization step. The step is ALWAYS emitted (like
the other MVP steps); whether its method carries a value is what varies.

The OBJECT discrimination (signal vs regressor/component/connectivity/feature) is an
LLM prompt judgment and is validated live in Build 3, NOT here — these tests take the
LLM's extraction as given.
"""

from __future__ import annotations

from typing import Any

from conftest import stub_client  # tests/ is on sys.path via pytest rootdir insertion
from extractor_mvp.extraction_result import FieldExtractionResult
from extractor_mvp.extractor import PreprocessingExtraction, extract_preprocessing
from extractor_mvp.parsed_paper import ParsedPaper

# Liu 2013 phrasing — the verbatim quotes below are substrings of this text so span
# resolution succeeds.
TEXT = (
    "For each voxel, the fMRI signal was temporally normalized by subtracting its mean "
    "and then dividing by its temporal standard deviation. "
    "Functional intensity used grand-mean scaling to 10000."
)


def _fake_client(payload: PreprocessingExtraction) -> Any:
    return stub_client(payload)


def _missing() -> FieldExtractionResult:
    return FieldExtractionResult(status="missing")


def _ex(value: str, quote: str) -> FieldExtractionResult:
    return FieldExtractionResult(status="extracted", value=value, verbatim_quote=quote)


def _payload(**overrides: FieldExtractionResult) -> PreprocessingExtraction:
    base: dict[str, FieldExtractionResult] = {
        "target_space": _missing(),
        "resolution_mm": _missing(),
        "surface_registration": _missing(),
        "target_surface": _missing(),
        "intensity_convention": _missing(),
        "intensity_value": _missing(),
    }
    base.update(overrides)
    return PreprocessingExtraction(**base)


def _prep(payload: PreprocessingExtraction):
    prep, _diags, _defs = extract_preprocessing(
        ParsedPaper(text=TEXT, source="t", parser="manual"), "m", client=_fake_client(payload)
    )
    return prep


def _ts_step(prep: Any) -> Any:
    steps = [s for s in prep.steps if s.kind == "temporal_standardization"]
    assert len(steps) == 1, f"expected exactly one temporal_standardization step, got {len(steps)}"
    return steps[0]


_ZSCORE_QUOTE = (
    "the fMRI signal was temporally normalized by subtracting its mean and then "
    "dividing by its temporal standard deviation"
)


def test_zscore_signal_routes_to_temporal_standardization() -> None:
    prep = _prep(
        _payload(temporal_standardization_method=_ex("voxel_temporal_zscore", _ZSCORE_QUOTE))
    )
    ts = _ts_step(prep)
    assert ts.method.extraction.status == "EXTRACTED"
    assert ts.method.extraction.value.resolved == "voxel_temporal_zscore"  # 0.5.0 SpecifiedTerm


def test_other_method_accepted() -> None:
    """Since D4 (2026-11-26, the author's ruling C7) "other" is given as the member, beside the
    paper's words: a bare "other" is no term from the quote and is refused."""
    from extractor_mvp.extraction_result import TermFieldResult

    words = TermFieldResult(
        status="extracted",
        value="temporally normalized",
        member="other",
        verbatim_quote=_ZSCORE_QUOTE,
    )
    ts = _ts_step(_prep(_payload(temporal_standardization_method=words)))
    assert ts.method.extraction.status == "EXTRACTED"
    assert ts.method.extraction.value.resolved == "other"
    assert ts.method.extraction.value.verbatim == "temporally normalized"
    bare = _ts_step(_prep(_payload(temporal_standardization_method=_ex("other", _ZSCORE_QUOTE))))
    assert bare.method.extraction.status == "MISSING_FROM_PAPER"
    assert bare.method.inference.reason == "value_unsupported_by_quote"


def test_step_always_emitted_with_missing_method_when_absent() -> None:
    # The step is present even when the field is missing; its method is MISSING.
    prep = _prep(_payload())  # temporal_standardization_method defaults to missing
    ts = _ts_step(prep)
    assert ts.method.extraction.status == "MISSING_FROM_PAPER"


def test_non_literal_method_value_recorded_unresolved() -> None:
    # 0.5.0: a value outside the Literal (no synonym table for "method") is no longer demoted to
    # MISSING — it is RECORDED as EXTRACTED with resolved=None, resolution="unrecognized" (the
    # verbatim term is kept, not discarded). No value_not_in_literal diagnostic is emitted.
    #
    # FIXTURE NOTE, 2026-10-26: the value used to be "min_max_scaled", which is in no quote. Since the
    # step-field quote-support check (quote_support.py, DELTA_value_in_quote_step_fields.md §5) an
    # unrecognized value is its own only alias and must occur in its quote, so that value is now
    # demoted -- with reason value_unsupported_by_quote, NOT value_not_in_literal, and the raw value
    # retained on the diagnostic. The 0.5.0 claim holds for an unrecognized value the quote DOES
    # carry, which is what this fixture now uses; the demotion is asserted beside it.
    prep, diags, _ = extract_preprocessing(
        ParsedPaper(text=TEXT, source="t", parser="manual"),
        "m",
        client=_fake_client(
            _payload(temporal_standardization_method=_ex("temporally normalized", _ZSCORE_QUOTE))
        ),
    )
    ts = _ts_step(prep)
    assert ts.method.extraction.status == "EXTRACTED"
    assert ts.method.extraction.value.verbatim == "temporally normalized"
    assert ts.method.extraction.value.resolved is None
    assert ts.method.extraction.value.resolution == "unrecognized"
    assert not any(
        d.field == "temporal_standardization.method" and "value_not_in_literal" in d.failure_reason
        for d in diags
    )
    # the same shape with a value the quote does not carry: demoted, raw value kept, no coercion
    prep, diags, _ = extract_preprocessing(
        ParsedPaper(text=TEXT, source="t", parser="manual"),
        "m",
        client=_fake_client(
            _payload(temporal_standardization_method=_ex("min_max_scaled", _ZSCORE_QUOTE))
        ),
    )
    # 2026-11-09 (the author's item 2): a categorical value is judged by the checking pass only, so it
    # is kept, unresolved and as given, with no diagnostic
    ts = _ts_step(prep)
    assert ts.method.extraction.status == "EXTRACTED"
    assert ts.method.extraction.value.verbatim == "min_max_scaled"
    assert ts.method.extraction.value.resolved is None
    assert not any(x.field == "temporal_standardization.method" for x in diags)


def test_intensity_convention_does_not_resolve_zscore() -> None:
    # §3b: z-score fed into the intensity convention no longer resolves (voxel_temporal_zscore left
    # IntensityNormalizationConvention in Build 1). 0.5.0 records the verbatim term as EXTRACTED with
    # resolved=None rather than relabeling MISSING — "not a valid convention" is now resolved=None.
    #
    # FIXTURE NOTE, 2026-10-26: the token "voxel_temporal_zscore" is unrecognized on the convention
    # field and, being another field's canonical, occurs in no quote. Since the quote-support check
    # (quote_support.py, DELTA_value_in_quote_step_fields.md §5) that is a demotion with reason
    # value_unsupported_by_quote. The §3b property this test pins -- the token is NOT resolved as a
    # convention -- still holds: no member is produced and the raw value is retained on the
    # diagnostic, not coerced.
    prep, _diags, _ = extract_preprocessing(
        ParsedPaper(text=TEXT, source="t", parser="manual"),
        "m",
        client=_fake_client(
            _payload(intensity_convention=_ex("voxel_temporal_zscore", _ZSCORE_QUOTE))
        ),
    )
    intensity = next(s for s in prep.steps if s.kind == "intensity_normalization")
    # 2026-11-09 (item 2): kept for the checking pass; the §3b property holds -- it is not resolved
    assert intensity.convention.extraction.status == "EXTRACTED"
    assert intensity.convention.extraction.value.verbatim == "voxel_temporal_zscore"
    assert intensity.convention.extraction.value.resolved is None

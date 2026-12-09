"""Schema 0.8.1 (2026-12-08): scrub remediation gains regression, the intensity-correction target
is the image corrected (the author: "Scrub 'regression'", "Intensity target = image")."""

from __future__ import annotations

import typing
from typing import Any

from extractor_mvp import coverage_fields as cf
from extractor_mvp import extractor as ex
from extractor_mvp.coverage_extractor import SPATIAL_PROMPT, TEMPORAL_VOLUME_PROMPT
from extractor_mvp.coverage_fields import COVERAGE_SPECS

_SPEC = {s.dotted: s for s in COVERAGE_SPECS if s.value_kind in ("term", "term_list")}
REMEDIATION = "scrub.remediation"
TARGET = "intensity_correction.target"


def _read(dotted: str, words: str, model: str | None) -> Any:
    """The term as the extractor records it: the table's reading, then the model's member."""
    s = _SPEC[dotted]
    syn = (s.synonyms, s.underspecified) if s.synonyms else None
    table = ex._resolve_term(words, s.literal_type, syn, dotted)
    return ex._checked_term(dotted, table, model, s.literal_type)[0]


def test_scrubbed_is_read_as_the_model_reads_it() -> None:
    """CONN's scrubbing enters each flagged volume as a regressor: the word is no alias of censor,
    so the model's member stands."""
    got = _read(REMEDIATION, "scrubbed", "regression")
    assert (got.resolved, got.resolution) == ("regression", "model_mapped")
    got = _read(REMEDIATION, "scrubbing", "censor")
    assert (got.resolved, got.resolution) == ("censor", "model_mapped")
    # control: an alias of censor still resolves, and a model that differs leaves no member
    assert _read(REMEDIATION, "censored", "censor").resolution == "resolved"
    assert _read(REMEDIATION, "censored", "regression").resolved is None


def test_the_intensity_target_is_the_image() -> None:
    got = _read(TARGET, "T1-weighted (T1w) image", "structural")
    assert (got.resolved, got.resolution) == ("structural", "model_mapped")
    got = _read(TARGET, "BOLD time series", "functional")
    assert (got.resolved, got.resolution) == ("functional", "model_mapped")
    # the artifact words resolve to nothing on their own any more
    assert _read(TARGET, "intensity non-uniformity", None).resolved is None


def test_the_members_kept_for_stored_documents_are_members_but_not_offered() -> None:
    members = set(typing.get_args(_SPEC[TARGET].literal_type))
    assert set(cf.NOT_OFFERED["intensity_correction_target"]) <= members
    line = SPATIAL_PROMPT.split("intensity_correction_target:", 1)[1].split("\n", 1)[0]
    assert "bias_field" not in line and "structural" in line
    assert "regression (each" in TEMPORAL_VOLUME_PROMPT


def test_the_prompts_carry_the_two_rewordings() -> None:
    assert "segmentation of the structural image, whatever it feeds" in SPATIAL_PROMPT
    assert "how the distortion was corrected (what caused it is\n  distortion_source)" in (
        SPATIAL_PROMPT
    )

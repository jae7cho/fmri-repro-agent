"""Call T's resting-state measures, kept beside the schema in the record's own key (the author's
rulings of 2026-12-03, "Yes, build it" and "Option 2, beside")."""

from __future__ import annotations

from types import SimpleNamespace

from extractor_mvp.coverage_extractor import (
    TEMPORAL_VOLUME_PROMPT,
    CoverageExtraction,
    RestingStateFeatureResult,
    TemporalVolumeExtraction,
    _process_resting_state,
)
from extractor_mvp.render import resting_state_block

TEXT = (
    "Data were band-pass filtered. We computed ALFF in the 0.01-0.08 Hz band. "
    "Regional homogeneity was computed with Kendall's coefficient over 27 voxels."
)


def _run(items: list[RestingStateFeatureResult]) -> list[dict]:
    out = CoverageExtraction(fields={}, diagnostics=[], deferrals=[])
    _process_resting_state(SimpleNamespace(resting_state_features=items), TEXT, out)
    return out.resting_state


def test_the_prompt_and_schema_ask_for_the_list() -> None:
    assert "## Resting state features (resting_state_features)" in TEMPORAL_VOLUME_PROMPT
    assert "An empty list when the paper computes none." in TEMPORAL_VOLUME_PROMPT
    assert "resting_state_features" in TemporalVolumeExtraction.model_fields


def test_each_measure_is_kept_with_its_quote_checked() -> None:
    got = _run(
        [
            RestingStateFeatureResult(
                measure="ALFF",
                band_hz="0.01-0.08",
                verbatim_quote="We computed ALFF in the 0.01-0.08 Hz band.",
            ),
            # duplicate by case-folded measure: dropped
            RestingStateFeatureResult(measure="alff", verbatim_quote="We computed ALFF in the"),
            # the measure is not in its quote: kept, unverified
            RestingStateFeatureResult(
                measure="fALFF", verbatim_quote="We computed ALFF in the 0.01-0.08 Hz band."
            ),
            # the quote is not in the text: kept, unverified
            RestingStateFeatureResult(measure="ReHo", verbatim_quote="ReHo was computed."),
        ]
    )
    assert [(g["measure"], g["verified"]) for g in got] == [
        ("ALFF", True),
        ("fALFF", False),
        ("ReHo", False),
    ]
    assert got[0]["band_hz"] == "0.01-0.08" and got[0]["reho_measure"] is None


def test_the_report_block() -> None:
    assert resting_state_block({}) == ""  # a record written before the key renders as before
    assert "None computed" in resting_state_block({"resting_state_features": []})
    block = resting_state_block(
        {
            "resting_state_features": [
                {
                    "measure": "ALFF",
                    "band_hz": "0.01-0.08",
                    "verbatim_quote": "q",
                    "verified": True,
                },
                {"measure": "ReHo", "verbatim_quote": "r", "verified": False},
            ]
        }
    )
    assert '- ALFF; band 0.01-0.08 Hz -- "q"' in block
    assert "- ReHo [unverified: measure not found in its quote]" in block

"""temporal_filtering.cutoff (schema 0.8.2, 2026-12-24, the author: "Fix the cutoffs"). Call T asked
for a band in Hz alone, so a cutoff in seconds had no field: eleven labeled papers and teams give
one, and no stored report gave it. Offline: the stub client answers call T."""

from __future__ import annotations

from typing import Any

from conftest import stub_client
from extractor_mvp.checker_promotion import promote
from extractor_mvp.coverage_extractor import TEMPORAL_VOLUME_PROMPT, TemporalVolumeExtraction
from extractor_mvp.extraction_result import FieldExtractionResult
from extractor_mvp.extractor import PreprocessingExtraction, extract
from extractor_mvp.parsed_paper import ParsedPaper
from extractor_mvp.render import to_report
from extractor_mvp.verifier import compact_draft

SECONDS = "The time series were high-pass filtered with a 128 s cut-off period."
HERTZ = "The time series were band-pass filtered between 0.01 and 0.1 Hz."
PLAIN = "The time series were high-pass filtered."
CUTOFF, BAND = "temporal_filtering.cutoff", "temporal_filtering.effective_band_hz"


def _ex(value: str, sentence: str) -> FieldExtractionResult:
    return FieldExtractionResult(status="extracted", value=value, verbatim_quote=sentence)


def _run(sentence: str, **temporal: Any) -> Any:
    missing = FieldExtractionResult(status="missing")
    shared = PreprocessingExtraction(
        target_space=missing,
        resolution_mm=missing,
        surface_registration=missing,
        target_surface=missing,
        intensity_convention=missing,
        intensity_value=missing,
    )
    answers = TemporalVolumeExtraction(filter_performed=_ex("true", sentence), **temporal)
    prep, _, _ = extract(
        ParsedPaper(text="Methods. " + sentence, source="t", parser="manual"),
        "m",
        client=stub_client(shared, temporal=answers),
    )
    return prep


def _filter(prep: Any) -> Any:
    return next(s for s in prep.steps if s.kind == "temporal_filtering")


def _lines(prep: Any) -> list[str]:
    """The filter step's lines on the band and the cutoff, without the quote."""
    steps = (
        to_report(prep, source="t").split("temporal_filtering   (COBIDAS", 1)[1].split("\n\n")[0]
    )
    return [
        line.split("   [")[0]
        for line in steps.splitlines()
        if line.startswith(("- effective_band_hz", "- cutoff"))
    ]


def test_call_t_asks_a_cutoff_in_another_unit() -> None:
    assert (
        "filter_cutoff: a cutoff the text gives in another unit than Hz" in TEMPORAL_VOLUME_PROMPT
    )
    assert "filter_cutoff" in TemporalVolumeExtraction.model_fields


def test_a_cutoff_in_seconds_is_kept_in_the_papers_words_and_the_band_is_no_gap() -> None:
    prep = _run(SECONDS, filter_cutoff=_ex("128 s", SECONDS))
    assert _filter(prep).cutoff.extraction.value == "128 s"
    assert _filter(prep).effective_band_hz.extraction.status == "MISSING_FROM_PAPER"
    assert _lines(prep) == ["- cutoff = 128 s"]
    # the checking pass is shown the cutoff, and no gap beside it
    draft = compact_draft(prep)
    assert f"{CUTOFF} | extracted | " in draft and BAND not in draft


def test_a_band_in_hz_leaves_no_gap_at_the_cutoff() -> None:
    prep = _run(HERTZ, filter_band_hz=_ex("0.01-0.1", HERTZ))
    assert _lines(prep) == ["- effective_band_hz = 0.01\u20130.1 Hz"]


def test_a_filter_with_no_cutoff_shows_both_gaps() -> None:
    got = _lines(_run(PLAIN))
    assert [line.split(":")[0] for line in got] == ["- effective_band_hz", "- cutoff"]
    assert all("not reported in source" in line for line in got)


def test_both_are_shown_when_the_paper_states_both() -> None:
    both = "Data were high-pass filtered with a 128 s cut-off and low-pass filtered at 0.1 Hz."
    prep = _run(both, filter_cutoff=_ex("128 s", both), filter_band_hz=_ex("-0.1", both))
    assert _lines(prep) == ["- effective_band_hz = low-pass 0.1 Hz", "- cutoff = 128 s"]


def test_each_number_of_the_cutoff_is_in_the_quote() -> None:
    cutoff = _filter(_run(SECONDS, filter_cutoff=_ex("100 s", SECONDS))).cutoff
    assert cutoff.extraction.status == "MISSING_FROM_PAPER"
    assert cutoff.inference.reason.startswith("value_unsupported_by_quote")
    # controls: the words may differ, and a cutoff in words has no digit to look for
    for words, said in (
        ("100 s", "High-pass filtering used a 100-s cutoff."),
        ("sigma = 50.0 s", "Highpass filtering (Gaussian-weighted, sigma=50.0s) was applied."),
        ("three cycles per scan", "Drifts below three cycles per scan were filtered out."),
    ):
        got = _filter(_run(said, filter_cutoff=_ex(words, said))).cutoff.extraction
        assert (got.status, got.value) == ("EXTRACTED", words)


def _missed(path: str, better: str) -> dict[str, Any]:
    verdict = {
        "verdict": "missed",
        "better_value": better,
        "relied_on": SECONDS,
        "relied_on_resolved": True,
    }
    return {"status": "ok", "fields": {path: verdict}}


def test_the_checking_pass_fills_a_missed_cutoff_and_never_the_band() -> None:
    prep = _run(SECONDS)
    log = promote(prep, _missed(CUTOFF, "128 s"), "Methods. " + SECONDS)
    assert [e["outcome"] for e in log] == ["filled"]
    assert _filter(prep).cutoff.extraction.value == "128 s"
    assert _filter(prep).cutoff.extraction.checker_supplied is True
    # the same words on the band stay a flag: seconds are not Hz
    prep = _run(SECONDS)
    log = promote(prep, _missed(BAND, "high-pass, equivalent to 128 s"), "Methods. " + SECONDS)
    assert [e["outcome"] for e in log] == ["flag: value_not_numeric"]
    assert _filter(prep).effective_band_hz.extraction.status == "MISSING_FROM_PAPER"

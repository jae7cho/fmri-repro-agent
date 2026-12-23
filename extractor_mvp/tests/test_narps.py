"""scripts/narps.py: the team texts, the drafted labels' format, and the model-free checks. The model
is stubbed; nothing here reads the NARPS tables."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import narps

LONG = "Functional images were smoothed with a 5 mm FWHM kernel in FSL."


def _team(**answers: str) -> dict[str, str]:
    return {**dict.fromkeys(narps.BOXES, "NA"), "analysis_SW_with_version": "", **answers}


def test_the_text_holds_the_answers_and_no_field_names() -> None:
    text = narps.team_text(
        _team(
            used_fmriprep_data="No",
            slice_time_correction="None",
            spatial_smoothing=LONG,
            segmentation=" n/a. ",
        )
    )
    assert text == (
        "The fMRIPrep-preprocessed data provided by NARPS were used: No.\n\n"
        f"Slice time correction: None.\n\n{LONG}\n"
    )


def test_the_coded_boxes_are_not_read() -> None:
    assert not {"motion", "RT_modeling", "movement_modeling", "teamID"} & set(narps.BOXES)


def _row(card: str, key: str = "all", state: str = "not_reported", **kw: str) -> dict[str, Any]:
    quote = kw.pop("quote", "")
    fields = [{"field": k, "value": v} for k, v in kw.items()]
    return {"card": card, "key": key, "state": state, "fields": fields, "quote": quote, "notes": ""}


def _answer(**replace: dict[str, Any]) -> dict[str, Any]:
    rows = {c: _row(c, "" if c == "software" else "all") for c in narps.CARDS}
    return {"rows": [_row("motion", "", "absent"), *{**rows, **replace}.values()]}


def test_a_drafted_answer_becomes_a_valid_label_file(tmp_path: Path) -> None:
    team = _team(spatial_smoothing=LONG)
    drafted = _answer(smoothing=_row("smoothing", state="reported", width="5", quote=LONG))
    line = narps.draft_one("AB12", team, tmp_path, lambda _p: (drafted, 0.1))
    assert line.endswith("quotes not in the answers: 0")
    got = json.loads((tmp_path / "narps_AB12.labels.json").read_text())
    assert got["smoothing"][0]["width"] == "5" and got["motion"]["state"] == "absent"
    # a second call does not ask again
    assert "drafted before" in narps.draft_one("AB12", team, tmp_path, lambda _p: 1 / 0)  # type: ignore[arg-type,return-value]


@pytest.mark.parametrize(
    "drafted",
    [
        {"rows": _answer()["rows"][:-1]},  # a card with no row
        _answer(scrub=_row("scrub", fwhm="5")),  # a field the card does not have
        _answer(scrub=_row("scrub", state="absent")),  # a motion state on another card
    ],
)
def test_a_bad_draft_writes_nothing(tmp_path: Path, drafted: dict[str, Any]) -> None:
    line = narps.draft_one("AB12", _team(), tmp_path, lambda _p: (drafted, 0.1))
    assert "FAILED" in line and not list(tmp_path.iterdir())


def test_a_quote_the_team_did_not_write_is_counted() -> None:
    team = _team(spatial_smoothing=LONG)
    export = narps.to_labels(
        "AB12", _answer(smoothing=_row("smoothing", quote="smoothed with ... in FSL"))
    )
    assert narps.unfound_quotes(export, team) == []
    export["smoothing"][0]["quote"] = "smoothed with SUSAN"
    assert narps.unfound_quotes(export, team) == ["smoothed with SUSAN"]


def test_the_prompt_leaves_out_the_superseded_provider_ruling() -> None:
    assert len(narps.RULINGS) == len(narps.ml.ROW_RULINGS) - 1
    assert "[Volume censoring]\n(no answer)" in narps.draft_prompt(_team())


@pytest.mark.parametrize(
    ("want", "got", "verdict"),
    [
        ("5", {5.0}, "same"),
        ("5", {6.0}, "different"),
        ("5", set(), "record has no value"),
        ("", {5.0}, "only the record"),
        ("", set(), "neither"),
    ],
)
def test_compare(want: str, got: set[float], verdict: str) -> None:
    assert narps.compare(want, got) == verdict


def test_the_code_settings_name_the_22_reproduced_pipelines() -> None:
    with narps.CODE_SETTINGS.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len({r["team"] for r in rows}) == len(rows) == 22
    assert all(r["highpass_s"] and r["motion_regressors"] for r in rows)


def _ex(value: Any) -> dict[str, Any]:
    return {"extraction": {"status": "EXTRACTED", "value": value}}


def test_check_reads_the_record_against_the_tables(tmp_path: Path) -> None:
    head = ["teamID", *narps.BOXES, "analysis_SW_with_version"]
    row = ["2T6S", *["NA"] * len(narps.BOXES), "SPM12"]
    (tmp_path / narps.FULL).write_text("\t".join(["G"] * len(head)) + "\n" + "\t".join(head)
                                       + "\n" + "\t".join(row) + "\n")  # fmt: skip
    (tmp_path / narps.DERIVED).write_text("teamID\tfunc_fwhm\n2T6S\t8\n")
    (tmp_path / "papers").mkdir()
    record = {
        "preprocessing": {
            "steps": [
                {"kind": "spatial_smoothing", "fwhm_mm": _ex(8.0)},
                {"kind": "temporal_filtering", "cutoff": _ex("1/100 Hz")},
                {"kind": "nuisance_regression", "motion_expansion": _ex({"resolved": "6param"})},
            ],
            "software_mentions": [_ex({"name": "SPM12", "version": None})],
        }
    }
    (tmp_path / "papers" / "narps_2T6S.json").write_text(json.dumps(record))
    out = narps.check(tmp_path, tmp_path)
    assert "| smoothing width, NARPS table | same 1 |" in out
    assert "| analysis software and version, NARPS table | same 1 |" in out
    assert "| motion regressors, code | same 1 |" in out
    assert "| high-pass, code (s) | 2T6S | 128 |" in out  # 100 s against the code's 128


def test_the_prompt_keeps_the_first_level_model_out_of_the_cards() -> None:
    """The rulings of 2026-11-02 and 2026-12-22 (coverage_extractor's SCOPE); the first drafts
    broke the first."""
    prompt = " ".join(narps.draft_prompt(_team()).split())
    assert "do not fill nuisance_regression, compcor or filtering, which are then" in prompt
    # 2026-12-23: a filter the team itself lists as a preprocessing step counts
    assert "lists as a preprocessing step is labelled as filtering, whatever the tool" in prompt

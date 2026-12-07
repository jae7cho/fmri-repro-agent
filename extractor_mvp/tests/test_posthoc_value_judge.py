"""The post-hoc judged value column (scripts/posthoc_value_judge.py, 2026-12-07). No model call:
the judge is stubbed."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import posthoc_value_judge as pj


def _pair(field: str, label: str, record: str, paper: str = "p1") -> dict[str, str]:
    return {
        "paper": paper,
        "sheet": "nuisance_regression",
        "part": "all",
        "field": field,
        "label": label,
        "record": record,
    }


PAIRS = [
    _pair("motion_expansion", "24 motion parameters", "friston24"),
    _pair("tissue_regressors", "WM, CSF, GM", "WM, CSF"),
    _pair("detrend", "linear", "quadratic", paper="p2"),
]


def _stub(verdicts: dict[str, str]) -> tuple[pj.Ask, list[list[dict[str, Any]]]]:
    calls: list[list[dict[str, Any]]] = []

    def ask(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        calls.append(items)
        return [{"id": it["id"], "verdict": verdicts[it["field"]], "reason": "r"} for it in items]

    return ask, calls


def test_the_store_is_filled_once_per_paper_and_reused(tmp_path: Path) -> None:
    ask, calls = _stub(
        {"motion_expansion": "same", "tissue_regressors": "partly", "detrend": "different"}
    )
    assert pj.fill_store(tmp_path, PAIRS, ask) == 3
    assert sorted(len(c) for c in calls) == [1, 2]  # one call per paper
    store = json.loads((tmp_path / pj.STORE).read_text())
    assert store[pj.key(PAIRS[0])] == {"verdict": "same", "reason": "r"}
    calls.clear()
    assert pj.fill_store(tmp_path, PAIRS, ask) == 0 and calls == []  # nothing asked twice


def test_answers_outside_the_items_or_the_verdicts_are_dropped(tmp_path: Path) -> None:
    def ask(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{"id": 9, "verdict": "same"}, {"id": 0, "verdict": "maybe"}]

    assert pj.fill_store(tmp_path, PAIRS[:1], ask) == 0


def test_only_same_agrees_and_the_column_reads_the_store_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "papers").mkdir()
    counts = Counter({"agree": 5, "disagree": 3, "record has no value": 2})
    monkeypatch.setattr(pj, "pairs_and_counts", lambda d: (PAIRS, counts))
    ask, _ = _stub(
        {"motion_expansion": "same", "tissue_regressors": "partly", "detrend": "different"}
    )
    pj.fill_store(tmp_path, PAIRS, ask)

    def refuse(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        raise AssertionError("no model call without --ask")

    monkeypatch.setattr(pj, "ask_claude", refuse)
    text = pj.run({"a": tmp_path})
    assert "| a | 5 | 3 | 2 | 1 | 1 | 1 | 0 | 6 |" in text
    listed = [ln for ln in text.splitlines() if ln.startswith("| a | p")]
    assert len(listed) == 1 and "friston24" in listed[0]


def test_unjudged_pairs_stay_disagreements(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        pj, "pairs_and_counts", lambda d: (PAIRS, Counter({"agree": 1, "disagree": 3}))
    )
    assert "| a | 1 | 3 | 0 | 0 | 0 | 0 | 3 | 1 |" in pj.run({"a": tmp_path})

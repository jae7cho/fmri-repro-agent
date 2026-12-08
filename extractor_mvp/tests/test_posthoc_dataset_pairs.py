"""The model-judged pairing of label dataset parts with the per-dataset answer (2026-12-07)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import posthoc_dataset_pairs as pairs
import posthoc_whole_paper_answer as pw


def test_one_call_per_paper_names_checked_and_stored(tmp_path: Path) -> None:
    (tmp_path / "papers").mkdir()
    record = {
        "dataset_steps": {
            "status": "ok",
            "datasets": [{"dataset": "Human Connectome Project (HCP)", "steps": []},
                         {"dataset": "Yale dataset", "steps": []}],
        }
    }  # fmt: skip
    (tmp_path / "papers" / "p.json").write_text(json.dumps(record))
    calls: list[tuple[list[str], list[str]]] = []

    def ask(parts: list[str], names: list[str]) -> list[dict[str, Any]]:
        calls.append((parts, names))
        return [
            {"id": 0, "datasets": ["Human Connectome Project (HCP)"]},
            {"id": 1, "datasets": ["Yale dataset", "made up"]},
            {"id": 9, "datasets": ["Yale dataset"]},
        ]

    added = pairs.fill(tmp_path, {("p", "HCP"), ("p", "Yale low-pass")}, ask)
    assert added == 2 and len(calls) == 1
    assert calls[0] == (
        ["HCP", "Yale low-pass"],
        ["Human Connectome Project (HCP)", "Yale dataset"],
    )
    assert pw.load_pairs(tmp_path) == {
        "p|HCP": ["Human Connectome Project (HCP)"],
        "p|Yale low-pass": ["Yale dataset"],  # a name the answer does not hold is dropped
    }

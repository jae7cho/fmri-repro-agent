"""The post-hoc second pairing of software names (scripts/posthoc_software_pairing.py, 2026-11-29)."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from posthoc_software_pairing import how_paired, pinned_pairs, second_pairs


@dataclass
class _Row:
    applies_to: str
    state: str = "reported"


@dataclass
class _Package:
    name: str
    version: str | None = None


def test_one_tool_under_two_wordings_is_paired_by_the_tool_table() -> None:
    assert how_paired("SPM", "Statistical Parametric Mapping (SPM) 12") == "tool table"
    assert how_paired("Statistical Parametric Mapping", "SPM99") == "tool table"
    assert how_paired("CONN toolbox", "functional connectivity (CONN) toolbox") == "tool table"
    assert how_paired("FSL", "FreeSurfer") is None  # two tools of the table
    assert how_paired("MATLAB", "SPM99") is None


def test_a_name_inside_the_other_is_paired_by_containment_whole_words_only() -> None:
    long_name = "Analysis of Functional Neuroimages software package"
    assert how_paired("Analysis of Functional Neuroimages", long_name) == "containment"
    assert how_paired("MSM", "multimodal surface matching (MSM)") == "containment"
    assert how_paired("R", "Rex") is None  # not a whole word, and under three characters
    assert how_paired("HCP Pipelines", "HCP's spatial minimal preprocessing pipelines") is None


def test_the_second_pairing_is_one_to_one_and_leaves_the_pinned_pairs_alone() -> None:
    rows = [_Row("FSL"), _Row("SPM"), _Row("MATLAB")]
    packages = [_Package("SPM12", "12"), _Package("SPM8", "8"), _Package("FSL")]
    paired, taken = pinned_pairs(rows, packages)
    assert (paired, taken) == ({0}, {2})  # the pinned scorer pairs "FSL" only
    added = second_pairs(rows, packages)
    assert [(r.applies_to, m.name, how) for r, m, how in added] == [("SPM", "SPM12", "tool table")]
    # a record package the pinned scorer took is not offered again
    assert (
        second_pairs([_Row("FSL"), _Row("FMRIB Software Library (FSL)")], [_Package("FSL")]) == []
    )

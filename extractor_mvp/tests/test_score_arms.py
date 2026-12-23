"""score_arms.summary_block: the part of one scorer's report that summary.md shows."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import score_arms

ROWS = """# Scores
## Card
Counts by class
| class | agree |
|---|---|
| co-adjudicated | 3 |

## Values
other text
"""


def test_a_row_report_shows_its_counts_table() -> None:
    got = score_arms.summary_block(ROWS, "score_rows_scrub")
    assert "| co-adjudicated | 3 |" in got and "other text" not in got


def test_the_motion_report_shows_its_state_line() -> None:
    assert score_arms.summary_block("x\nState: 6 / 11\ny", "score_motion") == "State: 6 / 11"


def test_an_empty_sheet_says_so() -> None:
    assert (
        score_arms.summary_block("no labels yet for this sheet", "score_rows_x") == "no labels yet"
    )


def test_each_scorer_reads_the_workbook_it_names_itself() -> None:
    """The names are the scorers' own defaults, so --labels-dir points each at the same file."""
    assert "score_motion" in score_arms.SCORERS and len(score_arms.SCORERS) == 18
    for scorer in score_arms.SCORERS:
        module = {"score_motion": "score_motion", "score_smoothing_filtering": scorer}.get(
            scorer, "preproc_rows_scoring"
        )
        source = (score_arms.HERE / f"{module}.py").read_text(encoding="utf-8")
        assert f'"{score_arms.workbook(scorer)}"' in source


def test_a_missing_workbook_is_an_error_not_an_empty_sheet(tmp_path: Path) -> None:
    (tmp_path / "papers").mkdir()
    with pytest.raises(SystemExit):
        score_arms.main(
            ["--arm", f"a={tmp_path}", "--out", str(tmp_path / "o"), "--labels-dir", str(tmp_path)]
        )

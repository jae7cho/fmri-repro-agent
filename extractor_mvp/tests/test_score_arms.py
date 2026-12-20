"""score_arms.summary_block: the part of one scorer's report that summary.md shows."""

from __future__ import annotations

import sys
from pathlib import Path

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

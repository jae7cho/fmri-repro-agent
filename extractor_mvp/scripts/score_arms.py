#!/usr/bin/env python3
"""Score several sets of stored records ("arms") against every label workbook in one command.

Runs, per arm, the motion (``score_motion.py``), smoothing/filtering (``score_smoothing_filtering.py``)
and the sixteen ``score_rows_<sheet>.py`` scorers, writes each scorer's full report to
``<out>/<arm>/<scorer>.md``, and writes ``<out>/summary.md``: per scorer, each arm's summary block
side by side (the motion "State:" line; the "Counts by class" tables otherwise; "no labels yet" when
the sheet is empty). Counts only, as the scorers print them; nothing is computed here. No model calls.

An arm is NAME=DIR, DIR holding ``papers/<paper_id>.json``. The held-out rule is the scorers' own.
``--labels-dir`` scores against the label workbooks of that folder, under their usual names, instead
of ``ground_truth/`` (NARPS has its own, 2026-12-22).

Usage:
    uv run --with openpyxl python scripts/score_arms.py --arm S=DIR --arm B=DIR --out OUT_DIR
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCORERS = [
    "score_motion",
    "score_smoothing_filtering",
    *sorted(p.stem for p in HERE.glob("score_rows_*.py")),
]


def workbook(scorer: str) -> str:
    """The file name of the label workbook a scorer reads."""
    return {
        "score_motion": "motion_correction_labels_v1.xlsx",
        "score_smoothing_filtering": "smoothing_filtering_labels_v1.xlsx",
    }.get(scorer, "preproc_rows_labels_v1.xlsx")


def summary_block(report: str, scorer: str) -> str:
    """The part of one report that summary.md shows."""
    if report and "no labels yet" in report.splitlines()[0]:
        return "no labels yet"
    if scorer == "score_motion":
        return "\n".join(line for line in report.splitlines() if line.startswith("State:")) or "?"
    out: list[str] = []
    take = False
    for line in report.splitlines():
        if line.startswith("## "):
            out.append(line)
        if line.startswith("Counts by class"):
            take = True
            continue
        if take:
            if not line.strip() and out and out[-1].startswith("|"):
                take = False
                out.append("")
            elif line.strip():
                out.append(line)
    return "\n".join(out).strip() or "(no counts table; see the full report)"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--arm", action="append", required=True, help="NAME=DIR")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--labels-dir", type=Path, help="folder of the label workbooks")
    args = ap.parse_args(argv)
    arms: dict[str, Path] = {}
    for a in args.arm:
        name, _, d = a.partition("=")
        if not name or not d or not (Path(d) / "papers").is_dir():
            ap.error(f"--arm {a!r}: want NAME=DIR with DIR/papers/")
        arms[name] = Path(d).resolve()
    lines = [
        "# Scores per arm",
        "",
        "Arms: " + ", ".join(f"`{n}` = `{d}`" for n, d in arms.items()),
    ]
    failed = 0
    for scorer in SCORERS:
        lines += ["", f"## {scorer}"]
        for name, d in arms.items():
            dest = args.out / name / f"{scorer}.md"
            dest.parent.mkdir(parents=True, exist_ok=True)
            cmd = [sys.executable, str(HERE / f"{scorer}.py"), "--results-dir", str(d)]
            if args.labels_dir is not None:
                book = args.labels_dir / workbook(scorer)
                if not book.is_file():  # a scorer reads an absent workbook as "no labels yet"
                    ap.error(f"no label workbook {book}")
                cmd += ["--labels", str(book)]
            r = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
            )
            dest.write_text(r.stdout + (f"\n\nSTDERR:\n{r.stderr}" if r.returncode else ""))
            if r.returncode:
                failed += 1
                block = f"FAILED (exit {r.returncode}); see `{dest}`"
            else:
                block = summary_block(r.stdout, scorer)
            lines += ["", f"### {name}", "", block]
    (args.out / "summary.md").write_text("\n".join(lines) + "\n")
    print(f"{len(SCORERS)} scorers x {len(arms)} arms; {failed} failed; {args.out / 'summary.md'}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

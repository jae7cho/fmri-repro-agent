#!/usr/bin/env python3
"""A post-hoc second pairing of software package names, beside the pre-registered software scorer
(the author's approval of 2026-11-29).

NOT pre-registered. Written 2026-11-29, after the run of 2026-11-28 was scored, because the pinned
scorer pairs a label package with a record package only when the two names are equal or have the
same content words, and so counted packages the record holds as missed (the label "SPM" beside the
record's "Statistical Parametric Mapping (SPM) 12"; 30 packages missed over 17 papers, with record
packages left unmatched in the same papers). The pinned scorer (``preproc_rows_scoring_v2.py``) is
imported and never changed. Its pairing, states and values stand. This script adds one reading.

**second pairing:** a label package the pinned scorer left missed is paired, one to one and in
label order, with a record package the pinned scorer left unmatched, when

- the repository's tool table reads both names as one tool (``software_scan.scan``), or
- one name is a whole-word phrase of the other, normalized as the scorers normalize names (the
  containment rule of ``posthoc_value_containment.py``, applied to names).

A package paired this way gets the pinned scorer's state (reported when the record holds a version,
partially_reported when not), set beside the label's state. Every pairing is listed for review.

Rows of liu_2005, tang_2025 and wheaton_2004 are left out entirely (the standing held-out rule).
Counts only; no rates. No model calls.

Usage:
    uv run --with openpyxl python scripts/posthoc_software_pairing.py --arm A=DIR --arm B=DIR [--out FILE]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import preproc_rows_scoring as base
import preproc_rows_scoring_v2 as v2
from posthoc_value_containment import HELD_OUT, _phrase_in


def _tools(name: str) -> set[str]:
    from extractor_mvp.software_scan import scan

    return {m.tool_id for m in scan(name)}


def how_paired(label_name: str, record_name: str) -> str | None:
    """ "tool table", "containment", or None when the two names are not read as one package."""
    a, b = _tools(label_name), _tools(record_name)
    if a and a & b:
        return "tool table"
    la, lb = base._norm(label_name), base._norm(record_name)
    if _phrase_in(la, lb) or _phrase_in(lb, la):
        return "containment"
    return None


def pinned_pairs(rows: list[Any], packages: list[Any]) -> tuple[set[int], set[int]]:
    """(label rows the pinned scorer pairs, record packages it takes): its own loop
    (``v2.score_software``) with its own test (``v2.same_package``)."""
    taken: set[int] = set()
    paired: set[int] = set()
    for li, r in enumerate(rows):
        if not r.applies_to:
            continue
        hit = next(
            (
                i
                for i, m in enumerate(packages)
                if i not in taken and v2.same_package(r.applies_to, m.name)
            ),
            None,
        )
        if hit is not None:
            taken.add(hit)
            paired.add(li)
    return paired, taken


def second_pairs(rows: list[Any], packages: list[Any]) -> list[tuple[Any, Any, str]]:
    """(label row, record package, how) for every missed label package paired on the second
    reading; the pinned pairs are left as they are."""
    paired, taken = pinned_pairs(rows, packages)
    out = []
    for li, r in enumerate(rows):
        if not r.applies_to or li in paired:
            continue
        for i, m in enumerate(packages):
            how = None if i in taken else how_paired(r.applies_to, m.name)
            if how:
                taken.add(i)
                out.append((r, m, how))
                break
    return out


def run(arms: dict[str, Path]) -> str:
    labels = [r for r in v2.load_labels("software") if r.paper_id not in HELD_OUT]
    by_paper: dict[str, list[Any]] = {}
    for r in labels:
        by_paper.setdefault(r.paper_id, []).append(r)
    lines = [
        "# Post-hoc second pairing of software names (NOT pre-registered, 2026-11-29)",
        "",
        "Arms: " + ", ".join(f"`{n}` = `{d}`" for n, d in arms.items()),
        "Held-out papers left out. Counts only.",
        "",
        "| arm | packages with a record | paired as scored | missed as scored | second pairing adds"
        " | of them state agrees | state disagrees | still missed |",
        "|---|---|---|---|---|---|---|---|",
    ]
    listed: list[str] = []
    for name, d in arms.items():
        records = v2.load_records(d, "software")
        scored, _papers = v2.score_software(labels, records)
        missed_as_scored = {id(s.row) for s in scored if s.outcome == "missed"}
        c: Counter[str] = Counter()
        for pid, rows in by_paper.items():
            rec = records.get(pid)
            if rec is None:
                continue
            paired, _taken = pinned_pairs(rows, rec.packages)
            mine = {id(r) for li, r in enumerate(rows) if r.applies_to and li not in paired}
            theirs = {id(r) for r in rows if id(r) in missed_as_scored}
            if mine != theirs:
                raise RuntimeError(
                    f"{name}/{pid}: this script's pairing is not the pinned scorer's"
                )
            c["packages"] += sum(1 for r in rows if r.applies_to)
            c["paired"] += len(paired)
            c["missed"] += len(mine)
            for r, m, how in second_pairs(rows, rec.packages):
                state = "reported" if m.version else "partially_reported"
                verdict = "agree" if state == r.state else "disagree"
                c["added"] += 1
                c[verdict] += 1
                listed.append(
                    f"| {name} | {pid} | {r.applies_to} | {m.name} | {how} | {r.state} | {state} "
                    f"| {verdict} |"
                )
        lines.append(
            f"| {name} | {c['packages']} | {c['paired']} | {c['missed']} | {c['added']} "
            f"| {c['agree']} | {c['disagree']} | {c['missed'] - c['added']} |"
        )
    lines += [
        "",
        "## Every package the second pairing adds",
        "",
        "| arm | paper | label package | record package | by | label state | record state | state |",
        "|---|---|---|---|---|---|---|---|",
        *listed,
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    ap.add_argument("--arm", action="append", required=True, help="NAME=DIR")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    arms = {}
    for a in args.arm:
        name, _, d = a.partition("=")
        if not name or not (Path(d) / "papers").is_dir():
            ap.error(f"--arm {a!r}: want NAME=DIR with DIR/papers/")
        arms[name] = Path(d)
    text = run(arms)
    if args.out:
        args.out.write_text(text)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

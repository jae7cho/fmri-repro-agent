#!/usr/bin/env python3
"""Pair the labels' dataset parts with the per-dataset answer's datasets, by a model, for the
second reading (the author: "Yes, model pairing", 2026-12-07).

NOT pre-registered. The labels name a paper's datasets in their own short words ("HCP", "Yale and
CNP"); the per-dataset call (``record["dataset_steps"]``) names them in the paper's words ("Human
Connectome Project (HCP)", "Yale dataset"). The scorers' name rule pairs none of these
(2026-12-07: 0 of 11). Here a model reads, for one paper, every label part the second reading met
and the answer's dataset names, and says which datasets each part covers (none for a part that is
not a dataset). The pairs are stored in ``<arm dir>/dataset_pairs.json``
(``posthoc_whole_paper_answer.PAIRS_STORE``) and the second reading reads that file alone.

``--ask`` asks for the parts the file does not yet hold, through ``claude -p`` (Sonnet 5.5, effort
medium, no tools, no API key in its environment), one call per paper. Without ``--ask`` it lists
what is missing. A name the model gives that the answer does not hold is dropped. The held-out
papers (liu_2005, tang_2025, wheaton_2004) are never asked about.

Usage:
    uv run --with openpyxl python scripts/posthoc_dataset_pairs.py --arm NAME=DIR [--arm ...] [--ask]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import posthoc_whole_paper_answer as pw

HELD_OUT = frozenset({"liu_2005", "tang_2025", "wheaton_2004"})
MODEL = "claude-sonnet-5-5"
CLAUDE_BIN = os.environ.get("CLAUDE_BIN", str(Path.home() / ".local" / "bin" / "claude"))

PROMPT = """An fMRI paper analyses several datasets. An expert reader split some of their records of
this paper's preprocessing into parts, each named in a few words (the "parts" below). An automated
reader listed the paper's datasets in the paper's own words (the "datasets" below). For each part,
say which of the datasets it covers: one, several, or none when the part is not about a dataset (or
names no dataset listed). Answer with dataset names copied exactly from the list.

Parts:
{parts}

Datasets:
{datasets}
"""

SCHEMA = {
    "type": "object",
    "properties": {
        "pairs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "datasets": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["id", "datasets"],
            },
        }
    },
    "required": ["pairs"],
}

Ask = Callable[[list[str], list[str]], list[dict[str, Any]]]


def ask_claude(parts: list[str], datasets: list[str]) -> list[dict[str, Any]]:
    """One ``claude -p`` call: for each part (by its index as ``id``), the datasets it covers."""
    drop = ("CLAUDE", "ANTHROPIC", "AWS_", "AESPA", "CC_")
    env = {k: v for k, v in os.environ.items() if not k.startswith(drop)}
    env["DISABLE_PROMPT_CACHING"] = "1"
    cmd = [
        CLAUDE_BIN, "-p", "--model", MODEL, "--effort", "medium", "--safe-mode", "--tools", "",
        "--strict-mcp-config", "--system-prompt", "", "--json-schema", json.dumps(SCHEMA),
        "--output-format", "json", "--no-session-persistence",
    ]  # fmt: skip
    prompt = PROMPT.format(
        parts="\n".join(f"{i}: {p}" for i, p in enumerate(parts)),
        datasets="\n".join(f"- {d}" for d in datasets),
    )
    with tempfile.TemporaryDirectory() as empty:
        p = subprocess.run(
            cmd, input=prompt, capture_output=True, text=True, timeout=900, cwd=empty, env=env
        )
    d = json.loads(p.stdout)
    out = d.get("structured_output")
    if d.get("is_error") or not isinstance(out, dict):
        raise RuntimeError(f"claude -p gave no pairs: {str(d.get('result'))[:300]}")
    return list(out["pairs"])


def needed(results_dir: Path) -> set[tuple[str, str]]:
    """The (paper, part) pairs the second reading meets on ``results_dir`` and its store lacks."""
    pw.ARM["needed"] = set()
    with pw.second_reading():
        for scorer in pw.SCORERS:
            pw.run_scorer(scorer, results_dir)
    got = {(p, part) for p, part in pw.ARM["needed"] if p not in HELD_OUT}
    pw.ARM["needed"] = set()
    return got


def fill(results_dir: Path, todo: set[tuple[str, str]], ask: Ask = ask_claude) -> int:
    """Ask for ``todo``, one call per paper; returns how many parts were stored."""
    store = pw.load_pairs(results_dir)
    by_paper: dict[str, list[str]] = defaultdict(list)
    for paper, part in sorted(todo):
        by_paper[paper].append(part)
    added = 0
    for paper, parts in by_paper.items():
        record = json.loads((results_dir / "papers" / f"{paper}.json").read_text())
        names = [d["dataset"] for d in pw.answered_datasets(record)]
        for j in ask(parts, names):
            i = j.get("id")
            if isinstance(i, int) and 0 <= i < len(parts):
                store[pw.pair_key(paper, parts[i])] = [
                    n for n in j.get("datasets") or [] if n in names
                ]
                added += 1
    (results_dir / pw.PAIRS_STORE).write_text(
        json.dumps(store, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8"
    )
    return added


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    ap.add_argument("--arm", action="append", required=True, help="NAME=DIR, DIR holding papers/")
    ap.add_argument("--ask", action="store_true", help="ask the model for the missing parts")
    args = ap.parse_args(argv)
    for a in args.arm:
        name, _, d = a.partition("=")
        results_dir = Path(d).resolve()
        if not name or not (results_dir / "papers").is_dir():
            ap.error(f"--arm {a!r}: want NAME=DIR with DIR/papers/")
        todo = needed(results_dir)
        if args.ask and todo:
            print(f"{name}: {fill(results_dir, todo)} parts paired")
        else:
            print(f"{name}: {len(todo)} parts not paired")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

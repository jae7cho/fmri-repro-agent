#!/usr/bin/env python3
"""A post-hoc value column judged by a model, beside the second reading (the author: "Yes, build
it", 2026-12-07).

NOT pre-registered. Written 2026-12-07, after the records of
``results/fix14_resting_state_2026-12-03`` and ``results/repeat_draw_2026-12-07`` were scored.
Sized first (``results/value_judge_size_2026-12-07``): of the values the second reading scores
"disagree" with a value on both sides, the model read about half as the same setting in other
words ("24 motion parameters" against Friston-24, a tool with or without its version, the same
regressors in another order); the containment reading catches about a third.

**judged:** every value the second reading (``posthoc_whole_paper_answer.second_reading``) scores
"disagree", where both the label and the record hold a value, is shown to a model with the card
and field: "same", "partly" or "different", with a reason. A value judged "same" agrees in this
column; "partly" and "different" stay disagreements. The pinned scorers and the second reading
are imported and never changed; their states, part matching and "as stated" values stand.

The judgements are stored in ``<arm dir>/value_judgements.json`` and the column is computed from
that file alone, so the counts reproduce without a model call. ``--ask`` asks the model for the
pairs the file does not yet hold, through ``claude -p`` (Sonnet 5.5, effort medium, no tools, no
API key in its environment), one call per paper. Every pair judged "same" is listed with its
reason for review. The rows scored by ``score_motion`` and ``score_smoothing_filtering`` are not
read, as in the containment reading.

Rows of liu_2005, tang_2025 and wheaton_2004 are left out entirely (the standing held-out rule).
Counts only; no rates.

Usage:
    uv run --with openpyxl python scripts/posthoc_value_judge.py --arm NAME=DIR [--arm ...] [--ask] [--out FILE]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import preproc_rows_scoring as base
import preproc_rows_scoring_v2 as v2
from posthoc_value_containment import views_scored
from posthoc_whole_paper_answer import second_reading

STORE = "value_judgements.json"
VERDICTS = ("same", "partly", "different")
MODEL = "claude-sonnet-5-5"
CLAUDE_BIN = os.environ.get("CLAUDE_BIN", str(Path.home() / ".local" / "bin" / "claude"))

PROMPT = """Each item below pairs two values recorded for the same field of the same fMRI paper's
preprocessing: "label" was recorded by an expert reader, "record" by an automated extractor. The
card and field say what the value is about. For each item, judge whether the two state the same
thing for that field:
- "same": the same setting or method, whatever the wording;
- "partly": one holds only part of what the other states, or adds something the other does not;
- "different": they conflict, or name different things.
Give a short reason.

Items (JSON):
{items}
"""

SCHEMA: dict[str, Any] = {
    "title": "judgements",
    "type": "object",
    "properties": {
        "judgements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "verdict": {"type": "string", "enum": list(VERDICTS)},
                    "reason": {"type": "string"},
                },
                "required": ["id", "verdict", "reason"],
            },
        }
    },
    "required": ["judgements"],
}

Pair = dict[str, str]
Ask = Callable[[list[dict[str, Any]]], list[dict[str, Any]]]


def sheets() -> list[str]:
    return [s for s in base.SHEETS if s != "software"] + list(v2.VIEWS)


def shown(rec: Any) -> str:
    """The record's value as the model and the store see it."""
    return rec if isinstance(rec, str) else repr(rec)


def key(p: Pair) -> str:
    return json.dumps(
        [p["paper"], p["sheet"], p["part"], p["field"], p["label"], p["record"]],
        ensure_ascii=False,
    )


def pairs_and_counts(results_dir: Path) -> tuple[list[Pair], Counter[str]]:
    """Every value the second reading scores "disagree" with a value on both sides, and the
    count of every value verdict, over the sheets read here."""
    pairs: list[Pair] = []
    counts: Counter[str] = Counter()
    with second_reading():
        for sheet in sheets():
            for r, target, results in views_scored(sheet, results_dir):
                for f, outcome in results.items():
                    counts[outcome] += 1
                    if outcome != "disagree":
                        continue
                    rec = target.values.get(f)
                    label = str(r.values.get(f) or "")
                    if rec is None or not label:
                        continue
                    pairs.append(
                        {
                            "paper": r.paper_id,
                            "sheet": sheet,
                            "part": str(r.applies_to),
                            "field": f,
                            "label": label,
                            "record": shown(rec),
                        }
                    )
    return pairs, counts


def load_store(results_dir: Path) -> dict[str, dict[str, str]]:
    path = results_dir / STORE
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def ask_claude(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One ``claude -p`` call: the judgements for ``items`` (each with an ``id``)."""
    drop = ("CLAUDE", "ANTHROPIC", "AWS_", "AESPA", "CC_")
    env = {k: v for k, v in os.environ.items() if not k.startswith(drop)}
    env["DISABLE_PROMPT_CACHING"] = "1"
    cmd = [
        CLAUDE_BIN, "-p", "--model", MODEL, "--effort", "medium", "--safe-mode", "--tools", "",
        "--strict-mcp-config", "--system-prompt", "", "--json-schema", json.dumps(SCHEMA),
        "--output-format", "json", "--no-session-persistence",
    ]  # fmt: skip
    with tempfile.TemporaryDirectory() as empty:
        p = subprocess.run(
            cmd,
            input=PROMPT.format(items=json.dumps(items, indent=1, ensure_ascii=False)),
            capture_output=True,
            text=True,
            timeout=900,
            cwd=empty,
            env=env,
        )
    d = json.loads(p.stdout)
    out = d.get("structured_output")
    if d.get("is_error") or not isinstance(out, dict):
        raise RuntimeError(f"claude -p gave no judgements: {str(d.get('result'))[:300]}")
    return list(out["judgements"])


def fill_store(results_dir: Path, pairs: list[Pair], ask: Ask = ask_claude) -> int:
    """Ask for the pairs the store does not hold, one call per paper; returns how many were added."""
    store = load_store(results_dir)
    todo: dict[str, list[Pair]] = defaultdict(list)
    for p in pairs:
        if key(p) not in store:
            todo[p["paper"]].append(p)

    def one(paper_pairs: list[Pair]) -> dict[str, dict[str, str]]:
        items = [
            {"id": i, **{k: p[k] for k in ("sheet", "part", "field", "label", "record")}}
            for i, p in enumerate(paper_pairs)
        ]
        got = {}
        for j in ask(items):
            i, verdict = j.get("id"), j.get("verdict")
            if isinstance(i, int) and 0 <= i < len(paper_pairs) and verdict in VERDICTS:
                got[key(paper_pairs[i])] = {"verdict": verdict, "reason": str(j.get("reason", ""))}
        return got

    added = 0
    with ThreadPoolExecutor(4) as ex:
        for got in ex.map(one, todo.values()):
            store.update(got)
            added += len(got)
    (results_dir / STORE).write_text(
        json.dumps(store, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8"
    )
    return added


def run(arms: dict[str, Path], ask: Ask | None = None) -> str:
    lines = [
        "# Post-hoc value column: judged by a model (NOT pre-registered, 2026-12-07)",
        "",
        "Arms: " + ", ".join(f"`{n}` = `{d}`" for n, d in arms.items()),
        "Second reading; held-out papers left out; motion and smoothing/filtering not read. Counts only.",
        "",
        "| arm | as stated: agree | disagree | record has no value | judged same | partly | "
        "different | not judged | agree with judged |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    listed: list[str] = []
    for name, d in arms.items():
        pairs, counts = pairs_and_counts(d)
        if ask is not None:
            fill_store(d, pairs, ask)
        store = load_store(d)
        v: Counter[str] = Counter()
        for p in pairs:
            j = store.get(key(p))
            v[j["verdict"] if j else "not judged"] += 1
            if j and j["verdict"] == "same":
                listed.append(
                    f"| {name} | {p['paper']} | {p['sheet']} | {p['part']} | {p['field']} | "
                    f"{p['label']} | {p['record']} | {j['reason']} |".replace("\n", " ")
                )
        lines.append(
            f"| {name} | {counts['agree']} | {counts['disagree']} | "
            f"{counts['record has no value']} | {v['same']} | {v['partly']} | {v['different']} | "
            f"{v['not judged']} | {counts['agree'] + v['same']} |"
        )
    lines += [
        "",
        "## Every value judged the same",
        "",
        "| arm | paper | sheet | applies_to | field | label | record | reason |",
        "|---|---|---|---|---|---|---|---|",
        *listed,
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    ap.add_argument("--arm", action="append", required=True, help="NAME=DIR")
    ap.add_argument("--ask", action="store_true", help="ask the model for pairs not yet judged")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    arms = {}
    for a in args.arm:
        name, _, d = a.partition("=")
        if not name or not (Path(d) / "papers").is_dir():
            ap.error(f"--arm {a!r}: want NAME=DIR with DIR/papers/")
        arms[name] = Path(d)
    text = run(arms, ask_claude if args.ask else None)
    if args.out:
        args.out.write_text(text)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

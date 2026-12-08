#!/usr/bin/env python3
"""A post-hoc second reading of the rows the labels split by dataset, beside the pre-registered
scorers (the author's choice of 2026-12-01: "Second reading").

NOT pre-registered. Written 2026-12-01, after the records of
``results/fix7b_infer_performed_16_2026-12-01`` were scored. Where the labels give a paper one row
per dataset (``applies_to``) and the record gives the step one answer for the whole paper, the pinned
rule (``extractor_mvp.applies_to_scoring.score_field``, DESIGN_applies_to.md section 5) compares
nothing: the rows are "collapsed" when the answer equals one dataset row's, and "missed" otherwise.
Of the 97 dataset rows of the 17 papers (software apart), 75 were scored that way.

**second reading:** a record's whole-paper answer is read as saying the same for every dataset, so
it is scored against each dataset row by the scorer's own test for that row (state, and the values
as stated). A dataset where the paper did something else then disagrees. Everything else is the
pinned scoring: a label "all" row, a record with parts of its own, and every value comparison.

**software names** (added 2026-12-05, the author: "Look at software names", "Yes, build both"):
a label package is also paired with a record package when the second pairing of 2026-11-29 reads
them as one package (``posthoc_software_pairing.how_paired``: the tool table, or one name a
whole-word phrase of the other), inside the pinned scorer's own one-to-one pairing. Until then that
pairing was listed for review only, and the second reading counted those packages missed. A package
paired this way is scored by the pinned scorer's own state and values.

**motion package** (added 2026-12-07, the author: "Build it anyway"): where the motion method's
words read as described or undecided and the record's base pipeline is a package the paper names
(extracted, and not a listed pipeline: SPM12, AFNI, FSL, not CONN or fMRIPrep), the method is read
as that package named as the tool. The labels name the paper's package as the motion tool in such
papers (li_2024, dimitrova_2002, yassa_2010, bakker_2012).

**per dataset** (added 2026-12-07, the author: "let's first fix the multi dataset issue", "Yes,
run the check", "Yes, model pairing"): a record with the per-dataset call's answer
(``record["dataset_steps"]``, :mod:`extractor_mvp.dataset_steps`) naming two or more datasets. A
label row whose part is not "all" is paired with the answer's datasets by a model, once, stored in
``<arm dir>/dataset_pairs.json`` (``scripts/posthoc_dataset_pairs.py``); a part not in that file
is read as before. For a paired row, on the step cards, the gradient and registration cards and
smoothing/filtering (not motion, software or resting-state features):
- a step the paper describes for the dataset (the study or the data provider applied it) keeps the
  row as the reading above scores it;
- a step the paper says was not applied reads stated_not_performed;
- a step the paper does not state reads deferred when the dataset came preprocessed (some step
  answered data provider, or none answered study), else not_reported.
A row of several datasets takes this only when they read alike. Tested on stored answers first
(``results/fix15_dataset_steps_test_2026-12-05/setup/simulate2.py``: on marek_2022, greene_2022
and yang_2025, 18 rows to agree and 5 from agree on both draws).

The pinned scorers are imported and run in this process, each with ``score_field`` replaced by
:func:`score_field_whole_paper`, the software scorer's ``same_package`` by
:func:`same_package_second`, the motion scorer's ``record_method`` by :func:`record_method_second`,
and the three ``score`` functions wrapped by :func:`with_dataset_states`; no pinned file is
changed. The reports are written as
``score_arms.py`` writes them (``<out>/<arm>/<scorer>.md``), so ``tally_scores.py`` and
``row_breakdown.py`` read them unchanged. The held-out rule is the scorers' own.
Counts only; no rates. No model calls (the pairing is read from its store).

Usage:
    uv run --with openpyxl python scripts/posthoc_whole_paper_answer.py --arm NAME=DIR --out OUT_DIR
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import io
import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import preproc_rows_scoring_v2 as _v2  # noqa: E402
import score_motion as _motion  # noqa: E402

from extractor_mvp import applies_to_scoring as ats  # noqa: E402

#: the pinned rules, kept before any replacement
PINNED_SCORE_FIELD = ats.score_field
PINNED_SAME_PACKAGE = _v2.same_package
PINNED_RECORD_METHOD = _motion.record_method

SCORERS = [
    "score_motion",
    "score_smoothing_filtering",
    *sorted(p.stem for p in HERE.glob("score_rows_*.py")),
]


def score_field_whole_paper(
    labels: list[ats.LabelVariant],
    preds: list[ats.PredictedVariant],
    equal: Callable[[Any, Any], bool],
    overlaps: Callable[[ats.LabelVariant, ats.PredictedVariant], bool] = ats.quotes_overlap,
) -> ats.FieldScore:
    """The pinned ``score_field``, except that one whole-paper prediction against label rows with
    parts is matched to every label row and scored by ``equal``, instead of collapsed or missed."""
    label_all = len(labels) == 1 and ats.is_all(labels[0].applies_to)
    pred_all = len(preds) == 1 and ats.is_all(preds[0].applies_to)
    if not labels or label_all or not pred_all:
        return PINNED_SCORE_FIELD(labels, preds, equal, overlaps)
    classes = [
        (lv.applies_to, "matched_correct" if equal(preds[0].value, lv.value) else "matched_wrong")
        for lv in labels
    ]
    ok = all(c == "matched_correct" for _, c in classes)
    n = len(labels)
    return ats.FieldScore("correct" if ok else "wrong", classes, [], [0] * n, ["all"] * n)


def same_package_second(a: str, b: str) -> bool:
    """The pinned ``same_package``, or the second pairing's test (the tool table, or one name a
    whole-word phrase of the other)."""
    from posthoc_software_pairing import how_paired

    return PINNED_SAME_PACKAGE(a, b) or how_paired(a, b) is not None


def record_method_second(record: dict[str, Any]) -> Any:
    """The pinned ``record_method``; a method only described, or undecided, is read as the package
    the record's base pipeline names, when that is a package and not a listed pipeline."""
    from extractor_mvp.pipeline_steps import pipelines_named

    rec = PINNED_RECORD_METHOD(record)
    if rec.state not in ("described_only", "undecided"):
        return rec
    base = record.get("extraction_json", record)["preprocessing"].get("base_pipeline")
    ext = (base.get("extraction") or {}) if isinstance(base, dict) else {}
    name = (ext.get("value") or {}).get("name") if ext.get("status") == "EXTRACTED" else None
    if not name or pipelines_named(name):
        return rec
    return _motion.MotionRecord("named_tool", str(name))


#: the per-dataset pairing store in each arm's directory
PAIRS_STORE = "dataset_pairs.json"
#: the label sheets whose rows the per-dataset answer reads, and the answer's step for each
DATASET_STEP = {"Smoothing": "smoothing", "Filtering": "filtering"}
NOT_BY_DATASET = frozenset({"software", "resting_state_feature", "motion"})
#: the arm being scored (set by :func:`run_scorer`) and the (paper, part) pairs its store lacks
ARM: dict[str, Any] = {"dir": None, "needed": set()}


def load_pairs(results_dir: Path) -> dict[str, list[str]]:
    f = results_dir / PAIRS_STORE
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def pair_key(paper: str, part: str) -> str:
    return f"{paper}|{part}"


def answered_datasets(record: dict[str, Any]) -> list[dict[str, Any]]:
    found = record.get("dataset_steps") or {}
    return list(found.get("datasets") or []) if found.get("status") == "ok" else []


def dataset_state(datasets: list[dict[str, Any]], names: list[str], step: str) -> str | None:
    """The state the per-dataset answer gives the row's datasets for ``step``; None where the row
    keeps the reading's own (a step the paper describes, datasets that read differently, a name
    the answer does not hold)."""
    states = set()
    for name in names:
        d = next((x for x in datasets if x.get("dataset") == name), None)
        if d is None:
            return None
        whos = [s.get("who") for s in d.get("steps") or []]
        who = next((s.get("who") for s in d.get("steps") or [] if s.get("step") == step), None)
        if who in ("study", "data_provider"):
            return None
        if who == "not_done":
            states.add("stated_not_performed")
            continue
        provided = "data_provider" in whos or "study" not in whos
        states.add("deferred" if provided else "not_reported")
    return states.pop() if len(states) == 1 else None


def with_dataset_states(score_fn: Callable[..., list[Any]]) -> Callable[..., list[Any]]:
    """``score_fn``, then each paired dataset row's state from the per-dataset answer."""

    def wrapped(labels: Any, records: Any) -> list[Any]:
        results = score_fn(labels, records)
        d = ARM["dir"]
        if d is None:
            return results
        pairs = load_pairs(d)
        cache: dict[str, list[dict[str, Any]]] = {}
        for s in results:
            row = s.row
            if row.sheet in NOT_BY_DATASET or ats.is_all(row.applies_to):
                continue
            if row.paper_id not in cache:
                f = d / "papers" / f"{row.paper_id}.json"
                cache[row.paper_id] = (
                    answered_datasets(json.loads(f.read_text())) if f.is_file() else []
                )
            datasets = cache[row.paper_id]
            if len(datasets) < 2:
                continue
            key = pair_key(row.paper_id, row.applies_to)
            if key not in pairs:
                ARM["needed"].add((row.paper_id, row.applies_to))
                continue
            state = dataset_state(datasets, pairs[key], DATASET_STEP.get(row.sheet, row.sheet))
            if state is not None:
                s.outcome, s.record_state = "scored", state
        return results

    wrapped.__wrapped__ = score_fn  # type: ignore[attr-defined]
    return wrapped


@contextlib.contextmanager
def second_reading() -> Iterator[None]:
    """``score_field`` replaced wherever the scorers read it, the software scorer's
    ``same_package``, the motion scorer's ``record_method`` and the three ``score`` functions
    wrapped; all put back afterwards."""
    import preproc_rows_scoring as base
    import preproc_rows_scoring_v2 as v2
    import score_smoothing_filtering as sf

    homes = (ats, base, sf)
    kept = [h.score_field for h in homes]
    scorers = (base, v2, sf)
    kept_score = [m.score for m in scorers]
    for h in homes:
        h.score_field = score_field_whole_paper
    for m in scorers:
        m.score = with_dataset_states(m.score)
    v2.same_package = same_package_second
    _motion.record_method = record_method_second
    try:
        yield
    finally:
        for h, f in zip(homes, kept, strict=True):
            h.score_field = f
        for m, f in zip(scorers, kept_score, strict=True):
            m.score = f
        v2.same_package = PINNED_SAME_PACKAGE
        _motion.record_method = PINNED_RECORD_METHOD
        ARM["dir"] = None


def run_scorer(scorer: str, results_dir: Path) -> tuple[int, str]:
    """One pinned scorer's report on ``results_dir``, as its command line prints it."""
    mod = importlib.import_module(scorer)
    ARM["dir"] = results_dir
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        if scorer.startswith("score_rows_"):
            code = mod.main(scorer.removeprefix("score_rows_"), ["--results-dir", str(results_dir)])
        else:
            code = mod.main(["--results-dir", str(results_dir)])
    text = buf.getvalue()
    return code, text + (f"\n\nSTDERR:\n{err.getvalue()}" if code else "")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    ap.add_argument("--arm", action="append", required=True, help="NAME=DIR, DIR holding papers/")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    failed = 0
    with second_reading():
        for a in args.arm:
            name, _, d = a.partition("=")
            if not name or not d or not (Path(d) / "papers").is_dir():
                ap.error(f"--arm {a!r}: want NAME=DIR with DIR/papers/")
            for scorer in SCORERS:
                code, text = run_scorer(scorer, Path(d).resolve())
                dest = args.out / name / f"{scorer}.md"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(text)
                failed += bool(code)
    if ARM["needed"]:
        print(
            f"{len(ARM['needed'])} dataset parts not yet paired (read as before); "
            "run scripts/posthoc_dataset_pairs.py --ask"
        )
    print(f"{len(SCORERS)} scorers x {len(args.arm)} arms, second reading; {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

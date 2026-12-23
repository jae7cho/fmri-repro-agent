#!/usr/bin/env python3
"""NARPS as a second test set (docs/design/DESIGN_narps.md, the author's decisions of 2026-12-20).

Source: Empenn's NARPS Open Pipelines (MIT), ``narps_open/data/description/``: the 70 teams' free-text
answers (``analysis_pipelines_full_descriptions.tsv``) and the derived table with each team's
smoothing kernel (``analysis_pipelines_derived_descriptions.tsv``).

    texts   one ``texts/narps_<team>.txt`` per team: the answers only, in the form's order. No field
            names, with two exceptions, because the answer means nothing without its question: the
            fMRIPrep-data answer is a sentence, and an answer of five words or fewer ("None",
            "5mm FWHM") is led by its step's name. No answer ("NA", "?", empty) is left out, and so
            are the three boxes that hold only NARPS's codes.
    draft   one ``labels/narps_<team>.labels.json`` per team (merge_labels's format): a model puts
            each answer into the label cards' states and fields. One ``claude -p`` call per team, on
            the plan login, by another model than the extractor's.
    sample  ``review.md``: ten teams drawn at random (fixed seed), answers beside drafted labels, for
            the author's check.
    books   ``ground_truth/``: three empty label workbooks of NARPS's own, for merge_labels.py's
            ``--*-workbook`` options and score_arms.py's ``--labels-dir``.
    check   records against what no model wrote: the smoothing width and the analysis software of
            NARPS's own tables (70 teams), and the settings read from the code of the 22 reproduced
            pipelines (``ground_truth/narps_code_settings_v1.csv``). Counts, and each difference.

Usage (from extractor_mvp/):
    python scripts/narps.py texts  --source DIR --out DIR
    python scripts/narps.py draft  --source DIR --out DIR [--only TEAM,TEAM] [--workers N]
    python scripts/narps.py sample --source DIR --out DIR
    python scripts/narps.py books  --source DIR --out DIR
    python scripts/narps.py check  --source DIR --records DIR
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import merge_labels as ml  # noqa: E402

FULL = "analysis_pipelines_full_descriptions.tsv"
DERIVED = "analysis_pipelines_derived_descriptions.tsv"
CODE_SETTINGS = REPO / "ground_truth" / "narps_code_settings_v1.csv"
MODEL = "claude-opus-5-5"
CLAUDE_BIN = os.environ.get("CLAUDE_BIN", str(Path.home() / ".local" / "bin" / "claude"))

FMRIPREP = "used_fmriprep_data"
#: The boxes read, in the form's order, with the name that leads a short answer. Left out: the
#: general and exclusion boxes, the categorised columns, and ``motion``, ``RT_modeling`` and
#: ``movement_modeling``, which hold NARPS's codes ("6", "duration", "1"), not a team's words.
BOXES: dict[str, str] = {
    "softwares": "Software",
    FMRIPREP: "The fMRIPrep-preprocessed data provided by NARPS were used",
    "preprocessing_order": "Preprocessing order",
    "brain_extraction": "Brain extraction",
    "segmentation": "Segmentation",
    "slice_time_correction": "Slice time correction",
    "motion_correction": "Motion correction",
    "gradient_distortion_correction": "Gradient distortion correction",
    "intra_subject_coreg": "Intra-subject coregistration",
    "distortion_correction": "Distortion correction",
    "inter_subject_reg": "Inter-subject registration",
    "intensity_correction": "Intensity correction",
    "intensity_normalization": "Intensity normalization",
    "noise_removal": "Noise removal",
    "volume_censoring": "Volume censoring",
    "spatial_smoothing": "Spatial smoothing",
    "preprocessing_comments": "Preprocessing comments",
    "data_submitted_to_model": "Data submitted to the model",
    "spatial_region_modeled": "Spatial region modeled",
    "independent_vars_first_level": "First-level independent variables",
    "independent_vars_higher_level": "Higher-level independent variables",
    "model_type": "Model type",
    "model_settings": "Model settings",
    "inference_contrast_effect": "Contrasts",
    "search_region": "Search region",
    "statistic_type": "Statistic type",
    "pval_computation": "P-value computation",
    "multiple_testing_correction": "Multiple testing correction",
    "comments_analysis": "Analysis comments",
}
NO_ANSWER = frozenset({"", "na", "n/a", "?", "-"})
#: An answer this short is led by its step's name.
SHORT_WORDS = 5


def paper_id(team: str) -> str:
    return f"narps_{team}"


def _tsv(path: Path) -> list[list[str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.reader(fh, delimiter="\t"))


def load_teams(source: Path) -> dict[str, dict[str, str]]:
    """Team id -> column name -> answer. The table has two header rows: the group, the column."""
    rows = _tsv(source / FULL)
    head = rows[1]
    missing = set(BOXES) - set(head)
    if missing:
        raise ValueError(f"{FULL} has no column {sorted(missing)}")
    return {r[0]: dict(zip(head, r, strict=True)) for r in rows[2:]}


def answered(answer: str) -> bool:
    return answer.strip().lower().rstrip(".") not in NO_ANSWER


def paragraph(box: str, answer: str) -> str | None:
    """One box as the text shows it; None where the team gave no answer."""
    if not answered(answer):
        return None
    text = answer.strip()
    if box == FMRIPREP or len(text.split()) <= SHORT_WORDS:
        return f"{BOXES[box]}: {text}" + ("" if text.endswith((".", "!", "?")) else ".")
    return text


def team_text(team: dict[str, str]) -> str:
    parts = [paragraph(box, team[box]) for box in BOXES]
    return "\n\n".join(p for p in parts if p) + "\n"


# --- the drafted labels -----------------------------------------------------------------------------

CARDS: dict[str, tuple[str, ...]] = {
    "smoothing": ml.SMOOTHING_FIELDS,
    "filtering": ml.FILTERING_FIELDS,
    **ml.ROW_SHEETS,
}

PROMPT = """An fMRI team described its analysis of one dataset by answering a form, box by box. Put what
the team wrote into the label cards below. The labels say what a careful reader learns from these
answers, nothing the team did not write. "(no answer)" is a box the team left empty.

The boxes and the cards do not match one to one: "noise removal" can speak to nuisance_regression,
compcor, ica_denoise and despike, "volume censoring" to scrub and despike, and a step may be described
in another box. What a team put in its first-level model is analysis: motion, tissue,
CompCor or trend covariates and the model's own high-pass filter do not fill nuisance_regression,
compcor or filtering, which are then not_reported with a note naming them. ICA cleanup alone is ica_denoise, not nuisance_regression.

Give every card at least one row. Fields are written as the team wrote them, in its own words and
units; leave a field empty when the team does not say it.

States, for every card but motion:
- reported: the step is stated with its parameters;
- partially_reported: some of the step is stated, some not;
- not_reported: nothing about the step;
- stated_not_performed: the team says the step was not done (a bare "None" or "No" in its box says so);
- deferred: attributed to a citation or a pipeline. A step fMRIPrep did in the preprocessed data that
  NARPS provided is deferred for what the team does not state itself; where the team describes the
  step (often by pasting fMRIPrep's own text), it is reported or partially reported.
Motion states:
- named_tool: a tool or method is named for the step (attribution "step"), or the team asserts the
  step and names exactly one realignment-capable package for its whole preprocessing (attribution
  "package"; a pipeline such as fMRIPrep is not a package);
- described_only: the step is stated, no tool named;
- deferred: attributed to a citation or a pipeline whose motion step the team does not describe;
- absent: no statement about it;
- stated_not_performed: the team says it was not done.
Motion attribution is "step" or "package" for named_tool, and left out for every other state.

applies_to is "all" unless a step's settings differ between parts of the data or analyses: then one row
per part, named in the team's words. software has one row per package (its key is the package's name):
reported when a version is stated, partially_reported when named without one. resting_state_feature is
for resting-state measures only.

Standing rulings:
{rulings}

Cards and their fields (the first field is the row's key):
motion: state, named_tool, attribution, quote, notes
{cards}

For each row: the state, the filled fields, a short verbatim quote from the answers (empty when nothing
is said), and a note only where a judgement was made.

The team's answers:

{answers}
"""

SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["rows"],
    "properties": {
        "rows": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["card", "key", "state", "fields", "quote", "notes"],
                "properties": {
                    "card": {"type": "string", "enum": ["motion", *CARDS]},
                    "key": {"type": "string"},
                    "state": {
                        "type": "string",
                        "enum": sorted({*ml.MOTION_STATES, *ml.SF_STATES, *ml.ROW_STATES}),
                    },
                    "fields": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["field", "value"],
                            "properties": {
                                "field": {"type": "string"},
                                "value": {"type": "string"},
                            },
                        },
                    },
                    "quote": {"type": "string"},
                    "notes": {"type": "string"},
                },
            },
        }
    },
}

#: The ruling of 2026-11-11 that a provider's step is labelled as applied gave way to "Deferred"
#: (2026-12-01, prompt_rules.PREPROCESSING_RULES), which the prompt states.
RULINGS = tuple(r for r in ml.ROW_RULINGS if not r.startswith("A step the data provider applied"))

Ask = Callable[[str], tuple[dict[str, Any], float]]


def draft_prompt(team: dict[str, str]) -> str:
    cards = "\n".join(f"{c}: {', '.join(f)}" for c, f in CARDS.items())
    answers = "\n\n".join(
        f"[{lead}]\n{team[box].strip() if answered(team[box]) else '(no answer)'}"
        for box, lead in BOXES.items()
    )
    return PROMPT.format(rulings="\n".join(f"- {r}" for r in RULINGS), cards=cards, answers=answers)


def to_labels(team_id: str, answer: dict[str, Any]) -> dict[str, Any]:
    """The answer as a labeler export. Raises ``ValueError`` for a card with no row or a field the
    card does not have; the states are checked by ``merge_labels.parse``."""
    out: dict[str, Any] = {
        "schema": ml.SCHEMA,
        "paper_id": paper_id(team_id),
        "motion": {},
        **{c: [] for c in CARDS},
    }
    for r in answer["rows"]:
        card = r["card"]
        fields = ml.MOTION_FIELDS if card == "motion" else CARDS[card]
        row = dict.fromkeys(fields, "")
        for f in r["fields"]:
            if f["field"] not in row:
                raise ValueError(f"{team_id}: {card} has no field {f['field']!r}")
            row[f["field"]] = f["value"]
        row.update(state=r["state"], quote=r["quote"], notes=r["notes"])
        if card == "motion":
            if out["motion"]:
                raise ValueError(f"{team_id}: two motion rows")
            out["motion"] = row
        else:
            row[fields[0]] = r["key"] or ("" if card == "software" else "all")
            out[card].append(row)
    empty = [c for c in ("motion", *CARDS) if not out[c]]
    if empty:
        raise ValueError(f"{team_id}: no row for {', '.join(empty)}")
    return out


def ask_claude(prompt: str) -> tuple[dict[str, Any], float]:
    """One ``claude -p`` call on the plan login: the answer and its API-equivalent cost."""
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
            cmd, input=prompt, capture_output=True, text=True, timeout=1500, cwd=empty, env=env
        )
    d = json.loads(p.stdout)
    out = d.get("structured_output")
    if d.get("is_error") or not isinstance(out, dict):
        raise RuntimeError(f"claude -p gave no labels: {str(d.get('result'))[:300]}")
    return out, float(d.get("total_cost_usd") or 0.0)


def draft_one(team_id: str, team: dict[str, str], labels: Path, ask: Ask) -> str:
    """Draft, validate and write one team's labels. A failure is reported and nothing is written."""
    dest = labels / f"{paper_id(team_id)}.labels.json"
    if dest.is_file():
        return f"{team_id}: drafted before"
    try:
        answer, cost = ask(draft_prompt(team))
        export = to_labels(team_id, answer)
        with tempfile.TemporaryDirectory() as tmp:
            trial = Path(tmp) / dest.name
            trial.write_text(json.dumps(export), encoding="utf-8")
            ml.parse(trial, ml.Outcome())
    except (ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return f"{team_id}: FAILED: {exc}"
    dest.write_text(json.dumps(export, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lost = unfound_quotes(export, team)
    return f"{team_id}: ok, ${cost:.3f}, quotes not in the answers: {len(lost)}"


def _squash(text: str) -> str:
    return re.sub(r"\W+", " ", text).strip().lower()


def unfound_quotes(export: dict[str, Any], team: dict[str, str]) -> list[str]:
    """Quotes that do not stand in the team's answers (spacing and punctuation aside; the pieces of
    a quote joined by "..." are looked for one by one)."""
    # with the names the prompt shows, which a quote may take along ("Slice time correction: None")
    source = _squash("\n".join(f"{lead}\n{team[box]}" for box, lead in BOXES.items()))
    rows = [export["motion"], *(r for c in CARDS for r in export[c])]
    return [
        r["quote"]
        for r in rows
        if any(_squash(p) not in source for p in re.split(r"\.\.\.|…|\[…\]", r["quote"]))
    ]


# --- the author's check -----------------------------------------------------------------------------

SAMPLE_SEED, SAMPLE_N = 20261222, 10


def sample(teams: list[str]) -> list[str]:
    return sorted(random.Random(SAMPLE_SEED).sample(sorted(teams), SAMPLE_N))


def review(teams: dict[str, dict[str, str]], labels: Path) -> str:
    lines = [
        "# NARPS drafted labels: ten teams to check",
        "",
        "For each team: its answers, then the labels drafted from them. Mark what is wrong.",
    ]
    for t in sample(list(teams)):
        lab = json.loads((labels / f"{paper_id(t)}.labels.json").read_text(encoding="utf-8"))
        lines += ["", f"## {t}", "", "### Answers", ""]
        for box, lead in BOXES.items():
            body = teams[t][box].strip() if answered(teams[t][box]) else "(no answer)"
            lines += [f"**{lead}:** " + " / ".join(x.strip() for x in body.splitlines()), ""]
        lines += [
            "### Labels",
            "",
            "| card | row | state | fields | notes |",
            "|---|---|---|---|---|",
        ]
        cards = [("motion", [lab["motion"]]), *((c, lab[c]) for c in CARDS)]
        for card, rows in cards:
            key = "" if card == "motion" else CARDS[card][0]
            for r in rows:
                skip = {key, "state", "quote", "notes"}
                fields = "; ".join(f"{k}: {v}" for k, v in r.items() if v and k not in skip)
                cells = [card, r.get(key, ""), r["state"], fields, r["notes"]]
                lines.append(
                    "| " + " | ".join(" ".join(c.replace("|", "/").split()) for c in cells) + " |"
                )
    return "\n".join(lines) + "\n"


def make_books(folder: Path) -> None:
    """Three empty workbooks named as the papers' own, with the sheets and columns merge_labels and
    the scorers read. Never overwrites one."""
    import openpyxl
    from make_preproc_rows_workbook import build_workbook

    folder.mkdir(parents=True, exist_ok=True)
    motion, sf = folder / ml.MOTION_XLSX.name, folder / ml.SF_XLSX.name
    for path in (motion, sf):
        if path.exists():
            raise FileExistsError(f"{path} exists; existing workbooks are never overwritten")
    build_workbook(folder / ml.ROWS_XLSX.name)
    for path, sheets in (
        (motion, {"Labels": tuple(ml.MOTION_COLUMNS.values())}),
        (sf, {"Smoothing": ml.SMOOTHING_FIELDS, "Filtering": ml.FILTERING_FIELDS}),
    ):
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        for name, columns in sheets.items():
            wb.create_sheet(name).append(["paper_id", *columns, "adjudication"])
        wb.save(path)


# --- the checks no model wrote ----------------------------------------------------------------------


def _value(record: dict[str, Any], kind: str, field: str) -> Any:
    """An extracted field's value; a list of values where the record gives one per part."""
    for s in record["preprocessing"]["steps"]:
        if s["kind"] == kind:
            e = (s.get(field) or {}).get("extraction") or {}
            if e.get("status") == "VARIED":
                return [v.get("value") for v in e.get("variants", [])]
            return e.get("value")
    return None


def _numbers(value: Any) -> set[float]:
    return {float(x) for x in re.findall(r"\d+(?:\.\d+)?", json.dumps(value))} if value else set()


def compare(want: str, got: set[float]) -> str:
    """``want`` is a number or "" (the source gives none)."""
    if not want:
        return "neither" if not got else "only the record"
    if not got:
        return "record has no value"
    return "same" if float(want) in got else "different"


#: NARPS's ``func_fwhm`` holds, for three teams, a smoothing of contrast or t maps, which is not
#: smoothing of the time series (ruling of 2026-11-15). Their boxes: X1Y5 smoothed the series by 3 mm
#: (5 combines it with 4 mm on the maps); 0C7Q and 3TR7 smoothed only maps.
SERIES_WIDTH = {"X1Y5": "3", "0C7Q": "", "3TR7": ""}

MOTION_COUNT = {"6param": 6.0, "12param": 12.0, "friston24": 24.0, "volterra": 24.0, "none": 0.0}


def _motion_count(record: dict[str, Any]) -> set[float]:
    v = _value(record, "nuisance_regression", "motion_expansion")
    terms = [t for t in (v if isinstance(v, list) else [v]) if isinstance(t, dict)]
    return {MOTION_COUNT[t["resolved"]] for t in terms if t.get("resolved") in MOTION_COUNT}


def _software(record: dict[str, Any]) -> str:
    out = []
    for m in record["preprocessing"].get("software_mentions") or []:
        v = (m.get("extraction") or {}).get("value") or {}
        out.append(f"{v.get('name') or ''} {v.get('version') or ''}")
    return _squash(" ; ".join(out))


def check(source: Path, records: Path) -> str:
    teams = load_teams(source)
    derived = _tsv(source / DERIVED)
    fwhm = {r[0]: dict(zip(derived[0], r, strict=True))["func_fwhm"] for r in derived[1:]}
    with CODE_SETTINGS.open(newline="", encoding="utf-8") as fh:
        code = {r["team"]: r for r in csv.DictReader(fh)}
    counts: dict[str, Counter[str]] = {}
    diffs: list[str] = []

    def note(what: str, team: str, want: str, got: Any, verdict: str) -> None:
        counts.setdefault(what, Counter())[verdict] += 1
        if verdict not in ("same", "neither"):
            diffs.append(f"| {what} | {team} | {want or '-'} | {got or '-'} | {verdict} |")

    for t, team in teams.items():
        f = records / "papers" / f"{paper_id(t)}.json"
        if not f.is_file():
            counts.setdefault("records", Counter())["missing"] += 1
            continue
        rec = json.loads(f.read_text(encoding="utf-8"))
        if "preprocessing" not in rec:
            counts.setdefault("records", Counter())["no preprocessing"] += 1
            continue
        width = _numbers(_value(rec, "spatial_smoothing", "fwhm_mm"))
        want = SERIES_WIDTH.get(t, "" if fwhm[t] == "n/a" else fwhm[t])
        note("smoothing width, NARPS table", t, want, sorted(width), compare(want, width))
        named = _software(rec)
        for sw in filter(None, (x.strip() for x in team["analysis_SW_with_version"].split(","))):
            if sw == "Other":
                continue
            pieces = _squash(re.sub(r"(?<=[A-Za-z])(?=\d)", " ", sw)).split(" ", 1)
            spaced = _squash(re.sub(r"(?<=[a-z])(?=\d)", " ", named))
            if pieces[0] not in spaced:
                verdict = "record has no value"
            else:
                verdict = "same" if len(pieces) == 1 or pieces[1] in spaced else "different"
            note("analysis software and version, NARPS table", t, sw, named, verdict)
        if t in code:
            c = code[t]
            cut = (
                _value(rec, "temporal_filtering", "cutoff"),
                _value(rec, "temporal_filtering", "low_hz"),
            )
            seconds = _numbers(cut) | {round(1 / x) for x in _numbers(cut) if 0 < x < 1}
            note(
                "smoothing width, code",
                t,
                c["fwhm_mm"],
                sorted(width),
                compare(c["fwhm_mm"], width),
            )
            note("high-pass, code (s)", t, c["highpass_s"], sorted(seconds),
                 compare(c["highpass_s"], seconds))  # fmt: skip
            motion = _motion_count(rec)
            wanted = "" if c["motion_regressors"] == "0" else c["motion_regressors"]
            note(
                "motion regressors, code",
                t,
                wanted,
                sorted(motion),
                compare(wanted, motion - {0.0}),
            )
    lines = ["# NARPS records against what no model wrote", "", "| check | counts |", "|---|---|"]
    lines += [
        f"| {w} | {', '.join(f'{k} {n}' for k, n in sorted(c.items()))} |"
        for w, c in counts.items()
    ]
    lines += ["", "| check | team | source | record | verdict |", "|---|---|---|---|---|", *diffs]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    ap.add_argument("what", choices=("texts", "draft", "sample", "books", "check"))
    ap.add_argument("--source", type=Path, required=True, help="folder of the two NARPS tables")
    ap.add_argument("--out", type=Path, help="folder of texts/, labels/, ground_truth/")
    ap.add_argument("--records", type=Path, help="check: the arm, a folder holding papers/")
    ap.add_argument("--only", default="", help="draft: these teams, comma-separated")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    if a.what == "check":
        if a.records is None:
            ap.error("check needs --records")
        print(check(a.source, a.records), end="")
        return 0
    if a.out is None:
        ap.error(f"{a.what} needs --out")
    if a.what == "books":
        make_books(a.out / "ground_truth")
        return 0
    teams = load_teams(a.source)
    if a.what == "texts":
        (a.out / "texts").mkdir(parents=True, exist_ok=True)
        for t, team in teams.items():
            (a.out / "texts" / f"{paper_id(t)}.txt").write_text(team_text(team), encoding="utf-8")
        print(f"{len(teams)} texts")
        return 0
    labels = a.out / "labels"
    if a.what == "sample":
        (a.out / "review.md").write_text(review(teams, labels), encoding="utf-8")
        print(", ".join(sample(list(teams))))
        return 0
    labels.mkdir(parents=True, exist_ok=True)
    only = [t for t in a.only.split(",") if t] or list(teams)
    failed = 0
    with ThreadPoolExecutor(a.workers) as pool:
        for line in pool.map(lambda t: draft_one(t, teams[t], labels, ask_claude), only):
            failed += "FAILED" in line
            print(line, flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

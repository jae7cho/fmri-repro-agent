"""One paper through the whole current setup, every model call metered (2026-11-05, fix 2 of the
author's list after stress_v1).

``aespa-report`` ran :func:`batch.process_paper` only: the first hop, the checking pass and the KB
inference arm, with no citation hop, no software scan, no data-release call and no record of what
the calls cost. The stress run of 2026-11-04 needed a scratchpad harness to do the rest; this module
is that harness, moved into the package and retired from the scratchpad.

:func:`run_paper` runs, in order:

1. :func:`batch.process_paper` with one metered client (the fMRI gate, the four extraction calls, the
   checking pass) -- every call it makes goes through the client it is given;
2. the citation hop (:func:`citation_hop.run_hop`) once per distinct reference a field defers to,
   for paper targets, against ``corpus_dirs`` (a supplement is read with the paper, fix 4);
3. call R (:func:`citation_hop.extract_data_release`) on the paper;
4. the KB software scan and its one question per mention (:mod:`software_scan`);
5. the resolution call (:mod:`resolution_call`, 2026-11-09) and, since 2026-12-07, the per-dataset
   call (:mod:`dataset_steps`) on the paper with its supplement;
6. the report, rendered with the hop section.

Every attempt of every call is one entry of ``calls`` (:class:`citation_hop.CallMeter`): its label,
attempt number within the label, wall time, tokens, cost, finish reason and parse error. A retry is
an attempt above 1. A paper the fMRI gate stops, or one with no extraction, ends after step 1.
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from extractor_mvp.batch import PaperResult, process_paper
from extractor_mvp.citation_hop import CallMeter, extract_data_release, json_safe, run_hop
from extractor_mvp.methods_finder import MethodsSlice
from extractor_mvp.pdf_loader import load_pdf_text, reflow_one_word_lines
from extractor_mvp.render import to_report
from extractor_mvp.software_scan import ask_uses, scan, tool_list

#: The deferral targets the citation hop takes (Fork E, DESIGN_citation_hop.md). Not "supplement"
#: since fix 4 (2026-11-05): "see Supplementary Material" is not a citation, and the paper's own
#: supplement is read with the paper or reported as not read (batch.load_supplement).
HOP_KINDS: tuple[str, ...] = ("paper",)


@dataclass
class FullResult:
    """What :func:`run_paper` produced. ``record`` is the paper JSON (as ``run_batch`` writes it)
    plus ``second_hop``, ``data_release``, ``software_mentions``, ``citing_software``, ``hop_errors``
    and ``run`` (the per-call log and its totals)."""

    paper_id: str
    status: str
    report: str | None
    record: dict[str, Any] | None
    calls: list[dict[str, Any]] = field(default_factory=list)
    wall_s: float = 0.0
    first: PaperResult | None = None

    @property
    def cost_usd(self) -> float | None:
        costs = [c.get("cost_usd") for c in self.calls]
        return None if any(c is None for c in costs) else round(sum(costs), 4)  # type: ignore[arg-type]

    @property
    def retries(self) -> int:
        return sum(1 for c in self.calls if int(c.get("attempt") or 1) > 1)


def run_totals(calls: list[dict[str, Any]], wall_s: float) -> dict[str, Any]:
    costs = [c.get("cost_usd") for c in calls]
    return {
        "wall_s": round(wall_s, 1),
        "n_calls": len(calls),
        "retries": sum(1 for c in calls if int(c.get("attempt") or 1) > 1),
        "parse_errors": sum(1 for c in calls if c.get("parse_error")),
        "cost_usd": None if any(c is None for c in costs) else round(sum(costs), 4),  # type: ignore[arg-type]
    }


def run_paper(
    paper_id: str,
    pdf: Path,
    model: str,
    corpus_dirs: list[Path],
    *,
    meter: CallMeter | None = None,
) -> FullResult:
    """The whole setup for one PDF. Never raises for a bad paper (``process_paper``'s contract); a
    hop that raises is recorded in ``hop_errors`` and the rest runs."""
    meter = meter or CallMeter()
    meter.label = ""  # the first hop's calls are labelled by their response model
    t0 = time.perf_counter()
    try:
        first = process_paper(paper_id, pdf, model, client=meter.client())
    except BaseException:
        # a code defect escapes process_paper by design (batch._CODE_DEFECTS); the calls it made were
        # billed, so their totals are said before it goes (2026-11-05, after two such crashes)
        totals = run_totals(meter.calls, time.perf_counter() - t0)
        print(f"{paper_id}: crashed; calls made before the crash: {totals}", file=sys.stderr)
        raise
    record: dict[str, Any] | None = None
    if first.extraction_json is not None:
        record = {
            "paper_id": paper_id,
            "path": str(pdf),
            "status": first.status,
            **first.extraction_json,
        }
    if record is None or "preprocessing" not in record:
        wall = time.perf_counter() - t0
        if record is not None:
            record["run"] = {**run_totals(meter.calls, wall), "calls": meter.calls}
        return FullResult(
            paper_id, first.status, first.report, record, meter.calls, round(wall, 1), first
        )

    from fmri_repro.spec.migrations import parse_any_version

    prep = parse_any_version(record["preprocessing"])
    # the same text layer the extraction read (2026-11-06: pypdf or GROBID, batch.load_text)
    from extractor_mvp.batch import load_text

    citing_text, parser, _source = load_text(pdf)
    # the same text the extraction read (2026-11-05, third round, item 4)
    citing_text, _reflow = reflow_one_word_lines(citing_text)
    # the hop's reference list (the author's answer of 2026-11-06): GROBID text leaves out
    # <listBibl>, so a hop on GROBID text reads the reference list from the same PDF's pypdf text
    reference_text = citing_text
    record["hop_reference_list_source"] = "pypdf"
    # item 4 of 2026-11-09: on GROBID text a deferral's targets are read through the TEI's
    # <ref target="#bNN"> to its <biblStruct> (the supplement's TEI too: a deferral there cites the
    # supplement's own list); the pypdf reference list stays the fallback
    teis: list[tuple[str, bytes]] = []
    record["hop_tei"] = {}
    if parser == "grobid":
        reference_text = reflow_one_word_lines(load_pdf_text(pdf)[0])[0]
    from extractor_mvp.grobid_source import GrobidUnavailableError, cached_tei

    supp = record.get("supplement") or {}
    for label, tei_pdf, prov in (
        ("paper", str(pdf), _source if parser == "grobid" else {}),
        ("supplement", supp.get("path") if supp.get("read") else None, supp.get("text_source")),
    ):
        source = str((prov or {}).get("text_source") or "")
        if not tei_pdf or not source.startswith("grobid-"):
            continue
        try:  # the TEI the extraction read, from GROBID's cache (no server call)
            teis.append((label, cached_tei(Path(tei_pdf), source)))
            record["hop_tei"][label] = source
        except GrobidUnavailableError as exc:
            record["hop_tei"][label] = f"unavailable: {exc}"[:300]
    record["hop_reference_list"] = reference_list_record(reference_text, teis)
    refs: list[str] = []
    sentences: dict[str, list[str]] = {}
    for d in record.get("deferred_fields") or []:
        if d.get("target_kind") in HOP_KINDS:
            if d.get("ref_string") not in refs:
                refs.append(d["ref_string"])
            sentence = d.get("deferral_sentence")
            if sentence and sentence not in sentences.setdefault(d["ref_string"], []):
                sentences[d["ref_string"]].append(sentence)
    hops: list[dict[str, Any]] = []
    hop_errors: list[dict[str, Any]] = []
    # 2026-11-09 (the author's item 3): every citation a deferred step is handed to, across the
    # paper and its supplement, not only the one the extraction recorded
    from extractor_mvp.citation_hop import step_citations

    step_fields: dict[str, list[str]] = {}
    for d in record.get("deferred_fields") or []:
        if d.get("target_kind") in HOP_KINDS:
            step_fields.setdefault(str(d["field"]).split(".", 1)[0], []).append(str(d["field"]))
    extra = [
        (marker, sentence, step_fields[kind])
        for _label, kind, marker, sentence in step_citations(teis, list(step_fields))
        if marker not in refs
    ]
    record["step_citations"] = [{"ref": m, "fields": f} for m, _s, f in extra]
    for marker, sentence, fields in extra:
        try:
            hops.extend(
                run_hop(
                    reference_text,
                    prep,
                    marker,
                    corpus_dirs,
                    model,
                    verifier=record.get("verifier"),
                    meter=meter,
                    teis=teis,
                    deferral_sentences=[sentence],
                    cache_dir=pdf.parent,
                    step_fields=fields,
                )
            )
        except Exception as exc:  # a hop never costs the paper its report
            hop_errors.append({"ref": marker, "error": f"{type(exc).__name__}: {exc}"[:500]})
    for ref in refs:
        try:
            hops.extend(
                run_hop(
                    reference_text,
                    prep,
                    ref,
                    corpus_dirs,
                    model,
                    verifier=record.get("verifier"),
                    meter=meter,
                    teis=teis,
                    deferral_sentences=sentences.get(ref, []),
                    # 2026-11-09: a cited paper's Europe PMC full text is cached beside this paper
                    cache_dir=pdf.parent,
                )
            )
        except Exception as exc:  # a hop never costs the paper its report
            hop_errors.append({"ref": ref, "error": f"{type(exc).__name__}: {exc}"[:500]})
    release = extract_data_release(
        citing_text, model, client=meter.client(), meter=meter, text_source=parser
    )
    try:
        uses = ask_uses(scan(json_safe(citing_text)), model, client=meter.client(), meter=meter)
    except Exception as exc:
        uses = []
        hop_errors.append({"ref": "software_scan", "error": f"{type(exc).__name__}: {exc}"[:500]})
    software = tool_list(uses)
    record.update(
        second_hop=hops,
        hop_errors=hop_errors,
        data_release=release,
        software_mentions=uses,
        citing_software=software,
    )
    # pre-rerun item 4 (2026-11-11): a deferral whose cited source the hop could not open says so
    from extractor_mvp.citation_hop import mark_unopened_deferrals

    record["deferrals_unopened"] = mark_unopened_deferrals(record)
    # 2026-11-09 (the author's item 3): fields the data provider applied to a released dataset
    from extractor_mvp.provider_applied import provider_applied

    record["applied_by"] = provider_applied(record)
    # 2026-11-09 (the author's item 1): the resolution call, after the software scan and call R, with
    # their answers as inputs; replaces the lookup-based motion inference
    apply_resolution(record, prep, citing_text, model, client=meter.client(), meter=meter)
    # 2026-12-07 (the author: "let's first fix the multi dataset issue"): who applied each step, per
    # dataset, over the paper and its supplement; beside the schema, in the record's own key
    record["dataset_steps"] = dataset_steps_for(pdf, citing_text, model, meter=meter)
    report: str | None
    try:
        report = render_record(record)
    except Exception as exc:  # recorded, as process_paper records its own render failure
        report = None
        record["render_error"] = f"{type(exc).__name__}: {exc}"[:500]
    wall = time.perf_counter() - t0
    record["run"] = {**run_totals(meter.calls, wall), "calls": meter.calls}
    return FullResult(paper_id, first.status, report, record, meter.calls, round(wall, 1), first)


def reference_list_record(reference_text: str, teis: list[tuple[str, bytes]]) -> dict[str, Any]:
    """Where the hop's reference list came from (pre-rerun item 5, 2026-11-11): GROBID's listBibl
    entry count for the paper's TEI (None without one), whether it was empty, and the pypdf list the
    marker text is matched against, with how its start was found ("heading", "numbered_run" when no
    heading survives the text layer, or None). A ref the TEI cannot resolve -- an empty listBibl
    among the reasons -- is matched against the pypdf list."""
    from extractor_mvp.citation_hop import parse_reference_list, reference_section_start
    from extractor_mvp.grobid_source import bibliography

    tei = next((t for label, t in teis if label == "paper"), None)
    n_bibl: int | None = None
    if tei is not None:
        try:
            n_bibl = len(bibliography(tei))
        except Exception:  # an unreadable TEI is recorded as no count
            n_bibl = None
    found = reference_section_start(reference_text)
    return {
        "grobid_listbibl_entries": n_bibl,
        "grobid_listbibl_empty": None if n_bibl is None else n_bibl == 0,
        "markers_matched_against": "pypdf",
        "pypdf_entries": len(parse_reference_list(reference_text)),
        "pypdf_found_by": found[1] if found else None,
    }


def apply_resolution(
    record: dict[str, Any], prep: Any, text: str, model: str, *, client: Any, meter: Any = None
) -> dict[str, Any]:
    """Run the resolution call on a record and store it (``record["resolution"]``). A KB-confirmed
    realignment program fills a MISSING or DEFERRED motion method's inference arm, written into the
    stored dump's motion step only (the other spans keep their stored translations)."""
    from extractor_mvp.resolution_call import fill_method_arm, run_resolution

    resolution = run_resolution(record, prep, text, model, client=client, meter=meter)
    record["resolution"] = resolution
    if resolution.get("status") == "ok":
        prep = fill_method_arm(prep, resolution)
        step = next(
            (s for s in prep.steps if getattr(s, "kind", None) == "motion_correction"), None
        )
        for dumped in record["preprocessing"].get("steps", []):
            if step is not None and dumped.get("kind") == "motion_correction":
                dumped["method"]["inference"] = step.method.inference.model_dump(mode="json")
    return resolution


def dataset_steps_for(pdf: Path, citing_text: str, model: str, *, meter: Any) -> dict[str, Any]:
    """The per-dataset call (``dataset_steps``) on the paper's text with its supplement, as the
    extraction reads them. Never raises."""
    from extractor_mvp.batch import load_supplement, supplement_marker
    from extractor_mvp.dataset_steps import run_dataset_steps

    text = citing_text
    try:
        supp, supp_text = load_supplement(pdf)
    except Exception:  # a supplement that cannot be read leaves the paper's own text
        supp, supp_text = {}, ""
    if supp_text:
        text += supplement_marker(Path(str(supp.get("path"))).name) + supp_text
    return run_dataset_steps(text, model, client=meter.client(), meter=meter)


def render_record(record: dict[str, Any]) -> str:
    """The report from a stored full record (no model call): the first hop's record and, when
    present, the hop section's inputs. ``scripts/rerender_reports.py`` renders the same way."""
    if record.get("status") == "not_fmri":
        from extractor_mvp.fmri_gate import to_not_fmri_report

        stopped: str = to_not_fmri_report(record["paper_id"], record["fmri_gate"])
        return stopped
    from fmri_repro.spec.migrations import parse_any_version

    prep = parse_any_version(record["preprocessing"])
    extra: dict[str, Any] = {}
    if record.get("multiple_pipelines") is not None:
        extra["multiple_pipelines"] = record["multiple_pipelines"]
    if record.get("verifier") is not None:
        extra["verifier"] = record["verifier"]
    rec = record.get("motion_inference")
    # 2026-11-09 (item 1): a record with a resolution call renders that instead of the lookup-based
    # motion inference it may still carry from an earlier run
    if isinstance(rec, dict) and record.get("resolution") is None:
        extra["motion_inference"] = SimpleNamespace(**rec)
    for key in ("second_hop", "data_release", "citing_software", "supplement", "resolution"):
        if key in record:
            extra[key] = record[key]
    # 2026-11-09 (item 2): checker-supplied values, derived from the stored record (no model call)
    from extractor_mvp.rechecks import checker_supplied

    extra["checker_supplied"] = checker_supplied(record)
    methods = MethodsSlice(text="", **record["methods"])
    report: str = to_report(prep, source=record["paper_id"], methods_slice=methods, **extra)
    # 2026-11-09 (the author's request): the reconstructed preprocessing, appended after every
    # existing section so those sections render byte for byte as before
    from extractor_mvp.dataset_steps import dataset_steps_block
    from extractor_mvp.pseudocode import report_block
    from extractor_mvp.render import resting_state_block

    # 2026-12-07: the per-dataset answers go last, so every earlier section renders as before
    return report + resting_state_block(record) + report_block(record) + dataset_steps_block(record)

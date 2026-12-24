"""COBIDAS D.3 (Preprocessing) coverage registry + predicate — emitter-side, pure.

Grounds the ``not covered by extractor`` figure in the actual standard: COBIDAS Report
v1.0 (2016-05-19), Table D.3 "Preprocessing Reporting" (pp. 53-58), transcribed verbatim.

Two facts from the source drive the design:

1. ``Mandatory = Y`` means "reporting is mandatory *if the step was performed*." Almost
   every row is phrased conditionally ("If performed, report:", "if not already performed
   by scanner", "Use of any ...") or with a bare "Report:". Silence on a conditional row is
   therefore NOT a COBIDAS violation — the standard cannot distinguish "didn't do it" from
   "did it, didn't say." So we claim non-compliance ONLY where the language is unconditional.
2. Exactly one row is unconditional: **Software** — "For each software used, be sure to
   include version and revision number." (Software *citation* / URL / RRID is ``N``.)

This module never touches ``_assemble`` or the schema. Step *presence* in ``_assemble`` is a
hardcoded 7-step list carrying no information; coverage is computed here, over the standard,
from extraction-arm state only.
"""

from __future__ import annotations

import dataclasses
import re
from typing import Any

# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class CobidasRow:
    """One COBIDAS D.3 preprocessing row.

    ``spec_kinds`` are the ReplicationSpec ``PreprocStep`` *kind* values (NOT the
    ``cobidas_row`` ClassVars, which are not 1:1 with D.3) whose extraction-arm state
    determines whether this row is addressed. The ``software`` row is special: it maps to
    ``base_pipeline.version`` rather than a step kind, so its ``spec_kinds`` is empty.
    """

    row_id: str
    d3_aspect: str  # verbatim D.3 aspect title
    mandatory: bool
    unconditional: bool  # True only when D.3's language is an unconditional obligation
    spec_kinds: tuple[str, ...]


#: The 16 D.3 rows in scope for an fMRI-preprocessing protocol, in D.3 order.
#: 14 mandatory; ``software`` is the only unconditional row.
COBIDAS_D3_ROWS: tuple[CobidasRow, ...] = (
    CobidasRow("software", "Software", True, True, ()),
    CobidasRow("software_citation", "Software citation", False, False, ()),
    CobidasRow("t1_stabilization", "T1 stabilization", True, False, ("nonsteadystate_removal",)),
    CobidasRow("brain_extraction", "Brain extraction", True, False, ("brain_extraction",)),
    CobidasRow("segmentation", "Segmentation", True, False, ("segmentation",)),
    CobidasRow(
        "slice_time_correction", "Slice time correction", True, False, ("slice_time_correction",)
    ),
    CobidasRow("motion_correction", "Motion correction", True, False, ("motion_correction",)),
    CobidasRow(
        "gradient_distortion_correction",
        "Gradient distortion correction",
        True,
        False,
        ("distortion_correction",),
    ),
    CobidasRow(
        "distortion_correction", "Distortion correction", True, False, ("distortion_correction",)
    ),
    CobidasRow(
        "coregistration",
        "Function-structure (intra-subject) coregistration",
        True,
        False,
        ("coregistration",),
    ),
    CobidasRow(
        "intersubject_registration",
        "Intersubject registration",
        True,
        False,
        ("spatial_normalization", "surface_projection"),
    ),
    CobidasRow(
        "intensity_correction", "Intensity correction", True, False, ("intensity_correction",)
    ),
    CobidasRow(
        "intensity_normalization",
        "Intensity normalization",
        False,
        False,
        ("intensity_normalization",),
    ),
    CobidasRow(
        "artifact_structured_noise_removal",
        "Artifact and structured noise removal",
        True,
        False,
        ("ica_denoise", "compcor", "nuisance_regression"),
    ),
    CobidasRow("volume_censoring", "Volume censoring", True, False, ("despike", "scrub")),
    CobidasRow("spatial_smoothing", "Spatial smoothing", True, False, ("spatial_smoothing",)),
)

#: AESPA step kinds with no D.3 row; never counted in the coverage denominator.
DIVERGENCE_KINDS: tuple[str, ...] = ("temporal_filtering", "temporal_standardization")

#: D.3 rows deliberately out of scope for a *preprocessing* protocol. Recorded, not hidden.
EXCLUDED_D3_ROWS: tuple[str, ...] = (
    "Diffusion: Distortion correction",
    "Diffusion: Eddy current correction",
    "Diffusion: Motion correction",
    "Diffusion: Gradient direction reorientation",
    "Perfusion: Motion correction",
    "Perfusion: Label/control subtraction",
    "Resting state fMRI feature",
    "Quality control reports",
)

_ADDRESSING_STATUSES = frozenset({"EXTRACTED", "DEFERRED_TO_CITATION"})
_UNTARGETED_REASON = "not_targeted_by_mvp"

#: Rows that can be partially reported, and the fields that decide it, per kind (the author's
#: rulings of 2026-11-24). A row is partially reported when a kind is stated and one of its fields
#: here is not (reason ``not_stated_in_text``). A field the extractor never targets, or found but
#: could not use or verify (``value_not_in_literal``, a quote failure), is not counted as unstated.
#: How a kind counts as stated differs by row (:data:`_PARTIAL_TRIGGER`):
#:
#: * ``intersubject_registration`` ("over extracted fields"): the kind states one of these fields
#:   (target_space, resolution_mm and, since call S asks them (D4, 2026-11-26, the author's ruling
#:   C2), method and warp; surface_registration and target_surface).
#: * ``slice_time_correction`` ("reference + interpolation", COBIDAS's two parameters): the step is
#:   stated (any of its fields reported), and not stated as not performed.
#: * ``coregistration`` ("transform + cost_function", COBIDAS's ask: degrees of freedom and cost
#:   function): the step is stated, as for slice time correction.
#: * ``nuisance_regression``, ``segmentation``, ``scrub``, ``ica_denoise`` (2026-12-01, D.3's asks;
#:   see the comment below): the step is stated, as for slice time correction. An item D.3 asks
#:   only in a case counts only in that case (:data:`_PARTIAL_WHEN`).
PARTIAL_FIELDS: dict[str, dict[str, tuple[str, ...]]] = {
    "intersubject_registration": {
        "spatial_normalization": ("target_space", "resolution_mm", "method", "warp"),
        "surface_projection": ("surface_registration", "target_surface"),
    },
    "slice_time_correction": {"slice_time_correction": ("reference", "interpolation")},
    "coregistration": {"coregistration": ("transform", "cost_function")},
    # 2026-12-01, the author's ruling ("the states follow COBIDAS": reported when the paper gives
    # what D.3 asks for the step, partially reported when it is performed and an asked item is
    # missing) and go-ahead on these four steps. The items are D.3's asks as the prompts quote them;
    # the step's tool name is not one, as for coregistration. Read through ``kind_state``; of these
    # only segmentation is also a D.3 report row.
    # Nuisance regression: the regressors; tissue type and signal definition; physiological
    # regressors' number. Motion expansion is left out: D.3 asks it only for motion regressors, and
    # no field says whether a paper used any (silchenko_2023 regresses tissue signals alone).
    "nuisance_regression": {
        "nuisance_regression": (
            "regressor_list",
            "tissue_definition",
            "tissue_signal_definition",
            "physio_n_regressors",
        )
    },
    # Segmentation: "method used to extract gray, white, CSF and other tissue classes".
    "segmentation": {"segmentation": ("method",)},
    # Scrubbing: criteria (threshold), censoring or interpolation, and if interpolation the method.
    "scrub": {"scrub": ("criterion", "threshold", "remediation", "interpolation_method")},
    # ICA denoising: the method's name (ICA-FIX, ICA-AROMA) is D.3's ask.
    "ica_denoise": {"ica_denoise": ("method",)},
}
_PARTIAL_TRIGGER: dict[str, str] = {
    "intersubject_registration": "listed_field",
    "slice_time_correction": "step",
    "coregistration": "step",
    "nuisance_regression": "step",
    "segmentation": "step",
    "scrub": "step",
    "ica_denoise": "step",
}
#: Items D.3 asks only in a case: the field decides only when its gate field is extracted and the
#: gate's terms pass the test (2026-12-01; D.3's "for each type" and "if interpolation").
_PARTIAL_WHEN: dict[str, tuple[str, Any]] = {
    "nuisance_regression.tissue_definition": ("nuisance_regression.tissue_regressors", bool),
    "nuisance_regression.tissue_signal_definition": (
        "nuisance_regression.tissue_regressors",
        bool,
    ),
    "nuisance_regression.physio_n_regressors": (
        "nuisance_regression.physio_regressors",
        lambda terms: bool(terms - {"none"}),
    ),
    "scrub.interpolation_method": ("scrub.remediation", lambda terms: "interpolate" in terms),
}
_NOT_STATED_REASON = "not_stated_in_text"


def _terms(value: Any) -> set[str]:
    """The resolved terms of a field value (a term, a list of terms, or plain strings)."""
    items = value if isinstance(value, list | tuple) else [value]
    return {str(getattr(v, "resolved", None) or v) for v in items if v is not None}


def _item_asked(path: str, by_path: dict[str, Any]) -> bool:
    """Whether D.3 asks ``path`` on this record (:data:`_PARTIAL_WHEN`); unconditional items are."""
    if path not in _PARTIAL_WHEN:
        return True
    gate_path, test = _PARTIAL_WHEN[path]
    gate = by_path.get(gate_path)
    if gate is None or gate.extraction_status != "EXTRACTED":
        return False
    return bool(test(_terms(gate.value)))


def _kind_stated(row_id: str, kind_rows: list[Any], listed: list[Any]) -> bool:
    if _PARTIAL_TRIGGER[row_id] == "listed_field":
        return any(_status(r) in _ADDRESSING_STATUSES for r in listed)
    if any(
        r.path.endswith(".performed") and _status(r) == "EXTRACTED" and r.value is False
        for r in kind_rows
    ):
        return False  # performed: no is its own state, never partial
    return any(_status(r) in _ADDRESSING_STATUSES for r in kind_rows)


def partial_unstated(row_id: str, mapped: list[Any]) -> list[str]:
    """The :data:`PARTIAL_FIELDS` paths of ``row_id`` the paper does not state, in kinds that are
    stated; empty when the row is not partially reported (or has no partial rule)."""
    out: list[str] = []
    for kind, fields in PARTIAL_FIELDS.get(row_id, {}).items():
        kind_rows = [r for r in mapped if r.group == kind]
        by_path = {r.path: r for r in kind_rows}
        listed = [by_path[f"{kind}.{f}"] for f in fields if f"{kind}.{f}" in by_path]
        if not _kind_stated(row_id, kind_rows, listed):
            continue
        out += [
            r.path
            for r in listed
            if r.extraction_status == "MISSING_FROM_PAPER"
            and _gap_base(r.left_missing_reason) == _NOT_STATED_REASON
            and _item_asked(r.path, by_path)
        ]
    return out


#: Base gap reasons meaning "the extractor LOOKED, found something, and could not verify it" — as
#: opposed to "looked and found nothing". Ruled 2026-10-01
#: (docs/design/DELTA_base_pipeline_diagnostic.md §4a): these make the Software row NOT covered, on
#: the same reasoning :func:`_software_coverage` already applies to ``NotApplicable`` below — the
#: tool cannot say what the paper reported, so silence is the honest output rather than an
#: unconditional accusation produced by a span resolver.
#:
#: Compared on the BASE (prefix before the first ``:``), so a suffixed reason carrying the
#: resolver's own failure_reason matches. Deliberately NOT a check on the condition: the reason is
#: read, never re-derived, which is the whole payoff of the diagnostic landing.
#: MEMBERSHIP CRITERION, ruled 2026-10-19 (docs/design/DELTA_conditional_row_unverifiable.md):
#: this set holds GAP reasons only — reasons that sit on a field whose ``extraction_status`` is
#: neither ``EXTRACTED`` nor ``DEFERRED_TO_CITATION``. Everything else is out, however it reads in
#: prose. Two consequences worth keeping in view:
#:
#: * For a step row the criterion is self-enforcing: step 1 of the precedence in
#:   :func:`assess_coverage` consumes every EXTRACTED/DEFERRED field, so a deferral-only base can
#:   never be consulted at step 2. Admitting one would add a member that cannot fire.
#: * :func:`_software_coverage` has NO such guard — it reads ``base_pipeline``'s reason on a row
#:   that may be DEFERRED_TO_CITATION. Admitting a deferral-only base there DOES change output:
#:   measured, it would move viduarre_2017, whose base_pipeline is DEFERRED_TO_CITATION with reason
#:   ``citation_shaped_name_value_unsupported``. That base and ``deferred_to_citation`` are therefore
#:   excluded; both are already in ``test_render._UNREACHABLE_REASON_BASES``.
#:
#: ``field_not_in_schema_version`` is excluded for the opposite reason: migrations.py builds it with
#: empty ``searched_terms`` and ``sections_searched``, i.e. the extractor never looked, so it is the
#: UNTARGETED case and "unverifiable" would be false of it.
_UNVERIFIABLE_GAP_BASES = frozenset(
    {
        "extraction_quote_unresolved",
        "base_pipeline_value_unsupported",
        "deferral_quote_unresolved",
        # The extractor returned a value with no supporting quote at all — nothing was validated.
        "extraction_quote_missing",
        # The KB could not resolve which version applies (kb_client/base_pipeline.py). Reaches only
        # base_pipeline.VERSION and step fields, never the base_pipeline field, so it cannot alter
        # _software_coverage — by construction, not by corpus.
        "kb_ambiguous",
        # The two motion post-check reasons, DELTA_value_in_quote_motion.md §4 (2026-10-26). Both
        # sit on a MissingFromPaper field whose quote RESOLVED: the extractor looked, found a
        # value, and could not credit it -- either the quoted sentence does not state it, or the
        # tool it names belongs to D.3's structured-noise row. Ruled in deliberately: left out,
        # derosa's motion row would render "not reported" while the paper asserts the operation.
        "motion_value_unsupported_by_quote",
        "motion_value_routed_structured_noise",
        # The step-field quote-support check (quote_support.py, DELTA_value_in_quote_step_fields.md
        # §5 ruling 6, 2026-10-26): the span resolved and no alias of the value is in it. Same
        # judgement as base_pipeline_value_unsupported, on the seven targeted step fields.
        "value_unsupported_by_quote",
        # A ``performed`` the model returned as deferred, coerced by the post-check (2026-10-29): the
        # extractor looked, got a deferral it cannot credit for this field. Not a claim the paper
        # is silent.
        "performed_cannot_defer",
        # An intensity convention that only names the operation ("normalization"), coerced by the
        # post-check of 2026-11-02: the quoted sentence asserts the operation, so "not reported"
        # would be false of the row -- the same reason the motion reasons are in.
        "operation_word_not_value",
        # DESIGN_applies_to.md (2026-11-11). A VARIED field whose weakest variant names a part in
        # words its sentences do not contain counts as a gap with this reason (fork D1): the paper
        # stated values, the extractor could not tie one to its part. And a varied answer none of
        # whose variants checked: the extractor looked and could not credit what it found.
        "applies_to_unverified",
        "varied_no_variant_checked",
    }
)


def _status(r: Any) -> str | None:
    """A flattened row's extraction status as coverage reads it: a VARIED field counts under its
    weakest variant (fork D1, DESIGN_applies_to.md §4), so a D.3 row is addressed by it only when
    every variant is (``render.FieldRow.coverage_status``)."""
    status: str | None = getattr(r, "coverage_status", r.extraction_status)
    return status


def _gap_base(reason: str | None) -> str:
    """The base of a LeftMissing reason — the prefix before the first ``:``.

    Mirrors ``render._reason_base`` but takes the string, not a FieldRow: this module must not
    import render (render imports it), and the suffix convention is shared.
    """
    return (reason or "").split(":", 1)[0]


# ---------------------------------------------------------------------------
# Predicate
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class RowCoverage:
    row: CobidasRow
    addressed: bool  # >=1 field on a mapped kind is EXTRACTED or DEFERRED_TO_CITATION
    covered_by_extractor: bool  # the extractor targets >=1 field on a mapped kind
    #: NOT covered because the extractor looked and could not VERIFY what it found — as distinct
    #: from never having targeted the row. Two different facts, and the coverage header must not
    #: collapse them (DELTA_base_pipeline_diagnostic.md §4a). Defaulted so the only construction
    #: site stays the only thing that has to know about it.
    unverifiable: bool = False
    #: report v2 §1c (2026-10-29): the Software row when SOME named software carries a version and
    #: some does not. Not addressed, covered; rendered "partially reported" with the names.
    partial: bool = False

    def __post_init__(self) -> None:
        """``unverifiable`` implies NOT ``covered_by_extractor``.

        Enforced rather than assumed because the both-true state is SILENT, not loud:
        ``render.py`` builds its unverifiable list from ``mand_not_assessed``, so a row marked
        covered AND unverifiable is counted as assessed, never reaches the third counter, and
        renders as a bare line. Nothing would have failed. A frozen dataclass can still validate.
        """
        if self.unverifiable and self.covered_by_extractor:
            raise ValueError(
                f"RowCoverage({self.row.row_id!r}): unverifiable implies not covered_by_extractor, "
                "got both True — see DELTA_conditional_row_unverifiable.md ruling 4"
            )


def _row_covered_by_extractor(field_rows: list[Any]) -> bool:  # list[render.FieldRow]
    """True iff the extractor targets any of these fields (a field is untargeted iff its
    LeftMissing reason is ``not_targeted_by_mvp``; extracted/deferred fields are targeted)."""
    return any(r.left_missing_reason != _UNTARGETED_REASON for r in field_rows)


#: The D.3 row "Gradient distortion correction". It shares the distortion_correction step with the
#: row "Distortion correction" (R1, 2026-10-28) and reads it through :func:`_gradient_rows`.
GRADIENT_ROW = "gradient_distortion_correction"
_GRADIENT_TERMS = frozenset({"gradient_nonlinearity", "gradient_nonlinearity_correction"})


def _names_gradient(r: Any) -> bool:
    """Whether the paper gives gradient nonlinearity as this source or method, for any dataset."""
    if r.extraction_status not in ("EXTRACTED", "VARIED"):
        return False
    if not r.path.endswith((".source", ".method")):
        return False
    values = [r.value, *(v.value for v in r.variants or [])]
    return any(_terms(v) & _GRADIENT_TERMS for v in values)


def _gradient_rows(mapped: list[Any]) -> list[Any]:  # list[render.FieldRow]
    """The distortion_correction step as the gradient row counts it (2026-12-23, the author: "fix
    the gradient distortion"). Both distortion rows read the one step, so a field-map correction
    was credited to this row too.

    The step's extracted fields count here when its source or method names gradient nonlinearity,
    or when the paper says that no distortion correction was done. Otherwise they describe another
    correction, or one whose cause the paper does not give, and are read as not stated. Deferred
    and unverifiable fields keep their status, so the rules for those states still apply."""
    none_done = any(
        r.path.endswith(".performed") and _status(r) == "EXTRACTED" and r.value is False
        for r in mapped
    )
    if none_done or any(_names_gradient(r) for r in mapped):
        return mapped
    return [
        dataclasses.replace(
            r,
            state="MISSING_FROM_PAPER",
            extraction_status="MISSING_FROM_PAPER",
            value=None,
            span_text=None,
            variants=None,
            left_missing_reason=_NOT_STATED_REASON,
        )
        if _status(r) == "EXTRACTED"
        else r
        for r in mapped
    ]


def _software_coverage(
    base_row: Any, version_extraction_status: str | None
) -> tuple[bool, bool, bool]:
    """``(addressed, covered_by_extractor, unverifiable)`` for the unconditional Software row.

    The Software row maps to ``base_pipeline`` rather than a step kind, so it cannot use
    :func:`_row_covered_by_extractor`. It must still obey the SAME rule as the other 15 rows:
    a field the extractor targeted and found nothing for is COVERED, and renders as a claim
    about the paper; a field it never targeted is not.

    **addressed — did the PAPER answer the software question?**
    When a ``base_pipeline.version`` row exists (the outer arm resolved a ``PipelineRef``),
    the version's own extraction status answers it. When no version row exists, only an
    ``EXTRACTED`` base_pipeline answers it. These are two genuinely different questions; do
    NOT collapse them.

    ``DEFERRED_TO_CITATION`` does NOT address this row, and that SUPERSEDES the repair made
    in ``c9c2951`` without disturbing its diagnosis. That commit correctly found the report
    accusing a citing paper of an unconditional COBIDAS violation, and repaired it by making
    the row addressed. The false part was the accusation's wording, not the finding: COBIDAS
    §4.3 attaches no deferral clause to the version requirement, and the only citation-like
    mechanism it raises there (the RRID) is additive. This row's mandatory content is version
    and revision number; a deferring paper answers pipeline identity, not version. The row is
    unaddressed and the line beneath the heading says identity was deferred to the citation.
    See ``docs/design/DELTA_software_row_deferral.md``.

    Scoped to THIS branch. :data:`_ADDRESSING_STATUSES` is also read by the per-row rule in
    :func:`assess_coverage`, where a deferral remains a report per CALL 1, and must not be
    narrowed there.

    **covered — did the EXTRACTOR look?**
    True whenever a ``base_pipeline`` row exists with a targeted reason. ``base_pipeline`` is
    always targeted (``_build_base_pipeline`` runs on every paper), so the untargeted case is
    UNREACHABLE today; its branch below exists only so the rule reads completely, and it is
    pinned as row E in ``test_software_coverage_over_every_base_pipeline_state``.

    The one False case is ``NotApplicable``, and it is deliberate, not an oversight: do not
    "fix" it into a violation. ``NotApplicable`` has TWO producers meaning opposite things —
    a genuine from-scratch pipeline (render.flatten's reading) and
    ``fmri_repro.kb_client.base_pipeline`` (a pipeline the paper DID name that ``recognize()``
    did not know, with an uncertain outer extraction). The value cannot distinguish them, so
    the tool cannot tell what the paper said, and silence is the honest output. Deciding
    otherwise would encode a coin-flip into an accusation against an author. Disambiguating
    the two producers is filed as deferred work.
    """
    if base_row is None or base_row.extraction_status is None:
        return False, False, False  # NotApplicable (or no base_pipeline row at all)
    if base_row.left_missing_reason == _UNTARGETED_REASON:
        return False, False, False  # unreachable today; kept so the rule reads completely
    if version_extraction_status is not None:
        # The VERSION arm. Untouched by the 2026-10-01 ruling: a version row exists only when the
        # outer arm resolved a PipelineRef, so base_pipeline is EXTRACTED and carries no gap reason.
        # _build_version_pf collapses four conditions of its own onto version_deferred_to_kb and is
        # the LARGER half of this defect — DELTA_base_pipeline_diagnostic.md §10, its own commit.
        return version_extraction_status == "EXTRACTED", True, False
    if _gap_base(base_row.left_missing_reason) in _UNVERIFIABLE_GAP_BASES:
        # The extractor looked, found something, and could not verify it. Not addressed, and NOT
        # covered: claiming an unconditional COBIDAS violation here would accuse an author on the
        # strength of a span resolver failing. Silence, for the same reason NotApplicable is silent.
        return False, False, True
    return base_row.extraction_status == "EXTRACTED", True, False


#: A major version fused into the tool's name (2026-11-02, the author's queued fix). COBIDAS §4.3
#: p. 10: reporting gives "not just the major version number"; its own insufficient example is
#: ``SPM12`` (docs/findings/cobidas-version-criterion.md). SPM is the one tool §4.3 names whose major
#: version is fused into the name, abbreviated or spelled out (mueller_2021's "Statistical Parametric
#: Mapping 12"). Any other tool is not generalised to: a separately stated version is the
#: extraction's own field and is shown as stated.
_FUSED_MAJOR = re.compile(
    r"\b(?:spm|statistical\s+parametric\s+mapping)\s*-?\s*(99|2|5|8|12)\b", re.IGNORECASE
)


def fused_major_version(name: str) -> str | None:
    """The major version fused into a software name (``SPM5`` -> ``5``), else None."""
    m = _FUSED_MAJOR.search(name)
    return m.group(1) if m else None


#: The number of version components an exact release carries, for the tools ruled on (2026-11-02,
#: the author's ruling: FreeSurfer releases are major.minor.patch, "5.3.0 and later", so "5.3" is
#: major.minor and not an exact version). Only tools the author has ruled on are listed; any other
#: tool's stated version is taken as exact, as before.
_EXACT_RELEASE_PARTS: dict[str, int] = {"freesurfer": 3}


def _version_parts(version: str) -> int:
    """The number of dot-separated numeric components at the start of a version string."""
    m = re.match(r"\s*v?(\d+(?:\.\d+)*)", version)
    return len(m.group(1).split(".")) if m else 0


@dataclasses.dataclass(frozen=True)
class Mention:
    """One piece of software for the Software row: from ``software_mentions`` or the base pipeline.
    ``deferred_to`` is set for a base pipeline the paper defers to a citation: it is named software
    without a version in this paper (2026-11-02, the author's ruling)."""

    name: str
    version: str | None
    used_for: str | None
    deferred_to: tuple[str, ...] = ()

    @property
    def major_only(self) -> bool:
        """True when no separate version is stated and the name carries only a fused major version.
        It does not meet §4.3 and counts as unversioned for the row, but it is not "no version"."""
        return self.version is None and fused_major_version(self.name) is not None

    @property
    def inexact(self) -> bool:
        """True when a version is stated but has fewer components than the tool's exact release
        (:data:`_EXACT_RELEASE_PARTS`): FreeSurfer "5.3". The row is partially reported, not
        addressed (2026-11-02, the author's ruling)."""
        if not self.version:
            return False
        # the name may carry the version too ("FreeSurfer v5.1", weber_2024 in coverage_v4)
        bare = re.sub(r"\s+v?\d+(?:\.\d+)*\s*$", "", " ".join(self.name.lower().split()))
        parts = _EXACT_RELEASE_PARTS.get(bare)
        return parts is not None and _version_parts(self.version) < parts

    @property
    def exact(self) -> bool:
        return bool(self.version) and not self.inexact


def software_mentions_for_row(
    rows: list[Any],
    software_mentions: list[Any] | None,
    excluded: frozenset[str] = frozenset(),
) -> tuple[list[Mention], int]:
    """(verified mentions, count of unverifiable ones). The base pipeline joins as one mention when
    its name was extracted and no listed mention already carries that name. ``([], 0)`` when the
    record carries no ``software_mentions`` (written before 0.6.0, or the per-acquisition path)."""
    if software_mentions is None:
        return [], 0
    verified: list[Mention] = []
    unverified = 0
    for pf in software_mentions:
        if pf.extraction.status == "EXTRACTED":
            v = pf.extraction.value
            # F1d (2026-10-29): a mention the checking pass says was not used for preprocessing is
            # shown but not counted toward the row.
            if " ".join(v.name.lower().split()) in excluded:
                continue
            verified.append(Mention(v.name, v.version, v.used_for))
        else:
            unverified += 1
    base_row = next((r for r in rows if r.path == "base_pipeline"), None)
    version_row = next((r for r in rows if r.path == "base_pipeline.version"), None)
    if base_row is not None and base_row.extraction_status == "DEFERRED_TO_CITATION":
        # 2026-11-02, the author's ruling: a deferral does not satisfy the Software row. The deferred
        # pipeline is software this paper used and gave no version for.
        refs = tuple(base_row.deferral_refs or ())
        verified.append(Mention("Base pipeline", None, None, refs or ("(unspecified)",)))
    if base_row is not None and base_row.extraction_status == "EXTRACTED" and base_row.value:
        name = str(getattr(base_row.value, "name", "") or "")
        names = {" ".join(m.name.lower().split()) for m in verified}
        if name and " ".join(name.lower().split()) not in names:
            version = (
                str(version_row.value)
                if version_row is not None and version_row.extraction_status == "EXTRACTED"
                else None
            )
            verified.append(Mention(name, version, "base pipeline"))
    return verified, unverified


def assess_coverage(
    rows: list[Any],
    version_extraction_status: str | None,
    software_mentions: list[Any] | None = None,
    excluded_software: frozenset[str] = frozenset(),
) -> list[RowCoverage]:
    """Assess every D.3 row from flattened ``FieldRow`` rows + the base_pipeline.version
    extraction status. Extraction arm ONLY — an INFERRED_DEFAULT value is not a *report*.

    ``rows`` is the output of ``render.flatten(preprocessing)``. ``version_extraction_status``
    is the extraction status of the ``base_pipeline.version`` row (None if no version row).
    """
    by_kind: dict[str, list[Any]] = {}
    for r in rows:
        by_kind.setdefault(r.group, []).append(r)

    base_row = next(
        (r for r in by_kind.get("base_pipeline", []) if r.path == "base_pipeline"), None
    )

    out: list[RowCoverage] = []
    for cr in COBIDAS_D3_ROWS:
        partial = False
        if cr.row_id == "software":
            addressed, covered, unverifiable = _software_coverage(
                base_row, version_extraction_status
            )
            # report v2 §1c (2026-10-29): when the record carries software_mentions, the row is read
            # over EVERY named software, not the base pipeline alone. All versioned -> addressed;
            # none -> not reported (the unconditional violation); some -> partially reported. No
            # verified mention but some unverifiable -> unverifiable. Nothing named at all -> the
            # base-pipeline rule above stands.
            # 2026-11-02, the author's ruling: addressed only if EVERY named in-scope software
            # carries an exact version; a deferred base pipeline is named software without one;
            # a stated but inexact version (FreeSurfer "5.3") makes the row partial, not addressed.
            verified, n_unverified = software_mentions_for_row(
                rows, software_mentions, excluded_software
            )
            if verified:
                covered, unverifiable = True, False
                addressed = all(m.exact for m in verified)
                partial = not addressed and any(m.version for m in verified)
            elif n_unverified:
                addressed, covered, unverifiable = False, False, True
        else:
            mapped = [r for k in cr.spec_kinds for r in by_kind.get(k, [])]
            if cr.row_id == GRADIENT_ROW:
                mapped = _gradient_rows(mapped)
            # PRECEDENCE, ruled 2026-10-19 (DELTA_conditional_row_unverifiable.md §2): addressed,
            # then unverifiable, then not reported. Unverifiable outranks not-reported because the
            # failed quote may be exactly where the paper reported the step — so claiming the paper
            # did not report it would be a false statement, not a cautious one.
            #
            # Applies to every row that maps to spec kinds, mandatory or optional alike (ruling 5).
            # Software maps to none and keeps its own rule above (ruling 2).
            addressed = any(_status(r) in _ADDRESSING_STATUSES for r in mapped)
            covered = _row_covered_by_extractor(mapped)
            unverifiable = False
            if not addressed and any(
                _gap_base(r.left_missing_reason) in _UNVERIFIABLE_GAP_BASES for r in mapped
            ):
                # Reaching here means NO mapped field is EXTRACTED or DEFERRED_TO_CITATION, which
                # is what makes the membership criterion on _UNVERIFIABLE_GAP_BASES self-enforcing.
                covered, unverifiable = False, True
            # 2026-11-29, the author's rule on a paper that names a listed pipeline
            # (pipeline_steps, _by_pipeline). Only where no mapped field is extracted: the row is
            # then addressed by deferral exactly when the rule reads it as deferred, so the
            # coverage header and row_state say the same thing.
            if (addressed or covered) and not any(_status(r) == "EXTRACTED" for r in mapped):
                was = "deferred" if addressed else "not_reported"
                addressed = _by_pipeline(was, mapped, cr.row_id) == "deferred"
            # 2026-11-24, the author's rulings: the rows in PARTIAL_FIELDS can be partially
            # reported, by the Software row's convention (partial: covered, not addressed). Only on
            # a record carrying expanded steps (a ``.performed`` row, the rows-side twin of
            # is_expanded), so a record written before schema 0.5.2 keeps its state and its bytes.
            if (
                cr.row_id in PARTIAL_FIELDS
                and addressed
                # partial replaces "reported" only: a row reported by deferral alone stays deferred
                and any(_status(r) == "EXTRACTED" for r in mapped)
                and any(r.path.endswith(".performed") for r in rows)
                and partial_unstated(cr.row_id, mapped)
            ):
                addressed, partial = False, True
        out.append(
            RowCoverage(
                row=cr,
                addressed=addressed,
                covered_by_extractor=covered,
                unverifiable=unverifiable,
                partial=partial,
            )
        )
    return out


# ---------------------------------------------------------------------------
# The expanded coverage (DESIGN_coverage_expansion.md B5; the author's ruling R5, 2026-10-28):
# a validation tag per row and a five-way row state, read only from FieldRows and RowCoverage.
# ---------------------------------------------------------------------------

#: The rows with a ground-truth protocol and a workbook behind them; every other row is unvalidated.
VALIDATED_ROWS: frozenset[str] = frozenset(
    {"software", "intersubject_registration", "motion_correction"}
)

ROW_STATES: tuple[str, ...] = (
    "reported",
    "partially_reported",
    "performed_no",
    "deferred",
    "unverifiable",
    "not_reported",
    "not_assessed",
)


#: Rows scored against the author's labels as a diagnostic (the author's request of 2026-11-05): row
#: id -> papers scored. scripts/score_smoothing_filtering.py at d62e411, on batch_coverage_v4 read
#: with the current code: 14 papers scored on each sheet (of 19 labelled; chen_2015 and ciric_2017
#: (smoothing) and chen_2015 and power_2014 (filtering) are multi-stream and not separable in a
#: record without applies_to; liu_2005, tang_2025 and wheaton_2004 have no record in that vintage).
#: temporal_filtering has no D.3 row; its tag sits on its beyond-COBIDAS line.
DIAGNOSTIC_ROWS: dict[str, int] = {"spatial_smoothing": 14, "temporal_filtering": 14}


def validation_tag(row_id: str) -> str:
    if row_id in VALIDATED_ROWS:
        return "validated against labels"
    if row_id in DIAGNOSTIC_ROWS:
        return f"validated against labels (diagnostic, {DIAGNOSTIC_ROWS[row_id]} papers)"
    return "unvalidated"


def is_expanded(preprocessing: Any) -> bool:
    """True iff the record carries an expanded step: any step whose ``performed`` is present. A
    document written before schema 0.5.2 has none, and renders exactly as before."""
    return any(getattr(step, "performed", None) is not None for step in preprocessing.steps)


def mapped_rows(rc: RowCoverage, rows: list[Any]) -> list[Any]:  # list[render.FieldRow]
    """The flattened rows a D.3 row is read from: the base_pipeline rows for Software, else the rows
    of the row's spec kinds (for the gradient row, as :func:`_gradient_rows` counts them)."""
    if rc.row.row_id == "software":
        return [r for r in rows if r.group == "base_pipeline"]
    mapped = [r for r in rows if r.group in rc.row.spec_kinds]
    return _gradient_rows(mapped) if rc.row.row_id == GRADIENT_ROW else mapped


def _by_pipeline(state: str, rows: list[Any], row_id: str | None = None) -> str:
    """The author's rule of 2026-11-29 (``pipeline_steps``), for a step or a report row no field
    of which is extracted and whose state would be ``state``, "deferred" or "not_reported".

    Where the record names a listed pipeline (``FieldRow.pipelines``): "not_reported" becomes
    "deferred" when the pipeline performs the step; "deferred" becomes "not_reported" when it does
    not and every deferred field is deferred to such a pipeline
    (``FieldRow.deferred_to_pipeline``). A "depends", a step the table does not hold, and a row
    with no listed pipeline keep ``state``.
    ``row_id`` is for the one report row that reads its kind under another step of the table."""
    from extractor_mvp.pipeline_steps import STEP_OF_KIND, STEP_OF_ROW, performs

    named = next((r.pipelines for r in rows if getattr(r, "pipelines", ())), ())
    if not named:
        return state
    steps = {STEP_OF_ROW.get(row_id or "") or STEP_OF_KIND.get(r.group) for r in rows}
    said = {performs(named, step) for step in steps}
    if state == "not_reported" and "yes" in said:
        return "deferred"
    if state == "deferred" and said == {"no"}:
        deferred = [r for r in rows if _status(r) == "DEFERRED_TO_CITATION"]
        if all(getattr(r, "deferred_to_pipeline", False) for r in deferred):
            return "not_reported"
    return state


def pipeline_rule_note(state: str, rows: list[Any], row_id: str | None = None) -> str | None:
    """What the rule of 2026-11-29 did to the state shown for a step or a report row, in the
    report's words; None where it did nothing. So a row that reads "not reported" beside fields
    deferred to a pipeline, or "deferred" with no deferred field, says why."""
    if any(_status(r) == "EXTRACTED" for r in rows):
        return None
    deferred = any(_status(r) == "DEFERRED_TO_CITATION" for r in rows)
    if state == "not_reported" and deferred and _by_pipeline("deferred", rows, row_id) == state:
        return "the pipeline it is deferred to does not perform this step"
    if state == "deferred" and not deferred and _by_pipeline("not_reported", rows, row_id) == state:
        return "not stated in the paper; the pipeline it names performs this step"
    return None


def row_state(rc: RowCoverage, rows: list[Any]) -> str:
    """One of :data:`ROW_STATES`, exclusive, in this order: ``performed_no`` (every EXTRACTED
    ``performed`` on the row is False and nothing else on it reports), ``reported`` (addressed with
    an EXTRACTED field), ``deferred`` (addressed by deferral only), ``unverifiable``,
    ``not_reported`` (covered, nothing reported), ``not_assessed``."""
    mapped = mapped_rows(rc, rows)
    if rc.row.row_id != "software":
        negatives = [
            r
            for r in mapped
            if r.path.endswith(".performed") and _status(r) == "EXTRACTED" and r.value is False
        ]
        others = [r for r in mapped if r not in negatives and _status(r) in _ADDRESSING_STATUSES]
        if negatives and not others:
            return "performed_no"
    if rc.partial:
        return "partially_reported"
    if rc.addressed:
        if any(_status(r) == "EXTRACTED" for r in mapped):
            return "reported"
        return "deferred"
    if rc.unverifiable:
        return "unverifiable"
    if rc.covered_by_extractor:
        return "not_reported"
    return "not_assessed"


def kind_state(kind_rows: list[Any]) -> str:
    """report v2 §1a (2026-10-29): the row state of a beyond-COBIDAS step (temporal filtering), by
    the same precedence ``row_state`` uses for a D.3 row: performed=no, reported, deferred,
    unverifiable, not reported, not assessed."""
    if not kind_rows:
        return "not_assessed"
    negatives = [
        r
        for r in kind_rows
        if r.path.endswith(".performed") and _status(r) == "EXTRACTED" and r.value is False
    ]
    addressing = [r for r in kind_rows if _status(r) in _ADDRESSING_STATUSES]
    if negatives and all(r in negatives for r in addressing):
        return "performed_no"
    # 2026-11-24: a step that is its own D.3 row with a partial rule (slice time correction) reads
    # as that row does, so the step's state and the report's row state agree. Expanded records only.
    kind = kind_rows[0].group
    if (
        any(_status(r) == "EXTRACTED" for r in addressing)  # a deferral-only step stays deferred
        and kind in PARTIAL_FIELDS
        and all(r.group == kind for r in kind_rows)
        and any(r.path.endswith(".performed") for r in kind_rows)
        and partial_unstated(kind, kind_rows)
    ):
        return "partially_reported"
    if any(_status(r) == "EXTRACTED" for r in addressing):
        return "reported"
    if addressing:
        return _by_pipeline("deferred", kind_rows)  # 2026-11-29: the rule on a named pipeline
    if any(_gap_base(r.left_missing_reason) in _UNVERIFIABLE_GAP_BASES for r in kind_rows):
        return "unverifiable"
    if _row_covered_by_extractor(kind_rows):
        return _by_pipeline("not_reported", kind_rows)
    return "not_assessed"

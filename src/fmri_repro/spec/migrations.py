"""Forward migration of archived ``Preprocessing`` artifacts to the current schema.

Old data is read via :func:`parse_any_version` (migrate-then-parse), never by pinning an
old version module — those share the one mutating :mod:`fmri_repro.spec.preprocessing`
and cannot parse their own changed steps. The migrator is **read-only in memory**: it
returns a new dict and never rewrites the archived bytes, so the original file remains the
citable artifact.

Migration floor is 0.2.0. The 0.1.0 -> 0.2.0 hop is a SEMANTIC restructuring (the
``voxel_temporal_zscore`` move out of ``IntensityNormalizationConvention`` into the
``temporal_standardization`` step) that needs judgment we decline to automate for two
regenerable fixtures. A document still carrying the pre-0.2.0 marker is refused **loudly**
rather than silently guessed.

Version dispatch note: pre-0.3.0 documents carry no ``schema_version`` stamp (stamping was
introduced in 0.3.0). So a stampless document is either 0.1.0 or 0.2.0. If it carries the
structural pre-0.2.0 marker it is below the floor; otherwise it is ASSUMED 0.2.0 and that
assumption is recorded as ``written_under_inferred=True`` — absence of a stamp is not
evidence of a specific version, so the guess never masquerades as observed fact.

Versioning convention (what makes vocabulary growth cheap):

- **ADDITIVE change -> PATCH bump, in-place, pure re-stamp hop.** Adding an OPTIONAL field with
  a default, or adding an allowed value to an existing enum. Every document valid under the prior
  version stays valid under the new version *unchanged* (an old doc simply never carries the new
  value). Bump ``SCHEMA_VERSION`` patch (e.g. 0.4.0 -> 0.4.1) in ``preprocessing.py`` and the
  ``StudySpec`` Literal, and add a re-stamp migration hop (no doc transform). **No new
  version-root file** — the version modules are write-time stamp-pinners over the one shared
  mutating :mod:`preprocessing`, and old data migrates forward. The 0.3.0 -> 0.4.0 hop
  (``span_recovered`` optional field) and the 0.4.0 -> 0.4.1 hop (``study_specific`` TargetSpace
  value) are both this kind.
- **STRUCTURAL change -> MINOR/MAJOR bump, real migration.** Renames/removes an enum value, adds
  a REQUIRED field, changes a field type, or restructures the chain — anything that makes an
  existing document invalid or changes its meaning. Needs a doc-transform hop (like 0.2.0 -> 0.3.0,
  which added required ``NuisanceRegression`` fields) and may warrant a distinct root declaration.
- **The test for "additive":** does every prior-version document remain valid, *unchanged*, under
  the new version? Yes -> additive/patch (in-place). No -> structural.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from fmri_repro.spec.preprocessing import SCHEMA_VERSION, Preprocessing
from fmri_repro.spec.provenance import (
    INFERRED_STATUSES,
    LeftMissing,
    MissingFromPaper,
    ProvenancedField,
)

MIGRATION_FLOOR = "0.2.0"
# Invalid as an intensity-normalization convention value from 0.2.0 on; its presence there
# is the structural signature of a pre-0.2.0 (0.1.0) document.
_PRE_FLOOR_MARKER = "voxel_temporal_zscore"
_ADDED_IN_0_3_0 = ("method", "filtering_integrated")  # required fields NuisanceRegression gained

# 0.5.1 -> 0.5.2 (2026-10-28, DESIGN_coverage_expansion.md B9): the thirteen step kinds of the eleven
# uncovered D.3 rows retype their closed Literals to SpecifiedTerm[X] (lists: list[SpecifiedTerm[X]])
# and gain OPTIONAL fields (``performed`` first, then the D.3 items they lacked). The retype is the
# structural half (bare members lift, as in 0.5.0); the new fields are additive (absent on a 0.5.1
# document, nothing is synthesised -- a native 0.5.2 record carries them because _assemble sets them).
# Kind -> the retyped field(s) it carries.
# 0.5.3 -> 0.6.0 (STRUCTURAL; 2026-10-29, DESIGN_report_v2.md §1b): these single-valued fields become
# lists, because papers list more than one (Gracia-Tabuenca: susceptibility AND gradient
# nonlinearity). A stored scalar is lifted to a one-item list, which renders identically.
_LISTED_IN_0_6_0: dict[str, tuple[str, ...]] = {
    "distortion_correction": ("source", "method"),
    "ica_denoise": ("method",),
    "compcor": ("variant",),
    "nuisance_regression": ("physio_regressors",),
    "scrub": ("criterion",),
}


def _lift_to_list(field: Any) -> None:
    """In place: wrap a scalar value in a one-item list on whichever arm carries a value: an
    extracted value, each part of a varied one (0.7.0; a part with no value, the compared-models
    entry, keeps none), an inferred value and its alternatives."""
    if not isinstance(field, dict):
        return
    ext = field.get("extraction")
    if isinstance(ext, dict) and ext.get("status") == "EXTRACTED":
        if not isinstance(ext.get("value"), list):
            ext["value"] = [ext.get("value")]
    if isinstance(ext, dict) and ext.get("status") == "VARIED":
        for variant in ext.get("variants") or []:
            if isinstance(variant, dict) and variant.get("value") is not None:
                if not isinstance(variant["value"], list):
                    variant["value"] = [variant["value"]]
    inf = field.get("inference")
    if isinstance(inf, dict) and inf.get("status") in INFERRED_STATUSES:
        if not isinstance(inf.get("value"), list):
            inf["value"] = [inf.get("value")]
        for alt in inf.get("alternative_inferences") or []:
            if isinstance(alt, dict) and not isinstance(alt.get("value"), list):
                alt["value"] = [alt.get("value")]


# 0.7.4 -> 0.8.0 (STRUCTURAL; 2026-11-25, DESIGN_prompt_schema_2026-11 D3). Kind -> fields.
#: Retyped from a bare Literal member to SpecifiedTerm[X] (B2).
_RETYPED_IN_0_8_0: dict[str, tuple[str, ...]] = {
    "spatial_normalization": ("method", "warp"),
}
#: One number became a list of thresholds (C9).
_LISTED_IN_0_8_0: dict[str, tuple[str, ...]] = {
    "scrub": ("threshold",),
}


_RETYPED_IN_0_5_2: dict[str, tuple[str, ...]] = {
    "slice_time_correction": ("reference", "relative_to_motion_correction", "interpolation"),
    "distortion_correction": ("source", "method"),
    "brain_extraction": ("method",),
    "segmentation": ("method", "tissue_classes"),
    "coregistration": ("transform", "method", "cost_function", "interpolation"),
    "intensity_correction": ("target", "method"),
    "ica_denoise": ("method",),
    "compcor": ("variant",),
    "nuisance_regression": (
        "motion_expansion",
        "tissue_regressors",
        "physio_regressors",
        "detrend",
        "method",
    ),
    "despike": ("method",),
    "scrub": ("criterion", "remediation", "interpolation_method"),
    "spatial_smoothing": ("space", "kernel_type", "approach"),
}
# 0.4.1 -> 0.5.0: the five literal_type fields retype from a bare Literal member to
# SpecifiedTerm{verbatim, resolved, resolution}. Step kind -> the retyped field(s) it carries.
_RETYPED_IN_0_5_0: dict[str, tuple[str, ...]] = {
    "spatial_normalization": ("target_space",),
    "surface_projection": ("target_surface", "surface_registration"),
    "intensity_normalization": ("convention",),
    "temporal_standardization": ("method",),
}


class MigrationError(RuntimeError):
    """A document is below the migration floor (pre-0.2.0) and is not auto-migrated."""


def _version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def _has_pre_floor_marker(doc: dict[str, Any]) -> bool:
    for step in doc.get("steps", []):
        if not isinstance(step, dict) or step.get("kind") != "intensity_normalization":
            continue
        value = (((step.get("convention") or {}).get("extraction")) or {}).get("value")
        if value == _PRE_FLOOR_MARKER:
            return True
    return False


def detect_source_version(doc: dict[str, Any]) -> tuple[str, bool]:
    """Return ``(source_schema_version, inferred)`` for a Preprocessing-level document.

    A stamped document reports its own version (observed, ``inferred=False``). A stampless
    one carrying the pre-0.2.0 marker is reported ``("0.1.0", False)``; any other stampless
    document is ASSUMED ``"0.2.0"`` with ``inferred=True``.
    """
    stamp = doc.get("schema_version")
    if isinstance(stamp, str):
        return stamp, False
    if _has_pre_floor_marker(doc):
        return "0.1.0", False
    return MIGRATION_FLOOR, True


def _missing_field(field_id: str) -> dict[str, Any]:
    """A schema-correct MISSING_FROM_PAPER / LEFT_MISSING field dict, reason
    ``field_not_in_schema_version`` (renders into the ``not_covered`` bucket)."""
    pf = ProvenancedField[str](
        field_id=field_id,
        extraction=MissingFromPaper(searched_terms=[], sections_searched=[]),
        inference=LeftMissing(reason="field_not_in_schema_version"),
    )
    return dict(json.loads(pf.model_dump_json()))


def _lift_value(v: Any) -> Any:
    """One bare enum member -> the 0.5.0 ``SpecifiedTerm`` struct. Old values were resolved
    members by construction, so the lossless lift is ``verbatim = resolved = old``. Idempotent:
    an already-lifted dict value is returned unchanged."""
    if isinstance(v, dict):
        return v
    if isinstance(v, list):
        # 0.5.2: a list-of-members field (tissue_classes, tissue_regressors) lifts item by item.
        return [_lift_value(x) for x in v]
    return {"verbatim": v, "resolved": v, "resolution": "resolved"}


def _lift_to_specified_term(field: Any) -> None:
    """In place: rewrite a retyped field's bare-member value into the ``SpecifiedTerm`` struct,
    on whichever provenance arm carries a value (Extracted, each part of a Varied, an inferred
    value and its alternatives).

    A field carrying NO value (MissingFromPaper / DeferredToCitation / LeftMissing) is left
    untouched — there is nothing to lift, which is exactly why a historical false-missing cannot
    be repaired here (see the hop comment in :func:`migrate_to_current`). So is a part of a varied
    value that holds none (the compared-models entry, 0.7.0)."""
    if not isinstance(field, dict):
        return
    ext = field.get("extraction")
    if isinstance(ext, dict) and ext.get("status") == "EXTRACTED":
        ext["value"] = _lift_value(ext.get("value"))
    if isinstance(ext, dict) and ext.get("status") == "VARIED":
        for variant in ext.get("variants") or []:
            if isinstance(variant, dict) and variant.get("value") is not None:
                variant["value"] = _lift_value(variant["value"])
    inf = field.get("inference")
    if isinstance(inf, dict) and inf.get("status") in INFERRED_STATUSES:
        inf["value"] = _lift_value(inf.get("value"))
        for alt in inf.get("alternative_inferences") or []:
            if isinstance(alt, dict):
                alt["value"] = _lift_value(alt.get("value"))


def migrate_to_current(doc: dict[str, Any]) -> dict[str, Any]:
    """Return a NEW dict migrated to the current schema. Never mutates ``doc``.

    Raises :class:`MigrationError` if the document is below the 0.2.0 floor.
    """
    source, inferred = detect_source_version(doc)
    if source == SCHEMA_VERSION:
        return copy.deepcopy(doc)
    if _version_tuple(source) < _version_tuple(MIGRATION_FLOOR):
        raise MigrationError(
            f"document source schema {source} is below the migration floor "
            f"{MIGRATION_FLOOR}; the 0.1.0 -> 0.2.0 hop is a semantic restructuring and is "
            "not automated. Retain the original as a frozen v0.1.0 specimen."
        )
    out = copy.deepcopy(doc)
    # 0.2.0 -> 0.3.0: NuisanceRegression gained two required fields.
    for step in out.get("steps", []):
        if isinstance(step, dict) and step.get("kind") == "nuisance_regression":
            for fid in _ADDED_IN_0_3_0:
                step.setdefault(fid, _missing_field(fid))
    # 0.3.0 -> 0.4.0: adds only the optional-default Extracted.span_recovered field; no doc
    # transform is needed (an absent flag validates to False) — the hop is a pure re-stamp.
    # 0.4.0 -> 0.4.1: adds only the additive TargetSpace value "study_specific"; no doc transform
    # (a doc that never used it validates unchanged) — pure re-stamp.
    #
    # 0.4.1 -> 0.5.0 (STRUCTURAL, a real doc-transform — NOT a re-stamp): the five literal_type
    # fields retype from a bare Literal member to SpecifiedTerm{verbatim, resolved, resolution}.
    # Lift each carried value in place; old values were resolved enum members, so
    # verbatim=resolved=old with resolution="resolved" is lossless.
    #
    # HISTORICAL FALSE-MISSINGS CANNOT BE REPAIRED HERE. A <=0.4.1 doc that recorded
    # MissingFromPaper for a stated-but-unresolvable term (the value_not_in_literal false-missing:
    # a paper wrote "MNI", the resolver returned underspecified, and the extractor relabeled the
    # field MISSING) carries NO value to lift — the paper's term lived only in the extractor_mvp
    # ExtractionDiagnostic, which was NEVER part of the committed spec model (it sits in a gitignored
    # results/ tree). So this hop carries those false-missings FORWARD: structurally retyped and still
    # empty. The retype prevents FUTURE false-missings; correcting the existing ones needs
    # re-extraction under 0.5.0, not migration.
    if _version_tuple(source) < _version_tuple("0.5.0"):
        for step in out.get("steps", []):
            if not isinstance(step, dict):
                continue
            for fid in _RETYPED_IN_0_5_0.get(step.get("kind", ""), ()):
                _lift_to_specified_term(step.get(fid))
    # 0.5.0 -> 0.5.1 (PATCH, pure re-stamp — NO doc transform): MotionCorrection gains a bool field
    # (transforms_combined) and retypes its four closed Literals to SpecifiedTerm[X]. VERSION-CONFLICT
    # NOTE: the convention's enumeration lists "changes a field type" under STRUCTURAL, but its governing
    # TEST is "does every prior document remain valid, unchanged?" — and it does. CORRECTED 2026-10-19:
    # this comment previously said "NO committed document contains a motion_correction step". That was
    # false when written — examples/spec.json has held TWO motion_correction steps since before this hop
    # landed, built by scripts/make_example_spec.py (MotionCorrection constructed at :705 and :843), and
    # that file is byte-compared by test_examples_reproducible. What is true, and is what the argument
    # actually needs, is narrower: the EXTRACTOR never emits the step (MotionCorrection is not
    # instantiated in _assemble), so no document produced from a real run carries it, and the two
    # example steps are regenerated from this spec rather than migrated into it. Retyping fields that no
    # migrated document carries, and adding one to that step, breaks none. The additive test (the
    # substance) governs over the field-type enumeration (a proxy for "makes existing documents
    # invalid") when the two conflict on a step no run emits. Hence patch + re-stamp: there is nothing
    # to transform. (If motion_correction is ever emitted by the extractor, a future doc-transform hop
    # must lift its literal_type fields like the 0.5.0 block above.)
    #
    # 0.5.1 -> 0.5.2 (STRUCTURAL on the retyped fields, ADDITIVE on the new ones; 2026-10-28,
    # DESIGN_coverage_expansion.md B9): lift bare members on the thirteen kinds' retyped fields. Every
    # stored run record carries those fields only as MissingFromPaper fillers (the extractor never
    # targeted them before this build), so the lift is a no-op there and the documents render
    # unchanged; the committed examples are regenerated from their scripts rather than migrated. The
    # new OPTIONAL fields are NOT synthesised: a migrated document simply does not carry them, and
    # ``written_under`` says why.
    if _version_tuple(source) < _version_tuple("0.5.2"):
        for step in out.get("steps", []):
            if not isinstance(step, dict):
                continue
            for fid in _RETYPED_IN_0_5_2.get(step.get("kind", ""), ()):
                _lift_to_specified_term(step.get(fid))

    # 0.5.2 -> 0.5.3 (PATCH, pure re-stamp -- NO doc transform; 2026-10-28, DESIGN_coverage_expansion.md
    # B14 item 1): ``Span`` gains ``repairs: list[str]`` with an empty default, the named source-text
    # repairs the resolver applied. A 0.5.2 document's spans parse with an empty list.
    #
    # 0.5.3 -> 0.6.0 (STRUCTURAL; 2026-10-29, DESIGN_report_v2.md §1b): lift the listed fields'
    # scalars to one-item lists. Runs after the 0.5.2 lift, so a bare member is first made a
    # SpecifiedTerm and then wrapped.
    if _version_tuple(source) < _version_tuple("0.6.0"):
        for step in out.get("steps", []):
            if not isinstance(step, dict):
                continue
            for fid in _LISTED_IN_0_6_0.get(step.get("kind", ""), ()):
                _lift_to_list(step.get(fid))

    # 0.6.0 -> 0.6.1 (PATCH, pure re-stamp -- NO doc transform; 2026-11-03, the author's ruling on the
    # distortion vocabulary): DistortionMethod gains the family members reverse_phase_encoding and
    # fieldmap, and DistortionCorrection gains an OPTIONAL ``tool`` field. A 0.6.0 document stays valid
    # unchanged: its method values are still members, and it simply does not carry ``tool``.
    #
    # 0.6.1 -> 0.6.2 (PATCH, pure re-stamp -- NO doc transform; 2026-11-03, the author's ruling):
    # DistortionMethod gains gradient_nonlinearity_correction. Every 0.6.1 document stays valid.
    #
    # 0.6.2 -> 0.6.3 (PATCH, pure re-stamp -- NO doc transform; 2026-11-05, fix 5 of the author's
    # list after stress_v1): TemporalFiltering gains an OPTIONAL ``pass_type`` (high_pass, low_pass,
    # band_pass). A 0.6.2 document stays valid unchanged and simply does not carry it. In the same
    # version, fix 3's follow-up (2026-11-05) sets inference_applicable on eleven step fields the KB
    # now holds pipeline defaults for: a relaxation, so every 0.6.2 document stays valid.
    #
    # 0.6.3 -> 0.7.0 (MINOR, additive, pure re-stamp -- NO doc transform; 2026-11-11, DESIGN_applies_to.md
    # Stage 1, fork A1): the extraction arm gains ``Varied`` (the values a paper states for parts of
    # its data, each with its ``applies_to``), and ``step_order_source`` gains "by_part" with
    # ``step_order_parts``. Every stored value applies to "all": under A1 that is what an
    # ``Extracted`` value means, so the migration gives every stored value "all" by leaving it as it
    # is. A 0.6.3 document carries no ``Varied`` arm and no parts, and stays valid unchanged.
    #
    # 0.7.0 -> 0.7.1 (PATCH, pure re-stamp -- NO doc transform; 2026-11-11, Stage 2b item 3):
    # StepOrderPart gains an OPTIONAL ``applies_to_spans`` (where the part's words were found in the
    # methods text). A 0.7.0 document's parts parse with it empty.
    #
    # 0.7.1 -> 0.7.2 (PATCH, pure re-stamp -- NO doc transform; 2026-11-11, pre-rerun item 1):
    # an Extracted value's or a Variant's ``spans`` may now hold 1-3 spans, the value's evidence in
    # one to three places of the text, each resolved; the value was checked against their texts
    # together. Before 0.7.2 a value had exactly one span. A 0.7.1 document is valid unchanged.
    #
    # 0.7.2 -> 0.7.3 (PATCH, pure re-stamp -- NO doc transform; 2026-11-11, pre-rerun item 2):
    # Extracted and Variant gain an OPTIONAL ``checker_supplied`` (default False): the value came
    # from a checking-pass verdict that passed the extraction's span and value-in-quote checks. A
    # 0.7.2 document's values parse with it False.
    #
    # 0.7.3 -> 0.7.4 (PATCH, pure re-stamp -- NO doc transform; 2026-11-11, pre-rerun item 4):
    # Deferral gains an OPTIONAL ``source_could_not_be_opened`` (default False): the citation hop
    # found no local PDF and no Europe PMC full text for the cited source. A 0.7.3 document's
    # deferrals parse with it False.
    #
    # 0.7.4 -> 0.8.0 (STRUCTURAL; 2026-11-25, DESIGN_prompt_schema_2026-11 D3, the author's rulings
    # C1, C7 and C9). Two transforms:
    #   - SpatialNormalization.method and .warp retype from a bare Literal member to SpecifiedTerm
    #     (B2). The extractor has never targeted either field, so a stored run record carries them
    #     without a value and the lift finds nothing; a hand-built document's bare member lifts
    #     losslessly, as in 0.5.0.
    #   - Scrub.threshold becomes a list of thresholds (C9). A stored number becomes
    #     a one-item list on the extracted arm and on each part of a varied value (the helper
    #     lifts an inferred value too; no document holds one here, the field refusing a default).
    #     Where the step lists several criteria the document never said which one the number
    #     belonged to, and the migrated document does not say so either.
    # The rest of 0.8.0 is additive and needs no transform: the members 12param (MotionExpansion),
    # global_signal (ScrubCriterion), fieldmap_less (DistortionMethod) and other
    # (CoregistrationCostFunction); the resolution value model_mapped on SpecifiedTerm; the
    # inference statuses INFERRED_FROM_TEXT and INFERRED_FROM_CITATION. A 0.7.4 document carries
    # none of them.
    if _version_tuple(source) < _version_tuple("0.8.0"):
        for step in out.get("steps", []):
            if not isinstance(step, dict):
                continue
            kind = step.get("kind", "")
            for fid in _RETYPED_IN_0_8_0.get(kind, ()):
                _lift_to_specified_term(step.get(fid))
            for fid in _LISTED_IN_0_8_0.get(kind, ()):
                _lift_to_list(step.get(fid))

    # 0.8.0 -> 0.8.1 (PATCH, pure re-stamp -- NO doc transform; 2026-12-08, the author's choices
    # "Scrub 'regression'" and "Intensity target = image"): ScrubRemediation gains regression, and
    # IntensityCorrectionTarget gains structural and functional (the image corrected). The old
    # target members stay, so every 0.8.0 document is valid unchanged.

    # 0.8.1 -> 0.8.2 (PATCH, pure re-stamp -- NO doc transform; 2026-12-24, the author: "Fix the
    # cutoffs"): TemporalFiltering.cutoff also takes the paper's words with their unit. A number
    # is still valid, so every 0.8.1 document is valid unchanged.

    # The re-stamp hops and the transforms fall through to the single stamp write below;
    # migrator_version is f-string-generated from SCHEMA_VERSION.
    out["schema_version"] = SCHEMA_VERSION
    out["written_under"] = source
    out["written_under_inferred"] = inferred
    out["migration"] = {
        "migrated_from": source,
        "migrator_version": f"spec.migrations/{source}->{SCHEMA_VERSION}/v1",
    }
    return out


def parse_any_version(doc: dict[str, Any]) -> Preprocessing:
    """Migrate-then-parse: the supported door for reading an archived ``Preprocessing`` of
    any supported version. Callers must not pin an old version module directly."""
    prep: Preprocessing = Preprocessing.model_validate(migrate_to_current(doc))
    return prep

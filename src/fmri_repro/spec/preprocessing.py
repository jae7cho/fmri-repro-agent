"""Preprocessing group for ReplicationSpec v0.1.0.

The 19-kind ordered preprocessing chain that replaces the
``Preprocessing`` stub in :mod:`fmri_repro.spec.v0_1_0`. Field-level spec is
authoritatively defined in ``docs/spec/preprocessing_catalog_v0.1.0.md``;
this module mirrors the acquisition-arm patterns one-for-one:

- Per-step :data:`FieldMeta` registry keyed by bare attribute name.
- Import-time bijection check (:func:`_check_step_bijection`) raises
  ``RuntimeError`` if any registry diverges from its step class.
- :func:`_validate_step_invariants` enforces ``field_id == attribute_name``
  and the ``inference_applicable`` invariant on every step's
  ``@model_validator(mode="after")``.
- Steps are siblings under a flat :data:`PreprocStep` discriminated union
  (discriminator: ``kind``). Operations COBIDAS groups under one reporting
  row but occurring at different pipeline stages are modeled as sibling
  kinds (e.g. ``despike`` + ``scrub``; ``ica_denoise`` + ``compcor`` +
  ``nuisance_regression``) with per-kind uniqueness.

The :class:`Preprocessing` model carries ``applies_to`` (acquisition
references), ``base_pipeline`` (a provenanced ``PipelineRef`` reference, or
explicit :class:`NotApplicable` for hand-rolled pipelines like Bassett 2011),
and the ordered ``steps`` list (list position IS the order — COBIDAS §4.3).

``base_pipeline`` is a 2-arm union:

- ``ProvenancedField[PipelineRef]`` — nested provenance. The outer arm carries
  the paper's claim about the base pipeline (Extracted / DeferredToCitation /
  MissingFromPaper / InferredDefault). The inner ``PipelineRef.version`` is
  itself a :class:`ProvenancedField[str]` so the version can be deferred or
  inferred independently from the pipeline identity.
- ``NotApplicable`` — the spec asserts no base pipeline (Bassett-style
  from-scratch). Coupling rule: ``NotApplicable + steps == []`` is rejected
  (no preprocessing at all is incoherent for a spec carrying functional data).
"""

from __future__ import annotations

from typing import Annotated, ClassVar, Generic, Literal, Self, TypeVar

from pydantic import BaseModel, Field, model_validator

from fmri_repro.spec.provenance import NotApplicable, ProvenancedField, Span
from fmri_repro.spec.refs import AcquisitionRef, FieldMeta

# ---------------------------------------------------------------------------
# Pipeline reference (used by ``Preprocessing.base_pipeline``)
# ---------------------------------------------------------------------------


class PipelineRef(BaseModel):
    """Reference to a base preprocessing pipeline (e.g. HCP MPP, fMRIPrep, CCS).

    ``name`` is plain — when a base pipeline is invoked the name is known.
    ``version`` is provenanced so it can carry one of:

    - :class:`Extracted` (paper states the pipeline version)
    - :class:`DeferredToCitation` with ``target_kind="pipeline"`` (paper cites
      the pipeline but doesn't pin a version)
    - :class:`InferredDefault` with ``version_default`` or
      ``date_inferred_version`` basis (Configurator filled in)
    - :class:`MissingFromPaper` + :class:`LeftMissing`

    Configurator/KB role only — the base pipeline is never expanded into
    stored steps.
    """

    name: str
    version: ProvenancedField[str]


T = TypeVar("T")


class SpecifiedTerm(BaseModel, Generic[T]):  # noqa: UP046
    """A recorded methodological term: the paper's verbatim words plus, when the
    synonym resolver produced one, the canonical member it maps to.

    Introduced in 0.5.0 to retype the five ``literal_type`` fields (``target_space``,
    ``target_surface``, ``surface_registration``, intensity ``convention``, temporal
    ``method``) so that recording a term NEVER depends on the resolver succeeding. A
    closed ``Literal`` made a stated-but-unresolvable term (bare "MNI") drop to
    ``MissingFromPaper`` — the spec asserting absence where there was presence, in the
    system whose thesis is that distinction. Here the verbatim term is always kept and
    ``resolved`` is optional, so the false-missing becomes structurally impossible.

    - ``verbatim`` — the paper's own words. ``None`` only when the value arrived via the
      inference arm (nothing was stated in the paper to quote).
    - ``resolved`` — the canonical enum member, when the resolver produced one; else ``None``.
    - ``resolution`` — the resolver's own verdict (``synonym_resolver.ResolveStatus`` with
      ``no_match`` and ``ambiguous`` folded to ``unrecognized``). This is PROVENANCE — it records why
      the resolver did (not) resolve, information previously discarded — NOT the completeness grader.
      Completeness is derived from the named-vs-unnamed heuristic on ``verbatim`` PLUS this field, not
      from this field alone: ``underspecified`` (bare "MNI") -> family-level; but ``unrecognized`` does
      NOT decide family-vs-absent — gordon ("EPI template") and power ("atlas space") are both
      ``unrecognized`` yet grade ``family_specified`` and ``absent`` respectively, and the gesture
      heuristic on ``verbatim`` is what separates them (see ``ground_truth/target_space_scoring_map.csv``).
      NOTE: folding ``no_match``/``ambiguous`` into one ``unrecognized`` discards a distinction — a mild
      irony in a change whose purpose is to stop discarding terms (the verbatim survives either way);
      revisit the fold if the resolver ever needs to explain WHY a term did not resolve.

      ``model_mapped`` (0.8.0, DESIGN_prompt_schema_2026-11 C7): ``resolved`` holds the member the
      extraction model read the paper's term as, and no alias of the field's table confirmed it.
      The member stands; the term is an alias candidate that came from a paper. Nothing writes this
      value until the prompts return the term and its member together.
    """

    verbatim: str | None = None
    resolved: T | None = None
    resolution: Literal["resolved", "underspecified", "unrecognized", "model_mapped"] = (
        "unrecognized"
    )


# ---------------------------------------------------------------------------
# Per-step FieldMeta registries
#
# One dict per step kind, keyed by the bare attribute name (NOT a dotted
# ``preprocessing.motion_correction.method`` path). Mirrors the per-arm
# acquisition registries.
#
# ``inference_applicable`` flags come from
# ``docs/spec/preprocessing_catalog_v0.1.0.md``; the conservative bias is
# extracted-or-missing unless a base pipeline supplies a defensible default.
# ---------------------------------------------------------------------------


NONSTEADYSTATE_REMOVAL_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "n_nonsteadystate_discarded": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
}


SLICE_TIME_CORRECTION_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "method": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
    "interpolation_order": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "reference": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "relative_to_motion_correction": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "interpolation": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
}


MOTION_CORRECTION_FIELD_META: dict[str, FieldMeta] = {
    # 2026-10-28 (docs/spec/preprocessing_catalog_v0.1.0.md §3, dated entry): the method's
    # inference arm is filled from a recognized base pipeline's documented realignment program or a
    # package-attributed tool (docs/design/DESIGN_motion_inference_arm.md, the author's F5). Was
    # False from v0.1.0: "extracted-or-missing unless a base pipeline supplies a defensible default".
    "method": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "reference_scan": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "similarity_metric": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "interpolation": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "transforms_combined": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "nonrigid": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "transform_type": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "fieldmap_unwarping": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "unwarping_method": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "slice_to_volume": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
}


# ``intended_fieldmap`` is structural (an AcquisitionRef | NotApplicable),
# not provenanced — excluded from this registry.
DISTORTION_CORRECTION_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "source": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "method": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "tool": FieldMeta(  # 0.6.1 (2026-11-03): the program, separate from the method family
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
}


# Anatomical-target steps (v0.3.0): brain_extraction + segmentation, admitted per the
# catalog (both COBIDAS D.3 mandatory) because functional steps consume their outputs.
BRAIN_EXTRACTION_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "parameters": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
    "method": FieldMeta(  # TOOL
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
    "manual_edits": FieldMeta(  # canonical
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
}


SEGMENTATION_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "method": FieldMeta(  # TOOL
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
    "tissue_classes": FieldMeta(  # canonical
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
}


COREGISTRATION_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "nonlinear_transform_type": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "transform": FieldMeta(
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
    "method": FieldMeta(
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
    "cost_function": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "interpolation": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
}


INTENSITY_CORRECTION_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "target": FieldMeta(
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
    "method": FieldMeta(
        justification_axis="both",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
}


SPATIAL_NORMALIZATION_FIELD_META: dict[str, FieldMeta] = {
    # ``target_space`` / ``resolution_mm`` are version_default-only (defensible
    # only when a base pipeline is named). KB integration landed (kb_client.
    # base_pipeline.fill_dependent_defaults gates on version certainty).
    "target_space": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "resolution_mm": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
        unit="mm",
    ),
    "method": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "warp": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "transform_type": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "interpolation": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "regularization": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
}


SURFACE_PROJECTION_FIELD_META: dict[str, FieldMeta] = {
    # ``target_surface`` / ``surface_registration`` are version_default-only
    # (defensible only when a base pipeline is named, e.g. HCP MPP → fsLR_32k
    # / MSMAll). KB integration landed.
    "target_surface": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "vol2surf_sampling": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "surface_registration": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "cifti": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
}


ICA_DENOISE_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "method": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "training_set": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "threshold": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "aggressive": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
}


COMPCOR_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "variant": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "n_components": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "variance_threshold": FieldMeta(
        justification_axis="pipeline",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
    "mask_source": FieldMeta(
        justification_axis="pipeline",
        # fix 3 (2026-11-05): the KB holds a pipeline default (DESIGN_kb_deferred_defaults.md);
        # ruling 1 (2026-11-05): only from a sourced KB entry
        inference_applicable=True,
        inference_requires_kb_source=True,
        source="derived",
    ),
}


# Conservative bias: every reported nuisance-regression param defaults to
# extracted-or-missing. Motion-expansion order is high-variance and
# prior-leaky (Extractor never infers it).
NUISANCE_REGRESSION_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "regressor_list": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "tissue_definition": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "tissue_signal_definition": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "motion_expansion": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "tissue_regressors": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "physio_regressors": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "physio_n_regressors": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
    "detrend": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "method": FieldMeta(  # TOOL (v0.3.0): closes the one substantive step with no tool field
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "filtering_integrated": FieldMeta(  # canonical (v0.3.0)
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
}


DESPIKE_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "method": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "threshold": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
}


SCRUB_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "method": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "criterion": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "threshold": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "remediation": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "interpolation_method": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
}


TEMPORAL_FILTERING_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 0.6.0, report v2 §1a
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "filter_type": FieldMeta(  # 0.6.0, report v2 §1a
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "pass_type": FieldMeta(  # 0.6.3, fix 5 (2026-11-05)
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "relative_to_regression": FieldMeta(  # 0.6.0, report v2 §1a
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "applied_to": FieldMeta(  # 0.6.0, report v2 §1a
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    # ``effective_band_hz`` is version_default-only when a base pipeline is
    # named — field_convention defaults would be confirmation-bias. KB
    # integration landed.
    "effective_band_hz": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
        unit="Hz",
    ),
    "method": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "low_hz": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
        unit="Hz",
    ),
    "high_hz": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
        unit="Hz",
    ),
    "order": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=True,
        source="derived",
    ),
    "cutoff": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "scale": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "nominal_band_hz": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
        unit="Hz",
    ),
}


INTENSITY_NORMALIZATION_FIELD_META: dict[str, FieldMeta] = {
    "scope": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    # ``convention`` / ``value`` are version_default-only (defensible only
    # when a base pipeline / software is known). KB integration landed.
    "convention": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "value": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
}


SPATIAL_SMOOTHING_FIELD_META: dict[str, FieldMeta] = {
    "performed": FieldMeta(  # 2026-10-28 (R2, DESIGN_coverage_expansion.md): performed first
        justification_axis="cobidas",
        inference_applicable=False,
        source="derived",
    ),
    "method": FieldMeta(  # 2026-10-28 (R1): a D.3 item with no field before this build
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "fwhm_mm": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
        unit="mm",
    ),
    "space": FieldMeta(
        justification_axis="both",
        inference_applicable=False,
        source="derived",
    ),
    "kernel_type": FieldMeta(
        justification_axis="both",
        inference_applicable=True,
        source="derived",
    ),
    "approach": FieldMeta(
        justification_axis="pipeline",
        inference_applicable=False,
        source="derived",
    ),
}


# ---------------------------------------------------------------------------
# Bijection + invariants helpers (mirror v0_1_0._check_arm_bijection /
# _validate_arm_invariants)
# ---------------------------------------------------------------------------


def _check_step_bijection(
    cls: type[BaseModel],
    registry: dict[str, FieldMeta],
) -> None:
    """Each step class's ``ProvenancedField`` attributes must equal its
    registry exactly. Module-level raising guard (not ``assert``: ``python -O``
    strips asserts and would silently disable the check)."""
    structural: frozenset[str] = getattr(cls, "STRUCTURAL_FIELDS", frozenset())
    provenanced = {n for n in cls.model_fields if n not in structural}
    expected = set(registry)
    if provenanced != expected:
        raise RuntimeError(
            f"{cls.__name__} registry/field mismatch: "
            f"missing_from_registry={provenanced - expected}, "
            f"extra_in_registry={expected - provenanced}"
        )


def _validate_step_invariants(
    step: BaseModel,
    registry: dict[str, FieldMeta],
) -> None:
    """field_id↔name consistency + ``inference_applicable`` invariant for one step.

    Raises ``ValueError`` on first violation; called from each step subclass's
    ``model_validator(mode="after")``."""
    structural: frozenset[str] = getattr(type(step), "STRUCTURAL_FIELDS", frozenset())
    for name in type(step).model_fields:
        if name in structural:
            continue
        pf = getattr(step, name)
        if pf is None:
            # 2026-10-28, schema 0.5.2: an OPTIONAL field absent from a document written under an
            # earlier schema (DESIGN_coverage_expansion.md B9). Nothing to check; the registry still
            # names it (bijection is on names).
            continue
        if pf.field_id != name:
            raise ValueError(
                f"field_id mismatch: attribute {name!r} has field_id {pf.field_id!r}, "
                f"expected {name!r}"
            )
        meta = registry[name]
        if not meta.inference_applicable and pf.inference.status == "INFERRED_DEFAULT":
            raise ValueError(
                f"{name}: inference_applicable=False — "
                "INFERRED_DEFAULT not permitted; use LEFT_MISSING."
            )
        if meta.inference_requires_kb_source and pf.inference.status == "INFERRED_DEFAULT":
            basis = pf.inference.basis
            if basis.basis_type not in ("version_default", "date_inferred_version") or not (
                (basis.note or "").strip()
            ):
                raise ValueError(
                    f"{name}: an inferred value here must come from a sourced KB entry "
                    "(the author's ruling 1, 2026-11-05); use LEFT_MISSING."
                )


# ---------------------------------------------------------------------------
# Step kinds — one class per ``kind`` discriminator value
#
# Every step model carries:
#   * ``kind: Literal["..."]`` — Pydantic discriminator (plain).
#   * ``cobidas_row: ClassVar[str]`` — COBIDAS D.3 row tag (or DIVERGENCE).
#   * ``STRUCTURAL_FIELDS: ClassVar[frozenset[str]]`` — names excluded from
#     the registry (``"kind"`` always; plus per-step structural pointers
#     like ``intended_fieldmap``).
#   * ``ARM_REGISTRY: ClassVar[dict[str, FieldMeta]]`` — pointer to the
#     per-kind registry.
#   * ``@model_validator(mode="after")`` calling
#     :func:`_validate_step_invariants`.
# ---------------------------------------------------------------------------


# 1. NonsteadystateRemoval — COBIDAS T1 stabilization
class NonsteadystateRemoval(BaseModel):
    kind: Literal["nonsteadystate_removal"] = "nonsteadystate_removal"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    n_nonsteadystate_discarded: ProvenancedField[int]

    cobidas_row: ClassVar[str] = "T1_stabilization"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = NONSTEADYSTATE_REMOVAL_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, NONSTEADYSTATE_REMOVAL_FIELD_META)
        return self


# 2. SliceTimeCorrection — COBIDAS slice time correction
SliceTimingReference = Literal["first", "middle", "specific_slice", "specific_time"]
SliceTimingRelativeToMC = Literal["before", "after"]
SliceTimingInterpolation = Literal["linear", "spline", "sinc"]
# 2026-10-28: D.3 asks the slice-timing software/method; the tool field this class lacked.
SliceTimingMethod = Literal["fsl_slicetimer", "spm_slice_timing", "afni_3dtshift", "other"]


class SliceTimeCorrection(BaseModel):
    kind: Literal["slice_time_correction"] = "slice_time_correction"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    method: ProvenancedField[SpecifiedTerm[SliceTimingMethod]] | None = None
    reference: ProvenancedField[SpecifiedTerm[SliceTimingReference]]
    relative_to_motion_correction: ProvenancedField[SpecifiedTerm[SliceTimingRelativeToMC]]
    interpolation: ProvenancedField[SpecifiedTerm[SliceTimingInterpolation]]
    interpolation_order: ProvenancedField[int] | None = None

    cobidas_row: ClassVar[str] = "slice_time_correction"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = SLICE_TIME_CORRECTION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, SLICE_TIME_CORRECTION_FIELD_META)
        return self


# 3. MotionCorrection — COBIDAS motion correction
MotionCorrectionMethod = Literal["mcflirt", "spm_realign", "afni_3dvolreg", "ants", "other"]
MotionReferenceScan = Literal["first", "middle", "mean", "specific"]
MotionSimilarityMetric = Literal["normalized_correlation", "mutual_information", "ssd", "other"]
MotionInterpolation = Literal["linear", "spline", "sinc", "other"]


class MotionCorrection(BaseModel):
    kind: Literal["motion_correction"] = "motion_correction"
    # 0.5.1: the four closed Literals retype to SpecifiedTerm[X] (the v0.5.0 pattern) — the corpus
    # already exceeds MotionCorrectionMethod's members (ICA-AROMA, Cox-1996b, WashU in-house rigid-body),
    # so a raw Literal would reintroduce the false-missing the retype fixed.
    method: ProvenancedField[SpecifiedTerm[MotionCorrectionMethod]]
    reference_scan: ProvenancedField[SpecifiedTerm[MotionReferenceScan]]
    similarity_metric: ProvenancedField[SpecifiedTerm[MotionSimilarityMetric]]
    interpolation: ProvenancedField[SpecifiedTerm[MotionInterpolation]]
    # 0.5.1: COBIDAS D.3 bullet 6 — "whether image transformations are combined to allow a single
    # interpolation" (attested by poldrack; canonical in HCP fMRIVolume). Bool sibling of nonrigid.
    transforms_combined: ProvenancedField[bool]
    nonrigid: ProvenancedField[bool]
    transform_type: ProvenancedField[str]
    fieldmap_unwarping: ProvenancedField[bool]
    unwarping_method: ProvenancedField[str]
    slice_to_volume: ProvenancedField[bool]

    cobidas_row: ClassVar[str] = "motion_correction"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = MOTION_CORRECTION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, MOTION_CORRECTION_FIELD_META)
        return self


# 4. DistortionCorrection — COBIDAS distortion + gradient-distortion correction
DistortionSource = Literal["susceptibility_fieldmap", "gradient_nonlinearity", "fieldmap_less"]
# 0.6.1 (2026-11-03, the author's ruling): ``method`` names the method FAMILY, the program goes in
# ``tool``. The families are reverse_phase_encoding and fieldmap (and other). The five members that
# name programs stay valid so a 0.6.0 document parses unchanged (additive); new extractions put them
# in ``tool``.
DistortionMethod = Literal[
    "reverse_phase_encoding",
    "fieldmap",
    "gradient_nonlinearity_correction",  # 0.6.2 (2026-11-03, the author's ruling)
    # 0.8.0 (C9, 2026-11-25): the family that uses no field map (registration-based correction).
    # ``sdc_fieldmapless`` below is a program member of 0.6.0 and stays what it was.
    "fieldmap_less",
    "topup",
    "fugue",
    "gradunwarp",
    "sdc_fieldmapless",
    "other",
]
DistortionTool = Literal["topup", "fugue", "gradunwarp", "sdc_fieldmapless", "other"]


class DistortionCorrection(BaseModel):
    kind: Literal["distortion_correction"] = "distortion_correction"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    # 0.6.0 (2026-10-29, DESIGN_report_v2.md §1b): a list -- papers list more than one.
    source: ProvenancedField[list[SpecifiedTerm[DistortionSource]]]
    method: ProvenancedField[list[SpecifiedTerm[DistortionMethod]]]
    # 0.6.1 (2026-11-03): the program, separate from the method family. OPTIONAL: a 0.6.0 document
    # parses with it absent and renders unchanged.
    tool: ProvenancedField[list[SpecifiedTerm[DistortionTool]]] | None = None
    intended_fieldmap: AcquisitionRef | NotApplicable

    cobidas_row: ClassVar[str] = "distortion_correction"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind", "intended_fieldmap"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = DISTORTION_CORRECTION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, DISTORTION_CORRECTION_FIELD_META)
        return self


# 4c. BrainExtraction — anatomical-target (v0.3.0); COBIDAS D.3 mandatory. Feeds
# coregistration (skull-stripped T1). `parameters` deliberately omitted: no canonical
# cross-tool param (BET's -f has no BET/3dSkullStrip/recon-all/SynthStrip analogue).
BrainExtractionMethod = Literal[
    "bet", "afni_3dskullstrip", "freesurfer_recon_all", "ants", "synthstrip", "other"
]


class BrainExtraction(BaseModel):
    kind: Literal["brain_extraction"] = "brain_extraction"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    method: ProvenancedField[SpecifiedTerm[BrainExtractionMethod]]  # TOOL
    # D.3 "Parameter choices (e.g. BET's fractional intensity threshold)": free text, the paper's
    # words (the catalog's deferral of this item is overridden by R1).
    parameters: ProvenancedField[str] | None = None
    manual_edits: ProvenancedField[bool]  # canonical

    cobidas_row: ClassVar[str] = "brain_extraction"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = BRAIN_EXTRACTION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, BRAIN_EXTRACTION_FIELD_META)
        return self


# 4d. Segmentation — anatomical-target (v0.3.0); COBIDAS D.3 mandatory. Produces the WM/CSF
# masks that NuisanceRegression.tissue_regressors and CompCor consume. `csf` here is the CSF
# tissue class, deliberately distinct from TissueRegressor.ventricles (a narrower mask).
SegmentationMethod = Literal[
    "fsl_fast", "spm_segment", "freesurfer_recon_all", "ants_atropos", "other"
]
TissueClass = Literal["gray_matter", "white_matter", "csf"]


class Segmentation(BaseModel):
    kind: Literal["segmentation"] = "segmentation"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    method: ProvenancedField[SpecifiedTerm[SegmentationMethod]]  # TOOL
    tissue_classes: ProvenancedField[list[SpecifiedTerm[TissueClass]]]  # canonical

    cobidas_row: ClassVar[str] = "segmentation"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = SEGMENTATION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, SEGMENTATION_FIELD_META)
        return self


# 5. Coregistration — COBIDAS function↔structure intra-subject coregistration
CoregistrationTransform = Literal["rigid", "affine", "nonlinear"]
CoregistrationMethod = Literal["flirt_bbr", "flirt", "spm_coreg", "bbregister", "ants", "other"]
# 0.8.0 (C9, 2026-11-25): "other", which the extraction prompt has offered for this field without
# the vocabulary holding it.
CoregistrationCostFunction = Literal[
    "correlation_ratio", "mutual_information", "boundary_based", "ssd", "other"
]
CoregistrationInterpolation = Literal["linear", "spline", "sinc", "other"]


class Coregistration(BaseModel):
    kind: Literal["coregistration"] = "coregistration"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    transform: ProvenancedField[SpecifiedTerm[CoregistrationTransform]]
    # D.3 "if nonlinear, type of transformation": free text, the paper's words.
    nonlinear_transform_type: ProvenancedField[str] | None = None
    method: ProvenancedField[SpecifiedTerm[CoregistrationMethod]]
    cost_function: ProvenancedField[SpecifiedTerm[CoregistrationCostFunction]]
    interpolation: ProvenancedField[SpecifiedTerm[CoregistrationInterpolation]]

    cobidas_row: ClassVar[str] = "function_structure_intrasubject_coregistration"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = COREGISTRATION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, COREGISTRATION_FIELD_META)
        return self


# 6. IntensityCorrection — COBIDAS intensity correction
# 0.8.1 (2026-12-08, the author: "Intensity target = image"): the target is the image corrected,
# "structural" or "functional". The artifact members are kept so stored documents stay valid; the
# prompt no longer offers them (the artifact is the method's and the row's, not the target's).
IntensityCorrectionTarget = Literal["bias_field", "interleaved_slice", "structural", "functional"]
IntensityCorrectionMethod = Literal["n4", "fast_bias", "other"]


class IntensityCorrection(BaseModel):
    kind: Literal["intensity_correction"] = "intensity_correction"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    target: ProvenancedField[SpecifiedTerm[IntensityCorrectionTarget]]
    method: ProvenancedField[SpecifiedTerm[IntensityCorrectionMethod]]

    cobidas_row: ClassVar[str] = "intensity_correction"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = INTENSITY_CORRECTION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, INTENSITY_CORRECTION_FIELD_META)
        return self


# 7. SpatialNormalization — COBIDAS intersubject registration (volume only)
TargetSpace = Literal[
    "MNI152NLin6Asym",
    "MNI152NLin2009cAsym",
    "Talairach",
    "native_volume",
    # study_specific (v0.4.1): a template CONSTRUCTED for this study — developmental/cohort/
    # precision. A specified methodological choice, distinct from native_volume (no template)
    # and from absent (unreported).
    "study_specific",
    "other",
]
# "ants" (v0.3.0): plain tool member, mirroring CoregistrationMethod/MotionCorrectionMethod.
# Lets "non-rigid registration using ANTs" record method=ants without asserting SyN.
SpatialNormalizationMethod = Literal[
    "fnirt", "ants", "ants_syn", "spm_normalise", "dartel", "other"
]
WarpType = Literal["rigid", "affine", "nonlinear"]
SpatialNormalizationInterpolation = Literal["linear", "spline", "sinc", "other"]


class SpatialNormalization(BaseModel):
    kind: Literal["spatial_normalization"] = "spatial_normalization"
    target_space: ProvenancedField[SpecifiedTerm[TargetSpace]]
    resolution_mm: ProvenancedField[float]
    # 0.8.0 (B2, 2026-11-25): the two closed Literals retyped to SpecifiedTerm[X], the 0.5.0
    # pattern, so a tool or a transform class the vocabulary lacks keeps the paper's words.
    method: ProvenancedField[SpecifiedTerm[SpatialNormalizationMethod]]
    warp: ProvenancedField[SpecifiedTerm[WarpType]]
    transform_type: ProvenancedField[str]
    interpolation: ProvenancedField[SpatialNormalizationInterpolation]
    regularization: ProvenancedField[str]

    cobidas_row: ClassVar[str] = "intersubject_registration_volume"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = SPATIAL_NORMALIZATION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, SPATIAL_NORMALIZATION_FIELD_META)
        return self


# 8. SurfaceProjection — DIVERGENCE (split out of intersubject registration)
TargetSurface = Literal[
    "native",
    "fsaverage",
    "fsaverage5",
    "fsaverage6",
    "fsLR_32k",
    "fsLR_164k",
    "other",
]
Vol2SurfSampling = Literal["ribbon_constrained", "trilinear", "nearest"]
SurfaceRegistration = Literal["freesurfer_recon", "msm_sulc", "msm_all", "other"]


class SurfaceProjection(BaseModel):
    kind: Literal["surface_projection"] = "surface_projection"
    target_surface: ProvenancedField[SpecifiedTerm[TargetSurface]]
    vol2surf_sampling: ProvenancedField[Vol2SurfSampling]
    surface_registration: ProvenancedField[SpecifiedTerm[SurfaceRegistration]]
    cifti: ProvenancedField[bool]

    cobidas_row: ClassVar[str] = "surface_projection"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = SURFACE_PROJECTION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, SURFACE_PROJECTION_FIELD_META)
        return self


# 9a. ICADenoise — COBIDAS artifact + structured noise removal (sibling)
ICADenoiseMethod = Literal["fix", "aroma"]


class ICADenoise(BaseModel):
    kind: Literal["ica_denoise"] = "ica_denoise"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    # 0.6.0 (2026-10-29, DESIGN_report_v2.md §1b): a list -- papers list more than one.
    method: ProvenancedField[list[SpecifiedTerm[ICADenoiseMethod]]]
    training_set: ProvenancedField[str]
    threshold: ProvenancedField[float]
    aggressive: ProvenancedField[bool]

    cobidas_row: ClassVar[str] = "artifact_structured_noise_removal"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = ICA_DENOISE_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, ICA_DENOISE_FIELD_META)
        return self


# 9b. CompCor — COBIDAS artifact + structured noise removal (sibling)
CompCorVariant = Literal["a", "t"]


class CompCor(BaseModel):
    kind: Literal["compcor"] = "compcor"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    # 0.6.0 (2026-10-29, DESIGN_report_v2.md §1b): a list -- papers list more than one.
    variant: ProvenancedField[list[SpecifiedTerm[CompCorVariant]]]
    n_components: ProvenancedField[int]
    variance_threshold: ProvenancedField[float]
    mask_source: ProvenancedField[str]

    cobidas_row: ClassVar[str] = "artifact_structured_noise_removal"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = COMPCOR_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, COMPCOR_FIELD_META)
        return self


# 9c. NuisanceRegression — COBIDAS artifact + structured noise removal (sibling)
# 0.8.0 (B1, 2026-11-25): "12param", the six parameters and their first derivatives.
MotionExpansion = Literal["none", "6param", "12param", "friston24", "volterra"]
TissueRegressor = Literal["whole_brain", "gray_matter", "white_matter", "ventricles"]
PhysioRegressor = Literal["retroicor", "rvt", "none"]
Detrend = Literal["linear", "quadratic", "none"]
# v0.3.0: the tool discriminator this step previously lacked. "custom" = an author-written /
# in-house implementation (information); "other" = an unlisted named tool. Kept distinct.
NuisanceRegressionMethod = Literal[
    "afni_3dtproject",
    "afni_3dbandpass",
    "afni_3ddeconvolve",
    "fsl_regfilt",
    "spm",
    "nilearn",
    "custom",
    "other",
]


class NuisanceRegression(BaseModel):
    kind: Literal["nuisance_regression"] = "nuisance_regression"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    # D.3 "specify regressors used": the regressors as the paper lists them, free text.
    regressor_list: ProvenancedField[str] | None = None
    motion_expansion: ProvenancedField[SpecifiedTerm[MotionExpansion]]
    tissue_regressors: ProvenancedField[list[SpecifiedTerm[TissueRegressor]]]
    # D.3 "Tissue definition (e.g., a priori seed, automatic segmentation, spatial regression)" and
    # "Signal definition (e.g., mean of voxels, first singular vector)": free text, the paper's words.
    tissue_definition: ProvenancedField[str] | None = None
    tissue_signal_definition: ProvenancedField[str] | None = None
    # 0.6.0 (2026-10-29, DESIGN_report_v2.md §1b): a list -- papers list more than one.
    physio_regressors: ProvenancedField[list[SpecifiedTerm[PhysioRegressor]]]
    physio_n_regressors: ProvenancedField[int]
    detrend: ProvenancedField[SpecifiedTerm[Detrend]]
    method: ProvenancedField[SpecifiedTerm[NuisanceRegressionMethod]]  # TOOL (v0.3.0)
    filtering_integrated: ProvenancedField[bool]
    """Whether temporal bandpass filtering was applied SIMULTANEOUSLY within the same
    regression model (True; one step, e.g. AFNI 3dTproject) versus as a SEPARATE sequential
    operation (False; multi-step). Canonical / tool-independent: a paper may describe
    simultaneous regression+filtering without naming 3dTproject, or name 3dTproject alongside
    a separate bandpass. Grounding: Hallquist, Hwang & Luna (2013, NeuroImage 82:208-225) --
    sequential bandpass-then-regression reintroduces nuisance variance. Band edges stay on
    ``temporal_filtering``; only the integration fact lives here (no cross-step validator)."""

    cobidas_row: ClassVar[str] = "artifact_structured_noise_removal"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = NUISANCE_REGRESSION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, NUISANCE_REGRESSION_FIELD_META)
        return self


# 10a. Despike — COBIDAS volume censoring (sibling, early)
DespikeMethod = Literal["afni_3dDespike", "other"]


class Despike(BaseModel):
    kind: Literal["despike"] = "despike"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    method: ProvenancedField[SpecifiedTerm[DespikeMethod]]
    threshold: ProvenancedField[float]

    cobidas_row: ClassVar[str] = "volume_censoring"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = DESPIKE_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, DESPIKE_FIELD_META)
        return self


# 10b. Scrub — COBIDAS volume censoring (sibling, late)
# 0.8.0 (C9, 2026-11-25): "global_signal", a threshold on the change of the whole-brain average
# signal (schwartz_2018: "> 3 standard deviations of average signal"). "bold_pct" is a percentage
# BOLD change and had been forced onto it.
ScrubCriterion = Literal["fd_power", "fd_jenkinson", "dvars", "bold_pct", "global_signal"]
# 0.8.1 (2026-12-08, the author: "Scrub 'regression'"): "regression", flagged volumes modelled by
# their own regressors in the nuisance regression (CONN's scrubbing; achuthan_2023), not removed.
ScrubRemediation = Literal["censor", "interpolate", "regression"]
ScrubInterpolationMethod = Literal["spline", "spectral", "other"]
# 2026-10-28: D.3 asks the censoring software/method; the tool field this class lacked.
ScrubMethod = Literal["afni_3dtproject", "fsl_motion_outliers", "custom", "other"]


class Scrub(BaseModel):
    kind: Literal["scrub"] = "scrub"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    method: ProvenancedField[SpecifiedTerm[ScrubMethod]] | None = None
    # 0.6.0 (2026-10-29, DESIGN_report_v2.md §1b): a list -- papers list more than one.
    criterion: ProvenancedField[list[SpecifiedTerm[ScrubCriterion]]]
    # 0.8.0 (C9, 2026-11-25): a list of thresholds, where one number had served every criterion
    # (schwartz_2018 states 3 SD for the average signal and 0.5 mm for FD; 3.0 was kept and 0.5
    # lost). The list can hold a threshold for each criterion. Nothing checks it against
    # ``criterion``: a position does not say which criterion a number belongs to, also when the
    # two lists have the same length. A document written before 0.8.0 holds one number whatever
    # the criteria, and so does the extraction until its prompt asks for more. The unit stays in
    # the quote, as before.
    threshold: ProvenancedField[list[float]]
    remediation: ProvenancedField[SpecifiedTerm[ScrubRemediation]]
    interpolation_method: ProvenancedField[SpecifiedTerm[ScrubInterpolationMethod]]

    cobidas_row: ClassVar[str] = "volume_censoring"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = SCRUB_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, SCRUB_FIELD_META)
        return self


# 11. TemporalFiltering — DIVERGENCE (added as a discrete step)
TemporalFilteringMethod = Literal["butterworth_bandpass", "highpass_only", "wavelet_decomposition"]


# 0.6.0 (2026-10-29, DESIGN_report_v2.md §1a): what the coverage call asks of a filter.
TemporalFilterType = Literal["butterworth", "fir", "iir", "ideal_fft", "chebyshev", "other"]
# 0.6.3 (2026-11-05, fix 5 after stress_v1): the band's shape, apart from the filter's design. The
# six stress papers the checking pass said filter_type missed all named a pass type ("high-pass",
# "band-pass"), which filter_type (butterworth, fir, ...) has no member for.
TemporalPassType = Literal["high_pass", "low_pass", "band_pass"]
TemporalFilteringRelativeToRegression = Literal["before", "after", "simultaneous"]


class TemporalFiltering(BaseModel):
    kind: Literal["temporal_filtering"] = "temporal_filtering"
    # 0.6.0 (2026-10-29, DESIGN_report_v2.md §1a): asked on the coverage call (temporal/volume).
    # OPTIONAL, so a document written before 0.6.0 parses unchanged. ``filter_type`` is the filter
    # family (Butterworth, FIR, ...), separate from ``method``'s band shape, which stays untargeted.
    performed: ProvenancedField[bool] | None = None
    filter_type: ProvenancedField[SpecifiedTerm[TemporalFilterType]] | None = None
    pass_type: ProvenancedField[SpecifiedTerm[TemporalPassType]] | None = None  # 0.6.3
    relative_to_regression: (
        ProvenancedField[SpecifiedTerm[TemporalFilteringRelativeToRegression]] | None
    ) = None
    applied_to: ProvenancedField[str] | None = None
    # Method-independent canonical band. For butterworth this is the passband;
    # for wavelet this is the scale's nominal frequency support — NOT a passband.
    effective_band_hz: ProvenancedField[tuple[float | None, float | None]]
    method: ProvenancedField[TemporalFilteringMethod]
    # butterworth_bandpass per-method params
    low_hz: ProvenancedField[float]
    high_hz: ProvenancedField[float]
    order: ProvenancedField[int]
    # highpass_only per-method param. 0.8.2 (2026-12-24, the author: "Fix the cutoffs"): a cutoff
    # the paper gives in another unit than Hz, in its words with the unit ("128 s", "sigma = 50 s"),
    # which ``effective_band_hz`` cannot hold. A bare number is still valid, as before 0.8.2.
    cutoff: ProvenancedField[float | str]
    # wavelet_decomposition per-method params
    scale: ProvenancedField[int]
    nominal_band_hz: ProvenancedField[tuple[float, float]]

    cobidas_row: ClassVar[str] = "temporal_filtering"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = TEMPORAL_FILTERING_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, TEMPORAL_FILTERING_FIELD_META)
        self._check_band_consistency()
        return self

    def _check_band_consistency(self) -> None:
        """Cross-field check: for ``butterworth_bandpass``, the canonical
        ``effective_band_hz`` must match ``(low_hz, high_hz)`` when all three
        sides are EXTRACTED. For ``wavelet_decomposition``, the canonical band
        must match ``nominal_band_hz`` when both are EXTRACTED. ``highpass_only``
        skips (cutoff units vary; no enforced cross-check)."""

        method_value = _extracted_value(self.method)
        if method_value is None:
            return  # method unknown — nothing to enforce

        eff = _extracted_value(self.effective_band_hz)
        if eff is None:
            return  # canonical band unknown — nothing to enforce

        if method_value == "butterworth_bandpass":
            low = _extracted_value(self.low_hz)
            high = _extracted_value(self.high_hz)
            if low is None or high is None:
                return
            if eff != (low, high):
                raise ValueError(
                    f"temporal_filtering: effective_band_hz={eff} disagrees with "
                    f"(low_hz, high_hz)=({low}, {high}) for method=butterworth_bandpass"
                )
        elif method_value == "wavelet_decomposition":
            nominal = _extracted_value(self.nominal_band_hz)
            if nominal is None:
                return
            if eff != nominal:
                raise ValueError(
                    f"temporal_filtering: effective_band_hz={eff} disagrees with "
                    f"nominal_band_hz={nominal} for method=wavelet_decomposition"
                )


def _extracted_value(pf: ProvenancedField) -> object | None:
    """Return ``pf.extraction.value`` iff status==EXTRACTED, else ``None``.

    Used by cross-field consistency checks that skip when either side is
    Missing/Deferred/Inferred — we never invent a value to compare against."""
    return pf.extraction.value if pf.extraction.status == "EXTRACTED" else None


# 12. IntensityNormalization — COBIDAS intensity normalization (non-mandatory)
IntensityNormalizationScope = Literal["per_run", "global"]
#: Named intensity-normalization conventions. The whole point of this being a
#: typed literal is the mean/median/value distinction — keep each member
#: annotated with what it actually does.
IntensityNormalizationConvention = Literal[
    # SPM: scale 4D so the global grand mean equals 100 (mean-based, single factor).
    "spm_grand_mean_100",
    # FSL FEAT / HCP `-ing 10000` / fslmaths -ing: scale 4D so the global grand
    # mean equals 10000 (mean-based, single factor).
    "fsl_grand_mean_10000",
    # FSL/Nipype per-volume convention: scale each volume so its median equals
    # 10000 (median-based, per-volume — not the same as `-ing`).
    "fsl_median_10000",
    # Scale so the global median = 1000 (Mueller 2021).
    "global_median_1000",
    # Scale so the global mode = 1000 (Power 2014, Poldrack 2015; WashU/Petersen-lab).
    "global_mode_1000",
    "other",
]


class IntensityNormalization(BaseModel):
    kind: Literal["intensity_normalization"] = "intensity_normalization"
    scope: ProvenancedField[IntensityNormalizationScope]
    convention: ProvenancedField[SpecifiedTerm[IntensityNormalizationConvention]]
    value: ProvenancedField[float]

    cobidas_row: ClassVar[str] = "intensity_normalization"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = INTENSITY_NORMALIZATION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, INTENSITY_NORMALIZATION_FIELD_META)
        return self


# 13. SpatialSmoothing — COBIDAS spatial smoothing
SmoothingSpace = Literal["native_volume", "native_surface", "mni_volume", "template_surface"]
SmoothingKernelType = Literal["gaussian", "other"]
SmoothingApproach = Literal["fixed_kernel", "iterate_to_fwhm"]
# 2026-10-28: D.3 asks the smoothing software/method; the tool field this class lacked.
SmoothingMethod = Literal[
    "fsl_susan",
    "fsl_fslmaths",
    "spm_smooth",
    "afni_3dmerge",
    "afni_3dblurtofwhm",
    "workbench",
    "other",
]


class SpatialSmoothing(BaseModel):
    kind: Literal["spatial_smoothing"] = "spatial_smoothing"
    # 2026-10-28, schema 0.5.2 (DESIGN_coverage_expansion.md B2/B3/B9): ``performed`` first, the D.3
    # items this class lacked, and the closed Literals retyped to SpecifiedTerm[X] (the 0.5.0/0.5.1
    # pattern). The new fields are OPTIONAL: a 0.5.1 document parses with them absent and renders
    # unchanged; a natively written 0.5.2 record carries every one (_assemble sets them).
    performed: ProvenancedField[bool] | None = None
    method: ProvenancedField[SpecifiedTerm[SmoothingMethod]] | None = None
    fwhm_mm: ProvenancedField[float]
    space: ProvenancedField[SpecifiedTerm[SmoothingSpace]]
    kernel_type: ProvenancedField[SpecifiedTerm[SmoothingKernelType]]
    approach: ProvenancedField[SpecifiedTerm[SmoothingApproach]]

    cobidas_row: ClassVar[str] = "spatial_smoothing"
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = SPATIAL_SMOOTHING_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, SPATIAL_SMOOTHING_FIELD_META)
        return self


# 14. TemporalStandardization — DIVERGENCE (added as a discrete step): per-voxel
# temporal standardization of the BOLD signal (z-score across time). Terminal
# conditioning before analysis. NOT intensity magnitude scaling (that is
# IntensityNormalization); NOT standardization of regressors/components/features/
# connectivity (those are analysis-stage). The object is the preprocessed BOLD
# signal itself. Liu 2013, Cho 2021. The impossibility of a target magnitude is
# structural here — this step has no ``value`` field (replacing the former
# IntensityNormalization._zscore_has_no_magnitude validator).
TemporalStandardizationMethod = Literal["voxel_temporal_zscore", "other"]


TEMPORAL_STANDARDIZATION_FIELD_META: dict[str, FieldMeta] = {
    "method": FieldMeta(
        justification_axis="both",
        inference_applicable=False,  # do not infer a standardization method
        source="derived",
    ),
}


class TemporalStandardization(BaseModel):
    kind: Literal["temporal_standardization"] = "temporal_standardization"
    method: ProvenancedField[SpecifiedTerm[TemporalStandardizationMethod]]

    cobidas_row: ClassVar[str] = "DIVERGENCE"  # no COBIDAS D.3 row for signal standardization
    STRUCTURAL_FIELDS: ClassVar[frozenset[str]] = frozenset({"kind"})
    ARM_REGISTRY: ClassVar[dict[str, FieldMeta]] = TEMPORAL_STANDARDIZATION_FIELD_META

    @model_validator(mode="after")
    def _check_invariants(self) -> Self:
        _validate_step_invariants(self, TEMPORAL_STANDARDIZATION_FIELD_META)
        return self


# ---------------------------------------------------------------------------
# Module-level bijection guards — raise on import if any registry diverges
# from its class.
# ---------------------------------------------------------------------------
_check_step_bijection(NonsteadystateRemoval, NONSTEADYSTATE_REMOVAL_FIELD_META)
_check_step_bijection(SliceTimeCorrection, SLICE_TIME_CORRECTION_FIELD_META)
_check_step_bijection(MotionCorrection, MOTION_CORRECTION_FIELD_META)
_check_step_bijection(DistortionCorrection, DISTORTION_CORRECTION_FIELD_META)
_check_step_bijection(BrainExtraction, BRAIN_EXTRACTION_FIELD_META)
_check_step_bijection(Segmentation, SEGMENTATION_FIELD_META)
_check_step_bijection(Coregistration, COREGISTRATION_FIELD_META)
_check_step_bijection(IntensityCorrection, INTENSITY_CORRECTION_FIELD_META)
_check_step_bijection(SpatialNormalization, SPATIAL_NORMALIZATION_FIELD_META)
_check_step_bijection(SurfaceProjection, SURFACE_PROJECTION_FIELD_META)
_check_step_bijection(ICADenoise, ICA_DENOISE_FIELD_META)
_check_step_bijection(CompCor, COMPCOR_FIELD_META)
_check_step_bijection(NuisanceRegression, NUISANCE_REGRESSION_FIELD_META)
_check_step_bijection(Despike, DESPIKE_FIELD_META)
_check_step_bijection(Scrub, SCRUB_FIELD_META)
_check_step_bijection(TemporalFiltering, TEMPORAL_FILTERING_FIELD_META)
_check_step_bijection(IntensityNormalization, INTENSITY_NORMALIZATION_FIELD_META)
_check_step_bijection(SpatialSmoothing, SPATIAL_SMOOTHING_FIELD_META)
_check_step_bijection(TemporalStandardization, TEMPORAL_STANDARDIZATION_FIELD_META)


# ---------------------------------------------------------------------------
# Discriminated step union — flat siblings, no nested unions.
# ---------------------------------------------------------------------------
PreprocStep = Annotated[
    NonsteadystateRemoval
    | SliceTimeCorrection
    | MotionCorrection
    | DistortionCorrection
    | BrainExtraction
    | Segmentation
    | Coregistration
    | IntensityCorrection
    | SpatialNormalization
    | SurfaceProjection
    | ICADenoise
    | CompCor
    | NuisanceRegression
    | Despike
    | Scrub
    | TemporalFiltering
    | IntensityNormalization
    | SpatialSmoothing
    | TemporalStandardization,
    Field(discriminator="kind"),
]


# ---------------------------------------------------------------------------
# Preprocessing model + version stamp
# ---------------------------------------------------------------------------

# The current model version. Preprocessing is the independently-parseable root the emitter
# ships (``to_json`` dumps it), so the version stamp lives here — not on the ad-hoc batch
# wrapper (which detaches the moment the inner object is lifted out). StudySpec's pinned
# ``schema_version`` is asserted equal to this by the current versioned root.
SCHEMA_VERSION = "0.8.2"


class MigrationInfo(BaseModel):
    """Present ONLY on a Preprocessing that was forward-migrated from an older schema.

    Self-describing per the same principle as ``INFERRED_DEFAULT`` carrying its basis: a
    third party can tell the document was migrated, from what, and by which migrator."""

    migrated_from: str  # immediate source schema version of the migration hop
    migrator_version: str  # identifier of the migrator that produced this document


class SoftwareMention(BaseModel):
    """One piece of software the paper names (0.6.0, 2026-10-29, DESIGN_report_v2.md §1c).

    ``name`` as written; ``version`` only when the paper states a SEPARATE version string (a version
    fused into the name, "SPM12", stays in the name -- the Q1 rule); ``used_for`` the paper's words
    for what it was used for, when stated. Feeds the rebuilt Software row (D.3: "for each software
    used, be sure to include version and revision number")."""

    name: str
    version: str | None = None
    used_for: str | None = None


class StepOrderPart(BaseModel):
    """An order of processing steps the paper states for one part of its work only (0.7.0;
    DESIGN_applies_to.md §2: power_2014's Part III replaces censored frames between regression and
    filtering). ``applies_to`` is the paper's words for the part; ``applies_to_verified`` is False
    when those words are not in the stating sentences (shown unverified, never dropped)."""

    kinds: list[str] = Field(min_length=2)
    applies_to: str = Field(min_length=1)
    applies_to_verified: bool = True
    spans: list[Span] = Field(min_length=1)
    # 0.7.1 (2026-11-11, Stage 2b item 3): where the part's words were found when not in the stating
    # sentences (anywhere in the methods text, headings included); empty when they were, or nowhere.
    applies_to_spans: list[Span] = Field(default_factory=list)


class Preprocessing(BaseModel):
    """One ordered preprocessing pipeline applied to one or more functional
    acquisitions in the same :class:`ReplicationSpec`.

    Version stamp (v0.3.0+): ``schema_version`` records which model this document
    conforms to; ``written_under`` records the schema version the *extractor* targeted.
    They are equal for a natively-written document and diverge only after migration
    (then ``migration`` is populated). ``written_under_inferred`` is True when a migrator
    could not read the source version from the document and inferred it from stamp-absence
    — provenance about the provenance, so an inferred source version never masquerades as
    an observed one.

    Validation:
      * Per-kind uniqueness on ``steps`` (one step per ``kind``); sibling
        kinds (``despike`` + ``scrub``; ``ica_denoise`` + ``compcor`` +
        ``nuisance_regression``) are admitted because their ``kind`` values
        differ.
      * ``applies_to`` referential integrity and the functional-partition
        rule (every functional acquisition covered exactly once across all
        ``Preprocessing`` entries in the spec) are enforced at the
        :class:`ReplicationSpec` level.
    """

    schema_version: Literal["0.8.2"] = "0.8.2"
    written_under: str | None = None  # None on input -> normalized to schema_version below
    written_under_inferred: bool = False
    migration: MigrationInfo | None = None
    applies_to: list[AcquisitionRef] = Field(min_length=1)
    base_pipeline: ProvenancedField[PipelineRef] | NotApplicable
    steps: list[PreprocStep] = Field(default_factory=list)
    # 0.6.0 (2026-10-29, DESIGN_report_v2.md §1c): every piece of software the paper names, each
    # with its own quote. OPTIONAL: absent on a document written before 0.6.0 and on the
    # per-acquisition path, which then keeps the base-pipeline-only Software row.
    software_mentions: list[ProvenancedField[SoftwareMention]] | None = None
    # 0.6.0 (2026-10-29, DESIGN_report_v2.md §1d): where ``steps``' order came from. "paper": the
    # paper states the order of every step it reports; "partial": it orders some, the rest follow
    # in template order; "template": it states none and the list order is the catalog's, which a
    # reader must not take as the paper's. ``step_order_spans`` are the sentences that state it.
    # OPTIONAL: absent on a document written before 0.6.0.
    # 0.7.0 (2026-11-11, DESIGN_applies_to.md §2): "by_part" when the paper states a different order
    # for different parts of its work; each is in ``step_order_parts`` with its part, and ``steps``
    # stay in template order. An order that holds throughout keeps "paper" / "partial" as before.
    step_order_source: Literal["paper", "partial", "template", "by_part"] | None = None
    step_order_spans: list[Span] | None = None
    step_order_parts: list[StepOrderPart] | None = None

    @model_validator(mode="after")
    def _default_written_under(self) -> Self:
        # A natively-written document omits written_under; it equals schema_version.
        if self.written_under is None:
            self.written_under = self.schema_version
        return self

    @model_validator(mode="after")
    def _migration_coherence(self) -> Self:
        # If migrated, written_under must differ from schema_version (that IS a migration);
        # a native document (written_under == schema_version) carries no migration record.
        if self.migration is not None and self.written_under == self.schema_version:
            raise ValueError(
                "Preprocessing.migration set but written_under == schema_version "
                "(a native document, not a migrated one)."
            )
        return self

    @model_validator(mode="after")
    def _check_step_uniqueness(self) -> Self:
        kinds: set[str] = set()
        for s in self.steps:
            if s.kind in kinds:
                raise ValueError(f"duplicate preprocessing step kind: {s.kind!r}")
            kinds.add(s.kind)
        return self

    @model_validator(mode="after")
    def _check_base_pipeline_steps_coupling(self) -> Self:
        """Reject the one incoherent combination: ``NotApplicable`` base
        pipeline with empty ``steps`` (no preprocessing at all). Pipeline-as-is
        (``ProvenancedField[PipelineRef]`` + ``steps=[]``), honestly unreported
        (``ProvenancedField[PipelineRef]`` with extraction=MissingFromPaper +
        ``steps=[]``), and deferred (extraction=DeferredToCitation + ``steps=[]``)
        all carry SOME signal about preprocessing and are accepted."""
        if isinstance(self.base_pipeline, NotApplicable) and not self.steps:
            raise ValueError(
                "Preprocessing: base_pipeline=NotApplicable with empty steps "
                "claims no base pipeline and no preprocessing steps — "
                "incoherent for a spec carrying functional data."
            )
        return self

    def steps_in_group(self, cobidas_row: str) -> list[PreprocStep]:
        """Return the (zero or more) steps tagged with the given COBIDAS row.

        Useful for queries like "what artifact-removal steps are in this
        pipeline?" without enumerating sibling kinds at the call site."""
        return [s for s in self.steps if type(s).cobidas_row == cobidas_row]

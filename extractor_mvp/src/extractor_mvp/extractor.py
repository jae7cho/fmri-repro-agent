"""Single-pass preprocessing extraction: text -> span-grounded ProvenancedField.

One LLM call per ``Preprocessing`` block returns ``(value, verbatim_quote)`` per
field; the quote is resolved to a char-offset ``Span`` Python-side, so a span
literally contains its value (Tier-1-consistent by construction). A field is
``Extracted`` only when its value validates AND its quote resolves; otherwise it
is ``MissingFromPaper`` with the reason recorded on the ``LeftMissing`` inference
arm and (for non-trivial failures) in the diagnostics list.

Spec note: ``MissingFromPaper`` carries ``searched_terms`` / ``sections_searched``
(no ``reason`` field), so the per-field reason string lives on the coupled
``LeftMissing(reason=...)`` inference arm. ``bandpass`` is intentionally omitted
for the MVP (Position-A "no step" semantics; post-abstract).

``litellm`` / ``instructor`` are imported lazily in :func:`build_client`.
"""

from __future__ import annotations

import dataclasses
import math
import os
import re
import typing
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import date

    from fmri_repro.spec.provenance import InferredDefault

    from extractor_mvp.citation_resolver import CitationResolver

from fmri_repro.spec.preprocessing import (
    BrainExtraction,
    CompCor,
    Coregistration,
    Despike,
    DistortionCorrection,
    ICADenoise,
    IntensityCorrection,
    IntensityNormalization,
    IntensityNormalizationConvention,
    MotionCorrection,
    MotionCorrectionMethod,
    MotionInterpolation,
    MotionReferenceScan,
    MotionSimilarityMetric,
    NonsteadystateRemoval,
    NuisanceRegression,
    PipelineRef,
    Preprocessing,
    Scrub,
    Segmentation,
    SliceTimeCorrection,
    SpatialNormalization,
    SpatialSmoothing,
    SpecifiedTerm,
    SurfaceProjection,
    SurfaceRegistration,
    TargetSpace,
    TargetSurface,
    TemporalFiltering,
    TemporalStandardization,
    TemporalStandardizationMethod,
)
from fmri_repro.spec.provenance import (
    APPLIES_TO_ALL,
    COMPARED_MODELS,
    STATED_STATUSES,
    Deferral,
    DeferredToCitation,
    Extracted,
    LeftMissing,
    MissingFromPaper,
    NotApplicable,
    ProvenancedField,
    Span,
    Variant,
    Varied,
    normalize_applies_to,
)
from fmri_repro.spec.refs import AcquisitionEntities, AcquisitionRef
from pydantic import BaseModel, Field, model_validator

from extractor_mvp.coverage_fields import (
    COMPOUND_TERMS,
    OR_JOINS_ITEMS,
    OR_UNITS,
    OR_WEAK_ALIASES,
    SHARED_VOCABULARY_FIELDS,
    SPECS_BY_KIND,
    TERM_RULES,
    bare_criterion,
    block_refuses,
    resolve_shared,
    rules_resolve,
    table_reading,
    vocabulary_table,
)
from extractor_mvp.extraction_result import (
    NO_MEMBER,
    FieldExtractionResult,
    StepFieldResult,
    TermFieldResult,
)
from extractor_mvp.motion_guard import (
    MOTION_VALUE_ROUTED_FALLBACK,
    listed_package_in_quote,
    motion_post_check,
)
from extractor_mvp.parsed_paper import ParsedPaper
from extractor_mvp.prompt_rules import PREPROCESSING_RULES, QUOTE_RULES, VARIANT_RULES
from extractor_mvp.quote_support import (
    coverage_value_supported,
    free_text_supported,
    is_operation_word_only,
    leading_number,
    locate_phrase,
    numbers_stated,
    read_numbers,
    step_value_supported,
    stopped_wording_named,
    term_from_quote,
    unresolved_term_supported,
    words_stand_in,
)
from extractor_mvp.span_resolver import SpanResolution, quote_supports_value, resolve_quote
from extractor_mvp.synonym_resolver import (
    SYNONYMS_BY_FIELD,
    SynonymResolution,
    resolve_to_literal,
)


def _coerce_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


_CONFIDENCE = 0.8  # placeholder for MVP; calibration is post-abstract


#: A bare citation marker: numbered ("(67)", "[12, 14]", "3-5") or author-year ("Smith et al.,
#: 2019", "(Glasser and Van Essen 2011)").
_NUMBERED_MARKER = re.compile(r"^[\(\[]?\s*\d+(?:\s*[,;\u2013\-]\s*\d+)*\s*[\)\]]?$")
_AUTHOR_YEAR_MARKER = re.compile(
    r"^\(?(?:[A-Z][\w'\-]+\s+)?[A-Z][\w'\-]+"
    r"(?:\s+(?:et\s+al\.?|(?:and|&)\s+(?:[A-Z][\w'\-]+\s+)?[A-Z][\w'\-]+))?,?\s+"
    r"(?:19|20)\d{2}[a-z]?\)?$"
)


def is_citation_marker(value: str) -> bool:
    v = value.strip()
    return bool(_NUMBERED_MARKER.match(v) or _AUTHOR_YEAR_MARKER.match(v))


def marker_sentence(marker: str, text: str) -> Any:
    """The sentence of ``text`` that carries a bare citation marker, as a Span, or None: the marker
    as written, else (numbered) its numbers inside a bracket group ("(12, 67)" carries "67"). The
    first occurrence; the sentence runs from the previous sentence end to the next."""
    from fmri_repro.spec.provenance import Span as _Span

    at = text.find(marker)
    if at < 0:
        nums = re.findall(r"\d+", marker)
        if not nums or not _NUMBERED_MARKER.match(marker.strip()):
            return None
        rx = re.compile(r"[\(\[][^\)\]]*\b" + r"\b[^\)\]]*\b".join(nums) + r"\b[^\)\]]*[\)\]]")
        m = rx.search(text)
        if m is None:
            return None
        at = m.start()
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s+[A-Z(\[])|\n\s*\n", text[:at])]
    start = ends[-1] if ends else 0
    nxt = re.search(r"[.!?](?=\s|$)", text[at + len(marker) :])
    end = at + len(marker) + (nxt.end() if nxt else len(text) - at - len(marker))
    while start < end and text[start].isspace():
        start += 1
    if end <= start:
        return None
    return _Span(start=start, end=end, text=text[start:end])


class PreprocessingExtraction(BaseModel):
    """The preprocessing fields of one methods text, one answer per field."""

    # The docstring above is sent to the model as the description of the call's tool (instructor
    # reads it). Until D4 (2026-11-26) it said "Each field is a three-state FieldExtractionResult
    # (extracted / missing / deferred)", which the fourth status and the member slot had made
    # false. The answer classes are in extraction_result.py.

    # 2026-11-11 (DESIGN_applies_to.md, fork A1): the Layer-2 fields may be "varied"; the
    # base-pipeline fields below keep the three statuses.
    # 2026-11-26 (D4, C7): the five fields that have a list of members answer with the paper's
    # words and the member (TermFieldResult); the two numbers answer as before.
    target_space: TermFieldResult
    resolution_mm: StepFieldResult
    surface_registration: TermFieldResult
    target_surface: TermFieldResult
    intensity_convention: TermFieldResult
    intensity_value: StepFieldResult
    # bandpass intentionally skipped for MVP (see module docstring).

    # Layer 1: base preprocessing pipeline (new). Defaulted to status="missing" so
    # pre-existing fixtures that omit them still construct; the Layer-1 prompt directs
    # the LLM to populate them on real extractions.
    base_pipeline_name: FieldExtractionResult = Field(
        default_factory=lambda: FieldExtractionResult(status="missing")
    )  # e.g. "fMRIPrep", "HCP minimal preprocessing"
    base_pipeline_ref: FieldExtractionResult = Field(
        default_factory=lambda: FieldExtractionResult(status="missing")
    )  # deferred to "Glasser et al. 2013", or extracted attribution
    base_pipeline_version: FieldExtractionResult = Field(
        default_factory=lambda: FieldExtractionResult(status="missing")
    )  # a SEPARATELY-stated version ("0.4.0", "5.0.10", "1.1-beta"); fused "SPM12" is name-only (Q1)
    # Build 2: per-voxel temporal z-scoring of the BOLD SIGNAL itself (Liu/Cho).
    # Defaulted to status="missing" so pre-existing fixtures still construct.
    temporal_standardization_method: TermFieldResult = Field(
        default_factory=lambda: TermFieldResult(status="missing")
    )

    @model_validator(mode="before")
    @classmethod
    def _a_bare_citation_marker_ref(cls, data: Any) -> Any:
        """Stage 2b item 4 (2026-11-11, after yang_2025 failed whole three times on value "(67)" with
        no quote): a ``base_pipeline_ref`` returned as extracted with a value and no quote is never a
        validation failure. A bare citation marker becomes a deferral to that marker, which
        :func:`_build_base_pipeline` grounds on the sentence carrying it and the hop resolves;
        anything else becomes missing. Adds nothing to the JSON schema the model sees."""
        if not isinstance(data, dict):
            return data
        ref = data.get("base_pipeline_ref")
        if not isinstance(ref, dict) or ref.get("status") != "extracted":
            return data
        value = str(ref.get("value") or "").strip()
        if not value or ref.get("verbatim_quote"):
            return data
        searched = {
            "searched_terms": ref.get("searched_terms") or [],
            "sections_searched": ref.get("sections_searched") or [],
        }
        if is_citation_marker(value):
            fixed = {
                "status": "deferred",
                "ref_string": value,
                "deferral_sentence": value,
                "target_kind": "paper",
                **searched,
            }
        else:
            fixed = {"status": "missing", **searched}
        return {
            **data,
            "base_pipeline_ref": fixed,
        }  # voxel_temporal_zscore when the BOLD SIGNAL is z-scored (Liu/Cho); missing otherwise


EXTRACTION_PROMPT = (
    """\
You are extracting preprocessing parameters from an fMRI methods text. For EACH
field below, decide its status (see "Output status for each field") and fill in
the corresponding fields.

Five fields below have a list of members: target_space, surface_registration,
target_surface, intensity_convention and temporal_standardization_method. For each
of them return BOTH the paper's words and the member:
- value = the paper's own words for it, copied exactly from your quote: the whole
  phrase that names or describes it, with every word that bears on which member it is
  (a count, a qualifier, a negation). Never write a member name in value unless the
  paper prints that word.
- member = the listed member those words mean, written exactly as listed, or "-" when
  they mean none of the listed members. Do not stretch the words to fit a member.
- A member needs words in the quote: never give a member, "other" included, for
  something the text does not say.
- "other" is the member for a space, tool, surface, convention or method the paper
  names that is not among the members listed: value = the paper's words for it. "-"
  is for a term that does not say which one (a generic term, a family name without
  its variant).
For numeric fields, return the number as a string.

Do not infer values from the named pipeline. Do not fill in defaults you might
know.

## Layer 1: Base preprocessing pipeline

base_pipeline_name: The name of the base preprocessing pipeline the paper used.
  Examples: "fMRIPrep", "HCP minimal preprocessing pipeline", "CCS pipeline",
            "ABCD processing pipeline", "SPM12"
  status="extracted": pipeline is named anywhere in the methods text.
    value = the pipeline name as written; verbatim_quote = the sentence naming it.
  status="missing": no base pipeline is named.

base_pipeline_version: The version of the base pipeline, ONLY if the paper writes a
  SEPARATE version string for the pipeline it named.
  Examples: "C-PAC version 0.4.0" -> value "0.4.0"; "FSL suite (version 5.0.10)" -> "5.0.10";
            "FCP analysis scripts (version 1.1-beta)" -> "1.1-beta".
  status="extracted": the paper states a separate version string for the named pipeline.
    value = the version string as written; verbatim_quote = the exact sentence stating it.
  status="missing": no separate version string is stated. This INCLUDES a version FUSED into the
    tool name ("SPM12", "SPM8", "SPM99") -- that is a NAME, not a separately stated version
    (base_pipeline_name already carries "SPM12"), so base_pipeline_version is missing.
  PAPER-ONLY: do NOT infer a version from the tool's release history, the publication date, or what
    version was "current" -- only what the paper literally writes.

base_pipeline_ref: The citation the paper gives for the base pipeline.
  status="deferred": the paper says preprocessing DETAILS are in another publication.
    Use ONLY when you can quote a sentence like:
      "preprocessing followed Glasser et al. (2013)"
      "see Esteban et al. (2019) for full preprocessing details"
      "data were processed as described in [citation]"
    deferral_sentence = that exact sentence verbatim; ref_string = the citation.
  status="extracted": the paper names a tool and cites its paper as attribution only —
    the paper itself then states the parameters used.
    Example: "We used fMRIPrep v20.2.3 (Esteban et al., 2019)" followed by the paper
    describing its own parameters. value = the citation string.
  status="missing": no pipeline citation appears.

status="deferred" means the preprocessing details are outsourced to the cited paper. If the
paper describes its own parameters after naming a tool, use "extracted".

## Layer 2: Investigator-added preprocessing

These fields capture preprocessing steps the AUTHORS added beyond the base pipeline.
Look for language like "additionally", "further processed", "we applied", "we smoothed".
If the paper only states a base pipeline and defers all details, these fields are missing.

## Layer 2 field definitions

For the targeted Layer-2 fields below, apply these scoped definitions. A field with
members takes value and member as said at the top.

FIREWALL: extract only what the paper STATES. Do NOT infer a tool, space, or method
from the pipeline's identity, lab conventions, or your own knowledge of what a named
pipeline typically uses. If the paper names a pipeline (e.g. CCS, fMRIPrep, HCP) but
states only a generic method term for a field, return that generic term in value with
member "-" -- do NOT substitute the tool the pipeline is known to use. A member is
correct ONLY when the paper's own text names or describes it.

target_space: The standard/atlas space the functional data were normalized to: the
template the data were registered to, not a coordinate system the results are reported
in. When the text names both, return the template.
Members: MNI152NLin6Asym, MNI152NLin2009cAsym, Talairach, native_volume, study_specific
(a template built from the study's own subjects), other.
  extracted: "registered to MNI152NLin6Asym" -> value "MNI152NLin6Asym", member
    MNI152NLin6Asym.
  If the paper names a space without a precise variant (bare "MNI" or "MNI152" with no
    NLin variant), value is that term and member is "-".
  missing: data analyzed only in subject/native functional space, no atlas target.

resolution_mm: The isotropic voxel size of the functional data IN ATLAS SPACE after
spatial normalization, measured in mm. Extract ONLY when the paper states this in the
context of normalization, resampling, or registration to a standard/atlas space.

status="extracted" examples:
  "resampled in atlas space on an isotropic 3 mm grid" -> value=3.0
  "normalized to MNI space and resampled to 3x3x3mm voxels" -> value=3.0
  "resampled at the 3x3x3mm3 resolution of the MNI normalized brain space" -> value=3.0
    (the "of the MNI/normalized brain space" clause is the atlas-space cue -- extract)

status="missing" -- do NOT extract for any of the following:
  - Acquisition voxel size from scanner parameters:
    "FOV = 192x192mm; resolution = 3x3x3mm" -> missing (this is acquisition, not preprocessing)
    "voxel size = 2mm; multiband factor = 8" -> missing (acquisition, not normalization)
  - ROI sphere or searchlight radii:
    "mean time series in 5-mm spheres" -> missing (sphere radius, not voxel resolution)
    "within 6-mm spheres around coordinates" -> missing
  - Template construction resolution:
    "study-specific template generated from 120 subjects" -> missing (template building)
  - Structural/anatomical image resolution

If the paper only describes acquisition parameters and does not state the resolution
after normalization, use status="missing".

surface_registration: The surface registration approach aligning each subject's
cortical surface to a template. Members: freesurfer_recon, msm_sulc, msm_all, other.
  extracted (paper NAMES the tool): "surfaces aligned with MSMAll" -> value "MSMAll",
    member msm_all; "registered with FreeSurfer recon-all" -> value "FreeSurfer
    recon-all", member freesurfer_recon.
  If the paper names only a generic registration METHOD without naming the tool
    (e.g. "sphere registration", "spherical registration", "surfaces were
    reconstructed and registered") return that term in value with member "-" -- do
    NOT infer freesurfer_recon or msm_* from pipeline context. Bare "sphere
    registration" is ambiguous across FreeSurfer/MSM/others.
  A pipeline or package named for the whole analysis is NOT this field, unless the text
    says this step ran in it.
  missing: volume-only analysis, no surface registration step described.

target_surface: The surface template to which volume data were projected.
Members: native, fsaverage, fsaverage5, fsaverage6, fsLR_32k, fsLR_164k, other.
  extracted (paper NAMES the surface): "data were mapped to the fsLR 32k surface"
    -> value "fsLR 32k", member fsLR_32k; "resampled onto fsaverage5" -> value
    "fsaverage5", member fsaverage5.
  If the paper implies a surface only via pipeline context without naming it (e.g. it
    names an HCP/FreeSurfer pipeline but never states the target surface) return the
    paper's term in value with member "-" -- do NOT infer fsaverage/fsLR from
    pipeline context.
  missing: no surface projection -- data kept in volume space only.

intensity_convention: The global/grand-mean intensity MAGNITUDE-scaling convention
applied to the 4D BOLD series (scaling the signal so a summary statistic hits a target
number). Members: spm_grand_mean_100, fsl_grand_mean_10000, fsl_median_10000,
global_median_1000, global_mode_1000, other.
  extracted (paper NAMES the convention): "scaled each run to a grand mean of 10000"
    -> value "grand mean of 10000", member fsl_grand_mean_10000.
  If the paper uses generic scaling language without a convention that maps to a
    member (e.g. "intensity normalized" with no target, "grand-mean scaled" with no
    number) return that term in value with member "-" -- do NOT infer a convention
    from pipeline context (e.g. fMRIPrep/FSL/SPM).
  missing: no magnitude scaling of the time series is described.
  NOT this field: per-voxel z-scoring / standardization to unit variance -> that is
    temporal_standardization_method, NOT an intensity convention. Fisher z-transform of
    correlations, DVARS, and statistical-map z-scores are NOT intensity conventions.

intensity_value: The target intensity magnitude after normalization (the number, e.g.
1000 or 10000).
  extracted: "grand mean scaling to 10000" -> value=10000
  missing: no magnitude scaling stated.

temporal_standardization_method: Whether the PREPROCESSED BOLD SIGNAL ITSELF was
temporally standardized per voxel (each voxel's time series transformed to zero mean and
unit variance across time, i.e. z-scored over time) as a preprocessing step before
analysis. Members: voxel_temporal_zscore, other.
  DECISION RULE (apply BEFORE choosing status): identify the SUBJECT of any "normalized" /
  "standardized" / "z-scored" / "0 mean and 1 variance" / "unit variance" operation. This
  field is "extracted" ONLY when that subject is the voxelwise or vertexwise BOLD TIME SERIES
  itself. If the subject is a measure DERIVED from the signal -- a connectivity estimate
  (FC, SFC, ReHo, seed-connectivity), a correlation/connectivity matrix, a gradient,
  ICA/PCA components, nuisance regressors, classifier features, QC metrics, or a statistical
  map -- the field is "missing", no matter the wording used. When in doubt about the subject,
  choose "missing".
  NEAR-MISS that is MISSING (do NOT extract): "this surface-based SFC was estimated using the
  same preprocessed rfMRI data as ReHo but normalized (0 mean and 1 variance)" -> missing,
  because the SUBJECT normalized is the SFC connectivity map (a derived metric), not the BOLD
  time series.
  extracted: "for each voxel, the signal was temporally normalized by subtracting its
    mean and dividing by its temporal standard deviation" -> value "temporally
    normalized by subtracting its mean and dividing by its temporal standard
    deviation", member voxel_temporal_zscore
  extracted: "the BOLD time series were z-scored" -> value "z-scored", member
    voxel_temporal_zscore
  missing: no per-voxel temporal standardization of the signal is described.

  Measures derived from the signal are often described with the same words ("standardized",
  "z-score", "unit variance", "zero mean") and are "missing" here: a Fisher r-to-z transform or
  z-scoring of a connectivity value, matrix or map (SFC, ReHo, seed connectivity, a gradient);
  standardized nuisance regressors or design matrix; standardized ICA/PCA component time series;
  normalized MVPA features; standardized behavioral or phenotype scores; standardized DVARS or
  other QC metrics; z-scores in statistical maps or activation tables.

"""
    + VARIANT_RULES
    + QUOTE_RULES
    + """The base-pipeline fields (base_pipeline_name, base_pipeline_version, base_pipeline_ref) are
never "varied".

## Output status for each field

For each field output exactly one of these statuses:

"extracted": The paper explicitly states a value for this field.
  - value: the extracted value as a string
  - member: on the five fields with members, the member (see the top); null elsewhere
  - verbatim_quote: copy the exact sentence(s) from the paper verbatim. Do not paraphrase.

"missing": The paper does not state a value for this field.
  - value: null, verbatim_quote: null
  - searched_terms: terms you looked for
  - sections_searched: section headers you checked

"deferred": The paper explicitly says preprocessing details are described in another source.
  Use ONLY when the paper contains a sentence you can quote verbatim such as:
    "Preprocessing followed the procedures in Glasser et al. (2013)"
    "Data were processed as described in [citation]"
    "See Smith et al. (2013) for full preprocessing details"
  - deferral_sentence: copy that sentence verbatim from the paper
  - ref_string: the citation exactly as written in the text, e.g. "Glasser et al. 2013"
  - target_kind: "paper" for external publications, "pipeline" for named pipelines
    (e.g. "HCP minimal preprocessing pipeline"), "dataset_doc" for dataset
    documentation, "supplement" for the same paper's supplementary materials
  - searched_terms and sections_searched as above

"varied": The paper states different values for this field for different parts of its data
  (see "Values that differ by what they apply to").
  - variants: one entry per part (value, member on a field with members, verbatim_quote,
    applies_to, applies_to_quote)
  - value: null, member: null, verbatim_quote: null

When uncertain between "missing" and "deferred", use "missing": a field is "deferred" only
when you can quote a verbatim sentence pointing to another source, and a field the paper
does not mention is "missing".

Each field is independent. A paper can have target_space="extracted",
smoothing_fwhm="deferred", and intensity_normalization="missing" simultaneously.
Do not apply "deferred" to all fields because one field is deferred.

"""
    + PREPROCESSING_RULES
    + """Text:
\"\"\"
{text}
\"\"\"
"""
)


@dataclass(frozen=True)
class ExtractionDiagnostic:
    field: str
    failure_reason: str
    raw_value: object | None
    raw_quote: str | None
    #: 2026-11-11 (pre-rerun item 1): the value's further quotes, when it gave more than one
    raw_more_quotes: tuple[str, ...] = ()
    #: 2026-11-26 (D4, C7): what the model wrote in ``member`` beside the value, on the
    #: diagnostic ``_process_field`` returns for an answer that has that slot
    #: (extraction_result.TermFieldResult): its string, or "" when it wrote none; for a varied
    #: field, what the part of the diagnostic's own event wrote. ``None`` for an answer with no
    #: slot, so the two are told apart: a re-check rebuilds the answer as it was given
    #: (rechecks.recheck_record). A diagnostic a later rule writes (the detrend rule, the
    #: operation-word rule of the intensity convention) carries ``None`` whatever the answer.
    raw_member: str | None = None
    #: 2026-11-26 (D4, C7): every note the member check left on a value that is kept, as
    #: (the part of a varied field or "", the item's words, the note). ``failure_reason`` holds
    #: the first event of the field, as before; a list or a varied field may have several notes.
    member_notes: tuple[tuple[str, str, str], ...] = ()


@dataclass(frozen=True)
class ResolutionRecord:
    """A SUCCESSFULLY-extracted targeted field, capturing what the LLM emitted
    (``raw_value``) alongside what the synonym resolver produced (``resolved_value``,
    ``matched_alias``). The counterpart to :class:`ExtractionDiagnostic` for the
    success path: ``ExtractionDiagnostic`` retains ``fe.value`` on failure, but on
    success the raw value is otherwise discarded (only the resolved value reaches the
    ProvenancedField). Diagnostic-only — never alters the spec/ProvenancedField schema.

    Lets us tell a firewall leak's LAYER apart: if ``raw_value`` is already a canonical
    literal (e.g. an inferred tool name) while the paper never names it, the leak is at
    the PROMPT/LLM layer; if ``raw_value`` is the paper's own phrasing but
    ``resolved_value`` is a different literal, the leak is at the RESOLVER.

    D4 (2026-11-26): the record does not carry the member the model wrote. ``resolved_value``
    is the member the stored term ends with, which may be the model's reading (the term's
    resolution is then ``model_mapped`` and ``matched_alias`` is None). ``matched_alias`` is
    the alias the table matches in the raw value, also where the member check kept the term
    with no member; the field's diagnostic says why (``member_notes``)."""

    field: str  # dotted path, e.g. "surface_projection.surface_registration"
    raw_value: object | None  # str(fe.value) as the LLM emitted it
    resolved_value: object | None  # the value written to the ProvenancedField
    matched_alias: str | None  # which synonym alias matched (None if exact member / non-literal)


@dataclass(frozen=True)
class DeferralRecord:
    """A resolved DEFERRED_TO_CITATION field, surfaced for Fork B (citation
    resolution) without it having to parse the provenance coupling.

    ``target_kind`` is the ORIGINAL LLM value, including ``"supplement"`` (which
    the frozen ``provenance.Deferral`` cannot hold — it is mapped to ``"paper"``
    on the provenance arm but preserved verbatim here)."""

    field: str  # dotted path, e.g. "spatial_normalization.target_space"
    ref_string: str
    target_kind: str
    deferral_sentence: str
    pending_resolution: bool = True


# (LLM attr, bare step field_id, dotted path for reports, literal type | None, generic T).
# The bare field_id MUST equal the step model's attribute name (a step invariant);
# the dotted path is only for diagnostics / the summary. Note the intensity LLM
# attrs map to the step's "convention" / "value" fields.
_FIELD_SPECS: list[tuple[str, str, str, Any, Any]] = [
    # 0.5.0 retype: literal_type (4th) stays the bare Literal (drives resolver + membership);
    # t (5th, the ProvenancedField generic) becomes SpecifiedTerm[X] so the verbatim term is
    # always recorded. The numeric fields (literal_type=None) keep t=float — different path.
    (
        "target_space",
        "target_space",
        "spatial_normalization.target_space",
        TargetSpace,
        SpecifiedTerm[TargetSpace],
    ),
    ("resolution_mm", "resolution_mm", "spatial_normalization.resolution_mm", None, float),
    (
        "surface_registration",
        "surface_registration",
        "surface_projection.surface_registration",
        SurfaceRegistration,
        SpecifiedTerm[SurfaceRegistration],
    ),
    (
        "target_surface",
        "target_surface",
        "surface_projection.target_surface",
        TargetSurface,
        SpecifiedTerm[TargetSurface],
    ),
    (
        "intensity_convention",
        "convention",
        "intensity_normalization.convention",
        IntensityNormalizationConvention,
        SpecifiedTerm[IntensityNormalizationConvention],
    ),
    ("intensity_value", "value", "intensity_normalization.value", None, float),
    # No value_context (no sibling number); field_id "method" != "convention", so the
    # value_context guard at _extract_from_prompt leaves it None. Direct Literal
    # validation (no synonym table — "method" is not a SYNONYMS_BY_FIELD key).
    (
        "temporal_standardization_method",
        "method",
        "temporal_standardization.method",
        TemporalStandardizationMethod,
        SpecifiedTerm[TemporalStandardizationMethod],
    ),
]


#: The instructor mode every client uses. "tools" from 2026-11-03 (the author's ruling): JSON mode
#: let a reply copy a quoted sentence's double quotes unescaped into its JSON and retried, billed
#: (case one's checking pass; liu_2013's in the 18-paper measurement, 1 of 18 under JSON, 0 of 18
#: under tool calling, one draw each). A draw under it is a new vintage; the request every call
#: makes changes, so the prompt hashes alone no longer identify a vintage. Recorded on every batch
#: record as ``instructor_mode``.
INSTRUCTOR_MODE = "tools"


#: Model ids that reject every sampling parameter and a forced tool choice with a 400 (2026-11-14,
#: for the one-paper model comparison): Claude Opus 5.5 and Claude Fable 5.2. Matched as a substring
#: of the LiteLLM model id, so "bedrock/us.anthropic.claude-opus-5-5" matches. Every other model's
#: request is unchanged. Claude Sonnet 5.5 added 2026-12-08 (the freeze): it rejects non-default
#: sampling values and a forced tool choice too, and is the model every run since 2026-12-01 used.
NO_SAMPLING_MODELS = ("claude-opus-5-5", "claude-fable-5-2", "claude-sonnet-5-5")

#: The effort these models are asked for (2026-12-08, the freeze): every run since 2026-11-28 used
#: medium, set from outside the code until now. ``AESPA_EFFORT`` overrides it (low, medium, high,
#: xhigh, max); LiteLLM sends it as ``output_config.effort``.
DEFAULT_EFFORT = "medium"


def adapt_request(kwargs: dict[str, Any]) -> dict[str, Any]:
    """The request as the model accepts it. For :data:`NO_SAMPLING_MODELS`: no ``temperature``, and a
    forced ``tool_choice`` (instructor's tool-calling mode names its one tool) becomes ``"auto"``, so
    the model may answer without the tool and instructor's reask counts it as a parse error; the
    effort is :data:`DEFAULT_EFFORT` (or ``AESPA_EFFORT``) unless the request sets one. Other
    models: ``kwargs`` returned as given."""
    model = str(kwargs.get("model") or "")
    if not any(m in model for m in NO_SAMPLING_MODELS):
        return kwargs
    out = {k: v for k, v in kwargs.items() if k not in ("temperature", "top_p", "top_k")}
    if "reasoning_effort" not in out:
        out["reasoning_effort"] = os.environ.get("AESPA_EFFORT") or DEFAULT_EFFORT
    if out.get("tool_choice") not in (None, "auto", "none"):
        out["tool_choice"] = "auto"
    return out


def adapted_completion(*args: Any, **kwargs: Any) -> Any:
    """``litellm.completion`` with :func:`adapt_request` applied; looked up at call time, so a test's
    patch of ``litellm.completion`` still catches it."""
    import litellm

    return litellm.completion(*args, **adapt_request(kwargs))


def build_client() -> Any:
    """Instructor-wrapped LiteLLM client in tool-calling mode (:data:`INSTRUCTOR_MODE`)."""
    import instructor

    return instructor.from_litellm(adapted_completion, mode=instructor.Mode.TOOLS)


def _missing_pf(field_id: str, t: Any, reason: str) -> ProvenancedField:
    return ProvenancedField[t](
        field_id=field_id,
        extraction=MissingFromPaper(searched_terms=[field_id], sections_searched=["full_text"]),
        inference=LeftMissing(reason=reason),
    )


def _extracted_pf(
    field_id: str, t: Any, value: Any, span: Any, span_recovered: bool = False
) -> ProvenancedField:
    """``span`` is one Span or (pre-rerun item 1) the list of a value's 1-3 spans."""
    spans = span if isinstance(span, list) else [span]
    return ProvenancedField[t](
        field_id=field_id,
        extraction=Extracted[t](
            value=value, spans=spans, confidence=_CONFIDENCE, span_recovered=span_recovered
        ),
        inference=NotApplicable(),
    )


def _deferred_pf(
    field_id: str, t: Any, deferral: Deferral, fe: FieldExtractionResult
) -> ProvenancedField:
    return ProvenancedField[t](
        field_id=field_id,
        extraction=DeferredToCitation(
            deferrals=[deferral],
            searched_terms=fe.searched_terms,
            sections_searched=fe.sections_searched,
        ),
        # ProvenancedField rejects NOT_APPLICABLE on the DEFERRED arm; LEFT_MISSING
        # mirrors MissingFromPaper until Fork B resolves the citation.
        inference=LeftMissing(reason="deferred_to_citation"),
    )


def _process_field(
    field_id: str,
    dotted: str,
    fe: FieldExtractionResult,
    literal_type: Any,
    t: Any,
    text: str,
    value_context: float | None = None,
    use_synonym_table: bool = True,
    value_kind: str | None = None,
    synonyms: tuple[dict[str, list[str]], list[str] | None] | None = None,
) -> tuple[ProvenancedField, ExtractionDiagnostic | None, DeferralRecord | None]:
    """Turn one answer of the model into a ProvenancedField (:func:`_process_answer`), and keep
    on its diagnostic what the model wrote in ``member``, for an answer that has that slot
    (D4, 2026-11-26; see :class:`ExtractionDiagnostic`)."""
    pf, diag, deferral = _process_answer(
        field_id,
        dotted,
        fe,
        literal_type,
        t,
        text,
        value_context,
        use_synonym_table,
        value_kind,
        synonyms,
    )
    if diag is not None and diag.raw_member is None and isinstance(fe, TermFieldResult):
        diag = dataclasses.replace(diag, raw_member=fe.member or "")
    return pf, diag, deferral


#: D4 (2026-11-26, the author's ruling C7): the notes a model's member can leave on a value that
#: is kept. Each is the reason of a diagnostic beside an EXTRACTED field (or a part of a VARIED
#: one), as the detrend rule's is; none is a gap reason. A field that a later rule empties (a
#: step stated as not performed) loses them (coverage_extractor._drop_member_notes).
MODEL_MEMBER_DIFFERS = "model_member_differs"
MODEL_MEMBER_BLOCKED = "model_member_blocked"
MODEL_MEMBER_ON_FAMILY_TERM = "model_member_on_family_term"
MODEL_MEMBER_NOT_LISTED = "model_member_not_listed"
MODEL_MEMBERS_NOT_ALIGNED = "model_members_not_aligned"
MODEL_MEMBER_GATED = "model_member_gated"
MEMBER_NOTE_REASONS = frozenset(
    {
        MODEL_MEMBER_DIFFERS,
        MODEL_MEMBER_BLOCKED,
        MODEL_MEMBER_ON_FAMILY_TERM,
        MODEL_MEMBER_NOT_LISTED,
        MODEL_MEMBERS_NOT_ALIGNED,
        MODEL_MEMBER_GATED,
    }
)


def _note_sentence(words: str, note: str) -> str | None:
    """One note of the member check as a sentence for the checking pass, or None for a note that
    says nothing about the value's reading (a member that is not listed, members of another
    number than the items)."""
    base, _, detail = note.partition(":")
    said = f"'{words}'"
    if base == MODEL_MEMBER_DIFFERS:
        model, _, table = detail.partition("!=")
        read = "no member" if model == NO_MEMBER else model
        return f"{said}: the drafter read it as {read}; the alias table reads it as {table}"
    if base == MODEL_MEMBER_BLOCKED:
        return f"{said}: the drafter read it as {detail}; a rule of the field keeps that member off these words"
    if base == MODEL_MEMBER_ON_FAMILY_TERM:
        return f"{said}: the drafter read this family term as {detail}"
    if base == MODEL_MEMBER_GATED:
        return (
            f"{said}: the drafter read it as {detail}; the number that member stands for is "
            "neither the intensity value read beside it nor in these words in digits"
        )
    return None


def member_notes(diagnostics: list[ExtractionDiagnostic]) -> dict[str, str]:
    """For the checking pass's draft (verifier.compact_draft): the draft line's id (the field, or
    ``field[part]`` for a part of a varied field) to the sentences that say why a kept value has
    no member, one per item, joined by "; ". Read from every diagnostic's ``member_notes``."""
    notes: dict[str, list[str]] = {}
    for d in diagnostics:
        field = str(d.field).split("[", 1)[0]
        for part, words, note in d.member_notes:
            sentence = _note_sentence(words, note)
            if sentence is not None:
                notes.setdefault(f"{field}[{part}]" if part else field, []).append(sentence)
    return {key: "; ".join(sentences) for key, sentences in notes.items()}


def _value_gate_refuses(dotted: str, member: str, words: str, value_context: float | None) -> bool:
    """Whether the table gates ``member`` on a number that is not there. An alias written
    ``phrase@VALUE`` (the intensity convention: "grand mean@10000") counts only beside that
    value, so the table leaves "grand mean" beside 100 without a member. A member that has such
    aliases is refused from the model the same way unless its number is the sibling value or
    stands in the words themselves (the review of D4: the model's fsl_grand_mean_10000 stood on
    a sentence that says 100)."""
    table = vocabulary_table(dotted)
    aliases = table[0].get(member, []) if table else []
    gates = set()
    for alias in aliases:
        if "@" in alias:
            try:
                gates.add(float(alias.rpartition("@")[2]))
            except ValueError:
                continue
    if not gates:
        return False
    return value_context not in gates and not gates & numbers_stated(words)


def _listed_member(model: str, literal_type: Any) -> str | None:
    """The field's member the model wrote: itself, or the one member that differs from it only
    in case ("talairach"). None for anything else. The member none is read only as written:
    "None", "NONE" or any other case of it is how a null is written, and reading it as the
    member would record "none was used" for an answer that says nothing (the review of D4)."""
    members = typing.get_args(literal_type)
    if model in members:
        return str(model)
    same = [m for m in members if str(m).lower() == model.lower() and str(m) != "none"]
    return str(same[0]) if len(same) == 1 else None


_MEMBER_SPLIT = re.compile(r"\s*[;,]\s*")


def _single_member(model: str | None) -> str | None:
    """What the model wrote in ``member`` for a field of one term, less the separators of the
    list format around it ("flirt;", "; flirt"). Two members for one term are no member of the
    field, and are left as written."""
    if model is None:
        return None
    pieces = [m for m in _MEMBER_SPLIT.split(model.strip()) if m]
    return pieces[0] if len(pieces) == 1 else model


def member_read(model: str | None, literal_type: Any) -> str | None:
    """The one reading of what the model wrote in ``member`` for one term: ``"-"``, a member
    of the field as listed (:func:`_listed_member`), or None where the string is no reading (an
    empty slot, a string that is no member). Separators of the list format around one member
    are dropped first (:func:`_single_member`).

    Two callers, and no other reading of the string: the member check (:func:`_checked_term`,
    which then sends a token a dated ruling sends elsewhere where that ruling sends it:
    volterra) and the detrend rule, which asks whether the answer carried a reading
    (coverage_extractor._gave_member). The third build of D4 asked the raw string there, and
    "none;" was a reading for the member check and none for the rule, which then gave the term
    the member the check had refused; in the fourth build the two read alike through copies of
    the same steps, which its review asked to be one call."""
    model = _single_member((model or "").strip() or None)
    if model is None or model == NO_MEMBER:
        return model
    return _listed_member(model, literal_type)


def _checked_term(
    dotted: str,
    table: SpecifiedTerm,
    model: str | None,
    literal_type: Any,
    value_context: float | None = None,
) -> tuple[SpecifiedTerm, str | None]:
    """One term of a vocabulary field: the alias table's reading of the paper's words
    (``table``) against the member the model read them as (``model``). D4, 2026-11-26, the
    author's ruling C7. Returns the term to record and, where the model's member was not taken,
    the note that says why.

    ``model`` is what the model wrote in ``member`` for this term, or ``None`` where no member
    was given (an answer with no such slot, or the slot left empty): the table's reading
    stands, as it did before D4. The string is read by :func:`member_read`: ``"-"``
    (extraction_result.NO_MEMBER) where the model read the words as none of the field's
    members, a member of the field, or no reading.

    - The table resolves the words to the member the model read: resolved, as before.
    - The table resolves them to another member, or to a member where the model read none: the
      words are kept with no member, and the note names both readings.
    - The table has no member for the words: the model's member stands, with the status
      ``model_mapped``. Three refusals, each of which leaves the term as the table had it:
      a member the field's block keeps off these words is refused from the model too (C22,
      built as recommended; put to the author); a family term ("MNI", status underspecified)
      takes no member from the model, since the status exists to refuse that guess; and a
      member the table gates on a number is refused where that number is not there
      (:func:`_value_gate_refuses`).

      Nothing else is refused. Where the words name members without resolving to one (an SPM
      release inside a longer wording, the bare alias "SPM" beside other words, two tools the
      table cannot choose between), the model's member stands whatever it is: C12 was ruled on
      that premise ("a term the table does not resolve keeps the model's member"). The second
      build of D4 refused a member other than the one named, and its review showed what that
      costs: ``other`` for "CAT12 (SPM12)" and ``dartel`` for "DARTEL (SPM12)" were refused,
      and the SPM member was the only one such a wording could take.
    - A member that is not one of the field's members is no reading: the table's stands. A
      string that differs from exactly one member only in case is read as that member, and
      the member ``none`` only as written (:func:`_listed_member`).

    A member the model returns through an exact token that a dated ruling sends elsewhere
    (``TermRules.exact_overrides``: volterra) is read as that ruling reads the token. That the
    words stand in the quote is checked after the quote is located
    (quote_support.term_from_quote)."""
    if model is None:
        return table, None
    kept: SpecifiedTerm[Any] = SpecifiedTerm(
        verbatim=table.verbatim, resolved=None, resolution="unrecognized"
    )
    read = member_read(model, literal_type)
    if read == NO_MEMBER:
        if table.resolved is None:
            return table, None
        return kept, f"{MODEL_MEMBER_DIFFERS}:{NO_MEMBER}!={table.resolved}"
    if read is None:
        return table, f"{MODEL_MEMBER_NOT_LISTED}:{_single_member(model.strip())}"
    rules = TERM_RULES.get(dotted)
    member = rules.exact_overrides.get(read, read) if rules else read
    if table.resolved is not None:
        if table.resolved == member:
            return table, None
        return kept, f"{MODEL_MEMBER_DIFFERS}:{member}!={table.resolved}"
    words = table.verbatim or ""
    if block_refuses(dotted, member, words):
        return table, f"{MODEL_MEMBER_BLOCKED}:{member}"
    if table.resolution == "underspecified":
        return table, f"{MODEL_MEMBER_ON_FAMILY_TERM}:{member}"
    if _value_gate_refuses(dotted, member, words, value_context):
        return table, f"{MODEL_MEMBER_GATED}:{member}"
    return (
        SpecifiedTerm(verbatim=table.verbatim, resolved=member, resolution="model_mapped"),
        None,
    )


def _checked_term_list(
    dotted: str, tables: list[SpecifiedTerm], model: str | None, literal_type: Any
) -> tuple[list[SpecifiedTerm], list[tuple[str, str]]]:
    """:func:`_checked_term` for each item of a list value. The model gives one member per item
    in one string, in the order of the items (extraction_result.TermFieldResult). The items are
    the splitter's, as before D4, so the two lists may differ in length: then no member can be
    told to belong to an item, the table's readings stand for all of them, and the note says so.
    One "-" for a value of several items is read as "-" for each of them: the model reads the
    whole value as no member of the field (the review of D4).
    Returns the terms and every note, each with the words of its item (the note about the
    lengths has none)."""
    if model is None or not model.strip():
        return tables, []
    members = [m for m in _MEMBER_SPLIT.split(model.strip()) if m]
    if members == [NO_MEMBER]:
        members = [NO_MEMBER] * len(tables)
    if len(members) != len(tables):
        return tables, [("", f"{MODEL_MEMBERS_NOT_ALIGNED}:{len(tables)}!={len(members)}")]
    checked = [
        _checked_term(dotted, table, member, literal_type)
        for table, member in zip(tables, members, strict=True)
    ]
    return (
        [term for term, _note in checked],
        [(term.verbatim or "", note) for term, note in checked if note is not None],
    )


def _process_answer(
    field_id: str,
    dotted: str,
    fe: FieldExtractionResult,
    literal_type: Any,
    t: Any,
    text: str,
    value_context: float | None = None,
    use_synonym_table: bool = True,
    value_kind: str | None = None,
    synonyms: tuple[dict[str, list[str]], list[str] | None] | None = None,
) -> tuple[ProvenancedField, ExtractionDiagnostic | None, DeferralRecord | None]:
    """Turn one LLM FieldExtractionResult into a ProvenancedField.

    ``value_kind`` (2026-10-28, the coverage calls -- DESIGN_coverage_expansion.md B3): when given,
    one of ``term`` / ``term_list`` / ``number`` / ``int`` / ``bool`` / ``text`` picks the coercion
    and the quote-support check (``quote_support.coverage_value_supported``), and ``synonyms`` is
    the field's own alias table keyed by its DOTTED id, never the bare-id map. ``None`` keeps the
    seven shared fields' path exactly as it was.

    Returns ``(provenanced_field, optional diagnostic, optional deferral record)``.
    ``field_id`` is the bare step attribute name (a step invariant); ``dotted`` is
    the human-readable path used for diagnostics and the deferral record. For
    Literal-typed fields the LLM's free text is first run through the synonym
    resolver (precision-only: underspecified terms stay unresolved →
    ``value_not_in_literal``).
    """
    if fe.status == "missing":
        return _missing_pf(field_id, t, "not_stated_in_text"), None, None

    if fe.status == "deferred":
        return _process_deferred(field_id, dotted, fe, t, text)

    if fe.status == "varied":
        return _process_varied(
            field_id,
            dotted,
            fe,
            literal_type,
            t,
            text,
            value_context,
            use_synonym_table,
            value_kind,
            synonyms,
        )

    # fe.status == "extracted" — value validated, then quote resolved to a span.
    # The extracted arm guarantees both are set (enforce_status_constraints);
    # guard with a raise (not assert) so -O keeps it and value narrows to str.
    if fe.value is None or fe.verbatim_quote is None:
        raise ValueError("extracted FieldExtractionResult must set value and verbatim_quote")
    # D4 (2026-11-26, C7): an answer that has a ``member`` slot is read under the contract of the
    # prompts of that date: the value is the paper's words and the member is the model's reading
    # of them. Every other answer (a value the checking pass supplied, a stored raw value, a test
    # double of the older shape) is read as before.
    term_answer = isinstance(fe, TermFieldResult)
    model_member = (fe.member or "").strip() or None if isinstance(fe, TermFieldResult) else None
    #: every note the member check leaves on this value: (the item's words, the note)
    notes: list[tuple[str, str]] = []
    #: the alias table's reading of each term of the value, before the member check
    tables: list[Any] | None = None
    value: Any
    if value_kind is not None:
        # The coverage calls' coercions, one literal reason per failure so test_render.py's reason
        # scan reads them here (a local bound to a function return is refused there).
        if value_kind == "bool":
            parsed = _parse_yes_no(fe.value)
            if parsed is None:
                return (
                    _missing_pf(field_id, t, "value_not_boolean"),
                    ExtractionDiagnostic(dotted, "value_not_boolean", fe.value, fe.verbatim_quote),
                    None,
                )
            value = parsed
        elif value_kind in ("number", "int"):
            number = _parse_number(fe.value, integer=value_kind == "int")
            if number is None:
                return (
                    _missing_pf(field_id, t, "value_not_numeric"),
                    ExtractionDiagnostic(dotted, "value_not_numeric", fe.value, fe.verbatim_quote),
                    None,
                )
            value = number
        elif value_kind == "number_list":
            # schema 0.8.0 (the scrub thresholds): the field is a list. Until D4 the prompt line
            # asked for one number, and one number was read. A first build of 0.8.0 split the
            # string on commas and "and"; its review found a citation year and a count of
            # volumes stored as thresholds ("0.5 mm (Power et al., 2012)", "0.5 mm, 5 contiguous
            # volumes"), each of them in the quote. Several numbers needed a format the prompt
            # states (DESIGN_prompt_schema_2026-11 D4).
            #
            # D4 (2026-11-26, C9): the prompt line states the format, the numbers the text
            # states for the criteria, in the order it gives them, separated by semicolons.
            # Each piece is read as one number was: the piece as a number, else the number it
            # begins with. Where a piece gives none the format was not followed, and the value
            # is read as before D4: by its leading number alone.
            #
            # A piece that reads as "nan" or "inf" holds no number (the review of D4): float()
            # takes both, no quote holds either, and the whole value was refused for it.
            pieces = [piece for piece in str(fe.value).split(";") if piece.strip()]
            numbers = [
                n if n is not None and math.isfinite(n) else None
                for n in (_parse_number(piece, integer=False) for piece in pieces)
            ]
            if len(pieces) > 1 and all(n is not None for n in numbers):
                value = [float(n) for n in numbers if n is not None]
            else:
                # one piece left once the empty ones are dropped is the value ("; 5" is 5: an
                # empty piece is no piece, also before the number)
                number = _parse_number(pieces[0] if len(pieces) == 1 else fe.value, integer=False)
                if number is None:
                    return (
                        _missing_pf(field_id, t, "value_not_numeric"),
                        ExtractionDiagnostic(
                            dotted, "value_not_numeric", fe.value, fe.verbatim_quote
                        ),
                        None,
                    )
                value = [float(number)]
        elif value_kind == "band":
            band = _parse_band(fe.value)
            if band is None:
                return (
                    _missing_pf(field_id, t, "value_not_numeric"),
                    ExtractionDiagnostic(dotted, "value_not_numeric", fe.value, fe.verbatim_quote),
                    None,
                )
            value = band
        elif value_kind == "term":
            tables = [_resolve_term(str(fe.value), literal_type, synonyms, dotted)]
            value, note = _checked_term(
                dotted, tables[0], model_member, literal_type, value_context
            )
            if note is not None:
                notes.append((value.verbatim or "", note))
        elif value_kind == "term_list":
            items = _field_items(dotted, str(fe.value), literal_type, synonyms)
            if not items:
                return (
                    _missing_pf(field_id, t, "value_not_in_literal"),
                    ExtractionDiagnostic(
                        dotted, "value_not_in_literal", fe.value, fe.verbatim_quote
                    ),
                    None,
                )
            tables = _resolve_term_list(items, literal_type, synonyms, dotted)
            value, list_notes = _checked_term_list(dotted, tables, model_member, literal_type)
            notes.extend(list_notes)
        else:  # "text": the paper's words, kept whole
            value = str(fe.value).strip()
    elif literal_type is not None:
        # 0.5.0 retype: recording NEVER depends on resolution succeeding. The paper's verbatim
        # term is always kept; ``resolved`` is filled only when the resolver produced a member,
        # and ``res_status`` records the resolver's verdict. A term the resolver cannot map is now
        # EXTRACTED with resolved=None — no longer relabeled MissingFromPaper (the false-missing
        # defect: the spec asserting absence where there was presence). See
        # spec.preprocessing.SpecifiedTerm and docs/findings/target_space-false-missing.md.
        verbatim = str(fe.value)
        resolved: Any
        res_status: Literal["resolved", "underspecified", "unrecognized"]
        # SYNONYMS_BY_FIELD is keyed on the BARE field_id, and ``method`` is now the bare id of
        # TWO fields: temporal_standardization.method and motion_correction.method. One entry
        # added under "method" would silently serve both, in either direction. Today neither has
        # an entry and the lookup is inert -- but that is a fact about the map's CONTENTS, not a
        # property of this code. ``use_synonym_table=False`` lets a caller make its exclusion
        # explicit rather than depend on that absence continuing.
        #
        # Re-keying the map on (step kind, field) was the alternative. It would change the
        # resolution path the SHARED call runs for four existing fields -- a larger change than
        # the collision warrants while exactly one caller needs to opt out.
        synonyms_entry = SYNONYMS_BY_FIELD.get(field_id) if use_synonym_table else None
        if synonyms_entry is not None:
            res = _resolve_shared_term(field_id, dotted, verbatim, value_context)
            if res.status == "resolved":
                resolved, res_status = res.resolved, "resolved"
            elif fe.value in typing.get_args(literal_type):
                resolved, res_status = (
                    fe.value,
                    "resolved",
                )  # LLM emitted an exact member (e.g. "other")
            else:
                # underspecified ("MNI") stays distinct from unrecognized ("atlas space") /
                # ambiguous so the completeness derivation can grade family vs absent.
                resolved = None
                res_status = "underspecified" if res.status == "underspecified" else "unrecognized"
        elif fe.value in typing.get_args(literal_type):
            resolved, res_status = fe.value, "resolved"  # no synonym table; exact member only
        else:
            resolved, res_status = None, "unrecognized"
        tables = [SpecifiedTerm(verbatim=verbatim, resolved=resolved, resolution=res_status)]
        value, note = _checked_term(dotted, tables[0], model_member, literal_type, value_context)
        if note is not None:
            notes.append((verbatim, note))
    else:
        try:
            value = float(fe.value)
        except (TypeError, ValueError):
            return (
                _missing_pf(field_id, t, "value_not_numeric"),
                ExtractionDiagnostic(dotted, "value_not_numeric", fe.value, fe.verbatim_quote),
                None,
            )

    if not fe.verbatim_quote:
        return (
            _missing_pf(field_id, t, "extraction_quote_missing"),
            ExtractionDiagnostic(dotted, "extraction_quote_missing", fe.value, fe.verbatim_quote),
            None,
        )

    # 2026-11-11 (pre-rerun item 1): a value's evidence is 1-3 verbatim spans. Each is resolved on
    # its own; the value is supported only if every span resolves, and the support check reads their
    # texts together. One quote is the path as it always was.
    more = tuple(
        q
        for q in dict.fromkeys(getattr(fe, "additional_quotes", None) or [])
        if q and q != fe.verbatim_quote
    )[:2]
    resolution = resolve_quote(fe.verbatim_quote, text)
    extra = [resolve_quote(q, text) for q in more]
    failed = next((r for r in (resolution, *extra) if r.span is None), None)
    if failed is not None and resolution.span is not None:
        return (
            _missing_pf(field_id, t, f"extraction_quote_unresolved:{failed.failure_reason}"),
            ExtractionDiagnostic(
                dotted,
                f"extraction_quote_unresolved:{failed.failure_reason}",
                fe.value,
                fe.verbatim_quote,
                more,
            ),
            None,
        )
    # A tolerant-tier RECOVERED span (span_resolver tier 5) is now KEPT and marked
    # span_recovered=True — honest because the marker distinguishes it from a clean match.
    # Step fields are marked-only in this release (no value-support guard here; that guard is
    # base_pipeline-scoped — see _build_base_pipeline). Only a genuine not-found span drops.
    # DATED NOTE, 2026-10-26: motion_correction.method is the first exception — extract_motion_method
    # applies motion_guard.motion_post_check AFTER this function returns (DELTA_value_in_quote_motion.md
    # §4). LATER THE SAME DAY the seven step fields got their own check, below, at the Extracted
    # return (quote_support.step_value_supported; DELTA_value_in_quote_step_fields.md §5): alias-whole
    # for the five Literal fields, digit-exact for the two numbers. "Marked-only" is no longer true of
    # any targeted field; the survey that preceded the change is
    # docs/findings/value-support-survey-step-fields.md.
    if resolution.span is None:
        return (
            _missing_pf(field_id, t, f"extraction_quote_unresolved:{resolution.failure_reason}"),
            ExtractionDiagnostic(
                dotted,
                f"extraction_quote_unresolved:{resolution.failure_reason}",
                fe.value,
                fe.verbatim_quote,
                more,
            ),
            None,
        )

    # Quote-support check for the step fields (quote_support.py; DELTA_value_in_quote_step_fields.md
    # §5, the author's rulings of 2026-10-26). Runs on the text the resolver LOCATED, after the span
    # resolved: a Literal value is supported when an alias of it, taken whole, is in that text; a
    # number when the number is in it, digit-exact. The motion field is not covered here (it has its
    # own post-check in extract_motion_method) and None means "not a checked field". One literal
    # reason at one _missing_pf call, so tests/test_render.py's reason scan can see it.
    # 2026-10-29 (the author's ruling): when the span was located through tier 6's named repairs,
    # the check reads the REPAIRED text. Tier 6 accepts a match only when the quote equals the
    # source character for character outside the named substitutions, so the model's quote IS the
    # source text with those substitutions undone (poldrack: "FD >0.25 mm", where the located span
    # reads "40.25 mm" and the number would otherwise sit after a 4). A clean or tier-5 span keeps
    # reading the located text, as before.
    support_texts = [fe.verbatim_quote if resolution.repairs else resolution.span.text]
    for q, r in zip(more, extra, strict=True):
        assert r.span is not None
        support_texts.append(q if r.repairs else r.span.text)
    support_text = " ".join(support_texts)
    supported = (
        coverage_value_supported(dotted, value, support_text)
        if value_kind is not None
        else step_value_supported(dotted, value, support_text)
    )
    # D4 (2026-11-26, C7): "a member returned with no term from the quote is refused". For an
    # answer with the slot every term is read on its own, and the value is refused where one
    # fails. Before, only a tool-shaped value was checked, and a category was left to the
    # checking pass (2026-11-09).
    #
    # - A term that has a member must come from one of its quotes (term_from_quote), each quote
    #   read on its own. One wording has a second support: see the C12 comment below.
    # - A term whose member the member check took off because the model read otherwise is read
    #   as the table read it, by the reading of the bullet above with the table's member: C7
    #   keeps such a value in the paper's words. Read as a term with no member, a value near
    #   the paper's words ("FSL FLIRT" for "FSL's FLIRT") was refused whole where the model
    #   differed, and kept where it agreed (the review of D4).
    # - A term that never had a member is read as before D4: a tool-shaped one against the
    #   quotes joined (quote_support.unresolved_term_supported), any other not at all. The
    #   older check reads the quote's tokens, which make two joins a faithful copy does not
    #   ("ICA-", line break, "AROMA"; "AFNI's 3dDespike"), so the term's own words in one
    #   quote count as well, by either reading of quote_support.words_stand_in.
    #
    # The verdict does not depend on the other terms of a list: the third build asked a term
    # without a member for its words only where the older check had refused the list, so a line
    # break in ANOTHER item's tool name decided whether this one was looked at.
    if term_answer and tables is not None:
        terms = value if isinstance(value, list) else [value]

        def from_quote(term: Any, table: Any) -> bool:
            read = term if term.resolved is not None else table
            if read.resolved is not None:
                if term_from_quote(dotted, read, support_texts, value_context):
                    return True
                # C12: a wording the alias resolved until C12, read by the model as the member
                # the alias gave it ("CONN toolbox (SPM)" as SPM's member). Its quote is read
                # as it was while the alias resolved the wording, by a name of that member:
                # C12 was ruled on the premise that the stricter table costs no value. With
                # any other member from the model only the words count.
                named = stopped_wording_named(dotted, str(read.verbatim or ""), support_text)
                return bool(read.resolution == "model_mapped" and named == read.resolved)
            if unresolved_term_supported(dotted, term, support_text) is not False:
                return True
            return any(words_stand_in(str(term.verbatim or ""), q) for q in support_texts)

        ok = all(from_quote(term, table) for term, table in zip(terms, tables, strict=True))
        supported = None if ok else False
    if supported is False:
        return (
            _missing_pf(field_id, t, "value_unsupported_by_quote"),
            ExtractionDiagnostic(
                dotted, "value_unsupported_by_quote", fe.value, fe.verbatim_quote, more
            ),
            None,
        )
    spans = [resolution.span, *(r.span for r in extra if r.span is not None)]
    return (
        _extracted_pf(
            field_id,
            t,
            value,
            spans,
            span_recovered=resolution.recovered or any(r.recovered for r in extra),
        ),
        # a member that was not taken leaves its note beside the value that is kept: the first
        # as the diagnostic's reason, all of them in ``member_notes``
        ExtractionDiagnostic(
            dotted,
            notes[0][1],
            fe.value,
            fe.verbatim_quote,
            more,
            member_notes=tuple(("", words, note) for words, note in notes),
        )
        if notes
        else None,
        None,
    )


#: Diagnostic reasons of the varied arm (DESIGN_applies_to.md, 2026-11-11). A dropped variant keeps
#: the reason its own value or quote failed; these name the ones that fail as variants.
VARIED_APPLIES_TO_ALL = "varied_variant_applies_to_all"
VARIED_APPLIES_TO_REPEATED = "varied_applies_to_repeated"
VARIED_NO_VALUE = "varied_variant_without_value"
APPLIES_TO_UNVERIFIED = "applies_to_unverified"
#: Stage 2b (2026-11-11, the author's item 1): the compared-models entry beside described variants
COMPARED_BESIDE_DESCRIBED = "varied_compared_entry_beside_described_variants"


def _names_compared(v: Any) -> bool:
    """A variant that is the compared-models entry, whether the model put the phrase in
    ``applies_to`` or in ``value`` (Stage 2: power_2014 put it in the value)."""
    if normalize_applies_to(v.applies_to or "") == COMPARED_MODELS:
        return True
    return isinstance(v.value, str) and normalize_applies_to(v.value) == COMPARED_MODELS


def _applies_to_located(applies_to: str, ext: Any, v: Any, text: str) -> tuple[bool, list[Span]]:
    """Stage 2b item 3: whether the part's words are in the paper, and where. In order: the value's
    own sentence (its span is the location); the sentence the model tied it with
    (``applies_to_quote``, resolved); anywhere in the methods text, headings included (the matched
    words' span). Unverified only when found nowhere."""
    if (
        any(free_text_supported(applies_to, s.text) for s in ext.spans)
        or free_text_supported(applies_to, v.verbatim_quote)
        or any(free_text_supported(applies_to, q) for q in getattr(v, "additional_quotes", []))
    ):
        return True, []
    if v.applies_to_quote:
        res = resolve_quote(v.applies_to_quote, text)
        if res.span is not None and free_text_supported(
            applies_to, v.applies_to_quote if res.repairs else res.span.text
        ):
            return True, [res.span]
    at = locate_phrase(applies_to, text)
    if at is not None:
        return True, [Span(start=at[0], end=at[1], text=text[at[0] : at[1]])]
    return False, []


def _process_varied(
    field_id: str,
    dotted: str,
    fe: Any,
    literal_type: Any,
    t: Any,
    text: str,
    value_context: float | None,
    use_synonym_table: bool,
    value_kind: str | None,
    synonyms: tuple[dict[str, list[str]], list[str] | None] | None,
) -> tuple[ProvenancedField, ExtractionDiagnostic | None, DeferralRecord | None]:
    """A field the paper states differently for different parts of its data (fork A1).

    Each variant's value and quote go through the one span path and the value-support check
    exactly as an extracted field's do; a variant that fails is dropped and counted
    (``variants_dropped``), never shown as the paper's. Its ``applies_to`` words must be in its
    quote, in ``applies_to_quote`` resolved, or (Stage 2b) anywhere in the methods text, whose span
    is then kept in ``applies_to_spans``; if found nowhere, the variant is kept with
    ``applies_to_verified`` False (shown unverified, never dropped, never made "all"). A variant
    labelled "all" or repeating another's label (after :func:`normalize_applies_to`) is dropped.

    Compared models (Stage 2b, the author's item 1, superseding fork C2 as first built): variants
    each described are kept, one per model, and a compared-models entry beside them is dropped; the
    compared-models entry alone, with the phrase in ``applies_to`` or in ``value``, becomes the one
    value-less entry with the sentence that states the variation. One or more surviving variants
    stay ``Varied``, never
    collapsed to an "all" value; none surviving is the first failure's gap. Returns the first
    diagnostic only, as the other branches do."""
    variants: list[Variant[Any]] = []
    dropped = 0
    first_gap: ProvenancedField | None = None
    diag: ExtractionDiagnostic | None = None
    seen: set[str] = set()
    #: D4: the member check's notes of every part that is kept, each under the part's name as
    #: the record stores it (stripped), so that the checking pass's draft finds them
    #: (render.variant_key). One diagnostic is returned, as before; it carries all of them.
    kept_notes: list[tuple[str, str, str]] = []
    #: The first kept part that has a note: (reason, value, quote, part, what it wrote in
    #: member). A note is no event of the field: the diagnostic is the first part that was
    #: dropped or left unverified, as before D4, and only where there is none is it this one.
    #: In the third build a kept part's note took the one diagnostic, and a later dropped
    #: part's reason, value and quote were recorded nowhere (the review of that build).
    first_noted: tuple[str, Any, str | None, str, str | None] | None = None

    def note(
        reason: str, value: Any, quote: str | None, applies_to: str, member: str | None = None
    ) -> None:
        nonlocal diag
        if diag is None:
            diag = ExtractionDiagnostic(
                f"{dotted}[{applies_to}]", reason, value, quote, raw_member=member
            )

    def wrote(v: Any) -> str | None:
        """What a part wrote in ``member``, for the diagnostic of an event that is the part's:
        the string, "" for an empty slot, None for an answer with no slot."""
        return (getattr(v, "member", None) or "") if isinstance(fe, TermFieldResult) else None

    # Stage 2b item 1: variants each described win; the compared-models entry stands alone only when
    # nothing is described, normalised to the null form whichever slot carried the phrase
    compared = [v for v in fe.variants if _names_compared(v)]
    described = [v for v in fe.variants if not _names_compared(v)]
    if compared and described:
        dropped += len(compared)
        for v in compared:
            note(COMPARED_BESIDE_DESCRIBED, v.value, v.verbatim_quote, v.applies_to, wrote(v))
    elif compared:
        lead = compared[0]
        res = resolve_quote(lead.verbatim_quote, text)
        dropped += len(compared) - 1
        if res.span is None:
            dropped += 1
            note(VARIED_NO_VALUE, None, lead.verbatim_quote, COMPARED_MODELS, wrote(lead))
            return _missing_pf(field_id, t, "varied_no_variant_checked"), diag, None
        return (
            ProvenancedField[t](
                field_id=field_id,
                extraction=Varied[t](
                    variants=[
                        Variant[t](
                            value=None,
                            spans=[res.span],
                            applies_to=COMPARED_MODELS,
                            confidence=_CONFIDENCE,
                            span_recovered=res.recovered,
                        )
                    ],
                    variants_dropped=dropped,
                ),
                inference=NotApplicable(),
            ),
            diag,
            None,
        )
    for v in described:
        key = normalize_applies_to(v.applies_to)
        if key == APPLIES_TO_ALL or not key:
            dropped += 1
            note(VARIED_APPLIES_TO_ALL, v.value, v.verbatim_quote, v.applies_to, wrote(v))
            continue
        if key in seen:
            dropped += 1
            note(VARIED_APPLIES_TO_REPEATED, v.value, v.verbatim_quote, v.applies_to, wrote(v))
            continue
        if v.value is None:  # a value-less variant that is not the compared-models entry
            dropped += 1
            note(VARIED_NO_VALUE, None, v.verbatim_quote, v.applies_to, wrote(v))
            continue
        # D4 (2026-11-26, C7): a variant of an answer that has a ``member`` slot carries its own
        # member, and is read under the same contract as the field
        sub: StepFieldResult
        if isinstance(fe, TermFieldResult):
            sub = TermFieldResult(
                status="extracted",
                value=v.value,
                verbatim_quote=v.verbatim_quote,
                additional_quotes=list(getattr(v, "additional_quotes", None) or []),
                member=getattr(v, "member", None),
            )
        else:
            sub = StepFieldResult(
                status="extracted",
                value=v.value,
                verbatim_quote=v.verbatim_quote,
                additional_quotes=list(getattr(v, "additional_quotes", None) or []),
            )
        pf, sub_diag, _ = _process_field(
            field_id,
            dotted,
            sub,
            literal_type,
            t,
            text,
            value_context,
            use_synonym_table,
            value_kind,
            synonyms,
        )
        if not isinstance(pf.extraction, Extracted):
            dropped += 1
            first_gap = first_gap or pf
            if sub_diag is not None:
                note(
                    sub_diag.failure_reason,
                    v.value,
                    v.verbatim_quote,
                    v.applies_to,
                    sub_diag.raw_member,
                )
            continue
        if sub_diag is not None:  # a member that was not taken (D4): the variant is kept
            first_noted = first_noted or (
                sub_diag.failure_reason,
                v.value,
                v.verbatim_quote,
                v.applies_to,
                sub_diag.raw_member,
            )
            kept_notes.extend(
                (v.applies_to.strip(), words, reason)
                for _part, words, reason in sub_diag.member_notes
            )
        seen.add(key)
        ext = pf.extraction
        verified, at_spans = _applies_to_located(v.applies_to, ext, v, text)
        if not verified:
            note(
                APPLIES_TO_UNVERIFIED,
                v.value,
                v.applies_to_quote or v.verbatim_quote,
                v.applies_to,
                wrote(v),
            )
        variants.append(
            Variant[t](
                value=ext.value,
                spans=ext.spans,
                applies_to=v.applies_to.strip(),
                applies_to_spans=at_spans,
                applies_to_verified=verified,
                confidence=ext.confidence,
                span_recovered=ext.span_recovered,
            )
        )
    if not variants:
        return first_gap or _missing_pf(field_id, t, "varied_no_variant_checked"), diag, None
    if diag is None and first_noted is not None:
        reason, noted_value, noted_quote, part, member = first_noted
        diag = ExtractionDiagnostic(
            f"{dotted}[{part}]", reason, noted_value, noted_quote, raw_member=member
        )
    if diag is not None and kept_notes:
        diag = dataclasses.replace(diag, member_notes=tuple(kept_notes))
    return (
        ProvenancedField[t](
            field_id=field_id,
            extraction=Varied[t](variants=variants, variants_dropped=dropped),
            inference=NotApplicable(),
        ),
        diag,
        None,
    )


_YES = frozenset({"yes", "y", "true", "performed", "applied", "1"})
_NO = frozenset({"no", "n", "false", "not performed", "not applied", "0"})


def _parse_yes_no(raw: object) -> bool | None:
    """``yes`` / ``no`` (and the obvious spellings) to a bool; anything else is ``None``."""
    if isinstance(raw, bool):
        return raw
    token = str(raw).strip().lower().rstrip(".")
    if token in _YES:
        return True
    if token in _NO:
        return False
    return None


def _parse_number(raw: object, *, integer: bool) -> float | int | None:
    """A number from the model's string: the whole string, else its leading number (``3rd`` ->
    3, ``0.5 mm`` -> 0.5). An integer field refuses a fractional value.

    2026-11-25: the leading number is read by ``quote_support.leading_number``, the reading the
    quote check gives the same characters in the quote: "1,000" is 1000, "0,5" is 0.5, "0.5,3" is
    0.5 as "0.5, 3" is (one number is kept), ".5 mm" is 0.5. Before, every comma was deleted
    first: "0,5" was 5.0, which the quote "FD > 0,5 mm" supported, and "0.5,3" was 0.53.
    """
    text = str(raw).strip()
    try:
        number = float(text)
    except ValueError:
        leading = leading_number(text)
        if leading is None:
            return None
        number = leading
    if integer:
        return int(number) if number.is_integer() else None
    return number


#: The range mark of a band string: a hyphen that is not directly followed by a letter. A hyphen
#: followed by a letter joins a word or a unit to what stands before it ("high-pass", "cut-off",
#: "rest-fMRI", "128-s", "0.1-Hz") and separates no two edges. The unit is therefore no longer
#: removed from the string first: that step changed no reading (the old reader gives the same
#: band with and without it on every stored band string), and here it would turn "0.1-Hz" into
#: "0.1-", a high-pass.
_BAND_MARK = re.compile(r"-(?![^\W\d_])")
#: An edge whose number is in seconds ("100 s", "128-s"): a period or a width, no frequency.
_SECONDS_EDGE = re.compile(r"\D*\d[\d.,]*\s*-?\s*(?:s|secs?|seconds?)\b", re.IGNORECASE)


def _parse_band(raw: object) -> tuple[float | None, float | None] | None:
    """A frequency band "low-high" in Hz (report v2 §1a): "0.01-0.1" -> (0.01, 0.1); a high-pass
    "0.01-" -> (0.01, None); a low-pass "-0.1" -> (None, 0.1). ``None`` when it is not a band.
    Each edge is the first number of its side, read as ``quote_support.read_numbers`` reads it
    (2026-11-25): "0,01-0,1" -> (0.01, 0.1), where each edge was read as 0 before.

    The two sides are parted at the range mark (``_BAND_MARK``, 2026-11-25), not at the first
    hyphen of the string. Before, the checking pass's "high-pass with a 50 s cutoff period (0.02
    Hz)" was parted inside "high-pass" and read as the low-pass (None, 50.0), which its quote
    supported: six stored values, bassett_2011 and hermans_2024. It holds no range mark and is
    no band now ("value_not_numeric"); "band-pass 0.01-0.1 Hz" is (0.01, 0.1).

    An edge in seconds makes it no band (2026-12-24, the author: "Fix the cutoffs"). Before, the
    checking pass's "high-pass temporal filtering equivalent to 100 s" was parted at its "to" and
    read as the low-pass (None, 100.0), bachtiar_2015. Such a cutoff has its own field, ``cutoff``."""
    text = str(raw).strip().replace("\u2013", "-").replace("\u2014", "-").replace(" to ", "-")
    mark = _BAND_MARK.search(text)
    if mark is None:
        return None
    low_s, high_s = text[: mark.start()], text[mark.end() :]
    if _SECONDS_EDGE.match(low_s) or _SECONDS_EDGE.match(high_s):
        return None
    low = next(iter(read_numbers(low_s)), None)
    high = next(iter(read_numbers(high_s)), None)
    if low is None and high is None:
        return None
    if low is not None and high is not None and low >= high:
        return None
    return (low, high)


#: The separators of a list value: a comma, a semicolon, a slash, "and", a plus sign. Narrowed by
#: D2b (2026-11-25), after the D1 sweep found single terms cut in two:
#: - a comma between two digits is a decimal or a thousands mark ("FD > 0,5 mm", "10,000"), and a
#:   slash between two digits is a fraction ("DVARS > 1/2");
#: - an "and" joined by a hyphen on either side is part of a name ("Realign-and-Unwarp").
_TERM_SPLIT = re.compile(r"\s*(?:(?<!\d),|,(?!\d)|;|(?<!\d)/|/(?!\d)|(?<![\w-])and(?![\w-])|\+)\s*")
#: A unit and what it is counted per is one token, not two list items ("FD > 0.2 mm/TR",
#: "DVARS > 0.5 %BOLD/s"). Held before the split (D2b).
_UNIT_RATIO = re.compile(
    r"(?:(?<![A-Za-z])(?:mm|cm|voxels?|degrees?|deg)|%\s*BOLD|%|\u00b0)\s*/\s*"
    r"(?:TR|s|sec|seconds?|ms|min|volumes?|vols?|frames?|scans?|time\s*points?)\b",
    re.IGNORECASE,
)


#: "or" as a word of its own, read as "and" is: not joined by a hyphen, lower case.
_OR = re.compile(r"(?<![\w-])or(?![\w-])")
#: An item with more "or"s than this is no list of criteria and stays whole. Each "or" resolves
#: the text on its sides (both, or the right one alone for an "or" that opens the item), the left
#: one grown by every "or" that did not part, and where an item was begun as a criterion the last
#: item is resolved once more at the end. So the bound also keeps the work linear in the length
#: of the value (the review of D2c: 10 s on a value of 20,000 characters made of "or"s).
_OR_LIMIT = 8
#: A comparison that holds an "or" of its own. It is held whole where "or" may part two items, so
#: that "FD greater than or equal to 0.5 mm" is read as one side wherever it stands (the review
#: of D2c: it parted as the first side of an "or" and not as the second).
_THAN_OR_EQUAL = re.compile(r"\bthan\s+or\s+equal\s+to\b", re.IGNORECASE)
_PAREN = re.compile(r"\([^()]*\)")
#: "other (the paper's phrase)" or "other: the paper's phrase" (2026-11-03, the author's ruling on
#: the distortion method: "other" must carry the paper's phrase and is checked against it). D2b
#: (2026-11-25): the phrase may hold parentheses of its own, when they balance ("other (unwarping
#: (FUGUE))"), and a comma or a spaced dash introduces it as a colon does ("other - CONN toolbox").
#: Before, such a value went to the alias table, where an alias inside the phrase claimed its
#: member. A hyphen with no space before it is part of a word ("other-direction phase encoding").
_OTHER_IN_PARENTHESES = re.compile(r"^other\s*\((?P<p>.+)\)\s*$", re.IGNORECASE | re.DOTALL)
_OTHER_INTRODUCED = re.compile(
    r"^other(?:\s*[:,]|\s+[-\u2013\u2014])\s*(?P<q>.+?)\s*$", re.IGNORECASE | re.DOTALL
)
_HELD = re.compile(r"\x00(\d+)\x00")


def _other_phrase(value: str) -> str | None:
    """The paper's phrase of an "other ..." value, or None when the value is not of that form."""
    text = value.strip()
    in_parentheses = _OTHER_IN_PARENTHESES.match(text)
    if in_parentheses:
        phrase = in_parentheses.group("p")
        depth = 0
        for ch in phrase:
            depth += (ch == "(") - (ch == ")")
            if depth < 0:
                break
        if depth == 0:  # one outer pair: "other (a) (b)" and "other (a (b)" are not of this form
            return str(phrase).strip() or None
        return None
    introduced = _OTHER_INTRODUCED.match(text)
    return introduced.group("q").strip() or None if introduced else None


def _keep_whole(
    dotted: str, synonyms: tuple[dict[str, list[str]], list[str] | None] | None
) -> tuple[str, ...]:
    """The terms of a list field that the splitter must not cut (D2b, 2026-11-25), as regular
    expressions: the field's aliases that hold a separator of their own ("blip-up/blip-down",
    "ICA+FIX"), the longest first, and its compound terms (coverage_fields.COMPOUND_TERMS)."""
    aliases = sorted(
        {a for group in (synonyms[0] if synonyms else {}).values() for a in group},
        key=len,
        reverse=True,
    )
    patterns = []
    for alias in aliases:
        if not _TERM_SPLIT.search(alias):
            continue
        body = re.escape(alias).replace(r"\ ", r"\s+")
        for sep in ("/", r"\+", ",", ";"):
            body = body.replace(sep, rf"\s*{sep}\s*")
        patterns.append(body)
    return (*patterns, *COMPOUND_TERMS.get(dotted, ()))


def _resolve_shared_term(
    field_id: str, dotted: str, verbatim: str, value_context: float | None
) -> SynonymResolution:
    """A term of a field of the shared call: its table, then its blocks
    (coverage_fields.resolve_shared, D2c). A field that shares a bare id with one of the four and
    is not one of them reads the table alone, as every such field did before."""
    if dotted in SHARED_VOCABULARY_FIELDS:
        return resolve_shared(dotted, verbatim, value_context)
    syns, under = SYNONYMS_BY_FIELD[field_id]
    return resolve_to_literal(verbatim, syns, under, value_context)


def _or_member(
    dotted: str,
    literal_type: Any,
    synonyms: tuple[dict[str, list[str]], list[str] | None] | None,
) -> Callable[[str], str | None] | None:
    """For a list field in which "or" may part two items (coverage_fields.OR_JOINS_ITEMS; D2c,
    2026-11-25, the author's ruling C11): the member a piece of text has as a criterion of its
    own, else None. For every other field, None: "or" parts nothing there.

    A piece is a criterion of its own when it resolves to a member as an item would, and is that
    one measure with at most its threshold, in a unit of that measure (coverage_fields
    .bare_criterion and OR_UNITS: "FD > 0.2 mm/TR", "DVARS of 3 SD or above"), or is read whole
    by a rule of the field ("global signal > 3 SD").
    Any other word beside the name leaves it inside its item: a negation ("no DVARS", "rather
    than FD"), a qualifier, a description that holds an alias ("the RMS of the volume-to-volume
    BOLD change"). So does a name that is too weak to make a criterion alone
    (coverage_fields.OR_WEAK_ALIASES: an author's name, the bare "root mean square").

    This decides where an "or" parts and nothing else. An item is resolved by the table
    afterwards, as an item after a comma is: there "no DVARS" resolves to dvars, as it did before
    D2c."""
    if dotted not in OR_JOINS_ITEMS or synonyms is None:
        return None
    syns, _under = synonyms
    weak = frozenset(name.lower() for name in OR_WEAK_ALIASES.get(dotted, ()))
    units = OR_UNITS.get(dotted, {})

    def member(piece: str) -> str | None:
        if not piece:
            return None
        got = _resolve_term(piece, literal_type, synonyms, dotted).resolved
        if got is None or got in rules_resolve(dotted, piece):
            return got  # no member; or a rule that reads the whole item, which is closed already
        names = [got, *syns.get(got, [])]
        return got if bare_criterion(piece, names, weak, units.get(got)) else None

    return member


def _field_items(
    dotted: str,
    raw: str,
    literal_type: Any,
    synonyms: tuple[dict[str, list[str]], list[str] | None] | None,
) -> list[str]:
    """The items of a list value of this field. The one splitter call of the extractor;
    term_audit's self-check of the alias tables makes the same call. A stored record's items are
    never split again (reresolve_terms.py).

    Where the "or" rule made something of the value (D2c), it may give a member to nothing but
    its own items. The list resolver completes an unresolved item with the head noun of the item
    after it when that one resolved (:func:`_resolve_term_list`), and an item the rule makes
    resolves where the item it came from did not: "global intensity RMS, framewise displacement
    or DVARS > 5%" gave its first item the noun of "framewise displacement", and with it
    Jenkinson's displacement (the review of D2c). So each item the rule did not part must resolve
    as it does in the list without the rule. Where one does not, the value is split as it was
    before D2c."""
    groups = _split_groups(
        raw, _keep_whole(dotted, synonyms), _or_member(dotted, literal_type, synonyms)
    )
    items = [part for _item, parts in groups for part in parts]
    if all(parts == [item] for item, parts in groups):
        return items
    plain = [item for item, _parts in groups]
    before = _resolve_term_list(plain, literal_type, synonyms, dotted)
    after = iter(_resolve_term_list(items, literal_type, synonyms, dotted))
    for (item, parts), was in zip(groups, before, strict=True):
        now = [next(after) for _part in parts]
        if parts == [item] and now[0].resolved != was.resolved:
            return plain
    return items


def _split_terms(
    raw: str,
    keep_whole: tuple[str, ...] = (),
    or_member: Callable[[str], str | None] | None = None,
) -> list[str]:
    """A comma/and-separated list value into its items, empty items dropped. A parenthesised
    phrase is one piece ("other (unwarping and resampling)" is not split at its "and"), nested
    parentheses included; so are a unit ratio and every ``keep_whole`` term (D2b, 2026-11-25).

    With ``or_member`` (D2c; see :func:`_parted_at_or`), an item is parted at its "or"s where
    every item that makes is a criterion of its own: "FD > 0.2 mm or DVARS > 5%" is two criteria.
    Anywhere else the item is as it was. A plain separator cut "0.5 mm or more" and "greater than
    or equal to", and made a second member of "Jenkinson" and of "no DVARS"."""
    return [part for _item, parts in _split_groups(raw, keep_whole, or_member) for part in parts]


def _split_groups(
    raw: str,
    keep_whole: tuple[str, ...] = (),
    or_member: Callable[[str], str | None] | None = None,
) -> list[tuple[str, list[str]]]:
    """:func:`_split_terms`, with each item beside what the "or" rule made of it: (the item as a
    comma or "and" leaves it, its items). The second is the first alone wherever the rule made
    nothing, and always without ``or_member``."""
    held: list[str] = []

    def hold(m: re.Match[str]) -> str:
        held.append(m.group(0))
        return f"\x00{len(held) - 1}\x00"

    masked = raw.replace("\x00", "")  # the placeholder's own character never reaches a held span
    for pattern in keep_whole:
        masked = re.sub(pattern, hold, masked, flags=re.IGNORECASE)
    masked = _UNIT_RATIO.sub(hold, masked)
    if or_member is not None:
        masked = _THAN_OR_EQUAL.sub(hold, masked)
    while True:  # innermost pair first, then the pair around it
        masked, n = _PAREN.subn(hold, masked)
        if not n:
            break

    def restore(text: str) -> str:
        # one pass per level of nesting; the bound keeps a malformed value from looping for ever
        for _ in range(len(held) + 1):
            if not _HELD.search(text):
                break
            text = _HELD.sub(lambda m: held[int(m.group(1))], text)
        return text

    groups: list[tuple[str, list[str]]] = []
    for item in _TERM_SPLIT.split(masked):
        if not item.strip():
            continue
        parts = [item] if or_member is None else _parted_at_or(item, or_member, restore)
        groups.append((restore(item.strip()), [restore(p.strip()) for p in parts if p.strip()]))
    return groups


def _parted_at_or(
    item: str, or_member: Callable[[str], str | None], restore: Callable[[str], str]
) -> list[str]:
    """One item of a list field in which "or" may part two items (D2c, the author's ruling C11),
    as the items the rule makes of it: the item alone wherever it makes none.

    The item is read from the left. It is cut at an "or" where the text before it, as it has
    grown, and the text after it, up to the next "or", are each a criterion of their own
    (:func:`_or_member`) and the two members differ. Every "or" that opens the item, a separator
    before it having parted the list ("FD > 0.2 mm, DVARS > 5%, or global signal > 3 SD"), is
    dropped where a criterion follows it. An "or" that does neither stays in the text and the
    text grows over it: after a comparative ("0.5 mm or more"), between two names for one
    measure ("FD or framewise displacement"), beside anything that is no bare criterion. The "or"
    of "than or equal to" is not read here: the comparison is held whole before the item comes
    (:data:`_THAN_OR_EQUAL`).

    The last item was read as a criterion up to its next "or" only, and what it grew by after
    that has to leave it one, of the same member ("DVARS of 3 SD or above"). Where it does not,
    NOTHING is made of the item: it stays whole, as it was before D2c. Without that check
    "global signal > 3 SD or no DVARS" left the rule as one item, which no rule and no bare form
    reads, and the table gave it the member of the side the form had refused (the review of D2c).
    So every item the rule makes is a criterion of its own."""
    pieces = _OR.split(item)
    if len(pieces) - 1 > _OR_LIMIT:
        return [item]
    made: list[str] = []
    current = pieces[0]
    last: str | None = None  # the member the last item was begun as a criterion of
    for piece in pieces[1:]:
        right = or_member(restore(piece.strip()))
        if not current.strip():
            # The "or" opens the item and is dropped. Where no criterion follows it, ``last`` is
            # None, and unless what follows grows into one, nothing is made of the item.
            current, last = piece, right
            continue
        left = or_member(restore(current.strip()))
        if left is not None and right is not None and left != right:
            made.append(current)
            current, last = piece, right
        else:
            current = f"{current}or{piece}"
    if last is None or or_member(restore(current.strip())) != last:
        return [item]
    return [*made, current]


def _resolve_term(
    verbatim: str,
    literal_type: Any,
    synonyms: tuple[dict[str, list[str]], list[str] | None] | None,
    dotted: str | None = None,
) -> SpecifiedTerm:
    """The 0.5.0 recording rule for a coverage-call term: the paper's words always kept; resolved
    through the field's own table when one is given, else by exact membership. "other (phrase)"
    resolves to ``other`` with the phrase as the verbatim (2026-11-03), so its support check reads
    the paper's words."""
    members = typing.get_args(literal_type)
    phrase = _other_phrase(verbatim)
    if phrase is not None and "other" in members:
        return SpecifiedTerm(verbatim=phrase, resolved="other", resolution="resolved")
    # 2026-11-24 (the resolver audit): an exact member token is that member, before any alias of
    # another member can claim it, unless a dated ruling sends it elsewhere; then the field's
    # count and modifier rules (TERM_RULES), then the alias table.
    rules = TERM_RULES.get(dotted or "")
    if verbatim in members:
        target = rules.exact_overrides.get(verbatim, verbatim) if rules else verbatim
        return SpecifiedTerm(verbatim=verbatim, resolved=target, resolution="resolved")
    by_rule = rules_resolve(dotted or "", verbatim)
    if by_rule:
        return SpecifiedTerm(verbatim=verbatim, resolved=by_rule[0], resolution="resolved")
    if synonyms is not None:
        syns, under = synonyms
        # The table's reading, and what keeps its member from the term (table_reading): a block
        # of the field; D2b (2026-11-25), a member the rules find named in the term (an SPM
        # release) beside the one the table returned, so the term names two; D4 (2026-11-26,
        # C12), an alias that resolves only as the whole wording ("SPM") inside a longer one
        # ("CONN toolbox (SPM)"). In each case the term keeps its words.
        res, stopped = table_reading(dotted or "", verbatim, syns, under)
        if res.status == "resolved" and stopped is None:
            return SpecifiedTerm(verbatim=verbatim, resolved=res.resolved, resolution="resolved")
        if res.status == "underspecified":
            return SpecifiedTerm(verbatim=verbatim, resolved=None, resolution="underspecified")
        return SpecifiedTerm(verbatim=verbatim, resolved=None, resolution="unrecognized")
    return SpecifiedTerm(verbatim=verbatim, resolved=None, resolution="unrecognized")


#: A first item that rules something out is not completed with the next item's noun ("excluding
#: white and gray matter" must not record white matter as a regressor).
_NEGATED = re.compile(r"\b(?:no|not|non|without|excluding|except|neither|nor)\b", re.IGNORECASE)


def _resolve_term_list(
    items: list[str],
    literal_type: Any,
    synonyms: tuple[dict[str, list[str]], list[str] | None] | None,
    dotted: str | None = None,
) -> list[SpecifiedTerm]:
    """Each item of a list value resolved alone, then a coordination that shares its head noun
    completed (D2b, 2026-11-25). "anatomical and temporal CompCor" splits into "anatomical" and
    "temporal CompCor", and "white and gray matter" into "white" and "gray matter": the first item
    has lost the noun it shares with the second and resolved to nothing.

    An unresolved item is tried again with the last word, then the last two words, of the next
    item. Three conditions, each of which keeps a wrong member out: the next item resolved (the
    noun belongs to a term the vocabulary knows); the borrowed words alone name no member (else
    "in-house and FSL topup" would make "in-house" topup); the item does not rule anything out
    (:data:`_NEGATED`). The member is recorded; the item's words stay as the paper wrote them."""
    terms = [_resolve_term(item, literal_type, synonyms, dotted) for item in items]
    for i in range(len(terms) - 1):
        if terms[i].resolved is not None or terms[i + 1].resolved is None:
            continue
        own = items[i].strip()  # a suspended hyphen ("gradient- and ...") is a separator anyway
        if not own or _NEGATED.search(own):
            continue
        nxt = items[i + 1].split()
        for k in (1, 2):
            if len(nxt) <= k:
                break
            head = " ".join(nxt[-k:])
            if _resolve_term(head, literal_type, synonyms, dotted).resolved is not None:
                continue
            completed = _resolve_term(f"{own} {head}", literal_type, synonyms, dotted)
            if completed.resolved is not None:
                terms[i] = SpecifiedTerm(
                    verbatim=terms[i].verbatim, resolved=completed.resolved, resolution="resolved"
                )
                break
    return terms


def _step_not_performed_pf(field_id: str, t: Any) -> ProvenancedField:
    """A parameter of a step the paper states was NOT performed (R2, 2026-10-28): not a gap about
    the paper and not an extractor limitation -- its own reason, rendered "not applicable"."""
    return _missing_pf(field_id, t, "step_not_performed")


def _performed_cannot_defer_pf(field_id: str, t: Any) -> ProvenancedField:
    """A ``performed`` the model returned as deferred (the post-check of 2026-10-29): coerced to
    MissingFromPaper. A member of cobidas._UNVERIFIABLE_GAP_BASES -- the extractor looked and
    could not credit what it found -- never a source-absence claim. Literal reason here so the
    render test's reason scan sees it."""
    return _missing_pf(field_id, t, "performed_cannot_defer")


def _process_deferred(
    field_id: str, dotted: str, fe: FieldExtractionResult, t: Any, text: str
) -> tuple[ProvenancedField, ExtractionDiagnostic | None, DeferralRecord | None]:
    """Resolve a DEFERRED field's sentence to a span and build the DEFERRED arm.

    If the deferral sentence cannot be located verbatim, fall back to
    MissingFromPaper with a ``deferral_quote_unresolved`` diagnostic — the same
    treatment as an unresolvable extraction quote.
    """
    # The deferred arm of FieldExtractionResult guarantees these are set
    # (enforce_status_constraints); guard with a raise (not assert) so -O keeps it.
    if fe.deferral_sentence is None or fe.ref_string is None:
        raise ValueError("deferred FieldExtractionResult must set deferral_sentence and ref_string")
    resolution = resolve_quote(fe.deferral_sentence, text)
    if resolution.span is None:
        reason = f"deferral_quote_unresolved:{resolution.failure_reason}"
        return (
            _missing_pf(field_id, t, reason),
            ExtractionDiagnostic(dotted, reason, fe.ref_string, fe.deferral_sentence),
            None,
        )

    # provenance.Deferral.target_kind does not include "supplement" (FROZEN). Map
    # to "paper" for schema validity; the original is preserved in the
    # DeferralRecord so Fork B can skip supplement targets at resolution time.
    deferral_target_kind = "paper" if fe.target_kind == "supplement" else fe.target_kind
    deferral = Deferral(ref=fe.ref_string, span=resolution.span, target_kind=deferral_target_kind)
    record = DeferralRecord(
        field=dotted,
        ref_string=fe.ref_string,
        target_kind=fe.target_kind,
        deferral_sentence=fe.deferral_sentence,
    )
    return _deferred_pf(field_id, t, deferral, fe), None, record


_ATTRIBUTION_TRIGGERS = re.compile(
    r"(?:described|outlined|detailed|reported)\s+(?:by|in)"
    r"|following\b|as\s+(?:described\s+)?in\b"
    r"|procedures?\s+(?:of|in|described\s+(?:by|in))",
    re.IGNORECASE,
)
_AUTHOR = re.compile(
    # Curly apostrophe kept verbatim to match typographic author names (e.g. O'Connor).
    r"[A-Z][A-Za-z'’\-]+(?:\s+et\s+al\.?)?(?:\s+(?:and|&)\s+[A-Z][A-Za-z'’\-]+)?"  # noqa: RUF001
    r"(?:\s*,?\s*\(?\s*\d{4}[a-z]?\s*\)?)?"
)


def _parse_attribution_ref(quote: str) -> str | None:
    """If ``quote`` is a bare citation-attribution (hands the method to a Title-Case author,
    naming no pipeline), return the author/citation token; else None. Deliberately narrow
    (viduarre-class); returns None — not a fabricated ref — when it cannot cleanly parse an
    author."""
    m = _ATTRIBUTION_TRIGGERS.search(quote)
    if m is None:
        return None
    am = _AUTHOR.match(quote[m.end() :].lstrip())
    if am is None:
        return None
    return am.group(0).strip().rstrip(",") or None


def _build_version_pf(
    version_result: FieldExtractionResult | None, text: str
) -> ProvenancedField[str]:
    """Q1 — the PAPER-STATED base_pipeline version (extraction arm only; paper-only, firewall-clean).

    EXTRACTED iff the paper wrote a SEPARATE version string AND that value is supported by its own
    quote (``quote_supports_value`` — the SAME guard the name uses, so an INFERRED version — "0.4.0
    was current then" — cannot pass as EXTRACTED; that is Q2's job with a basis). Otherwise
    MissingFromPaper. The inference arm stays ``LeftMissing(version_deferred_to_kb)`` so Q2
    (``infer_base_pipeline_version``) still fires downstream — and Q2 bails on an EXTRACTED extraction
    arm, so the two never cross. A version only *attaches* when a name is extracted (it rides inside
    ``PipelineRef``); this helper's result is discarded on the missing-name branches below. ``None``
    (no version field supplied, e.g. legacy fixtures) is treated as MISSING.
    """
    if (
        version_result is not None
        and version_result.status == "extracted"
        and version_result.value
        and version_result.verbatim_quote
    ):
        vres = resolve_quote(version_result.verbatim_quote, text)
        if vres.span is not None and quote_supports_value(
            version_result.value, version_result.verbatim_quote
        ):
            # EXTRACTED value is certain -> inference NOT_APPLICABLE (the ProvenancedField invariant;
            # same as the extracted name). Q2 (infer_base_pipeline_version) bails on an EXTRACTED
            # extraction arm regardless, so Q1 and Q2 still never cross.
            return ProvenancedField[str](
                field_id="base_pipeline.version",
                extraction=Extracted[str](
                    value=version_result.value,
                    spans=[vres.span],
                    confidence=_CONFIDENCE,
                    span_recovered=vres.recovered,
                ),
                inference=NotApplicable(),
            )
    return ProvenancedField[str](
        field_id="base_pipeline.version",
        extraction=MissingFromPaper(searched_terms=[], sections_searched=[]),
        inference=LeftMissing(reason="version_deferred_to_kb"),
    )


def _build_base_pipeline(
    name_result: FieldExtractionResult,
    ref_result: FieldExtractionResult,
    text: str,
    version_result: FieldExtractionResult | None = None,
) -> tuple[ProvenancedField[PipelineRef] | MissingFromPaper, DeferralRecord | None]:
    """Assemble Preprocessing.base_pipeline from the three Layer-1 extraction results.

    Returns ``(field_or_bare_missing, optional DeferralRecord)`` — the record can't
    ride the field's return type, so it's a second tuple element (cf. _process_field).
    ``version_result`` is Q1: a paper-STATED version rides inside ``PipelineRef`` when a name is
    extracted (see :func:`_build_version_pf`); it is discarded on the missing-name branches.

    Four cases:
      (extracted name, extracted ref)  -> Extracted(PipelineRef(name=name, version=Q1 or MISSING))
                                          ref is attribution only
      (extracted name, deferred ref)   -> Extracted(PipelineRef(name=name)) +
                                          DeferralRecord for Fork B on the ref
      (missing name,   deferred ref)   -> DeferredToCitation on the pipeline itself
      (missing name,   missing/extracted ref) -> MissingFromPaper (bare)
    """
    bp_id = "base_pipeline"
    # Q1: a paper-STATED version becomes EXTRACTED here (paper-only, quote-guarded); else MISSING.
    # The inference arm stays LeftMissing so Q2 (infer_base_pipeline_version) still fires downstream.
    version_pf: ProvenancedField[str] = _build_version_pf(version_result, text)

    # Resolve a deferred ref once (with full narrowing so mypy is happy).
    ref_span = None
    ref_record: DeferralRecord | None = None
    deferred_pipeline_field: ProvenancedField[PipelineRef] | None = None
    # A reported deferral whose sentence will not ground is the FOURTH collapsing condition. It used
    # to fall through indistinguishably into the no-name gap, so a paper that named a citation was
    # told "no base pipeline named in source".
    ref_deferral_unresolved = False
    if ref_result.status == "deferred" and ref_result.ref_string and ref_result.deferral_sentence:
        ref_string = ref_result.ref_string
        ref_sentence = ref_result.deferral_sentence
        if ref_sentence == ref_string and is_citation_marker(ref_string):
            # Stage 2b item 4: a bare marker, grounded on the sentence of the methods text carrying it
            ref_span = marker_sentence(ref_string, text)
            if ref_span is not None:
                ref_sentence = ref_span.text
        else:
            ref_span = resolve_quote(ref_sentence, text).span
        if ref_span is not None:
            ref_record = DeferralRecord(
                field=bp_id,
                ref_string=ref_string,
                target_kind=ref_result.target_kind,
                deferral_sentence=ref_sentence,
            )
            # provenance.Deferral.target_kind has no "supplement" (FROZEN) -> map to "paper".
            tk = "paper" if ref_result.target_kind == "supplement" else ref_result.target_kind
            deferred_pipeline_field = ProvenancedField[PipelineRef](
                field_id=bp_id,
                extraction=DeferredToCitation(
                    deferrals=[Deferral(ref=ref_string, span=ref_span, target_kind=tk)],
                    searched_terms=ref_result.searched_terms,
                    sections_searched=ref_result.sections_searched,
                ),
                inference=LeftMissing(reason="deferred_to_citation"),
            )
        else:
            ref_deferral_unresolved = True

    # Case A/B: pipeline NAME is extracted and its quote resolves -> base_pipeline EXTRACTED,
    # guarded (Option A, value-support). The model can INFER a pipeline name from a citation rather
    # than read it (viduarre: value "HCP minimal preprocessing pipeline", quote "…procedure described
    # by Glasser et al." — the name is nowhere in the quote), and it does so on CLEAN spans too: the
    # quote it cites is real paper text, it just does not contain the value. So the value-support
    # check runs UNCONDITIONALLY on every extracted base_pipeline — clean or recovered — because a
    # clean span match only proves the QUOTE is real, not that the VALUE is in it. Promoting an
    # unsupported value to EXTRACTED would fabricate a name. The guard compares the model's OWN value
    # against its OWN quote — firewall-clean (no KB at extraction). Blast radius verified on the label
    # set: every correct clean-span extraction has its value in its quote, so none is demoted; the two
    # that flip (viduarre, poldrack) were wrong EXTRACTEDs that reclassify to their correct DEFERRED.
    # Scope: base_pipeline only (step-field recoveries stay span_recovered-only, not value-guarded).
    # Hoisted: ``name_res is None`` is the test for "the guard was never entered", which the gap
    # reason needs AFTER the guard. Scoped inside it, the no-name branch could not see it.
    name_res: SpanResolution | None = None
    if name_result.status == "extracted" and name_result.value and name_result.verbatim_quote:
        name_res = resolve_quote(name_result.verbatim_quote, text)
        if name_res.span is not None:
            recovered = name_res.recovered
            if quote_supports_value(name_result.value, name_result.verbatim_quote):
                # Value actually stated in the quote -> honest EXTRACTED (span_recovered still marks
                # a tolerant-tier provenance when the span itself was recovered).
                pipeline = PipelineRef(name=name_result.value, version=version_pf)
                field: ProvenancedField[PipelineRef] = ProvenancedField[PipelineRef](
                    field_id=bp_id,
                    extraction=Extracted[PipelineRef](
                        value=pipeline,
                        spans=[name_res.span],
                        confidence=_CONFIDENCE,
                        span_recovered=recovered,
                    ),
                    inference=NotApplicable(),
                )
                return field, ref_record  # ref deferral (if any) handed to Fork B
            # Recovered BUT value unsupported -> value-mislocalization. If the quote is a bare
            # citation attribution, reclassify as a deferral (the honest four-state answer); else
            # fall through to bare MISSING — never a fabricated EXTRACTED. A distinct LeftMissing
            # reason keeps this guard reclassification greppable vs a model-declared deferral.
            parsed_ref = _parse_attribution_ref(name_result.verbatim_quote)
            if parsed_ref is not None:
                guard_field: ProvenancedField[PipelineRef] = ProvenancedField[PipelineRef](
                    field_id=bp_id,
                    extraction=DeferredToCitation(
                        deferrals=[
                            Deferral(ref=parsed_ref, span=name_res.span, target_kind="paper")
                        ],
                        searched_terms=name_result.searched_terms,
                        sections_searched=name_result.sections_searched,
                    ),
                    inference=LeftMissing(reason="citation_shaped_name_value_unsupported"),
                )
                return guard_field, ref_record
        # name_res.span is None (genuine not-found), or unsupported-and-unparseable: fall through
        # to the existing Case C (deferred ref) / Case D (bare MissingFromPaper) below.

    # Case C: name not (validly) extracted but ref deferred & resolved -> pipeline DEFERRED.
    if deferred_pipeline_field is not None:
        return deferred_pipeline_field, ref_record

    # Case D: a gap. WHICH gap now lands on the inference arm instead of collapsing onto one
    # caller-side constant. MissingFromPaper carries no reason field (provenance.py:59-62), so a
    # reason-bearing gap must return the WRAPPED ProvenancedField the way the two deferral branches
    # above already do; the no-name gap keeps returning bare so _assemble's isinstance branch (and
    # every case-A paper's bytes) is untouched.
    missing = MissingFromPaper(
        searched_terms=name_result.searched_terms or ["base pipeline"],
        sections_searched=name_result.sections_searched or ["full_text"],
    )

    # Each reason is written INLINE at its own LeftMissing site, and the branches are spelled out
    # rather than funnelled through one construction. Two reasons for that, both about the AST guard
    # in tests/test_render.py:
    #   * a local bound to a FUNCTION RETURN is unresolvable, so the guard refuses it loudly (it did:
    #     "reason argument(s) this scan cannot resolve");
    #   * a local bound to a literal in each of three branches is WORSE — the scan's `consts` map is
    #     last-write-wins (test_render.py:669-671), so it would resolve one base, register only that
    #     one, and PASS while two producers went unenumerated. A silent false negative in the one
    #     guard that keeps raw reason tokens out of author-facing output.
    # Verbose beats either. ``name_res is None`` is the "guard never entered" test; PRECEDENCE is name
    # over ref, because the name is this field's own value.
    if name_res is not None and name_res.span is None:
        # Quote did not ground. Mirrors _process_field's form, carrying the resolver's own
        # failure_reason — which does NOT decide tool-vs-model, and the state says so by staying
        # MISSING_FROM_PAPER rather than claiming a determination (DELTA §4 ruling).
        return (
            ProvenancedField[PipelineRef](
                field_id=bp_id,
                extraction=missing,
                inference=LeftMissing(
                    reason=f"extraction_quote_unresolved:base_pipeline_name:{name_res.failure_reason}"
                ),
            ),
            None,
        )
    if name_res is not None:
        # Quote GROUNDED and does not state the value, and did not parse as an attribution. No
        # existing reason's sentence is true of this, which is why it is the one new base.
        return (
            ProvenancedField[PipelineRef](
                field_id=bp_id,
                extraction=missing,
                inference=LeftMissing(reason="base_pipeline_value_unsupported"),
            ),
            None,
        )
    if ref_deferral_unresolved:
        # A reported deferral whose sentence would not ground. The existing base's sentence is true
        # of this verbatim, so it reuses it.
        return (
            ProvenancedField[PipelineRef](
                field_id=bp_id,
                extraction=missing,
                inference=LeftMissing(reason="deferral_quote_unresolved:base_pipeline_ref"),
            ),
            None,
        )
    # Genuine no-name gap: bare, so _assemble stamps no_base_pipeline_named and every case-A paper's
    # bytes are untouched. The one case where that sentence is true.
    return missing, None


def _assemble(
    pf: dict[str, ProvenancedField],
    base_pipeline: ProvenancedField[PipelineRef] | MissingFromPaper,
    motion_method: ProvenancedField | None = None,
    coverage: dict[str, dict[str, ProvenancedField]] | None = None,
    software_mentions: list[ProvenancedField] | None = None,
    step_order: tuple[list[str], list[Any]] | None = None,
    step_order_parts: list[Any] | None = None,
) -> Preprocessing:
    """Wrap the extracted/missing fields into a schema-valid Preprocessing block.

    Fields the MVP does not target are present as MissingFromPaper so each step
    validates. ``base_pipeline`` comes from :func:`_build_base_pipeline`; a bare
    MissingFromPaper is wrapped here into the required ProvenancedField coupling.

    ``coverage`` (2026-10-28, DESIGN_coverage_expansion.md B6, the author's ruling R6): the two
    coverage calls' fields by kind and bare id. Every one of the thirteen kinds of the eleven
    uncovered D.3 rows is emitted whether or not the calls were made; a field the calls did not
    supply -- the per-acquisition path, which makes none of them, exactly as it makes no motion
    call -- is ``not_targeted_by_mvp``, ``performed`` included, never a source-absence reason.
    """
    # field_id MUST be the bare step attribute name (step invariant).
    untargeted = "not_targeted_by_mvp"
    cov = coverage or {}

    def _cov(kind: str, field_id: str, t: Any) -> ProvenancedField:
        supplied = cov.get(kind, {}).get(field_id)
        return supplied if supplied is not None else _missing_pf(field_id, t, untargeted)

    def _build(kind: str, cls: Any, **structural: Any) -> Any:
        fields = {spec.field_id: _cov(kind, spec.field_id, spec.t) for spec in SPECS_BY_KIND[kind]}
        # A field of the class the coverage calls do not ask (temporal_filtering's low_hz, high_hz,
        # scale, nominal_band_hz and method -- DESIGN_report_v2.md §1a) is untargeted.
        for name in cls.model_fields:
            if name not in fields and name not in cls.STRUCTURAL_FIELDS and name not in structural:
                fields[name] = _missing_pf(name, str, untargeted)
        return cls(**fields, **structural)

    brain_extraction = _build("brain_extraction", BrainExtraction)
    segmentation = _build("segmentation", Segmentation)
    # D4 (2026-11-26, B2): the method and the warp come from call S, as every coverage field
    # does (untargeted where the calls were not made); the target space and the resolution stay
    # with the shared call
    spatial = _build(
        "spatial_normalization",
        SpatialNormalization,
        target_space=pf["target_space"],
        resolution_mm=pf["resolution_mm"],
    )
    surface = SurfaceProjection(
        target_surface=pf["target_surface"],
        surface_registration=pf["surface_registration"],
        vol2surf_sampling=_missing_pf("vol2surf_sampling", str, untargeted),
        cifti=_missing_pf("cifti", str, untargeted),
    )
    # NuisanceRegression (COBIDAS-mandatory) was emitted as a decision point before any of its
    # fields was targeted; since 2026-10-28 call T supplies them (R4: the structured-noise tools and
    # the regressors land on their own row). Still placed after surface_projection, before
    # intensity_normalization (catalog order 8 -> 9c).
    nuisance_regression = _build("nuisance_regression", NuisanceRegression)
    intensity = IntensityNormalization(
        convention=pf["intensity_convention"],
        value=pf["intensity_value"],
        scope=_missing_pf("scope", str, untargeted),
    )
    temporal_standardization = TemporalStandardization(
        method=pf["temporal_standardization_method"],
    )
    if isinstance(base_pipeline, MissingFromPaper):
        base_pipeline_field: ProvenancedField[PipelineRef] = ProvenancedField[PipelineRef](
            field_id="base_pipeline",
            extraction=base_pipeline,
            inference=LeftMissing(reason="no_base_pipeline_named"),
        )
    else:
        base_pipeline_field = base_pipeline
    # motion_correction. ``method`` comes from its OWN call (ruling A); the other nine fields are
    # untargeted, exactly as every other partially-targeted step here. When no motion call was made
    # -- the per-acquisition path, which reuses the shared prompt and so cannot carry this field --
    # ``method`` is ``not_targeted_by_mvp`` too, NEVER ``not_stated_in_text``: the extractor did not
    # look, and a source-absence reason there would be a claim about the paper. Ruling A records
    # that omission as a cost of the separate call, not as an oversight.
    motion_correction = MotionCorrection(
        method=(
            motion_method
            if motion_method is not None
            else _missing_pf("method", SpecifiedTerm[MotionCorrectionMethod], untargeted)
        ),
        reference_scan=_missing_pf(
            "reference_scan", SpecifiedTerm[MotionReferenceScan], untargeted
        ),
        similarity_metric=_missing_pf(
            "similarity_metric", SpecifiedTerm[MotionSimilarityMetric], untargeted
        ),
        interpolation=_missing_pf("interpolation", SpecifiedTerm[MotionInterpolation], untargeted),
        transforms_combined=_missing_pf("transforms_combined", bool, untargeted),
        nonrigid=_missing_pf("nonrigid", bool, untargeted),
        transform_type=_missing_pf("transform_type", str, untargeted),
        fieldmap_unwarping=_missing_pf("fieldmap_unwarping", bool, untargeted),
        unwarping_method=_missing_pf("unwarping_method", str, untargeted),
        slice_to_volume=_missing_pf("slice_to_volume", bool, untargeted),
    )
    # The eighteen kinds, in catalog order with the eight that were emitted before 2026-10-28 kept
    # in their earlier relative order (DESIGN_coverage_expansion.md B6). temporal_filtering has no
    # D.3 row and stays unemitted.
    template_steps = [
        _build("nonsteadystate_removal", NonsteadystateRemoval),
        _build("slice_time_correction", SliceTimeCorrection),
        brain_extraction,
        segmentation,
        motion_correction,
        _build("distortion_correction", DistortionCorrection, intended_fieldmap=NotApplicable()),
        _build("coregistration", Coregistration),
        _build("intensity_correction", IntensityCorrection),
        spatial,
        surface,
        _build("ica_denoise", ICADenoise),
        _build("compcor", CompCor),
        nuisance_regression,
        # report v2 §1a (2026-10-29): beyond COBIDAS, between regression and censoring
        _build("temporal_filtering", TemporalFiltering),
        _build("despike", Despike),
        _build("scrub", Scrub),
        intensity,
        _build("spatial_smoothing", SpatialSmoothing),
        temporal_standardization,
    ]
    steps, order_source, order_spans = _apply_step_order(template_steps, step_order)
    parts = list(step_order_parts or []) or None
    if parts and order_source == "template":
        # 0.7.0 (DESIGN_applies_to.md §2): orders stated per part only; steps stay in template order
        order_source = "by_part"
    return Preprocessing(
        applies_to=[AcquisitionRef(suffix="bold", entities=AcquisitionEntities(task="rest"))],
        base_pipeline=base_pipeline_field,
        software_mentions=software_mentions,
        step_order_source=order_source,
        step_order_spans=order_spans,
        step_order_parts=parts,
        steps=steps,
    )


def _step_reported(step: Any) -> bool:
    """A step the record reports as done: an EXTRACTED or DEFERRED field other than a
    ``performed = False``."""
    for name in type(step).model_fields:
        if name in type(step).STRUCTURAL_FIELDS:
            continue
        pf = getattr(step, name)
        if pf is None:
            continue
        status = pf.extraction.status
        if status == "DEFERRED_TO_CITATION":
            return True
        if status == "EXTRACTED" and not (name == "performed" and pf.extraction.value is False):
            return True
        if status == "VARIED" and any(v.value is not False for v in pf.extraction.variants):
            return True  # 0.7.0: stated for some part of the data
    return False


def _apply_step_order(
    template_steps: list[Any], step_order: tuple[list[str], list[Any]] | None
) -> tuple[list[Any], Literal["paper", "partial", "template", "by_part"] | None, list[Any] | None]:
    """report v2 §1d (2026-10-29): the paper's stated order first, the rest in template order.

    ``None`` (no coverage calls were made -- the per-acquisition path, or a caller that predates
    report v2) keeps the template and records no source, so such a record renders as before."""
    if step_order is None:
        return template_steps, None, None
    kinds, spans = step_order
    if not kinds:
        return template_steps, "template", None
    by_kind = {s.kind: s for s in template_steps}
    ordered = [by_kind[k] for k in kinds if k in by_kind]
    rest = [s for s in template_steps if s.kind not in kinds]
    reported_unordered = [s for s in rest if _step_reported(s)]
    source: Literal["paper", "partial", "template", "by_part"] = (
        "partial" if reported_unordered else "paper"
    )
    return ordered + rest, source, list(spans)


# Fork C: per-acquisition scope prefix prepended to the v3 extraction prompt.
PER_ACQUISITION_EXTRACTION_PROMPT = (
    """\
You are extracting preprocessing parameters for ONE specific acquisition from
a paper that may describe multiple datasets or cohorts.

The acquisition you are extracting for is named: "{paper_name}".
This acquisition is introduced in the text near: "{characterizing_quote}".

Focus on preprocessing steps that apply to THIS acquisition. If the paper
describes preprocessing that applies to all datasets generally (e.g., "all
datasets were preprocessed with fMRIPrep"), you may still extract that for
this acquisition — shared values will be detected automatically.

If a preprocessing step is described only for a different acquisition (e.g.,
"the HCP data, but not ABCD, was projected to fsLR"), do NOT extract that
value for this acquisition — use status="missing" for that field. In this
call that holds over the rule below on datasets that are preprocessed
differently: return only what applies to THIS acquisition.

"""
    + EXTRACTION_PROMPT
)


# ---------------------------------------------------------------------------------------------
# motion_correction.method — its OWN call and its OWN prompt (ruling A, 2026-10-19).
#
# NOT a stanza in EXTRACTION_PROMPT. That constant is hash-pinned by tests/test_prompt_pin.py
# because a change to it re-vintages every field already validated under it; the v1->v2 change
# coerced 5 of 7 MNI terms at the shipped level. A separate call keeps each row's validation
# intact when the next row lands.
#
# Written FROM docs/ground-truth-protocol-motion_correction.md v1.5, not from any paper's text.
# Three papers -- liu_2005, tang_2025, wheaton_2004 -- are the only uncontaminated cells left in
# the motion corpus (prereg C11, C26) and were not read while writing this.
#
# FOUR CORRECTIONS, 2026-10-21, before this ever ran:
#   1. the no-bound-tool rule emitted a FIXED token ("other"). Run through the prereg's own frozen
#      heuristic (:97-111) that token returns **undecided** -- so every described_only cell would
#      land in the bucket whose count :107-108 uses to judge whether ruling (b) is adequate. The
#      probe would have measured this stanza's choice of word instead of the heuristic. It also
#      makes binder's pre-declared reading unobservable, since that reading turns on whether the
#      value is the algorithm description or the word "coregistered" -- and "coregistered" returns
#      operation_phrase. The value is now the paper's own words.
#   2. the subject gate stopped the whole extraction at the first anatomical/atlas/surface
#      alignment. Most methods sections describe realignment AND EPI-to-T1 coregistration (COBIDAS
#      gives them separate rows), so that produced false "missing" -- the class of error no honesty
#      check detects (DESIGN_methods_finder.md:23). The gate is now per passage.
#   3. STEP 0 said "say so in the quote", which contradicts the exact-copy requirement that makes a
#      quote resolvable at all.
#   4. STEP 3's example was derosa's own case, and derosa is one of the six probe papers. Naming it
#      in the stanza would have made its probe result circular.
#
# FIFTH AND SIXTH CORRECTIONS, 2026-10-21, also before any run:
#   5. STEP 4's deferral arm was unscoped -- it fired whenever the estimate was "attributed to" a
#      citation or an unnamed-internals package. That catches two probe papers whose COMMITTED label
#      is described_only, and neither "deferred" outcome is among the pre-declared readings: binder,
#      whose quote describes the procedure and cites Cox (1996b) FOR it, and derosa, where FSL is
#      named as the governing package (reading 1). CALL 7 draws the line the arm was missing --
#      "does the citation SUBSTITUTE for a description of that row, or SUPPORT one that is present?
#      Substitutes -> deferred. Supports -> not a deferral" -- and names binder as the support case:
#      "the Cox (1996b) reference supports a described algorithm -> described_only". CALL 7 also says
#      "a citation's scope does not extend to rows the paper describes itself". The arm now carries
#      that limit, with the NOT BOUND case routed to the paper's-own-words rule instead.
#   6. STEP 2 said "the surviving passage" while STEP 1 can keep several. Now "the kept passages".
#
# SEVENTH CORRECTION, 2026-10-22, AFTER the first run -- a prereg C11 iteration, not a pre-run fix:
#   7. STEP 3's "BOUND BUT ROUTED ELSEWHERE" was abstract, and on the 2026-10-21 run derosa returned
#      `ICA-AROMA` on 10 of 10 draws (prereg reading 2, "CALL 4 territory"). It now names the row
#      and the tools: COBIDAS D.3 p.57 lists CompCor, ICA-FIX and ICA-AROMA under "Artifact and
#      structured noise removal" (verified against the report), so they belong to that row, supply
#      nothing here, and the value is the paper's own phrase for the operation. STEP 4's first rule
#      gained "and not routed elsewhere" so the two rules cannot both fire.
#      This REVERSES correction 4's reasoning by choice: derosa's own tool is now named in the
#      stanza, so derosa's result under this stanza is FITTED, not independent. Recorded in the
#      pin's dated note and in prereg Amendment 4. A second iteration the author proposed (the
#      deferral line between poldrack and liu_2013) is HELD pending a ruling -- checked against
#      CALL 6, CALL 7 and CALL 2a, it conflicts with CALL 7's enumeration criterion and does not
#      separate the two anchors on the axis it names; the conflict is reported in Amendment 4,
#      not resolved here.
#
# VERSION 5, 2026-10-26 (late night): ONE general edit in STEP 4, from CALL 6 and CALL 11, naming no
# paper (prereg Amendment 9): each kept passage is read together with the sentence that introduces
# the procedure set it belongs to, and a citation or a pipeline in that introducing sentence -- named
# or unnamed ("were preprocessed as previously described12") -- governs the operation sentences that
# follow it until the text begins a new procedure set. STEP 3 and the four-detail rule still decide
# first. Written for the shape version 4 left unreached: an unnamed pipeline cited by a bare number in
# the introducing sentence, followed by an operation sentence STEP 1 keeps, which the model read
# alone. Run against version 4 the same day on all ten papers under Amendment 9's adoption rule; the
# adopted version freezes under C11. Pinned with a dated note; b0093774... retained.
#
# RESTORED TO VERSION 4 AND FROZEN, 2026-10-27, by prereg Amendment 12: Amendment 11's adoption rule,
# applied as written to the version-7 run (13 papers, K=10), did not adopt version 7 -- cole returned
# named_tool with its value on 0 of 10 and gordon on 7, and liu_2013, poldrack and cole each lost more
# than 2 draws against their version-6 counts. The constant below is version 4 VERBATIM (body equal to
# c5bfe6b's), sha256 b00937747b00f0f7dc46d6e68d54deca95d860e5b6c3b3e03542f07866f43837. Versions 6
# (8df070da...) and 7 (d353fb47...) stay on their runs' records. The processed-layer code built with
# them -- the matcher's ruling 5, the routing fallback, the derived level -- stays: it is not the
# stanza. NO FURTHER ITERATION before the corpus run.
#
# VERSION 7, 2026-10-27, by the author's ruling (prereg Amendment 11): version 6 with the attribution
# LEVEL removed from the model's output. Version 6 assigned state and value correctly on gordon and
# mueller and the level backwards on both, on all ten draws, and the level then chose the wrong quote;
# the level is derivable and is already on the labels (column R). The binding literal is named_tool
# / described_only again; STEP 3 keeps the package rule as version 6 wrote it minus any mention of a
# level; STEP 5's two named_tool bullets both set "named_tool". The level is derived in code on the
# processed layer (motion_guard.attribution_from_quote: step if the quoted sentence carries an
# operation phrase from the frozen heuristic's list, else package) and reported against column R,
# never scored. A routing fallback in code: a routed structured-noise tool whose quote names exactly
# one listed package yields that package as the processed value, attribution package, with its own
# diagnostic reason; replayed over every recorded draw before the run. Pinned with a dated note;
# b0093774... and 8df070da... retained. Readings and the adoption rule (adopted -> v7 freezes; not
# adopted -> b0093774... restored by amendment and freezes; either way the last iteration before the
# corpus run) are in Amendment 11, written before this edit.
#
# VERSION 6, 2026-10-26 (late night), by the author's ruling (protocol v1.8; prereg Amendment 10). A
# DEFINITIONAL CHANGE, NOT TUNING: the freeze below is lifted for it and re-applied to the adopted
# version. CALL 1 gains an attribution level -- named_tool is `step` (the v1.5 binding test) or
# `package` (exactly one package from a closed realignment-capable list named for the preprocessing
# or analysis as a whole, no step-level tool, the step asserted) -- and a stanza that cannot express
# the label vocabulary measures nothing. Two edits only, from the protocol's text: STEP 3 gains the
# package rule after NOT BOUND, with the list verbatim and the unlisted-package instruction; STEP 5
# gains the output rules for both named_tool levels (the package draw quotes the sentence that names
# the package, so the value-in-quote check holds on it). The response model's binding literal is
# now named_tool_step / named_tool_package / described_only; the validator is unchanged in shape.
# No other change from b0093774... Pinned with a dated note; b0093774... retained. Readings, the
# 13-paper probe set and the adoption rule are in Amendment 10, written before this edit.
#
# FROZEN, 2026-10-26 (late night), by Amendment 9's adoption rule applied as written: VERSION 5 WAS
# NOT ADOPTED. In the same-day A/B (ten papers, K=10 per arm, 200 draws, each arm's manifest gated on
# its own hash) poldrack_2015 returned `deferred` to ref 45 on 3 of 10 under version 5, below the
# pre-declared 6 of 10; the second clause (no other paper losing more than 2 matching draws against
# its same-day version-4 arm) was not breached -- liu_2013 went from 5 of 10 deferred under version 4
# today to 10 of 10, binder_1999 lost 2 draws to the binding validator (2 errors after reask) -- but
# the rule is a conjunction. The five version-5 lines were REMOVED from STEP 4 and the constant below
# is version 4 VERBATIM, sha256 b00937747b00f0f7dc46d6e68d54deca95d860e5b6c3b3e03542f07866f43837,
# the FROZEN STANZA under prereg C11. Version 5's hash fb5735fb... stays on its arm's records only.
# scripts/motion_probe.py now refuses to draw under any other hash; changing this constant requires
# a new prereg amendment naming the new hash there, in the same commit. poldrack's shape is recorded
# as unreached; liu_2013's movement under version 4 (7 of 10, then 5 of 10 on a second day) is a
# recorded cost of the frozen version, not a shape.
#
# VERSION 4, 2026-10-26 (night): three GENERAL edits from CALL 6 and CALL 11, none naming a paper
# (prereg Amendment 8), after the version-3 run reached `deferred` on one of its two deferral cases
# and the author's pass over the deferred rows found three citation shapes the stanza could not reach:
#   (a) citation forms -- author-year, a bare number the PDF layer attaches to a word, or a NAMED
#       PIPELINE, which is a deferral target with or without a reference beside it (target_kind
#       "pipeline");
#   (b) wholesale deferral (CALL 6) -- when STEP 1 keeps no passage and the text defers its
#       preprocessing as a whole, the output is "deferred" with that target, not "missing"; kept
#       passages take precedence;
#   (c) STEP 4's trigger: under a cited pipeline, a cited method, a cited paper, or a named pipeline.
# braun_2015, viduarre_2017 and vanderwal_2016 join the probe set and are FITTED from this version,
# beside derosa and poldrack; the clean three are untouched. Pinned with a dated note; ea7b0084...
# retained.
#
# VERSION 3, 2026-10-26 (later): written from protocol v1.7 (CALL 11, rule A) and option (c) of
# prereg Amendment 1 -- not from any paper's text. Two changes to the 56bc6305... stanza:
#   * a CITATION step (STEP 4) carrying CALL 11 as ordered steps: with no bound ESTIMATE tool, the
#     method is DEFERRED to a citation only when the text states none of the algorithm, the transform
#     type, the reference image or the cost function; stating any one makes it described in the
#     paper's own words, whatever it cites. The 56bc deferral arm had carried CALL 7's
#     substitute-or-support test, which left poldrack on row 1 on 20 of 20 draws against a
#     `deferred` label (Amendment 4 §3). The model has returned "deferred" on 0 of 180 draws; this
#     version is the first test of whether that state is reachable.
#   * option (c): the model states the CALL 1 binding itself in a new response-model field,
#     `motion_correction_binding`, set only when status is "extracted". The frozen heuristic
#     (scripts/motion_value_kind.py) keeps running as the independent control; the projection
#     carries both and counts disagreements. This supersedes Amendment 2 ruling 4 (Amendment 7).
# The structured-noise routing and the value-in-quote check stay in code (motion_guard.py); the
# stanza does not name those tools. Pinned in tests/test_prompt_pin.py with a dated note; 56bc6305...
# and 378a294f... retained there.
#
# REVERTED 2026-10-26, by the author's ruling, to the stanza as it stood before correction 7 (sha256
# 56bc6305d30cef011f382af74195d3352a6c584ef3abe317c30b807be9b1e21a, restored verbatim from the parent
# of the commit that made the correction). The same-day control of 2026-10-25
# (docs/findings/motion-probe-ab-stanza-vs-day.md, prereg Amendment 5) showed that correction 7 is
# what moved agtzidis to `SPM12` on 10 of 10 and binder to `AFNI` on 8 of 10 -- both values pulled
# from a sentence other than the one quoted -- while derosa, the paper it was written for, returned
# `ICA-AROMA` on all 20 draws across both versions. Restoring a measured version creates no new
# vintage. The routing of CompCor / ICA-FIX / ICA-AROMA moves to code
# (docs/design/DELTA_value_in_quote_motion.md, ruling 4); the comment block above is kept as the
# record of what was tried.
#
# ORDERED STEPS, not prose exclusions, because the protocol says so in as many words
# (protocol:526): "the axes are to be **emitted as discrete steps**, not offered as prose
# guidance." Its reason is docs/findings/temporal-firewall-fix.md, which found the model
# OVERRODE an explicit, near-identical prose exclusion and followed a mandatory subject-first
# decision instead. That finding bounds itself: it converted ONE derived-subject shape and left
# TWO untouched (:173-179), so it is evidence for the STRUCTURE, not proof it generalises.
# ---------------------------------------------------------------------------------------------
MOTION_METHOD_PROMPT = """\
You are extracting ONE field from an fMRI methods text: the method used for MOTION CORRECTION
(between-volume realignment of the functional time series).

Work through the steps IN ORDER. Do not start from a tool name. A tool name is never the entry
point.

## STEP 0 -- what is being labelled
The unit is the PREPROCESSING applied to an acquisition, not an analysis run on it. One
preprocessing feeding two analyses is one unit. If the text describes two separately preprocessed
pipelines, use the main one.

## STEP 1 -- SUBJECT (a gate, applied to EACH alignment passage separately)
Most methods sections describe several alignments. Find every passage describing an alignment, and
ask of EACH ONE: what is aligned to what?
- Functional-to-functional: EPI to EPI, or EPI to a within-run or within-session reference volume
  or mean image -> KEEP this passage and carry it to step 2.
- EPI to an anatomical image, EPI to an atlas or template, or surface registration -> SET THIS
  PASSAGE ASIDE. It belongs to a different field. Do NOT stop; keep reading.
Then:
- If at least one passage was kept, continue to step 2 using only the kept passages.
- Only if NO passage was kept -- the text describes no functional-to-functional alignment at all --
  look for a WHOLESALE deferral: the text defers its preprocessing as a whole to a citation or to a
  named pipeline ("preprocessed as described in ...", "the <pipeline> minimally preprocessed data").
  If it does, output status "deferred" with that target (step 5). If it does not, output status
  "missing". Kept passages take precedence: this rule applies ONLY when none is kept.
- If the text states the step was NOT performed, output status "missing".

## STEP 2 -- ROLE (for every tool named in the kept passages, assign exactly one)
- ESTIMATE: computes the rigid-body transform between functional volumes. ONLY this role can
  supply the value.
- APPLY: resamples data using a transform estimated elsewhere. Supplies NOTHING here, EVEN WHEN
  the phrase "head motion correction" appears in the same sentence.
- CONSUME: takes already-estimated motion parameters as input to something else -- nuisance
  regressors, censoring, exclusion criteria, or a summary statistic such as FD or RMS
  displacement. Supplies nothing here.
- HOST: a language or environment the estimator runs in, such as MATLAB or Python. Never the
  value.

## STEP 3 -- BINDING (apply to the tool you placed in ESTIMATE)
Does the text attribute that tool to THIS step, or only to the enclosing set of procedures?
- BOUND: the step is described in the paper's own voice and the named package governs it. The
  tool supplies the value.
- NOT BOUND: a package named as governing a procedure set supplies nothing. It is NOT enough that
  the package is named, named with a version, or named in the same sentence as the step.
- BOUND BUT ROUTED ELSEWHERE: if the only tool bound to this step performs an operation that
  belongs to a different field, then the assertion that motion correction was performed still
  stands, but no tool name survives.

## STEP 4 -- CITATION (only when step 3 found NO bound tool in ESTIMATE)
If a tool is BOUND in ESTIMATE, skip this step: the tool is the method.
Otherwise decide between "deferred" and the paper's own words by what the text itself states
about HOW the motion was estimated. Exactly four details count:
  (a) the algorithm, (b) the transform type (for example rigid body), (c) the reference image the
  volumes are aligned to, (d) the cost function.
A citation may appear as author-year, as a bare number attached to a word in the text layer (the
PDF text can run them together: "as described previously12"), or as a NAMED PIPELINE -- a
processing stream the text says performed its preprocessing, whose internal tool for this step it
never names. A named pipeline is a deferral target with or without a reference beside it.
- The operation is named under a cited pipeline, a cited method, a cited paper, or a named
  pipeline, and the text states NONE of the four details -> the method is DEFERRED to that target.
- The text states ANY of the four details -> the method is DESCRIBED in the paper's own words,
  whatever it cites. A citation beside a stated detail supports the description; it does not
  replace it.
- The text cites nothing for the operation and names no pipeline for it -> the method is
  DESCRIBED in the paper's own words, on the paper's own assertion.
A software PACKAGE named as governing the analysis (a toolbox) is neither a statement of how the
motion was estimated nor a citation; it is not a pipeline. Listing the step among others under a
citation is a description ONLY when the listing carries one of the four details.

## STEP 5 -- OUTPUT
- Exactly one tool in ESTIMATE and BOUND, and not routed elsewhere -> status "extracted"; value =
  that tool; verbatim_quote = the ESTIMATE mention SPECIFICALLY (never a CONSUME mention of the
  same tool); motion_correction_binding = "named_tool".
- The subject gate passed and the method is DESCRIBED (step 4), with no bound tool in ESTIMATE ->
  status "extracted"; value = THE PAPER'S OWN WORDS for the operation, copied from the text (for
  example the phrase it uses to name what was done); verbatim_quote = the sentence containing
  those words; motion_correction_binding = "described_only". Do NOT substitute a word of your
  own, and do NOT invent a category. Tools named elsewhere in the kept passages do NOT license a
  value.
- The method is DEFERRED (step 4, or step 1's wholesale case) -> status "deferred"; ref_string =
  the pipeline name if the text gives one, else the citation as written (author-year, or the bare
  number as it appears); deferral_sentence = the sentence that names the operation under the
  citation, or the wholesale-deferral sentence; target_kind = "pipeline" when the target is a
  named pipeline, else "paper"; leave motion_correction_binding unset.
- Nothing about between-volume alignment, or the step is stated as not performed -> status
  "missing"; leave motion_correction_binding unset.

motion_correction_binding is set ONLY when status is "extracted", and then it is ALWAYS set:
"named_tool" when step 3 found a bound tool, "described_only" otherwise.

verbatim_quote and deferral_sentence must be copied EXACTLY from the text below, character for
character, or the field is discarded.

Text:
\"\"\"
{text}
\"\"\"
"""


class MotionMethodExtraction(BaseModel):
    """LLM output schema for the one-field motion call.

    Separate from :class:`PreprocessingExtraction` so that adding this row could not alter the
    hash-pinned shared prompt or the response model every other field is extracted under. The
    precedent is ``acquisition_discovery._LLMAcquisitionList``: a private one-purpose schema with
    its own prompt constant and the same create() settings.

    ``motion_correction_binding`` — option (c) of prereg Amendment 1, adopted 2026-10-26 (Amendment
    7): the model states the CALL 1 binding itself. Set ONLY when ``status == "extracted"``, and then
    always: ``"named_tool"`` when a tool is bound to the step or STEP 3's package attribution holds
    (protocol v1.8: exactly one listed package named for the preprocessing as a whole, no step-level
    tool, the step asserted), ``"described_only"`` when the value is the paper's own words. Deferred
    and missing keep the existing status path and leave it unset. Version 6 (2026-10-26) asked the
    model for the attribution LEVEL too (``named_tool_step`` / ``named_tool_package``); version 7
    (Amendment 11, 2026-10-27) removed it from the output -- the model assigned it backwards on both
    papers where it turns on one sentence -- and derives it in code on the processed layer
    (``motion_guard.attribution_from_quote``). The projection still folds a stored ``named_tool_*``
    binding to ``named_tool`` for the version-6 records.
    The frozen heuristic (``scripts/motion_value_kind.py``) still classifies the value independently;
    the probe's projection carries both and counts the disagreements. Enforced by a validator, so a
    missing or stray binding is a reask the probe counts, not a silent default.
    """

    motion_correction_method: FieldExtractionResult
    motion_correction_binding: Literal["named_tool", "described_only"] | None = None

    @model_validator(mode="after")
    def enforce_binding_constraints(self) -> MotionMethodExtraction:
        status = self.motion_correction_method.status
        if status == "extracted" and self.motion_correction_binding is None:
            raise ValueError(
                "status='extracted' requires motion_correction_binding: 'named_tool' when a tool is "
                "BOUND to this step or STEP 3's package attribution holds, 'described_only' when the "
                "value is the paper's own words."
            )
        if status != "extracted" and self.motion_correction_binding is not None:
            raise ValueError(
                "motion_correction_binding is set only when status='extracted'; leave it unset for "
                "'deferred' and 'missing'."
            )
        return self


#: The ``_FIELD_SPECS`` row for the motion call, kept beside it rather than in that list: the
#: list drives the SHARED call's loop, and an entry there would make the shared response model
#: require a field it does not have.
_MOTION_FIELD_SPEC: tuple[str, str, str, Any, Any] = (
    "motion_correction_method",
    "method",
    "motion_correction.method",
    MotionCorrectionMethod,
    SpecifiedTerm[MotionCorrectionMethod],
)


def extract_motion_method(
    parsed_paper: ParsedPaper,
    model: str,
    *,
    client: Any | None = None,
    raw_out: list[MotionMethodExtraction] | None = None,
) -> tuple[ProvenancedField, ExtractionDiagnostic | None, DeferralRecord | None]:
    """One extra ``create()`` per paper, on the SAME slice as the main call.

    Same ParsedPaper, same model, same temperature and max_retries, and the same
    ``_process_field`` span-resolution path -- so its gap reasons are the standard ones
    (``extraction_quote_missing``, ``extraction_quote_unresolved:*``, ``deferral_quote_unresolved:*``,
    ``not_stated_in_text``) that the conditional-row rule already handles, rather than a private
    vocabulary this call would have to teach every downstream reader.

    Cost, recorded honestly: one additional model call per paper on the single-acquisition path,
    and it doubles the reask surface because ``max_retries`` applies per call.

    **This call's latency is UNMEASURED.** An earlier version of this docstring gave it "the
    measured mean of 11.87 s per paper" — that figure is `DESIGN_kdraw_stability.md` §3g's, and it
    measures the SHARED call: a 13,480-character prompt returning seven fields, timed from
    per-paper JSON mtimes. This prompt is 3,887 characters and returns one field, so borrowing that
    number would assert a measurement nobody has taken, and would almost certainly overstate it.
    What is known is the call COUNT, which doubles; the wall-clock cost is not known until a run
    reports it. `scripts/motion_probe.py` logs per-draw wall time for exactly that reason, so the
    first probe run measures this instead of inheriting it.
    """
    client = client or build_client()
    extraction: MotionMethodExtraction = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": MOTION_METHOD_PROMPT.format(text=parsed_paper.text)}],
        response_model=MotionMethodExtraction,
        temperature=0.0,
        max_retries=2,
    )
    # ``raw_out``: pass a list to capture the model's OWN response (the FieldExtractionResult and
    # the binding it states) before
    # _process_field turns it into a SpecifiedTerm. Same idiom as extract_preprocessing's
    # ``resolutions`` — diagnostic capture only, and the default None is a no-op that changes
    # nothing. The reachability probe needs it because the pre-registration asks for the processed
    # layer (verbatim/resolved/resolution/span, :8) while Amendment 1 states the LLM schema is
    # FieldExtractionResult (:45-46), and how its ``verbatim=None`` trigger maps between the two is
    # NOT yet ruled. Recording both layers means the run survives either ruling without a re-run.
    if raw_out is not None:
        # the WHOLE response, since 2026-10-26: the binding the model states travels with the
        # FieldExtractionResult it qualifies (the probe records both; Amendment 7).
        raw_out.append(extraction)
    _attr, field_id, dotted, literal_type, t = _MOTION_FIELD_SPEC
    raw = extraction.motion_correction_method
    pf, diag, deferral = _process_field(
        field_id,
        dotted,
        raw,
        literal_type,
        t,
        parsed_paper.text,
        None,
        # Opt OUT of the bare-id synonym lookup: "method" is shared with
        # temporal_standardization.method, and a synonym written for that field must never resolve
        # a motion value. Asserted in tests/test_motion_method.py.
        use_synonym_table=False,
    )
    # The value-in-quote post-check, DELTA_value_in_quote_motion.md §4 (rulings 1-4, 2026-10-26).
    # Runs on the PROCESSED layer only -- after the quote has resolved, never as a reask -- and
    # compares the model's own value with its own quote. The 2026-10-22 and 2026-10-25 runs
    # produced 30 resolved draws whose tool name came from a sentence other than the one quoted;
    # _process_field cannot see that, because resolving the quote proves the QUOTE is real, not that
    # the VALUE is in it (:571-573 records why the step-field path was built without this check).
    # Two inline returns rather than one reason variable, so tests/test_render.py's reason scan can
    # read both bases (a local bound to a function return is refused there).
    if isinstance(pf.extraction, Extracted):
        verdict = motion_post_check(raw.value, raw.verbatim_quote)
        if verdict == "motion_value_unsupported_by_quote":
            return (
                _missing_pf(field_id, t, "motion_value_unsupported_by_quote"),
                ExtractionDiagnostic(dotted, verdict, raw.value, raw.verbatim_quote),
                deferral,
            )
        if verdict is not None:
            tool = verdict.split(":", 1)[1]
            # The routing fallback (prereg Amendment 11, 2026-10-27; DELTA §4 ruling 6): the routed
            # tool's own quote names exactly one listed package -> the PROCESSED value is that
            # package, attribution "package", the field stays EXTRACTED on the same span, and the
            # diagnostic carries its own reason. The raw layer is untouched.
            package = listed_package_in_quote(raw.verbatim_quote)
            if package is not None:
                return (
                    _extracted_pf(
                        field_id,
                        t,
                        SpecifiedTerm(verbatim=package, resolved=None, resolution="unrecognized"),
                        list(pf.extraction.spans),
                        pf.extraction.span_recovered,
                    ),
                    ExtractionDiagnostic(
                        dotted,
                        f"{MOTION_VALUE_ROUTED_FALLBACK}:{tool}->{package}",
                        raw.value,
                        raw.verbatim_quote,
                    ),
                    deferral,
                )
            return (
                _missing_pf(field_id, t, f"motion_value_routed_structured_noise:{tool}"),
                ExtractionDiagnostic(dotted, verdict, raw.value, raw.verbatim_quote),
                deferral,
            )
    return pf, diag, deferral


def _extract_from_prompt(
    parsed_paper: ParsedPaper,
    model: str,
    prompt_text: str,
    client: Any | None,
    resolutions: list[ResolutionRecord] | None = None,
    motion_method: ProvenancedField | None = None,
    coverage: dict[str, dict[str, ProvenancedField]] | None = None,
    software_mentions: list[ProvenancedField] | None = None,
    step_order: tuple[list[str], list[Any]] | None = None,
    step_order_parts: list[Any] | None = None,
) -> tuple[Preprocessing, list[ExtractionDiagnostic], list[DeferralRecord]]:
    """Run one LLM extraction call + the shared post-processing pipeline.

    ``resolutions`` (optional): if a list is passed, one :class:`ResolutionRecord`
    per SUCCESSFULLY-extracted targeted field is appended, capturing the raw LLM
    value alongside the resolved value/alias. Default ``None`` collects nothing,
    preserving the 3-tuple return and all existing callers' behavior."""
    client = client or build_client()
    extraction: PreprocessingExtraction = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt_text}],
        response_model=PreprocessingExtraction,
        temperature=0.0,
        max_retries=2,
    )

    # intensity_convention is disambiguated by the sibling intensity_value number
    # (e.g. "mode" + 1000 -> global_mode_1000; "mode" + 10000 -> no match).
    intensity_value_ctx = _coerce_float(extraction.intensity_value.value)

    pf: dict[str, ProvenancedField] = {}
    diagnostics: list[ExtractionDiagnostic] = []
    deferrals: list[DeferralRecord] = []
    for attr, field_id, dotted, literal_type, t in _FIELD_SPECS:
        value_context = intensity_value_ctx if field_id == "convention" else None
        fe = getattr(extraction, attr)
        field_pf, diag, deferral = _process_field(
            field_id,
            dotted,
            fe,
            literal_type,
            t,
            parsed_paper.text,
            value_context,
        )
        # 2026-11-02, the author's queued fix: an operation word is not a convention value. A
        # convention that only names the operation ("normalization") is coerced to unverifiable --
        # the paper states the operation, so the row must not read "not reported".
        if isinstance(field_pf.extraction, Varied) and any(
            isinstance(v.value, SpecifiedTerm)
            and is_operation_word_only(dotted, v.value.verbatim or "")
            for v in field_pf.extraction.variants
        ):
            # the same rule per variant: an operation-word variant is not a convention value
            field_pf = _missing_pf(field_id, t, "operation_word_not_value")
            diag = ExtractionDiagnostic(dotted, "operation_word_not_value", None, None)
        if (
            isinstance(field_pf.extraction, Extracted)
            and isinstance(field_pf.extraction.value, SpecifiedTerm)
            and is_operation_word_only(dotted, field_pf.extraction.value.verbatim or "")
        ):
            field_pf = _missing_pf(field_id, t, "operation_word_not_value")
            diag = ExtractionDiagnostic(
                dotted, "operation_word_not_value", fe.value, fe.verbatim_quote
            )
        pf[attr] = field_pf
        if diag is not None:
            diagnostics.append(diag)
        if deferral is not None:
            deferrals.append(deferral)
        # Capture the raw LLM value on SUCCESS. A success is exactly when
        # _process_field returned an Extracted arm (the only path that does); every
        # failure returns MissingFromPaper + a diagnostic, deferrals return
        # DeferredToCitation. Since D4 (2026-11-26) an Extracted arm may come with a
        # diagnostic too: the note of a model's member that was not taken. The isinstance
        # check both signals success and narrows the extraction union so .value is well-typed.
        if resolutions is not None and isinstance(field_pf.extraction, Extracted):
            matched_alias = None
            if literal_type is not None:
                if SYNONYMS_BY_FIELD.get(field_id) is not None:
                    matched_alias = _resolve_shared_term(
                        field_id, dotted, str(fe.value), value_context
                    ).matched_alias
            _resolved_val = field_pf.extraction.value
            resolutions.append(
                ResolutionRecord(
                    field=dotted,
                    raw_value=fe.value,
                    # 0.5.0: the retyped fields carry a SpecifiedTerm; record the resolved member
                    # (None when unresolved) so the record keeps its raw->resolved semantics.
                    resolved_value=(
                        _resolved_val.resolved
                        if isinstance(_resolved_val, SpecifiedTerm)
                        else _resolved_val
                    ),
                    matched_alias=matched_alias,
                )
            )

    # Layer 1: base preprocessing pipeline (name + optional citation/deferral).
    base_pipeline, bp_deferral = _build_base_pipeline(
        extraction.base_pipeline_name,
        extraction.base_pipeline_ref,
        parsed_paper.text,
        version_result=extraction.base_pipeline_version,
    )
    if bp_deferral is not None:
        deferrals.append(bp_deferral)

    return (
        _assemble(
            pf,
            base_pipeline,
            motion_method,
            coverage,
            software_mentions,
            step_order,
            step_order_parts,
        ),
        diagnostics,
        deferrals,
    )


def extract_preprocessing(
    parsed_paper: ParsedPaper,
    model: str,
    *,
    client: Any | None = None,
    resolutions: list[ResolutionRecord] | None = None,
    coverage_out: list[Any] | None = None,
) -> tuple[Preprocessing, list[ExtractionDiagnostic], list[DeferralRecord]]:
    """Single-pass extraction -> (Preprocessing, diagnostics, deferral records).

    ``coverage_out`` (item 5, 2026-10-28): pass a list to receive the ``CoverageExtraction`` the
    two coverage calls produced (their diagnostics and raw answers). Same idiom as
    ``motion_inference_out``; default None is a no-op.

    ``resolutions`` (optional): pass a list to collect per-field
    :class:`ResolutionRecord`s for successfully-extracted targeted fields (raw LLM
    value + resolved value/alias). Diagnostic capture only; default ``None`` is a
    no-op that preserves existing behavior and the 3-tuple return."""
    # Ruling A: motion_correction.method is its OWN call, on the SAME ParsedPaper and slice.
    # Reached only here, on the single-acquisition path. The per-acquisition path below reuses the
    # shared prompt and so gets no motion call -- a cost ruling A records, and the reason _assemble
    # leaves ``method`` untargeted rather than not-stated when this is None.
    #
    # One client for both calls, so a caller's stub serves both and a real run opens one connection:
    # the same shape extract_multi_acquisition uses for its discovery + per-acquisition calls.
    client = client or build_client()
    motion_method, motion_diag, motion_deferral = extract_motion_method(
        parsed_paper, model, client=client
    )
    # The two coverage calls (2026-10-28, DESIGN_coverage_expansion.md B1/B8, the author's rulings
    # R1 and R8): temporal/volume, then spatial, on the SAME slice, the same client, the same
    # sampling settings. Four calls per paper on this path; none of the three extra ones on the
    # per-acquisition path. Imported here because coverage_extractor imports this module.
    from extractor_mvp.coverage_extractor import extract_coverage

    coverage = extract_coverage(parsed_paper, model, client=client)
    if coverage_out is not None:
        coverage_out.append(coverage)
    prep, diagnostics, deferrals = _extract_from_prompt(
        parsed_paper,
        model,
        EXTRACTION_PROMPT.format(text=parsed_paper.text),
        client,
        resolutions,
        motion_method,
        coverage.fields,
        coverage.software,
        (coverage.step_order, coverage.step_order_spans),
        coverage.step_order_parts,
    )
    if motion_diag is not None:
        diagnostics.append(motion_diag)
    if motion_deferral is not None:
        deferrals.append(motion_deferral)
    diagnostics.extend(coverage.diagnostics)
    deferrals.extend(coverage.deferrals)
    return prep, diagnostics, deferrals


def extract_preprocessing_for_acquisition(
    parsed_paper: ParsedPaper,
    paper_name: str,
    characterizing_quote: str,
    model: str,
    *,
    client: Any | None = None,
) -> tuple[Preprocessing, list[ExtractionDiagnostic], list[DeferralRecord]]:
    """Pass 2 (Fork C): extract preprocessing scoped to one named acquisition."""
    prompt = PER_ACQUISITION_EXTRACTION_PROMPT.format(
        paper_name=paper_name,
        characterizing_quote=characterizing_quote,
        text=parsed_paper.text,
    )
    return _extract_from_prompt(parsed_paper, model, prompt, client)


def _apply_resolved_citations(
    preprocessing: Preprocessing, resolved: dict[str, InferredDefault]
) -> Preprocessing:
    """Return a NEW Preprocessing with resolved fields' inference arm upgraded.

    For each field whose dotted path is in ``resolved`` and whose extraction arm is
    NOT EXTRACTED — ``DEFERRED_TO_CITATION`` (per-field path) or ``MISSING_FROM_PAPER``
    (base-pipeline expansion) — rebuild the ProvenancedField: the extraction arm is
    kept UNCHANGED and only the inference arm upgrades (LeftMissing -> InferredDefault).
    EXTRACTED fields are never touched (couple_stages forbids EXTRACTED + INFERRED_DEFAULT).
    Rebuilding via the model constructor re-runs the coupling validator. Never mutates in place.
    """
    if not resolved:
        return preprocessing
    new_steps = []
    for step in preprocessing.steps:
        updates: dict[str, Any] = {}
        structural = getattr(type(step), "STRUCTURAL_FIELDS", frozenset({"kind"}))
        for fname in type(step).model_fields:
            if fname in structural:
                continue  # ``kind`` and the structural pointers (distortion's intended_fieldmap)
            pf = getattr(step, fname)
            if pf is None:
                continue  # schema 0.5.2: an optional field absent from an older document
            inferred = resolved.get(f"{step.kind}.{pf.field_id}")
            meta = getattr(type(step), "ARM_REGISTRY", {}).get(fname)
            if meta is not None and getattr(meta, "inference_requires_kb_source", False):
                # the author's ruling 1 (2026-11-05): this field takes an inferred value only from a
                # sourced KB entry, never from a resolved citation; it stays LEFT_MISSING here
                continue
            if inferred is not None and pf.extraction.status not in STATED_STATUSES:
                updates[fname] = type(pf)(
                    field_id=pf.field_id,
                    extraction=pf.extraction,  # unchanged
                    inference=inferred,  # LeftMissing -> InferredDefault
                )
        new_steps.append(step.model_copy(update=updates) if updates else step)
    updated: Preprocessing = preprocessing.model_copy(update={"steps": new_steps})
    return updated


# The six targeted Layer-2 step fields (bare field_id). Filler fields are always
# LEFT_MISSING ("not_targeted_by_mvp"), so the routing gate must look only at these.
_LAYER2_FIELD_IDS: frozenset[str] = frozenset(
    {
        "target_space",
        "resolution_mm",
        "surface_registration",
        "target_surface",
        "convention",
        "value",
    }
)


def _any_step_fields_left_missing(preprocessing: Preprocessing) -> bool:
    """True if any of the six targeted Layer-2 fields still have LEFT_MISSING inference."""
    for step in preprocessing.steps:
        structural = getattr(type(step), "STRUCTURAL_FIELDS", frozenset({"kind"}))
        for fname in type(step).model_fields:
            if fname in structural:
                continue  # ``kind`` and the structural pointers (distortion's intended_fieldmap)
            pf = getattr(step, fname)
            if pf is None:
                continue  # schema 0.5.2: an optional field absent from an older document
            if pf.field_id in _LAYER2_FIELD_IDS and pf.inference.status == "LEFT_MISSING":
                return True
    return False


def _base_pipeline_extracted(bp: ProvenancedField | NotApplicable) -> bool:
    """True iff ``base_pipeline`` is a paper-named (EXTRACTED) pipeline (not from-scratch)."""
    return not isinstance(bp, NotApplicable) and bp.extraction.status == "EXTRACTED"


def _resolve_deferrals(
    preprocessing: Preprocessing,
    deferral_records: list[DeferralRecord],
    *,
    paper_date: date | None,
    citation_resolver: CitationResolver | None,
    motion_inference_out: list[Any] | None = None,
) -> Preprocessing:
    """Apply one-hop deferral resolution to a single Preprocessing.

    (2) Per-field deferrals -> citation resolver (PriorPublicationBasis).
    (3) Base-pipeline deferral -> KB path (recognized pipelines at VersionDefaultBasis
        when ``paper_date`` is known) then the citation fallback for the step fields the
        KB leaves open. Shared by :func:`extract` and the multi-acquisition runner.
    """
    # Version inference for an EXTRACTED base pipeline: the name is available so
    # resolve_version can fire. Fills ONLY the version field (date_inferred_version /
    # version_default); fill_dependent_defaults is deliberately NOT called here — param fill
    # on a merely inferred version would overwrite value_not_in_literal fields (e.g.
    # target_space) with a KB default (false precision). The version-certainty gate stays.
    # Mutually exclusive with the base-pipeline *deferral* branch below (extraction status).
    if paper_date is not None and _base_pipeline_extracted(preprocessing.base_pipeline):
        from fmri_repro.kb_client.base_pipeline import infer_base_pipeline_version

        preprocessing = infer_base_pipeline_version(preprocessing, paper_date)

    # Fork E (DESIGN_citation_hop.md, ratified 2026-11-03): a deferral to a PAPER goes to the
    # citation hop (citation_hop.py), which keeps its values beside the record; the one-hop resolver
    # below keeps the other targets only. "supplement" is a paper target (extractor.py:826).
    _hop_kinds = ("paper", "supplement")
    per_field = [
        d
        for d in deferral_records
        if d.field != "base_pipeline" and d.target_kind not in _hop_kinds
    ]
    if citation_resolver is not None and per_field:
        preprocessing = _apply_resolved_citations(
            preprocessing, citation_resolver.resolve_all(per_field)
        )

    base_pipeline = [d for d in deferral_records if d.field == "base_pipeline"]
    if base_pipeline:
        if paper_date is not None:
            # Configurator helpers; imported lazily so the KB stays an optional dep.
            from fmri_repro.kb_client.base_pipeline import (
                fill_dependent_defaults,
                infer_base_pipeline_version,
            )

            preprocessing = infer_base_pipeline_version(preprocessing, paper_date)
            # F1a (2026-10-29): temporal filtering is emitted now; its band takes no KB default
            # until the KB build (R7), so a stated gap is never filled beside "not reported".
            preprocessing = fill_dependent_defaults(
                preprocessing,
                paper_date,
                skip=frozenset({("temporal_filtering", "effective_band_hz")}),
            )

        to_resolver = [d for d in base_pipeline if d.target_kind not in _hop_kinds]
        if (
            citation_resolver is not None
            and to_resolver
            and _any_step_fields_left_missing(preprocessing)
        ):
            resolved = citation_resolver.resolve_base_pipeline_deferral(to_resolver, preprocessing)
            if resolved:
                preprocessing = _apply_resolved_citations(preprocessing, resolved)

    # Fix 3 (2026-11-05, DESIGN_kb_deferred_defaults.md): a field the paper defers to its base
    # pipeline gets the KB's default for that pipeline at that version on its inference arm
    # (version_default on a certain version; the motion arm's stability rule on a date-inferred
    # one). Never the extraction arm; never a field another route already filled.
    to_pipeline = [
        (d.field, d.ref_string)
        for d in deferral_records
        if d.target_kind == "pipeline" and d.field != "base_pipeline"
    ]
    if to_pipeline:
        from fmri_repro.kb_client.base_pipeline import fill_deferred_defaults

        preprocessing, _filled = fill_deferred_defaults(preprocessing, to_pipeline)

    # The motion method's inference arm (docs/design/DESIGN_motion_inference_arm.md, the author's
    # rulings of 2026-10-28), after the base pipeline's version is settled: a recognized pipeline's
    # documented realignment program or a package the paper names for its preprocessing as a whole.
    # Fills deferred-to-pipeline and missing on the arm proper; a described_only phrase gets the
    # same inference as a diagnostic on the processed layer (F1), returned through the sink so the
    # batch can store and render it. Never touches the extraction arm; no model call.
    # 2026-11-09 (the author's item 1): the lookup-based motion inference no longer runs here. The
    # resolution call (resolution_call.py), made by full_report.run_paper after the software scan,
    # replaces it; ``motion_inference_out`` stays in the signature and is left empty, and records
    # written before the change keep rendering their stored motion_inference.
    del motion_inference_out

    return preprocessing


def extract(
    parsed_paper: ParsedPaper,
    model: str,
    *,
    client: Any | None = None,
    citation_resolver: CitationResolver | None = None,
    paper_date: date | None = None,
    resolutions: list[ResolutionRecord] | None = None,
    motion_inference_out: list[Any] | None = None,
    coverage_out: list[Any] | None = None,
    verifier_out: list[Any] | None = None,
    verifier_text: str | None = None,
) -> tuple[Preprocessing, list[ExtractionDiagnostic], list[DeferralRecord]]:
    """Single-pass extraction with one-hop deferral resolution.

    ``verifier_out`` (report v2 §3, 2026-10-29): pass a list to run the checking pass on the
    finished draft (one more call) and receive its record; the default None makes no call.
    ``verifier_text`` (2026-11-05, fix 1a): the text the checking pass reads instead of the methods
    slice -- the caller passes the full paper when the slice is suspicious.

    ``resolutions`` (optional): forwarded to :func:`extract_preprocessing` to collect
    per-field :class:`ResolutionRecord`s (raw LLM value + resolved value/alias) for
    successfully-extracted targeted fields. Deferral resolution never touches EXTRACTED
    arms, so the captured records reflect the final shipped values. Default ``None`` is
    a no-op, preserving the 3-tuple return.

    Pipeline:
      1. Pass 2 (:func:`extract_preprocessing`).
      2. Per-field deferrals (a step field defers to a citation) -> resolve one hop
         via the citation resolver (PriorPublicationBasis).
      3. Base-pipeline deferrals -> KB path first (recognized pipelines at
         VersionDefaultBasis, 0.95, via the Configurator helpers) when ``paper_date``
         is known; then the citation fallback (PriorPublicationBasis, 0.60) for any
         step fields the KB left open.
    The extraction arms and the returned ``deferral_records`` are unchanged.
    """
    preprocessing, diagnostics, deferral_records = extract_preprocessing(
        parsed_paper, model, client=client, resolutions=resolutions, coverage_out=coverage_out
    )
    preprocessing = _resolve_deferrals(
        preprocessing,
        deferral_records,
        paper_date=paper_date,
        citation_resolver=citation_resolver,
        motion_inference_out=motion_inference_out,
    )
    if verifier_out is not None:
        from extractor_mvp.verifier import run_verifier

        checked = run_verifier(
            parsed_paper,
            preprocessing,
            model,
            client=client,
            text=verifier_text,
            # D4 (C7): a value whose member the member check did not take is kept in the
            # paper's words and flagged for the checking pass
            notes=member_notes(diagnostics),
        )
        # pre-rerun item 2 (2026-11-11): a MISSED or WRONG verdict with a value and a sentence that
        # passes the extraction's own checks fills a field left without a value (checker_supplied)
        from extractor_mvp.checker_promotion import promote

        checked["supplied"] = promote(preprocessing, checked, parsed_paper.text, diagnostics)
        verifier_out.append(checked)
    return preprocessing, diagnostics, deferral_records

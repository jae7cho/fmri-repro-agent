"""The field table of the two coverage calls, and the alias tables their support check reads.

``docs/design/DESIGN_coverage_expansion.md`` B1/B3 — the author's rulings R1 and R3 of 2026-10-28.
One row per response field of ``TemporalVolumeExtraction`` (call T) and ``SpatialExtraction``
(call S): the kind and bare field id it lands on, the value kind that picks the coercion and the
support check, the Literal behind a term field, the ``ProvenancedField`` generic, and the alias
table (synonym resolution AND quote support read the same table, keyed by the DOTTED id -- never
the bare id, which ``method`` shares across eleven kinds).

Pure: no model, no KB, no text. ``quote_support`` imports the tables from here; this module imports
nothing from the extractor.
"""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import json
import re
from typing import Any, Literal

from fmri_repro.spec.preprocessing import (
    BrainExtractionMethod,
    CompCorVariant,
    CoregistrationCostFunction,
    CoregistrationInterpolation,
    CoregistrationMethod,
    CoregistrationTransform,
    DespikeMethod,
    Detrend,
    DistortionSource,
    DistortionTool,
    ICADenoiseMethod,
    IntensityCorrectionMethod,
    IntensityCorrectionTarget,
    MotionExpansion,
    NuisanceRegressionMethod,
    PhysioRegressor,
    ScrubCriterion,
    ScrubInterpolationMethod,
    ScrubMethod,
    ScrubRemediation,
    SegmentationMethod,
    SliceTimingInterpolation,
    SliceTimingMethod,
    SliceTimingReference,
    SliceTimingRelativeToMC,
    SmoothingApproach,
    SmoothingKernelType,
    SmoothingMethod,
    SmoothingSpace,
    SpatialNormalizationMethod,
    SpecifiedTerm,
    TemporalFilteringRelativeToRegression,
    TemporalFilterType,
    TemporalPassType,
    TissueClass,
    TissueRegressor,
    WarpType,
)

from extractor_mvp.synonym_resolver import (
    SYNONYMS_BY_FIELD,
    SynonymResolution,
    _alias_regex,
    _fold_separators,
    _rejoin_line_wraps,
    members_named,
    repair_text,
    resolve_to_literal,
)

#: ``number_list`` (schema 0.8.0, 2026-11-25): the scrub thresholds, a list. Since D4
#: (2026-11-26, C9) the prompt line states one format for several numbers, and each is read
#: into it (extractor._process_field).
ValueKind = Literal["term", "term_list", "number", "number_list", "int", "bool", "text", "band"]

#: The thirteen kinds of the eleven uncovered rows (cobidas.COBIDAS_D3_ROWS), by call. D4
#: (2026-11-26, B2): call S also asks two fields of a fourteenth kind, spatial_normalization (the
#: method and the warp); the kind's other fields stay in the shared call, and it has no
#: ``performed`` field.
CALL_T_KINDS: tuple[str, ...] = (
    "nonsteadystate_removal",
    "slice_time_correction",
    "despike",
    "scrub",
    "ica_denoise",
    "compcor",
    "nuisance_regression",
    # report v2 §1a (2026-10-29): beyond COBIDAS, asked on the same call
    "temporal_filtering",
)
CALL_S_KINDS: tuple[str, ...] = (
    "brain_extraction",
    "segmentation",
    "coregistration",
    "spatial_normalization",
    "distortion_correction",
    "intensity_correction",
    "spatial_smoothing",
)
COVERAGE_KINDS: tuple[str, ...] = CALL_T_KINDS + CALL_S_KINDS


@dataclasses.dataclass(frozen=True)
class CoverageFieldSpec:
    call: Literal["T", "S"]
    attr: str  # the response-model attribute
    kind: str  # the step kind the field lands on
    field_id: str  # the bare step attribute (a step invariant)
    value_kind: ValueKind
    literal_type: Any  # the bare Literal behind a term field, else None
    t: Any  # the ProvenancedField generic
    synonyms: dict[str, list[str]] | None = None
    underspecified: list[str] | None = None

    @property
    def dotted(self) -> str:
        return f"{self.kind}.{self.field_id}"


# ---------------------------------------------------------------------------
# Alias tables: canonical member -> the forms a paper writes. Matched as whole words on the
# model's value by synonym_resolver.resolve_to_literal (2026-11-24), the longer alias winning
# where one holds another (D2b, 2026-11-25); token-run matched on the quote by
# quote_support.phrase_in_quote (an alias is taken whole, never split).
# ---------------------------------------------------------------------------

_INTERPOLATION: dict[str, list[str]] = {
    "linear": ["linear", "trilinear"],
    "spline": ["spline", "b-spline", "cubic spline", "bspline"],
    "sinc": ["sinc"],
}
_INTERPOLATION_OTHER = {**_INTERPOLATION, "other": []}

STC_METHOD: dict[str, list[str]] = {
    "fsl_slicetimer": ["slicetimer", "FSL slice timing", "FSL slicetimer"],
    "spm_slice_timing": [
        "SPM slice timing",
        "SPM slice-timing",
        "spm_slice_timing",
        "SPM",
    ],
    "afni_3dtshift": ["3dTshift", "AFNI 3dTshift"],
    "other": [],
}
STC_RELATIVE: dict[str, list[str]] = {
    "before": [
        "before motion correction",
        "prior to motion correction",
        "before realignment",
        "prior to realignment",
        "before",
    ],
    "after": [
        "after motion correction",
        "following motion correction",
        "after realignment",
        "following realignment",
        "after",
    ],
}
STC_REFERENCE: dict[str, list[str]] = {
    "first": ["first slice", "first"],
    "middle": ["middle slice", "middle", "central slice", "centre slice", "center slice"],
    "specific_slice": ["specific slice", "slice"],
    "specific_time": ["specific time", "TR/2", "middle of the TR", "midpoint", "half the TR"],
}
DESPIKE_METHOD: dict[str, list[str]] = {
    "afni_3dDespike": ["3dDespike", "AFNI 3dDespike"],
    "other": [],
}
SCRUB_METHOD: dict[str, list[str]] = {
    "afni_3dtproject": ["3dTproject"],
    "fsl_motion_outliers": ["fsl_motion_outliers", "motion outliers"],
    "custom": ["in-house", "custom", "in house"],
    "other": [],
}
SCRUB_CRITERION: dict[str, list[str]] = {
    "fd_power": ["framewise displacement", "frame-wise displacement", "FD", "Power"],
    "fd_jenkinson": ["Jenkinson", "RMS displacement", "relative RMS", "root mean square"],
    "dvars": ["DVARS"],
    "bold_pct": ["percent BOLD", "percentage BOLD", "% BOLD", "BOLD change"],
    # schema 0.8.0 (C9, 2026-11-25): a threshold on the whole-brain average signal. schwartz_2018
    # writes "> 3 standard deviations of average signal"; the token bold_pct had been forced onto it.
    # The member has no alias. As aliases, "global signal" also stood in "global signal regression"
    # and in a description of DVARS, and "average signal" in a tissue's average and in
    # "signal-to-noise" (the reviews of the step that added the member). It is reached by its
    # token and by a rule that reads a whole item with its threshold (TERM_RULES).
    "global_signal": [],
}
SCRUB_REMEDIATION: dict[str, list[str]] = {
    # 0.8.1 (2026-12-08): "scrubbed" and "scrubbing" are no aliases. CONN's scrubbing enters each
    # flagged volume as a regressor (schwartz_2018's label: regression); the model reads the word.
    "censor": [
        "censor",
        "censored",
        "censoring",
        "removed",
        "excluded",
        "discarded",
    ],
    "interpolate": ["interpolate", "interpolated", "interpolation"],
    "regression": [],
}
SCRUB_INTERPOLATION: dict[str, list[str]] = {
    "spline": ["spline"],
    "spectral": ["spectral", "Lomb-Scargle", "lomb scargle", "Lomb Scargle"],
    "other": [],
}
ICA_METHOD: dict[str, list[str]] = {
    # D2b (2026-11-25): "ICA+FIX" is HCP's own name (glasser2016_nature: "the ICA+FIX pipeline"). The
    # list splitter cut it at "+", leaving an unresolved "ICA" beside fix; an alias that holds a
    # separator is now kept whole (extractor._split_terms).
    "fix": ["FIX", "ICA-FIX", "FSL FIX", "ICA FIX", "ICA+FIX"],
    "aroma": ["AROMA", "ICA-AROMA", "ICA AROMA"],
}
COMPCOR_VARIANT: dict[str, list[str]] = {
    "a": ["aCompCor", "anatomical CompCor", "anatomical component"],
    "t": ["tCompCor", "temporal CompCor", "temporal component"],
}
#: D2c (2026-11-25, the author's ruling C13): "CompCor" with no kind names the family and neither
#: variant. An underspecified term, as "MNI" is for the target space.
COMPCOR_UNDERSPECIFIED: list[str] = ["CompCor"]
MOTION_EXPANSION: dict[str, list[str]] = {
    "none": ["none"],
    "6param": [
        "6 motion parameters",
        "six motion parameters",
        "six rigid-body",
        "6 rigid-body",
        "6 realignment parameters",
        "six realignment parameters",
        "6 parameters",
        "six parameters",
        "6-parameter",
    ],
    # item 3 (2026-10-28): a Volterra expansion of the six parameters IS the 24-parameter model
    # (Friston et al. 1996), so "Volterra" resolves to friston24; the ``volterra`` member keeps no
    # alias of its own and is reached only by the exact token.
    "friston24": [
        "24 motion",
        "Friston",
        "24-parameter",
        "24 parameters",
        "24 regressors",
        # D2c (2026-11-25, C13): a stored record's wording; the plural above does not read it
        "24-regressor model of motion",
        "24 head motion",
        "24 nuisance",
        "24 movement",
        "Volterra",
    ],
    "volterra": [],
    # schema 0.8.0 (B1, 2026-11-25): the six parameters and their first derivatives. The member has
    # no alias. As aliases, "12 motion" and "12 parameters" also took "12 motion parameters and
    # their derivatives" (24 regressors) and tied with friston24 in "24 regressors (12 motion
    # parameters and their squares)" (the reviews of the step). It is reached by its token and by
    # a rule that reads the whole wording (TERM_RULES).
    "12param": [],
}


@dataclasses.dataclass(frozen=True)
class TermRules:
    """Field rules applied before and after the alias table (2026-11-24, the author's ruling on the
    resolver audit). A value whose meaning turns on a count or a modifier is not left to substring
    aliases: "6 parameters and their derivatives" is not the six-parameter model.

    - ``require_all``: a member resolved when every pattern occurs in the term (case-insensitive)
      and none of the member's own ``block`` patterns does. The first such member, in the order
      written, is taken.
    - ``block``: a member the alias table may not return when any of its patterns occurs; the term
      is then kept unresolved, in the paper's words.
    - ``exact_overrides``: an exact member token resolved elsewhere by a dated ruling.
    - ``named_by`` (D2b, 2026-11-25): a member the term names when any of its patterns occurs,
      without the term resolving to it. The alias table may then not return ANOTHER member (the
      term names two), a quote that holds the pattern holds the member (the token trace), and the
      report does not say the term is outside the vocabulary. The member itself still needs an
      alias or a ``require_all`` rule to be resolved.
    - ``alone`` (D4, 2026-11-26, the author's ruling C12): aliases of a member that resolve it
      only where the alias is the whole wording ("SPM", "the SPM software"). Inside a longer
      wording such an alias is still an alias for everything else: the alias table may not
      return another member for the term, a quote that holds it holds the member, and the
      report does not say the term is outside the vocabulary. It does not resolve the term
      there (:func:`alias_alone_refused`).

    A member the MODEL returns for a term (D4, C7) is read against two of these: ``block``
    (C22), and ``exact_overrides`` (a token a dated ruling sends elsewhere is read as that
    ruling reads it). ``named_by`` and ``alone`` say what the alias table may return. For a
    term they leave unresolved the model's member stands, whatever it is: ``other`` for "CAT12
    (SPM12)", and ``custom`` for "SPM12 in MATLAB" (extractor._checked_term; C12 was ruled on
    that premise).
    """

    require_all: dict[str, tuple[str, ...]] = dataclasses.field(default_factory=dict)
    block: dict[str, tuple[str, ...]] = dataclasses.field(default_factory=dict)
    exact_overrides: dict[str, str] = dataclasses.field(default_factory=dict)
    named_by: dict[str, tuple[str, ...]] = dataclasses.field(default_factory=dict)
    alone: dict[str, tuple[str, ...]] = dataclasses.field(default_factory=dict)


#: Keyed on the dotted path. Motion expansion (the audit of 2026-11-24 found ten stored wordings
#: with derivatives, squares or a count of 12 or 24 resolved to 6param through "6 parameters"):
#: six parameters with derivatives and squares (or quadratic terms) is friston24, the project's
#: convention; any derivative, square, quadratic, expansion or regressor count blocks 6param, so
#: a wording no member fits keeps its words. The exact token "volterra" stays friston24 (item 3,
#: 2026-10-28). Schema 0.8.0 (2026-11-25, DESIGN_prompt_schema_2026-11 B1) added 12param, the
#: scrub criterion global_signal and fieldmap_less on the distortion method (C9). Each is resolved
#: by one pattern that must match the WHOLE wording (``_TWELVE_PARAM_WORDING``,
#: ``_GLOBAL_SIGNAL_ITEM``, ``_FIELDMAP_LESS_ITEM``), as an SPM release is, and has no alias. The first
#: build of the step used two loose patterns ("six" and a derivative, anywhere) with a block list,
#: and aliases for the scrub criterion; its review found a wrong member on both sides of every
#: list it tried ("six motion parameters and the global signal derivative", "six motion
#: parameters w/o derivatives", "motion parameters and their derivatives; FWHM 6 mm", "global
#: signal regression"). A wording that says anything more keeps its words, a citation included.
#:
#: D2b (2026-11-25): the wrong-member matches of the D1 sweep that both of its verifiers confirmed
#: (DESIGN_prompt_schema_2026-11 A6; results/d1_token_audit_2026-11-24/REPORT.md). Each is a block:
#: the alias table may not return the member, and the paper's words are kept. None adds an alias.
#:
#: - motion expansion: "six motion parameters and their first differences" resolved to 6param,
#:   because the block list named derivatives and not differences. The same day the two patterns
#:   were narrowed from "deriv" and "differ": "six motion parameters derived from the realignment"
#:   and "... for the different runs" are the six-parameter model, and the rule of 2026-11-24 had
#:   kept them unresolved (no stored wording showed it). "derivat" covers derivative, derivate and
#:   derivation and leaves "derived" alone;
#: - distortion method and source: "fieldmap-less" and "fieldmap-free" resolved to fieldmap (the
#:   opposite method) and to susceptibility_fieldmap through "fieldmap";
#: - brain extraction: "HD-BET" resolved to bet (a hyphen is a word boundary, so the whole-word rule
#:   that stopped "optiBET" did not stop it);
#: - slice timing reference: fMRIPrep's "0.5 of slice acquisition range" resolved to specific_slice
#:   through "slice"; it states a time;
#: - smoothing space: "native cortical surface", "the subject's cortical surface" and "individual
#:   cortical surface" resolved to template_surface through "cortical surface" (sims_2021 and
#:   smith_2013 word a subject's own surface this way).
#: - the SPM members and an SPM release written as one word. The whole-word rule of 2026-11-24
#:   stopped such a release from resolving through "SPM"; the stored quotes print SPM99 and SPM99b
#:   (maheu_2011, dimitrova_2002), SPM5 (shen_2013), SPM8 (gordon_2014, greene_2022), SPM12
#:   (agtzidis_2020 and others) and SPM12b (silchenko_2023). A release written apart ("SPM 12",
#:   "SPM-8") holds "SPM" as a word of its own and, until D4, resolved through that alias (see
#:   the D4 paragraph below). Two rules:
#:   - a listed release that is the whole wording is that member ("SPM12", "the SPM99b
#:     software"). The list is closed: 99, 2, 5, 8, 12 and 25, each with or without the "b" of a
#:     beta;
#:   - "SPM" with a number inside a longer wording, or with a number the list lacks ("SPM96"),
#:     NAMES the member and does not resolve to it. As a plain alias it would resolve, and "CONN
#:     toolbox (SPM12)", "DPARSF (SPM8)" or "CAT12 (SPM12)" would become SPM's own tool for the
#:     step, which a toolbox that runs on SPM is not (C3); a list of such toolboxes to block
#:     cannot be closed (the review of this change found six names the first list missed). Naming
#:     keeps the alias table from giving the term another member ("SPM12 in MATLAB" is not
#:     custom), lets the token trace find the release in a quote, and keeps the report from
#:     calling the term outside the vocabulary.
#:   D4 (2026-11-26, the author's ruling C12): the bare alias "SPM" takes the same two rules. It
#:   resolves where it is the whole wording ("SPM", "the SPM software") and only names the member
#:   inside a longer one: "CONN toolbox (SPM)" and "run in SPM" keep their words. A longer alias
#:   of the member resolves as before ("SPM coregister"). With it a listed release may be
#:   written apart: before, the bare alias resolved that wording. The joint of a release is any
#:   run of whitespace (spaces, a tab, a line break) with at most one hyphen or underscore in it
#:   ("SPM 12", "SPM-8", "SPM - 12", "SPM  12" with the two spaces of a text layer). A number
#:   the list lacks, written apart ("SPM 3"), names the member and no longer resolves.
#:   These rules bind the alias table. A member the model returns for a term they leave
#:   unresolved (D4, C7) stands, whatever it is, the three refusals of the member check aside (a
#:   block of the field, a family term, a number the member is tied to: extractor._checked_term).
#:   C12's recommendation rests on it ("a term the table does not resolve keeps the model's
#:   member"). So "SPM12 in MATLAB" read by the model
#:   as custom is recorded as custom, marked as the model's reading. The second build of D4
#:   refused a member other than the SPM one for such a term; that took ``other`` off "CAT12
#:   (SPM12)" and ``dartel`` off "DARTEL (SPM12)" (the review of that build).
_FIELDMAP_FREE = r"field[\s_-]*map[\s_-]*(?:less|free)"
#: D2c (2026-11-25, the author's ruling C13): the eight wrong-member matches of the D1 sweep that
#: D2b did not take. Each is a block, as above: the member is kept out and the paper's words stay.
#: A block reads the whole term, so it also keeps the member out where the term names it properly
#: beside the blocked form ("rigid-body, not non-rigid"); unresolved is the safe direction.
#:
#: - slice timing against motion correction: "realignment was performed after slice timing
#:   correction" resolved to after through the bare alias. The sentence gives the order of the
#:   other step, so slice timing came BEFORE. The mirror form resolved to before;
#: - scrub criterion: "FD-RMS" resolved to fd_power through "FD". It is Jenkinson's measure, or
#:   an RMS over the series;
#: - coregistration transform: "non-rigid" resolved to rigid;
#: - segmentation: "SynthSeg (FreeSurfer 7)" resolved to recon-all through "FreeSurfer". The
#:   same wording gave the same member on brain extraction, the other field that has it, and
#:   is blocked there too;
#: - filter type: SPM's "Fourier basis set" resolved to ideal_fft through "Fourier". It is a set
#:   of regressors;
#: - surface registration: "MSM folding-based registration" resolved to FreeSurfer's
#:   registration through "folding-based registration";
#: - target space: "MNI152 2009c symmetric" resolved to the asymmetric template;
#: - target surface: "fsaverage_sym" resolved to fsaverage.
#:
#: The last three fields belong to the shared call, which reads its blocks in
#: :func:`resolve_shared`.
#:
#: A word edge is written as the alias table reads it (``_L``, ``_R``): any character that is no
#: letter and no digit, an underscore included. ``\b`` counts an underscore as part of the word,
#: and the first build of these blocks missed "N3_FAST" and "motion_correction_after_STC" that way
#: (the review of D2c).
_L = r"(?<![a-z0-9])"
_R = r"(?![a-z0-9])"
_ARTICLE = r"(?:(?:the|a|an|its|their|our)[\s_-]+)?"
_SLICE_TIMING = rf"(?:slice[\s_-]*(?:tim|acquisition)|STCs?{_R})"
_AFTER_SLICE_TIMING = rf"{_L}after[\s_-]+{_ARTICLE}{_SLICE_TIMING}"
_BEFORE_SLICE_TIMING = rf"{_L}before[\s_-]+{_ARTICLE}{_SLICE_TIMING}"
_FD_RMS = rf"{_L}FD[\s_-]*RMS{_R}|{_L}RMS[\s_-]*FD{_R}"
_NON_RIGID = rf"{_L}non[\s_-]*rigid"
_SYNTHSEG = r"synth[\s_-]*seg"
_FOURIER_BASIS = r"fourier[\s_-]*bas[ie]s"
_NAMES_MSM = rf"{_L}MSM|multi[\s_-]*modal[\s_-]+surface[\s_-]+matching"
#: "sym", "symmetric", "symmetrical", "symmetry" as a word of its own: the "sym" of "Asym" and
#: "asymmetric" follows a letter. TemplateFlow's name of the symmetric template glues the word to
#: the release ("MNI152NLin2009cSym"), which the second form reads (the review of D2c). The word
#: is read wherever it stands: a term that names the template beside the "symmetric
#: normalization" of ANTs loses the member too, on the safe side. So does "asymmetric" broken
#: after its first letter by a line wrap ("a-", newline, "symmetric"): a pattern is read in the
#: text as written as well as with the wrap put back (:func:`rule_hits`), and as written the
#: word stands alone. Reading the rejoined text alone would miss a form that a wrap glues
#: ("after-", newline, "slice timing"), which is the unsafe side.
_SYM_WORD = r"sym(?:metr[a-z]*)?(?![a-z])"
_SYMMETRIC = rf"(?<![a-z]){_SYM_WORD}|2009c{_SYM_WORD}"
#: The symmetric fsaverage ("fsaverage_sym"). The word is read wherever it stands in the term,
#: as for the template, or glued to the name of the mesh ("fsaveragesym"; after a density the
#: word follows a digit, which the first form reads). A first form read it only next to the
#: mesh and missed "fsaverage template symmetric" (the review of D2c). A term that names a mesh
#: beside a "symmetric" of something else loses the member, on the safe side.
_FSAVERAGE_SYM = rf"(?<![a-z]){_SYM_WORD}|fsaverage{_SYM_WORD}"
#: D2c (C10): with "N3" gone from the aliases of n4, a term that names N3 beside FAST would
#: resolve to fast_bias alone, where it named two methods and stayed unresolved before. The
#: pattern reads "N3" where the alias did: as a word, a plural "s" allowed, and not as the head
#: of a longer number ("N3.1").
_N3 = rf"{_L}N3s?{_R}(?![.,]\d)"
_DERIVATIVE = r"derivat|\bderivs?\b"
#: schema 0.8.0 (2026-11-25): the members it adds with no alias of their own (12param,
#: global_signal, and fieldmap_less on the method) are each resolved by ONE pattern that must
#: match the whole wording.
#: Every piece is a closed list, nothing may stand before or after the wording but quotes, a
#: bracket and a full stop, and every repetition is possessive, so a wording that does not match
#: is refused in one pass. Two earlier builds of the step read more (a loose rule with a block
#: list, then trailers and a reading in running text); each review found wrong members in what
#: they added, and inputs on which the pattern backtracked for seconds.
_WORDING_OPENS = r"\A[\s\"'(\[]*+"
_WORDING_CLOSES = r"[\s\"')\].]*+\Z"
#: B1: the count six, the motion nouns, a connective, the derivative ("the 6 realignment
#: parameters and their temporal derivatives", "6 motion parameters + 6 derivatives"). The noun
#: "parameters" may stand alone ("6 parameters and their first order derivatives"); "regressors"
#: and "estimates" need a motion word, since six regressors may be six of anything. "and" may
#: join two motion words ("translation and rotation parameters") and is not one itself.
_MOTION_WORD = (
    r"(?:rigid[\s-]?body|head[\s-]?motion|head|motion|movement|realignment|"
    r"translation(?:al)?s?|rotation(?:al)?s?)"
)
_SIX_AND_DERIVATIVES = (
    r"(?:the\s++)?+(?:6|six)[\s-]++"
    rf"(?:{_MOTION_WORD}[\s-]++(?:(?:and\s++)?+{_MOTION_WORD}[\s-]++){{0,3}}+"
    r"(?:parameters?|params?|regressors?|estimates?)"
    r"|parameters?|params?)"
    r"(?:\s++of\s++(?:head\s++)?+(?:motion|movement))?+"
    # a comma, a plus sign or a connective word: "six motion parameter derivatives" is the
    # derivatives alone
    r"(?:\s*+,\s*+(?:and\s++)?+|\s*+\+\s*+|\s*+&\s*+"
    r"|\s++(?:and|plus|with|as\s++well\s++as|together\s++with|along\s++with)\s++)"
    r"(?:(?:their|its|the)\s++)?+(?:(?:6|six)\s++)?+"
    # the longer form first: a possessive repetition does not come back to try it
    r"(?:(?:first[\s-]order|1st[\s-]order|first|1st|temporal|time)[\s-]++){0,2}+"
    r"(?:derivatives?|derivates?|derivations?|derivs?\.?)"
    r"(?:\s++(?:terms?|regressors?|of\s++each))?+"
)
#: The count of twelve written out: with a motion word ("12 motion related regressors", "twelve
#: realignment parameters"), or as the model's name ("12 parameters", "12-parameter motion
#: model", "12P"). Power's notation may stand before it ("R and R' (12 motion related
#: regressors)", power_2014).
_TWELVE_COUNT = (
    r"(?:R\s++and\s++R\s*+['\u2032\u00b4\u2019]\s*+\(\s*+)?+(?:the\s++)?+(?:12|twelve)[\s-]++"
    r"(?:(?:(?:head[\s-]?)?motion(?:[\s-]related)?|realignment|movement)[\s-]++"
    r"(?:parameters?|regressors?)"
    r"|parameters?(?:\s++(?:motion\s++)?+model)?+)"
    r"|12P"
)
#: "12 parameters (6 motion parameters and their derivatives)": the count, then the six in brackets.
_TWELVE_WRAP = r"(?:(?:12|twelve)\s++parameters\s*+\(\s*+)?+"
_TWELVE_PARAM_WORDING = (
    rf"{_WORDING_OPENS}(?:{_TWELVE_WRAP}{_SIX_AND_DERIVATIVES}|{_TWELVE_COUNT}){_WORDING_CLOSES}"
)
#: C9: a threshold on the whole-brain signal, read on a whole item of the criterion list: the
#: threshold in standard deviations, before the signal or after it ("> 3 standard deviations of
#: average signal", schwartz_2018; "global signal > 3 SD", "global signal 3 SD"). The signal named
#: alone is not read: "global signal" also stands for the regression step and in a description
#: of DVARS, and a list cut can leave it behind ("DVARS, the global signal"). A qualifier that
#: the list splitter cuts OFF the item is not seen ("> 3 SD of the average signal, within the
#: white-matter mask"): that holds for every member of a list field, alias or rule.
_SD_THRESHOLD = r"\d++(?:\.\d++)?+\s*+(?:SDs?|s\.d\.|standard\s++deviations?)"
_WHOLE_BRAIN_SIGNAL = r"(?:the\s++)?+(?:whole[\s-]brain\s++)?+(?:global|average)\s++signal"
_GLOBAL_SIGNAL_ITEM = (
    rf"{_WORDING_OPENS}(?:"
    rf"(?:[<>\u2265\u2264]=?+\s*+)?+{_SD_THRESHOLD}\s++(?:of|in|from)\s++{_WHOLE_BRAIN_SIGNAL}"
    rf"|{_WHOLE_BRAIN_SIGNAL}\s*+(?:[<>\u2265\u2264]=?+\s*+)?+{_SD_THRESHOLD}"
    rf"){_WORDING_CLOSES}"
)
#: C9: a fieldmap-less correction on the METHOD field, read on a whole item of the list:
#: "fieldmap-less" in any spelling of its two joints ("field map-less", "fieldmapless",
#: "Fieldmap_Less"), with at most the registration it runs on or the word for the step after it
#: ("fieldmap-less SyN", "field map-less SyN-SDC", "fieldmap-less distortion correction").
_FIELDMAP_LESS_ITEM = (
    rf"{_WORDING_OPENS}field[\s_-]?+map[\s_-]?+less"
    r"(?:\s++(?:SyN(?:[\s-]SDC)?+|\(\s*+SyN\s*+\)|SDC|(?:susceptibility\s++)?+distortion\s++correction"
    r"|correction|approach|method))?+"
    rf"{_WORDING_CLOSES}"
)
_SPM_JOINT = r"\s*[_-]?\s*"
_SPM_RELEASE = rf"(?<![a-z0-9])spm{_SPM_JOINT}(?:99|2|5|8|12|25)b?(?![a-z0-9])"
_SPM_RELEASE_ALONE = rf"\A\W*(?:the\s+)?{_SPM_RELEASE}(?:\s+(?:software|package))?\W*\Z"
_SPM_NUMBERED = rf"(?<![a-z0-9])spm{_SPM_JOINT}\d{{1,2}}[a-z]?(?![a-z0-9])"


#: D4 (2026-11-26): ANTs's SyN transform named in a wording. Three readings, each of which the
#: reviews of D4 asked for:
#: - "SyN" in its own capitals, anywhere in the wording, also glued to other letters as ANTs
#:   writes its variants and scripts ("SyNQuick", "BSplineSyN", "antsRegistrationSyN.sh"). Case
#:   is read here, so that "synthetic" and "SynthStrip" are none;
#: - the word in any other case, as a word of its own ("SYN", "syn");
#: - the name spelled out, its words joined by spaces, hyphens or underscores ("symmetric
#:   normalization", "symmetric image normalisation", "symmetric-diffeomorphic"), and not as
#:   the end of another word ("asymmetric normalization" names no SyN).
_NAMES_SYN = (
    r"(?-i:SyN)"
    r"|(?<![a-z0-9])syn(?![a-z0-9])"
    r"|(?<![a-z])symmetric[\s_-]+(?:image[\s_-]+)?normali[sz]ation"
    r"|(?<![a-z])symmetric[\s_-]+diffeomorphic"
)


def _spm_member(member: str) -> TermRules:
    return TermRules(
        require_all={member: (_SPM_RELEASE_ALONE,)},
        named_by={member: (_SPM_NUMBERED,)},
        alone={member: ("SPM",)},
    )


def _alone_frame(alias: str) -> str:
    """The alias as a whole wording: an article before it, "software" or "package" after it,
    brackets, quotes and a full stop around it. The frame of an SPM release
    (``_SPM_RELEASE_ALONE``)."""
    return rf"\A\W*(?:the\s+)?{re.escape(alias)}(?:\s+(?:software|package))?\W*\Z"


TERM_RULES: dict[str, TermRules] = {
    "nuisance_regression.motion_expansion": TermRules(
        require_all={
            "friston24": (r"\b(?:6|six)\b", _DERIVATIVE, r"squar|quadrat"),
            # schema 0.8.0 (B1): the whole wording is the six and their derivatives, or the count
            # of twelve. Six with derivatives AND squares never matches it, and is friston24.
            "12param": (_TWELVE_PARAM_WORDING,),
        },
        block={
            "6param": (
                _DERIVATIVE,
                r"differenc",
                r"squar",
                r"quadrat",
                r"expan",
                r"\b(?:12|18|24|36)\b",
                r"\bR\s*['\u2032\u00b4]",
            ),
        },
        exact_overrides={"volterra": "friston24"},
    ),
    "scrub.criterion": TermRules(
        require_all={"global_signal": (_GLOBAL_SIGNAL_ITEM,)},
        block={"fd_power": (_FD_RMS,)},
    ),
    "distortion_correction.method": TermRules(
        require_all={"fieldmap_less": (_FIELDMAP_LESS_ITEM,)},
        block={"fieldmap": (_FIELDMAP_FREE,)},
    ),
    "distortion_correction.source": TermRules(block={"susceptibility_fieldmap": (_FIELDMAP_FREE,)}),
    "brain_extraction.method": TermRules(
        block={"bet": (r"\bhd[\s_-]*bet\b",), "freesurfer_recon_all": (_SYNTHSEG,)}
    ),
    "nuisance_regression.method": _spm_member("spm"),
    "segmentation.method": dataclasses.replace(
        _spm_member("spm_segment"), block={"freesurfer_recon_all": (_SYNTHSEG,)}
    ),
    "slice_time_correction.method": _spm_member("spm_slice_timing"),
    "coregistration.method": _spm_member("spm_coreg"),
    "spatial_smoothing.method": _spm_member("spm_smooth"),
    "slice_time_correction.reference": TermRules(
        block={"specific_slice": (r"slice[\s-]*acquisition[\s-]*range",)}
    ),
    "slice_time_correction.relative_to_motion_correction": TermRules(
        block={"after": (_AFTER_SLICE_TIMING,), "before": (_BEFORE_SLICE_TIMING,)}
    ),
    "coregistration.transform": TermRules(block={"rigid": (_NON_RIGID,)}),
    # D4 (B2): the two fields of spatial normalization that call S asks. The warp has the block
    # of the coregistration transform, whose table it shares. The method: the plain alias "ANTs"
    # may not take a wording that names ANTs's SyN transform, which is the member ants_syn. In
    # the first build it did ("ANTs symmetric normalization" was ants), and the model's ants_syn
    # was refused as differing from the table. A second build resolved every wording that holds
    # both names to ants_syn by a rule; its review found the rule too wide ("ANTs affine, no
    # SyN", "FNIRT, not ANTs SyN", "SPM12 and ANTs SyN" all became ants_syn) and too narrow
    # ("ANTs SyNQuick"). Now a block keeps ants off such a wording and no rule resolves it.
    # The aliases "ANTs SyN" and "SyN" resolve to ants_syn as any alias does, where the wording
    # names no other member; every other form has no member from the table, and the model's
    # member stands for it (ants excepted, by the block).
    "spatial_normalization.method": dataclasses.replace(
        _spm_member("spm_normalise"), block={"ants": (_NAMES_SYN,)}
    ),
    "spatial_normalization.warp": TermRules(block={"rigid": (_NON_RIGID,)}),
    "temporal_filtering.filter_type": TermRules(block={"ideal_fft": (_FOURIER_BASIS,)}),
    "intensity_correction.method": TermRules(block={"fast_bias": (_N3,)}),
    # the three fields of the shared call (resolve_shared)
    "surface_projection.surface_registration": TermRules(block={"freesurfer_recon": (_NAMES_MSM,)}),
    "spatial_normalization.target_space": TermRules(block={"MNI152NLin2009cAsym": (_SYMMETRIC,)}),
    "surface_projection.target_surface": TermRules(
        block={m: (_FSAVERAGE_SYM,) for m in ("fsaverage", "fsaverage5", "fsaverage6")}
    ),
    "spatial_smoothing.space": TermRules(
        block={
            "template_surface": (
                r"\b(?:native|fsnative|individual|own|subjects?(?:'s?)?|participants?(?:'s?)?)\b"
                r"[^,;.]{0,30}cortical[\s-]+surface",
            )
        }
    ),
}

#: D2b (2026-11-25): a term of a LIST field that holds a list separator of its own and is one term
#: all the same, as a regular expression (case-insensitive). The list splitter keeps it whole
#: (extractor._split_terms). The aliases of the field that hold a separator ("blip-up/blip-down",
#: "ICA+FIX") are kept whole without being listed here. SPM's tool is "Realign & Unwarp";
#: achuthan_2023 and mueller_2021 write "realigned and unwarped".
COMPOUND_TERMS: dict[str, tuple[str, ...]] = {
    "distortion_correction.tool": (r"realign\w*\s+and\s+unwarp\w*",),
    "distortion_correction.method": (r"realign\w*\s+and\s+unwarp\w*",),
}

#: D2c (2026-11-25, the author's ruling C11): the list fields in which "or" may part two items.
#: Scrub criteria joined by "or" are both applied ("FD > 0.2 mm or DVARS > 5%"); in a tool or
#: method list "or" joins alternatives of which one was used, so no other field is here.
OR_JOINS_ITEMS: frozenset[str] = frozenset({"scrub.criterion"})
#: Aliases that do not make a side of an "or" a criterion of its own (:func:`bare_criterion`). A
#: side that names its member only through one of these stays inside its item, and the item
#: resolves as it did before D2c:
#:
#: - the name of a measure's author. "Power or DVARS" names a paper and a measure;
#: - the bare "root mean square". DVARS is a root mean square too, so "root mean square > 0.5"
#:   does not say which of the two measures it is.
#:
#: After a comma such a side is an item of its own and resolves through the alias, as it did
#: before D2c. That is the alias's reach, which no ruling of D2c covers (put to the author).
OR_WEAK_ALIASES: dict[str, tuple[str, ...]] = {
    "scrub.criterion": ("Power", "Jenkinson", "root mean square")
}

#: D2c, the fourth form of the "or" rule (2026-11-25). A side of an "or" is a criterion of its
#: own only as ONE MEASURE WITH AT MOST ITS THRESHOLD: the aliases of one member and a threshold.
#: A threshold is a number with a comparison before it (in signs or words) or a unit after it, or
#: both, then a rate and a comparative if there are any: "FD > 0.2 mm/TR", "DVARS of 3 SD or
#: above", "framewise displacement (FD) greater than or equal to 0.5 mm". A number with neither
#: is none: beside a name it is as likely a year or a reference ("FD 2012", "FD [12]"). Brackets
#: are read as what they hold; "either" or an article may open the side and a full stop may
#: close it. Any other word beside the name leaves the side inside its item: a negation in any
#: words ("no DVARS", "rather than FD", "DVARS (not used)"), a qualifier ("standardized DVARS"),
#: a citation ("FD (Smyser et al., 2010)"), a description that happens to hold an alias ("the RMS
#: of the volume-to-volume BOLD change", "an average BOLD change > 3 SD").
#:
#: The three earlier forms let any text stand beside the alias and listed what to refuse: negation
#: words, weak aliases, then a block. Each review found the next description that held an alias of
#: some member and became a criterion after "or" where it had been unresolved before. The list of
#: such descriptions cannot be closed; the form of a bare criterion can. A criterion the form
#: does not read ("volumes with FD > 0.5 mm", "FD threshold of 0.5 mm") is not parted off, and
#: its item is as it was before D2c.
_OR_COMPARISON = (
    r"(?:[<>=~\u2264\u2265\u2248]"
    r"|(?:greater|more|less|larger|smaller|higher|lower) than(?: or equal to)?"
    r"|above|below|over|under|exceeding|exceeds|exceeded|exceed|at least|at most|of|equal to)"
)
_OR_NUMBER = r"(?:\d+(?:[.,]\d+)?|\.\d+)"
_OR_RATE = (
    r"(?: ?/ ?| per )(?:tr|s|sec|seconds?|ms|min|volumes?|vols?|frames?|scans?|time ?points?)"
)
_OR_COMPARATIVE = r" or (?:more|above|greater|higher|larger|less|below|lower|smaller)"
#: The unit a threshold may be in, by what the measure is. A displacement is a length. DVARS is a
#: percentage of the BOLD signal ("DVARS > 0.5% \u0394BOLD", Power's wording; the delta is the
#: Greek letter or the increment sign, and lower case by the time it is read) or a number of
#: standard deviations. A percentage BOLD change is a percentage. A unit of another kind beside
#: the name says the name stands for another measure: "relative RMS > 0.5% BOLD" is a root mean
#: square of intensities, which is DVARS and not Jenkinson's displacement. One shared list of
#: units parted that side off as the displacement (the review of D2c).
_OR_LENGTH = r"(?:mm|cm|voxels?)"
_OR_PERCENT = r"(?:% ?[\u03b4\u2206]? ?bold|%|percent)"
_OR_SD = r"(?:sds?|s\.d\.|standard deviations?)"
OR_UNITS: dict[str, dict[str, str]] = {
    "scrub.criterion": {
        "fd_power": _OR_LENGTH,
        "fd_jenkinson": _OR_LENGTH,
        "dvars": rf"(?:{_OR_PERCENT}|{_OR_SD})",
        "bold_pct": _OR_PERCENT,
    }
}
_BRACKETS = str.maketrans("()[]", "    ")


@functools.cache
def _bare_form(unit: str | None) -> re.Pattern[str]:
    """The form of a bare criterion whose threshold is in ``unit`` (a pattern of
    :data:`OR_UNITS`; None: the threshold has no unit). It is matched against the side as
    :func:`bare_criterion` reduces it: lower case, separators folded, brackets taken off their
    text, and every character of the member's aliases written as ``\x01``."""
    threshold = rf"(?:{_OR_COMPARISON} ?)+{_OR_NUMBER}"
    if unit is not None:
        threshold = rf"(?:{threshold} ?{unit}?|{_OR_NUMBER} ?{unit})"
    return re.compile(
        rf"(?:either )?(?:(?:the|an?) )?(?:\x01 ?)+"
        rf"(?:{threshold}(?:{_OR_RATE})?(?:{_OR_COMPARATIVE})?)?"
        rf" ?\.?"
    )


def bare_criterion(
    words: str,
    aliases: list[str],
    weak: frozenset[str] = frozenset(),
    unit: str | None = None,
) -> bool:
    """Whether the words are one measure with at most its threshold (see :func:`_bare_form`).
    ``aliases`` are the names of ONE member, its token among them. ``weak`` are the aliases, in
    lower case, that alone do not make a criterion (:data:`OR_WEAK_ALIASES`): at least one alias
    that is not weak must stand in the words. ``unit`` is the unit that member's threshold may be
    in (:data:`OR_UNITS`).

    The words are read as the alias table reads them: repaired, in lower case, with underscore,
    hyphen and space as one separator, and an alias as whole words with a plural "s" allowed. A
    control character typed in the words is read as it stands: the one the form writes a name
    as can pad a name, and hides no word and no unit."""
    text = _fold_separators(repair_text(words).lower().translate(_BRACKETS))
    chars = list(text)
    strong = False
    for alias in aliases:
        for m in _alias_regex(_fold_separators(alias.lower())).finditer(text):
            chars[m.start() : m.end()] = "\x01" * (m.end() - m.start())
            strong = strong or alias.lower() not in weak
    return strong and _bare_form(unit).fullmatch("".join(chars)) is not None


TISSUE_REGRESSOR: dict[str, list[str]] = {
    "whole_brain": ["global signal", "whole brain", "whole-brain", "GSR", "global mean", "global"],
    "gray_matter": ["gray matter", "grey matter", "GM"],
    "white_matter": ["white matter", "WM"],
    "ventricles": ["ventricles", "ventricular", "ventricle", "CSF", "cerebrospinal fluid"],
}
PHYSIO_REGRESSOR: dict[str, list[str]] = {
    "retroicor": ["RETROICOR"],
    "rvt": ["RVT", "respiration volume per time", "respiratory volume"],
    "none": ["none", "no physiological"],
}
DETREND: dict[str, list[str]] = {
    "linear": ["linear detrend", "linear trend", "linearly detrended", "linear"],
    "quadratic": [
        "quadratic",
        "second-order polynomial",
        "2nd order polynomial",
        "second order polynomial",
    ],
    "none": ["none"],
}
NUISANCE_METHOD: dict[str, list[str]] = {
    "afni_3dtproject": ["3dTproject"],
    "afni_3dbandpass": ["3dBandpass"],
    "afni_3ddeconvolve": ["3dDeconvolve"],
    "fsl_regfilt": ["fsl_regfilt", "regfilt"],
    "spm": ["SPM"],
    "nilearn": ["nilearn"],
    "custom": ["in-house", "in house", "custom", "MATLAB"],
    "other": [],
}
BRAIN_EXTRACTION_METHOD: dict[str, list[str]] = {
    "bet": ["BET", "brain extraction tool"],
    "afni_3dskullstrip": ["3dSkullStrip"],
    "freesurfer_recon_all": ["recon-all", "FreeSurfer"],
    "ants": ["ANTs", "antsBrainExtraction"],
    "synthstrip": ["SynthStrip"],
    "other": [],
}
SEGMENTATION_METHOD: dict[str, list[str]] = {
    "fsl_fast": ["FAST", "FSL FAST"],
    "spm_segment": [
        "SPM segment",
        "New Segment",
        "unified segmentation",
        "SPM12 segmentation",
        "SPM segmentation",
        "SPM",
    ],
    "freesurfer_recon_all": ["recon-all", "FreeSurfer"],
    "ants_atropos": ["Atropos"],
    "other": [],
}
TISSUE_CLASS: dict[str, list[str]] = {
    "gray_matter": ["gray matter", "grey matter", "GM"],
    "white_matter": ["white matter", "WM"],
    "csf": ["CSF", "cerebrospinal fluid"],
}
COREG_TRANSFORM: dict[str, list[str]] = {
    "rigid": [
        "rigid",
        "rigid-body",
        "rigid body",
        "6 degrees of freedom",
        "6 DOF",
        "six degrees",
        "6-DOF",
        "six-parameter",
        "6-parameter",
    ],
    "affine": ["affine", "12 degrees of freedom", "12 DOF", "12-parameter"],
    "nonlinear": ["nonlinear", "non-linear"],
}
COREG_METHOD: dict[str, list[str]] = {
    # item 4 (2026-10-28): method = the TOOL. The bare "BBR" / "boundary-based registration" forms
    # left this table -- they are the cost function (COREG_COST) -- so a paper naming only BBR has
    # a cost function and no tool, not a tool named flirt_bbr.
    "flirt_bbr": ["FLIRT BBR", "FLIRT with BBR", "FLIRT (BBR)"],
    "flirt": ["FLIRT"],
    "spm_coreg": ["SPM coregister", "coregister", "SPM"],
    "bbregister": ["bbregister"],
    "ants": ["ANTs"],
    "other": [],
}
COREG_COST: dict[str, list[str]] = {
    "correlation_ratio": ["correlation ratio"],
    "mutual_information": ["mutual information", "normalized mutual information"],
    # item 4 (2026-10-28): the prompt's canonical token was "bbr" until D4 (2026-11-26), whose
    # line lists the member, boundary_based; the alias stays.
    "boundary_based": ["bbr", "boundary-based", "boundary based", "boundary-based registration"],
    "ssd": ["sum of squared differences", "least squares", "SSD"],
    # schema 0.8.0 (C9, 2026-11-25): the prompt line has offered "other" all along. Until the
    # member existed, D2b kept "other (phrase)" unresolved here so that no alias inside the phrase
    # could claim a member; now it is the member, with the phrase as the paper's words.
    "other": [],
}
#: D4 (2026-11-26, DESIGN_prompt_schema_2026-11 B2): the TOOL that registered the data to a
#: template (inter-subject registration), and the class of its transform. Each alias of the
#: method is the tool's own name. "SPM" has the rules of every SPM member (C12: it resolves as
#: the whole wording); DARTEL is its own member, so "DARTEL (SPM12)" names two and keeps its
#: words. The warp has the members of the coregistration transform and reads the same wordings.
NORMALIZATION_METHOD: dict[str, list[str]] = {
    "fnirt": ["FNIRT"],
    "ants_syn": ["ANTs SyN", "SyN"],
    "ants": ["ANTs"],
    "spm_normalise": ["SPM normalise", "SPM normalize", "SPM"],
    "dartel": ["DARTEL"],
    "other": [],
}
NORMALIZATION_WARP: dict[str, list[str]] = {
    member: list(aliases) for member, aliases in COREG_TRANSFORM.items()
}
DISTORTION_SOURCE: dict[str, list[str]] = {
    "susceptibility_fieldmap": [
        "field map",
        "fieldmap",
        "field-map",
        "susceptibility",
        "B0",
        # D2b (2026-11-25): hagler_2019's text layer prints the token split, "B 0 distortions"
        "B 0",
        "phase difference",
        "spin echo",
        # item 3 (2026-10-28): "magnetic field inhomogeneit*" -- both word forms, and the bare
        # "field inhomogeneit*" a paper writes without "magnetic"
        "magnetic field inhomogeneity",
        "magnetic field inhomogeneities",
        "field inhomogeneity",
        "field inhomogeneities",
    ],
    "gradient_nonlinearity": [
        "gradient nonlinearity",
        "gradient non-linearity",
        "gradient distortion",
        "gradient nonlinearities",
    ],
    "fieldmap_less": ["fieldmap-less", "field map-less", "fieldmapless", "SyN-based"],
}
#: 2026-11-03 (the author's ruling): the method FAMILY, separate from the program (DISTORTION_TOOL).
#: Case one's Hagler et al. (2019) states "the same reversing polarity method"; a tool name returned
#: for it was rejected by the value-in-quote check in every draw.
DISTORTION_METHOD: dict[str, list[str]] = {
    "reverse_phase_encoding": [
        "reverse_phase_encoding",
        "reversing polarity",
        "reversed polarity",
        "reverse polarity",
        "opposite phase-encoding",
        "opposite phase encoding",
        "reverse phase-encoding",
        "reversed phase-encoding",
        "reverse phase encoding",
        "blip-up/blip-down",
        "blip up/blip down",
        "blip-up blip-down",
    ],
    "fieldmap": ["fieldmap", "field map", "field-map", "phase difference", "phase-difference"],
    # 2026-11-03 (the author's ruling): case one's "Images are next corrected for distortions due
    # to gradient nonlinearities", which the model had returned as "other"
    "gradient_nonlinearity_correction": [
        "gradient_nonlinearity_correction",
        "gradient nonlinearities",
        "gradient nonlinearity distortions",
    ],
    # schema 0.8.0 (C9, 2026-11-25): the family that uses no field map. The member has no alias
    # on this field. The source field's four aliases were tried here, and each review of the step
    # showed a wrong member for one: "SyN-based" also met SyN used for normalization ("fieldmap
    # unwarping followed by SyN-based registration" lost its fieldmap); "fieldmapless" swallowed
    # a fieldmap named beside it, by the resolver's older prefix rule; and the two hyphenated
    # spellings also read "field map less than ideal", since a separator is a separator to the
    # alias table. It is reached by its token and by a rule that reads a whole item (TERM_RULES).
    # The block on fieldmap stays, for every "-less" and "-free" form inside a longer wording.
    "fieldmap_less": [],
    "other": [],
}
#: The families the extractor may resolve a method to (2026-11-03). The schema's DistortionMethod also
#: keeps the five program members so a 0.6.0 document stays valid; a new extraction never resolves to
#: them, so a program name returned as the method stays unrecognized (and its quote must hold it).
DistortionFamily = Literal[
    "reverse_phase_encoding",
    "fieldmap",
    "gradient_nonlinearity_correction",
    "fieldmap_less",  # schema 0.8.0 (C9, 2026-11-25)
    "other",
]
#: The program (2026-11-03): the members the 0.6.0 method table held.
DISTORTION_TOOL: dict[str, list[str]] = {
    "topup": ["topup", "TOPUP"],
    "fugue": ["FUGUE"],
    "gradunwarp": ["gradunwarp", "gradient_unwarp", "gradient unwarp"],
    "sdc_fieldmapless": ["SyN", "fieldmap-less"],
    "other": [],
}
#: Members a vocabulary keeps so that stored documents stay valid, which the prompt no longer offers
#: (0.8.1, 2026-12-08: the intensity target is the image corrected, not the artifact).
NOT_OFFERED: dict[str, tuple[str, ...]] = {
    "intensity_correction_target": ("bias_field", "interleaved_slice"),
}
INTENSITY_TARGET: dict[str, list[str]] = {
    # 0.8.1 (2026-12-08, the author: "Intensity target = image"): the target is the image corrected.
    # The artifact members are kept for stored documents and have no aliases; the new members have
    # none either (the model reads the words).
    "bias_field": [],
    "interleaved_slice": [],
    "structural": [],
    "functional": [],
}
INTENSITY_METHOD: dict[str, list[str]] = {
    # D2c (2026-11-25, the author's ruling C10): "N3" is no alias of n4. N3 is another algorithm
    # (the one FreeSurfer's nu_correct runs), and a method field names the tool (C3). The term
    # stays in the paper's words until the vocabulary holds a member for it.
    "n4": ["N4", "N4BiasFieldCorrection"],
    "fast_bias": ["FAST"],
    "other": [],
}
SMOOTHING_METHOD: dict[str, list[str]] = {
    "fsl_susan": ["SUSAN"],
    "fsl_fslmaths": ["fslmaths"],
    "spm_smooth": ["SPM smooth", "SPM"],
    "afni_3dmerge": ["3dmerge"],
    "afni_3dblurtofwhm": ["3dBlurToFWHM"],
    "workbench": ["Workbench", "wb_command"],
    "other": [],
}
SMOOTHING_KERNEL: dict[str, list[str]] = {"gaussian": ["Gaussian"], "other": []}
SMOOTHING_APPROACH: dict[str, list[str]] = {
    "fixed_kernel": ["fixed kernel", "fixed"],
    "iterate_to_fwhm": ["iterative", "iteratively", "until", "3dBlurToFWHM", "to a final"],
}
SMOOTHING_SPACE: dict[str, list[str]] = {
    "native_volume": [
        "native volume",
        "native space",
        "subject space",
        "functional space",
        "individual space",
    ],
    "native_surface": ["native surface"],
    "mni_volume": ["MNI", "MNI volume", "standard space", "template space", "Talairach"],
    # item 3 (2026-10-28), found by the replay: the bare alias "surface" resolved weber's exact
    # member "native_surface" to template_surface (the underscore kept "native surface" from
    # matching). Removed; the specific forms remain.
    "template_surface": [
        "fsaverage",
        "fsLR",
        "fs_LR",
        "template surface",
        "grayordinate",
        "cortical surface",
    ],
}


FILTER_TYPE: dict[str, list[str]] = {
    "butterworth": ["Butterworth"],
    "fir": ["FIR", "finite impulse response"],
    "iir": ["IIR", "infinite impulse response"],
    "ideal_fft": ["ideal", "FFT", "Fourier", "3dBandpass", "3dTproject"],
    "chebyshev": ["Chebyshev"],
    "other": [],
}
#: fix 5 (2026-11-05, after stress_v1): the band's shape, asked apart from the filter's design.
PASS_TYPE: dict[str, list[str]] = {
    "high_pass": ["high-pass", "highpass", "high pass", "high-passed", "high-pass filtered"],
    "low_pass": ["low-pass", "lowpass", "low pass", "low-passed", "low-pass filtered"],
    "band_pass": ["band-pass", "bandpass", "band pass", "band-passed", "band-pass filtered"],
}
FILTER_RELATIVE: dict[str, list[str]] = {
    "before": ["before regression", "prior to regression", "before nuisance", "prior to nuisance"],
    "after": ["after regression", "following regression", "after nuisance", "following nuisance"],
    "simultaneous": [
        "simultaneously",
        "in the same regression",
        "same model",
        "3dTproject",
        "together with the nuisance",
    ],
}


def _spec(
    call: Literal["T", "S"],
    attr: str,
    kind: str,
    field_id: str,
    value_kind: ValueKind,
    literal_type: Any = None,
    synonyms: dict[str, list[str]] | None = None,
    underspecified: list[str] | None = None,
) -> CoverageFieldSpec:
    t: Any
    if value_kind == "term":
        t = SpecifiedTerm[literal_type]
    elif value_kind == "term_list":
        t = list[SpecifiedTerm[literal_type]]
    elif value_kind == "number":
        t = float
    elif value_kind == "number_list":
        t = list[float]
    elif value_kind == "int":
        t = int
    elif value_kind == "bool":
        t = bool
    elif value_kind == "band":
        t = tuple[float | None, float | None]
    else:
        t = str
    return CoverageFieldSpec(
        call, attr, kind, field_id, value_kind, literal_type, t, synonyms, underspecified
    )


#: Call T, in response-model order. ``performed`` first on every kind (R2).
CALL_T_SPECS: tuple[CoverageFieldSpec, ...] = (
    _spec("T", "t1_performed", "nonsteadystate_removal", "performed", "bool"),
    _spec("T", "t1_n_discarded", "nonsteadystate_removal", "n_nonsteadystate_discarded", "int"),
    _spec("T", "stc_performed", "slice_time_correction", "performed", "bool"),
    _spec(
        "T", "stc_method", "slice_time_correction", "method", "term", SliceTimingMethod, STC_METHOD
    ),
    _spec(
        "T",
        "stc_relative_to_motion_correction",
        "slice_time_correction",
        "relative_to_motion_correction",
        "term",
        SliceTimingRelativeToMC,
        STC_RELATIVE,
    ),
    _spec(
        "T",
        "stc_reference",
        "slice_time_correction",
        "reference",
        "term",
        SliceTimingReference,
        STC_REFERENCE,
    ),
    _spec(
        "T",
        "stc_interpolation",
        "slice_time_correction",
        "interpolation",
        "term",
        SliceTimingInterpolation,
        _INTERPOLATION,
    ),
    _spec("T", "stc_interpolation_order", "slice_time_correction", "interpolation_order", "int"),
    _spec("T", "despike_performed", "despike", "performed", "bool"),
    _spec("T", "despike_method", "despike", "method", "term", DespikeMethod, DESPIKE_METHOD),
    _spec("T", "despike_threshold", "despike", "threshold", "number"),
    _spec("T", "scrub_performed", "scrub", "performed", "bool"),
    _spec("T", "scrub_method", "scrub", "method", "term", ScrubMethod, SCRUB_METHOD),
    _spec(
        "T", "scrub_criterion", "scrub", "criterion", "term_list", ScrubCriterion, SCRUB_CRITERION
    ),
    # schema 0.8.0 (C9): a list of thresholds. Until D4 the prompt line asked for one number,
    # which was read into a one-item list. Since D4 (2026-11-26) the line asks for the numbers
    # the text states for the criteria, separated by semicolons, and each is read
    _spec("T", "scrub_threshold", "scrub", "threshold", "number_list"),
    _spec(
        "T",
        "scrub_remediation",
        "scrub",
        "remediation",
        "term",
        ScrubRemediation,
        SCRUB_REMEDIATION,
    ),
    _spec(
        "T",
        "scrub_interpolation_method",
        "scrub",
        "interpolation_method",
        "term",
        ScrubInterpolationMethod,
        SCRUB_INTERPOLATION,
    ),
    _spec("T", "ica_performed", "ica_denoise", "performed", "bool"),
    _spec("T", "ica_method", "ica_denoise", "method", "term_list", ICADenoiseMethod, ICA_METHOD),
    _spec("T", "ica_training_set", "ica_denoise", "training_set", "text"),
    _spec("T", "ica_threshold", "ica_denoise", "threshold", "number"),
    _spec("T", "ica_aggressive", "ica_denoise", "aggressive", "bool"),
    _spec("T", "compcor_performed", "compcor", "performed", "bool"),
    _spec(
        "T",
        "compcor_variant",
        "compcor",
        "variant",
        "term_list",
        CompCorVariant,
        COMPCOR_VARIANT,
        COMPCOR_UNDERSPECIFIED,
    ),
    _spec("T", "compcor_n_components", "compcor", "n_components", "int"),
    _spec("T", "compcor_variance_threshold", "compcor", "variance_threshold", "number"),
    _spec("T", "compcor_mask_source", "compcor", "mask_source", "text"),
    _spec("T", "nuisance_performed", "nuisance_regression", "performed", "bool"),
    _spec(
        "T",
        "nuisance_method",
        "nuisance_regression",
        "method",
        "term",
        NuisanceRegressionMethod,
        NUISANCE_METHOD,
    ),
    _spec("T", "nuisance_regressor_list", "nuisance_regression", "regressor_list", "text"),
    _spec(
        "T",
        "nuisance_motion_expansion",
        "nuisance_regression",
        "motion_expansion",
        "term",
        MotionExpansion,
        MOTION_EXPANSION,
    ),
    _spec(
        "T",
        "nuisance_tissue_regressors",
        "nuisance_regression",
        "tissue_regressors",
        "term_list",
        TissueRegressor,
        TISSUE_REGRESSOR,
    ),
    _spec("T", "nuisance_tissue_definition", "nuisance_regression", "tissue_definition", "text"),
    _spec(
        "T",
        "nuisance_tissue_signal_definition",
        "nuisance_regression",
        "tissue_signal_definition",
        "text",
    ),
    _spec(
        "T",
        "nuisance_physio_regressors",
        "nuisance_regression",
        "physio_regressors",
        "term_list",
        PhysioRegressor,
        PHYSIO_REGRESSOR,
    ),
    _spec("T", "nuisance_physio_n_regressors", "nuisance_regression", "physio_n_regressors", "int"),
    _spec("T", "nuisance_detrend", "nuisance_regression", "detrend", "term", Detrend, DETREND),
    _spec(
        "T", "nuisance_filtering_integrated", "nuisance_regression", "filtering_integrated", "bool"
    ),
)

#: report v2 §1a (2026-10-29): temporal filtering on call T, beyond COBIDAS. The band is the canonical
#: ``effective_band_hz``; low_hz/high_hz stay untargeted so the spec's band-consistency validator can
#: never be tripped by the extractor. 2026-12-24 (the author: "Fix the cutoffs"): a cutoff in another
#: unit than Hz is ``cutoff``, in the paper's words.
CALL_T_SPECS = (
    *CALL_T_SPECS,
    _spec("T", "filter_performed", "temporal_filtering", "performed", "bool"),
    _spec("T", "filter_band_hz", "temporal_filtering", "effective_band_hz", "band"),
    _spec("T", "filter_cutoff", "temporal_filtering", "cutoff", "text"),
    _spec(
        "T",
        "filter_type",
        "temporal_filtering",
        "filter_type",
        "term",
        TemporalFilterType,
        FILTER_TYPE,
    ),
    _spec(
        "T",
        "filter_pass_type",
        "temporal_filtering",
        "pass_type",
        "term",
        TemporalPassType,
        PASS_TYPE,
    ),
    _spec("T", "filter_order", "temporal_filtering", "order", "int"),
    _spec(
        "T",
        "filter_relative_to_regression",
        "temporal_filtering",
        "relative_to_regression",
        "term",
        TemporalFilteringRelativeToRegression,
        FILTER_RELATIVE,
    ),
    _spec("T", "filter_applied_to", "temporal_filtering", "applied_to", "text"),
)

#: Call S, in response-model order.
CALL_S_SPECS: tuple[CoverageFieldSpec, ...] = (
    _spec("S", "brain_extraction_performed", "brain_extraction", "performed", "bool"),
    _spec(
        "S",
        "brain_extraction_method",
        "brain_extraction",
        "method",
        "term",
        BrainExtractionMethod,
        BRAIN_EXTRACTION_METHOD,
    ),
    _spec("S", "brain_extraction_parameters", "brain_extraction", "parameters", "text"),
    _spec("S", "brain_extraction_manual_edits", "brain_extraction", "manual_edits", "bool"),
    _spec("S", "segmentation_performed", "segmentation", "performed", "bool"),
    _spec(
        "S",
        "segmentation_method",
        "segmentation",
        "method",
        "term",
        SegmentationMethod,
        SEGMENTATION_METHOD,
    ),
    _spec(
        "S",
        "segmentation_tissue_classes",
        "segmentation",
        "tissue_classes",
        "term_list",
        TissueClass,
        TISSUE_CLASS,
    ),
    _spec("S", "coregistration_performed", "coregistration", "performed", "bool"),
    _spec(
        "S",
        "coregistration_method",
        "coregistration",
        "method",
        "term",
        CoregistrationMethod,
        COREG_METHOD,
    ),
    _spec(
        "S",
        "coregistration_transform",
        "coregistration",
        "transform",
        "term",
        CoregistrationTransform,
        COREG_TRANSFORM,
    ),
    _spec(
        "S",
        "coregistration_nonlinear_transform_type",
        "coregistration",
        "nonlinear_transform_type",
        "text",
    ),
    _spec(
        "S",
        "coregistration_cost_function",
        "coregistration",
        "cost_function",
        "term",
        CoregistrationCostFunction,
        COREG_COST,
    ),
    _spec(
        "S",
        "coregistration_interpolation",
        "coregistration",
        "interpolation",
        "term",
        CoregistrationInterpolation,
        _INTERPOLATION_OTHER,
    ),
    # D4 (2026-11-26, B2): spatial normalization's method and warp. The kind has no
    # ``performed`` field, and its target space and resolution are asked by the shared call
    _spec(
        "S",
        "normalization_method",
        "spatial_normalization",
        "method",
        "term",
        SpatialNormalizationMethod,
        NORMALIZATION_METHOD,
    ),
    _spec(
        "S",
        "normalization_warp",
        "spatial_normalization",
        "warp",
        "term",
        WarpType,
        NORMALIZATION_WARP,
    ),
    _spec("S", "distortion_performed", "distortion_correction", "performed", "bool"),
    _spec(
        "S",
        "distortion_source",
        "distortion_correction",
        "source",
        "term_list",
        DistortionSource,
        DISTORTION_SOURCE,
    ),
    _spec(
        "S",
        "distortion_method",
        "distortion_correction",
        "method",
        "term_list",
        DistortionFamily,
        DISTORTION_METHOD,
    ),
    _spec(
        "S",
        "distortion_tool",
        "distortion_correction",
        "tool",
        "term_list",
        DistortionTool,
        DISTORTION_TOOL,
    ),
    _spec("S", "intensity_correction_performed", "intensity_correction", "performed", "bool"),
    _spec(
        "S",
        "intensity_correction_target",
        "intensity_correction",
        "target",
        "term",
        IntensityCorrectionTarget,
        INTENSITY_TARGET,
    ),
    _spec(
        "S",
        "intensity_correction_method",
        "intensity_correction",
        "method",
        "term",
        IntensityCorrectionMethod,
        INTENSITY_METHOD,
    ),
    _spec("S", "smoothing_performed", "spatial_smoothing", "performed", "bool"),
    _spec(
        "S",
        "smoothing_method",
        "spatial_smoothing",
        "method",
        "term",
        SmoothingMethod,
        SMOOTHING_METHOD,
    ),
    _spec("S", "smoothing_fwhm_mm", "spatial_smoothing", "fwhm_mm", "number"),
    _spec(
        "S",
        "smoothing_kernel_type",
        "spatial_smoothing",
        "kernel_type",
        "term",
        SmoothingKernelType,
        SMOOTHING_KERNEL,
    ),
    _spec(
        "S",
        "smoothing_approach",
        "spatial_smoothing",
        "approach",
        "term",
        SmoothingApproach,
        SMOOTHING_APPROACH,
    ),
    _spec(
        "S",
        "smoothing_space",
        "spatial_smoothing",
        "space",
        "term",
        SmoothingSpace,
        SMOOTHING_SPACE,
    ),
)

COVERAGE_SPECS: tuple[CoverageFieldSpec, ...] = CALL_T_SPECS + CALL_S_SPECS

#: The record-level multiple_pipelines / pipeline_variant_count specs (the author's item 5,
#: 2026-10-28; moved to the checking pass 2026-10-29) are gone (2026-11-11, DESIGN_applies_to.md
#: fork F1): whether a paper has variants is read off its values. A stored record keeps its answer.

#: The FROZEN per-step phrase lists for ``performed`` (2026-10-28, the author's item 2,
#: DESIGN_coverage_expansion.md B14): a ``performed`` quote must contain one of its step's phrases
#: (token-run matched, word form tolerated) or the cell is unverifiable. Written from D.3's wording
#: and the corpus's own sentences in coverage_v1 (the contaminated sixteen only: four phrases were
#: added after the replay surfaced vanderwal's "dropped", weber's hyphenated "slice-time", gordon's
#: "partialling out" and mueller's "removing the effects"), then frozen: the pin test holds the sha256
#: of this table, and a change here is a dated vintage event. Fitted to those sentences; said so.
PERFORMED_PHRASES: dict[str, tuple[str, ...]] = {
    "nonsteadystate_removal": (
        "discarded",
        "discard",
        "removed",
        "removal",
        "dummy",
        "initial volumes",
        "first volumes",
        "steady state",
        "steady-state",
        "equilibration",
        "equilibrium",
        "saturation",
        "first minute",
        "dropped",
        "seconds were",
    ),
    "slice_time_correction": (
        "slice timing",
        "slice-timing",
        "slice time",
        "slice-time",
        "slice acquisition",
        "acquisition timing",
        "timing among image slices",
        "temporally align",
        "slicetimer",
        "3dTshift",
        "slice time correction",
        "slicetime",
        "slice-time correction",
    ),
    "despike": ("despiking", "despiked", "despike", "de-spiking", "spikes", "spike", "3dDespike"),
    "scrub": (
        "scrubbing",
        "scrubbed",
        "scrub",
        "censoring",
        "censored",
        "censor",
        "framewise",
        "frame-wise",
        "motion outlier",
        "volumes were removed",
        "volumes were excluded",
        "frames",
        "DVARS",
        "interpolated",
        "motion censoring",
    ),
    "ica_denoise": ("ICA", "AROMA", "FIX", "independent component", "independent components"),
    "compcor": ("CompCor", "aCompCor", "tCompCor", "principal component", "PCA", "components"),
    "nuisance_regression": (
        "regressed",
        "regression",
        "regress",
        "regressors",
        "regressor",
        "nuisance",
        "confound",
        "confounds",
        "covariates",
        "covariate",
        "partialling out",
        "partialled out",
        "physiological noise",
        "removing the effects",
        # 2026-11-02, the author's queued fix, DECLARED FITTED: added after shen_2013 (one of the
        # two unseen papers of 2026-10-29) rendered its regression sentence unverifiable -- shen is
        # contaminated for this table from here on. "orthogonalized" covers "orthogonalised" and
        # "orthogonalization" through the word-form matcher; bare "orthogonal" is NOT matched (an
        # orthogonal design is not a regression). The "regressed out" family already matched
        # through "regressed"/"regress" before this entry; listed so the family is explicit.
        "orthogonalized",
        "orthogonalised",
        "orthogonalization",
        "regressed out",
        "regressing out",
    ),
    "brain_extraction": (
        "skull",
        "skull-stripped",
        "skull stripping",
        "brain extraction",
        "brain-extracted",
        "brain extracted",
        "brain mask",
        "BET",
        "3dSkullStrip",
        "non-brain",
        "nonbrain",
        "extracted the brain",
        "brain extraction tool",
    ),
    "segmentation": (
        "segmented",
        "segmentation",
        "segment",
        "tissue class",
        "tissue classes",
        "tissue probability",
        "gray matter",
        "grey matter",
        "white matter",
        "CSF",
        "cerebrospinal fluid",
        "tissue priors",
        "tissue segmentation",
    ),
    "coregistration": (
        "coregistration",
        "coregistered",
        "co-registration",
        "co-registered",
        "registered",
        "registration",
        "aligned",
        "alignment",
        "BBR",
        "boundary-based",
        "boundary based",
        "FLIRT",
        "bbregister",
    ),
    "distortion_correction": (
        "distortion",
        "distortions",
        "field map",
        "fieldmap",
        "field-map",
        "unwarping",
        "unwarped",
        "unwarp",
        "topup",
        "susceptibility",
        "gradient nonlinearity",
        "gradient nonlinearities",
        "gradient non-linearity",
        "B0",
        "inhomogeneities",
        "inhomogeneity",
    ),
    "intensity_correction": (
        "bias",
        "bias field",
        "bias-field",
        "inhomogeneity",
        "inhomogeneities",
        "intensity correction",
        "non-uniformity",
        "nonuniformity",
        "N4",
        "N3",
        "odd and even",
        "interleaved",
        "intensity normalization of the structural",
    ),
    # report v2 §1a (2026-10-29), added with the step; the table's hash re-pinned with a dated note.
    "temporal_filtering": (
        "filtered",
        "filtering",
        "filter",
        "band-pass",
        "bandpass",
        "band pass",
        "high-pass",
        "highpass",
        "high pass",
        "low-pass",
        "lowpass",
        "low pass",
        "Butterworth",
        "passband",
    ),
    "spatial_smoothing": (
        "smoothed",
        "smoothing",
        "smooth",
        "FWHM",
        "kernel",
        "blurred",
        "blurring",
        "blur",
    ),
}
PERFORMED_PHRASES_SHA256: str = hashlib.sha256(
    json.dumps(PERFORMED_PHRASES, sort_keys=True).encode("utf-8")
).hexdigest()

#: Dotted id -> (synonyms, underspecified) for every term and term_list field: the one table both
#: resolution and the quote-support check read (R3: "alias table for Literals").
COVERAGE_SUPPORT_TABLES: dict[str, tuple[dict[str, list[str]], list[str] | None]] = {
    s.dotted: (s.synonyms or {}, s.underspecified)
    for s in COVERAGE_SPECS
    if s.value_kind in ("term", "term_list")
}
COVERAGE_NUMERIC_FIELDS: frozenset[str] = frozenset(
    s.dotted for s in COVERAGE_SPECS if s.value_kind in ("number", "int")
)
#: Each number of the list digit-exact in the quote (schema 0.8.0).
COVERAGE_NUMBER_LIST_FIELDS: frozenset[str] = frozenset(
    s.dotted for s in COVERAGE_SPECS if s.value_kind == "number_list"
)
COVERAGE_TEXT_FIELDS: frozenset[str] = frozenset(
    s.dotted for s in COVERAGE_SPECS if s.value_kind == "text"
)
COVERAGE_LIST_FIELDS: frozenset[str] = frozenset(
    s.dotted for s in COVERAGE_SPECS if s.value_kind == "term_list"
)
COVERAGE_BOOL_FIELDS: frozenset[str] = frozenset(
    s.dotted for s in COVERAGE_SPECS if s.value_kind == "bool"
)

#: kind -> its specs, in order (``performed`` first on every kind that has one).
SPECS_BY_KIND: dict[str, tuple[CoverageFieldSpec, ...]] = {
    kind: tuple(s for s in COVERAGE_SPECS if s.kind == kind) for kind in COVERAGE_KINDS
}

#: report v2 §1a: band fields (every stated edge digit-exact in the quote).
COVERAGE_BAND_FIELDS: frozenset[str] = frozenset(
    s.dotted for s in COVERAGE_SPECS if s.value_kind == "band"
)


# ---------------------------------------------------------------------------
# The vocabulary as a whole: 37 coverage fields (35 until D4 added the method and the warp of
# spatial normalization, 2026-11-26) and the 4 fields of the shared call (D2b, 2026-11-25)
# ---------------------------------------------------------------------------

#: The four vocabulary fields of the shared call: dotted path -> the bare field id that keys
#: ``synonym_resolver.SYNONYMS_BY_FIELD``. ``extractor._FIELD_SPECS`` holds the same pairs;
#: tests/test_resolver_d2b.py checks that the two agree.
SHARED_VOCABULARY_FIELDS: dict[str, str] = {
    "spatial_normalization.target_space": "target_space",
    "surface_projection.surface_registration": "surface_registration",
    "surface_projection.target_surface": "target_surface",
    "intensity_normalization.convention": "convention",
}


def vocabulary_table(dotted: str) -> tuple[dict[str, list[str]], list[str] | None] | None:
    """The alias table and the family (underspecified) list of a vocabulary field, or None for a
    field that has no table: a number, free text, the motion phrase (read by the resolution call),
    temporal_standardization.method (exact members only)."""
    if dotted in COVERAGE_SUPPORT_TABLES:
        synonyms, underspecified = COVERAGE_SUPPORT_TABLES[dotted]
        return (synonyms, underspecified) if synonyms else None
    field_id = SHARED_VOCABULARY_FIELDS.get(dotted)
    return SYNONYMS_BY_FIELD.get(field_id) if field_id else None


def resolve_shared(
    dotted: str, words: str, value_context: float | None = None
) -> SynonymResolution:
    """A term of one of the shared call's four fields against its table, then against the
    field's blocks (D2c, 2026-11-25). Until then these fields read no rule: the three
    wrong-member matches the D1 sweep found on them ("MSM folding-based registration", "MNI152
    2009c symmetric", "fsaverage_sym") could not be stopped. A blocked member leaves the term
    unresolved, in the paper's words; a family term in those words still says which family, so
    the family list is read again. The extractor and its two mirror scripts all resolve these
    fields here."""
    synonyms, underspecified = SYNONYMS_BY_FIELD[SHARED_VOCABULARY_FIELDS[dotted]]
    resolution = resolve_to_literal(words, synonyms, underspecified, value_context)
    rules = TERM_RULES.get(dotted)
    blocks = rules.block.get(resolution.resolved or "", ()) if rules else ()
    if any(rule_hits(p, words) for p in blocks):
        return resolve_to_literal(words, {}, underspecified)
    return resolution


def rule_hits(pattern: str, words: str) -> bool:
    """Whether a TERM_RULES pattern occurs in the words: as written, as repaired (a ligature, a
    Unicode hyphen, a soft hyphen inside a word), or with a word that a line break split put back
    together ("deriva-", newline, "tives"). These are the readings the alias table matches on."""
    repaired = repair_text(words)
    return any(
        re.search(pattern, text, re.IGNORECASE)
        for text in (words, repaired, _rejoin_line_wraps(repaired))
    )


def alias_alone_refused(
    dotted: str, member: str, words: str, synonyms: dict[str, list[str]]
) -> bool:
    """D4 (2026-11-26, the author's ruling C12): whether the alias table may NOT resolve the
    words to ``member``, because nothing names the member in them but an alias that resolves
    only as the whole wording (``TermRules.alone``), and the words are more than that alias.

    Another alias of the member in the words resolves it as before ("SPM coregister", "SPM8
    unified segmentation"): the question is asked of the member's other aliases with the
    table's own matcher."""
    rules = TERM_RULES.get(dotted)
    alone = rules.alone.get(member, ()) if rules else ()
    if not alone:
        return False
    others = [alias for alias in synonyms.get(member, []) if alias not in alone]
    if member in members_named(words, {member: others}):
        return False
    return not alias_is_whole_wording(dotted, member, words)


def alias_is_whole_wording(dotted: str, member: str, words: str) -> bool:
    """Whether an alias of ``member`` that resolves only as the whole wording
    (``TermRules.alone``) is the whole wording here, in its frame (:func:`_alone_frame`)."""
    rules = TERM_RULES.get(dotted)
    alone = rules.alone.get(member, ()) if rules else ()
    return any(rule_hits(_alone_frame(alias), words) for alias in alone)


def table_reading(
    dotted: str, words: str, synonyms: dict[str, list[str]], underspecified: list[str] | None
) -> tuple[SynonymResolution, str | None]:
    """The alias table's reading of the words and, where the table resolves them to a member,
    what keeps that member from the term, if anything. One function for the resolver
    (extractor._resolve_term) and for the quote check (:func:`member_the_alone_rule_stops`).
    Three things can:

    - ``"block"``: a block of the field keeps the member off these words;
    - ``"named"``: a rule finds another member named beside it (D2b: an SPM release);
    - ``"alone"`` (D4, C12): nothing names the member in the words but an alias that resolves
      only as the whole wording, and the words are more than that alias
      (:func:`alias_alone_refused`).

    The third is asked after the other two, so it says that the table gave this member until
    C12 and that C12 alone keeps it from the term now."""
    resolution = resolve_to_literal(words, synonyms, underspecified, None)
    if resolution.status != "resolved":
        return resolution, None
    member = resolution.resolved or ""
    rules = TERM_RULES.get(dotted)
    if rules and any(rule_hits(p, words) for p in rules.block.get(member, ())):
        return resolution, "block"
    if rules_name(dotted, words) - {resolution.resolved}:
        return resolution, "named"
    if alias_alone_refused(dotted, member, words, synonyms):
        return resolution, "alone"
    return resolution, None


def member_the_alone_rule_stops(dotted: str, words: str) -> str | None:
    """D4 (2026-11-26, the author's ruling C12): the member the alias table gave these words
    until the alias that names it resolved only as the whole wording ("CONN toolbox (SPM)",
    "run in SPM 12"). None for every other wording: one the table never resolved (another
    member of the field named beside SPM: "FLIRT (SPM)" on the coregistration method; a
    release inside a longer wording: "CAT12 (SPM12)"; a blocked form), and one the table
    resolves still (the member's own token, a wording a rule resolves, the alias as the whole
    wording). The form "other (phrase)", which the resolver reads before it reads the table,
    is not asked here: the stored words of such a term are the phrase.

    The quote check reads it (quote_support.stopped_wording_named). C12 gives up the member
    of such a wording and not its value, so its quote is read as it was while the alias
    resolved it: a name of that member in the quote supports the value. The fourth build of D4
    asked this of every wording in which a rule finds a member NAMED; that also kept "FLIRT
    (SPM)" on the coregistration method and "CAT12 (SPM12)" on a quote that names only SPM,
    two wordings the table never resolved (its review)."""
    table = COVERAGE_SUPPORT_TABLES.get(dotted)
    if not table or words in table[0] or rules_resolve(dotted, words):
        return None
    resolution, stopped = table_reading(dotted, words, *table)
    return resolution.resolved if stopped == "alone" else None


def block_refuses(dotted: str, member: str, words: str) -> bool:
    """Whether a block of the field keeps ``member`` off these words (``TermRules.block``). D4
    (2026-11-26): the question the extractor asks about a member the MODEL returns for a term
    (C22), and about a quote that is to support a member whose term is not in it
    (quote_support.term_from_quote). The alias table's own readers ask it in place, as before."""
    rules = TERM_RULES.get(dotted)
    return rules is not None and any(rule_hits(p, words) for p in rules.block.get(member, ()))


#: Names of a FAMILY whose members the vocabulary holds, read for the report's note (B11). A
#: term that holds one says which family and not which member ("fs_LR" with no density, "MSM"
#: with no variant, "CompCor" with no kind), so the report does not call it outside the
#: vocabulary. This table resolves nothing.
#:
#: D2c (2026-11-25, the author's ruling C13): the five families are now underspecified terms of
#: their tables as well, as "MNI" is (the lists of synonym_resolver, and COMPCOR_UNDERSPECIFIED
#: here). That gives their terms the resolution status "underspecified". A family list is read
#: as a plain substring, so it covers nearly every term this table reads, and a name glued to
#: more text besides ("fs_LR32k", "MSMv3"): such a term is a family term now and no longer
#: carries the note. The table stays for the wordings it alone reads, since it folds the
#: separators and reads whole words: "fs  LR" with two spaces,
#: "Montreal-Neurological-Institute". tests/test_resolver_d2c.py checks that every name here
#: holds a family term of its field.
FAMILY_NAMES: dict[str, tuple[str, ...]] = {
    "surface_projection.target_surface": ("fsLR", "fs_LR"),
    "surface_projection.surface_registration": ("MSM",),
    "compcor.variant": ("CompCor",),
    "spatial_normalization.target_space": ("Montreal Neurological Institute", "ICBM", "ICBM152"),
}
#: schema 0.8.0 (2026-11-25): the words of the two whole-wording rules, read for the report's
#: note only (B11). 12param and global_signal have no alias, so a term that says more than their
#: rule allows holds no name of theirs ("12 realignment parameters (Power et al., 2014)", "six
#: regressors and their derivatives (no GSR)", "average signal change"). Each entry is a word of
#: the rule's own closed lists: the derivative (a plural is read with its singular), the count of
#: twelve with each motion word or as the model's name, the average signal. A term that holds one
#: is about a member the vocabulary holds, and the note stays off it. Resolution is untouched;
#: unlike a family name, an entry may itself be a whole wording the rule resolves ("12P").
_TWELVE_HEADS = ("motion", "head motion", "headmotion", "realignment", "movement", "parameter")
RULE_WORDS: dict[str, tuple[str, ...]] = {
    "nuisance_regression.motion_expansion": (
        "derivative",
        "derivate",
        "derivation",
        "deriv",
        *(f"{count} {word}" for count in ("12", "twelve") for word in _TWELVE_HEADS),
        "12P",
    ),
    "scrub.criterion": ("average signal",),
}


def rules_resolve(dotted: str, words: str) -> list[str]:
    """The members the field's ``require_all`` rules resolve these words to, in the rules' order:
    every pattern of the member occurs, and none of the member's own ``block`` patterns does (a
    rule may not hand over what a block refuses). The resolver takes the first."""
    rules = TERM_RULES.get(dotted)
    if not rules:
        return []
    return [
        member
        for member, patterns in rules.require_all.items()
        if all(rule_hits(p, words) for p in patterns)
        and not any(rule_hits(p, words) for p in rules.block.get(member, ()))
    ]


def rules_name(dotted: str, words: str) -> set[str]:
    """The members the field's ``named_by`` rules find in the words (an SPM release)."""
    rules = TERM_RULES.get(dotted)
    if not rules:
        return set()
    return {
        member
        for member, patterns in rules.named_by.items()
        if any(rule_hits(p, words) for p in patterns)
    }


def names_no_member(dotted: str, words: str) -> bool:
    """True when nothing of today's vocabulary occurs in these words (B11): the field has a table,
    and the words hold no alias, no member token, no wording a field rule resolves or names, no
    family term, no family name (:data:`FAMILY_NAMES`) and no word of a whole-wording rule
    (:data:`RULE_WORDS`).

    False for a field with no table. False whenever a member is named, even when the words stay
    unresolved: two members named ("FLIRT and bbregister": ambiguous), a member a rule blocks
    ("native cortical surface" names template_surface's alias, and the field holds native_surface),
    a member token in another case ("Friston24", "Native Volume"), a release inside a longer
    wording ("CONN toolbox (SPM12)"), a record an older resolver left unresolved. The report makes
    a claim about the vocabulary, so it is made only where no part of the words is a name the
    vocabulary knows. An alias gated on a value ("grand mean@10000") counts whatever the value is.

    A member's own token counts inside a longer wording as an alias does, with two exceptions that
    count only as the whole wording: the catch-all "other" and a one-letter token (CompCor's "a"),
    which are ordinary words inside a sentence ("ROBEX and other tools", "a custom method")."""
    table = vocabulary_table(dotted)
    if table is None:
        return False
    synonyms, underspecified = table
    # every member is a key of its table, except "other" on the four shared fields
    members = {*synonyms, *(["other"] if dotted in SHARED_VOCABULARY_FIELDS else [])}
    whole = _fold_separators(repair_text(words).lower()).strip(" .,;:()[]\"'")
    if whole in {_fold_separators(m.lower()) for m in members}:
        return False
    names = {
        member: [
            *(a.rpartition("@")[0] if "@" in a else a for a in aliases),
            *([member] if member != "other" and len(member) > 1 else []),
        ]
        for member, aliases in synonyms.items()
    }
    if rules_resolve(dotted, words):
        return False
    if rules_name(dotted, words):
        return False
    known = {
        "(family)": list(FAMILY_NAMES.get(dotted, ())),
        "(rule)": list(RULE_WORDS.get(dotted, ())),
    }
    if members_named(words, {**names, **known}):
        return False
    lowered = repair_text(words).lower()
    return not any(u.lower() in lowered for u in underspecified or [])

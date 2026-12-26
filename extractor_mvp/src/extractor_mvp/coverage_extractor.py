"""The two coverage calls: the eleven mandatory D.3 rows the extractor never examined before.

``docs/design/DESIGN_coverage_expansion.md`` -- the author's rulings R1-R8 of 2026-10-28. Two
model-facing prompts, each with its own pinned hash (``tests/test_prompt_pin.py``): call T
(temporal/volume: T1 stabilization, slice time correction, volume censoring, artifact and
structured noise removal) and call S (spatial: brain extraction, segmentation, coregistration,
distortion correction with gradient distortion folded in, intensity correction, spatial
smoothing). Both run on the SAME slice as the motion and the shared call, with the same model,
temperature and ``max_retries``, on the single-acquisition path only.

Every field is a ``StepFieldResult`` (three states, and ``varied`` from 2026-11-11) and goes through ``_process_field`` (the one
span path), with the coercion and the value-support check picked by the field's value kind
(``coverage_fields``). ``performed`` comes first on every step (R2): a stated negative is EXTRACTED
``False`` with its quote, and the step's parameters are then ``step_not_performed``.
"""

from __future__ import annotations

import dataclasses
from typing import Any

from fmri_repro.spec.preprocessing import Detrend, SoftwareMention, SpecifiedTerm, StepOrderPart
from fmri_repro.spec.provenance import Extracted, ProvenancedField, Span
from pydantic import BaseModel, Field

from extractor_mvp.coverage_fields import (
    CALL_S_SPECS,
    CALL_T_SPECS,
    COVERAGE_KINDS,
    DETREND,
    SPECS_BY_KIND,
    CoverageFieldSpec,
)
from extractor_mvp.extraction_result import StepFieldResult, TermFieldResult
from extractor_mvp.extractor import (
    MEMBER_NOTE_REASONS,
    DeferralRecord,
    ExtractionDiagnostic,
    _extracted_pf,
    _missing_pf,
    _performed_cannot_defer_pf,
    _process_field,
    _step_not_performed_pf,
    build_client,
    member_read,
)
from extractor_mvp.parsed_paper import ParsedPaper
from extractor_mvp.prompt_rules import PREPROCESSING_RULES, QUOTE_RULES, VARIANT_RULES
from extractor_mvp.quote_support import (
    free_text_supported,
    locate_phrase,
    phrase_in_quote,
    version_in_quote,
)
from extractor_mvp.span_resolver import resolve_quote

_SHARED_RULES = """\
## How every step is handled

For EACH step below, decide `<step>_performed` FIRST:
- "extracted" with value "yes" when the text states the step was done; verbatim_quote = the
  sentence that says so. "extracted" with value "no" when the text states the step was NOT done
  ("no slice-timing correction was applied", "data were not smoothed"); verbatim_quote = the
  sentence stating that. A stated negative is a report.
- "missing" when the text is silent about the step, AND when the text says the step -- or the
  preprocessing as a whole -- followed a cited publication or a named pipeline without stating
  anything itself about the step. `<step>_performed` is NEVER "deferred": a deferral is not a
  statement that the step was performed. In that case the step's PARAMETER fields are "deferred":
  deferral_sentence = that sentence; ref_string = the citation or the pipeline name as written;
  target_kind = "pipeline" for a named pipeline, else "paper".

The quote for `<step>_performed` must be the sentence that names THIS step (the slice-timing
sentence for slice timing, the smoothing sentence for smoothing); a sentence about a different step
does not support it and is discarded.

The step's parameter fields are asked ONLY when `<step>_performed` is "yes" or unstated:
- performed "no" -> every parameter field of that step is "missing".
- performed "yes" or "missing" -> a parameter the text states in its own words is "extracted";
  one it does not state is "missing"; one it attributes to a citation or a named pipeline
  without stating it is "deferred" (same rule as above).

A sentence that names a step as done, without any detail ("the data were denoised", "images were
coregistered"), states that the step was performed, for the step the sentence names:
`<step>_performed` is "yes" with that sentence; its parameters are "missing", unless the sentence
attributes the step to a citation or a pipeline.

A pipeline's defaults: when the text says preprocessing used a pipeline's default steps or
settings ("the default preprocessing pipeline of <toolbox>"), every parameter the text does not
state is "deferred" to that pipeline (deferral_sentence = that sentence; ref_string = the
pipeline's name as written; target_kind = "pipeline"), and `<step>_performed` is "yes" for the
steps the text names.

FIREWALL: extract only what the paper STATES. Do NOT infer a tool or a value from a pipeline's
identity (fMRIPrep, HCP, CCS, C-PAC, ...), from a lab's conventions, or from your own knowledge
of what a package does by default. Whether a step was PERFORMED is different: read it as a reader
in the field would. A step the text does not name was still performed when what the text does
state needs it (white-matter and CSF signals regressed out: the structural image was segmented).
Answer such a step "yes" and quote the sentence that shows it; its method and parameters stay
"missing" unless the text states them. If the paper names a pipeline and nothing it states shows
a step, that step is "missing" (or "deferred" when the text defers to the pipeline). A software
PACKAGE named for the analysis as a whole (SPM, FSL, AFNI) is not by itself a statement that any
particular step was performed.

SCOPE: the preprocessing of the functional (BOLD)
data, AND the structural steps that feed the fMRI analysis -- D.3 itself asks about structural
images ("For structural images, method used to extract gray, white, CSF and other tissue
classes"). IN scope: brain extraction; segmentation of the structural image, whatever it feeds
(masks, nuisance regressors, tissue maps or volumes);
bias-field (intensity inhomogeneity) correction; the structural image as the target of the
functional data's registration. OUT of scope: structural-only analyses (morphometry -- cortical
thickness, volumes, surface measures -- diffusion, tractography) except the segmentation that
produced them, and covariates of a first-level
statistical model (task regressors; motion, tissue, CompCor or trend covariates entered in the GLM)
and that model's own high-pass filter: those are analysis, not preprocessing, and do not fill
nuisance regression, detrend, CompCor or temporal filtering. Signals regressed out of the time
series, or a filter applied to it, before the model are preprocessing. A sentence of this
shape is one: "Each subject's GLM included the task conditions, the realignment parameters and
their derivatives, and polynomial drift terms as regressors." A sentence about a
structural step fills only that step's fields, never a field about the functional series itself
(its motion, slice timing, distortion, smoothing, filtering). If the text describes both, use the
preprocessing one and say which in the quote you choose.

Fields with members (a field line that says "members:"): return BOTH the paper's words and the
member.
- value = the paper's own words for it, copied exactly from your quote: the whole phrase that
  names or describes it, with every word that bears on which member it is (a count, a
  qualifier, a negation). Never write a member name in value unless the paper prints that word.
- member = the listed member those words mean, written exactly as listed, or "-" when they mean
  none of the listed members. Do not stretch the words to fit a member.
- A member needs words in the quote. When the text says nothing that states the field, the field
  is "missing" (or "deferred", by the rules above): never give a member, "none" and "other"
  included, for something the text does not say.
- A tool or method the list does not name: where "other" is listed, value = the paper's words
  for it and member = other; where "other" is not listed, member = "-".
- "-" is also for a term that does not say which one (a generic term, a family name without its
  variant).
- A list field: value = the items, each in the paper's words copied from your quote, separated
  by semicolons; member = one member per item, in the same order, separated by semicolons ("-"
  for an item no member fits).
Numbers as strings, digits as the paper writes them ("0.5", "6", "3"). Yes/no fields: exactly
"yes" or "no".

The value must be stated IN the verbatim_quote: quote the sentence that carries it, not a nearby
one. verbatim_quote and deferral_sentence are copied EXACTLY from the text, character for
character; a field whose quote cannot be found is discarded.
"""

_OUTPUT_STATUS = """\
## Output status for each field

"extracted": the paper states a value for this field.
  - value: the value as a string; verbatim_quote: the exact sentence(s), copied verbatim.
  - member: on a field with members, the member (see "Fields with members"); null elsewhere.
"missing": the paper does not state it (or the step is performed "no").
  - value: null, verbatim_quote: null; searched_terms and sections_searched as you looked.
"deferred": the paper says this detail is described in another source (a citation or a named
  pipeline), and states nothing itself.
  - deferral_sentence: that sentence verbatim; ref_string: the citation or pipeline name as
    written; target_kind: "paper" / "pipeline" / "dataset_doc" / "supplement".
"varied": the paper states different values for different parts of its data (see "Values that
  differ by what they apply to").
  - variants: one entry per part (value, member on a field with members, verbatim_quote,
    applies_to, applies_to_quote); value, member and verbatim_quote of the field itself are null.

When uncertain between "missing" and "deferred", use "missing". Each field is independent. Do not apply
"deferred" to every field because one field is deferred.

Text:
\"\"\"
{text}
\"\"\"
"""

TEMPORAL_VOLUME_PROMPT = (
    """\
You are extracting four COBIDAS D.3 preprocessing rows from an fMRI methods text: T1
stabilization, slice time correction, volume censoring, and artifact and structured noise removal.
Read the methods text below; nothing comes from anywhere else.

"""
    + _SHARED_RULES
    + VARIANT_RULES
    + QUOTE_RULES
    + """
## T1 stabilization (nonsteadystate_removal)
D.3 asks: "Number of initial 'dummy' scans discarded as part of preprocessing (if not already
performed by scanner)."
t1_performed: were initial volumes discarded IN PREPROCESSING (not by the scanner)?
t1_n_discarded: the number of initial volumes discarded, as an integer string ("4"). Scanner
  dummies ("the first 4 volumes were discarded by the scanner") are NOT this field -> missing.

## Slice time correction (slice_time_correction)
D.3 asks: name of software/method; whether performed after or before motion correction; the
reference slice; interpolation type and order.
stc_performed: was slice-timing correction applied?
stc_method: the software/tool named FOR this step. members: fsl_slicetimer, spm_slice_timing,
  afni_3dtshift, other. A pipeline or package named for the whole analysis is NOT this field,
  unless the text says this step ran in it.
stc_relative_to_motion_correction: members: before, after (slice timing relative to motion
  correction).
stc_reference: members: first, middle, specific_slice, specific_time (a reference time such as
  the middle of the TR is specific_time).
stc_interpolation: members: linear, spline, sinc.
stc_interpolation_order: the order as an integer string ("3" for "3rd order spline").

## Volume censoring (despike, scrub)
D.3 asks: "Remediation of problem scans, also known as 'scrubbing' or 'de-spiking'": name of
software/method; criteria (frame-by-frame displacement threshold, percentage BOLD change); use of
censoring or interpolation; if interpolation, the method.
Two kinds, each with its own performed:
despike_performed: was per-voxel spike removal (de-spiking, e.g. AFNI 3dDespike) applied?
despike_method: members: afni_3dDespike, other. A pipeline or package named for the whole
  analysis is NOT this field, unless the text says this step ran in it.
despike_threshold: the number stated.
scrub_performed: were motion-contaminated VOLUMES removed or interpolated (scrubbing, censoring,
  motion censoring)? Regressing motion parameters is NOT censoring; excluding whole SUBJECTS or
  RUNS by a motion criterion is NOT censoring (that is a subject exclusion rule) -> missing.
scrub_method: the tool named for the censoring. members: afni_3dtproject, fsl_motion_outliers,
  custom (an in-house implementation the text describes), other. A pipeline or package named for
  the whole analysis is NOT this field, unless the text says this step ran in it.
scrub_criterion: a list (FD and DVARS are often combined). members: fd_power (framewise
  displacement, Power), fd_jenkinson (RMS relative displacement, Jenkinson), dvars, bold_pct
  (percentage BOLD change), global_signal (a threshold on the global or average signal, in
  standard deviations).
scrub_threshold: the threshold numbers the text states for the criteria, in the order the text
  gives them, separated by semicolons ("0.5" for "FD > 0.5 mm"; "0.5; 5" for "FD > 0.5 mm or
  DVARS > 5%"). Numbers only; the quote carries the units. A criterion the text gives no number
  for adds none.
scrub_remediation: members: censor (volumes removed or excluded), interpolate, regression (each
  flagged volume entered as its own regressor in the nuisance regression).
scrub_interpolation_method: members: spline, spectral, other -- only when interpolated.

## Artifact and structured noise removal (ica_denoise, compcor, nuisance_regression)
D.3 asks: "Use of physiological noise correction method. Name of software/method used (e.g.
CompCor, ICA-FIX, ICA-AROMA). If using a nuisance regression method, specify regressors used; for
each type: motion parameters (expansion basis and order); tissue signals (tissue type, tissue
definition, signal definition); physiological signals (modeling choices, number of regressors)."
Three kinds, each with its own performed:
ica_performed: was ICA-based denoising (ICA-FIX, ICA-AROMA, or another ICA cleanup) applied?
ica_method: a list. members: fix, aroma. A pipeline or package named for the whole analysis is
  NOT this field, unless the text says this step ran in it.  ica_training_set: the FIX training
  set as named.  ica_threshold: the classifier threshold number.  ica_aggressive: "yes" if the
  aggressive variant, "no" if non-aggressive, missing if not stated.
compcor_performed: was CompCor (anatomical or temporal) applied?
compcor_variant: a list. members: a (aCompCor), t (tCompCor).  compcor_n_components: the number of
  components as an integer string.  compcor_variance_threshold: the variance fraction/percentage
  as written.  compcor_mask_source: how the noise mask was defined, the paper's words.
nuisance_performed: were nuisance signals REGRESSED from the time series (motion parameters,
  tissue signals, global signal, physiological regressors)? ICA cleanup alone is NOT this field.
nuisance_method: the tool named for the regression. members: afni_3dtproject, afni_3dbandpass,
  afni_3ddeconvolve, fsl_regfilt, spm, nilearn, custom, other. A pipeline or package named for
  the whole analysis is NOT this field, unless the text says this step ran in it.
nuisance_regressor_list: the regressors AS THE PAPER LISTS THEM, copied from the text (for example
  "six motion parameters, white matter, CSF and global signal").
nuisance_motion_expansion: members: none (only when the text says no motion regressors were
  used), 6param (the six parameters), 12param (the six and their first derivatives), friston24
  (24-parameter: the six, their derivatives and squares), volterra.
nuisance_tissue_regressors: a list. members: whole_brain (global signal), gray_matter,
  white_matter, ventricles (CSF).
nuisance_tissue_definition: how the tissue masks were defined (a priori seed, automatic
  segmentation, eroded masks, ...), the paper's words.
nuisance_tissue_signal_definition: how the signal was computed (mean of voxels, first singular
  vector / principal component, ...), the paper's words.
nuisance_physio_regressors: a list. members: retroicor, rvt, none (only when the text says no
  physiological regressors were used).
nuisance_physio_n_regressors: the number of physiological regressors as an integer string.
nuisance_detrend: members: linear, quadratic, none (only when the text says no detrending was
  done).
nuisance_filtering_integrated: "yes" if temporal filtering was applied WITHIN the same regression
  (simultaneously, e.g. AFNI 3dTproject), "no" if as a separate step, missing if not stated.

## The order of the steps (step_order) -- a record-level question
step_order: the preprocessing steps IN THE ORDER THE PAPER STATES THEM, as a list of these names:
  nonsteadystate_removal, slice_time_correction, brain_extraction, segmentation, motion_correction,
  distortion_correction, coregistration, intensity_correction, spatial_normalization,
  surface_projection, ica_denoise, compcor, nuisance_regression, temporal_filtering, despike,
  scrub, intensity_normalization, spatial_smoothing, temporal_standardization.
  Give an order only where the text states one: a numbered or sequenced list, "then", "followed
  by", "after", or steps narrated one after another as a procedure. verbatim_quotes = every
  sentence that states the order, each copied exactly. Leave step_order empty when the text names
  steps without stating their order.
step_order_parts: when the text states a DIFFERENT order for different parts of its work, one
  entry per part: kinds (the order, as above), verbatim_quotes (the sentences stating it),
  applies_to (the paper's words for the part, the identical phrase it uses in the fields). Then
  leave step_order empty. An order that holds throughout goes in step_order, never here.

## Temporal filtering (temporal_filtering) -- beyond COBIDAS D.3, asked because a replication needs it
filter_performed: was the BOLD time series temporally filtered (band-pass, high-pass, low-pass)?
filter_band_hz: the band in Hz as "low-high" ("0.01-0.1"); a high-pass only as "low-" ("0.008-");
  a low-pass only as "-high" ("-0.1"). The numbers exactly as the text writes them.
filter_cutoff: a cutoff the text gives in another unit than Hz, as it writes it, with the unit
  ("128 s", "sigma = 50 s").
filter_pass_type: the band's shape. members: high_pass, low_pass, band_pass ("high-pass",
  "bandpass", ...).
filter_type: the filter's design, not its band's shape. members: butterworth, fir, iir,
  ideal_fft, chebyshev, other.
filter_order: the filter order as an integer string, if stated.
filter_relative_to_regression: members: before, after (nuisance regression), simultaneous (in
  the same regression model, e.g. AFNI 3dTproject).
filter_applied_to: what was filtered when it is not the BOLD data itself (e.g. "the motion
  covariates"), the paper's words; missing when the BOLD data were filtered.

## Resting state features (resting_state_features)
D.3 asks, for a resting-state feature: the measure computed and its settings.
resting_state_features: one entry per resting-state measure the study computes from the
  preprocessed data (e.g. functional connectivity, ALFF, ReHo, graph measures), in the paper's
  words. An empty list when the paper computes none.
  measure = the measure, as the paper names it; band_hz = the frequency band the measure uses,
  when stated, as "low-high"; reho_neighbourhood and reho_measure = for ReHo, the neighbourhood
  and the measure, when stated; verbatim_quote = the sentence naming the measure, copied exactly.

"""
    + PREPROCESSING_RULES
    + _OUTPUT_STATUS
)

SPATIAL_PROMPT = (
    """\
You are extracting six COBIDAS D.3 preprocessing rows from an fMRI methods text: brain
extraction, segmentation, function-structure (intra-subject) coregistration, distortion correction
(field or gradient nonlinearity), intensity correction, and spatial smoothing; and two fields of a
seventh, intersubject registration (its method and its transform). Read the methods text below;
nothing comes from anywhere else.

"""
    + _SHARED_RULES
    + VARIANT_RULES
    + QUOTE_RULES
    + """
## Brain extraction (brain_extraction)
D.3 asks: name of software/method (BET, recon-all, ...); parameter choices (BET's fractional
intensity threshold); any manual editing applied to the brain masks.
brain_extraction_performed: was skull-stripping / brain extraction applied?
brain_extraction_method: members: bet, afni_3dskullstrip, freesurfer_recon_all, ants, synthstrip,
  other. A pipeline or package named for the whole analysis is NOT this field, unless the text
  says this step ran in it.
brain_extraction_parameters: the parameter choices stated, the paper's words ("fractional
  intensity threshold of 0.3").
brain_extraction_manual_edits: "yes" if the masks were manually edited, "no" if the text says they
  were not, missing if not stated.

## Segmentation (segmentation)
D.3 asks: "For structural images, method used to extract gray, white, CSF and other tissue
classes."
segmentation_performed: was the structural image segmented, in any way the text reports?
segmentation_method: members: fsl_fast, spm_segment, freesurfer_recon_all, ants_atropos, other.
  A pipeline or package named for the whole analysis is NOT this field, unless the text says
  this step ran in it.
segmentation_tissue_classes: a list. members: gray_matter, white_matter, csf.

## Function-structure (intra-subject) coregistration (coregistration)
D.3 asks: name of software/method; type of transformation (rigid, nonlinear; if nonlinear, its
type); cost function; interpolation method. This is the EPI-to-T1 (functional-to-structural)
registration of the same subject -- NOT registration to a template or atlas (a different row),
NOT between-volume motion correction.
coregistration_performed: were the subject's functional and structural images aligned with each
  other, in whatever words the text uses?
coregistration_method: the TOOL that performed the registration (FLIRT, bbregister, SPM
  Coregister, ANTs, ...). members: flirt, flirt_bbr (only where BBR is written right after
  FLIRT: as one name, the two joined by nothing but spaces, hyphens, underscores or dashes
  ("FLIRT-BBR"); joined by the word with ("FLIRT with BBR"); or BBR alone in round brackets
  ("FLIRT (BBR)"). FLIRT named beside BBR in any other way is flirt), bbregister, spm_coreg,
  ants, other. A cost function alone is NOT a tool: "boundary-based registration (BBR)" is
  the cost function below, and the method is the tool it ran in, if the text names one;
  otherwise the method is missing. A pipeline or package named for the whole analysis is NOT
  this field, unless the text says this step ran in it.
coregistration_transform: members: rigid (6 degrees of freedom), affine (12 degrees of freedom),
  nonlinear. A stated count other than 6 or 12 ("9 degrees of freedom") is returned in the
  paper's words, with member "-".
coregistration_nonlinear_transform_type: when nonlinear, its type, the paper's words.
coregistration_cost_function: members: boundary_based (boundary-based registration, BBR),
  mutual_information, correlation_ratio, ssd (sum of squared differences), other.
coregistration_interpolation: members: linear, spline, sinc, other.

## Intersubject registration (spatial_normalization) -- two fields only
The registration of a subject's data to a template or atlas space (D.3's row "Intersubject
registration"). This is NOT the EPI-to-T1 coregistration above. No performed question is asked
for this row, and its target space and resolution are not asked in this call: answer these two
fields from what the text states about the registration to the template. A field the text does
not state is "missing", or "deferred" where the text attributes it to a citation or a named
pipeline without stating it.
normalization_method: the TOOL that performed the registration to the template. members: fnirt,
  ants, ants_syn (ANTs with its SyN transform), spm_normalise, dartel, other. A pipeline or
  package named for the whole analysis is NOT this field, unless the text says this step ran in it.
normalization_warp: the class of the transform to the template. members: rigid (6 degrees of
  freedom), affine (12 degrees of freedom), nonlinear. A stated count other than 6 or 12 ("9
  degrees of freedom") is returned in the paper's words, with member "-". For a registration in
  several stages, the member is the class of the last stage.

## Distortion correction (distortion_correction) -- field AND gradient nonlinearity
D.3 asks: "Use of any distortion correction due to field or gradient nonlinearity"; gradient
distortion correction is reported here too.
distortion_performed: was any distortion correction applied (field-map based, fieldmap-less, or
  gradient-nonlinearity unwarping)?
distortion_source: a list -- a paper may correct both. members: susceptibility_fieldmap (a field
  map / phase difference / spin-echo pair), gradient_nonlinearity (gradient distortion),
  fieldmap_less (SyN-based or similar).
distortion_method: the method FAMILY, a list: how the distortion was corrected (what caused it is
  distortion_source). members: reverse_phase_encoding (reversed
  phase-encoding / reversing polarity / opposite phase-encoding / blip-up/blip-down pairs),
  fieldmap (a field map / phase difference), gradient_nonlinearity_correction (correction for
  gradient nonlinearities), fieldmap_less (a correction that uses no field map), other. Never a
  program name here.
distortion_tool: the PROGRAM, a list. members: topup, fugue, gradunwarp, sdc_fieldmapless,
  other; "missing" when no program is named. A pipeline or package named for the whole analysis
  is NOT this field, unless the text says this step ran in it.

## Intensity correction (intensity_correction)
D.3 asks: "Bias field corrections for structural MRI, but also correction of odd versus even
slice intensity differences attributable to interleaved EPI acquisition without gaps."
intensity_correction_performed: was a bias-field (intensity inhomogeneity) correction or an
  odd/even slice intensity correction applied? Grand-mean / intensity NORMALIZATION (scaling the
  time series to a target mean) is NOT this row -> missing.
intensity_correction_target: the image corrected. members: structural (a T1w or other anatomical
  image), functional (the BOLD / EPI series).
intensity_correction_method: members: n4, fast_bias, other. A pipeline or package named for the
  whole analysis is NOT this field, unless the text says this step ran in it.

## Software the paper names (software_mentions)
D.3 asks, for each software used, its version and revision number.
software_mentions: a list with one entry per distinct piece of software the methods text names as
  used in this study -- packages, toolboxes, pipelines, in-house code named as such -- whatever
  it was used for.
  name = as written; version = only a SEPARATE version string the text states ("FreeSurfer v5.3"
  -> version "5.3"; a version fused into the name, as in "SPM12", stays in the name and version
  is empty); used_for = the paper's own words for what it was used for, if the sentence says;
  verbatim_quote = the sentence naming it, copied exactly. Software cited only in the
  introduction or discussion is not listed. An empty list when the text names none.

## Spatial smoothing (spatial_smoothing)
D.3 asks: name of software/method; size and type of smoothing kernel; filtering approach (fixed
kernel or iterative smoothing until a fixed FWHM); the space in which smoothing is performed.
smoothing_performed: was spatial smoothing applied? A statement that the data were NOT smoothed
  is performed "no".
smoothing_method: the tool named for the smoothing. members: fsl_susan, fsl_fslmaths,
  spm_smooth, afni_3dmerge, afni_3dblurtofwhm, workbench, other. A pipeline or package named for
  the whole analysis is NOT this field, unless the text says this step ran in it.
smoothing_fwhm_mm: the kernel FWHM in mm as a number string ("6").
smoothing_kernel_type: members: gaussian, other.
smoothing_approach: members: fixed_kernel, iterate_to_fwhm. Only where the text says which in
  words; a kernel size alone does not state the approach -> missing.
smoothing_space: members: native_volume, native_surface, mni_volume, template_surface.

"""
    + PREPROCESSING_RULES
    + _OUTPUT_STATUS
)


def _missing_field() -> StepFieldResult:
    return StepFieldResult(status="missing")


def _missing_term_field() -> TermFieldResult:
    return TermFieldResult(status="missing")


class SoftwareMentionResult(BaseModel):
    """One software mention as the model returns it (call S; DESIGN_report_v2.md §1c)."""

    name: str
    version: str | None = None
    used_for: str | None = None
    verbatim_quote: str


class RestingStateFeatureResult(BaseModel):
    """One resting-state measure as the model returns it (call T; the author's ruling of
    2026-12-03, "Option 2, beside": kept beside the schema, in the record's own key)."""

    measure: str
    band_hz: str | None = None
    reho_neighbourhood: str | None = None
    reho_measure: str | None = None
    verbatim_quote: str


def _response_model(
    name: str, specs: tuple[CoverageFieldSpec, ...], extra: dict[str, Any] | None = None
) -> type[BaseModel]:
    """One ``StepFieldResult`` per spec (the three statuses plus ``varied``, 2026-11-11), defaulted
    to missing so a stub may omit any; a ``TermFieldResult`` for a field that has a list of
    members (D4, 2026-11-26).

    NO validator (the author's ruling of 2026-10-29): a rule about one field must never be able to
    remove a paper's report. The never-deferred rule for ``performed`` is a post-check on the
    processed layer (:func:`_process`), the motion check's pattern; nothing is sent back to the
    model. The 2026-10-28 validator reasked, the model held its answer, and ciric_2017 failed whole
    in coverage_v2.
    """
    from pydantic import create_model

    # D4 (2026-11-26, C7): a field that has a list of members (value kind term or term_list)
    # answers with the paper's words and the member the model reads them as (TermFieldResult).
    # Every other field answers as before, so its part of the request schema is unchanged.
    fields: dict[str, Any] = {
        spec.attr: (TermFieldResult, Field(default_factory=_missing_term_field))
        if spec.value_kind in ("term", "term_list")
        else (StepFieldResult, Field(default_factory=_missing_field))
        # F3a (2026-10-29): the record-level multiple_pipelines question moved to the verifier;
        # 2026-11-11 (DESIGN_applies_to.md, F1): it is not asked anywhere now
        for spec in specs
    }
    fields.update(extra or {})
    return create_model(name, **fields)


#: The LLM output schemas of the two calls, built from the field table so the two cannot drift.
class StepOrderResult(BaseModel):
    """The order of preprocessing steps as the paper states it (call T; DESIGN_report_v2.md §1d)."""

    kinds: list[str] = Field(default_factory=list)
    verbatim_quotes: list[str] = Field(default_factory=list)


class StepOrderPartResult(BaseModel):
    """An order the paper states for one part of its work (call T; DESIGN_applies_to.md §2)."""

    kinds: list[str] = Field(default_factory=list)
    verbatim_quotes: list[str] = Field(default_factory=list)
    applies_to: str = ""


TemporalVolumeExtraction: type[BaseModel] = _response_model(
    "TemporalVolumeExtraction",
    CALL_T_SPECS,
    {
        "step_order": (StepOrderResult | None, None),
        "step_order_parts": (list[StepOrderPartResult], Field(default_factory=list)),
        "resting_state_features": (list[RestingStateFeatureResult], Field(default_factory=list)),
    },
)
SpatialExtraction: type[BaseModel] = _response_model(
    "SpatialExtraction",
    CALL_S_SPECS,
    {"software_mentions": (list[SoftwareMentionResult], Field(default_factory=list))},
)


@dataclasses.dataclass
class CoverageExtraction:
    """The two calls' processed fields by kind and bare id, with their diagnostics and deferrals."""

    fields: dict[str, dict[str, ProvenancedField]]
    diagnostics: list[ExtractionDiagnostic]
    deferrals: list[DeferralRecord]
    #: report v2 §1c: every software mention call S returned, each its own provenanced field.
    software: list[ProvenancedField] = dataclasses.field(default_factory=list)
    #: report v2 §1d: the stated order (kinds) and the resolved sentences stating it; empty when the
    #: paper states none or a sentence did not resolve (then the template order, said so).
    step_order: list[str] = dataclasses.field(default_factory=list)
    step_order_spans: list[Any] = dataclasses.field(default_factory=list)
    #: 0.7.0 (DESIGN_applies_to.md §2): orders stated for one part of the work each
    step_order_parts: list[StepOrderPart] = dataclasses.field(default_factory=list)
    #: 2026-12-03: the resting-state measures call T returned, as plain dicts for the record's
    #: ``resting_state_features`` key (beside the schema, not in it)
    resting_state: list[dict[str, Any]] = dataclasses.field(default_factory=list)


def _call(
    client: Any, model: str, prompt: str, response_model: type[BaseModel], text: str
) -> BaseModel:
    result: BaseModel = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt.format(text=text)}],
        response_model=response_model,
        temperature=0.0,
        max_retries=2,
    )
    return result


def _process(
    extraction: BaseModel,
    specs: tuple[CoverageFieldSpec, ...],
    text: str,
    out: CoverageExtraction,
) -> None:
    for spec in specs:
        fe: StepFieldResult = getattr(extraction, spec.attr)
        pf, diag, deferral = _process_field(
            spec.field_id,
            spec.dotted,
            fe,
            spec.literal_type,
            spec.t,
            text,
            None,
            use_synonym_table=False,
            value_kind=spec.value_kind,
            synonyms=(spec.synonyms, spec.underspecified) if spec.synonyms is not None else None,
        )
        if spec.field_id == "performed" and pf.extraction.status == "DEFERRED_TO_CITATION":
            # The post-check (2026-10-29): ``performed`` can never be deferred -- a deferral is not
            # a statement that the step was performed. Coerced to MissingFromPaper with reason
            # ``performed_cannot_defer`` (an unverifiable gap base); the deferral the model gave is
            # kept as a diagnostic and is NOT routed to the citation resolver.
            out.diagnostics.append(
                ExtractionDiagnostic(
                    spec.dotted,
                    "performed_cannot_defer",
                    fe.ref_string,
                    fe.deferral_sentence,
                )
            )
            pf, deferral = _performed_cannot_defer_pf(spec.field_id, spec.t), None
        out.fields.setdefault(spec.kind, {})[spec.field_id] = pf
        if diag is not None:
            out.diagnostics.append(diag)
        if deferral is not None:
            out.deferrals.append(deferral)


#: The detrend orders, lowest to highest (the author's item 3, 2026-10-28): the field takes the
#: HIGHEST order the quoted sentence names, whatever single order the model returned.
_DETREND_ORDER: tuple[str, ...] = ("none", "linear", "quadratic")
DETREND_HIGHEST_ORDER = "detrend_highest_order_named"


def detrend_highest_order(resolved: str | None, quote: str) -> str | None:
    """The detrend member after the highest-order rule: the highest order the quote names, when
    that is above ``resolved`` or nothing was resolved; else ``resolved`` as it is. A function of
    the member and the quote alone, so the scripts that re-resolve stored records apply the same
    rule (D2b, 2026-11-25: they had re-run only ``_resolve_term`` and un-resolved these values).

    ``none`` is left alone (D2c, 2026-11-25, the author's ruling C14): the rule read "No linear
    detrending was applied" as naming the linear order and raised the value none to linear. A
    sentence that says no detrending was done names the order it rules out. The rule reads no
    other negation: a term that resolved to nothing takes the order its quote names, also where
    the quote rules that order out (put to the author)."""
    if resolved == "none":
        return resolved
    named = [
        member
        for member in _DETREND_ORDER
        if any(phrase_in_quote(alias, quote) for alias in DETREND.get(member, ()))
    ]
    if not named:
        return resolved
    highest = max(named, key=_DETREND_ORDER.index)
    if resolved is not None and _DETREND_ORDER.index(resolved) >= _DETREND_ORDER.index(highest):
        return resolved
    return highest


def detrend_field_raised(
    pf: ProvenancedField, *, raise_only: bool = False
) -> tuple[ProvenancedField, ExtractionDiagnostic] | None:
    """``nuisance_regression.detrend`` after the highest-order rule, with the diagnostic that
    records the move; None when the rule changes nothing. When the located quote names a higher
    order than the value resolved to ("linear or quadratic trends" with value "linear"), the
    resolved member becomes the highest order named; the paper's words stay as verbatim.

    Only an EXTRACTED value is read, never a part of a varied one. The quote is the value's own
    spans joined with one space, in stored order. One function for the coverage call's value and
    for a value the checking pass supplied (D2c, 2026-11-25, the author's ruling C14: promote()
    ran after the rule, and such a value never met it).

    ``raise_only``: a term that resolved to nothing is left as it is. promote() asks for that.
    The checking pass can say that no detrending was done only in words, since its "none" means
    no value. A wording such as "omitted" or "no detrending" resolves to nothing, and the rule
    would hand it the highest order its sentence names, also one the sentence rules out, or the
    member none where the sentence holds the alias "none" and no alias of linear or quadratic
    (the review of D2c). In the first build of D2c a supplied "omitted", beside the sentence
    "Linear detrending was omitted for the task data.", took linear. A supplied order is raised
    as an extracted one is."""
    if not isinstance(pf.extraction, Extracted):
        return None
    term = pf.extraction.value
    quote = " ".join(s.text for s in pf.extraction.spans)
    current = getattr(term, "resolved", None)
    if raise_only and current is None:
        return None
    highest = detrend_highest_order(current, quote)
    if highest is None or highest == current:
        return None
    raised = _extracted_pf(
        "detrend",
        SpecifiedTerm[Detrend],
        SpecifiedTerm(verbatim=term.verbatim, resolved=highest, resolution="resolved"),
        list(pf.extraction.spans),
        pf.extraction.span_recovered,
    )
    diagnostic = ExtractionDiagnostic(
        "nuisance_regression.detrend",
        f"{DETREND_HIGHEST_ORDER}:{current}->{highest}",
        term.verbatim,
        quote,
    )
    return raised, diagnostic


#: D4 (2026-11-26): the highest-order rule would have given a member to a term that the member
#: check left without one, and did not (:func:`_apply_detrend_highest_order`). The reason of a
#: diagnostic beside the EXTRACTED field, followed by the order the rule would have given. The
#: scripts that re-resolve stored records read it: they apply the rule otherwise.
DETREND_RULE_WITHHELD = "detrend_highest_order_withheld"


def _apply_detrend_highest_order(out: CoverageExtraction, *, model_read: bool = False) -> None:
    """The highest-order rule on the coverage call's own detrend value (see
    :func:`detrend_field_raised`).

    ``model_read`` (D4, 2026-11-26): the answer carried a reading of the term, a member of the
    field or "-" (:func:`_gave_member`). The member check has then decided what the term is,
    and a term it left without a member is not given
    one by the rule. In the first build of D4 it was: the model read "No linear detrending was
    applied" as none, the table read linear, the term was kept in the paper's words with the
    note that the readings differ, and the rule then made it linear (the review of D4). A
    diagnostic records the order the rule would have given. A term that has a member is raised
    as before, the model's included: the field takes the highest order its sentence names,
    whatever single order was returned (2026-10-28)."""
    pf = out.fields.get("nuisance_regression", {}).get("detrend")
    if pf is None:
        return
    moved = detrend_field_raised(pf)
    if moved is None:
        return
    raised, diagnostic = moved
    was, now = pf.extraction, raised.extraction
    if (
        model_read
        and isinstance(was, Extracted)
        and isinstance(now, Extracted)
        and getattr(was.value, "resolved", None) is None
    ):
        out.diagnostics.append(
            ExtractionDiagnostic(
                diagnostic.field,
                f"{DETREND_RULE_WITHHELD}:{now.value.resolved}",
                diagnostic.raw_value,
                diagnostic.raw_quote,
            )
        )
        return
    out.fields["nuisance_regression"]["detrend"] = raised
    out.diagnostics.append(diagnostic)


def _gave_member(extraction: BaseModel, specs: tuple[CoverageFieldSpec, ...], dotted: str) -> bool:
    """Whether the answer for one field carried a reading of its term: "-", or a member of the
    field, as the member check itself reads what the model wrote (extractor.member_read). A
    string that is no member of the field is no reading, and the answer is treated as one with
    no member: the second build of D4 counted any string, and "quadratic." or "cubic" then
    withheld the detrend rule from a term the table had left unresolved. The third build read
    the raw string, and "none;" was a reading for the member check and none here (the reviews
    of those builds)."""
    spec = next((s for s in specs if s.dotted == dotted), None)
    answer = getattr(extraction, spec.attr, None) if spec is not None else None
    if spec is None:
        return False
    return member_read(getattr(answer, "member", None), spec.literal_type) is not None


def _process_software(extraction: BaseModel, text: str, out: CoverageExtraction) -> None:
    """report v2 §1c: each mention's quote resolves through the one span path; the name (whole, its
    first-use variants allowed) and the version (digit-exact tokens) must be in the quote or the
    mention is unverifiable; a ``used_for`` not in the quote is dropped with a diagnostic, the
    mention kept. Duplicates by case-folded name are dropped."""
    seen: set[str] = set()
    for item in getattr(extraction, "software_mentions", None) or []:
        key = " ".join(item.name.lower().split())
        if not key or key in seen:
            continue
        seen.add(key)
        dotted = f"software_mentions.{item.name}"
        res = resolve_quote(item.verbatim_quote, text)
        if res.span is None:
            out.software.append(
                _missing_pf(
                    "software_mention",
                    SoftwareMention,
                    f"extraction_quote_unresolved:{res.failure_reason}",
                )
            )
            out.diagnostics.append(
                ExtractionDiagnostic(
                    dotted,
                    f"extraction_quote_unresolved:{res.failure_reason}",
                    item.name,
                    item.verbatim_quote,
                )
            )
            continue
        support = item.verbatim_quote if res.repairs else res.span.text
        ok = free_text_supported(item.name, support) and (
            not item.version or version_in_quote(item.version, support)
        )
        if not ok:
            out.software.append(
                _missing_pf("software_mention", SoftwareMention, "value_unsupported_by_quote")
            )
            out.diagnostics.append(
                ExtractionDiagnostic(
                    dotted, "value_unsupported_by_quote", item.name, item.verbatim_quote
                )
            )
            continue
        used_for = item.used_for
        if used_for and not free_text_supported(used_for, support):
            out.diagnostics.append(
                ExtractionDiagnostic(
                    dotted, "software_used_for_unsupported", used_for, item.verbatim_quote
                )
            )
            used_for = None
        out.software.append(
            _extracted_pf(
                "software_mention",
                SoftwareMention,
                SoftwareMention(name=item.name, version=item.version or None, used_for=used_for),
                res.span,
                res.recovered,
            )
        )


def _process_resting_state(extraction: BaseModel, text: str, out: CoverageExtraction) -> None:
    """2026-12-03: each resting-state measure with its quote resolved through the one span path.
    ``verified`` is False when the quote does not resolve or the measure is not in it; such an
    entry is kept and shown unverified, never dropped. Duplicates by case-folded measure are
    dropped."""
    seen: set[str] = set()
    for item in getattr(extraction, "resting_state_features", None) or []:
        key = " ".join(item.measure.lower().split())
        if not key or key in seen:
            continue
        seen.add(key)
        res = resolve_quote(item.verbatim_quote, text)
        support = (
            None if res.span is None else (item.verbatim_quote if res.repairs else res.span.text)
        )
        out.resting_state.append(
            {
                "measure": item.measure,
                "band_hz": item.band_hz or None,
                "reho_neighbourhood": item.reho_neighbourhood or None,
                "reho_measure": item.reho_measure or None,
                "verbatim_quote": item.verbatim_quote,
                "verified": support is not None and free_text_supported(item.measure, support),
            }
        )


#: The step kinds a paper's order may name: every kind the assembler emits.
ORDERABLE_KINDS: tuple[str, ...] = (
    "nonsteadystate_removal",
    "slice_time_correction",
    "brain_extraction",
    "segmentation",
    "motion_correction",
    "distortion_correction",
    "coregistration",
    "intensity_correction",
    "spatial_normalization",
    "surface_projection",
    "ica_denoise",
    "compcor",
    "nuisance_regression",
    "temporal_filtering",
    "despike",
    "scrub",
    "intensity_normalization",
    "spatial_smoothing",
    "temporal_standardization",
)


def _process_step_order(extraction: BaseModel, text: str, out: CoverageExtraction) -> None:
    """report v2 §1d: the stated order is kept only when EVERY sentence the model cites for it
    resolves (F1e); unknown kinds are dropped, repeats kept at first position. Otherwise the order is
    left empty and a diagnostic says why -- the template order then stands, labelled as such."""
    result = getattr(extraction, "step_order", None)
    if result is None or not result.kinds:
        return
    kinds: list[str] = []
    for k in result.kinds:
        k = k.strip()
        if k in ORDERABLE_KINDS and k not in kinds:
            kinds.append(k)
    if len(kinds) < 2:
        return
    spans = []
    for q in result.verbatim_quotes:
        res = resolve_quote(q, text)
        if res.span is None:
            out.diagnostics.append(
                ExtractionDiagnostic(
                    "record.step_order",
                    f"step_order_quote_unresolved:{res.failure_reason}",
                    ",".join(kinds),
                    q,
                )
            )
            return
        spans.append(res.span)
    if not spans:
        out.diagnostics.append(
            ExtractionDiagnostic(
                "record.step_order", "step_order_quote_missing", ",".join(kinds), None
            )
        )
        return
    out.step_order, out.step_order_spans = kinds, spans


def _process_step_order_parts(extraction: BaseModel, text: str, out: CoverageExtraction) -> None:
    """DESIGN_applies_to.md §2 (2026-11-11): each order the paper states for one part is kept when
    every sentence cited for it resolves and it names two or more known kinds; its part's words must
    be in those sentences, or it is kept with ``applies_to_verified`` False. A part repeating
    another's label (same-string rule) is dropped with a diagnostic."""
    from fmri_repro.spec.provenance import APPLIES_TO_ALL, normalize_applies_to

    seen: set[str] = set()
    for part in getattr(extraction, "step_order_parts", None) or []:
        key = normalize_applies_to(part.applies_to or "")
        kinds: list[str] = []
        for k in part.kinds:
            k = k.strip()
            if k in ORDERABLE_KINDS and k not in kinds:
                kinds.append(k)
        dotted = f"record.step_order[{part.applies_to}]"
        if not key or key == APPLIES_TO_ALL or key in seen or len(kinds) < 2:
            out.diagnostics.append(
                ExtractionDiagnostic(dotted, "step_order_part_dropped", ",".join(kinds), None)
            )
            continue
        spans: list[Any] = []
        for q in part.verbatim_quotes:
            res = resolve_quote(q, text)
            if res.span is None:
                spans = []
                out.diagnostics.append(
                    ExtractionDiagnostic(
                        dotted,
                        f"step_order_quote_unresolved:{res.failure_reason}",
                        ",".join(kinds),
                        q,
                    )
                )
                break
            spans.append(res.span)
        if not spans:
            continue
        seen.add(key)
        verified = any(free_text_supported(part.applies_to, sp.text) for sp in spans) or any(
            free_text_supported(part.applies_to, q) for q in part.verbatim_quotes
        )
        at_spans: list[Any] = []
        if not verified:
            # Stage 2b item 3: anywhere in the methods text, headings included; the location kept
            at = locate_phrase(part.applies_to, text)
            if at is not None:
                verified = True
                at_spans = [Span(start=at[0], end=at[1], text=text[at[0] : at[1]])]
        out.step_order_parts.append(
            StepOrderPart(
                kinds=kinds,
                applies_to=part.applies_to.strip(),
                applies_to_verified=verified,
                spans=spans,
                applies_to_spans=at_spans,
            )
        )


def _apply_not_performed(out: CoverageExtraction) -> None:
    """R2: when a kind's ``performed`` is EXTRACTED ``False``, its parameters are
    ``step_not_performed`` whatever the model returned for them."""
    for kind in COVERAGE_KINDS:
        fields = out.fields.get(kind, {})
        performed = fields.get("performed")
        if performed is None or not isinstance(performed.extraction, Extracted):
            continue
        if performed.extraction.value is not False:
            continue
        for spec in SPECS_BY_KIND[kind]:
            if spec.field_id == "performed":
                continue
            fields[spec.field_id] = _step_not_performed_pf(spec.field_id, spec.t)
            _drop_member_notes(out, spec.dotted)


def _drop_member_notes(out: CoverageExtraction, dotted: str) -> None:
    """The notes of the member check on a field whose value is taken away (D4, 2026-11-26).
    A note says why a value that is KEPT holds no member; the step was not performed, so the
    value is not kept. A diagnostic whose reason is such a note goes; one whose reason is
    another event of the field (a part of a varied answer that was dropped) stays, without the
    notes. Left in place, the note was listed by the audit for a value the record does not
    hold (the review of D4)."""
    kept: list[ExtractionDiagnostic] = []
    for d in out.diagnostics:
        own = str(d.field) == dotted or str(d.field).startswith(dotted + "[")
        if not own or not d.member_notes:
            kept.append(d)
        elif str(d.failure_reason).split(":", 1)[0] not in MEMBER_NOTE_REASONS:
            kept.append(dataclasses.replace(d, member_notes=()))
    out.diagnostics[:] = kept


def extract_coverage(
    parsed_paper: ParsedPaper,
    model: str,
    *,
    client: Any | None = None,
    raw_out: list[BaseModel] | None = None,
) -> CoverageExtraction:
    """Two ``create()`` calls per paper -- call T then call S -- on the SAME slice as the main call.

    Same model, temperature and ``max_retries`` as the other two calls; the same
    ``_process_field`` span path, so the gap reasons are the standard ones plus the two this build
    adds (``step_not_performed``, ``value_not_boolean``). ``raw_out`` captures the two raw
    responses in order, for a recorder.
    """
    client = client or build_client()
    out = CoverageExtraction(fields={}, diagnostics=[], deferrals=[])
    temporal = _call(
        client, model, TEMPORAL_VOLUME_PROMPT, TemporalVolumeExtraction, parsed_paper.text
    )
    spatial = _call(client, model, SPATIAL_PROMPT, SpatialExtraction, parsed_paper.text)
    if raw_out is not None:
        raw_out.extend([temporal, spatial])
    _process(temporal, CALL_T_SPECS, parsed_paper.text, out)
    _process(spatial, CALL_S_SPECS, parsed_paper.text, out)
    _process_software(spatial, parsed_paper.text, out)
    _process_step_order(temporal, parsed_paper.text, out)
    _process_step_order_parts(temporal, parsed_paper.text, out)
    _process_resting_state(temporal, parsed_paper.text, out)
    _apply_not_performed(out)
    _apply_detrend_highest_order(
        out, model_read=_gave_member(temporal, CALL_T_SPECS, "nuisance_regression.detrend")
    )
    return out

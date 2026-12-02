"""Which preprocessing steps a named pipeline performs, for the author's rule on "deferred" and
"not reported" (ruled 2026-11-29).

The rule, in the author's words: "if it says hcp pipeline, or whatever default pipeline, then having
the pipeline steps listed as deferred is good. However, say slice timing isn't mentioned in the step
AND it's not part of the pipeline AND there's no explanation or explicit writing saying 'we did not
run...' then it's not reported."

As built (``cobidas._by_pipeline``), for a step the record holds no extracted field for, in a paper
that names a pipeline listed here, as its base pipeline or as what one of its fields is deferred to
(silchenko_2023 reads FSL as its base pipeline and defers one field to "the ICA-FIX denoised HCP
dataset"):

- the pipeline performs the step: **deferred**, also where the model deferred nothing;
- the pipeline does not perform it, and every deferral on the step is to that pipeline (its ref
  names a listed pipeline, or its sentence is the base pipeline's): **not reported**;
- "depends" (on options or on the data), a step that is not in the table, or no listed pipeline:
  the state is left as it was.

A step with an extracted field, a step the paper says was not run, an unverifiable step, and a step
deferred to any other source keep their states.

**The table is a draft.** The assistant wrote it on 2026-11-29 from its knowledge of each
pipeline's documentation, without re-reading the documents that day, and the author accepted it as
drafted ("go with the table and build it"). No cell carries a source. It belongs in
``fmri_defaults_kb`` once each cell does; that knowledge base holds no table of steps today.
"""

from __future__ import annotations

from functools import lru_cache

#: The steps of the table, in the order of its columns.
STEPS: tuple[str, ...] = (
    "brain_extraction",
    "segmentation",
    "coregistration",
    "intersubject_registration",
    "distortion_correction",
    "gradient_distortion_correction",
    "intensity_correction",
    "slice_time_correction",
    "nonsteadystate_removal",
    "despike",
    "scrub",
    "nuisance_regression",
    "compcor",
    "ica_denoise",
    "filtering",
    "smoothing",
)

_WORD = {"y": "yes", "n": "no", "d": "depends"}

# One row per pipeline, keyed by its fmri_defaults_kb id where it has one; y performs the step,
# n does not, d depends on options or on the data. Columns as STEPS:
#                  brain seg coreg inter dist grad intens slice init despike scrub nuis compcor ica filt smooth
_TABLE = {
    "hcp_minimal": "y     y   y     y     y    y    y      n     n    n       n     n    n       n   n    d",
    "hcp_icafix": " y     y   y     y     y    y    y      n     n    n       n     y    n       y   y    d",
    "abcd_daic": "  y     y   y     y     y    y    y      n     y    n       y     y    n       n   y    n",
    "abcd_bids": "  y     y   y     y     y    d    y      n     y    n       y     y    n       n   y    d",
    "conn": "       y     y   y     y     y    y    y      y     y    y       y     y    y       n   y    y",
    "fmriprep": "   y     y   y     y     d    n    y      d     n    n       n     n    n       d   n    n",
    "xcp_d": "      n     n   n     n     n    n    n      n     d    d       y     y    d       d   y    y",
}  # fmt: skip
# 2026-12-02, the author's ruling ("Yes, mark them"): seven cells marked as performed where the
# author's labels defer the step to the pipeline and the draft said otherwise. CONN: coregistration,
# distortion correction, gradient distortion correction, intensity correction, non-steady-state
# removal, despiking (achuthan_2023, schwartz_2018); ABCD-BIDS: non-steady-state removal
# (marek_2022). Before: conn "y y n y d n n y n n y y y n y y", abcd_bids init "d".

#: ``{pipeline id: {step: "yes" | "no" | "depends"}}``. ``conn`` is CONN's default pipeline;
#: ``hcp_icafix`` is the HCP minimal pipeline with ICA-FIX, as in the HCP's denoised releases.
PIPELINE_STEPS: dict[str, dict[str, str]] = {
    pid: dict(zip(STEPS, (_WORD[c] for c in row.split()), strict=True))
    for pid, row in _TABLE.items()
}

#: A step kind of the record (``FieldRow.group``) to its step in the table. Kinds that are not
#: here (motion correction among them) are not read by the rule.
STEP_OF_KIND: dict[str, str] = {
    "brain_extraction": "brain_extraction",
    "segmentation": "segmentation",
    "coregistration": "coregistration",
    "spatial_normalization": "intersubject_registration",
    "surface_projection": "intersubject_registration",
    "distortion_correction": "distortion_correction",
    "intensity_correction": "intensity_correction",
    "slice_time_correction": "slice_time_correction",
    "nonsteadystate_removal": "nonsteadystate_removal",
    "despike": "despike",
    "scrub": "scrub",
    "nuisance_regression": "nuisance_regression",
    "compcor": "compcor",
    "ica_denoise": "ica_denoise",
    "temporal_filtering": "filtering",
    "spatial_smoothing": "smoothing",
}

#: A report row that reads a kind under another step of the table: the row "Gradient distortion
#: correction" reads the distortion_correction step.
STEP_OF_ROW: dict[str, str] = {"gradient_distortion_correction": "gradient_distortion_correction"}

# Wordings of a base pipeline's name that fmri_defaults_kb.recognize does not read, each as the
# phrases it must hold (lower case). Counted on the 43 distinct names of the stored records on
# 2026-11-29: "Conn toolbox's default preprocessing pipeline [for volume-based analyses]", "ABCD
# Data Analysis and Informatics Core's standardized pipeline", "HCP's spatial minimal preprocessing
# pipelines", "Minimally preprocessed (HCP-D and HCP-YA datasets)", and one name of three pipelines
# ("HCP minimal preprocessing (...); fMRIPrep (...); XCP-D (...)"). They belong in the knowledge
# base's own aliases.
_WORDINGS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("conn", "default preprocessing pipeline"), "conn"),
    (("abcd data analysis and informatics core",), "abcd_daic"),
    (("hcp", "minimal preprocessing"), "hcp_minimal"),
    (("hcp", "minimally preprocessed"), "hcp_minimal"),
    (("fmriprep",), "fmriprep"),
    (("xcp-d",), "xcp_d"),
    # a deferral ref, not a base pipeline's name: "ICA-FIX denoised HCP dataset (...)"
    (("hcp", "ica-fix"), "hcp_icafix"),
)


@lru_cache(maxsize=4096)
def pipelines_named(name: str | None) -> tuple[str, ...]:
    """The listed pipelines a name names: the knowledge base's reading of the whole name, then the
    wordings above. ``()`` for a package (SPM, AFNI, FSL) and for a pipeline that is not listed."""
    if not name:
        return ()
    found: list[str] = []
    try:
        from fmri_defaults_kb import recognize

        pid = recognize(name)
    except Exception:  # an ambiguous or unreadable name names no pipeline here
        pid = None
    if pid in PIPELINE_STEPS:
        found.append(str(pid))
    low = " ".join(name.lower().split())
    for phrases, wid in _WORDINGS:
        if wid not in found and all(p in low for p in phrases):
            found.append(wid)
    return tuple(found)


def performs(pipelines: tuple[str, ...], step: str | None) -> str | None:
    """ "yes" when one of the pipelines performs the step, "no" when none of them does, and None
    otherwise: a "depends", a step that is not in the table, or no pipeline."""
    if not pipelines or step not in STEPS:
        return None
    said = {PIPELINE_STEPS[p][str(step)] for p in pipelines}
    if "yes" in said:
        return "yes"
    return "no" if said == {"no"} else None

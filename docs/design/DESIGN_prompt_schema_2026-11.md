# DESIGN: the prompt and schema change after the 2026-11-24 card review

**Design, written 2026-11-24 before any build, from the code at HEAD `0d9122c`.** Part A is
read-only fact with locators. Part B is the proposed change, one section per item of the
extraction error list (DEVLOG.md, entry 2026-11-24 (5)). Part C lists the decisions put to the
author. Part D is the build order, the checks and the run. No prompt, schema, hash pin or code has
been changed for this note, and no model call has been made.

**Since then:** D1 and D1b (2026-11-24), D2b, D3 and D2c (2026-11-25) and D4 (2026-11-26 to
2026-11-28) are done; Part D says what each found or built. D1 was read-only; D1b, D2b and D2c
changed code, scripts and tests, and D3 the schema as well (0.8.0). D4 changed code, scripts and
tests, and with them the prompts, the request schemas and five hash pins. Six of its decisions
were ruled and built on 2026-11-28 (D4b). No model call has been made.

The change is one vintage event. Every prompt it touches is re-pinned together, so the run after
it measures one prompt set, not a sequence of them.

## 0. Rulings, 2026-11-24, by the author

> C1-C5 "ok": the recommendations stand. Schema 0.8.0 for this change; multi-echo becomes 0.9.0.
> The intersubject partial rule extends to method and warp once they are extracted. Method fields
> stay the tool; labels naming a technique are relabelled. Rulings 8, 12 and 13 go in the
> inference arm. The audit patch's text cleanups are folded in, its effort switch left out.
> C6: "why does it cost so much? no run yet". No run is planned; the cost breakdown and the
> savings options are in C6.

**2026-11-25, by the author, on the three decisions D1 left (C7 to C9):**

> "C7 ok, C8 ok, C9 ok. start D2b"

- **C7:** the recommendation stands. The model returns the paper's term and the member it reads
  the term as, and the alias table checks that member. It is built in D3 (schema) and D4
  (prompts).
- **C8:** the main text wins over a supplement's generated summary (B13, in D4).
- **C9:** every addition is accepted. Two of its items gave two options and no recommendation,
  and stay open: "N3" as an alias of `n4` (keep or remove), and smoothing_approach (defined in the
  prompt, or left to the inference pass). They are listed again under C10.
- **D2b** is built (Part D). What it leaves for the author is C10 to C14.

**2026-11-25, by the author, on the five decisions D2b left (C10 to C14):**

> "C10 ok, C11 ok, C12 ok, C13 ok, C14 ok. start D3"

- **C10:** "N3" leaves the aliases of `n4`. smoothing_approach goes to the inference pass (D5).
- **C11:** "or" separates the items of scrub.criterion, and of no other list field.
- **C12:** the bare alias "SPM" takes the release's two rules (it resolves as the whole wording
  and names the member elsewhere), built together with C7 in D4. The release list had two
  options and no recommendation; it stays 99, 2, 5, 8, 12 and 25 until a paper prints another.
- **C13:** every item is accepted: the two alias candidates, the family names as underspecified
  terms of their tables, the nouns that may follow a mesh density, and rules for the eight
  matches of the D1 sweep that D2b did not take.
- **C14:** the detrend rule leaves `none` alone and is applied inside
  `checker_promotion.promote`. Negation and the 2026-06 collapse stay as they are.
- The table and code items among these are step D2c in Part D. **D3** (schema 0.8.0) is built
  (Part D).

**2026-11-25, by the author, after D3:**

> "start D2c"

- Read as the go-ahead for the items already ruled: C10, C11, C13 and C14. **D2c** is built
  (Part D).
- What the reviews of D3 found in older code had no ruling, and neither has what the mapping and
  the reviews of D2c found beyond the ruled items. None of it is built. Each is put to the
  author as a decision, C15 to C22, with the facts and a recommendation. What the reviews found
  in D2c's own code is fixed or, where the fix is the author's call, put to the author with the
  rest (Part D).

**2026-11-26, by the author, after D2c:**

> "start D4"

- Read as the go-ahead for the items already ruled: the prompt lines of B1 and B2, B3 to B5, B7
  to B10 and B13, C7, C8, C9, the prompt line of C10 and C12, with C2 for the partial rule of the
  intersubject row. B6 is the inference pass (D5) and changes no prompt. **D4** is built (Part D).
- C22 had no ruling. It was put to the author for D4 with a recommendation, and C7's member check
  cannot be built without deciding it one way: it is built as recommended and put to the author
  again (C25). C16 had no ruling either and is not built (C34).
- What the build leaves to the author is put as the decisions C23 to C44 (Part C), each with the
  facts and a recommendation: the choices the build had to make to build the ruled items, what
  it, its mapping and its reviews found beside them, one part of a ruled item that is not built
  (C32) and one earlier recommendation carried over (C34). What was found beside the ruled items
  has no ruling and is not built.

**2026-11-28, by the author, after D4:**

> "ok approve - please STOP complicating"

- Said after six of the open decisions had been explained: C30, C36, C37, C40, C41 and C43. Read
  as the ruling on those six, each as recommended. **D4b** is built (Part D).
- Shown the full list of open decisions before that, the author asked: "did we go too far into
  text matching again". No alias, block or matching rule is added before the run: C15 to C20,
  C31 and the fourth and fifth items of C44 wait for what the run shows.
- Nothing else is ruled. What D4 built under C23 to C29, C39 and C42 stands as built, and C32,
  C33, C35, C38 and the first three items of C44 are proposed for D5.

## Part A: facts, read-only, at HEAD `0d9122c`

Abbreviations: EX = `extractor_mvp/src/extractor_mvp`, PP = `src/fmri_repro/spec/preprocessing.py`,
PIN = `extractor_mvp/tests/test_prompt_pin.py`.

### A1. Prompts and pins

- Model-facing prompts and their pins:

  | Prompt | Defined | Pin |
  |---|---|---|
  | EXTRACTION_PROMPT (includes VARIANT_RULES, QUOTE_RULES, PREPROCESSING_RULES) | EX/extractor.py:227-465 | PIN:39 |
  | PER_ACQUISITION_EXTRACTION_PROMPT (a prefix + EXTRACTION_PROMPT) | EX/extractor.py:1681 | PIN:48-50 |
  | TEMPORAL_VOLUME_PROMPT (call T; `_SHARED_RULES` 55-110, `_OUTPUT_STATUS` 112-135) | EX/coverage_extractor.py:137-254 | PIN:220 |
  | SPATIAL_PROMPT (call S) | EX/coverage_extractor.py:256-356 | PIN:257 |
  | VERIFIER_PROMPT (the checking pass; includes CHECKING_RULES) | EX/verifier.py:42-117 | PIN:268 |
  | MOTION_METHOD_PROMPT | EX/extractor.py:1870 | PIN:179; also frozen by `motion_probe.py:270` |
  | HOP_ADDENDUM + `_TOOLS_ASK`, RELEASE prompts, SOFTWARE_USE_PROMPT, FMRI_GATE_PROMPT | citation_hop.py, software_scan.py, fmri_gate.py | PIN:430-499 |

- **A pin** is `sha256(prompt.encode("utf-8"))` against a hard-coded hex in `_PINNED` (PIN:30-269).
  Three hashes are copied again at PIN:388-396.
- **A re-pin** is a new hash with a `#: UPDATED <date> (...; a vintage event, deliberate)` comment
  naming the superseded hash and "Not yet drawn". There is no vintage registry file.

### A2. What the prompts say now about the nine items

- **Inference forbidden:**
  - EX/extractor.py:237-238: "Do not infer values from the named pipeline. Do not fill in defaults
    you might know."
  - The FIREWALL at EX/extractor.py:289-294.
  - EX/coverage_extractor.py:80-85: no tool, value or performed from "your own knowledge of what a
    package does by default".
  - Rulings 8, 12 and 13 exist only in `scripts/merge_labels.py:170-175`.
- **Order:** EX/coverage_extractor.py:228-231 governs step_order only. Nothing lets a value follow
  from stated order.
- **Performed:** "yes" when "the text states the step was done", with the sentence that names the
  step (EX/coverage_extractor.py:59-62, 70-72). Nothing says whether a bare mention ("Denoised fMRI
  data") counts.
- **Method fields mean the tool:**
  - nuisance_method: "the tool named for the regression" (EX/coverage_extractor.py:203-204);
  - scrub_method: "the tool named for the censoring" (:177-178);
  - coregistration_method: "the TOOL that performed the registration" (:292-295);
  - stc_method: "the software/tool named FOR this step" (:159-160).
  - FieldMeta has no description field (src/fmri_repro/spec/refs.py:15-31).
- **Datasets in VARIANT_RULES:** "a dataset" appears in the sub-bullet at
  EX/prompt_rules.py:55, not in the trigger list at :50-52.
- **Pipeline defaults:** a step that followed a named pipeline is "deferred" with
  `target_kind="pipeline"` (EX/coverage_extractor.py:63-68, 76-78). schwartz_2018 in
  `corpus_full_v3` names CONN as base_pipeline with `deferred_fields: []`, so no KB fill ran.

### A3. Vocabulary resolution

- **Who resolves:** the model returns a string; code resolves it with `_resolve_term`
  (EX/extractor.py:1160-1186). In order: "other (phrase)" → `other`; then the field's alias table
  by substring and alias match (EX/synonym_resolver.py:227+); then an exact member; else
  `resolved=None`.
- **The 6param error is in the alias table:** `"6 parameters"` is a 6param alias
  (EX/coverage_fields.py:184-212). So "6 parameters and their first order derivatives" resolves to
  6param in code, whatever the model does. A model that returns the bare token "6param" also loses
  the paper's words.

### A4. Schema

- **Version:** `SCHEMA_VERSION = "0.7.4"` (PP:1591).
- **Convention** (src/fmri_repro/spec/migrations.py:21-37):
  - adding an enum value or an optional field is a patch bump with a re-stamp hop;
  - a type change is structural: a minor bump with a doc-transform hop.
- **Motion expansion:** `MotionExpansion = Literal["none", "6param", "friston24", "volterra"]`
  (PP:1214).
- **Spatial normalization:**
  - `method` (PP:1101-1103) and `warp` are bare Literals, not SpecifiedTerm, so an unmapped term
    cannot be recorded with its words;
  - both are hand-filled as `not_targeted_by_mvp` in `_assemble` (EX/extractor.py:1536-1544);
  - spatial_normalization is not in CALL_S_KINDS (EX/coverage_fields.py:73-80).
- **Multi-echo** is designed as schema 0.8.0 and not built (docs/design/DESIGN_multi_echo.md:12).
- **Inference arm:** the only inference status is `INFERRED_DEFAULT`, refused on a field whose
  FieldMeta has `inference_applicable=False` and, where `inference_requires_kb_source` is set,
  without a KB source (PP:807-812).

### A5. The prompt audit patch

`docs/findings/prompt_audit_fable52.patch` (untracked) removes dated provenance and "CRITICAL:"
framing from `_SHARED_RULES`, `_OUTPUT_STATUS`, EXTRACTION_PROMPT, VARIANT_RULES and
VERIFIER_PROMPT, condenses one list, and adds an `AESPA_EFFORT` switch. Arm C (B + the patch) and
arm B were identical on every label set (DEVLOG.md, 2026-11-15).

### A6. D1: where the vocabulary values come from (2026-11-24, at HEAD `0c8c700`)

Read-only; the project code made no model call. Scripts, inputs and every list are in
`extractor_mvp/results/d1_token_audit_2026-11-24/` (gitignored; REPORT.md). Held-out papers are
excluded by file name throughout. Every resolver result here was re-run with that folder's
`resolve_cli.py`, which calls `_resolve_term` and `resolve_to_literal`. The coders, finders,
verifiers and critic named below were Claude Code subagents (40, in one workflow): session usage,
not an extraction run. Their transcripts show reads of the resolver's source and its test file,
the prompts, the spec, the labelling rulings, this document and pre-extracted quotes of
non-held-out papers, and of nothing else in the repository (REPORT.md, section 4).

- **Both tokens are the model's, as the prompt instructs.**
  - `_SHARED_RULES`: "Typed fields: use the canonical value when the paper's term maps to one"
    (EX/coverage_extractor.py:102-105). Code stores the returned string as `verbatim`
    (EX/extractor.py:732, 743, 1180-1182). For a mapped value the paper's term is only in the
    quote, although the 0.5.0 rule reads "the paper's words always kept" (EX/extractor.py:1166).
  - **bold_pct is forced** (schwartz_2018, scrub criterion; arm S and `corpus_full_v3`). The quote
    reads "> 3 standard deviations of average signal or >.5mm framewise displacement"; the label
    reads "global signal change > 3 SD, or framewise displacement". The quote's own words resolve
    to no member, which is correct. Two gaps show: no criterion member for a global-signal
    threshold, and `threshold` holds one number (3.0 kept, 0.5 lost).
  - **fieldmap_less is not forced** (ladouceur_2023, distortion source; arms S, B and C). The
    supplement says '"Fieldmap-less" distortion correction was performed'; the main text says
    field maps were acquired "for correction of field distortions". The label follows the main
    text, the author's decision of 2026-11-19 for hermans_2024, recorded in the label notes only.
    hermans_2024 has the same shape in every arm: `performed` is no, quoting the supplement's
    "Susceptibility distortion correction (SDC) was omitted". No prompt carries the rule (B13).
- **Most values are tokens, so the alias tables have met few real wordings.**

  | Arm (24 papers) | Vocabulary values | Bare member token | In words | Words a table resolved |
  |---|---|---|---|---|
  | S | 407 | 323 | 83 | 20 |
  | B | 360 | 277 | 81 | 14 |
  | C | 365 | 282 | 83 | 13 |

  D1b's audit re-resolved stored wordings, so it could not see a wording the model had replaced
  by its token.
- **15 of 448 aliases do not resolve to their own member** (each alias given as the wording):
  - slice_time_correction.reference, 6: "first slice", "middle slice", "central slice",
    "centre slice", "center slice", "middle of the TR". `specific_slice` has the alias "slice" and
    `middle` has "middle", so two members match and the value stays unresolved;
  - coregistration.method, 3: "FLIRT BBR", "FLIRT with BBR", "FLIRT (BBR)" (`flirt` has "FLIRT");
  - distortion_correction.source, 2: "fieldmap-less", "field map-less"
    (`susceptibility_fieldmap` has "fieldmap" and "field map"); ambiguous since `86cba81`, the
    commit that added them;
  - surface_projection.target_surface, 2: "fsaverage 5", "fsaverage 6" (`fsaverage`'s alias; the
    containment rule at EX/synonym_resolver.py:254-274 drops the shorter alias only when a letter
    or digit follows it);
  - distortion_correction.method, 2: "blip-up/blip-down", "blip up/blip down". The list splitter
    cuts at "/" (EX/extractor.py:1137) before any alias is tried.
  - All 15 predate `ed97a8d`. Before it there were 16: the whole-word rule fixed "infinite impulse
    response", which had matched `fir`'s alias inside "infinite".
  - On distortion_correction.method the same word goes to the opposite member: "fieldmap-less"
    resolves to `fieldmap`.
- **`ed97a8d` cost the versioned tool names.** "SPM12", "SPM8", "SPM5" and "SPM99" resolved to the
  SPM members by substring. As whole words they resolve to nothing. No stored value moved: the 322
  stored wordings change in the same 13 places D1b reported. The quotes of maheu_2011, shen_2013
  and agtzidis_2020 name SPM this way.
- **Token trace: how each stored token is supported by its own quote.** A case is one (paper,
  field, token, quote) in arms S, B and C: 564 cases. Code settles 370: an alias of the token's
  member is in the quote, and no alias of a member the record did not also return. Two
  independent coders coded the other 194 from the quote and the field's definition; a third
  settled 18 disagreements; two codings were corrected afterwards, because the case file had
  listed their spans out of text order.

  | How the quote supports the token | S | B | C |
  |---|---|---|---|
  | An alias of the member is in the quote, none competing (code) | 202 | 195 | 191 |
  | A term names it, and that term resolves to the member | 16 | 24 | 27 |
  | A term names it, and that term does not resolve | 17 | 12 | 14 |
  | Described in other words (an order word, a stated band) | 13 | 11 | 14 |
  | Inferred: nothing is said | 21 | 10 | 8 |
  | Inferred: the order in which steps are listed | 12 | 7 | 9 |
  | Inferred: a convention (a named model, a bare "detrending") | 10 | 10 | 5 |
  | Inferred: a tool's default, or other outside knowledge | 12 | 3 | 3 |
  | Unsupported by the quote | 6 | 0 | 1 |
  | Contradicted by the quote | 4 | 0 | 0 |
  | Total | 313 | 272 | 272 |

  - **Named, not resolving (30 distinct cases):**
    - 6 are text artifacts that the quote check's repair removes and the resolver never sees:
      the "ﬁ" ligature in "ﬁeld map" (poldrack_2015), "B 0" (hagler_2019), "32 k fs_LR"
      (marek_2022). On the repaired text the resolver returns the member for all 6;
    - 2 the repair does not fix: a fused "phaseencode" (hagler_2019) and a term split across two
      spans;
    - 4 are the versioned SPM names above, and 2 are "Fieldmap-less";
    - 13 are wordings the tables lack: six for motion expansion ("6 motion estimates", "six head
      movement components", "six motion-related signals"), "gradient nonlinearity" on the method
      field (only the plural is an alias), "prior to confound regression", "customized", "remove",
      "grand 4D mean normalization to 10,000";
    - 3 are `other` for a tool or design outside the list (BioImage Suite, a Gaussian filter),
      which no alias can return.
  - **Inferred from nothing said (33 distinct):** `fixed_kernel` from a stated kernel size (17,
    in every arm). In arm S only: physio `none` (11) and motion `none` (3) from a regressor list
    that omits them, and `custom` (2) where no tool is named.
  - **Inferred from listing order (18):** slice timing before motion correction (6), filtering
    before or after regression (10), smoothing in template space (2). These are ruling 8's cases.
  - **Inferred from a convention (19):** 16 are ciric_2017's tissue regressors, read off "9
    regressors" or "36P"; 2 are `linear` for a bare "detrending".
  - **Unsupported or contradicted (11 distinct: arm S 10, B 0, C 1).** In arm S:
    - smoothing space `native_surface` where the quote names fsaverage, the grayordinate standard
      space or the 32k fs_LR surface (chen_2015, glasser2016_nature, poldrack_2015), or only
      "surface data" (marek_2022);
    - stc reference `first` for "the start of each volume" (power_2014);
    - `band_pass` with no filter in the quote (chen_2015), `other` as a scrub and a smoothing
      method with no tool named (ciric_2017), `bbregister` from a T1w-to-T2w sentence
      (glasser2016_nature), and bold_pct.
    - In arm C: surface registration `freesurfer_recon` with no tool in the quote (marek_2022).
- **Sweep: constructed wordings sent to the wrong member.** Seven finders probed 1,839 wordings
  over the 39 fields, written from how methods sections and tool boilerplates word each step and
  not taken from the corpus. They reported 60, and all 60 reproduce. Two verifiers judged each
  one. 52 hold under the field's definition and the dated rulings. For 18 of those, the second
  verifier also judged that a paper would word it so and the model would return it in that field
  (2 of the 18 repeat the 15 above). A critic then found 45 more failing probes that the finders
  had not tried, 28 of them in the list splitter and the "other" rule; all 45 reproduce. A
  wording that only stays unresolved was not counted, since that is the designed behaviour (B12).
  By cause, with examples:
  - **a one-word alias inside a longer term:**
    - "0.5 of slice acquisition range" (fMRIPrep's boilerplate) → `specific_slice`, through
      "slice";
    - "native cortical surface" and "subject's cortical surface" → `template_surface`, through
      "cortical surface";
    - "HD-BET" → `bet`; "fieldmap-free" → `fieldmap`; "non-rigid" → `rigid`;
    - "MNI152 2009c symmetric" → MNI152NLin2009cAsym; "fsaverage_sym" → `fsaverage`;
    - "FD-RMS" → `fd_power`; "Fourier basis set (SPM)" → `ideal_fft`;
    - "SynthSeg (FreeSurfer 7)" → `freesurfer_recon_all`; "MSM folding-based registration" →
      `freesurfer_recon`;
  - **an order word that ignores its subject:** "realignment was performed after slice timing
    correction" → `after`, where the field means slice timing relative to motion correction;
  - **a gap in today's TERM_RULES:** "six motion parameters and their first differences" →
    `6param` (the block list has "deriv", not "differ");
  - **an alias that names another tool:** "N3" is an alias of `n4` (EX/coverage_fields.py:433);
  - **the list splitter** (EX/extractor.py:1137-1157):
    - "ICA+FIX" → an unresolved "ICA" beside `fix`; "anatomical and temporal CompCor" loses `a`;
    - "SPM Realign and Unwarp" becomes two unresolved items;
    - "FD > 0.2 mm/TR" and a decimal comma split inside a number;
    - only the innermost of nested parentheses is protected (:1140), so "other (nonlinear
      registration to the T1w (SyN), without a field map)" yields `fieldmap`;
  - **the "other" rule** (EX/extractor.py:1143, 1170-1174):
    - only "other (X)" and "other: X" are recognised, so "other - CONN toolbox (SPM-based)" →
      `spm`;
    - coregistration_cost_function's prompt line offers "other" (EX/coverage_extractor.py:298) and
      the field has no such member, so "other (normalized correlation, not mutual information)" →
      `mutual_information`.

## Part B: proposed change

Each item names what changes, where, and what decides it. "Prompt" means a re-pin; "schema" means a
version bump; "code" means neither.

### B1. Six parameters plus derivatives (schema + code)

- **Schema:** add `"12param"` to MotionExpansion (the six and their first derivatives). Additive:
  patch bump 0.7.4 → 0.7.5, a re-stamp hop.
- **Code, done before the vintage (2026-11-24, the resolver audit):** `coverage_fields.TERM_RULES`.
  - six with derivatives and squares (or quadratic terms) resolves to friston24;
  - any derivative, square, quadratic, expansion or regressor count blocks 6param, so a wording
    no member fits keeps its words;
  - with 0.8.0, the rule "six with derivatives, without squares" resolves to 12param.
  - Stored records keep the member resolved at extraction, so a resolver change reaches them only
    through `scripts/reresolve_terms.py`. It does not reach them on re-read, as an earlier draft
    of this note said.
- **Prompt (call T):** nuisance_motion_expansion lists 12param.
- **Also:** the project vocabulary contract (tests/kb_client/test_vocab_contract.py) and the XCP-D
  and ABCD KB entries, which use friston24, are unaffected.

### B2. Method and warp for intersubject registration (schema + prompt)

- **Schema:** retype `SpatialNormalization.method` and `.warp` to `SpecifiedTerm[...]`, so an
  unmapped term keeps its words. This is structural (a type change), so a lift hop like 0.5.0's
  `_lift_to_specified_term` and a minor bump are needed. See C1 for the version number.
- **Targeting:** add spatial_normalization to call S, with `_spec("S", ...)` rows and alias tables
  for method (fnirt, ants, ants_syn, spm_normalise, dartel, other) and warp (rigid, affine,
  nonlinear). This follows ruling A (PIN:287-289): new fields go in a call, not in
  EXTRACTION_PROMPT.
- **Assembly:** replace the hand-built SpatialNormalization in `_assemble` (EX/extractor.py:1536)
  with `_build`. Target_space and resolution_mm stay in the shared call.
- **Prompt (call S):** two lines, worded like coregistration's: the tool that performed the
  normalization, and the transform class.
- **Touch-points:**
  - the intersubject partial rule (`cobidas.PARTIAL_FIELDS`), which then can include method
    (C2);
  - the hop field lists (EX/citation_hop.py:543, 857);
  - `kb_client/base_pipeline.py:67-88`;
  - `field_diff.py:24-25`.

### B3. One row per dataset (prompt)

- **VARIANT_RULES:** add "datasets, cohorts or samples" to the trigger list, which reaches
  EXTRACTION_PROMPT, call T, call S and the checking pass.
- **One sentence:** "A paper that preprocesses two or more datasets differently gives each dataset
  its own value for every field where they differ, even when one dataset's preprocessing is cited
  rather than stated."
- **Untouched:** the per-acquisition path, which is the separate multi-acquisition route.
- **Expected effect:** glasser2016_nature, marek_2022 and greene_2022 split where the text states
  the difference. Fields that stay unstated per dataset do not split; that is correct.

### B4. Method fields: tool or technique (decision first, C3)

The schema and every prompt define the method fields as the tool. B's "CONN", "clpipe" or
"DCANBOLDproc" follow that definition. The labels' "regression" or "GLM" name the technique, which
no field holds. This is a definition conflict, not a model error. The recommendation (C3) keeps the
tool and fixes the labels. The alternative is a new technique field. Either way:

- **freesurfer_recon is correct for recon-all** (corrected after the 2026-11-24 audit). recon-all
  runs FreeSurfer's spherical registration (`sphere.reg`), and "recon-all" is a deliberate alias of
  freesurfer_recon (EX/synonym_resolver.py:100-110). marek_2022's and ladouceur_2023's values are
  not errors; an earlier draft of this note said they were.
- **A pipeline is not a step's tool** unless the text says the step ran in it. clpipe or
  DCANBOLDproc for the whole analysis is base_pipeline, not nuisance_method. This restates
  EX/coverage_extractor.py:84-85 in each method line.

### B5. No forced vocabulary term (prompt + code)

- **Prompt (`_SHARED_RULES` and EXTRACTION_PROMPT):** "Return the paper's words. Do not return a
  canonical token unless the paper's words are that token or plainly name it; code maps the
  words." This removes the model's half of the 6param, bold_pct and fieldmap_less errors.
- **Code, done before the vintage (2026-11-24, the resolver audit):**
  - **The audit:** every stored wording of the 39 vocabulary fields (304 distinct field and
    wording pairs, held-out papers excluded) was re-resolved with the current code. Still wrong at
    HEAD `0d9122c`:
    - ten motion-expansion wordings resolved to 6param (B1);
    - "optiBET" resolved to bet through the alias "BET", matched inside a word;
    - two "outlier scans entered as regressors" wordings resolved to censor (debatable; kept).
  - **Older flags were stale:** "cubic" → quadratic, "linear, quadratic" → quadratic and
    native_surface → template_surface were stored by older resolvers; today's code does not
    produce them.
  - **Fixed:**
    - aliases match whole words only (a plural "s" allowed);
    - an exact member token is that member before another member's alias can claim it, unless a
      dated ruling sends it elsewhere (volterra → friston24, item 3 of 2026-10-28);
    - TERM_RULES for motion expansion (B1).
  - **After the fix:** 13 of the 304 pairs change, every one as intended (5 to friston24, 7 to
    unresolved, optiBET unresolved).
- **Traced (D1, 2026-11-24; A6):**
  - Both came from the model's token. bold_pct is forced, the case this sentence is written for.
    fieldmap_less is not forced; it is B13's case and leaves this item.
  - **The sentence leaves open what comes back for a value the paper does name.**
    - If the token (as now): the paper's term is still not recorded, and a forced token cannot be
      told from a named one.
    - If the words: the alias tables do the mapping. On the stored arms they carry the first two
      rows of A6's table (S 218, B 219, C 218 of 313, 272, 272). They lose the member of a value
      named in words they lack and of a value described without a term (S 30, B 23, C 28), and
      they bring in the faults of A6: the 15 aliases, the versioned SPM names, the wrong-member
      matches. No stored record shows those faults, because the model wrote tokens.
  - C7 puts a third shape to the author: the model returns the paper's term and its member, and
    code checks one against the other.

### B6. Rulings 8, 12 and 13: inference goes in the inference arm (prompt + code; decision C4)

The firewall stays, because it protects what the extraction arm means: what the paper states. The
rulings describe inference, and every ProvenancedField already has an inference arm beside the
extraction arm (the realignment and KB default fills use it). The proposal:

- **Extraction arm, unchanged:** the paper's words only.
- **A new inference pass (ruling 8, order and other steps):** runs after assembly, in code where
  the inference is mechanical. Examples:
  - stc relative_to_motion_correction from step_order;
  - segmentation performed when tissue signals are extracted;
  - smoothing space from the order of normalization and smoothing.
  Each fill is `inference_status="INFERRED_FROM_TEXT"` with the source fields named. No model
  call.
- **Ruling 12 (tool convention):** the KB carries per-tool conventions (SPM FWHM) and fills the
  inference arm, like `fill_deferred_defaults`. The model never infers it.
- **Ruling 13 (a cited method paper names the method):**
  - a table of method papers (Behzadi 2007 → acompcor; Power 2012 → fd_power; Jenkinson 2002 →
    MCFLIRT) fills the inference arm when the step's citation matches;
  - the citation hop already reads citations, so the match uses its references.
- **Schema needed:** the inference arm today allows only `INFERRED_DEFAULT`, refused on any field
  whose FieldMeta has `inference_applicable=False` (PP:807-812). B6 therefore needs:
  - two new inference statuses, `INFERRED_FROM_TEXT` (ruling 8) and `INFERRED_FROM_CITATION`
    (ruling 13), which are additive enum values;
  - a rule that these two are allowed on every field, since they rest on the paper, not on a
    default. The `inference_applicable` gate stays for `INFERRED_DEFAULT`.
  - It goes in the same schema bump as B1 and B2 (C1).
- **Scoring:** the scorers compare labels to the extraction arm. Labels whose notes say
  "inferred from" or "cited:" would be compared to the inference arm. That is a post-hoc scorer
  addition, reported in its own column like the containment column (C4).
- **What the stored arms hold today (D1; A6):** inferences sit in the extraction arm as extracted
  values: S 55, B 30, C 25 token values. Three groups are mechanical enough for the inference
  pass, each a yes or no for the author (C9):
  - order (ruling 8): slice timing relative to motion correction, filtering relative to
    regression, smoothing space; 18 distinct cases. The first and third are already listed above;
  - smoothing approach: `fixed_kernel` when a kernel FWHM is stated and no iteration wording is
    present; 17 cases;
  - a table of named confound models (9P, 24P, 36P) that gives the tissue regressors; 16 cases,
    all ciric_2017.
  - The rest are not inferences a rule should make: `none` from a regressor list that omits the
    regressor (arm S, 14), `linear` for a bare "detrending" (2). The prompt lines that offer
    `none` need "only when the text says so" (C9).

### B7. A step stated without detail counts as performed (prompt)

- **`_SHARED_RULES`:** "A sentence that names a step as done, without any detail ('the data were
  denoised', 'images were coregistered'), states that the step was performed: `<step>_performed`
  = yes with that sentence; its parameters are missing."
- **The checking pass** gets the same sentence in CHECKING_RULES.
- **Cases:** hermans_2024 (denoised), bakker_2012 and dimitrova_2002 (coregistration).

### B8. Deferral to a pipeline's defaults (prompt + KB)

- **`_SHARED_RULES`:** "When the text says preprocessing used a pipeline's default steps or
  settings ('the default preprocessing pipeline of CONN'), every parameter the text does not state
  is deferred to that pipeline (`target_kind="pipeline"`), and `<step>_performed` is yes for the
  steps the text names."
- **KB:** `fill_deferred_defaults` (kb_client/base_pipeline.py:459-520) then fills from the KB
  where an entry exists. CONN has realignment settings in the KB (2026-11-10). Its full default
  pipeline is a KB entry to write in fmri-defaults-kb, separately.
- **Case:** schwartz_2018.

### B9. Two smaller rules (prompt)

- **coregistration_transform:** "affine means 12 degrees of freedom. A stated count other than 6
  or 12 (9 DOF) is returned in the paper's words." Case: hermans_2024.
- **target_space:** "the template the data were registered to, not a coordinate system the
  results are reported in. When the text names both, return the template." Case: dimitrova_2002.

### B10. The prompt audit patch (decision C5)

- **What it changes:** wording only. Arm C showed no difference from B.
- **Proposal:** fold its text cleanups into this vintage, since every one of those prompts is
  re-pinned anyway, and leave the `AESPA_EFFORT` switch out. The run uses effort medium, as the
  2026-11-15 arms did, and the switch is a request setting, not prompt text.

### B11. An unmatched term says so in the report (code)

- **Now:** a term no member fits is shown in quotes, marked "[from paper]". That is the only
  signal that AESPA holds no vocabulary value for it, so no KB default, inference or pipeline
  setting applies.
- **Change:** the report says it plainly beside the paper's words: "not in AESPA's vocabulary".
  The pseudo-code marks it the same way.
- **Why:** a method released after the vocabulary was written comes through in the paper's words,
  which is correct for a reader reproducing it. The marker tells them that nothing downstream was
  filled for that step.
- **Gate:** a re-render change; old records change only where a term is unresolved, and every
  change is listed.

### B12. A list of unrecognized terms (code)

- **What:** `scripts/term_audit.py`, the 2026-11-24 audit made standing. For each vocabulary
  field, it lists every stored wording with its member, flags partial matches and exact tokens
  sent elsewhere, and lists unresolved wordings by how often they recur across papers.
- **When:** after every run, before scoring.
- **How the vocabulary grows:** a recurring unresolved wording (a new tool, "12-parameter") is the
  signal to add a member and its KB entry, as a dated change with tests. Aliases are not guessed
  ahead of the papers.
- **Privacy:** held-out papers are counted, never shown.
- **Added by D1 (A6):** two code checks join the audit.
  - **Table self-check:** every alias, given as the wording, resolves to its own member. This is
    a test; it fails today on 15 aliases.
  - **Token trace of a record set:** how many values are bare tokens, and for each whether an
    alias of its member is in its quote. Spans are put in text order first; stored order differs
    from text order in 20 of the 55 multi-span cases of D1.

### B13. The main text and the supplement disagree (prompt; decision C8)

- **Now:** no prompt ranks the two. For distortion correction every arm quotes the supplement's
  pipeline-generated summary: "SDC was omitted" for hermans_2024 and "Fieldmap-less" for
  ladouceur_2023. Both labels follow the main text (the author's decision of 2026-11-19).
- **Proposal:**
  - one sentence in the extraction prompts and CHECKING_RULES (EX/prompt_rules.py:33): "When the
    main text and a supplement's automatically generated pipeline description disagree about a
    step, report what the main text states, and quote the main text."
  - a span already records where it came from (`span_in_supplement`, EX/batch.py:318-326), so the
    report can mark a value quoted only from the supplement. No schema change.
- **Untouched:** a supplement that adds detail the main text does not state.

### Prompts re-pinned

- **Re-pinned:**
  - EXTRACTION_PROMPT and PER_ACQUISITION_EXTRACTION_PROMPT (B3, B5, B9);
  - TEMPORAL_VOLUME_PROMPT (B1, B5, B7, B8);
  - SPATIAL_PROMPT (B2, B4, B5, B7, B8, B9);
  - VERIFIER_PROMPT (B3, B7).
- **Not touched:**
  - MOTION_METHOD_PROMPT (frozen by the motion probe);
  - the hop, release, software, gate and resolution prompts.
- **If C7 to C9 are ruled in,** they change text inside the prompts already listed and add none
  to the list: `_SHARED_RULES` and EXTRACTION_PROMPT (C7, B13), the field lines of calls T and S
  (C9), CHECKING_RULES (B13).

## Part C: decisions for the author

- **C1. Schema version.**
  - The change: B1 is additive (0.7.5). B2 is structural (a minor bump).
  - The conflict: multi-echo is designed as 0.8.0 and not built.
  - Recommendation: this change is 0.8.0, and multi-echo becomes 0.9.0 when built.
  - Alternative: B2 without the retype keeps bare Literals with "other" and loses unmapped words
    (0.7.5 only).
- **C2. The intersubject partial rule after B2.**
  - Recommendation: once method and warp are extracted, extend the rule to {target_space,
    resolution_mm, method, warp} for volume.
  - Why: this matches the labels that are reported (glasser2016_nature) and partial (li_2024,
    schwartz_2018, dimitrova_2002).
  - Ruled 2026-11-24 over extracted fields, so the extension follows the same ruling.
- **C3. Method fields: tool or technique.**
  - Recommendation: keep the tool, the schema's definition since 0.3.0 and what the KB and
    software rows rely on.
  - The cost: relabel nuisance and scrub `method` values that name a technique ("regression",
    "GLM", "censoring") to the tool the paper names, or blank where none is named.
  - Alternative: add a `technique` field (structural, more labels).
- **C4. Rulings 8, 12 and 13.**
  - Recommendation: the inference arm (B6), not the extraction prompts, with a dated post-hoc
    column comparing "inferred from" and "cited:" labels to it.
  - Alternative: allow the model to infer in the extraction arm. This breaks the firewall, which
    the extraction results since 2026-10 are built on.
- **C5. The audit patch.** Recommendation: fold in its text cleanups; leave the effort switch out.
- **C6. The run.**
  - Recommendation: Fable 5.2 only, one arm, on the full corpus (the 17 newly labelled papers
    included), with every tested_lit folder as `--corpus`.
  - A Sonnet 5.5 arm would be priced separately before any run.
  - **Ruled: no run yet.**
  - **Measured cost:** arm B of 2026-11-15 metered $42.10 over 21 papers, $2.00 per paper. An
    earlier figure of $1.72 averaged arms B and C and is superseded. Per paper, about 8 calls each
    send the methods text (13,000 to 19,000 input tokens per call). The shares, from the stored
    call meters (`run.calls` in `results/fable_arms_bc/papers/B_*.json`):

    | Call | Share | Input / output tokens per call |
    |---|---|---|
    | Checking pass | 22.7% | 18,967 / 7,603 |
    | Call T | 21.9% | 18,943 / 7,171 |
    | Call S | 16.1% | 17,294 / 4,598 |
    | Shared extraction | 10.2% | 17,870 / 1,561 |
    | fMRI gate | 7.9% | 18,856 / 206 |
    | Motion | 6.8% | 13,113 / 786 |
    | Release, resolution, the software checks and the rest | about 14% | small |

    Input and output each make up about half the cost.
  - **Savings options:** a design addition; no model call is needed to build them.
    - **Replay unchanged calls:** the gate, motion, release and resolution prompts are not changed
      by this vintage (about 21% of the cost). A replay mode taking their outputs from the stored
      record saves about $0.40 per paper.
    - **A cheaper gate:** skip it for corpus papers already known to be fMRI, or send the abstract
      only. Saves about $0.15 per paper.
    - **Prompt caching:** unverified. Each call has its own tool schema, which may prevent a shared
      cached prefix; check the API's caching rules before counting on it.
    - **Effort:** low effort on the small calls only. The checking pass and calls T and S stay at
      medium.
  - **Estimates:**
    - with the first two options, about $1.45 per paper: 29 papers (the 24 with Fable records and
      the 5 missing) about $42, the 45-paper corpus about $65;
    - without them, about $58 and $90.

### Put to the author after D1 (2026-11-24); ruled 2026-11-25 ("C7 ok, C8 ok, C9 ok")

- **C7. What the model returns for a vocabulary field.**
  - The facts (A6): today the model returns the member's token and the paper's term is not
    recorded. B5's sentence leaves open which of the two comes back. If it is the words, the
    alias tables do a mapping they have so far done for 20 of arm S's 407 values.
  - Recommendation: both. The model returns the paper's term, copied from the quote, and the
    member it reads that term as (or none). `SpecifiedTerm.verbatim` then holds the paper's term
    for every value, which is what the 0.5.0 rule says it holds. The alias table checks the
    model's member instead of choosing it:
    - the table resolves the term to the same member: resolved, as now;
    - the table has no alias for the term: the model's member stands, marked as the model's
      mapping, and B12 lists the term as an alias candidate that came from a paper;
    - the table resolves the term to another member: the value is kept in the paper's words,
      flagged for the checking pass and listed by B12;
    - a member returned with no term from the quote is refused. That stops an inference from
      silence (physio `none`).
  - Cost: one more string per vocabulary value in calls T and S and the shared call (additive,
    in 0.8.0 with B1, B2 and B6), one more value of `resolution`, and the same re-pin.
  - Alternative A: B5 as written, with D2b's table fixes. A value the paper describes in words
    no alias holds loses its member until an alias is added.
  - Alternative B: keep today's contract and add only the rule against forced tokens. The
    paper's term stays unrecorded.
- **C8. The main text against the supplement (B13).**
  - Recommendation: the main text wins when the two disagree, as labelled since 2026-11-19.
  - Alternative: record both as variants, one per source.
- **C9. Smaller additions D1 points to.** Each is a separate yes or no.
  - Schema, in 0.8.0:
    - a scrub criterion member for a global-signal threshold (schwartz_2018);
    - one threshold per criterion, where today one number serves a list of criteria;
    - a fieldmap-less member on distortion_correction.method. Without it, D2b's block keeps
      "fieldmap-less" in the paper's words there;
    - `other` on coregistration cost function, which the prompt line already offers. The
      alternative is to drop "other" from the prompt line.
  - Table: "N3" as an alias of `n4`. Keep it (one family of methods) or remove it (a different
    algorithm, the one FreeSurfer's nu_correct runs).
  - Prompt, calls T and S:
    - `none` for physio regressors, motion expansion and detrend "only when the text says none
      was used";
    - smoothing_approach, either defined ("fixed_kernel: a kernel of a stated FWHM") or left to
      the inference pass (B6).
  - Inference pass (B6): the three mechanical groups listed there.

### Put to the author after D2b (2026-11-25); ruled the same day ("C10 ok ... C14 ok")

Each fact below was run on 2026-11-25 under HEAD `f59372b` and under the D2b working tree with the
old-against-new resolver comparison of Part D; "both" means the two give the same result.

- **C10. The two items of C9 that had no recommendation.**
  - "N3" as an alias of `n4` (both: "N3" → `n4`). Recommendation: remove it. N3 is a different
    algorithm, and under C3 a method field is the tool, so the alias marks a wrong member
    resolved. The term then stays in the paper's words until an `n3` member is added.
  - smoothing_approach. Recommendation: the inference pass (B6). A paper that states a kernel
    size does not state the approach, and C4 put inference in the inference arm.
- **C11. "or" between two list items.**
  - Both: "FD > 0.2 mm or DVARS > 5%" is one item that names two members and stays unresolved.
  - HEAD resolved "FD > 0.2 mm/TR or DVARS > 5%" to `fd_power` and `dvars` only because the slash
    of "mm/TR" cut the item. D2b holds a unit ratio whole, so that wording is unresolved too.
  - Recommendation: make "or" a separator for scrub.criterion alone. There it joins two criteria
    that are both applied; in a tool or method list it joins alternatives of which one was used.
- **C12. "SPM" as a bare alias, and the release list.**
  - Both: "CONN toolbox (SPM)" → `spm` and "CAT12 (SPM)" → `spm_segment`. The alias matches
    "SPM" wherever it stands as a word, so a toolbox that runs on SPM becomes SPM's own tool.
  - A release is stricter since D2b: it resolves only as the whole wording. So "run in SPM 12"
    resolves (the alias reads "SPM") and "run in SPM12" does not.
  - Recommendation: give the bare alias the release's two rules (resolve as the whole wording,
    name the member elsewhere), together with C7. Once the model returns the paper's term and its
    member, a term the table does not resolve keeps the model's member, so the stricter table
    costs no value and stops the toolbox case.
  - The release list is 99, 2, 5, 8, 12 and 25, each with or without "b". "SPM96" and its
    neighbours name the member and do not resolve. Add them (94 to 97), or leave the list as it is.
- **C13. Terms the vocabulary holds under another wording.** Each is a yes or no.
  - Alias candidates from stored records: "24-regressor model of motion" (`friston24`; the table
    holds the plural "24 regressors") and "ICBM 152 Nonlinear Asymmetrical template version 2009c"
    (MNI152NLin2009cAsym). Section 3 of the audit lists the rest by recurrence.
  - Family names. D2b keeps the report's note off "fs_LR", "MSM", "CompCor", "Montreal
    Neurological Institute" and "ICBM" (`coverage_fields.FAMILY_NAMES`, read for the note only).
    They could become underspecified terms of their tables, as "MNI" is; that changes their
    resolution status from unrecognized to underspecified.
  - What may follow a mesh density. "fsaverage 6" resolves; "fsaverage 6 surface" stays
    unresolved, because a word after the number may be what it counts ("fsaverage 6 mm"). A short
    list of nouns (surface, space, template, mesh) could be allowed to follow.
  - The wrong-member matches of the D1 sweep that D2b did not take (both, unchanged):
    "non-rigid" → `rigid`; "MNI152 2009c symmetric" → MNI152NLin2009cAsym; "fsaverage_sym" →
    `fsaverage`; "FD-RMS" → `fd_power`; "Fourier basis set (SPM)" → `ideal_fft`; "SynthSeg
    (FreeSurfer 7)" → `freesurfer_recon_all`; "MSM folding-based registration" →
    `freesurfer_recon`; "realignment was performed after slice timing correction" → `after`.
- **C14. Three behaviours found while building, left as they are.**
  - Negation is not read. Both: "white matter and not the gray matter" → `white_matter` and
    `gray_matter`; "ROBEX (not BET)" → `bet`. D2b only stops a negated first item from borrowing
    a head noun. With C7 the model's member is checked against the term, which covers most of it.
  - The detrend rule of 2026-10-28 has two edges. It raises `none`: the value "none" with the
    quote "No linear detrending was applied" becomes `linear`. And it is not applied to a value
    the checking pass supplies, because `checker_promotion.promote` runs after it.
    Recommendation: leave `none` alone in the rule, and apply the rule inside `promote`.
  - The 2026-06 collapse still drops a shorter member named apart from its longer form:
    "fsaverage, then fsaverage5" reads as `fsaverage5` alone. The whole-word rule and the
    longer-alias rule now cover the case it was written for.

### Put to the author after D2c (2026-11-25)

Each fact below was run on 2026-11-25 under HEAD `4dd097b` and under the D2c working tree with the
old-against-new resolver comparison of Part D; "both" means the two give the same result. C15 to
C19 and C22 come from the D2c build, its mapping and its reviews. C20 and C21 are the two lists
that stood under D2c in Part D until now, with a recommendation each. C20 also holds faults in
older code that came up during D2c (among them the word edge of the HD-BET block, the dashes the
text repair does not map and the quote check's word reader).

- **C15. One reading of a family value in the quote check.**
  - The check of 2026-10-26 accepts an underspecified value when ANY family term of its field
    stands in the quote. For the family names of C13 that rule failed both ways: "fs_LR32k" was
    refused on a quote that holds it letter for letter, and "MSM" passed on a quote that names
    only FreeSurfer. D2c therefore reads an underspecified value that holds only such a name by
    its own words, the check an unrecognized term met before D2c, and the older family terms by
    the older rule.
  - The older rule still lets a value pass on another term's quote ("MNI152" on "standard
    space") and a value that says more than its quote ("MNI152" on "MNI space"). Since D2c it
    also reads a blocked term that holds one of the older family terms: "MNI152 2009c
    symmetric" passes on "standard space", where under HEAD it had the asymmetric member and
    did not.
  - Recommendation: one rule for every family value. It is supported by its own words in the
    quote, or by a family term that its own words hold. On the 383 stored underspecified values
    (1,031 record files; 38 of the values are in held-out papers, counted only) the older rule
    and this one agree on every value.
- **C16. The bare alias "FreeSurfer".**
  - Both: "SAMSEG (FreeSurfer)", "aseg (FreeSurfer)" and "FastSurfer (FreeSurfer-compatible)"
    resolve to `freesurfer_recon_all` (segmentation), and "FreeSurfer's mri_watershed" does too
    (brain extraction). Of FreeSurfer's tools D2c blocks SynthSeg only, the ruled case
    ("SynthSeg (FreeSurfer 7)"), on both fields. A list of FreeSurfer's tools cannot be closed,
    as the list of SPM toolboxes could not (C12).
  - Recommendation: C12's treatment. The bare alias resolves as the whole wording and names the
    member elsewhere, built with C7 in D4.
- **C17. Neighbours of the eight matches, and of the "or" rule.** Each is the fault of its ruled
  neighbour in a wording no ruling names (both, unchanged, but for the bullet that begins "Since
  D2c"). Each is a yes or no:
  - "semi-rigid" → `rigid`; "non-affine" → `affine`. Recommendation: block both.
  - "Fourier series regressors" and "Fourier set (SPM)" → `ideal_fft`. Recommendation: block a
    Fourier set, series or regressors, as the basis set is blocked.
  - "FD (RMS of the six realignment parameters)", "RMS framewise displacement", "FD(RMS)" and
    "RMS (FD)" → `fd_power`. Recommendation: the block reads "RMS" anywhere in an item that
    names FD.
  - Three spellings of ruled forms: "FD_{RMS}" and "FD-RMSs" → `fd_power`, "after STC1" (a
    footnote digit) → `after`. Recommendation: add the brace, the plural and the digit to the
    two blocks.
  - Spellings of the symmetric mesh and template that the two blocks do not read: "fsaverage
    (symm.)", "fsaverage symetric" and "fsaverage_LRsym" → `fsaverage`; "MNI152 2009c symm." →
    MNI152NLin2009cAsym. Recommendation: leave them. A list of abbreviations and misspellings
    cannot be closed, and with C7 the model's member is checked against the term.
  - "after correcting for slice timing" and "after 3dTshift" → `after`. Recommendation: leave
    them. The forms name tools and verbs, and that list cannot be closed; with C7 the model's
    member is checked against the term.
  - Aliases of the scrub criteria that read inside a description, as an item of its own or
    after a comma. DVARS written out ("root mean square of the temporal derivative > 0.5%")
    resolves to `fd_jenkinson` through the bare "root mean square"; "an average BOLD change > 3
    SD" resolves to `bold_pct` through "BOLD change", with a threshold that is no percentage;
    "the relative RMS intensity difference to the reference volume" resolves to `fd_jenkinson`
    through "relative RMS". The "or" rule of D2c parts none of them off. Recommendation:
    replace the bare "root mean square" by "root mean square displacement", and leave the
    other two with C7. Of the 193 stored scrub criteria, 9 resolve to `fd_jenkinson` (6
    through "Jenkinson", 3 through "RMS displacement") and none through the bare alias.
  - Since D2c: "framewise displacement (FD) or relative RMS displacement > 0.3 mm" is two
    criteria, `fd_power` and `fd_jenkinson`, where the "or" gives a second name of one measure.
    HEAD left the item unresolved, and gave the same two members with a comma in place of the
    "or". Recommendation: leave it. The wording does not tell a second name from a second
    criterion, and with C7 the model's reading is checked against the table's.
  - The "or" rule reads a bare criterion and nothing wider (both, unchanged): "volumes with FD
    > 0.5 mm or DVARS > 0.5%", "FD threshold of 0.5 mm or DVARS threshold of 5%", "DVARS > 1.5
    standard deviations above the mean or FD > 0.5 mm" and a side with a citation stay one
    unresolved item. Recommendation: leave it. Each addition is a word beside the name, and
    with C7 the model returns the items and their members.
- **C18. Two alias candidates.** smith_2013 writes "MSM folding" (MSM driven by folding alone)
  and "MSM multimodal" (MSM also given myelin maps and resting-state network maps). Both are
  family terms since D2c and have no member. Recommendation: add them, as aliases of `msm_sulc`
  and `msm_all`.
- **C19. The detrend rule and a negation in its quote.** The rule reads the member and the quote,
  and no negation in the quote (both, unchanged):
  - an extracted term that resolved to nothing takes the order its quote names, also where the
    quote rules it out ("detrended" with "No linear detrending was applied" → `linear`);
  - an order is raised by a quote that rules the higher order out ("linear" with "linear, but
    not quadratic, trends were removed" → `quadratic`). Since D2c that holds for a supplied
    order too;
  - `rechecks.recheck_record` restores a stored detrend value without the rule, and the two
    mirror scripts apply it.
  - Recommendation: leave the first two with C7, which checks the model's member against the
    term. Apply the rule in the re-check too, so that every path that fills the field agrees
    with the mirrors.
- **C20. Faults the reviews found in older code** (both, unchanged):
  - The friston24 rule reads neither a negation nor "least squares": "six motion parameters and
    their derivatives but not their squares" and "... estimated by ordinary least squares"
    resolve to `friston24`. Recommendation: rebuild it as one closed pattern on the whole
    wording, as D3 built `12param`.
  - A derivative the rule does not read lets the 6param alias through ("... and their
    derivitives" and "... their temporal gradients" → `6param`). Recommendation: leave it. A
    list of misspellings and synonyms cannot be closed, and with C7 a table member that differs
    from the model's keeps the paper's words.
  - No alias table reads a negation. "no fieldmap" and "without a field map" resolve to
    `fieldmap` on the method field and to `susceptibility_fieldmap` on the source field, and
    "no DVARS" as an item of its own (after a comma) resolves to `dvars`. The "or" rule of D2c
    parts no such side off, since a negation is a word beside the name. Recommendation: block
    the two fieldmap members on "no" or "without" before the word, as on the "-less" forms;
    leave the list items with C7, since a general rule would also read "non-linear".
  - The block of D2b that keeps `bet` off "HD-BET" reads its word edge with `\b`, for which an
    underscore is no edge: "HD-BET_mask" → `bet`. Recommendation: give it the alias table's
    edge, as the block of D2c on "FD-RMS" has.
  - On the source field the aliases of `fieldmap_less` read "field map less than ideal", and
    "fieldmapless" swallows a fieldmap named beside it. Recommendation: the source field takes
    the closed whole-item rule the method field has, and loses the aliases.
  - The list splitter. Recommendations: drop the optional whitespace that makes it quadratic on
    a long run of spaces (6 s at 20,000), which changes no item; let "plus" part two scrub
    criteria under the rule of C11; read "AND" and "OR" as their lower-case forms; leave the
    qualifier a comma cuts off ("DVARS, within the white-matter mask") and the slash inside one
    term ("signal/noise" is two items), limits of list fields.
  - The text repair maps seven Unicode hyphens and dashes to "-", and not the 18 others of the
    Unicode dash category (the horizontal bar U+2015 among them). A ruled form written with one
    of those keeps its wrong member ("non", the bar, "rigid" → `rigid`), and an alias written
    with one is not matched.
    Recommendation: map every character of the Unicode dash category at the next vintage; the
    repair is read by every resolver and by the quote check, so it needs its own gates.
  - The quote check's word reader joins the article "a" to a number that follows it, so an alias
    that begins with a digit is not found after "a" ("a 24-regressor model of motion").
    Recommendation: fix it with the quote check of C15.
  - The pseudo-code prints "none" for a KB-inferred term that has a member and no words.
    Recommendation: fix it in D5, with the display of the inference statuses.
  - `extractor._apply_resolved_citations` writes past the `inference_applicable` gate, and the
    record then fails to parse. Recommendation: fix it in D5; it is inference-arm code.
  - `migrate_to_current` overwrites `written_under` on a document that states its origin, accepts
    a stamp above the current version, and lets a NaN threshold and an empty extracted list
    through. Recommendation: refuse each at the next schema bump (0.9.0); no stored record is
    affected (0 of 1,014 hold a migration record).
- **C21. Wordings D3 left unresolved on purpose** (both, unchanged): "motion parameters and
  their derivatives" with no count; six with derivatives followed by anything; first
  differences and "6P"; "six regressors and their derivatives"; the global signal with no
  threshold in standard deviations; a fieldmap-less wording followed by anything outside its
  short list ("fieldmap-less SyN-based SDC"), "fieldmap-free" and "SyN-based" on the method
  field.
  Recommendation: leave them until C7. Each then keeps the member the model reads, marked as the
  model's, and the audit lists the wording as an alias candidate.
- **C22. For D4: a block and the model's member.** Once the model returns the term and its
  member (C7), a term the table leaves unresolved keeps the model's member. A blocked "after"
  may then come back as the model's `after`.
  - A value of the shared call is one string: its prompt asks for the member where the
    paper's term maps to one, and for the paper's term otherwise. A term it returns in the
    paper's words meets the field's blocks since D2c. A member it returns has no term beside
    it, so no block reaches that member (both, unchanged): a returned `MNI152NLin2009cAsym` is
    supported by the quote "Images were warped to the MNI152 2009c symmetric template",
    through the alias "MNI152 2009c" in the quote.
  - Recommendation: a member the field's block refuses for the term is refused from the model
    too; the value keeps the paper's words and is flagged.

### Put to the author after D4 (2026-11-28); C30, C36, C37, C40, C41 and C43 ruled the same day ("ok approve")

Each fact below was run under HEAD `ffdc07b` and under the D4 working tree ("D4"), the last time
on 2026-11-28; "both" means the two give the same result. The sentences and wordings are
constructed, but for the three stored values C27 counts. C23 to C29, C37, C39, C40 and C42 are
choices D4 had to make to build the ruled items. The others but C32 and C34 are what the build,
its mapping and its reviews found beside the ruled items. No change that a recommendation asks
for was built in D4; the six ruled on 2026-11-28 are built in D4b (Part D), and each of those
decisions reads below as it was put. C32 is a part of a ruled item (B13's mark in the report) that D4 does not build,
and C34 carries an earlier recommendation over (C16).

- **C23. C7's refusal and the rule of 2026-11-09.** Item 2 of 2026-11-09 left every category to
  the checking pass and matched only tool names and numbers against the quote. C7 says "a member
  returned with no term from the quote is refused". D4 reads C7 as the later ruling for the
  fields that have members.
  - D4: the value "before" with the member `before`, beside the sentence "The band-pass filter
    and the nuisance regression were both applied.", is refused
    (`value_unsupported_by_quote`). Under HEAD the same value was kept.
  - The whole value is refused, not the member alone: a value with no term in its quote is the
    inference from silence C7 names, and its words are not the paper's either.
  - A list is refused whole when one of its terms has no term in the quote, as HEAD refuses a
    list for one tool name its quote does not hold.
  - An answer with no member slot is read as before: a value the checking pass supplies, and a
    re-check of a record made before D4.
  - Recommendation: confirm this reading.
- **C24. An empty member.** The prompts ask for a member, or "-", on every such field. D4 reads
  an empty or absent member as no statement about the reading: the alias table's reading
  stands, as under HEAD ("white matter" with no member is `white_matter`). C7's refusal still
  applies to such an answer: "before" with an empty member, beside the sentence of C23, is
  refused. Only "-" is the model's "none of the members".
  - Recommendation: keep. Read as "-", an empty slot would take the table's member off every
    value of a model that leaves the slot out.
- **C25. Three refusals of the model's member beyond C7's four cases.** C7 lets the model's
  member stand where the table has no alias for the term. D4 refuses it in three cases. In each
  the paper's words are kept, a note is recorded, and the checking pass is told.
  - A block of the field keeps the member off the words (C22, built as recommended): "non-rigid"
    read as `rigid`.
  - The words are a family term: "MSM folding-based registration" read as `msm_sulc` stays a
    family term.
  - The table ties the member to a number that is not there: "grand mean" beside the intensity
    value 100 is not `fsl_grand_mean_10000`.
  - Recommendation: keep the three.
- **C26. A term that names members without resolving keeps any member the model gives.** That
  is the premise C12 was ruled on. D4: "CAT12 (SPM12)" read as `other` is `other`, the model's
  reading; "CONN toolbox (SPM)" read as `spm` is `spm`; "SPM12 in MATLAB" read as `custom` is
  `custom`; "FLIRT and bbregister" read as `ants` is `ants`.
  - The second build refused every member but the one the words name. Its review showed the
    cost: `other` was refused for "CAT12 (SPM12)" and `dartel` for "DARTEL (SPM12)", and the
    SPM member was the only one such a wording could take. The refusal was taken out.
  - Recommendation: keep it as built. The report marks such a member as the model's reading,
    and the checking pass reads the sentence.
- **C27. A value cut out of a blocked form.** A block reads a term. A value that copies part of
  the paper's phrase passes it: "rigid" quoted from "a non-rigid transformation" is `rigid`,
  and "six motion parameters" quoted from "six motion parameters and their derivatives" is
  `6param` (both, unchanged: HEAD records the same from the token).
  - The second build read the block against the quoted sentence as well. Its review found
    right members taken off on chance matches: "ordinary least squares", "24 participants" and
    "expanded" in the sentence each took `6param` off "six motion parameters". In the six
    stored record sets, three values hold a member whose block reads their sentence and not
    their own words: two are such chance matches (gordon_2014, vanderwal_2016) and one is a
    wrong member (ladouceur_2023). The reading was taken out.
  - The prompts now ask for "the whole phrase ... with every word that bears on which member
    it is".
  - Recommendation: leave it to the prompt and the checking pass for this vintage. If the run
    shows such values, give each block that needs it a pattern of its own for the sentence.
- **C28. The checking pass's values have no member.** A value the checking pass supplies is one
  string, read by the alias table as under HEAD. C7's contract does not reach it: a supplied
  term the table does not know stays without a member, and no refusal of C23 or C25 applies.
  - Recommendation: leave it for this vintage. Giving the verdict a member slot changes the
    checking pass's request schema and its prompt again.
- **C29. The detrend rule after the member check** (beside C19). The rule of 2026-10-28 gives
  the field the highest order its sentence names. D4 withholds it from a term the member check
  left without a member, where the answer carried a reading ("-" or a member of the field):
  "No linear detrending" read by the model as `none` and by the table as `linear` keeps its
  words and gets no member, and a diagnostic records that the rule would have given `linear`.
  A term that has a member is raised as before, the model's own member included. A re-check
  still does not apply the rule (C19).
  - The model's `none` stands for a term the table leaves unresolved, and the rule leaves
    `none` alone (C14): "linear and quadratic trends" read as `none`, beside "Linear and
    quadratic trends were removed.", is recorded as `none`. HEAD gave that value `quadratic`
    from the sentence.
  - Recommendation: keep.
- **C30. The request schemas are not pinned.** Three of the class docstrings that are sent to the
  model with the request are D4's: two are new (`TermFieldResult`, `TermVariantResult`) and one
  was reworded (`PreprocessingExtraction`). Five request schemas changed. The pin test covers the
  prompt constants only, so a later change to these texts moves no hash.
  - Recommendation: pin the tool schema of every response model beside the prompt hashes,
    before the run (D6).
- **C31. B9's count rule rests on the prompt.** The lines of the coregistration transform and
  the normalization warp say that a count other than 6 or 12 is returned with member "-". No
  rule of the table says it: "9 degrees of freedom" with the model's `affine` is recorded as
  `affine`, the model's reading, on both fields (D4). Where the wording prints the member's
  name beside such a count, the table reads that member: "a 9-parameter affine transformation" is
  `affine` (the coregistration transform under HEAD, both fields under D4). With the model's
  "-", as the lines ask, the term is then kept with no member, and its note says the table reads
  `affine` (D4).
  - Recommendation: a block on `rigid` and `affine` for a stated count that is not theirs, as
    one closed pattern, built with C17.
- **C32. B13's mark in the report.** B13 also proposed that the report mark a value quoted
  only from the supplement. D4 builds the prompt sentence and not the mark.
  - Recommendation: build it with the display work of D5.
- **C33. The hop and the intersubject row.** Call S now asks the method and the warp of spatial
  normalization, so the hop asks a cited paper for those two and no longer lists the row as
  outside its calls. Target space, resolution and the surface kind are asked by no hop call, as
  under HEAD.
  - Recommendation: the hop's report line says which fields of the row were not asked.
- **C34. C16 was recommended for D4 and has no ruling.** It is not built. The rule C12 needed
  (`TermRules.alone`) exists now, so C16 is one entry on each of the two fields, with the gates
  of C12. Until then the bare alias resolves inside a longer wording, and a model's `other` for
  it differs from the table's member: "SAMSEG (FreeSurfer)" read as `other` is kept with no
  member, since the table reads `freesurfer_recon_all` (D4).
  - Recommendation: rule on C16, and build it before the run if ruled in.
- **C35. Who reads the model's member as a member.** The KB's dependent defaults
  (`kb_client.base_pipeline._member_of`) and the hop's rule `rigid_no_nonlinear` read a term's
  member whatever its status. A member that is the model's reading drives them as a
  table-resolved one does. The report marks such a member; the pseudo-code and the checking
  pass's draft do not.
  - Recommendation: accept for this vintage, and decide with D5 whether an inference may rest
    on the model's reading.
- **C36. A normalization in two stages.** The warp is one term. No rule says which member "an
  affine registration followed by a nonlinear warp" takes; the table resolves no member for it
  and the model's member stands, `nonlinear` or `affine` (D4).
  - Recommendation: one sentence on the warp's line (the class of the last stage), at this
    vintage if ruled before the run.
- **C37. "other" and "-".** D4 tells the model, in every call, that the member is "-" for words
  that mean none of the listed members, and that a tool or method the list does not name is
  `other` where `other` is listed, with the paper's words for it. Calls T and S add that such a
  tool takes "-" where `other` is not listed. The shared call alone adds that "-" is for a term
  that does not say which one (a generic term, a family name without its variant). Calls T and S
  have no sentence on such a term, and a model may read it as an unlisted tool there: "FSL tools"
  on the coregistration method read as `other` is recorded as `other`, the model's reading, and
  read as "-" it has no member (D4).
  - Recommendation: confirm, and add the shared call's sentence on a term that does not say
    which one to the rule "Fields with members" of calls T and S before the run. That moves
    two hashes.
- **C38. What the scripts cannot know.** A record keeps what the model wrote in `member` only on
  a diagnostic. `reresolve_terms.py` leaves four kinds of term as stored: a term stored as
  `other` and a member that is the model's reading (both as before D4), and, since D4, two kinds
  of the extraction's own term that holds no member: a term kept in the paper's words because the
  readings differ, for as long as today's table reads a member for its words, and a detrend term
  from which the rule was withheld. Every other term of the fields the script reads is read again
  with today's table (C43 names the one field with members that neither script reads). The audit
  shows the two kinds D4 adds as stored.
  - A member that is the model's reading is left as stored also under a later table whose
    block would refuse it for those words: "a deep network" read as `synthstrip` stays
    `synthstrip`, and the audit still lists it as the model's member, where a new extraction
    under that table keeps the words with no member (D4).
  - A value with no diagnostic (the model agreed with the table, or declined where the table
    had no member) cannot be put before the member check again.
  - A term whose note names a member the check refused (blocked, on a family term, gated)
    takes today's table member after a table change, also where that is not the member the
    model read. A new extraction would keep such words with no member.
  - A note names its item by its words. Where the same words stand twice in one list and one
    copy was kept ("white, CSF, white and gray matter", the second "white" kept), the
    scripts keep every copy that holds no member and that today's table reads a member for.
    Under a later table that reads the bare "white" as a member, the first copy, which the
    model declined at extraction, is left as stored with the kept one (D4).
  - Recommendation: with D5, store the model's member for every such answer on the record, and
    let the scripts run the member check itself.
- **C39. The quote of a wording that C12 stops from resolving.** C12 gives up the member of
  "CONN toolbox (SPM)" on the premise that the stricter table costs no value. Under HEAD the
  alias resolved the wording, so its value was supported by a name of SPM's member in the
  quote: beside "Regression was done in CONN, which runs on SPM." HEAD kept it as `spm`.
  - D4 keeps that reading of the quote for the wordings C12 alone stops: the table gave the
    wording a member until C12, and nothing but C12 keeps it from that member now. Beside the
    same sentence the value is kept with no member (no member slot, or "-"), and kept as `spm`,
    the model's reading, where the model gives that member. Read as `other` it is refused: only
    the words count for any other member.
  - The names are read as HEAD read them, by the tokens of the quotes joined, and the same
    way with no member and with the alias's member. The words themselves are read as any
    term's (C23). A stopped wording that is not tool-shaped ("the spm toolbox") is checked
    only where it has a member: with none it is kept unchecked, as under HEAD.
  - A wording the table never resolved is read by its own words (both): "3dTproject (SPM)" and
    "CAT12 (SPM12)" beside that sentence are refused.
  - The support is any name of the member, as under HEAD: "CONN toolbox (SPM)" on the
    coregistration method is kept beside "Functional images were coregistered to the T1
    image.", through the alias "coregister" of `spm_coreg` (both; HEAD with the member).
  - Recommendation: keep. The alternative reads such a wording by its own words alone and
    loses a value HEAD kept wherever the sentence words it otherwise.
- **C40. Prompt wording that no ruling gives.** The rulings quote a sentence for B3, B7, B8,
  B13 and two for B9, and the prompts carry them: B3's, B13's and B9's on the target space
  word for word; B7's and B8's with double quotation marks and the prompts' own words for the
  statuses ("yes", "missing", "deferred"), and B8's with the additions below; B9's on the
  transform reworded as below. A test builds B7's and B8's prompt sentences from the rulings'
  by those changes. B5 quotes a sentence too ("Return the paper's words. Do not return a
  canonical token unless ..."), and the prompts do not carry it: C7's ruling took the term with
  its member over B5 as written, and the rule on value and member stands in its place. The rest
  of the new text was written for D4:
  - whole rules: "Fields with members" in calls T and S and the paragraph at the top of the
    shared call (C7), with the lines on `member` in each prompt's description of the output;
    the threshold format (C9); the line on smoothing_approach (C10); the opening of the
    normalization section (B2); and one sentence of the checking pass (what a draft line
    shows for a member and for a value with none; that the reason slot may hold a note);
  - B4's rule on each method line, in one sentence: "A pipeline or package named for the
    whole analysis is NOT this field, unless the text says this step ran in it";
  - additions to a ruling's sentence: in B8's the label "A pipeline's defaults:", the three
    fields of a deferral, and "<toolbox>" where the ruling's example names a toolbox; after
    B13's, two sentences (where the supplement begins in the text; detail only the supplement
    states is reported as usual); in B9's on the transform, rigid glossed as 6 degrees of
    freedom beside affine as 12, the example written out ("9 degrees of freedom"), and the
    count returned "with member "-"";
  - smaller rewordings: the shared call's FIREWALL paragraph and its examples speak of a
    value and a member ("A member is correct ONLY when the paper's own text names or
    describes it"); "For the six targeted Layer-2 fields" lost its count, and the sentence
    after it became "A field with members takes value and member as said at the top."; "A
    cost function alone is NOT a tool"; the line of the distortion method no longer says to
    write other as "other (the paper's own words for it)"; the gloss of `after` on the
    slice-timing order; call S's opening sentence names the two fields of intersubject
    registration; one dated heading of the checking pass lost its date, as B10 removes the
    others;
  - glosses. Every field line lists the members of its field, so members HEAD's lines did
    not offer are named now. Ten members new to a line carry a gloss: `12param`'s is B1's own
    ("the six and their first derivatives"), rigid and affine on the new line of the warp
    are glossed as on the coregistration transform (B9), and seven were written for D4:
    - `global_signal` ("a threshold on the global or average signal, in standard
      deviations"), `fieldmap_less` on the distortion method ("a correction that uses no
      field map"), `boundary_based` ("boundary-based registration, BBR"), `ssd` ("sum of
      squared differences"), `study_specific` ("a template built from the study's own
      subjects"), `ants_syn` ("ANTs with its SyN transform");
    - `flirt_bbr`: "only where BBR is written right after FLIRT: as one name, the two joined
      by nothing but spaces, hyphens, underscores or dashes ("FLIRT-BBR"); joined by the
      word with ("FLIRT with BBR"); or BBR alone in round brackets ("FLIRT (BBR)"). FLIRT
      named beside BBR in any other way is flirt". These are the forms the alias table reads
      as `flirt_bbr` in their plain spellings; it reads "FLIRT using BBR" and "BBR in FLIRT"
      as `flirt` (both). A gloss narrower or wider than the table costs a member: the
      model's `flirt` for "FLIRT with BBR", or its `flirt_bbr` for "FLIRT using BBR", differs
      from the table's member and the term is kept with none (D4). The line is prose and the
      table a matcher, so on an unusual dash, bracket or spacing the two may still read
      differently, with the same outcome. The name with a space is described and not quoted,
      because the stored records of four papers print it, and the build adds to the
      prompts no quoted phrase that a stored record holds, but for one row name of the
      checklist (the gates of D4).
  - Recommendation: read the four prompt diffs and confirm the wording, or reword it before
    the run. A change moves the hashes again.
- **C41. B7 and B3 beside their neighbours.** B7's sentence stands where the ruling places it,
  in the shared rules of calls T and S and in the checking pass. Four things follow from its
  wording, and a fifth from B3's, and are left as ruled:
  - "the data were denoised" names none of call T's three steps of that row (ICA denoising,
    CompCor, nuisance regression), and the sentence does not say which performed field takes
    it;
  - for a step named under a pipeline's defaults, B7 makes the step's parameters "missing"
    and B8 makes them "deferred";
  - for a step named with a citation ("images were coregistered as described in ..."), B7
    makes the parameters "missing" and the deferral rule beside it makes them "deferred";
  - the checking pass carries B7 and the shared call does not, so a generic term the shared
    call keeps in the paper's words may be judged by B7's sentence there;
  - the per-acquisition call carries B3's sentence beside its own prefix, which sends a value
    described only for another acquisition to "missing". HEAD's part rule pulled the same
    way ("applied ... to one dataset ... give it with applies_to").
  - Recommendation: add "for the step the sentence names" and "unless the sentence attributes
    the step to a citation or a pipeline" to B7 before the run, and one sentence to the
    per-acquisition prefix saying that it wins there; or leave both and read the run.
- **C42. ANTs and its SyN transform on the normalization method (B2).** B2 lists the members
  `ants` and `ants_syn` and no way to tell them apart. D4: "ANTs SyN" and "SyN" are aliases of
  `ants_syn`, "ANTs" of `ants`, and a block keeps the plain alias off a wording that names SyN.
  No rule resolves such a wording: "ANTs symmetric normalization" has no member from the table,
  the model's `ants_syn` stands for it and its `ants` is refused.
  - The first build had the aliases alone: "ANTs symmetric normalization" was `ants`, and the
    model's `ants_syn` was refused as differing. The second resolved every wording that holds
    both names to `ants_syn`, negated and two-tool wordings included ("FNIRT, not ANTs SyN").
  - The block reads no negation (C14): the model's `ants` is refused for "ANTs affine, no SyN".
    A form it does not read keeps the table's `ants`: "ANTs SYNQUICK".
  - Recommendation: keep.
- **C43. The audit and the fifth member field of the shared call.**
  `temporal_standardization.method` resolves by its member tokens alone: its table of 2026-10-26
  serves the quote check and resolves nothing, on the author's condition of that day. Under C7
  the model returns the paper's words there, so a member is the model's reading for every wording
  but a token: "z-scored" read as `voxel_temporal_zscore` is recorded as that member with the
  status `model_mapped` (D4), where HEAD recorded the token as resolved. The two scripts read the
  37 coverage fields that have members (35 under HEAD; the two of B2 are new) and, as under HEAD,
  four of the shared call's five, so the audit does not list those wordings as alias candidates,
  which C7 names B12 for.
  - Recommendation: add the field to the two scripts before the run. The audit then lists its
    wordings, and nothing resolves differently. Whether its table should resolve is a
    separate ruling.
- **C44. Five things the last three reviews found beside D4's own work.** The reviews of D4's
  thirteenth, fourteenth and fifteenth build found them. Each item says what is older than D4 and
  what is new with it. The second is fixed for an answer of D4, and no other fix is built.
  - `reresolve_terms.py` and the audit read a term of the intensity convention that holds a
    member with the record's intensity value, and where the record holds none, with the number
    that member's aliases are tied to. A wording the table reads through an alias tied to no
    number may hold another member's alias that fires at that number: "global mean intensity to
    10,000 after median scaling" is `fsl_grand_mean_10000` with no number, and no member at
    10000. On a record that holds no intensity value each run of `reresolve_terms.py` then
    turns the term over, from the member to none and back, with the table unchanged, and the
    audit shows the record as extracted as stale, its term among the unresolved wordings (both).
    A second run over the six record sets of the gates writes none of the 150 files differently.
  - A re-check reads the convention with the intensity value the record holds when the
    convention's turn comes. Where both fields were refused for their quote, the convention
    comes first, as the extraction lists them, and the record holds no number yet. An answer
    with no member slot is then read with no number: "grand mean scaling" beside "... set to
    10000", which the extraction resolves as `fsl_grand_mean_10000`, comes back with no member,
    and the intensity value 10000 is restored after it (both). An answer of D4 is read there
    with the model's intensity value, which the diagnostic of that field keeps, and comes back
    as the extraction gives it, whichever of the two comes first (D4).
  - The report and the pseudo-code say "not in AESPA's vocabulary" of a list item that the
    member check kept with no member and that the table reads only with the next item's noun:
    "white" in "white and gray matter", where the model wrote "-" for it (D4). The record's
    note says the table read `white_matter`, and the audit shows the item as kept. HEAD
    recorded `white_matter`.
  - The line of the slice-timing reference glosses `specific_time` as "a reference time such as
    the middle of the TR", under HEAD as under D4, and the table reads the bare alias "middle" as
    `middle` where the text writes the TR out: "the middle of the repetition time" and "the
    middle of each TR" are `middle`, and "the middle of the TR" is `specific_time` (both). The
    line and the table are older than D4, and what they cost is new with it. Beside "... the
    middle of the repetition time" HEAD recorded the token `specific_time`, which its prompt
    asked for. Under D4 the same token is refused, since the quote holds no name of that
    member, and the words with that member are kept with no member, since the table reads
    `middle` (D4).
  - An answer whose value is empty is recorded as a term with empty words: on the coregistration
    method and the pass type, under HEAD and, with "-" or an empty slot, under D4, and a re-check
    gives an empty raw value back the same way (both). Under D4 the answer is refused where its
    slot holds a member of the field (D4).
  - Recommendation: fix the first and the third with the script and display work of D5, and
    with them the rest of the second (restore the intensity value before the convention is
    read, for an answer with no slot); the fourth with the next change of the tables (the
    spelled-out forms as aliases of `specific_time`, or the bare alias kept off a wording that
    names the TR); the fifth in the extraction (a term whose words are empty is no term). For
    the first: read a term that holds a member, on a record with no intensity value, with the
    first of the member's number and no number at which the table still reads the member. For
    the third: let the report ask about a list item as the list resolver reads it.
- **Limits left as they are, for the record.**
  - The quote test is lexical: a name of the member that is also a common word ("a" for the
    anatomical CompCor, "before", "linear"), or the word "none" standing in the quote for
    another reason, passes it.
  - A value cut down to the bare alias "SPM" from a sentence about a toolbox resolves as the
    whole wording.
  - A number after a semicolon is read as a threshold whatever it counts.
  - A list's items are the splitter's: a model that counts them otherwise loses its members
    for that value (`model_members_not_aligned`).
  - A value that copies one half of a hyphenated compound whose hyphen ends a line ("affine"
    from "affine-", line break, "based registration") is refused; the whole phrase is kept.

## Part D: build order, checks and the run

- **D1. Done 2026-11-24, read-only (A6).** B5's two unknowns are traced. The trace was widened to
  every stored token and every alias table, because the two cases turned out to be instances: the
  model writes tokens throughout, and "fieldmap-less" is one of 15 aliases that cannot resolve.
  It leaves three decisions with the author (C7 to C9) and a longer D2b.
- **D1b. Done 2026-11-24:**
  - the resolver fixes of B1 and B5, with `tests/test_resolver_audit.py`;
  - `scripts/reresolve_terms.py`, with its tests.
  - On the 2026-11-15 arms, the re-resolve changes motion expansion and optiBET values and no
    score. The as-stated scorers do not see a corrected member whose words differ from the label.
- **D2b. B11, B12 and the table faults of A6. Built 2026-11-25** (code and tests; no prompt, no
  model call; the author's go-ahead is in section 0). Three review rounds and a mutation gate
  shaped it. Where the build differs from the plan of 2026-11-24, the item says so.
  - **The longer alias wins** (`synonym_resolver.members_named`). An occurrence of an alias inside
    a longer occurrence of another member's alias does not count. All 15 aliases resolve to
    their own member; the self-check is a test (`tests/test_resolver_d2b.py`) and section 1 of
    the audit. An occurrence elsewhere still counts: "FLIRT, then FLIRT BBR" stays ambiguous.
    - Limit, added after review: an alias that ends in a digit wins only when its number ends the
      phrase. "fsaverage 6" is `fsaverage6`; "fsaverage 6 mm FWHM", "fsaverage 6 millimetre
      kernel", "fsaverage 5 subjects" and "fsaverage 6 surface" stay ambiguous, as at HEAD. With
      no limit the first three had resolved to the mesh, and no list of units can be closed.
    - With it: a digit-final alias is not matched before a decimal part or a thousands group
      ("fsaverage 5.3", "mode value of 1,000,000").
  - **SPM releases, differing from the plan.** The plan made the six releases aliases of each
    SPM member. As aliases they resolved "CONN toolbox (SPM12)", "DPARSF (SPM8)" and "CAT12
    (SPM12)" to SPM's own tool. A block list of toolboxes was tried, and the second review found
    six names it missed. Built instead as two field rules on the five SPM members:
    - a listed release that is the whole wording resolves ("SPM12", "the SPM99b software"). The
      list is the plan's six, each with or without the "b" of a beta, which the stored quotes of
      maheu_2011 ("SPM99b") and silchenko_2023 ("SPM12b") print;
    - "SPM" with a number inside a longer wording, or with a number the list lacks, names the
      member and does not resolve to it (`TermRules.named_by`). Another member cannot take the
      term ("SPM12 in MATLAB" was `custom`), the token trace finds the release in a quote, and
      the report makes no vocabulary claim about the term.
    - The bare alias "SPM" is unchanged (C12).
  - **Text repair, differing from the plan.** The resolver reads repaired text
    (`synonym_resolver.repair_text`): span_resolver's character table, five Unicode hyphens and
    six invisible characters, one character at a time. It is not `normalize_with_offset_map`,
    whose NFKD fold joins a trademark sign or a superscript to the tool name and whose
    split-measurement rule joins an article to a number ("a 24 parameter model"). A word split at
    a line break is rejoined only when the first reading names no member. The stored words are
    never changed.
    - "B 0" and "32 k fs_LR" went in as aliases from the papers that print them (hagler_2019,
      marek_2022). A general tolerance for a split token matched FAST's "-n 3" as "N3".
  - **TERM_RULES blocks**, as planned, each with its test:
    - `fieldmap` (method) and `susceptibility_fieldmap` (source) on "-less" and "-free" forms;
    - `bet` on "HD-BET";
    - `specific_slice` on "slice acquisition range";
    - `template_surface` on a native, subject's, participant's, individual or own "cortical
      surface";
    - `6param` on "differenc" (the plan said "differ").
    - Found on the way: the 2026-11-24 pattern "deriv" also matched "derived". It is now
      "derivat" or "deriv(s)" as a word. "six motion parameters derived from the realignment"
      resolves to `6param` (HEAD: unresolved), and "six motion parameters derived from MCFLIRT
      and their squares" no longer resolves to `friston24`.
  - **The list splitter:**
    - nested parentheses are one piece;
    - a comma or a slash between two digits does not separate, and a unit ratio ("mm/TR") is one
      token;
    - an "and" joined by a hyphen is part of a name ("Realign-and-Unwarp");
    - an alias that holds a separator ("blip-up/blip-down", "ICA+FIX") and the compound "Realign
      and Unwarp" are kept whole;
    - a coordination that shares its head noun is completed ("white and gray matter",
      "anatomical and temporal CompCor"), under three conditions that each keep a wrong member
      out: the next item resolved, the borrowed words alone name no member, and the item holds no
      negation word.
    - Holding the unit ratio ends an accident (C11).
  - **The "other" rule:** "other - X", "other, X" and a phrase with balanced parentheses of its
    own. Where the prompt offers "other" and the vocabulary holds no such member (the
    coregistration cost function, until C9's member), "other (phrase)" stays unresolved and no
    alias inside the phrase can claim a member.
  - **B11, narrower than written.** The note "not in AESPA's vocabulary" is in the report and the
    pseudo-code, and absent from the draft the checking pass is sent. It is printed only where
    no part of the term is a name the field's vocabulary knows
    (`coverage_fields.names_no_member`). An unresolved term that names two members, a blocked
    alias, a family term or name, a member token in another case, or an SPM release beside a
    toolbox is shown as before, without the note, because the claim would not be certain there.
    An inferred value is never marked.
    - On arm S the note is on 49 of the 63 unresolved terms; on arm B, 52 of 67.
    - The note is about the term. It is also on a term whose method the vocabulary holds under
      another wording ("24-regressor model of motion"); the audit lists each as an alias
      candidate (C13).
  - **B12.** `scripts/term_audit.py`: the table self-check, every stored wording with its member
    and flags, unresolved wordings by recurrence, the token trace, and held-out counts.
    `scripts/reresolve_terms.py` now covers the four shared fields and lists each change with
    `--show`; its per-field counts leave out held-out papers, which get one total.
    - Both resolve the detrend field as the extractor does: the term, then the highest order its
      quote names (2026-10-28), for a value the coverage call extracted. The 2026-11-24 script
      ran the first step only and wrote ciric_2017's "linear, quadratic" back unresolved. The
      DEVLOG entry of 2026-11-25 corrects the entry of 2026-11-24 (6) on this.
  - **Gates, run on 2026-11-25, HEAD `f59372b` against the working tree:**
    - Table self-check: 451 aliases, 0 that do not resolve to their own member.
    - Stored wordings: 1 of 322 resolves differently ("32 k fs_LR" → `fsLR_32k`).
    - The 17,920 wordings the three reviews probed: 16,204 resolve the same, 979 gain a member
      and 308 split into other items with the same members. 429 lose or change a member, and
      each is attributed to a rule named above.
    - `reresolve_terms.py` on six record sets (1,944 terms): it differs from HEAD's script in 3
      terms, all ciric_2017's detrend value. Held-out papers: 0 terms changed.
    - Re-render of five record sets: every changed line is the old line plus the note;
      batch_v7_full is identical; no held-out file changed.
    - The checking pass's draft (`verifier.compact_draft`): 148 of 148 byte-identical.
    - Mutation: 193 single-change mutants on a scratch copy, each diff shown non-empty before
      its run. 192 were killed; the one that survived (a space before the punctuation that ends
      a phrase) got a test and is killed on rerun.
    - Reviews: three rounds of read-only agents (13, 8 and 8), each finding re-checked by a
      second agent that had to reproduce it. They confirmed 38, 22 and 10 findings; all are
      fixed or, where the fix is the author's call, listed under C10 to C14.
    - Suites: extractor_mvp 1448 passed (2 live skipped), root 332; pre-commit clean on the
      second pass. Each planned commit passes on its own in a scratch export of HEAD.
- **D2. Code that changes no prompt:**
  - B1's alias order and B5's table fixes, with tests;
  - the re-render gate on the five record sets used on 2026-11-24 (old records identical, every
    change attributed).
  - A table fix may change stored records' resolved values on re-read; every such change is listed.
- **D2c. The table and code items of C10, C11, C13 and C14. Built 2026-11-25** (tables, rules,
  extractor code, two scripts and tests; no prompt, no request schema, no spec schema and no
  model call; the go-ahead is in section 0). A mapping of the code each item touches came first
  (eight read-only agents). It was built eight times, each rebuild after a review, with a
  mutation gate. Where the build differs from the ruling, the item says so. The decisions it
  leaves are C15 to C22.
  - **C10, "N3".** The alias is gone from `n4`: "N3" stays in the paper's words, and the report
    says the term is outside the vocabulary. One block came with it: a term that names N3 beside
    FAST named two methods and stayed unresolved, and with the alias gone it would have resolved
    to `fast_bias` alone. The frozen phrases that support `performed` keep "N3"; they are
    another table, with its own hash. The quote check follows the alias table: a value "N4" is
    no longer supported by a quote that names only N3.
  - **C11, "or", built narrower than ruled.** A plain separator gave wrong members and junk
    items: "FD computed per Power or Jenkinson" became two criteria, "FD > 0.5 mm or no DVARS"
    recorded DVARS, and "0.5 mm or more" left an item "more". As built, an item of
    scrub.criterion is parted at its "or"s only where every item that makes is a criterion of
    its own, with another member than the item beside it (`extractor._parted_at_or`,
    `_or_member`). Where one is not, nothing is made of the item and it resolves as it did.
    - A criterion of its own is one measure with at most its threshold
      (`coverage_fields.bare_criterion`): the names of one member, then a threshold. A
      threshold is a number with a comparison before it (in signs or words, "of" and "over"
      among them) or a unit after it, then a rate and a comparative if there are any: "FD > 0.2
      mm/TR", "DVARS of 3 SD or above", "framewise displacement (FD) greater than or equal to
      0.5 mm", "DVARS > 0.5% ΔBOLD". Brackets count as what they hold. "either" or an article
      may open it and a full stop may close it. An item that the field's rule reads whole is
      one too ("global signal > 3 SD").
    - The unit is the measure's own, from a closed list (`coverage_fields.OR_UNITS`): a length
      for the two displacements ("mm", "cm", "voxels"); a percentage ("%", "percent", "% BOLD")
      or standard deviations ("SD", "s.d.", or written out) for DVARS; a percentage for a BOLD
      change. A unit of another kind says the name stands for another measure: "relative RMS >
      0.5% BOLD" is a root mean square of intensities, which is DVARS, and it is no criterion.
      A unit in a spelling the list does not hold ("millimetres", "per cent") is no threshold
      either, and its item stays as it was.
    - Any other word beside the name makes it none: a negation in any words ("no DVARS",
      "rather than FD", "DVARS (not used)"), a qualifier ("standardized DVARS"), a citation
      ("FD (Smyser et al., 2010)"), a number with neither comparison nor unit ("FD 2012"), a
      description that happens to hold an alias ("the RMS of the volume-to-volume BOLD change",
      "an average BOLD change > 3 SD"), and what a later "or" adds to the last item ("DVARS >
      5% or both").
    - A name too weak to make a criterion alone does not count
      (`coverage_fields.OR_WEAK_ALIASES`): the name of a measure's author ("Power",
      "Jenkinson"), and the bare "root mean square", which DVARS is too. Beside a name that is
      not weak it stands as a name ("FD (Power) > 0.5 mm").
    - An "or" that opens an item is dropped where the rest of the item is a criterion or parts
      into criteria, and so is each of several in a row. An item opens with "or" where a list
      separator before it parted the list (a comma, a semicolon, a slash, "and", "+", and so
      "and/or"), or where the value does. "FD > 0.5 mm, DVARS > 5%, or global signal > 3 SD" is
      three criteria, and "FD and/or DVARS" is two with no "or" left in their words. Where the
      rest is neither, the item keeps its "or" and is as it was ("or more", "or DVARS > 5% or
      both").
    - The rule changes the member of nothing but its own items. The list resolver of D2b
      completes an unresolved item with the head noun of the item after it, and an item the rule
      makes resolves where the item it came from did not. Where that would change the member of
      an item the rule did not part, give it one ("global intensity RMS, framewise displacement
      or DVARS > 5%") or take one away ("global signal > 3, FD > 0.5 mm or global signal > 3
      SD"), the value is split as it was before D2c (`extractor._field_items`).
    - An item with more than eight "or"s stays whole. An "or" inside round brackets and the
      "or" of a "than or equal to" are held before the count and are not in it. Each "or"
      resolves the text on its sides, and without the limit a value made of "or"s cost seconds.
    - What the rule makes of an "or" is what a comma already made: under HEAD the same items
      joined by commas resolve to the same members, but for an item that D2c's own block on
      "FD-RMS" leaves unresolved (checked on every changed wording, below).
    - No other list field parts at "or". The two mirror scripts do not split a stored record's
      items again. `rechecks.recheck_record` reads a stored raw value through the extraction's
      own path, so the rule reaches a value it restores, as every resolver change does. No
      stored scrub criterion holds an "or" (193 stored terms, 0 in held-out papers).
    - This form is the fourth. The first three let any text stand beside the alias and listed
      what to refuse: negation words, a block on a root mean square of a signal, then weak
      aliases in its place. Each review found the next description that held an alias and
      became a criterion after "or", where it had been unresolved. The list of such
      descriptions cannot be closed; the form of a bare criterion can. A criterion the form
      does not read ("volumes with FD > 0.5 mm", "FD threshold of 0.5 mm") is not parted off
      and stays as it was. The two builds after it tightened the form: the last item is read
      again once a later "or" has grown it, the items the rule did not part are guarded, a
      number alone is no threshold, and a threshold takes the unit of its own measure.
    - One case stays. Two names of one measure that are aliases of two members read as two
      criteria ("framewise displacement (FD) or relative RMS displacement"), since the wording
      does not say that the "or" renames (C17).
  - **C13, the two aliases.** "24-regressor model of motion" (`friston24`, oconnor_2017) and
    "ICBM 152 Nonlinear Asymmetrical template version 2009c" (MNI152NLin2009cAsym,
    ladouceur_2023). Each is the paper's wording and no shorter form. A term that names the
    second beside another space now names two members and stays unresolved.
  - **C13, the five family names.** "fs_LR" (four spellings of its joint), "MSM", "Montreal
    Neurological Institute", "ICBM" and "CompCor" are underspecified terms of their tables, as
    "MNI" is. Their terms now carry the status "underspecified".
    - The quote check reads an underspecified value that holds only such a name by its own
      words, the check an unrecognized term met before D2c (C15). A first build let the status
      choose the check, as it does for "MNI". That refused "fs_LR32k" on a quote that holds it.
      It would also have passed "MSM" on a quote that names only FreeSurfer, so that build did
      not make "MSM" an underspecified term. The second build did, with the check by its own
      words.
    - A family list is read as a plain substring. A name glued to more text ("fs_LR32k",
      "MSMv3") therefore holds a family term now, and the report no longer says of it that it
      is outside the vocabulary.
    - `FAMILY_NAMES` stays for the report's note on the wordings it alone reads. It reads whole
      words with the separators folded.
  - **C13, the noun after a mesh density, built narrower than ruled.** One of "surface",
    "space", "template" or "mesh" may follow the density of fsaverage5 or fsaverage6 written
    apart from the name, where the term is the mesh and its noun and nothing else: "fsaverage 6
    surface" is `fsaverage6` and "the fsaverage 5 template" is `fsaverage5`. Brackets, quote
    marks, closing punctuation and the separators the alias table folds (a hyphen, a dash, an
    underscore) may stand around the wording, and "the" before it. With a word or a number
    more in the term the density is read as it was: "fsaverage 6 surface, smoothed" and
    "projected to the fsaverage 6 surface" stay unresolved. A plural of the noun does not
    count, and no other alias that ends in a digit takes a noun. The density may carry the
    plural "s" that the alias table allows after any alias ("fsaverage 6s surface"). The name
    written as one word ("fsaverage6") resolved before and needs no noun.
    - The first seven builds asked only that the noun end its phrase, so a term could go on
      after a comma. What followed could say that the mesh is another one ("fsaverage 6
      template, symm."), and the term then had a member under D2c that it had not had under
      HEAD. The eighth and ninth reviews found it. No list of what may not follow can be
      closed, so the eighth build closes the wording.
  - **C13, the eight matches.** Each is a block: the member is kept out and the paper's words
    stay. A block reads the whole term, so it also takes the member where the term names it
    properly beside the blocked form ("rigid-body, not non-rigid").
    - Five are on coverage fields, each on the field of its match: the order of slice timing
      and motion correction ("after" or "before", then slice timing, slice acquisition or
      "STC", with nothing between them or one of "the", "a", "an", "its", "their", "our"),
      "FD-RMS" on the scrub criterion, "non-rigid" on the coregistration transform, "SynthSeg"
      on the segmentation method, "Fourier basis" on the filter type. Each is read in the
      spellings of its joints: "slice time", "slicetiming" and "STCs" as well, and FD and RMS
      in either order with a hyphen, a space, an underscore or nothing between them ("RMS FD").
      "SynthSeg" is blocked on the brain extraction method too, the one other field that has
      FreeSurfer's member: there "SynthSeg (FreeSurfer 7)" gave the same member.
    - Three are on fields of the shared call, which read no rule until now: MSM beside
      "folding-based registration", the symmetric 2009c template, "fsaverage_sym". The shared
      call resolves through `coverage_fields.resolve_shared`, and so do the two mirror scripts.
    - A blocked term reads the family list again, and the quote check follows what it finds.
      "MNI152 2009c symmetric" holds the older family term "MNI": it is underspecified and is
      read by the older rule (C15). It passes on a quote that holds any of the older family
      terms of its field ("standard space"), where the member it had needed one of that
      member's names in the quote; a quote that holds only a name D2c added ("ICBM") does not
      support it. A blocked term that holds only a name D2c added ("MSM folding-based
      registration") or no family term ("Fonov 2009c symmetric") must stand in the quote in its
      own words, as any term without a member. Under HEAD "Fonov 2009c symmetric" passed on a
      quote that says "MNI152 2009c", through its member, and it does not now.
    - All three read more than the ruled wording, on the safe side. FreeSurfer's registration is
      blocked wherever the term holds "MSM" at the start of a word, or "multimodal surface
      matching" with its words apart, whatever alias named it. The asymmetric template is
      blocked wherever the term holds "sym" as a word, or a word that begins with "symmetr"
      ("symmetric", "symmetry", "symmetrised"), or one of them glued to the release ("2009cSym").
      The "symmetric normalization" of ANTs is such a word, and so is the rest of an "asymmetric"
      that a line wrap broke after its "a-". The three fsaverage meshes are blocked on the two
      word forms wherever they stand in the term ("fsaverage5_sym", "symmetric fsaverage",
      "fsaverage template symmetric"), a "symmetric" of something else included ("fsaverage,
      smoothed with a symmetric kernel"), and on the word glued to the name of the mesh. The form
      glued to the release is the template's alone: "fsaverage 2009cSym" keeps its member. The
      first six builds read the word only next to the mesh and missed "fsaverage template
      symmetric" (the eighth review). A spelling the word does not hold keeps its member (C17).
    - A word edge in these patterns is the alias table's: an underscore is an edge. The first
      build used `\b`, which is not, and missed "N3_FAST" and "motion_correction_after_STC".
    - The neighbours of each match that no ruling names are as they were (C16, C17).
    - A blocked term is unresolved, so it also gives no head noun to the list item before it:
      in "relative and FD RMS" the first item was completed to `fd_jenkinson` from "FD RMS", and
      is unresolved now that "FD RMS" is.
    - Two readers follow the blocks. `term_audit.py` reads a quote through them, so a member
      named properly counts as not in the quote when another clause of the quote holds a
      blocked form, and the audit lists the token to be read. The `resolutions` log of a record
      takes its matched alias from the same resolution: for a blocked or a family term it is
      the family entry, or empty.
  - **C14, the detrend rule, built narrower than ruled in `promote`.** The rule leaves the
    member `none` alone. `checker_promotion.promote` applies it to an order the checking pass
    supplies (`coverage_extractor.detrend_field_raised`, one function for both paths; the move
    is logged under `rule` and joins the record's diagnostics).
    - A supplied term that resolved to nothing is left as it is. The checking pass can say that
      no detrending was done only in words, since its "none" means no value, and the rule would
      have handed such a term the order its sentence rules out: in the first build a supplied
      "omitted", beside the sentence "Linear detrending was omitted for the task data.", took
      `linear`.
    - The two mirror scripts read a supplied value the same way. A record made before D2c may
      therefore change on re-resolve.
  - **What a new run sends that an old one did not.** No prompt text changed. Two model-facing
    inputs are built from resolution and follow it:
    - the draft the checking pass reads prints a member, or the paper's words when there is
      none. A term D2c leaves unresolved is sent in its words, and a term it resolves or parts
      is sent as its members with the paper's words beside them;
    - where the citing paper defers its base pipeline to a cited paper, the citation hop asks
      that paper for the tool of each method the citing paper reports without naming one. A
      method term D2c leaves unresolved ("N3", "SynthSeg (FreeSurfer 7)") adds that question
      there.
  - **Gates, run on 2026-11-25, `4dd097b` against the eighth build.** After the capture one
    comment was reworded and test rows were added. The code is the same, and every wording
    below resolves in the tree as committed as it did in the capture.
    - Request schemas of the seven calls and the eight prompt hashes: byte-identical.
    - The checking pass's draft for 148 stored records: byte-identical.
    - Every stored record through `parse_any_version` (1,031 files): 1,009 documents identical,
      5 fail under both trees.
    - The 18 scorers on arms S, B, C and corpus_full_v3: each of the 72 reports identical.
    - Every wording at hand (441,216 on the 39 fields that have a vocabulary: 23,370 from D3's
      gates and reviews, and the rows the mapping and the first nine reviews of D2c probed):
      372,615 resolve the same under both trees and 68,601 differently. Each changed row is
      attributed to one item of the rulings by a condition written in the comparison script and
      not taken from the code; none is left over.
    - Every wording the "or" rule changes (35,121), by six checks written apart from the
      code: the items are the value's own text parted at its "or"s; HEAD gives the same items
      and members where the "or" is written as a comma (756 rows are equal but for an item
      that D2c's block on "FD-RMS" leaves unresolved); an item the rule makes names its measure
      by a name that is not weak, holds no word beside its measure and threshold, and has its
      threshold in a unit of its measure; an item the rule did not part keeps its member. No
      row fails a check. The same checks flag the third, fourth and fifth builds on the same
      rows.
    - Every wording of the target surface that holds "sym" or a longer form of it as a word,
      and every wording of brain extraction or segmentation that names SynthSeg:
      none of the 55,329 and none of the 3,752 has the blocked member. Under HEAD 12,722 and
      1,171 had it, and under the sixth build 10,543 and 708.
    - Every wording of the target surface that has a member where HEAD gives none:
      each of the 547 is the mesh, its density and one of the four nouns and nothing else, and its
      member is the mesh of that density. Under the seventh build 4,270 of 4,817 such wordings held
      more than that.
    - The value-in-quote check on those wordings, each against the wording in a sentence, a
      sentence without it, and one sentence per family term of its field (1,388,508 checks):
      a row whose member D2c leaves as it was has the same outcome on every quote. Of the rows
      whose member or items changed, 1,677 have another outcome on some quote.
    - `reresolve_terms.py` on six record sets (1,944 terms): 7 change, none in a held-out
      paper. The two aliases resolve (oconnor_2017 in arms B and S and in the corpus set,
      ladouceur_2023 in arm S and the corpus set), and "MSM folding" and "MSM multimodal"
      (smith_2013) take the status underspecified.
    - Re-render of five record sets: 12 lines change, each the old line with the note that the
      term is outside the vocabulary taken off (the two aliases; the reports and pseudo-code of
      three sets).
    - `term_audit.py` on the six sets: the two aliases resolve and leave the list of alias
      candidates, the two MSM terms change status, and the count of aliases goes from 451 to
      452.
    - Mutation: eleven runs on a scratch copy of both trees, each mutant's diff shown non-empty
      before its run. Five runs left survivors (4 of 112 mutants, 8 of 162, 4 of 236, 1 of 353
      and 5 of 388). Each was then killed by a new test, or the code it stood in was simplified
      or taken out; one of them was left out as equivalent. Six mutants in all are left out as
      equivalent, each with its reason beside the list, and none of them changes the
      resolution of a wording at hand. A seventh was left out on the same ground until the
      tenth review found a wording on which it differs; it is listed now. The last three
      runs killed 420 of 420 on the sixth build, 430 of 430 on the eighth and 443 of 443 on
      the tree as committed. One more run, on the seventh build, was stopped when that
      build was replaced: 164 of its 422 mutants had run, each killed.
    - Reviews: ten rounds of read-only agents, each finding re-checked by a second agent that had
      to reproduce it. The first six read the whole change: 29 of 36 findings confirmed, then 19 of
      25, 15 of 23, 16 of 19, 14 of 21 and 3 of 10. Nine of them are in older code. Rounds 7 and 8
      read this text and the decisions alone, sentence by sentence against the code: 7 of 11 and 4
      of 6 confirmed, each a sentence wider than the code, and one of them a fault in the code (the
      block on the symmetric fsaverage). Rounds 9 and 10 reviewed the seventh and the eighth build:
      6 of 8 and 5 of 7 confirmed. All are fixed or, where the fix is the author's call, listed
      under C15 to C22. The agents worked in code-only copies of the trees and did not open the
      repository. Their transcripts were read by script (82 agents, 2,304 tool calls, 120,636 lines
      of output): no call names a path under the repository but the two interpreters, none runs git
      and none reaches the network.
    - Suites: extractor_mvp 2,572 passed (2 live skipped), root 375; pre-commit clean on
      both passes. The code commit passes on its own in a scratch export of `4dd097b`
      (2,570 and 372 passed; the tests that read untracked files skip there, as in CI).
- **D3. Schema 0.8.0. Built 2026-11-25** (models, migration, extractor code and tests; no prompt
  text, no request schema and no model call; the go-ahead is in section 0). It was built three
  times, each rebuild after a review, and reviewed six times. Where the build differs from the
  plan, the item says so. No member it adds has an alias: each alias that was tried gave a wrong
  member somewhere, and each is now one closed pattern on the whole wording.
  - **One structural bump, 0.7.4 → 0.8.0** (C1). B1 planned a patch bump to 0.7.5 for its member;
    the member rides the same hop. Stored records are not rewritten: `parse_any_version` lifts
    them on read.
  - **B1, `12param`, differing from the plan.** The plan's rule was two patterns anywhere in the
    wording ("six" and a derivative). Built that way, with a block list and two aliases, it gave
    a wrong member on both sides of every list the first review tried ("six motion parameters
    and the global signal derivative", "... w/o derivatives", "motion parameters and their
    derivatives; FWHM 6 mm"). A second build let a count or a citation follow the wording and
    read the member in running text; its review found wrong members in each addition, and
    wordings on which the pattern backtracked for seconds. Built at last as one closed pattern
    that must match the whole wording, as an SPM release is
    (`coverage_fields._TWELVE_PARAM_WORDING`). The member has no alias.
    - It reads the count six, motion nouns, a connective and the derivative ("the 6 realignment
      parameters and their temporal derivatives", "6 motion parameters + 6 derivatives"), or the
      count of twelve written out ("12 motion related regressors", "12 parameters", "12P").
    - Nothing may follow it, and only a quote or a bracket may stand before it.
    - "Regressors" and "estimates" need a motion word; "parameters" may stand alone.
    - Every repetition in the pattern is possessive, so a wording that does not match is refused
      in one pass: 2 ms at 20,000 characters, and four times that at four times the length. On
      6.4 million wordings generated from its own lists it agrees with its backtracking twin.
    - Six with derivatives and squares stays `friston24`, by the rule of 2026-11-24.
  - **B2, method and warp of spatial normalization** retype to `SpecifiedTerm[...]`. The hop lifts
    a bare member as 0.5.0 did. No stored record holds a value there, since no call asks for
    either field; the targeting, the assembly and the prompt lines of B2 are D4.
  - **C9, the scrub thresholds, differing from the plan's wording.** `Scrub.threshold` keeps its
    name and becomes `list[float]`. The hop wraps a stored number in a one-item list, on the
    extracted arm and on each part of a varied value.
    - Nothing checks the list against `criterion`: a position does not say which criterion a
      number belongs to.
    - The extractor still reads one number, as before, into a one-item list. A first build split
      the model's string on commas and "and"; it stored a citation year and a count of volumes as
      thresholds ("0.5 mm (Power et al., 2012)"), each of them in the quote. Several thresholds
      need a format the prompt states, which is D4.
    - The quote check wants every number of a list in the quote. A one-item list is shown as the
      number, so reports, pseudo-code and the checking pass's draft of stored records read as
      before. The pinned scorers are unchanged: they compare a list of numbers as a sorted
      multiset.
  - **C9, the members:**
    - `global_signal` (ScrubCriterion), differing from the plan. As aliases, "global signal" also
      stood in "global signal regression" and in a description of DVARS, and "average signal" in
      a tissue's average. Read as a bare item it was still left behind by a list cut ("DVARS,
      the global signal"). Built as one closed pattern on a whole item
      (`_GLOBAL_SIGNAL_ITEM`): the signal with a threshold in standard deviations beside it ("> 3
      standard deviations of average signal", "global signal > 3 SD"). The member has no alias;
    - `fieldmap_less` (DistortionMethod), differing from the plan. The source field's four
      aliases were tried on this field, and each gave a wrong member: "SyN-based" also met SyN
      used for normalization, "fieldmapless" swallowed a fieldmap named beside it, and the
      hyphenated spellings also read "field map less than ideal". Built as one closed pattern on
      a whole item (`_FIELDMAP_LESS_ITEM`): "fieldmap-less" in any spelling of its joints, with
      at most the registration it runs on or the word for the step ("fieldmap-less SyN",
      "fieldmap-less distortion correction"). The member has no alias on this field;
    - `other` (CoregistrationCostFunction). The D2b stopgap for "other (phrase)" on that field
      is removed.
  - **The report's note and the audit, for a member with no alias.**
    - The note "not in AESPA's vocabulary" is kept off a term that holds a word of one of the two
      rules (`coverage_fields.RULE_WORDS`: a derivative, the count of twelve, "average signal"):
      the term is about a member the vocabulary holds. Seven stored terms lose the note this way
      ("motion parameters and their derivatives" among them). The note stays lexical, so "global
      mean intensity > 3 SD" carries it, and the audit lists the wording as an alias candidate.
    - The audit's token trace asks whether an alias of the member is in the quote. A bare token
      of `12param` or `global_signal` counts as in quote only when the quote is, as a whole, the
      wording its rule reads; the audit's text says so.
  - **C7, schema part:** `SpecifiedTerm.resolution` gains `model_mapped`. Nothing writes it until
    the prompts return the term and its member together (D4). Four readers take it already:
    - the quote check reads such a term by the paper's words alone;
    - the citation hop counts it as a named tool;
    - `reresolve_terms.py` keeps it as stored;
    - the audit lists it under the model's member, as an alias candidate, and does not call the
      record stale. Such a row is a row of its own: the same words under the same member,
      reached by the table in another paper, keep their own flags. Where the table resolves the
      words to another member, the audit lists the term under the table's member and says what
      the model read.
  - **B6, the two statuses, differing from the plan's wording.** `INFERRED_FROM_TEXT` and
    `INFERRED_FROM_CITATION` are values of the status of the existing inference class, which
    keeps its name (`InferredDefault`). Two new classes would have added about 300 KB to the
    exported schema, and the design called the statuses additive enum values.
    - `INFERRED_FROM_TEXT` requires a `derived` basis and `INFERRED_FROM_CITATION` a
      `prior_publication` basis, and so does each of their alternatives.
    - The `inference_applicable` gate and the KB-source gate stay for `INFERRED_DEFAULT`, so
      every field may carry the two new statuses.
    - Nothing writes them yet. Until D5 builds their display, `render.flatten` refuses a record
      that carries one. Before that guard such a field was shown as "unspecified", the value
      dropped.
  - **What D4 and D5 take over.** The reviews listed the readers that do not yet know the new
    values. Nothing writes the values, so none of these runs today:
    - `model_mapped` (D4): the report, the pseudo-code and the checking pass's draft show the
      member as they show a table-resolved one; the detrend rule rebuilds such a term as
      resolved.
    - Since D4 (2026-11-26): the report marks a `model_mapped` member; the pseudo-code and the
      checking pass's draft show it as before; the detrend rule records a member it raises as
      resolved and leaves a model's member it does not raise `model_mapped` (D4, Readers).
    - the two statuses (D5): `kb_client.fill_dependent_defaults` and
      `extractor._apply_resolved_citations` replace such an arm with a default;
      `kb_client._get_pipeline_ref`, `certain_version` and `motion_inference._base_pipeline_ref`
      read a base pipeline held by `INFERRED_FROM_CITATION` as none; `batch._tally` counts such a
      field in no bucket; `render`, `pseudocode` (the tags D and C) and
      `verifier.compact_draft` branch on `INFERRED_DEFAULT` alone.
  - **Gates, run on 2026-11-25, `7df91eb` against the working tree.** They were first run
    against `9d5ddc6`. The commit between the two (the number reading) changes none of the
    1,613 files the gates compare, and the numbers below are those of the rerun.
    - Request schemas of the seven calls and the eight prompt hashes: byte-identical.
    - The checking pass's draft (`verifier.compact_draft`): 148 of 148 byte-identical. 25 of the
      148 records hold a scrub threshold.
    - Every wording at hand (19,594: the stored wordings, the D1 probes and the rows of the D2b
      reviews): 70 resolve differently, each from unresolved to a new member (`12param` 34,
      `fieldmap_less` 19, `other` 16, `global_signal` 1).
    - `reresolve_terms.py` on six record sets (1,944 terms): 22 terms change, 20 to `12param`
      (achuthan_2023, ciric_2017, li_2024, power_2014) and 2 to `global_signal`
      (schwartz_2018). Held-out papers: 0 terms changed.
    - Every stored record read through `parse_any_version` (1,031 files): 1,009 parse under
      both trees and 5 fail under both. The migrated documents differ by the stamp, the
      migration note and 149 thresholds that became one-item lists, and by nothing else.
    - Re-render of five record sets: 40 lines change in 9 reports and their pseudo-code, each
      the old line with the note taken off. No held-out file changed.
    - The 18 scorers on arms S, B and C: each of the 54 reports identical. On corpus_full_v3,
      17 of the 18 stop under both trees on a record file with no preprocessing block (2 of its
      40 files).
    - `term_audit.py` on the six sets: 26 lines differ. Seven wordings are now "by rule" and
      their stored member stale, scrub.criterion is listed among the fields with rules, and the
      trace says what it cannot find. The aliases checked stay 451.
    - Mutation: six runs on a scratch copy of both trees, each mutant's diff shown non-empty
      before its run. The first four left 15, 5, 7 and 3 survivors (of 109, 159, 155 and 183
      mutants); each was then killed by a new test, or the code it stood in was rewritten or
      taken out. The last two killed 203 of 203 and 212 of 212. Two comments were reworded
      after the last run, and no code.
    - Reviews: six rounds of read-only agents, each finding re-checked by a second agent that
      had to reproduce it: 42 of 47 confirmed, then 31 of 40, 16 of 21, 5 of 5, 2 of 3 and 1 of 1
      (a comment). All are fixed or, where the fix is the author's call, listed under D2c.
    - Suites: extractor_mvp 1,901 passed (2 live skipped), root 375; pre-commit clean on the
      second pass. The code commit passes on its own in a scratch export of `7df91eb` (1,899 and
      372 passed; the tests that read untracked files skip there, as in CI).
- **D4. The prompts, and the term with its member. Built 2026-11-26 and in the night to
  2026-11-27, with the last test cases on 2026-11-28** (prompt text, request schemas, extractor
  code, three scripts and tests; no spec schema, no pinned scorer and no model call; no stored
  record rewritten; the go-ahead is in section 0). It was built seventeen times. A full review
  round read each of the first fifteen builds, a narrow check read what the sixteenth changed,
  and the seventeenth adds the test cases that check asked for and was not reviewed. Where the
  build differs from the plan or from an earlier build of its own, the item says so. What it
  leaves for the author is C23 to C44 (Part C).
  - **The answer of a field that has members (C7).** Such a field answers with the class
    `TermFieldResult`: `value` is the paper's words and `member` is the member the model reads
    them as. Its variants are `TermVariantResult`, each with its own `member`.
    - The class is used for every coverage field of value kind `term` or `term_list` (calls T and
      S, and so the citation hop's two calls) and for the five fields of the shared call that
      have members. Every other field answers with the class it had, `motion_correction.method`
      among them: it has a closed list of members and is asked by the motion call, whose prompt
      D4 leaves byte-identical, and its answer has no member slot.
    - No validator reads `member`. It is checked after the call.
    - `"-"` in `member` says that the model reads the words as none of the members. An empty or
      absent `member` says nothing about the reading: the alias table's reading stands. The quote
      rule below applies to such an answer as to any other that has the slot (C24).
    - A list field gives one member per item, in the order of the items, in one string (separated
      by semicolons or commas). The items are made by the list splitter, as under HEAD. One `"-"`
      for a value of several items is read as `"-"` for each item. Otherwise, where the number of
      members is not the number of items, no member is paired with an item and the table's
      readings stand, with the note `model_members_not_aligned`.
    - A field of one term: the separators of the list format around its member are dropped
      ("flirt;", "; flirt"). Two members for one term are no member of the field.
    - Three of the class docstrings that are sent to the model with the request are D4's:
      `TermFieldResult` and `TermVariantResult` (descriptions in the schema; both state the list
      rule) and `PreprocessingExtraction` (the description of the shared call's tool, which no
      longer says "three-state").
  - **The model's member against the table (C7, C22).** One function decides for one term,
    `extractor._checked_term`, from the table's reading of the words and the model's member, in
    this order:
    - No member given: the table's reading, as under HEAD.
    - `"-"`: where the table has no member for the words, the term stays as the table had it,
      with no note. Where the table has one, the value is kept in the paper's words with no
      member (status unrecognized) and the note `model_member_differs:-!=<the table's member>`.
    - A string that is not one of the field's members is no reading: the table's reading stands,
      with the note `model_member_not_listed`. A string that differs from exactly one listed
      member only in case is read as that member. The member `none` is read only as written:
      "None", "NONE" and every other case of it are no reading. Spaces around a member are
      dropped. A token that a dated ruling sends elsewhere (`exact_overrides`: volterra) is read
      as that ruling reads it.
    - The table resolves the words to the member the model read: resolved, as under HEAD. To
      another member: the value is kept in the paper's words with no member (status unrecognized)
      and the note `model_member_differs:<model>!=<table>`.
    - The table has no member for the words: the model's member stands, status `model_mapped`.
      Three refusals, asked in this order, each of which leaves the term as the table had it,
      with a note (C25):
      - `model_member_blocked`: a block of the field (`TermRules.block`) keeps the member off
        these words (C22, built as the design note recommends, not yet ruled);
      - `model_member_on_family_term`: the words are a family term (status underspecified);
      - `model_member_gated`: the table ties the member to a number (the intensity convention's
        `phrase@VALUE` aliases), and that number is neither the sibling value nor in the words
        themselves in digits ("10,000" and "10 000" are 10000, and "100 000" is neither 100 nor
        0; a number written out in words is not read).
    - Nothing else is refused. Where the words name members without resolving to one (an SPM
      release inside a longer wording, the bare alias "SPM" beside other words, two tools between
      which the table cannot choose), the model's member stands whatever it is, the three
      refusals aside. C12 was ruled on that premise (C26). The second build refused every member
      but the one the words name; its review showed `other` refused for "CAT12 (SPM12)" and
      `dartel` for "DARTEL (SPM12)", and the refusal was taken out.
    - Every note is kept, one per item: `ExtractionDiagnostic.member_notes` holds (the part of a
      varied field or "", the item's words, the note). The note that a list's members do not
      match its items is one for the whole value, and its words are empty. The diagnostic's
      `failure_reason` is the field's first event, as under HEAD. A varied field returns one
      diagnostic: its first part that was dropped or left unverified, as under HEAD, or, where it
      has none, the first kept part that has a note. It carries the notes of every part that is
      kept, each under the part's name as the record stores it (stripped). A note stands beside a
      value that is kept. A value that is refused (its quote is missing or not found, or does not
      support it) has that refusal as its diagnostic, with what the model wrote in `raw_member`
      and no note; and a field that a later rule empties (a step stated as not performed) loses
      its notes.
    - The diagnostic `_process_field` returns keeps what the model wrote in `member`
      (`raw_member`: the string, `""` where the slot was empty, `None` for an answer with no
      slot); for a varied field it is what the part of the diagnostic's own event wrote. A
      diagnostic a later rule writes (the detrend rule, the operation-word rule of the intensity
      convention) carries `None`.
    - What the model wrote in `member` for one term has one reading (`extractor.member_read`):
      `"-"`, a member of the field, or no reading. The member check calls it (`_checked_term`,
      for a single term and for each member of a list), and so does the detrend rule (under
      Readers).
  - **"A member returned with no term from the quote is refused" (C7; C23).** For an answer that
    has the member slot, every term of the value is read on its own, and the value is refused
    where one fails (`value_unsupported_by_quote`, the reason HEAD has for a value its quote does
    not support). A list is refused whole when one of its terms fails. Under HEAD only a
    tool-shaped value was checked against the quote, and a category was left to the checking pass
    (the ruling of 2026-11-09, item 2).
    - A term that has a member must come from one of its quotes
      (`quote_support.term_from_quote`). Each quote is read on its own (a value may give up to
      three).
      - Its own words stand in one quote (`quote_support.words_stand_in`), read whole, in one of
        two readings: as one run of the quote's tokens (HEAD's reading, with its tolerances), or
        as one run of those tokens with two of the tokenizer's joins undone.
        - The second reading is for two joins the tokenizer makes and a faithful copy does not: a
          lone letter with a neighbour that holds a digit, on either side ("a 24-parameter model"
          is the tokens "a24", "parameter", "model"; "SPM12 a priori" holds the token "spm12a")
          and a word that a line break split at a hyphen ("rigid-", line break, "body" is the
          token "rigidbody"). Both sides are cut again at those two joins
          (`quote_support._unjoined_tokens`), and the pieces of the words must stand in the
          pieces of the quote as one run, each piece whole (no word form is tolerated there).
          Every letter is read as the tokens read it; the cuts are found by the tokenizer's own
          two rules (`span_resolver._hyphenation_drop_indices`, `_measurement_ws_drop_indices`).
        - A word that a line break split in the quote may be written either way in the words:
          with its hyphen ("rigid-body") or put together again ("mixture" for "mix-", line break,
          "ture"). Two words that no line break split are never put together. A line break in the
          words themselves is read the same way: the word is two pieces there, and stands beside
          a quote that splits it there or writes it as two words. Beside a quote that prints the
          word whole, such words stand by the first reading only.
        - One edge is checked in that reading: the run may not begin with the second half, or end
          with the first half, of a word that a line break split. "BET" does not stand in
          "opti-", line break, "BET". Such a break may stand inside the run. The join of a lone
          letter to its neighbour is read across on purpose.
        - The token reading keeps its own tolerances, as under HEAD: a half of a split word that
          the tokens match by their rules stands ("SPM" in "SPM-", line break, "12").
        - The words are read whole. The first five builds cut them at an "@": a faithful
          "@SSwarper" was refused, and the third to the fifth kept "AFNI @ANATICOR" read as
          `other` beside a sentence that names only AFNI.
        - The first build had no second reading, and refused a faithful copy of a word that a
          line break split ("rigid-body" beside "rigid-", line break, "body"). The second to the
          sixth build read the quote a second time letter by letter, on the text repair's reading
          of it, which is not the tokenizer's. Half a word was kept with a member: "BET" in
          "opti-", line break, "BET" (the third build, which had no check of a split word); "BET"
          before a combining mark and more letters (the third to the sixth); "BET" right after a
          capital whose lower case is two characters (the sixth). And a faithful copy was
          refused: "rigid-body" after a line break at a Unicode hyphen (the fourth and the fifth,
          which found the line break by a pattern of their own); a copy beside a quote that
          writes an accent decomposed and splits the word at a line break (the second to the
          sixth). The seventh build cut the tokenizer's tokens, as D4 does, and asked for a split
          word with its hyphen. Until the eighth build a copy that writes such a word whole was
          refused where the first reading fails for another reason ("3-class Gaussian mixture
          model" beside "a 3-class Gaussian mix-", line break, "ture model").
      - Or, for a member the table resolved, where the value's own words stand in no quote (the
        member's token, the table's wording, a paraphrase), one quote holds a name of the member:
        its token or one of its aliases. Two conditions on that quote: no block of the field
        keeps the member off it, and an alias the table ties to a number counts only where the
        number is the sibling value or stands in that quote in digits.
      - For `model_mapped` and for `other` only the words count, with the one exception of the
        last bullet of this item. A bare "other" is no term where its member is `other`: the
        token itself, which the table reads as `other` whatever the model wrote in `member`, and
        the word with punctuation, an underscore or a capital ("other.", "(other)", "other_",
        "Other") where the model read it as `other`. Such a form with another member from the
        model is read like any words, and so is the word on a field that does not list `other`.
    - A term whose member the member check took off because the model read otherwise (the note
      `model_member_differs`) is read as the table read it: by the bullet above, with the table's
      member. C7 keeps such a value.
    - A term that never had a member is read as under HEAD. One that is not tool-shaped is not
      checked. A tool-shaped one must stand in the quotes joined, as HEAD's check reads it (its
      words as one run of tokens; a family term by a term of its family), or its own words must
      stand in one quote by either reading of the first bullet.
    - A block is read against a term, and against a quote only for a value that is not the
      paper's words. Where the value's own words stand in the quote, no block reads the quote
      (C27). The second build also read it against the quote of a value that copies the paper's
      words; its review found right members taken off on chance matches ("ordinary least squares"
      in the sentence took `6param` off "six motion parameters").
    - An answer with no member slot is read as under HEAD, but for a wording that C12 stops from
      resolving (the next bullet): a value the checking pass supplies
      (`checker_promotion.promote`), a stored raw value of a record made before D4
      (`rechecks.recheck_record`), a test double of the older shape passed to `_process_field`
      directly.
    - One reading keeps what HEAD accepted for a wording that C12 stops from resolving (C39): the
      alias table gave the wording a member until C12, and nothing but C12 keeps the table from
      that member now ("CONN toolbox (SPM)", "SPM 12 toolbox";
      `coverage_fields.member_the_alone_rule_stops`). A name of that member in the quote (its
      token or one of its aliases) supports such a term in two cases, through one function
      (`quote_support.stopped_wording_named`), which reads the names as HEAD read the names of a
      resolved term: by the tokens of the quotes joined.
      - The term ends with no member, in an answer with the slot or without, and is tool-shaped
        (one that is not tool-shaped is not checked, as under HEAD). D4 gives up the member of
        such a wording and keeps its value.
      - The term ends with that member from the model ("CONN toolbox (SPM)" read as `spm` beside
        "... done in CONN, which runs on SPM").
      - The names are read the same way in the two cases, which is HEAD's. The words themselves
        are read as the words of any term: with the slot also in the second reading above, so a
        copy that only that reading finds ("run in SPM 12" beside "run in-", line break, "SPM
        12") is kept with the slot and refused without it. A stopped wording that is not
        tool-shaped ("the spm toolbox") is checked only where it has a member (C7): with no
        member it is kept unchecked, as under HEAD.
      - With any other member from the model only the words count, and the value is refused whole
        where they stand in no quote (the same answer read as `other`).
      - A wording the table never resolved is read by its own words, as under HEAD: a second
        member of the field named beside SPM ("FLIRT (SPM)" on the coregistration method), a
        release inside a longer wording ("CAT12 (SPM12)").
      - The first three builds read a stopped wording by its own words alone, and refused "CONN
        toolbox (SPM)" beside a sentence that names only SPM, which HEAD kept. The fourth read by
        the names a term with no member in whose wording a rule finds a member named: it kept
        that answer where the model gave no member, and it kept "FLIRT (SPM)" and "CAT12 (SPM12)"
        on the coregistration method, with no member, beside such a sentence. Where the model
        gave the member (`spm_coreg` for "CONN toolbox (SPM)") the fourth still read the words
        alone, and refused. The fifth read the names there as well, letter for letter, and by the
        tokens where the model gave none.
  - **Readers.**
    - The report marks a `model_mapped` member: `member (paper: "words"; the model's reading)`.
      The pseudo-code and the draft the checking pass reads do not carry the mark.
    - The checking pass: a kept value whose member was not taken carries one sentence per note in
      the reason slot of its draft line (`extractor.member_notes`,
      `verifier.compact_draft(notes=...)`), for the notes differs, blocked, on-family-term and
      gated. The line of a part of a varied field has its own sentences, after the reason "the
      words for the part are not in the quote" where that applies. The two notes
      `model_member_not_listed` and `model_members_not_aligned` give no sentence.
    - The citation hop: for an extracted value the same sentences go into the draft its checking
      pass reads. That draft prints a field that came back varied as "not reported", as under
      HEAD, so the notes of its parts are not in it. The hop record keeps the notes of the asked
      fields, parts included, in `member_notes` (field, part, words, note). The per-part values
      the hop's addendum asks for in its own list (`variants`) have no member slot and are not
      member-checked, as under HEAD.
    - A re-check (`rechecks.recheck_record`) of a record made under D4 rebuilds the answer with
      the member the model wrote and with its extra quotes. Until the twelfth build it left the
      extra quotes out, and refused a value whose terms stand only in the second or third quote.
      It reads the intensity convention with the record's intensity value or, where the record
      holds none, with the model's intensity value, which the diagnostic of that field keeps and
      the extraction read it with. An answer with no member slot is rebuilt from its first quote
      alone and read with the record's value alone, as under HEAD. A value that comes back with a
      note keeps the note as its diagnostic.
    - The detrend rule (the highest order the sentence names; C29): where the answer carried a
      reading of the term (`"-"` or a member of the field, as `member_read` reads what the model
      wrote) and the member check left the term with no member, the rule gives it none. A
      diagnostic `detrend_highest_order_withheld:<order>` records the order the rule would have
      given. A term that has a member is raised as under HEAD, the model's member included: a
      member the rule raises is recorded as resolved, with the rule's member, and a model's
      member the rule leaves alone stays `model_mapped`. An answer with no member, or with a
      string that is no member of the field, is treated as under HEAD.
    - `scripts/reresolve_terms.py` leaves as stored, as before D4, a term stored as `other` and a
      member that is the model's reading. Since D4 it and `scripts/term_audit.py` also read a
      record's diagnostics (`term_audit.member_check`; C38). A term kept against the table (the
      note `model_member_differs`) is left as stored where the stored item holds no member, the
      value is the extraction's own and today's table reads a member for the item (a note names
      its item by its words, and the same words may stand twice in a list), and so is a detrend
      term from which the record says the rule was withheld (the extraction's own term, where it
      holds no member): read again under a later table that resolves its words, it would be
      raised by the rule the record says was withheld. A record that holds the rule's order in
      such a term all the same is read again, and where today's table reads no member for its
      words the rule is not applied: the term returns to no member. The audit shows a term kept
      against the table in section 2 of its report with the flag `kept by the member check`, not
      as stale and not among the unresolved wordings of its section 3. (The audit reads a kept
      term of the intensity convention with the first of these under which today's table still
      reads the member that its note says the table read: what the record holds, which is its
      intensity value or, where it holds none, no number; the number that member's aliases are
      tied to; no number. Where the table reads that member under none of them, as it may after
      the table changes, the audit reads the term with what the record holds, and shows it as
      kept only if the table reads a member for it there.) A detrend term from which only the
      rule was withheld has no member and is listed in section 3. Section 5 lists the notes: one
      row for a field, a wording, the member the note names for that item and the note, with the
      papers that hold it. A list whose members do not match its items has no member per item,
      and its row no wording: the row shows the whole string the model wrote for an extracted
      value, and nothing for a part of a varied one. A held-out paper's notes and kept terms are
      counted only.
    - The audit's flags (`term_audit.flags`): a term whose member is the model's reading is
      listed in section 2 with the flag `the model's member` where today's table has no member
      for its words (C7: an alias candidate that came from a paper). Where today's table reads a
      member for the words, the row stands under the table's member with the table's flags, and
      says what the model read where the two differ. For the intensity convention the audit reads
      the words with the record's intensity value or, where the record holds none, with the
      number the stored member gives: on such a record "grand mean scaling to 10,000", stored as
      the model's `fsl_grand_mean_10000`, is a row under the table's member (the table reads it
      at 10000), and "scaled so that the mean was 10000" has the flag `the model's member` (the
      table reads no member for it at 10000). A wording a rule resolves is "by rule" ("SPM 12" as
      "SPM12"), and an alias that resolves only as the whole wording and is one in its frame
      ("the SPM software") is not "partial".
    - For a detrend term whose member is the model's reading, the audit asks the highest-order
      rule about that member, as the extractor did. Until the ninth build it asked the rule about
      the table's empty reading: a stored `none` beside a sentence that names two orders was
      shown as `quadratic`, a member neither the extraction nor `reresolve_terms.py` gives.
    - The two scripts read the 37 coverage fields that have members (35 under HEAD; the two of B2
      are new) and, as under HEAD, four of the shared call's five. The fifth,
      `temporal_standardization.method`, is read by neither (C43); a note on that field is listed
      in the audit's section 5 all the same.
    - `scripts/measure_checking_pass_retries.py` rebuilds the checking pass's draft from a stored
      record without the notes of its diagnostics; its docstring says so.
  - **The bare alias "SPM" (C12).**
    - Rule field `TermRules.alone`: an alias that resolves its member only where the alias is the
      whole wording ("SPM", "the SPM software"). Inside a longer wording the alias names the
      member and does not resolve ("CONN toolbox (SPM)", "run in SPM").
    - A longer alias of the same member resolves as before ("SPM coregister").
    - A listed release may be written apart and is the release still. Its joint is any run of
      whitespace (spaces, a tab, a line break) with at most one hyphen or underscore in it ("SPM
      12", "SPM-8", "SPM - 12"). A number the list lacks, written apart ("SPM 3"), names the
      member and no longer resolves.
    - These rules bind the alias table: for a term that names an SPM member this way the table
      returns no member. A member from the model that no block of the field refuses stands for
      such a term, whatever it is: `other` for "CAT12 (SPM12)", `spm` for "CONN toolbox (SPM)",
      `custom` for "SPM12 in MATLAB".
    - The resolver reads the table and what stops it through one function
      (`coverage_fields.table_reading`: a block, another member a rule names, the alone rule, in
      that order), which the quote check reads too.
  - **Method and warp of spatial normalization (B2, C2).**
    - Call S asks two more fields, `normalization_method` and `normalization_warp`, of the kind
      spatial_normalization. The kind has no `performed` field; its target space and resolution
      stay in the shared call. `_assemble` builds the step through `_build`.
    - Tables: the method's aliases are the tools' own names; "SPM" has the rules of every SPM
      member; the warp has the members, the aliases and the block of the coregistration
      transform.
    - ANTs and its SyN transform (C42): "ANTs SyN" and "SyN" are aliases of `ants_syn` and
      resolve as any alias does, where the wording names no other member. A block keeps the plain
      alias "ANTs" off a wording that names SyN, in three readings: "SyN" in its own capitals
      anywhere in the wording, also glued to other letters ("SyNQuick", "BSplineSyN",
      "antsRegistrationSyN.sh"); the word in another case, as a word of its own ("syn"); the name
      spelled out, its words joined by spaces, hyphens or underscores ("symmetric normalization",
      "symmetric image normalisation", "symmetric-diffeomorphic"), and not as the end of another
      word ("asymmetric normalization" names no SyN). No rule resolves such a wording: "ANTs
      symmetric normalization" and "ANTs (SyN)" have no member from the table, and the model's
      member stands for them, `ants` excepted (the block). The first build had the aliases alone:
      it read "ANTs symmetric normalization" as `ants` and refused the model's `ants_syn` as
      differing. The second resolved every wording that holds both names to `ants_syn`, negated
      and two-tool wordings included ("FNIRT, not ANTs SyN", "DARTEL or ANTs SyN").
    - `cobidas.PARTIAL_FIELDS` lists method and warp for the intersubject row (C2).
    - B2's two other touch-points are left as they are: the KB backs neither field
      (`kb_client.base_pipeline.SEVEN_DEMOTED_FIELDS`), and the comparison across acquisitions
      (`field_diff._DIFF_FIELDS`) reads six fields of the shared call, which the two are not
      among.
    - The citation hop asks a cited paper for the two fields of an intersubject row the citing
      paper does not report, and the row is no longer listed as outside the calls (C33).
  - **Several scrub thresholds (C9).**
    - The prompt line states one format: the numbers the text states for the criteria, in the
      order the text gives them, separated by semicolons; a criterion with no number adds none.
    - The reader drops empty pieces first. Several pieces that each give a number are the list. A
      piece gives a number when it is one, or begins with one ("0.5 mm"); "FD 0.5", "nan" and
      "inf" give none. One piece is read as one number was under HEAD. Where one of several
      pieces gives no number, the whole value is read as under HEAD: by its leading number, and
      refused when it has none ("-; 5").
  - **The prompts.**
    - Re-worded: EXTRACTION_PROMPT (and PER_ACQUISITION_EXTRACTION_PROMPT, which contains it),
      TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT, VERIFIER_PROMPT. The hop's two prompts are call T's
      and call S's with the unchanged addendum constant. Every other prompt is byte-identical,
      MOTION_METHOD_PROMPT among them.
    - B3: datasets, cohorts or samples are parts, and the ruling's sentence on two datasets, word
      for word (VARIANT_RULES; the checking pass's own list of parts). The first six builds added
      a clause of their own after it; it is gone.
    - B4: the twelve lines of calls T and S that ask for a step's tool (ica_method among them),
      and the shared call's surface_registration, say that a pipeline or package named for the
      whole analysis is not that field, unless the text says this step ran in it.
    - B5, C7: the rule "Fields with members" in calls T and S and its counterpart at the top of
      EXTRACTION_PROMPT; every field line lists the members of its field after "members:". The
      shared call's examples and its lines on generic terms give a value and a member. The value
      is "the whole phrase that names or describes it, with every word that bears on which member
      it is". A list's items are each copied from the quote. A tool or method the list does not
      name takes `other` where `other` is listed and `"-"` where it is not (C37).
    - B7: the ruling's sentence in the shared rules of calls T and S (and so in the hop's two
      prompts) and in the checking pass, as the ruling places it (C41). The shared call does not
      carry it; the first three builds carried it there as well. The sentence differs from the
      ruling's in the quotation marks and in how a status is written, and in nothing else: for
      the ruling's "`<step>_performed` = yes" calls T and S say "`<step>_performed` is "yes"" and
      the checking pass says "the step's performed is "yes"", and calls T and S put "missing" in
      quotation marks. The first seven builds had also joined its last clause with "and" where
      the ruling has a semicolon.
    - B13: one rule in PREPROCESSING_RULES, which the shared call, calls T and S (and so the
      hop's two) and the checking pass share: the ruling's sentence word for word, then two
      written for D4 (where the supplement begins in the text; detail only the supplement states
      is reported as usual). The first six builds had reworded the ruling's sentence. The mark in
      the report that B13 also proposes is not built (C32).
    - B8: a pipeline's defaults (calls T and S). The ruling's sentence under a label of its own
      ("A pipeline's defaults:"), with double quotation marks, in the prompts' words for the
      statuses ("deferred", "yes"), with the three fields of a deferral spelled out where the
      ruling gives one, and "<toolbox>" in its example where the ruling names a toolbox. Nothing
      else differs; the first seven builds also wrote "the preprocessing" for the ruling's
      "preprocessing". A test builds B7's and B8's prompt sentences from the rulings' by these
      changes.
    - B9: on the coregistration transform and, worded like it (B2), on the normalization warp,
      rigid is glossed as 6 degrees of freedom and affine as 12, and a stated count other than 6
      or 12 is returned in the paper's words with member "-" (C31); target_space is the template.
    - B10: the audit patch's text cleanups; its effort switch is left out.
    - C9: `none` only when the text says so (three lines); the threshold format; the members
      global_signal and fieldmap_less (method) on their lines. B1: 12param on its line.
    - C10: smoothing_approach only where the text says which.
    - Because every line lists the members of its field (B5, C7), four members that HEAD's lines
      did not offer are named now: boundary_based (HEAD's line said "bbr", which is no member),
      ssd, flirt_bbr and study_specific; and ants_syn stands on the new line of B2.
    - Ten members that are new to a line carry a gloss. 12param's is B1's own ("the six and their
      first derivatives"). Rigid and affine on the new line of the warp are glossed as on the
      coregistration transform (B9). The other seven glosses were written for D4; no ruling gives
      their wording (C40): global_signal ("a threshold on the global or average signal, in
      standard deviations"), fieldmap_less on the method ("a correction that uses no field map"),
      boundary_based ("boundary-based registration, BBR"), ssd ("sum of squared differences"),
      study_specific ("a template built from the study's own subjects"), ants_syn ("ANTs with its
      SyN transform") and flirt_bbr.
    - The line of the coregistration method offers flirt_bbr where BBR is written right after
      FLIRT in one of three ways: as one name, the two joined by nothing but spaces, hyphens,
      underscores or dashes ("FLIRT-BBR"); joined by the word with ("FLIRT with BBR"); BBR alone
      in round brackets ("FLIRT (BBR)"). It says that FLIRT named beside BBR in any other way is
      flirt. The line is prose and the table a matcher. They agree on the plain forms: "FLIRT
      BBR", "FLIRT-BBR", "FLIRT_BBR", "FLIRT with BBR" and "FLIRT (BBR)" are flirt_bbr in the
      table, and "FLIRT using BBR", "BBR in FLIRT" and "FLIRT/BBR" are flirt. The gloss of the
      first three builds offered the member where the two are written "as one name", with the
      hyphenated name as its one example; the fourth's for FLIRT "named together with BBR"; the
      fifth's named a hyphen and a space as the joints of the one name. A model that followed
      them lost a member the table gives on a plain form ("FLIRT with BBR", "FLIRT using BBR" and
      "FLIRT_BBR", in that order). The form with a space is described on the line and not quoted:
      the stored records of four papers print that name (11 record files, none of a held-out
      paper), and the build adds to the prompts no quoted phrase that a stored record holds, but
      for one row name of the checklist (the gates).
    - Written whole for D4, with no sentence of a ruling behind the wording (C40): the rule
      "Fields with members" of calls T and S and the paragraph at the top of the shared call
      (C7), with the lines on `member` in each prompt's description of the output (the member of
      a field, of the entries of a varied field, and null elsewhere); the threshold format (C9);
      the line on smoothing_approach (C10); the opening of the normalization section (B2); B4's
      sentence on a method line; and one sentence of the checking pass (what a draft line shows
      for a member and for a value with none, where the reason slot may say how the drafter read
      the words).
    - Smaller rewordings that came with these: the shared call's FIREWALL paragraph and its
      examples speak of a value and a member ("A member is correct ONLY when the paper's own text
      names or describes it"); "For the six targeted Layer-2 fields" lost its count, and the
      sentence after it ("Use the canonical value when the paper's term maps to one ...") became
      "A field with members takes value and member as said at the top."; the coregistration
      method's line says "A cost function alone is NOT a tool"; the line of the distortion method
      no longer says to write other as "other (the paper's own words for it)", since the value is
      the words and the member is `other` (C7); the gloss of `after` on the slice-timing order
      reads "slice timing relative to motion correction"; call S's opening sentence names the two
      fields of intersubject registration (B2); and one dated heading of the checking pass lost
      its date, as B10 removes the others.
    - Calls T and S and the checking pass hold every phrase that HEAD's prompts hold in quotation
      marks or backticks, but for the instruction on `other` just named and the checking pass's
      template of a draft line, whose reason slot now reads "<why it is a gap, or a note on the
      value>". The line of the pass type keeps its two example wordings ("high-pass",
      "bandpass"); the first seven builds had dropped them with the word "canonical". The shared
      call lost five quoted examples, each with B10: the audit patch rewrites the paragraph on
      what is not a z-score of the signal without them.
    - The normalization section of call S says that its target space and resolution are not asked
      in that call, and that a field the text does not state is "missing", or "deferred" where
      the text attributes it to a citation or a named pipeline.
    - Re-pinned in `tests/test_prompt_pin.py`, each with its dated note, the superseded hash and
      "Not yet drawn": EXTRACTION_PROMPT
      `1981f3873077f8dd28ee49134ac5521dd95528cbe341d55ebe95b1a0c0440bfa`,
      PER_ACQUISITION_EXTRACTION_PROMPT
      `af4d89c4942a313188aa8704ed7d136c8263a71c5d09eb9eb04820575159ed7d`, TEMPORAL_VOLUME_PROMPT
      `1911edb9b2b8c1f84b59e56e4ae1e2f7b0b501e14f45f999fc448ef02cc44fa0`, SPATIAL_PROMPT
      `e2f1b7d864ad972f5d6f35378a599128c5958490c18ec9579b9696c791d51ce1`, VERIFIER_PROMPT
      `7e8c457ff318ebb6a9d574fe1279c8624413d6f41af1c508a6f2eef338d2e09f`. The second copy of the
      first two hashes in that file and its docstring are updated. The hash of
      MOTION_METHOD_PROMPT did not move. The request schemas are not pinned (C30).
  - **Limits, left as they are.**
    - The quote test is lexical. A name of the member that is also a common word ("a" for the
      anatomical CompCor, "before", "linear", "first"), a short token that begins a longer
      identifier ("t" in "T1", "fsaverage" in "fsaverage5"), or the word "none" standing in the
      quote for another reason, passes it. The checking pass reads the sentence.
    - A value cut out of a blocked form keeps the member the table gives its words, as under
      HEAD: "rigid" quoted from "a non-rigid transformation", "MNI152 2009c" from "MNI152 2009c
      symmetric", "six motion parameters" from "six motion parameters and their derivatives". The
      prompts ask for the whole phrase (C27).
    - A value that is not the paper's words (the member's token) is refused where a block of its
      member reads every quote that names the member, also where the sentence holds the block's
      pattern for another reason.
    - A value cut down to the bare alias ("SPM") from a sentence about a toolbox resolves as the
      whole wording.
    - With no member (a value the checking pass supplies, a re-check of an older record), a
      wording that names SPM's tool only through the bare alias inside a longer wording no longer
      resolves (C12). The alias "SPM12 segmentation" of the segmentation method resolves as
      before, and the same words with the release written apart ("SPM 12 segmentation") do not;
      HEAD resolved both.
    - A term that names members without resolving takes any member from the model that none of
      the three refusals stops: "SPM12 in MATLAB" read as `custom`, "FLIRT and bbregister" read
      as `ants`. The report marks it as the model's reading.
    - The plain `ants` from the model is refused for a wording that names SyN, also where the
      wording rules SyN out ("ANTs affine, no SyN") or negates the spelled-out name with a prefix
      written apart ("ANTs non-symmetric normalization", "ANTs non symmetric normalization"):
      negation is not read (C14). The block reads its three forms and no other: for a variant
      glued and written in other capitals ("SYNQUICK") and for another form of the spelled-out
      name ("symmetrical normalization", "symmetrically normalized") the table gives `ants`.
    - In an answer that has the member slot, a value that copies one half of a hyphenated
      compound whose hyphen ends a line is refused where nothing else supports it: "affine" from
      "affine-", line break, "based registration" (the tokens read the two halves as one word).
      The whole phrase is kept ("affine-based registration"), and so is a half that a name of its
      member supports: "rigid" from "rigid-", line break, "body", through the alias "rigid body".
      Under HEAD a value that is not tool-shaped was not checked.
    - A wording that C12 stops from resolving is supported by any name of the member the alias
      gave it, as under HEAD: "CONN toolbox (SPM)" on the coregistration method is kept beside a
      sentence that says only "coregistered", through the alias "coregister" of SPM's member.
    - The coregistration method's line describes the forms of flirt_bbr in words, and the table
      reads a wording by its matcher (the aliases "FLIRT BBR", "FLIRT with BBR" and "FLIRT
      (BBR)", by the rules every alias is matched by). On the plain forms named under the prompts
      the two agree. On any other wording that names FLIRT and BBR a model that follows the line
      and the table may read differently, either way: an unusual dash between the two names, no
      space or a space inside the brackets ("FLIRT(BBR)", "FLIRT ( BBR )"), other brackets, a
      hyphen before the bracket or around "with", a plural. Where the table reads such a wording
      as one of the two members, the readings then differ and the term is kept with no member.
      Where it reads no member (the two names glued: "FLIRTBBR"), the model's member stands,
      whichever it is.
    - For a term whose note names a member the check refused (blocked, on a family term, gated),
      the scripts read the words again with today's table. After a table change they give the
      table's member, also where it is not the one the model read. (A detrend term from which the
      rule was withheld is left as stored, as said under Readers.)
    - The model's `none` for a detrend term the table leaves unresolved stands, and the
      highest-order rule leaves `none` alone (C14): "linear and quadratic trends" read as `none`,
      beside "Linear and quadratic trends were removed.", is recorded as `none`. HEAD gave that
      value `quadratic` from the sentence.
    - B7's sentence is the ruling's. Its example "the data were denoised" names none of call T's
      three steps of that row, and beside B8 and the deferral rule it says "missing" for
      parameters those rules call "deferred" (C41).
    - A draft line of the checking pass shows the member recorded for the words and does not say
      who chose it: the model, the alias table (an empty slot, a string that is no member,
      members that do not match the items) or the detrend rule. A value with no member is shown
      in quotation marks alone, whatever the model wrote in the slot; where a note says how the
      drafter read it, the reason slot carries the note's sentence (four of the six notes have
      one).
    - The checking pass carries B7 and the shared call does not (as ruled). A generic term the
      shared call keeps in the paper's words ("intensity normalized", member "-") may be judged
      by B7's sentence there.
    - A number after a semicolon is read as a threshold whatever it counts.
    - A family term takes no member from the model, also where the rest of the wording names the
      variant.
    - The gate reads digits only, and the sibling value as the intensity value's own reader gives
      it. Two numbers a space apart, the second of three digits, are read as one ("100 250 times"
      is 100250).
    - A list's items are the splitter's: a model that counts them otherwise loses its members for
      that value.
    - The scripts cannot know what the model wrote for a value that has no diagnostic: a term the
      model agreed with the table on, or declined ("-") where the table had no member, is read
      again with today's table (C38).
    - `reresolve_terms.py` leaves a member that is the model's reading as stored, also under a
      later table whose block would refuse that member for the words; the audit still lists it
      with the flag `the model's member` (C38).
    - A note names its item by its words. Where the same words stand twice in one list and one
      copy was kept against the table, the scripts keep every copy that holds no member and that
      today's table reads a member for. Under a later table that reads the bare words as a
      member, a copy the model declined at extraction is left as stored with the kept one, and
      the audit shows both as kept (C38).
    - A member slot that holds only separators of the list format (";") is not an empty slot: the
      table's reading stands, with the note `model_member_not_listed` on a field of one term and
      `model_members_not_aligned` on a list.
    - `temporal_standardization.method` resolves by its member tokens alone, as under HEAD (its
      table of 2026-10-26 serves the quote check). The model now returns the paper's words for
      it, so a member there is the model's reading for every wording but a token ("z-scored" read
      as `voxel_temporal_zscore`), and the audit does not list those wordings (C43).
    - A re-check does not apply the detrend rule (as under HEAD; C19) and writes no diagnostic
      that the rule was withheld. For a detrend term a re-check restored, the scripts ask the
      rule as for any term: `reresolve_terms.py` gives a term with no member and no note the
      order its sentence names, also where the model wrote "-", and the audit shows a model's
      member under the order the rule would raise it to, which the record does not hold.
    - `reresolve_terms.py` and the audit read a term of the intensity convention that holds a
      member with the record's intensity value and, where the record holds none, with the number
      that member's aliases are tied to, as under HEAD. Where the table read the wording through
      an alias tied to no number and reads no member for it at that number, each run of
      `reresolve_terms.py` on a record that holds no intensity value turns the term from the
      member to none or back, and the audit shows the term as stale (C44).
    - A re-check of an answer with no member slot reads the intensity convention with the
      intensity value the record holds when the convention's turn comes, as under HEAD. Where
      both were refused for their quote the convention comes first and is read with no number: a
      wording the table reads only with the number comes back with no member, and the re-check
      then restores the number beside it (C44).
    - The report and the pseudo-code say "not in AESPA's vocabulary" of a list item that the
      member check kept with no member and that the table reads only with the next item's noun
      ("white" in "white and gray matter", where the model wrote "-" for it). The audit shows the
      item as kept (C44).
    - The line of the slice-timing reference calls a reference time such as the middle of the TR
      `specific_time`, as under HEAD, and the table reads the bare alias "middle" as `middle`
      where the text writes the TR out ("the middle of the repetition time", "the middle of each
      TR"). A model that follows the line loses the member there: the words with `specific_time`
      are kept with no member, and the token as the value is refused, where HEAD recorded the
      token (C44).
    - On a field of one term an answer whose value is empty is recorded as a term with empty
      words where its slot holds no member of the field, as under HEAD without the slot (run on
      the coregistration method and the pass type), and a re-check gives an empty raw value back
      the same way (C44).
    - The hop's draft shows a varied field as not reported (as under HEAD).
    - No extraction was run. What the re-worded prompts change in a model's answers is not
      measured.
  - **Gates, run on 2026-11-28, `ffdc07b` against the seventeenth build.** The baseline is a `git
    archive` export of `ffdc07b`.
    - The 15 prompts and the 12 request schemas: 8 prompts and 7 schemas are byte-identical.
      Changed: the five re-pinned prompts and the hop's two composites; the schemas of the shared
      call, of calls T and S and of the hop's two calls.
    - `reresolve_terms.py` on six record sets: each of the 150 files it writes is byte-identical
      under the two trees. C12 changes no stored term.
    - Re-render of five record sets: 376 of 376 files identical.
    - The checking pass's draft (`verifier.compact_draft`) for 148 stored records: identical.
    - Every stored record through `parse_any_version` (1,031 files): 1,009 parse under both
      trees, 5 fail under both and 17 hold no preprocessing block. The 1,009 migrated documents
      are identical.
    - The 18 scorers on arms S, B and C: each of the 54 reports identical. On corpus_full_v3, 17
      of the 18 stop under both trees on a record file with no preprocessing block, and the one
      that runs gives the same report.
    - Every wording at hand: 258 of 23,384 and 464 of 441,216 resolve differently, each from an
      SPM member to no member. Each meets a condition written apart from the code (the old tree
      resolved it through the bare alias inside a longer wording), and every wording that meets
      the condition changed. The control, the old tree against itself, reports the 258 as
      unchanged.
    - `term_audit.py` on the six sets: 4 lines are replaced by 29. The aliases checked go from
      452 to 475, the two fields of spatial normalization join the list of fields with rules,
      section 5 is new, and the held-out line has two more counts (both 0).
    - The phrases the new prompts hold between quotation marks and no prompt of `ffdc07b` quotes
      (16, two of them listed by hand), looked for in the 1,031 record files: one is found, the
      checklist's row name "Intersubject registration", in one record file, in the checking
      pass's own words (bakker_2012). The control, two words of B7's own example, is found in 4
      files.
    - Mutation: sixteen runs on a scratch copy of the tree (every build but the second), each
      mutant's diff shown non-empty before its run. Six left survivors (5 of 91, 2 of 105, 2 of
      125, 4 of 148, 2 of 152 and 1 of 190 mutants, on the first, the third to the sixth and the
      twelfth build): eleven are killed since by new tests, the code four stood in was rewritten
      or taken out, and one is left out as equivalent, with its reason beside the list and a
      check of it on the six fields it concerns. The reviews ran mutants of their own: the
      seventh to the fifteenth found eight, five, two, four, four, four, nine, one and three
      alive that the list did not hold, each with an input that tells it from the code. Each is
      killed since and stands in the list. The thirteenth review also named two more, in the
      audit's flags, that no input was found to tell from the code. The runs on the seventh to
      the eleventh and the thirteenth to the sixteenth build killed every mutant of their lists
      (155, 163, 173, 178, 184, 207, 217, 219 and 226), and the run on the seventeenth build
      killed 228 of 228. The pin test is left out of every run.
    - Reviews: fifteen rounds of read-only agents, each finding re-checked by a second agent that
      had to reproduce it: 32 of 58 findings confirmed, then 33 of 55, 38 of 50, 28 of 39, 21 of
      30, 23 of 30, 13 of 19, 17 of 24, 14 of 21, 8 of 13, 7 of 9, 9 of 14, 8 of 14, 6 of 8 and
      11 of 11. No round confirmed nothing. From the fourteenth round on, a finding says whether
      HEAD does the same on the same input, in which case its verifier judges it older than D4,
      and whether it is a gap in the tests: of the fourteenth's six, four are sentences of the
      texts or of tests, one is a gap in the tests and one was judged older than D4; of the
      fifteenth's eleven, one is a fault of D4, four are sentences of the texts or of tests,
      three are gaps in the tests and three were judged older than D4. The last eight rounds also
      read the decisions, the DEVLOG entry and every sentence about what an earlier build did,
      each run on the sandbox of every build. Every confirmed finding is fixed or, where the fix
      is the author's call, listed under C23 to C44. A sixteenth round, launched on the sixteenth
      build, did not run: its eight readers stopped at the account's usage limit before any of
      them reported. On the author's choice of 2026-11-28, one reader and one verifier then read
      what the sixteenth build changed and the sentences edited since the fifteenth round. The
      fix and the sentences held, and three low findings were confirmed: two gaps in the tests of
      the fix, each shown by a mutant that the list now holds and kills, and one test comment.
      The seventeenth build closes them in the test file and was not reviewed. A mapping of the
      code D4 touches ran before the first build. The agents worked in code-only copies of the
      trees. Their transcripts were read by script (260 agents, 9,891 tool calls, 668,281 lines
      of output): no call runs git, none reaches the network, no output line begins with a
      results, labels, ground-truth or held-out path, and no review agent names a path under the
      repository but the two interpreters. The pattern for network tools flags one search string,
      which holds no command. One mapping agent's search had an empty path list and read the
      working tree instead (about 30 matching lines in three tracked files, none a record, a
      label or a held-out file); it said so in its report, and every prompt since requires a path
      on every search. Another mapping agent searched the installed instructor package under the
      repository's virtual environment.
    - Suites: extractor_mvp 2,690 passed (2 live skipped), root 375; pre-commit clean on both
      passes. The code commit passes on its own in a scratch export of `ffdc07b` (2,688 and 372
      passed; the tests that read untracked files skip there, as in CI).
- **D4b. The six rulings of 2026-11-28. Built the same day** (prompt text, two scripts and
  tests; no model call).
  - C40: the prompt wording D4 wrote stands as written.
  - C37: calls T and S carry the shared call's sentence, that "-" is also for a term that does
    not say which member.
  - C41: B7 holds "for the step the sentence names", and its parameters are missing "unless the
    sentence attributes the step to a citation or a pipeline", in calls T and S and in the
    checking pass. The per-acquisition prefix says that it holds over the rule on datasets
    that are preprocessed differently.
  - C36: the line of the warp says that for a registration in several stages the member is the
    class of the last stage.
  - C30: the request schema of each of the twelve response models is hash-pinned beside the
    prompts (`tests/test_prompt_pin.py`).
  - C43: `term_audit.py` and `reresolve_terms.py` read `temporal_standardization.method`, by its
    member tokens.
  - Four prompt hashes moved and are re-pinned, each with a dated note and the superseded
    value: TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT, VERIFIER_PROMPT and
    PER_ACQUISITION_EXTRACTION_PROMPT. EXTRACTION_PROMPT, MOTION_METHOD_PROMPT and the twelve
    request schemas are unchanged.
  - Gates against the D4 tree as committed (`a0f445c`), on stored records: re-resolve, re-render,
    the checking pass's draft, the migrated documents and the scorer reports are identical. The
    audit report gains the stored wordings of the one field.
  - Checks: both suites and the hooks. On the author's word of that day no review agents and no
    mutation run were used for this step.
- **D5. Inference pass (B6):**
  - code and KB tables, tests;
  - the three groups D1 measured (B6), where ruled in;
  - a dry run on stored records with the fills listed, no model call.
- **D5b. Cost (C6):**
  - the replay mode for unchanged calls, and the gate skip for known-fMRI corpus papers;
  - tests, and a dry run on stored records showing which calls would replay, with no model call.
- **D6. Checks before any run:**
  - both suites (root and extractor_mvp);
  - pre-commit twice;
  - a mutation per rule, each diff shown non-empty;
  - CI green after the push.
- **D7. The run (after the author's say-so):**
  - from a worktree pinned at the vintage commit, under caffeinate, with GROBID, every tested_lit
    folder as `--corpus`;
  - scored with score_arms and the containment column against the 2026-11-15 arms.
  - The comparison is what the vintage changed, card by card, in counts.

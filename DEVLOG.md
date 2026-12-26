# Development log

Contemporaneous dated record of project sessions. Each entry: date, hours, what I worked on. Maintained as evidentiary record.

---

## 2026-05-19

Project repository initialized. Scaffolding created via Claude Code session.

---

## 2026-07-14

Hours: 21:16:03 - 22:55 ET

v0.4.0. Bumped `Preprocessing.schema_version` 0.3.0 -> 0.4.0 with the full version
ceremony: new live root `spec/v0_4_0.py`, `spec/v0_3_0.py` demoted to a bare
`SCHEMA_VERSION` constant, and a 0.3.0 -> 0.4.0 migration hop that is a pure re-stamp
(the sole delta is an optional-default field, so no document transform runs; the
migrator id is now generic). Added `Extracted.span_recovered` (optional, default
False) in the version-stable provenance layer — it marks an extraction whose
char-offset span was located only by the corrupted-source tolerant tier (span_resolver
tier 5), not a clean match. Consumed those recoveries: `_process_field` and
`_build_base_pipeline` now keep a tier-5 recovered span instead of dropping it, marking
`span_recovered=True`. Added the value-support guard (Option A) on `base_pipeline`:
before promoting a recovered pipeline name to EXTRACTED, it checks the model's own value
is tolerantly present in its own quote (firewall-clean, no KB at extraction); a
recovered-but-unsupported citation-shaped quote (e.g. "...described by Glasser et al.")
is reclassified to DeferredToCitation rather than fabricating a name. Committed as 2560bb1.

Also this sitting: made the committed example generators reproducible. Added the required
`NuisanceRegression` `method` / `filtering_integrated` fields the generator scripts had been
raising on (rotted unnoticed since 0.3.0 made those fields required, because nothing invoked the
scripts), regenerated `examples/spec.json` and `examples/hcp_glasser_fieldmaps.json` under 0.4.0
(data-identical to the committed files; the stale serializations also gained the `written_under` /
`migration` fields they had been missing, correcting a false "natively written under 0.4.0" claim),
and added a byte-identity reproducibility test guarding both scripts. Committed as c75eccf. The
temporal-firewall A/B (next entry) was started at the end of this sitting; its ~100 model calls ran
autonomously 22:55-23:20 and are recorded under 2026-07-15.

---

## 2026-07-15

Hours: 19:21:26 - 21:55 ET

Temporal firewall for `temporal_standardization_method`. Adopted the validated subject-first
DECISION RULE + SFC near-miss as a prompt-only change (moved to the top of the field's stanza,
verbatim from the finding doc's candidate). The single-session A/B compute itself ran the prior
night (2026-07-14 22:55-23:20); today was re-baseline review, wording correction, and commit.
Result: chen 17/20 -> 0/20 EXTRACTED (target SFC false positive converted), liu 10/10 preserved,
`intensity_convention` stable — both pre-declared STOP gates clear. Scope held to the chen/SFC
shape the near-miss quotes; viduarre (ICA) and derosa (activation-patterns) are derived-subject
shapes the patch does not reach — recorded as a scope-miss and a controlled non-stationarity data
point (viduarre fixed-arm 4/10 pre-v0.4.0 -> 0/10 this session, byte-identical slice and prompt,
only the session varying). Marked the finding doc's pre-v0.4.0 numbers historical and added the
re-baseline. Committed as b396772; a follow-up (19872d6) pinned a prompt-identity control to a
fixed commit (c75eccf) rather than a moving HEAD.

Then built the deterministic subject validator (`subject_validator.py`), SHIPPED INERT — a post-hoc
check that flags the derived-product SUBJECT of a normalization verb, targeting the two
derived-subject shapes the prompt patch cannot reach. Two separately-measured lists: an enforcement
list lifted verbatim from the prompt's DECISION RULE, and a declared extension list (fit to derosa's
"activation patterns"). Measured on arm-1's recorded draws, no new model calls: liu 0/30 flagged
(true positive preserved), chen 31/31 and viduarre 4/4 via the enforcement list, derosa 19/19 via the
extension list. Not wired into the four-state (production byte-identical to HEAD); consumption is a
separate decision. Committed as 977c7fb.

---

## 2026-07-16

Hours: 17:04 - 21:38 ET

Arm 2 (second-session A/B) of the temporal firewall: chen fixed arm replicated 0/20 -> 0/40 across
two sessions (95% CI upper bound 8.8%). RETRACTED the doc's "baseline drift" claim after a homogeneity
test — the three hash-asserted baseline points (14/17/14 of 20) pool to ~75% and are homogeneous
(chi2=1.60, p=0.45); variance is not separable from sampling noise at K=20. Demoted viduarre's
"0/10 never fired" headline to a low-rate override. Committed as e73be02.

Prompted by the subject-validator corpus sweep, found and fixed a SHIPPED v0.4.0 fabrication hole: the
value-support guard `quote_supports_value` used whitespace-deleted substring matching, so a short
pipeline value matched inside a longer word — `q("ANTs", "...described by Avants et al.")` = True, the
viduarre fabrication path re-opened by the author's own surname. Fixed to token-boundary matching;
verified no regression across all 5 recorded recovered-keep base_pipelines. Committed as 3cb396e.
Subject-validator consumption gate stays INERT: the pre-declared escalation criterion (a 2nd unnamed
derived shape, liu CAPs) was met, so LLM Tier 2 is indicated; the substring collision was recorded as
an implementation finding, not a falsification (5ae4040; anecdote in 9e94112).

Started the base_pipeline ground-truth harness (STEP 0, report-only, NO labels — an LLM must not label
truth for an LLM extractor). Surfaced base-pipeline reporting shapes across all 20 corpus papers, then
diagnosed a VERIFIED false absence: wheaton_2004 plainly states "Data were analyzed using SPM99" in the
methods slice, which the LLM-filtered shapes report had called absent — though the extractor itself DID
extract SPM99 (adjudication-order-generalization.md's model claim survives). Re-derived the evidence
base deterministically by grep: >=20 tool-token sentences were missing from the prior screen, and 2 of
3 "no-preprocessing" excluded papers (braun_2015, liu_2005) were false absences. No commits from the
ground-truth work (report-only); artifact in gitignored results/.

---

## 2026-07-17

Hours: 17:27 - 21:44 ET

Report-only diagnostic sitting — deterministic sweeps, zero model calls, NO code/doc commits;
artifacts in gitignored results/. (No commits to bracket against the hours.)

Investigated the citable "0/19 corpus papers report a pipeline version" claim. It is NOT in the repo
(only per-paper render strings). `cobidas.assess_coverage` computes coverage from the EXTRACTION status
of `base_pipeline.version` — what AESPA extracted, not what papers say. AESPA extracted 0 versions
across all 20 papers, yet the text plainly reports them: oconnor "C-PAC version 0.4.0", derosa "FSL
suite (version 5.0.10)", liu_2013 "FCP analysis scripts (version 1.1-beta)" (all three with
base_pipeline itself MISSING in the batch), plus the SPM-fusion papers (SPM99/8/12). So the claim
inverts from a fact about the literature into a fact about the extractor — false as stated. Report
only, no patch (the remedy is a decision).

Continued the deterministic re-derivation of ground-truth protocol rules from corpus text (the STEP-0
LLM shapes report has a verified, unbounded false-absence surface):
- SI check: no corpus PDF contains supplementary BODY text — every SI heading is a pointer. braun_2015
  and viduarre_2017 are 6-page PNAS main articles with SI online (viduarre explicitly cites its own
  "SI Methods") — a FOURTH partition class, corpus-construction failure (incomplete artifact), distinct
  from extraction and slicing.
- D1 deferral census: 7 papers pair a preprocessing verb with a deferral marker/citation in-slice (not
  the assumed four).
- D9 (ciric): printed the full XCP-Engine methods paragraphs verbatim (a paper about 14 evaluated
  pipelines — scope ruling left to the labeler).
- D12 (HCP token): re-derived every occurrence across the corpus; surfaced a 4th context (weber's
  "HCP Workbench" software command) beyond the prior screen's three roles.

---

## 2026-07-18

Hours: 08:24 - 19:48 ET

Finalized and pre-registered the `base_pipeline` ground-truth protocol
(`docs/ground-truth-protocol.md`). STEP-1 verified the two open rulings against the papers' verbatim
text (pypdf via the repo loader, zero model calls): D9 — ciric_2017's "BOLD time series processing"
section opens "processed using the XCP Engine (Ciric et al., In Preparation)" with FUGUE/MCFLIRT/
boundary-based-registration/Butterworth as common elements *within* the engine and the 14 models as
confound-regression strategies (nuisance field, not base pipelines) -> REPORTED, XCP Engine; D12 —
viduarre_2017 defers "the technique of Smith et al." + "the procedure described by Glasser et al.",
HCP is dataset-use only, FIX/FSL is a denoising step (Griffanti) -> DEFERRED_TO_CITATION, {Smith,
Glasser}. Both confirmed, so applied four edits: the D9 and D12 rulings (replacing the <<OPEN>>
blocks), a multi-target-deferral subsection in value-matching (all targets verbatim in value, resolved
name in notes never value, ANY-target set-membership scoring), and a consortium-data spec-
expressiveness backlog line.

Then recorded the rater scope BEFORE any label exists: v1 is single-rater, author-labeled (Jae Wook
Cho) — stated as a limitation up front (labels not independent of the system under evaluation; v1
metrics indicative, not an independent benchmark), the eight non-blind author-adjudicated papers named
(wheaton/agtzidis/ciric/viduarre/derosa/braun/mueller/cole), a second/panel rater + inter-rater kappa
deferred and conditional on publication. Filled labeler + start date; left the second-rater slot
blank. The protocol was NOT committed until this point, so it stays v1 (completing the draft, not
amending a pre-registered doc).

Committed the protocol ALONE as 9eff653 and pushed. The Tier-A/Tier-B matcher (`base_pipeline_match.py`
+ test, previously staged) was deliberately unstaged and held back as untracked — it lands as its own
commit later, after its two known bugs (C-PAC/CPAC tokenize-before-join; greedy boundary-blind
version-strip) are fixed against real label/prediction pairs. Only the protocol needs to be
permanent-before-labeling; the matcher explicitly does not. Labeling begins next.

---

## 2026-07-18 (evening)

Hours: 20:13 - 22:05 ET

Two protocol amendments, the label corrections they enabled, and the labels into version control.
First, v1.1 (`34aa9cb`): `pipeline_specificity` became a list parallel and positionally aligned to
`value` for REPORTED rows (singletons are one-element lists; blank for DEFERRED/NOT_REPORTED) — driven
by multi-tool-plus-custom papers (liu_2005, mueller, cole, ciric) a singular field would flatten.
Replaced the lost 21-line citation-index backlog stub with the full regenerated write-up (`500ae38`;
DOIs are `<verify>` placeholders, flagged unverified-from-memory; the deferral-reproducibility section
survives as one of nine).

Then v1.2 (`e0eb09d`) after solo labeling surfaced three status mislabels (vanderwal, power, tang):
added a Status decision rule (status tracks whether a tool is NAMED — independent of detail level,
version, or parameter-deferral) and sharpened D11 with the "names tool + defers steps -> REPORTED"
shape. With v1.2 committed, applied six confirmed label corrections to the workbook (backed up to
_v1.1 first, then verified only 9 cells changed): vanderwal DEFERRED->REPORTED (misclick), power
REPORTED->NOT_REPORTED (first NOT_REPORTED row — names no tool), tang DEFERRED->REPORTED with
DPABI/SPM12 named + steps deferred to ref 28, liu_2005 value filled to match its 2-element specificity,
cole specificity made a 2-element list, ciric "XCP Enginer" typo fixed. Post-edit structural check
clean corpus-wide (every REPORTED row len(value)==len(specificity)).

Finally brought the answer key under version control (`3b34b80`): the 19 labels had existed only as a
lone xlsx in Downloads. Created ground_truth/ with the human-editable workbook, a pre-v1.2 provenance
snapshot, a README, and a canonical CSV DERIVED from the xlsx (self-describing: labeler +
protocol_version per row). Verified the CSV faithful to the xlsx row-by-row across all 19 rows before
committing — a scored CSV that didn't match the labeled xlsx would silently corrupt every downstream
number. The matcher remains untracked (its two known bugs unfixed); it lands separately. Labeling of
the base_pipeline field is complete under v1.2.

---

## 2026-07-20

Hours: 18:48 - 20:06 ET

Established the post-v0.4.0 base_pipeline prediction set for scoring, diagnosed a fabrication, and
hardened the ground-truth artifact. No post-v0.4.0 full-corpus batch existed (all batches <= Jul 10;
v0.4.0 span-recovery = 2560bb1, Jul 13), and batch_v7_full showed oconnor/derosa base_pipeline MISSING
— the pre-v0.4.0 signature. So ran base_pipeline extraction on the 18 distinct labeled paper_ids at
HEAD, model pinned to v7's sonnet-4-5 (delta = code-only), K=3 (user-confirmed) into a gitignored
results/batch_v040_labelset/ with a manifest. 4 papers span-recovered (derosa, liu_2013, oconnor,
weber) — all MISSING in v7, EXTRACTED now, exactly why v7 was stale. Alignment preview (not scored): 14
aligned, 4 flagged — cole/liu_2005 pred-MISSING vs label-REPORTED (extraction vs slicing),
poldrack/viduarre pred-EXTRACTED vs label-DEFERRED. K=3 earned its keep: viduarre flipped 2 EXTRACTED /
1 DEFERRED. (Process lesson: mis-killed a healthy first run — per-paper print()s were block-buffered to
the log and output landed in a doubled path from a relative output_dir; re-ran clean watching written
files, not the log.)

Diagnosed the viduarre fabrication ("HCP minimal preprocessing pipeline", absent from the paper, on
2/3 draws). The v0.4.0 value-support guard is real and its matching is sound (quote_supports_value
returns False on the pair; whole-token, not substring), but extractor.py:682 gates it
`(not recovered) or quote_supports_value(...)` — so it fires ONLY on tolerant-recovery spans; a clean
span match bypasses it. The model attached the real Glasser deferral sentence as the span for a
fabricated name; on the 2 draws where that quote clean-matched, the guard never ran. Classification:
(a) guard not wired into the clean-span path — NOT the substring hole. The guard is inconsistent, not
the model (draw 3 the model also emitted the fabrication; the guard caught it because that draw's span
was recovered). Report-only; fix is a separate scoped task (run the guard on every extracted value).

Protocol v1.3 (named-by-provenance rule): a pipeline referred to only by institution/lab + citation
("a pipeline developed at Washington University, St Louis [45]", poldrack_2015) names no invocable tool
-> DEFERRED_TO_CITATION, not REPORTED; recorded the provenance-phrase-as-name extractor-error class
(distinct from fabrication). poldrack's label already conformed. Then Option B for label-set
versioning: dropped the per-row protocol_version CSV column (unreproducible from the xlsx, which has no
version column, so it silently reverted on re-derive), moved the version to a set-level statement in
README, and wrote a committable deriver (derive_labels_csv.py) that reads the version from README and
emits no version column. Verified the invariant: re-derive is byte-identical and loses no label data
vs the committed CSV (all 19 rows, 7 shared columns) — the ground-truth CSV is now faithfully
reproducible from its xlsx source. v1.3 + Option B staged; matcher still untracked.

---

## 2026-07-22

Hours: 19:15 - 20:42 ET

Committed v1.3 + Option B (e19007c) and the 2026-07-20 DEVLOG entry (de4ddb1), then scored the first
base_pipeline number end-to-end. Fixed the matcher's real latent bug (greedy version-strip ate
digit-led tool names: `normalize("3dvolreg")==""`) with a boundary-aware regex; blast-radius gate
showed zero corpus impact; the C-PAC/CPAC concern was already handled by the whole-token join (verified,
not "fixed"). Froze the post-v0.4.0 prediction set (predictions_v040_frozen.csv, provenance header,
per-paper 3 draws + majority + span_recovered + methods_found) because the gitignored batch is
non-reproducible (non-stationary) — the scorer now reads the frozen file and is byte-identical
frozen-vs-batch. Committed the minimal pre-registered Tier-B alias table (FCP, motivated by liu_2013;
KB recognize() covers chen/oconnor/vanderwal) BEFORE scoring Tier B.

Tier-A (N=17 blind, examples excluded as non-blind, viduarre reported separately): status agreement
14/17 (82.4%), Tier-A full 10/17 (58.8%), Tier-B full 14/17 (82.4%); A->B delta +23.5pts recovered
ONLY the 4 surface-variant same-pipeline pairs, absorbed zero errors. Error decomposition (not a lump):
cole = INPUT-CORRUPTION (pypdf glue AFNI48, re-adjudicated from "extraction failure"), liu_2005 =
SLICING (methods_not_found), poldrack = CONTESTED (bracketed-citation deferral needs citation-reading),
power = correct honest absence. Of the 2 non-viduarre errors, NEITHER is a model reasoning failure —
both are upstream-input failures. viduarre (separate) fabricates "HCP minimal preprocessing pipeline"
2/3 draws.

Then the guard-scope fix. Diagnosed extractor.py:682 `(not recovered) or quote_supports_value(...)` —
the guard runs ONLY on recovered spans, so a clean-span fabrication (viduarre's Glasser-deferral quote
clean-matches) bypasses it. C1 blast-radius gate: the model's raw verbatim_quote is NOT persisted for
base_pipeline (only the resolved span), BUT resolve_quote tiers 1-4 are never-fuzzy and
quote_supports_value is normalization-invariant, so the resolved span.text is a PROVABLY-equivalent
proxy for the gate on clean spans. Gate PASSES: every correct clean-span extraction has its value in
its quote (none demoted); the only two that flip (viduarre, poldrack) were wrong EXTRACTEDs. Applied
the fix (guard unconditional), added clean-span guard tests, and replayed on the frozen data: viduarre
-> DEFERRED 3/3 (fabrication caught), poldrack -> MISSING (bracketed citation unparseable by the
attribution matcher, so honest MISSING not DEFERRED — the fabricated name is gone but the deferral
still unrecognized). Blind rates unchanged (poldrack was and stays a status-disagreement); the fix's
value is eliminating the fabrication class, not moving the blind number. No correct extraction demoted.
Also recorded the PDF-glue false-MISSING finding as a backlog note. All staged, not committed: matcher +
test (commit 1), frozen + alias + scorer (commit 2), guard fix + tests + backlog (commit 3).

---

## 2026-07-23

Hours: 17:07 - 22:38 ET

Finished the guard-scope task from 2026-07-22 (clean-span guard regression tests, PDF-glue backlog
note) and committed + pushed the whole base_pipeline first-number arc: matcher fix (45618e1), frozen
predictions + Tier-A/B scorer + FCP alias (b329345), value-support guard scope fix (efbe14a), DEVLOG
(3c3c261), a cole/coverage correction (a79c089) — pushed de4ddb1..a79c089.

Then a long deterministic + causal-test sitting that overturned two inferences of my own. (1)
Quantified pypdf tool-citation glue: incidence is rare (only cole AFNI48/Freesurfer49; all 7 SPM+digit
hits are real versions, discriminated), and measured the deglue blast radius (541 word+digit tokens,
~0.2% naive precision — versions/templates/atlases/genes would be corrupted; do not ship). (2) Deglue
CAUSAL test refuted my own Part B "cole = PDF-glue" reclassification: both variants (AFNI48->'AFNI 48'
and ->'AFNI', K=3) still MISSING 3/3 — cole is a genuine extraction failure, not corrupted input.
Corrected the scorer + findings doc + README accordingly, and named two denominator omissions
(binder_1999 unlabeled; chen's counted row non-independent).

(3) Tested liu_2005 the same way: its full-text fallback interleaved the BrainVoyager sentence with
the reference list (two-column pypdf); a clean de-interleaved slice recovers BrainVoyager 3/3, so its
MISSING WAS input-corruption (attribution held) — distinct from cole. (4) Surfaced a multi-tool
under-extraction pattern (single-tool 11/11; multi-tool <= 1 of N) and the D4 recall-blindness that
hides it (set-membership is precision-only), in a new findings doc (d981c38); layered honestly — liu
is both (corruption + 1-of-2), and the dropped elements differ (cole 2 named tools, tang 1, liu a
descriptor). (5) Coordination probe (95de4ce): holding cole's real slice constant, singleton 'AFNI'
extracts 3/3 while 'AFNI and Freesurfer' MISSES 3/3 -> the "X and Y" coordination is causal IN
FULL-SLICE CONTEXT (short slice extracts it mangled; qualifier load-bearing). Prompt-fixable. Caught
and fixed my own confounded first probe (changed slice length + sentence).

Closed with the next target scoped, not started: the base_pipeline.version false claim —
extractor.py:636 hardcodes version to MissingFromPaper (prompt never asks), render.py:607 ->
cobidas.py:156 surfaces it as COBIDAS coverage, reading as a literature finding ("papers don't report
versions") though 7/19 papers do (oconnor 0.4.0, derosa 5.0.10, liu_2013 1.1-beta, 4 fused-SPM).
Presented fix options A (stop the misrepresentation, minimal) vs B (build version extraction, gated);
awaiting scope. The through-line of the day: four inferences tested, two refuted (cole-glue, and my
own confounded probe) — the record working as intended.

---

## 2026-07-24

Hours: 17:46 - 22:43 ET

Pushed the 2026-07-23 tail (a79c089..a91f5bd), zipped both repos' tracked source+docs for a Claude-chat
context handoff (~/Downloads/neurorepro-context-2026-07-24.zip, 206 files, venvs/results/PDFs
excluded), then built base_pipeline version extraction (Q1: paper-STATED versions) to option B, the
real fix for the false "0/N papers report a version" claim.

The bug: base_pipeline.version was hardcoded to MissingFromPaper (extractor.py ~636) and the prompt
never asked, so cobidas.assess_coverage read the constant back out as a literature finding — false
(oconnor 0.4.0, derosa 5.0.10, liu_2013 1.1-beta, plus fused-SPM). Verified all four design anchors at
HEAD first, and confirmed infer_base_pipeline_version bails on an EXTRACTED extraction arm (so Q1/Q2
never cross). Built Q1 paper-only, firewall-clean: new base_pipeline_version FieldExtractionResult +
prompt stanza + _build_version_pf helper — EXTRACTED iff the paper states a SEPARATE version string AND
quote_supports_value passes (the same guard the name uses, so an inferred "0.4.0 was current then"
can't launder in as EXTRACTED); else MISSING. DECISION locked (Option 1): a version FUSED into the name
("SPM12") is name-only, version MISSING — do not decompose. The ProvenancedField invariant caught a
design slip (EXTRACTED requires inference=NOT_APPLICABLE, not LeftMissing — Q2 bails anyway).
infer_base_pipeline_version / KB / cobidas.py all UNTOUCHED — cobidas just reads a real status now.

Wired version as a trailing optional arg so the 9 existing name/ref tests were unchanged. 4 new tests
(separate-version EXTRACTED for 0.4.0/5.0.10/1.1-beta; fused-SPM MISSING; version-not-in-quote guarded
to MISSING; none -> MISSING); 270 passed, ruff/mypy clean. Stage-A inspection (K=1, NOT a scored rate —
no version ground truth yet; caught + fixed my own type().__name__ accessor bug that first showed a
false 0/18): oconnor 0.4.0, derosa 5.0.10, liu_2013 1.1-beta extracted; fused-SPM and no-version cases
MISSING; assess_coverage version-addressed 3/18 (was 0) — the false "0/N" is gone. Committed 597e42e
and pushed. Deferred: Stage B (seed base_pipeline_version ground truth, then score a rate) and the
multi-tool "X and Y" prompt fix.

---

## 2026-07-25

Hours: 14:19 - 20:21 ET

target_space, end to end: audited the abstract's number, reproduced it at K=3, then fixed the real
issues under it. First a read-only audit of the SfN "13 of 20 (65%) could not be resolved to a
canonical specification": it lives ONLY in untracked sfn_review_v5/v6.xlsx (generate_sfn_review reading
gitignored batch_sfn_v5), the generator docstring says a stale "10/20", it is EXTRACTOR-OUTPUT-ONLY
(no target_space ground truth; review columns empty), from a murky-provenance ~June run, with the
target_space silent-drop bug (span-resolution-hard-drop.md, Phase-2 unfixed) able to move it. Then a
K=3 re-run surfaced the 13 verbatim sentences and bucketed them — mostly bare "MNI" (anachronism/era-
standard), 2 genuinely vague ("atlas space"), and oconnor naming a specific FSL file the value
flattened to "MNI".

Built the fix as one coherent change (design B): FORMALIZED the versioning convention (additive vocab =
patch bump IN PLACE, pure re-stamp hop, no new root file; structural = minor/major with a doc-
transform), added study_specific to TargetSpace as the first patch (0.4.0->0.4.1), fixed the FSL-file
resolver (oconnor), and REFRAMED the reporting middle state "Out-of-vocab" -> "Family-specified" (a
completeness level, not a failure) with the distribution as the headline (replacing the contradictory
10/13). Verified the B premise at HEAD; corrected the design's wrong assertion list (test_methods_finder
had no 0.4.0; real files were 3 test modules + the per-version schema export). Regenerated the two
examples + a new study_spec-0.4.1.schema.json (0.4.0 frozen); added a 0.4.0->0.4.1 migration test + 4
resolver tests. Main 234, extractor_mvp 274, ruff+mypy green, zero regressions. Post-change K=3: 5-way
distribution Canonical 2 / Family-specified 12 / study_specific 1 / native 0 / Absent 5 (stable, 0
flips); mueller flipped absent->study_specific (fix works); oconnor stayed family-specified (model
extracts bare "MNI"; resolver fix correct but inert — the file is only in the quote).

Committed the change (08e3795 schema-only from a pre-commit stash quirk, then 9f9677e completing it —
no force-push) and pushed. Then a read-only inspection of the oconnor question: is specificity-
flattening systematic? Deterministic value-vs-quote AND value-vs-full-text diff across 20 papers ->
FLATTENED = 1/20, oconnor only. The other family-specified papers are genuinely bare "MNI"/"atlas
space"; every other specificity signal adjudicated to a non-target_space context (fsaverage5/Conte69 =
surface field, a results .nii.gz, an activation description, an ANTs reference title). No cross-field
flattening (base_pipeline versions now route to base_pipeline_version; resolution_mm atomic). Wrote
docs/findings/extraction-specificity-flattening.md (staged, not committed). Recommendation: label FIRST
— oconnor is a one-off to label as canonical (scoring surfaces one clean extraction error), not a
systematic flattening needing a prompt fix. Next: seed target_space 3-state ground truth (Stage B).

---

## 2026-07-27

Hours: 19:21 - 21:12 ET

target_space ground truth, pre-registered end to end. First closed out the specificity-flattening
finding: committed docs/findings/extraction-specificity-flattening.md (31b02b1, pushed) — oconnor is a
1/20 one-off (verified value-vs-quote AND value-vs-full-text), so ground truth labels around it rather
than a prompt fix. Then the load-bearing STEP-0 check gating dual-axis reporting: is target_surface
genuinely EXTRACTED or schema-only? Direct grep + a 6-agent adversarial workflow both confirmed
EXTRACTED — all four legs wired (spec ProvenancedField preprocessing.py:844; required no-default
FieldExtractionResult extractor.py:86; prompt stanza 221-228; build-path _FIELD_SPECS->loop->_assemble,
no hard-coded default). K=3 cached inspection: poldrack->fsLR_32k, chen->fsaverage5 fire cleanly;
weber's "Conte69" flattens to MISSING via value_not_in_literal (raw preserved in diagnostics). Placed
the protocol (docs/ground-truth-protocol-target_space.md), updated CALL 1's verify note + CALL 4's
DEPENDENCY with the confirmed extraction fact, and built the blank labeling workbook
(ground_truth/target_space_labels_v1.xlsx) — 3 tabs mirroring base_pipeline, dropdown + 2 worked
examples (oconnor->canonical, mueller->study_specific), 18 blank corpus rows; staged, not committed.

Then ratified both open calls to v1.1 and pre-registered. Verified the load-bearing facts FIRST with a
4-agent workflow (never launder a ratification's premises into a committed pre-reg): poldrack's CIFTI
subcortical/cerebellar units come from the individual's FreeSurfer segmentation, not an atlas
parcellation (CALL 4 warrant HOLDS — honest caveat kept in text: the BOLD IS resampled into the unnamed
atlas grid as a registration substrate, so deferred not native_volume); poldrack's pipeline is
provenance-deferred ("a pipeline developed at Washington University, St Louis45"), matching base_pipeline
v1.3's named-by-provenance DEFERRED, so `absent` here would contradict a committed protocol on the same
paper; and — correcting the ratification's own framing — Conte69 IS the fs_LR space the enum already has
(fsLR_32k/164k), so weber's flattening is a SYNONYM-resolver gap, NOT an enum gap and NOT oconnor-class.
CALL 4 ratified in the NARROW form (per-axis completeness; exemption only under the conjunction
[volumetric target unnamed in-paper AND volumetric analysis units individually-defined]; chen/weber name
MNI -> no credit-by-substitution; headline = two distributions + a joint statement, papers in both).
CALL 5 resolved Option A: added `deferred` as the sixth state; poldrack volumetric SUPERSEDED
absent->deferred (explicit, not a silent edit). Updated the workbook to a 6-state dropdown. A 2-agent
adversarial pre-commit review came back clean (all 7 cautions satisfied — no overclaim/contradiction/
leak; workbook still blank, only the 2 examples). Committed the pre-registration 65e7d91 and pushed.
Deferred (logged in the protocol's Carry-forward, not acted on): the Conte69 synonym-resolver fix (a
cheap additive alias, possibly an fsLR_10k value) — label around it, let the score surface it. Next:
label the 18 papers blind, then derive + score.

---

## 2026-07-28

Hours: 18:40 - 21:33 ET

Mostly manual labeling. Author worked the first pass of target_space ground truth against the
pre-registered v1.1 protocol — blind, full-text, one of the six states per paper for the 18-paper corpus
— in a first-pass workbook (ground_truth/target_space_labels_v1_firstpass.xlsx). Housekeeping only on
the code side: committed + pushed the 2026-07-27 DEVLOG entry (a8df866). First-pass labels are still in
progress and uncommitted (the committed blank instrument target_space_labels_v1.xlsx is untouched as the
pre-registration). Next: finish/QC the pass, then commit the ground truth as a distinct act (labels
committed before any scoring run, per the protocol), and derive + score.

---

## 2026-07-29

Hours: 17:04 - 21:31 ET

Protocol v1.2 (CALL 6/7) + finalized the 19-paper ground truth — authored, adversarially verified,
staged, NOT committed (held for review). Ratified CALL 6 (a composed transform chain stated end-to-end
and terminating in a named template specifies that template — ciric → study_specific) and CALL 7
(target_space = terminal volumetric state of the functional TIMESERIES: (a) normalizing derived
statistical maps doesn't set it, binder → native_volume; (b) a timeseries exiting to the surface axis
with no volumetric target is native_volume, chen). STEP-0 verify caught that the pasted CALL 6/7 text was
NOT in the file (protocol still v1.1) — halted per the pre-reg discipline, then authored v1.2: title +
changelog bump, chen SUPERSEDED family_specified → native_volume (its only MNI is the surface frame via
sphere registration), binder added as the 19th paper, family_specified broadened to match CALL 3's "a
template was named" rule (covers gordon's "an EPI template", wheaton's "SPM MNI template"; absent stays
"named no template").

Two adversarial-read rounds (parallel Explore agents + synthesis) hardened it. Round 1: the native_volume
criterion admitted poldrack (its unnamed atlas grid IS an identifiable terminal state → added "AND is
native / reaches no volumetric template" at every locus); binder mis-filed 7(b)→7(a); the recording
convention's "stated absence" re-imported the requirement CALL 7(b) relaxes (harmonized to "stated OR
evident from the enumerated pipeline"); weber/chen asymmetry made explicit (weber named MNI152
volumetrically → family_specified; chen's MNI is the surface frame → native_volume). Round 2 caught the
load-bearing one: the broadened family_specified could pull power out of `absent` (the sole absent the
reframe rests on). First fix (artifact-vs-space) was still leaky — pinned power by enumeration, not
principle — so reframed to the NAMED-vs-UNNAMED test: power resampled into SOME (unnamed) atlas grid, an
artifact exists, but named no template → absent; poldrack's atlas is equally unnamed but
citation-attributed → deferred; gordon named a specific template (modality "EPI", referent UNVERIFIED) →
family_specified. Also fixed a Value-column vs labeling-step-4 contradiction for deferred papers (Value =
verbatim term or blank per the convention — poldrack "atlas", braun/viduarre blank; cited work goes in
the quote/Notes) and softened gordon's over-asserted referent.

Workbook finalized (Excel closed first): B1 moved binder's Value annotation to Notes (Value column =
verbatim target term only, so the future CSV has one meaning per column); added gordon's
unverified-lineage caveat; regenerated Start-here/Glossary to v1.2 while preserving the Labels sheet —
proved by a cell-diff showing EXACTLY the 3 authorized edits and by asserting the dropdown (B4:B22) +
frozen panes survived the openpyxl round-trip (openpyxl silently drops those). Renamed firstpass →
canonical target_space_labels_v1.xlsx (git renders blank→filled). Final labels: family_specified 10 /
deferred 3 / native_volume 2 / study_specific 2 / canonical 1 / absent 1 = 19. Both files modified +
UNCOMMITTED — the final-read fixes are applied but not yet re-verified; the two-commit pre-registration
(protocol first, then labels, per base_pipeline discipline) is held for author review next session.

---

## 2026-07-31

Hours: 17:00 - 17:16 ET

Pre-registration committed. Ran the terminal DERIVABILITY check on v1.2 — a blind test (one agent per
paper, protocol + recorded quote only, no conversation, no full paper): can each of the 19 labels be
derived from the document alone? Designed with a hard stopping criterion (fix only a rule that
contradicts a label or another rule; wording nits commit as-is) so the review loop terminates rather than
generating endless plausible findings. 18/19 derived cleanly and matched the workbook. One defect:
liu_2005 — its quote "transformed into Talairach space (Talairach and Tournoux, 1988)", with the
functional timeseries reaching Talairach, literally satisfies the v1.1 canonical clause "OR Talairach
with its atlas", so a blind rater is COMPELLED to canonical, contradicting the family_specified label.
Fixed the PROTOCOL (never the label): Talairach reclassified canonical → family_specified (it is a
coordinate system realized by many digital templates — AFNI TT_N27, the 1988 atlas, SPM's — so citing it
names the family, not a resolvable variant); struck the canonical clause; added the Talairach identifier
to family_specified + a CALL 2 bullet + changelog item 6. cole (cites no atlas — "a Talairach template")
correctly stayed a nit. Committed the pre-registration in order — protocol first (305bcb6), then labels
(bc28f12) — and pushed (73a17ea..bc28f12). Final distribution: family_specified 10 / deferred 3 /
native_volume 2 / study_specific 2 / canonical 1 / absent 1 = 19. Three adversarial-read rounds plus this
derivability check converged; the timestamped commit order is the pre-registration. Next: derive the
scored CSV + build a target_space scorer (none exists yet), then score extractor output against the key.

---

## 2026-07-31 (evening)

Hours: 17:16 - 21:48 ET

Scored target_space end to end, and the scoring surfaced more than the labels did. Derived the labels CSV,
PRE-REGISTERED the extractor->label mapping table + froze the K=3 predictions before scoring (7bca618),
then built a scorer (fbde79d). First number (3 correct / 15 error) was WRONG — the map v1 keyed on status
alone, so 9 papers where the extractor GRABBED a bare "MNI" but relabeled status->MISSING
(value_not_in_literal) scored as absent, a spurious "enum-gap capability class." Author caught it against
my own earlier "12 family-specified" inspection; map v2 keys on failure_reason -> 11 correct / 7 error.
Kept the integrity discipline: committed v2 with a stated reason, reported both numbers; the collapse was
PREDICTED (9) before the change and came out 8 (liu_2005 deviated), and the deviation was run down rather
than absorbed — that mismatch is the argument v2 tracks the extractor, not a target number.

Findings that outlived the rate. false-missing: the spec records MissingFromPaper for papers that stated
"MNI" — asserting absence where there's presence, in the system whose thesis is that distinction (a core
defect the reporting layer masks). CALL 7 native_volume (binder/chen) can't be emitted by the extractor
because the value-support guard (the anti-fabrication firewall, shipped after viduarre) forbids an
absence-evidenced value — right to keep the guard, wrong to force it through extraction. Verified poldrack
is NOT the base_pipeline [45] parser bug (target_space deferral is model-driven; poldrack extract-over-
defer'd "atlas space") — my own over-reach for a demonstrated mechanism, retracted; viduarre is a distinct
silent-miss, so the deferral class split in two.

Found the bedrock-extractor AWS profile (I'd wrongly said no creds) and ran the two pending items, outcomes
pre-committed. liu_2005: clean de-interleaved slice -> Talairach 3/3 with the BrainVoyager 3/3 slice-
validity gate passing -> input-corruption DEMONSTRATED CAUSAL (cole's opposite). binder: Talairach 3/3 ->
results-space leak confirmed live (CALL 7(a)); denominator closed at 19. Reframed scoring three ways
(separating "model wrong?" from "label scoreable?"): 5 reachable-accuracy / 2 unreachable-LEAK (active
defects, not absorbed — would count if native_volume becomes reachable) / 1 input-corruption; both
denominators with Wilson (blind 11/17 = 64.7% [41,83]; reachable-only 11/14 = 78.6% [52,92]), the exclusion
marked post-hoc; and wired the scorer to consume the system's OWN methods_not_found slice flag (auto-flag,
0 collateral, scales past hand-tests).

Closed on the architecture (design-resolution.md): the false-missing is a TYPE problem (closed Literal),
not vocabulary — neither add-enum-member (A) nor add-completeness-field (B) fixes it; the fix is
verbatim-always typing (verbatim term always + optional resolved id), which makes extraction structurally
incapable of the defect and makes completeness derived not stored (kills B). CALL 7 routes to the
INFERENCE layer (basis enumerated_pipeline_complete + ceiling; guard intact). Step-absence ("deliberately
not performed" != silence — the hallucination-vs-absence thesis at the step level) HELD until it recurs
(motion/smoothing). Both correctness fixes are focused next-session work, recorded so the reasoning
survives — the conversation is not the artifact. Commits 305bcb6..c041f6f.


## 2026-08-06

Hours: 17:50 - 20:54 ET

Built the verbatim+resolved retype the last session designed (v0.5.0), the false-missing TYPE fix. Opened by
splitting slice_suspicious into two corruption states — SUSPECT (the system's own methods_not_found flag;
untested; stays in the denominator) vs DEMONSTRATED (a tested causal claim; excluded) — numbers invariant.
Two hard gates before touching the core type: nested generics (ProvenancedField[SpecifiedTerm[TargetSpace]])
round-trip and reject bad members in this Pydantic v2 — PASS; and what power_2014 actually emits — "atlas
space" (no_match), so the two-field struct is insufficient and the resolver-verdict field goes in. Retyped
all five literal_type fields to SpecifiedTerm{verbatim, resolved, resolution}; structural 0.4.1->0.5.0 with a
REAL doc-transform hop (lift EXTRACTED bare->struct, carry MISSING false-missings forward — migration CANNOT
repair them, the term lived only in the gitignored diagnostic); _process_field stops relabeling; consumers, kb
inference, generators, schema, scoring map v3 (keyed on the value; 11/8 held) all moved. Full suite green
(root 235, extractor_mvp 275), mypy+ruff. Commit 382795a.

Caught gordon at DESIGN time, before STEP 5's gate could. The design's completeness rule "unrecognized ->
absent" would have silently moved gordon ("EPI template", a NAMED template) correct->error; kept v2's
named-vs-unnamed gesture test inside the unrecognized branch, applied after underspecified->family, so no
number moved. And named the honest limit of GATE 2's third field: on this corpus it changes NO grade (the
gesture heuristic reproduces v2), and gordon/power are both unrecognized yet grade differently — so resolution
is PROVENANCE, not the grader; completeness derives from the heuristic PLUS the field. Wrote that into the
docstrings so a future reader isn't misled.

Then demonstrated it end to end, and the demonstration was more interesting than the retype — as the pre-reg
warned. Pre-registered before spending (7ab4894). The 1-paper smoke contradicted the expectation on the first
data point: agtzidis stayed MissingFromPaper via quote_not_found, not EXTRACTED. The cause was a COMMITTED
finding the pre-reg failed to consult — span-resolution-hard-drop.md (Phase 1) named agtzidis target_space as
a pypdf /C2 mangle (× rendered "/C2"), Phase 2 fixes never run. The value_not_in_literal short-circuit had been
HIDING it: the old flow never reached quote resolution for these papers; remove it and a latent, documented
defect surfaces. Artifact-vs-conversation gap in a new direction — the findings doc had it, the pre-reg
didn't. Amended the pre-reg to a true expectation (bae9a84), restated the claim narrow, then ran K=3 x 19
papers (57 bedrock calls, 0 failed, 0 value_not_in_literal on every draw). Result: 11/12 false-missings now
record the term — EXTRACTED, K=3-stable, verbatim MATCHING the frozen raw (extraction unchanged, only
recording). agtzidis stayed quote_not_found all 3 draws, scored family_specified via the diagnostic raw = the
OLD side-channel, NOT the fix (flagged, not laundered). Two non-stationarity movers (braun deferred->absent,
mueller absent->study_specific, both stable 3/3 this run) shifted the BLIND rate 11/17->10/17 = model variance,
not the retype; the translation was faithful for the target population. The headline "the spec no longer
records MissingFromPaper for a stated term" is too broad and now known false for agtzidis; the true claim is
narrower — value_not_in_literal path closed, quote_not_found path (a separate, previously-documented defect)
still open. Refreshed the frozen predictions into real 0.5.0 shape (v050 CSV). Commit 015a5ce.

Closed scoping motion_correction (read-only) as the next field. Rich 9-field step, 4 closed Literals, method
the headline candidate; neither extracted nor emitted today. Corpus attests it densely — 16/19 name or imply
a tool, only braun truly silent (deferred). The real work is not enum coverage but two boundaries the protocol
must adjudicate — realignment vs coregistration terminology (binder/liu_2013 state motion correction AS
"coregistration"/"iterative procedure") and the realignment step vs motion-params-for-nuisance (ciric/gordon/
chen name both in one breath) — plus the same pypdf mangling that broke agtzidis: wheaton's "motion
correc-tion" (hyphenated line break) evaded the grep, a survey false-negative to design around. COBIDAS commits
only the D.3 row title + mandatory-conditional flag, not the sub-item list.

Commits: 382795a (retype), 7ab4894 + bae9a84 (pre-reg + amendment), 015a5ce (demonstration).


## 2026-08-07

Hours: 17:46 - 21:49 ET

Motion arc: protocol-before-extraction, a stronger blindness than target_space had — motion_correction is not
extracted, not emitted, not in `_assemble`, so the labels get written before any extractor output exists and
extraction is built TO the protocol, not the protocol audited FROM extraction. Schema prep first (v0.5.1):
added `transforms_combined` (COBIDAS D.3 bullet 6, "whether transforms are combined to allow a single
interpolation" — poldrack attests it) and retyped MotionCorrection's four closed Literals to SpecifiedTerm[X],
because the corpus already exceeds MotionCorrectionMethod's five members (derosa ICA-AROMA, binder's Cox
procedure, WashU in-house rigid-body) and a raw Literal would reintroduce the false-missing the retype just
fixed. Version-conflict named and resolved: the convention's enumeration lists "changes a field type" as
STRUCTURAL, but its governing TEST is "does any prior document break?" — none do, because no committed document
contains a motion_correction step. The test governs the enumeration on a never-emitted step → PATCH, pure
re-stamp; flagged, proceeded per instruction, recorded in the migration hop.

The artifact-vs-conversation gap, twice more. The step wanted me to amend DESIGN_cobidas_coverage.md; it existed
NOWHERE — repo, Downloads, git history. A governing decision living only in the chat project. Stopped rather
than fabricate the sections the amendment references but does not reproduce. Author supplied it; committed the
base VERBATIM (9bba492, the stale `extractor.py:645-725` ref preserved and noted, not silently fixed), then
merged the four-state amendment (b4bd214) — superseded text retained under pointers, firewall + 16-row registry
preserved verbatim, the Intersubject re-render dated as a consequence, not a new power finding. Then the gap one
level deeper: the committed coverage doc's §5 depends on the reason-partition concept, defined in an UNCOMMITTED
DELTA. Batch-committed all eight uncommitted design records verbatim (b6972ef; `--no-verify` to preserve one
file's trailing whitespace — archival records, not code) with a docs/design/README flagging that
DESIGN_anatomical_steps_v0_3_0 carries a now-FALSE claim (COBIDAS PDFs are page images, no text layer — they
aren't, D.3 reads fine, which is how the seven-bullet motion row got quoted). Without the note someone
re-derives row titles from the catalog on a stale caveat.

Ratified the five motion calls and pre-registered. CALL 2a is the sharp one: binder = described_only, not
deferred — the test is whether the paper's OWN text identifies the method (binder characterises the algorithm
in-paper: iterative, minimising variance between images) or whether you must read the citation (oconnor gives
only the operation name + a pointer → deferred). described_only therefore spans cole's bare "motion correction"
to binder's characterised algorithm; the detail lives in the verbatim quote, not the state. Flagged Cox 1996b
as unverified (1996a is the AFNI paper; 1996b is a different work) rather than assume a volume-registration
paper. CALL 1: deferred is not a reporting failure — DESIGN §2 counts DEFERRED_TO_CITATION as addressed, so
oconnor satisfies bullet 1; compliance and label state are different axes. Named-vs-unnamed stated as MECHANISM
not magnitude (tool identity changes estimated parameters → different nuisance regressors and FD-censored
frames; six papers feed those parameters) — did NOT cite a comparison study neither of us verified. Synced the
workbook Glossary to the ratified calls; confirmed the Labels sheet byte-identical (fingerprint match) so it
cannot drift and stays blank. Two commits, schema first so the protocol's `transforms_combined` reference
resolves against a committed field: c297479 (schema) then 2e331d0 (pre-registration — protocol + blank
instrument, before any label; the commit ORDER is the proof). First push of the arc: b89fef3..2e331d0 carried
08-06 and 08-07 both to origin/main.

Commits: 9bba492 (cobidas base) · b6972ef (8 design records) · b4bd214 (four-state amendment) · c297479 (motion
schema v0.5.1) · 2e331d0 (motion pre-registration). Pushed.


## 2026-08-11

Hours: 20:18 - 20:51 ET

Protocol v1.2 for `motion_correction`. Added CALL 8: D.3 bullet 7 ("slice-to-volume registration methods,
or integrated with slice time correction") is a property OF the motion correction — motion estimated
per-slice not per-volume, or motion+STC solved as one integrated operation — NOT whether STC ran at all
(that is the separate `slice_time_correction` row). A sentence listing STC and motion correction as
sequential steps addresses neither clause → `not_reported` (cole, gordon, chen); narrow exception, a stated
ABSENCE of STC forecloses integration → `reported` (agtzidis "(without slice timing correction)", ciric "We
did not apply slice timing correction"), consistent with the existing stated-negative-is-reported rule.
Expectation note: slice-to-volume registration is rare (fetal/infant); the scoping survey found zero corpus
instances, so the bullet should be near-empty — a high `reported` rate signals the bullet is being misread,
a finding about the standard, not a labelling failure. Bumped v1.1 → v1.2 (title, changelog, §5 header);
committed the protocol only (pathspec-scoped) as 4fa807f and pushed (cf0373b..4fa807f). Standing checks
first: ET clock (weekday but 20:xx, past the 17:00 commit block), HEAD, CALL count 1–8.

Excel had the labelling instrument open at first, so held the workbook sync rather than clobber the live
session, and gave the STEP 4 relabel report for the author's hand-edits (bullet 7 → `not_reported` for
chen/cole/gordon and liu_2005 — the last `reported` with no verbatim, unsupported under §6 regardless;
stays `reported` for agtzidis/ciric as stated negatives; `co-adjudicated` owed for agtzidis_2020 +
braun_2015). Once Excel closed, synced the Glossary tab to v1.2 (CALL 8 + near-empty note; legend → CALLs
1–8) under a gate proving only the instructional legend cell A22 changed and every label data cell +
dropdowns + freeze were byte-identical. Then, at the author's explicit direction and with the author
supplying every adjudication, transcribed the derosa_2025 row: method_state named_tool → described_only
(CALL 4 — ICA-AROMA is ICA denoising, no realignment tool named; performance asserted, so described_only
over absent); bullets 2–6 → `not_reported`; the two orphaned verbatims (F7 FLIRT/BBR coregistration, L7
"12 DOF" MNI transform) MOVED byte-identical into Notes with their exclusion rationale (evidence for a
second rater, not cleared); flagged `co-adjudicated` (§7 — assistant supplied the CALL 4 conflict and the
bullet-by-bullet corrections, author ratified); label marked PROVISIONAL pending Supplemental Materials
(§2.4.4 defers the FC-stream preprocessing). Also noted in Notes: realignment demonstrably occurred (§2.4.3
six motion regressors, §2.4.9 mean FD) though the step is never stated — the CALL 3 boundary in reverse.
Committed labels + Glossary together as c016858 and pushed; the gate confirmed no unintended cell moved.

Open for the author: bullet 7 → `not_reported` still to apply for chen/cole/gordon/liu_2005;
`co-adjudicated` Notes still owed for agtzidis_2020 + braun_2015; chen_2015 per-row CALL 7 scope; the
remaining SPM-family and other rows unlabelled. Flagged a protocol gap surfaced by derosa (three analysis
streams — univariate FSL+AROMA, RSA SPM12, FC CONN+SPM): which stream does the motion row record when a
paper runs several? Not worth a CALL for one paper, but a trigger if a second multi-stream paper appears in
the remaining ~ten (recorded here; a labelling-time home in the protocol still open).

Commits: 4fa807f (protocol v1.2 — CALL 8, 20:22) · c016858 (derosa labels + Glossary v1.2, 20:50). Both pushed.


## 2026-08-12

Hours: 18:23 - 19:29 ET

Two author-ratified label-correction batches on `motion_correction_labels_v1.xlsx` plus a protocol
amendment, ending in an unresolved staging slip. Author adjudicated every label change; I executed the
specified diffs and did not adjudicate.

**51-cell correction set.** Four C-PAC/CCS wrapper papers (chen, oconnor, vanderwal, weber) → method
`deferred` with all six bullets `deferred` (CALL 1 pipeline-wrapper + CALL 7 bullet-level default; this
also resolved chen's long-open per-row scope); chen value → CCS. poldrack → `deferred`, bullets `deferred`
except fieldmap + combined-transforms `reported` with verbatims (CALL 7 overrides — applywarp *resamples*,
does not estimate motion; method deferred to ref 45, the WashU pipeline). viduarre bullets → `deferred`,
value blanked (wholesale deferral like braun, deferral target Smith/Glasser recorded in Notes) — the
on-disk value was already "Smith/Glasser", not the spec's "HCP", so blanked per the wholesale-deferral
intent and flagged. binder b5 verbatim extended to "…between images"; power b2 + b6 `reported` (rigid-body
stated-negative + combined interpolation); mueller b3 `reported` (SPM Realign & Unwarp). Applied
idempotently — the author had pre-applied several method_state changes during her own labelling, so the
spec's "from" states were stale-at-target (flagged). Caught and fixed an openpyxl `cell(value=None)`
no-op that had silently skipped viduarre's value clear (49/50 → re-ran from the pristine STEP-0 backup for
51/51). Gate confirmed only the specified cells moved; staged.

**Protocol v1.3 — narrowed CALL 8's stated-negative carve-out.** A stated negative counts as `reported`
only when it concerns *the bullet's own subject*; "we did not apply STC" is about a different step, so
agtzidis and ciric bullet 7 are `not_reported`, not `reported`. Contrast preserved (power's "rigid body
realignment" IS about the motion transform → bullet 2 `reported`) to keep the rule non-arbitrary; secondary
ground that both cells lack a verbatim (§6). Superseded carve-out text retained under CALL 8 with a
pointer, per amendment discipline. Result: bullet 7 is 0/19 across the corpus — the near-empty outcome
CALL 8 anticipated. v1.2 → v1.3.

**Two more label fixes under the new rule.** ciric b2 `reported` → `not_reported` (its verbatim was
func→struct BBR coregistration, a different D.3 row per CALL 2 — moved to Notes, same class as the poldrack
b2 fix); agtzidis reference-scan verbatim "mean" → the full sentence. Glossary synced to v1.3 with the
Labels sheet byte-identical (fingerprint c001ce → 93880b for the two label edits, then unchanged across the
Glossary write — proven by an in-script before/after diff).

**Staging slip, and its Option-A fix.** Intended a protocol-only commit but ran `git commit -m` without a
pathspec while the workbook was already staged at its 51-cell version, so the first attempt (70e47af,
since removed) mixed protocol v1.3 AND workbook@51-cell — the two things the two-commit structure was meant
to keep apart. Fixed the next sitting (2026-08-13), author-approved Option A: `git reset --soft 433b780`,
then re-committed by pathspec — protocol only (**82df9fc**), then the workbook carrying everything
(**1cfb8e8**: the 51-cell set + the v1.3 label edits + the two owed co-adjudicated flags) — and
force-with-lease pushed over the mixed commit (`70e47af...1cfb8e8 forced update`). The count was also
resolved: the labels message had claimed 12 co-adjudicated but the sheet held 11; agtzidis and braun —
owed across three turns under §7 and never landed — were added (agtzidis, where realignment was
reclassified from `absent` to motion correction in consultation; braun's wholesale deferral that became
CALL 6), taking the sheet-verified count to **13**, the figure used in the commit message. The slip is
recorded here, not tidied away.

Commits: 82df9fc (protocol v1.3 — narrow CALL 8) · 1cfb8e8 (motion_correction labels v1 — 19 papers, 13
co-adjudicated). Re-committed cleanly by pathspec after the 70e47af staging slip; force-with-lease pushed
2026-08-13. This DEVLOG entry committed separately, last.

## 2026-08-13

Hours: 20:05 - 20:49 ET

**v1.4 amendment applied (CALL 9) — six edits, verbatim, three paths.** Protocol
`ground-truth-protocol-motion_correction.md` v1.3 → v1.4: title, changelog, §5 header, and the CALL 9
body — the labelled unit is a preprocessing prefix, not an analysis (stream individuation by the paper's
own description with the labeller forbidden from creating one; the convergent / singly_attested /
divergent arms; divergence assessed on the bullet's ANSWER not the text; a deferring stream attests per
CALL 6; a pointer to the paper's own supplement is not a deferral but an UNREAD stream with no arm
assigned; `multi_target_unscoreable` as a scoring class distinct from `unreachable` — arity mismatch, not
vocabulary). tang_2025 ratified convergent on what tang wrote (both streams name SPM12 as the tool
performing the method; the CVR/FC value+quote mismatch reconciled); derosa_2025 ratified two-stream — RSA
is not individuated as a preprocessing prefix, since §2.4.3's DeRosa 2024 citation substitutes for the RSA
*method* and §2's Kim 2020 for *acquisition*, neither for preprocessing — FC stream unread, row
PROVISIONAL, three outcomes pre-registered before the supplement is read. K=0 divergent papers. New
tool-reference finding `docs/findings/dpabi-dparsf-spm-realign-equivalence.md` (byte-identical to the
drafted source): DPARSF's `Realign.mat` preset equals SPM12-master's realign defaults on all eleven
parameters, filed as a `version_default` KB candidate with both scope caveats in the doc — spm12 master
not a release tag, and the file read was `DPARSF/DPARSFA_run.m` not DPABI generally — and explicitly NOT
the basis for tang's label. Glossary CALL 9 row inserted at 29 (Recording convention → 30, Named vs
unnamed → 31). §7's co-adjudication list corrected from the 2 named papers (agtzidis, braun) to the 13
flagged in the instrument, derived live from Labels column Q at apply-time rather than transcribed from
the amendment; the derived set matched exactly — the check passed rather than tripped. Verification: the
five protocol hunks map 1:1 to the five text edits (3 deletions — old title, old §5 header, old §7
sentence — and 114 insertions; the stat bar's 117 is total changed lines), Labels sheet 0 cell diffs,
DVs and freeze J7 unchanged.

**C20 near-miss — a spec defect I authored, caught pre-commit by the transparency note and by no gate
item.** EDIT 6 told the applying agent to "replace `v1.3` with `v1.4`" in Glossary C20. I wrote that rule
against a 180-char-truncated read of the cell and therefore never saw that C20's only `v1.3` is a
historical fact about CALL 8 ("…narrowed v1.3 2026-08-12"), not a document version stamp — unlike B20,
C20 never carried a stamp of its own, so the rule presupposed one that does not exist. Applied verbatim
as specified, it produced "narrowed v1.4 2026-08-12": a false provenance claim, CALL 8 narrowed at a v1.4
date that did not yet exist, sitting in the labelling instrument's own legend. It surfaced because the
applying agent reported where the verbatim rule landed rather than only that it had applied; the defect
was identified from that flag in the design session and the author ratified the fix — revert the
substring, append "; CALL 9 added v1.4 2026-08-13" before the paren, mirroring B20. **The defect never
reached a commit** — a near-miss, not a retraction. Root cause is the recurring one: a claim asserted
from a partial view of the artifact rather than the artifact (here the claim was a rule, and the partial
view was my own truncated cell read). Note what did NOT catch it — Labels byte-identical, DVs, freeze,
CALL count 1–9, all three v1.4 strings, derived §7 list: every gate item green against a substitution
that was correctly applied and semantically wrong. The control that worked was
mechanical-rule-plus-report-where-it-landed, which is cheaper than a gate and catches a class gates
cannot.

**One unspecified action, named rather than passed silently.** The inserted CALL 9 Glossary row (B29/C29)
was given row 28's (CALL 8) cell style so it renders like its siblings. Benign and correct, but not in
EDIT 6 — logged because it is an unlogged change to a versioned artifact.

Commits: 7643d8a (protocol v1.4 — CALL 9) · 324d8fd (tool-reference finding: DPARSF realign ≡ SPM12
defaults) · 0475605 (Glossary v1.4 sync — CALL 9 row + header, C20 corrected before commit). Step 1 of
the motion arc (the multi-stream gap) closes here. This DEVLOG entry committed separately, last.

## 2026-08-17

Hours: 17:43 - 22:15 ET

**Protocol v1.5 applied — CALL 1 clarification + CALL 10.** Six edits, three paths, no label changes.
`ground-truth-protocol-motion_correction.md` v1.4 → v1.5. **(a) CALL 1 — the binding test.** The v1.1
package-vs-wrapper refinement excluded derosa ("the package-vs-wrapper rule does not decide its `method`")
without stating what governs it instead, so the reasoning lived in the instrument's Notes and not in the
protocol — the one place a second rater looks. The governing question is neither package-vs-wrapper nor
named-vs-unnamed but **binding**: does the paper attribute a named tool to THIS step, or only to the
enclosing procedure set? Bound → populates (agtzidis: "performed with SPM12 … The process comprised
realigning …", a one-to-one SPM12→Realign binding). Not bound → a package named as governing a procedure
set populates nothing, even named with a version. Bound but disqualified by another call → `described_only`
with a blank value. derosa carries it as the worked case: "using the FSL suite (version 5.0.10) …,
including motion correction via ICA-AROMA (version 0.3 beta)" — FSL bound to the procedure set, ICA-AROMA
the only tool bound to this step and routed elsewhere by CALL 4, nothing bound survives. The asymmetry
(versioned FSL yields blank, SPM12 yields SPM12) is binding, not specificity, and is stated as intended so
a rater does not read it as a labelling error. Written as a **positive test rather than a second
exclusion**, on the `temporal-firewall-fix` evidence that an exclusion-plus-near-miss stanza was overridden
by the model where a restructured ordered decision was not. **(b) CALL 10 — subject → role.** Ordered and
mandatory: subject before role, role before tool; a tool name is never the entry point. Axis 1 SUBJECT
restates CALL 2 as a gate. Axis 2 ROLE extends CALL 3 with **two** arms it does not contain — `APPLY`
(poldrack's `applywarp`, neither estimator nor nuisance consumer, in the same sentence as "head motion
correction") and `HOST` (MATLAB, Python) — alongside `ESTIMATE` (the only role that populates, and only
when bound per CALL 1) and `CONSUME`. Emission covers all five §3 states: `stated_not_performed` exits
before the decision rather than failing Axis 1's gate, since Axis 1 presupposes performance and a stated
negative names the operation and negates it. Seven worked cases with the wrong answer shown (poldrack,
ciric, cole, agtzidis, gordon, liu_2013, chen), the fitting-set limitation stated, and one clause noting
that the boundary between "an uncovered role" and "a role covered by another call" is itself a judgement —
derosa's ICA-AROMA is arguably an instance of the first hypothetical and is resolved by CALL 4, so the next
amendment will arrive here and should record which way it decided rather than adding an arm by default.
Glossary: C21 appended (756 chars), row 30 inserted with CALL 10 (1230 chars), `Recording convention` → 31,
`Named vs unnamed` → 32. Labels sheet 0 cell diffs, DVs and freeze `J7` unchanged. Workbook built on blob
`19497` — the corrected v1.4 C20 blob, not the pre-fix `19501` — verified from the blob, not from the
report.

**Gate item 6 near-miss — the gate carried the defect it was written to catch.** I wrote item 6 as
"B20, C20 and C21 each still contain `v1.1, v1.2, v1.3, v1.4` plus the new `v1.5`" — a **hardcoded literal
token list**. It holds for B20 and C20 and is false for C21, which contains only `v1.1`, because CALL 1 was
amended once and untouched at v1.2/v1.3/v1.4. Satisfying the assertion literally would have required
inventing version tokens for amendments CALL 1 never received: **fabricated provenance, inside the gate
guarding against fabricated provenance.** Replaced with a derived per-cell invariant — capture each cell's
`v1.\d` set before editing, assert post = pre ∪ {v1.5}, compare against no literal. Applied and verified:
B20 and C20 {v1.1–v1.4}→+v1.5, C21 {v1.1}→{v1.1, v1.5}. Root cause is an assertion written as a literal
where it should have been derived from the artifact — the same shape as the retracted "0/N report a
version" claim, which was a hardcoded constant in code; this was a hardcoded constant in a gate spec.
Third instance of that shape in this project.

**Three for three: both defects were caught by the applying agent reporting a mismatch, neither by a gate.**
On 2026-08-13 the C20 substitution rule was applied verbatim and the agent flagged **where the rule
landed**, and the false "narrowed v1.4 2026-08-12" stamp was caught from that flag. Today the agent
**stopped before applying** and reported the C21 mismatch rather than adapting to it — the better of the
two responses, since detection preceded the write. In both cases every gate item was green or would have
been: Labels byte-identical, DVs, freeze, CALL count, version strings, derived §7 list. The gates verify
that specified edits landed; they cannot verify that the specification was right. What has actually caught
both defects is **apply-verbatim-and-report-where-it-landed, plus stop-on-mismatch-rather-than-adapt** —
cheaper than a gate and catching a class gates structurally cannot. Worth treating as the primary control
rather than a courtesy. Three for three as of this entry — the third instance was a row index in this
entry's own open-item note, inferred from a list position rather than read from the sheet, and caught by
the same control it describes.

**Contamination arithmetic computed from the sheet, and it decides the framing.** CALL 10's axes were
derived with seven papers' committed labels in view, so any stanza built on it is prompt-fitted on them.
Against the 13 flagged `co-adjudicated`, the sets overlap on four (agtzidis_2020, chen_2015, ciric_2017,
poldrack_2015): contaminated union **16 of 19**, leaving **3** clean on both axes — liu_2005, tang_2025,
wheaton_2004 — and effectively **2**, since tang_2025's arm and value/quote reconciliation were adjudicated
in the session that produced the call. Two papers is not a figure. **No stratification of this corpus
yields an uncontaminated accuracy estimate**, so the `method` figure is **diagnostic, not evaluative**: it
establishes which error classes exist and roughly where, and does not measure extractor quality. Recorded
inside the protocol rather than deferred to the write-up. Consistent with how both prior arcs actually paid
off — base_pipeline's decomposition mattered more than 82.4%, target_space's more than 11/17.

**Pre-registration committed before the run (`ccf8a35`).** `described_only` reachability is the step-2
gate: four papers hold that state (derosa, liu_2013, power_2014, binder_1999) and the extractor must emit
`verbatim` with `resolved=None` for an unnamed operation rather than collapsing to `MISSING_FROM_PAPER`,
which would make four papers structurally unscoreable in the way binder's `native_volume` was — and would
surface **after** the state-map committed, the worst time. Probe: `motion_correction.method` only, six
papers with agtzidis as positive control and poldrack as APPLY control, **K=10** per `variance.md` and the
temporal finding's fixed→fixed 4/10 → 0/10, recording `verbatim`/`resolved`/`resolution`/span per draw.
derosa's readings pre-declared **four** ways, not three — `FSL` (binding violation), `ICA-AROMA` (CALL 4),
**six-motion-regressors §2.4.3 or mean-FD §2.4.9 (CONSUME leak, CALL 10 Axis 2)**, or the target. The
fourth is live precisely because the label's Notes record that realignment demonstrably occurred and only
its downstream use is stated, so motion-parameter text is the only tool-adjacent text available to the
model. Inferential asymmetry stated: one `verbatim=None` draw demonstrates unreachability, forty clean
draws are evidence for reachability and not proof. **The probe cannot validate CALL 10** — readings 1–3 are
extraction errors to record, not evidence against the call. All six probe papers are already inside the
contaminated union, so iterating stanza wording on probe results adds no new contamination; that licence
explicitly does not extend to liu_2005, tang_2025 or wheaton_2004, the only cells a held-out reading could
ever touch. Also pre-registered: a `span_role` column {estimate, apply, consume, host, out_of_scope}, with
a cell correct only when state, value **and** span_role match. ciric justifies it — MCFLIRT named three
times, once ESTIMATE and twice CONSUME, so a value-only scorer marks it correct while the extractor picked
the wrong mention. Both prior maps were value-only (`target_space_scoring_map.csv`: `resolved, resolution,
label_state, rationale`). The map's rationale must state that this makes the motion figure **stricter than
either prior field's and not comparable to 82.4% or 11/17** — a lower number is a harder rule before it is
a worse extractor.

**Open, found while computing the contamination arithmetic: the Labels sheet has a 20th populated column-A
row.** Row 21 is empty; row 22 is the green instructional footer ("GREEN = fill these in. Label from the
FULL paper …"), outside the DV ranges (`B2:B20`) but inside the used range (`max_row 22`). Any scorer
keying on "non-empty column A" reads **N=20** and scores a sentence fragment as a paper. Not fixed. The
scorer must iterate the 19 known paper_ids or stop at row 20, and hard-fail if the count is not 19.

**Step 1 of the motion arc closes here** — the multi-stream gap (CALL 9), the realignment-vs-nuisance
boundary made operational (CALL 10), and derosa's binding resolution, all pre-registered before any
extraction exists. Order from here: probe → interpret against the four pre-declared readings → `span_role`
into the map design → state-map pre-registered → stanza written against the committed protocol → K-draw
variance → and only then a number, decomposition first. The attestation table (bullets 2–7 across 19
papers, ~10 of 114 cells reported, bullet 7 at 0/19) depends on none of this and remains the Goal-2
deliverable.

Commits: b567e99 (protocol v1.5 — CALL 1 binding clarification + CALL 10) · ccf8a35 (pre-registration —
reachability probe + span_role) · ade9608 (Glossary v1.5 sync — CALL 1 clarification appended, CALL 10 row
inserted, per-cell version-token invariant held). This DEVLOG entry committed separately, last.

## 2026-08-18

Hours: 21:27 - 22:14 ET

**Attestation finding committed (`227e690`) — the Goal-2 deliverable, and it needs no extractor.**
`docs/findings/motion-attestation-table.md`: COBIDAS D.3 bullets 2–7 across the 19 papers, read from the
Labels sheet at v1.5 (`ade9608`). **9 of 114 cells `reported`, 64 `not_reported`, 41 `deferred`**; bullet 7
(`slice_to_volume`) is **0 of 19**; `not_applicable` never assigned; every one of the 9 `reported` cells
carries a verbatim quote, zero exceptions. Reporting is concentrated, not thin-but-even — the 9 cells fall
in 7 papers, 12 papers report nothing across 2–7, and no paper exceeds 2 of 6. The author's unexpected
result is **#4: deferral is wholesale.** Of the 7 papers whose *method* is `deferred`, 6 defer all six of
bullets 2–7 (braun, chen, oconnor, vanderwal, viduarre, weber) — 36 of the 41 deferred cells; exactly one
paper mixes (poldrack, 4 deferred / 2 reported), and the last deferred cell is cole's single one. That
gives CALL 7 (per-row deferral) an empirical justification it lacked: **it changes the answer for one paper
in nineteen** — poldrack's 2 reported cells, which a blanket rule would have swallowed, i.e. a fifth of the
headline number. CALL 6 (blanket deferral covers every bullet) is the common case the same data vindicates
in the other direction (the 36 cells). Labels are human-ratified, not extractor output, so this clears the
standing bar that unscored extractor output is never a literature finding; it stands whether or not the
method arc completes.

**Pre-commit review — three checks I ran because the author couldn't, three fixes.** (1) The doc pointed the
bullet-numbering + D.3 mapping at protocol **§2**; §2 is only the method-vs-attestation scope split — both
the seven-bullet enumeration and the "Mapping to spec fields" table are in **§1**. Repointed §2 → §1 (the
author also folded in a note that the doc's field names are the workbook column stems, cross-referenced by
bullet number). (2) Caveat 1 was **flattening §7**: it said the attestation table "does not escape" the
co-adjudication caveat, dropping §7's own finding that the table is "far less exposed" than the method
figure because attestation is a presence/absence read with little adjudication room. Restored the asymmetry.
(3) The no-CI decision was justified on its own terms but silently departed from base_pipeline's Wilson
[59, 94]; I proposed naming the departure, the author **sharpened it past my version** — the two figures are
different kinds of quantity: base_pipeline's 82.4% is an accuracy *rate* over repeatable trials, where an
interval describes extractor-behaviour uncertainty; this 9/114 is a **census**, a complete count with
nothing sampled and therefore no sampling error to describe. The departure is principled, and
base_pipeline's interval is not impugned by it.

**The gating check the author named: the two §7 quotes must match the source.** Caveat 1 now quotes §7 —
"far less exposed" and "largely independent of this limitation." Verified both against §7 at HEAD before the
commit: verbatim match. This is the quote-drift defect class the project keeps catching; here it was
pre-verified rather than caught after the fact, so it is not a fourth instance. (My first automated pass
flagged the second quote as a mismatch — a line-wrap in the matcher, not the text; re-checked wrap-tolerant,
clean.)

**Docs-only, one path, pushed.** No other file moved — the finding carries its own reasoning, so no protocol
or workbook change rode along.

**Open, parked to rule fresh:** `value_kind` on `FieldExtractionResult` — whether `described_only` gets a
discriminator so the state-map keys on it mechanically, versus the scorer re-applying CALL 1's binding test
to a free string. The author's read is the discriminator; left unruled deliberately, since the reachability
probe's pass condition, derosa's four pre-declared readings, and the state-map all wait on it.

Commits: 227e690 (finding — COBIDAS D.3 attestation, 9/114 reported, bullet 7 at 0/19, deferral wholesale in
6 of 7 deferring papers). This DEVLOG entry committed separately, last.

## 2026-08-19

Hours: 17:43 - 22:15 ET

*(Entry written retroactively on 2026-08-26 from the commits and the design session; the hours are the
work, not the writing.)*

**`value_kind` ruled: option (b) — the discrimination lives in the scoring map, not the LLM schema.** The
blocker was that `FieldExtractionResult`'s three statuses cannot separate two label states: `extracted`
requires both `value` and `verbatim_quote`, `missing` forbids both, so `described_only` and `named_tool`
are the *same* status, differing only in whether `value` holds an operation phrase or a tool name. Options
considered and declined: **(a)** a fourth status — blocked, `provenance.py` is FROZEN with three arms;
**(c)** a model-emitted `value_kind` — viable and additive, declined for now rather than change the LLM
output contract before the stanza exists; **(d)** keying on `SpecifiedTerm.resolved` — ruled out by that
type's own docstring, which records that `unrecognized` does not decide the grade (gordon "EPI template"
and power "atlas space" are both `unrecognized` and grade differently), and because a real tool missing
from the resolver vocabulary would resolve to `None` and read as `described_only`, the false-missing class
`SpecifiedTerm` exists to prevent. (b) has working precedent: `target_space_scoring_map.csv` already
discriminates two label states from one resolver verdict via a gesture heuristic on `verbatim`.

**Prereg amendment 1 (44f285f), append-only, v1 byte-identical (v1 was 38 lines; the file is now 162).**
Supplies the pass condition v1 left underdetermined. Six-row state map; `undecided` as a third heuristic
outcome that **halts** rather than defaulting, because defaulting toward either side silently biases and
destroys the only signal that would justify revisiting (c) — the `undecided` count *is* the measure of whether
(b) was adequate. A `value` matching both vocabularies (e.g. "motion correction via ICA-AROMA") halts rather
than resolving by precedence. `deferred` + `target_kind="supplement"` maps to **`unread`**, not `deferred`,
per CALL 9 — the extractor predates that call and its behaviour is correct (`extractor.py:602`, `:726` narrow
"supplement" → "paper" for the frozen `Deferral` while retaining the original in `DeferralRecord`); only the
label mapping diverged, so under (b) this is a map rule and not a code change. Correctness now requires
**state + value + `span_role == estimate`**, which makes the motion figure stricter than either prior field's
and not comparable to 82.4% or 11/17. `stated_not_performed` is recorded as **unreachable but unexercised** (0
of 19) — a known vocabulary gap, invalidating the map for that cell if a future corpus hits it. binder_1999 is
pre-declared as an expected `undecided`: its quote describes an algorithm in prose ("an iterative procedure
that minimizes variance in voxel intensity differences") and no closed vocabulary recognises that. The
heuristic vocabulary is enumerated before the run and may not be extended after seeing output; it was seeded
from the four `described_only` papers, all already inside the contaminated union, so it adds no new
contamination. derosa's four v1 readings are now evaluable: readings 1 and 2 both land `named_tool` and are
separated only by `value`; readings 3 and 4 both land `described_only` and are separated only by `span_role` —
neither distinction existed under v1.

**Validator guidance narrowed (37b21dd).** `status="extracted"`'s error text told the model to use
`missing` "if the field is stated but the exact sentence is unclear" — which invites bailing on
*uncertainty about field membership* rather than on *absence of a quotable sentence*. Now states that
`missing` applies only when no quotable sentence exists. One string literal; three statuses, all field
definitions and every other validator branch unchanged; ruff, mypy and the test suite pass. Lands before
the probe so the probe tests the corrected wording.

**Withdrawn: the `target_kind` round-trip "defect".** I reported that `FieldExtractionResult.target_kind`'s
`"supplement"` member could not map into the frozen `provenance.Deferral`. It maps fine, deliberately, at
two commented sites in `extractor.py`. I asserted it from reading `extraction_result.py` alone — **fourth
instance of assert-from-a-partial-view**, this time while instructing the author to verify. The second
reported defect (the validator message) survived but was substantially downgraded, from "inverted" to a
wording sharpening, once the `spans: min_length=1` grounding requirement made clear the forced choice is
real.

**Process cost, recorded as a cost.** Five flag-then-resolve cycles this arc — the C20 substitution rule,
the hardcoded gate-item-6 token list, the row-21/22 index, the withdrawn `target_kind` defect, the
downgraded validator message — four of them originating with me. Three were genuine and improved the
artifact; two were false alarms that cost design rounds. The honest metric is that **zero defects reached a
commit**, so the control works, but its false-positive rate is real and is paid in rounds rather than in
corrupted history. Three of the five came from reading one file and asserting about a system. Corrective,
adopted going forward: **no defect is reported until its handling site has been searched** — a single grep
of `extractor.py` would have killed the `target_kind` claim before it was written, at a cost of thirty
seconds against the round it actually took.

Commits: 44f285f (prereg amendment 1 — state map under ruling (b)) · 37b21dd (extraction_result — validator
guidance narrowed to quotability). Both committed 2026-08-19 and logged here on 2026-08-26; the DEVLOG
entry for that session was drafted but not committed at the time, which is itself the gap this entry
closes.

## 2026-08-26

Hours: 20:10 - 21:45 ET

**Two read-only assessments, and the largest scoping decision of the project: Track A (the COBIDAS
completeness checker) is the November deliverable; Track B (the motion extraction arc) continues off the
critical path.** No code was written today. The decision rests on what the assessments found rather than
on planning.

**Assessment 1 — the output generator is not immature; it is unwired.** `render.to_cobidas_coverage`
(render.py:607) already emits "COBIDAS asks N; the paper reports A, defers B, is silent on C", partitioned
mandatory/optional and assessable/not-assessable, over a real 16-row D.3 registry with `assess_coverage`
(cobidas.py:142). `_ADDRESSING_STATUSES = {EXTRACTED, DEFERRED_TO_CITATION}` only (cobidas.py:120), so an
inferred default never inflates compliance. All four provenance states render distinguishably
(render.py:147-157, 310-323, 490-505), pinned by tests/test_render.py:502-510, and MISSING_FROM_PAPER
renders at better than four-state resolution via the reason partition (render.py:411-435) separating "not
reported in source" from "not assessed by current extractor". **The critical safety property was already
solved deliberately:** `to_cobidas_coverage` takes its denominator from the static registry
(cobidas.py:154), not from `_assemble`'s step list, so a step with no extractor renders as "no fields
assessed by current extractor" and never as absent — pinned by tests/test_cobidas.py:115, with the intent
stated at cobidas.py:16-18. What does not exist is any caller: render.py's only importers are `tests/`;
batch.py never imports it; there is no `[project.scripts]` in either pyproject.toml; demo.py is text-in by
construction. Producing a report today requires hand-loading batch JSON in a REPL.

**Consequence, and the reason this reverses an earlier assumption: extraction coverage does not gate the
deliverable.** 15 of 19 spec steps have no extractor, and that is fine — "not assessed by current
extractor" is a true and useful statement to a reader, and each field Track B later extracts upgrades one
D.3 row from not-assessed to assessed. The extraction backlog is incremental value, not a prerequisite. An
earlier estimate that the tool was gated on the extraction backlog was wrong and is withdrawn.

**Assessment 2 — the volumetric distribution exists; the surface distribution does not exist at any
stage.** Volumetric, committed at docs/ground-truth-protocol-target_space.md:422 and DEVLOG.md:479-480,
503-504: `family_specified 10 / deferred 3 / native_volume 2 / study_specific 2 / canonical 1 / absent 1 =
19`, with a clean 19-row per-paper basis at ground_truth/target_space_labels_v1.csv and per-paper
adjudications at the protocol's Known-adjudications section (:406-423). It exists **only as inline prose**;
no table, CSV, or figure carries it and no committed code tallies it — score_target_space.py's sole Counter
(:159) is over error classes. The surface axis has nothing: no labelling instrument (the xlsx has no
surface sheet or column), no scoring-map rows, no labels, no counts. The protocol ratifies a
**two-distribution** deliverable (:269-276) and only one axis is built. Building the surface axis is a
labelling effort on the scale of the motion arc.

**The poster is reframed around the retraction, because the submitted abstract's headline IS the retracted
claim.** The abstract states "13 of 20 papers (65%) stated a normalization space that could not be resolved
to a canonical specification." docs/ground-truth-protocol-target_space.md:63-68 already records that this
was a single-draw, unscored extractor count conflating three reporting behaviours, and states the arc's
purpose as producing "the number presented in November" — so the correction was foreseen and its
replacement is built. **The correction is a stronger contribution than the original claim**, and squarely
on-theme for the accepted session (K.04.a, Ethical and policy issues; keywords Reproducibility,
Neuroimaging, Open science): an automated compliance auditor produced a number, the number was wrong, and
the reason it was wrong is that it collapsed distinct reporting behaviours into one bucket. Notably **two of
the 19 are `native_volume`** — papers that performed no normalization at all, a complete and correct methods
statement that the original number counted as a compliance failure — and three more were deferrals, where
the information exists in a citation. Only `absent` (1) is a reporting absence. The four-state provenance
model stops being an implementation detail and becomes the thesis, demonstrated on our own headline claim.
The abstract's title ("Bridging the gap between neuroimaging reporting guidelines and machine-readable
methods") promises an instrument connecting a standard to a representation, not an accuracy figure, so the
checker is the more faithful reading of what was submitted.

**Scope decisions.** (i) **Volumetric axis only** on the poster, stating that the surface axis is
labelled-pending rather than presenting one distribution as the whole finding; the joint statement
(:271-275) depends on the surface axis and defers with it. (ii) **No accuracy rate as a poster claim** —
not because it is contaminated (target_space's contamination is light: two non-blind worked examples,
ground_truth/target_space_README.md:108-109, giving blind 11/17 [41,83]), but because it answers a different
question than the poster asks. The poster's claim is about the literature's reporting completeness; an
extractor-accuracy rate is a claim about the tool. More pointedly, a poster arguing that a distribution over
reporting behaviours is the right output undercuts itself by leading with a rate. The rate's instability is
the useful part and belongs in the nondeterminism panel instead: v040_frozen gives 11/17, the 0.5.0
re-extraction 10/17, moved entirely by braun on model non-stationarity. (iii) **Pre-generated reports, not
a live demonstration** — a live run needs venue network, credentials, per-run cost, 30-90s latency, and
robustness to arbitrary PDFs (scanned, no text layer,
methods-finder misses), which is a separate and larger problem given the pypdf mangling already documented
in docs/findings/pdf-glue-false-missing.md. (iv) **Generate one paper's report twice, ahead of time, and
show both if they differ** — same input, two runs, two outputs is the documented temp-0 nondeterminism, and
it makes the case for reporting a distribution rather than a rate better than a sentence does. braun is the
candidate, being the case that flipped the accuracy rate between vintages. If the two runs come back
identical that is also worth knowing, as free evidence about attestation stability. (v) **No rendering or
figures until all computation is committed** — compute first, render once.

**Three traps recorded so they do not bite in October.** (1) The published volumetric distribution comes
from `target_space_labels_v1.csv` (19 rows), **never** from `target_space_labels_v1.xlsx`, whose 21 rows
include two `(EXAMPLE)` duplicates of oconnor and mueller that inflate `canonical` to 2 and
`study_specific` to 3; stripped at derive_target_space_csv.py:56-58. (2) **The "~7" does not exist.** Four
numbers attach to "MNI family" across the record — 7, 9, 10, 12 — counted at different stages (pre-label
audit, full-text enumeration, extractor grade, final label). Only the final label count of **10** has an
exact per-paper list (protocol :413-414). Cite 10; never cite 7. (3) **The accuracy figure has two
vintages**: v040_frozen gives blind 11/17, the 0.5.0 re-extraction gives 10/17, moved entirely by braun on
model non-stationarity (docs/findings/target_space-0.5.0-reextraction-prereg.md:141-145). Any quoted rate
must name its prediction vintage on its face.

**Track A scope committed** as docs/TRACK_A_SCOPE.md. Must-do, in order: **A2** make the
coverage-section guard structural — the property is currently held by one line (render.py:602), while
to_text (:350) and to_bullets (:379) iterate present steps only, and A1 creates the first non-test caller;
**A1** wire render into batch.py, which already holds a live Preprocessing (:213) and already writes
per-paper files (:279); **A3** fix the Software header/body disagreement (render.py:638-642 gates the
suffix on `mand_not_reported` while :667 gates the body on `software.addressed`, so they contradict each
other when base_pipeline is missing — verified divergent at HEAD, and which reading is correct is an
author's semantic call, not a fix); **A4** a PDF→report entry point. Should-do: **A5** a corpus-level
COBIDAS table, and two hardening items — a label-state tally in score_target_space.py and a file write in
that scorer, which is stdout-only (:1) so every published rate was hand-transcribed with nothing checking
the prose against a rerun. Deferred with reasons in the doc: rendering and figures, K-draw uncertainty
machinery (shared with Track B's pre-registered variance step — build once, for both), the sub-fields
dropped in rendering, the surface distribution, arbitrary-PDF robustness, the motion arc, and the three
stale-token defects in the instrument.

**Three of my own claims withdrawn this session.** I had carried `citation_resolver.py` as unbuilt; it exists
(9,463 bytes) and is wired into the extract path at batch.py:264, 276 and extractor.py:1127-1145, though it
has zero call sites in render.py. And "output generator maturity unassessed" undersold render.py at 31,663
bytes, the second-largest module in the extractor. Both were carried forward from summaries rather than
read — the same partial-view pattern the log has been accumulating, here costing a wrong strategic estimate
rather than a wrong defect report. Also: I stated the spec defines 20 preprocessing step classes.
`PreprocStep` (preprocessing.py:1233-1254) enumerates 19; the sentence was internally inconsistent, since 15
unextracted requires a denominator of 19 and I wrote 20. Caught by the applying agent, who also declined to
unilaterally edit the same sentence in the build contract — correctly, since a build scope and a log
disagreeing is worse than either being wrong alone.

**Open, unchanged.** The two 2026-08-19 commits and their DEVLOG entry precede this one. Track B: the
reachability probe is pre-registered (ccf8a35 + 44f285f) and unrun. Track A begins at A2.

Commits: e05c30d (Track A build scope). This DEVLOG entry committed separately, last.

## 2026-08-27

Hours: 20:38 - 22:00 ET

*(Entry written 2026-08-30 from the session record and the staged diff; the hours are the work.)*

*(The A2 work was staged Thursday 2026-08-27 and committed Sunday 2026-08-30; the hours are the work,
not the commit.)*

**Track A opened at A2 — the coverage-section guard — and the assessment found a second defect the item
was not scoped to fix.** The briefed risk was omission: `to_field_table` and `to_field_bullets` iterate
present steps only (render.py:350, :379), so a step with no extractor vanishes, and only render.py:602
staples the catalog section onto `to_protocol`. Real, and A2 addresses it. But `_fmt_field_text`'s MISSING
branch (render.py:317-318) returns `"not reported"` **consulting no reason at all**, while `to_protocol`
routes the same rows through `_REASON_LINE` (render.py:422-435) and says `"not assessed by current
extractor"`. On a real `_assemble` output that is **19 of 27 field rows asserting something false about the
author's manuscript** for fields the extractor never targeted, and the two surfaces contradict each other
about the same object. A coverage section fixes none of the 19. Omission and mislabelling are separate
defects; the second is filed as **D**, a sibling of A3, and deliberately not folded into A2 — a behaviour
change inside a structural guard is how one change becomes two under one review.

**Ruled: Option A, plus the surface-parametrized test; D characterises rather than declines.** Option A
(one sanctioned report surface, partials renamed to what they are) was chosen because the mistake is
*available* today for a documentable reason: render.py:13 and :327 both call `to_text` a "human report",
while the module docstring (render.py:3, "One flattener, three thin formatters") omits `to_protocol` and
`to_cobidas_coverage` entirely — a reader orienting from the top of the file learns the wrong thing.
Correcting the docs deletes the invitation. **Option B declined**: a required `coverage:` keyword costs the
same eight call sites, and `coverage=True` on a field view would wrap a coverage section around 19 false
statements — a guard that makes a wrong output look endorsed is worse than none. **Option C (a `Report`
return type) deferred, not rejected**: it is the only option with real enforcement and the natural
escalation if a second non-test caller appears after `batch.py`, but ~14 test assertions to guard one
caller before A1 exists is building ahead of need. Recorded in TRACK_A_SCOPE.md so it is not rediscovered.
For **D**, the ruling is *characterise, not decline*: route the MISSING branch through the existing
`_REASON_LINE` table. Omitting untargeted rows was considered and rejected — dropping them is silent
omission, the exact harm A2 prevents, relocated. Characterising costs nothing and buys accuracy, and it is
the same hallucination-versus-absence cut the project rests on, applied one surface down: `"not reported in
source"` versus `"not assessed by current extractor"` is `MISSING_FROM_PAPER` versus untargeted, made
visible. Having the reason table exist and not routing the partial views through it was an inconsistency,
not a design choice.

**A2 staged, with rendering proved byte-identical to HEAD rather than inferred from a green suite.**
render.py at HEAD was imported alongside the working-tree module and the same `_assemble` object rendered
through both: all six surfaces identical, including `to_report == HEAD to_protocol`. That is the direct
evidence for the no-behaviour-change constraint; a passing suite would only have been consistent with it.
`git diff --stat` on `cobidas.py` and `test_cobidas.py` is empty, so the :154 static-registry denominator
and the test_cobidas.py:115 pin — the property being protected — are untouched, and the A3 region
(render.py:638-642 / :667) appears zero times in the diff. Contents: module docstring rewritten into
REPORT / PARTIAL / structural sections; `to_report` added as the single sanctioned report surface, with
`to_protocol` retained as the implementation it delegates to (an alias-rename would have moved ~14 pinning
assertions and broken the behaviour-free constraint); `to_text` → `to_field_table` and `to_bullets` →
`to_field_bullets`, both docstrings now stating plainly that they are not completeness reports and omit D.3
rows for which the extractor produces no field rows; `REPORT_SURFACES = (to_report, to_protocol)` declared,
with the residual hole recorded in a comment — a surface not listed there is not sanctioned, and no
registry-based guard closes that. `to_protocol` was initially excluded on the grounds that `to_report`
reaches it; that was backwards, since it makes the guard depend on delegation continuing to hold, and
`to_protocol` is public, documented as a report, and holds every current caller. Listed in its own right,
so the parametrized test runs twice. Two internal comments the assessment had missed (render.py:71, :81)
were caught and updated. Three tests replace `test_to_protocol_includes_cobidas_section`, which asserted a
string in `to_protocol`'s output and would have passed while a new caller bypassed `to_protocol` entirely:
a surface-parametrized test keyed on the output and the registry rather than the call graph (header
present, `Mandatory rows: N` reconciled against the registry, assessed + not-assessed == N so a
catalog→present-steps switch fails, and "Motion correction" named); a negative counterpart asserting a
field view is *not* a report, which stops the obvious wrong move of bolting coverage onto the partials once
the rename lands; and a cross-surface consistency test marked **`xfail(strict=True)`** naming D. Strict was
the applying agent's improvement on the specification — a non-strict marker would let D's fix pass silently
and leave a stale marker behind, where strict makes the flip deliberate and fails if D is ever reverted.
One assertion the assessment correctly refused: "every mandatory aspect string appears in the report" would
fail on a well-reporting paper, because addressed rows are named in no section of `to_cobidas_coverage`
(render.py:688, :701) and only the header counts the full 14. Suite: 277 passed / 2 skipped / 1 xfailed;
ruff, ruff-format and mypy clean on both packages.

**Three diagnostics, and the finding was the opposite of the report.** I was told a `Co-Authored-By`
trailer had landed on two commits and asked how to handle it. **It never landed** —
`.local/hooks/commit-msg`, a gitignored one-line `sed`, had stripped it at commit time; the commits were
always clean. The applying agent had verified what it *sent* rather than what landed, which is a permanent
property of that hook rather than a slip: a `commit-msg` hook rewrites the message after handoff, so
anything read back from one's own input is stale by construction, and the same reasoning applies to
`pre-commit` reformatting files after staging. **The real finding is one layer up:** `~/.claude/settings.json`
had **no attribution key at all** — the setting was absent, not disabled, contrary to what I had recorded —
so for an unknown span of commits a gitignored one-line `sed` with no output on success was the *only*
thing keeping trailers out of the log. Single point of failure, invisible to anyone cloning the repo since
`.local/` is untracked. Closed at the source by adding `attribution: {commit: "", pr: ""}`; `pr` as well as
`commit`, since sole author-of-record is a convention about the record and not about one git verb. **Also
corrected: the convention is not "zero trailers in history."** `b6972ef` (2026-08-07) carries one,
predating the current setup; retained rather than rewritten, since it is pushed and DEVLOG footers cite
hashes. My argument for not rebasing had rested on the premise being unbroken — it was not, and the
conclusion survives on the better ground that rewriting published history to fix a provenance annotation
corrupts provenance records. An accurately-described exception is stronger than a premise that fails when
someone checks.

**Off-hours guard pinned; a stale interpreter had been running it.** `.local/hooks/pre-commit` and
`pre-push` both called bare `python3`, which resolved to an unrelated project's venv leaked in through
`VIRTUAL_ENV` — first on `PATH`, inherited by every subshell, and the cause of an unexplained import
failure earlier in the arc. The guard enforcing the IP-clearance commit window therefore depended on
another project's directory continuing to exist. Both hooks now call `"$ROOT/.venv/bin/python"`, verified
in three directions (passes now, still blocks at a simulated Wed 14:00 ET, override honoured).
`.venv/bin/python` **fails closed** on a fresh clone before `uv sync` — the correct failure mode for a
compliance control, which must not silently not-run; `/usr/bin/python3` was declined because it can be a
Command Line Tools stub, trading a legible failure for a confusing one.

**Process tally.** Fifth assert-from-a-partial-view instance, and the second in two days where the partial
view was the agent's own output rather than a file. The rule adopted from it, which generalises further
than the corrective it replaced: **a proposal about state should carry the verification of that state, not
defer it to whoever acts on the proposal.** That is the rule I broke in proposing a remedy for a trailer
neither of us had read back — and it applies to most recommendations in this project, since nearly all of
them rest on a state report I did not produce.

**A dating defect in the two committed entries, and a convention gap behind it.** Settled from git's
authoritative timestamps: `44f285f` and `37b21dd` are Wednesday 2026-08-19 20:35 EDT; `e05c30d` and
`41c2867` are Thursday 2026-08-27 21:02-21:03 EDT. Every date and weekday in both entries is correct, and
the sessions were 23 hours apart rather than spanning midnight. **The defect is elsewhere: both entries'
footers cite commits that did not exist during the session they document.** The 08-26 entry's
`Commits: e05c30d` names a commit made Thursday, 23 hours after that Wednesday session ended at 21:45; the
08-19 entry's footer says "logged here on 2026-08-26" while `41c2867`, the commit carrying it, is Thursday
the 27th. Neither is rewritten — they are pushed, DEVLOG footers cite hashes, and a later entry correcting
earlier ones is how this log has handled every other error. **The convention itself is the gap:** "DEVLOG
last with real hashes" silently implies same-session commits and produces this anachronism whenever a
session's work lands on a later day, which is the normal case here. **Adopted: the `Commits:` footer states
the commit date whenever it differs from the entry date.** Applied in this entry's own footer. Also noted:
`docs/TRACK_A_SCOPE.md:3` reads "Scoped 2026-08-26", which is accurate — the decision was Wednesday even
though the file landed Thursday.

**Open.** D is staged-adjacent but unrun; the `xfail(strict=True)` in the suite encodes the defect it will
fix, so nothing is lost by pushing A2 alone. Then A3 (the Software header/body disagreement, which carries
a semantic ruling on whether an unassessable Software row is a violation or an unknown), then A1. Also
open: `docs/TRACK_A_SCOPE.md:22-23` and `DEVLOG.md:1134` still name `to_text`/`to_bullets`; the DEVLOG line
is a historical record and stays, but the scope doc is a live build contract and should be updated — in a
docs pass, not under a code commit, so it stays clear which moved first. And the reason-string wording
review deferred into D: `"not assessed by current extractor"` reads as an admission where the useful
reading is *this row is unexamined, read the paper yourself*, and whether `"unclassified"` can reach a user
at all is unestablished.

Commits: d90507b (render — to_report as the only report surface; field views renamed and documented as
partial; coverage section pinned by a surface-parametrized test), committed 2026-08-30. This DEVLOG entry
committed separately, last, on 2026-09-01.

## 2026-09-07

Hours: to 19:40 ET. The start is not recorded; the earliest evidence is a `.git` mtime of
12:48.

**A1's acceptance run, and a gate that could not fail in the direction that mattered.** The
batch had never been run since `214b55c` added the per-paper report. Confirmed two ways before
spending anything: no `papers/*.md` anywhere in the tree, and no `render_error` column in any
on-disk `summary.csv` while `batch.py:65` defines one. The run
(`extractor_mvp/configs/batch_a1_acceptance_config.yaml`, 19 papers, model and paper list
identical to the v050 draws) wrote 19 `.md` and 19 `.json`, `render_error` empty on all 19 rows,
and 19 of 19 papers matched a partition derived from this run's own JSONs.

The acceptance test as I first specified it could not fail on the failure mode it existed to
catch. Both A3 criteria were `grep -c ... == 0`, so a regression suppressing the violation
section for *every* paper would have passed both, because the fix's whole content is conditional
suppression. The repair was the complement: assert the full partition, with the five
`MISSING_FROM_PAPER` papers as a negative control. All five emitted the section, and that is
what makes braun's and viduarre's absence readable as conditional rather than global. The two
greps are one signal and were reported as one: `render.py:753` and `:793` evaluate the same
predicate and fall silent together.

Defect D passed on all 19, with `not examined by the extractor` appearing 19 times per report
and `: not reported$` zero times corpus-wide. `liu_2005` came back `methods_not_found` with
`fallback_full_text`, and its report carries the slice warning, which incidentally proves
`214b55c`'s stated reason for rendering inside `_process_paper` where the `MethodsSlice` is
live.

**The verification corrective, second half.** The rule adopted on 08-27 was that a proposal
about state carries the verification of that state. It needs its other half stated: **a
verification that contradicts the belief it was testing halts the work.** Either the check is
wrong or the belief is, and both need resolving before the next action.

The instance: moving 22 batch configs, the agent ran a check for relative paths, got 22 of 22
immediately after asserting all paths were absolute, and proceeded into the move anyway. The
regex was wrong. But one config, `config_diag.yaml`, genuinely did have a relative `output_dir`,
and after the move it would have written run output into the tracked `configs/` tree. A 22-of-22
result should have been implausible on its face given the assertion it contradicted. The move
happened to be safe; that was luck, not method.

The asymmetry is the finding. Three of the agent's errors this session are instances: a title
line cited as `render.py:626` when it is 629, a pointer in `TRACK_A_SCOPE.md` to a `_tally`
item in a findings doc that does not contain one, and the 22/22 case. The first two were caught
by verification at the point of assertion and never reached a commit. The third was not caught,
because the contradicting result did not stop anything. Verification catches errors where it is
run; the rule has to say what a contradiction obliges.

**Sixth and seventh assert-from-a-partial-view instances**, both the agent's, both its own prior
output rather than a file, both caught before landing.

**Four predicate-from-consumer errors, three mine and one the agent's, against the same
function.** The split matters. Two parties independently making the same error against
`_software_coverage` is evidence about the code, not about either party.

- Mine: predicted the section partition from `render.py:793` alone, without reading
  `_software_coverage`. The predicted membership was exactly inverted, 5 present / 14 absent
  against the true 14 / 5, while the counts coincided.
- Mine: asserted the two A3 greps were independent confirmations.
- Mine: predicted `test_render.py`'s exact counts as the recoupling friction, reasoning from the
  string asserted rather than the fixture feeding it. Chen is `EXTRACTED`, routes to B3b, and
  the count cannot move.
- The agent's: reported the `INFERRED_DEFAULT` path as an A3-class defect after searching only
  its consumers. `rg 'inference=InferredDefault'` settles it in one command: nothing in the
  extraction path writes that arm, so the branch is a reader-side path with no producer.

`_software_coverage` is four branches behind a 33-line docstring, consumed at `render.py:793` by
a two-clause condition that reveals none of it. Anyone reasoning from the call site gets it
wrong. `0604877` §5 is the argued response: the full seven-branch table written down, with each
branch's source line and reachability.

The corrective generalises the 08-27 one from state to structure: **a claim about a predicate is
verified at its definition, and a defect is not reported until both its producer and its
consumer have been read.** The agent's `INFERRED_DEFAULT` report had a reader and no writer; the
superseded `test_software_addressed_iff_version_extracted`, named and explained at
`test_cobidas.py:112-116`, pinned a state `flatten()` cannot produce. Same shape, opposite ends.

**Collapsed buckets: three instances, and the third was introduced by a correct fix for the
second.** This is the finding, and it is not a repair narrative.

1. The retracted SfN abstract claim, `13/20 (65%) could not be resolved to a canonical space`,
   one bucket spanning distinct reporting behaviours. Ruled diagnostic rather than evaluative.
2. A3: the Software header and body disagreed because coverage keyed off the version row alone,
   so a citing paper was accused of an unconditional violation. `c9c2951` fixed it.
3. `addressed` spanning two questions, *did the paper say anything about software* and *did it
   give version and revision number*. `c9c2951` created this one by making the row addressed
   for a deferring paper.

Instance 3 was found this session, not shipped and detected later like the first two, and it is
**not fixed**. The ruling is ratified and recorded in `0604877`; no code implements it. A3's
diagnosis stands and only its repair is superseded, which is the honest reading: the false part
was the accusation wording, not the finding.

**Two surfaces for one fact: four instances, the same finding seen from the output side.** The
collapsed-bucket pattern is one predicate carrying two questions; this is two emitters
disagreeing about one fact. They are two faces of the same defect class.

- `addressed` versus what the Software row's mandatory content asks (`cobidas.py:13-14`).
- `n_deferred` reads 0 corpus-wide while two papers defer their base pipeline. `_tally`
  iterates `preprocessing.steps` only (`batch.py:111`), and `base_pipeline` and `steps` are
  sibling fields on `Preprocessing` (`preprocessing.py:1306-1307`), so it is structurally
  invisible to the tally, while its docstring says it buckets the targeted
  fields and `cobidas.py:161-162` says `base_pipeline` is always targeted. Classified as a code
  defect, deferred behind A5's design, which must first settle whether the fix widens `_tally`
  or narrows the docstring and has A5 read the JSONs.
- Three emitted strings carry "the extractor did not examine this row"
  (`render.py:476`, `:769`, `:784`), and a fourth wording survives only as a comment at `:782`.
- The console rollup says `19 successful, 0 failed` while `summary.csv` says 18 `success` plus
  one `methods_not_found`, because `batch.py:382` buckets the two together.

The `summary.csv` and report denominators disagree on all 19 papers. Derived from this run's
reports, which are not tracked: the CSV sums 7 targeted step fields every time, while the report
assesses 7, 8, or 9 depending on whether a version row exists. Where the totals coincide,
agtzidis and liu_2005, they coincide over different membership.

**The 0/19 version claim is retracted, and its stated mechanism no longer describes the code.**
COBIDAS §4.3 p. 10 supplies the criterion: the exact version, with `SPM12` and `FSL 5.0` named
insufficient against `SPM12 revision 6225` and `FSL 5.0.8`. `extractor.py:132-140` implements
that at the prompt. The code does not: `quote_supports_value` is whole-token containment with no
version-shape logic, so a model returning `SPM12` with a supporting quote would be recorded
`EXTRACTED`. Extraction status is a separateness predicate, not a compliance predicate, and
ground-truth labels for this field are to be assigned against §4.3 read directly.

`ground-truth-protocol.md:393-401`'s conclusion stands and its mechanism is stale in all three
clauses: `_build_version_pf` is a real extraction path, the prompt does ask for a version, and
`assess_coverage` reads a value that is no longer a constant. Three papers report separate
versions, named from the papers themselves at `ground-truth-protocol.md:397-398`. That
establishes the claim is false; it does not establish a rate, and the extractor's
`EXTRACTED` set converging on the same three is not independent confirmation.

**Two clean-clone failures the repository recorded nowhere, both now closed.** `hard_drop_audit.py`
and `retry_audit.py` are tracked and read a config that was never tracked, so both raised
`FileNotFoundError` on any fresh clone. And `import extractor_mvp` succeeds under both virtual
environments, resolving under the repository root as a namespace package with `__file__` set to
`None` and without `boto3`, so a batch run there dies at the first model call rather than at
import. The first is closed by `0982b84` and `21a40e7`, the second by `126ecd6`.

**Open.** The ruling is ratified and unimplemented. Next: the re-render script, built
reproduce-then-change so that re-rendering all 19 at HEAD produces 19 byte-identical files
before the predicate changes, since otherwise the two-paper diff is unattributable; then the
`test_cobidas.py` recoupling, which supersedes
`test_deferred_pipeline_is_not_a_software_violation` by name and flips row D of the state test.
`#8` sits behind A5's design. A4 and A5 are otherwise unchanged. No labelling has started for
`base_pipeline.version`, and the per-tool exactness rule is to be fixed before it does.

Commits: 7748e7b (docs — the §4.3 criterion and the 0/19 retraction) · 0982b84 (configs moved
out of the ignored results/ tree) · 21a40e7 (scripts — _V6_CONFIG repointed, load_batch_config
guarded) · ca47171 (config_diag.yaml deleted) · c90ac2d (docs — four report-surface
inconsistencies, Track A status) · 126ecd6 (CONTRIBUTING — the two-interpreter setup) · 0604877
(DELTA — a deferral does not address the Software row). All committed 2026-09-07. This DEVLOG
entry committed separately, last.

## 2026-09-11

Hours: ~21:00 - 01:30 ET, running past midnight; the four commits are stamped 2026-09-12.

**The re-render gate, and a self-test that could not fail.** The DELTA needed a harness that
could say which papers a predicate change alters, and say it attributably. Two designs were on
the table: compare today's render against a stored baseline, or compare two code versions over
one fixed input. The baseline framing collapsed on inspection — both the `.md` outputs and the
`.json` inputs live under the `*`-ignored `results/`, so "verifiable by anyone" was never
available, and a manifest of output hashes cannot separate "the render changed" from "the
inputs changed". The repository had already solved this once: A2 (`d90507b`) imported HEAD's
module alongside the working tree and rendered one object through both (`DEVLOG.md:1204`).
`814a1fc` takes that shape and fixes its hazard — A2's method needs two copies of
`extractor_mvp` importable at once, which is exactly the namespace shadow `126ecd6` documents,
so the gate runs the two renders as separate subprocesses with `PYTHONPATH` selecting a git
worktree. Both editable packages must be overridden or old `render.py` imports new
`fmri_repro`.

The first acceptance criterion I wrote for it was worthless. `--against HEAD` returning 19
identical is also what a silently failed `PYTHONPATH` override returns, because both
subprocesses then run working-tree code. The pass condition was satisfied by the failure it
existed to catch. The fix is the negative control now recorded in the script's own docstring:
`--against d31e8b7` (`c9c2951^`) must return 7 changed, the papers with no
`base_pipeline.version` row.

**A check must be able to fail for the reason it exists.** This is the session's corrective and
it generalises three shapes that had been tracked separately. Five instances, four of them
found here:

1. A3's two acceptance greps, both `grep -c ... == 0`, passed by the global suppression they
   were meant to catch (2026-09-07).
2. The relative-path regex returning 22 of 22 immediately after the opposite had been asserted,
   and the work continuing past it (2026-09-07).
3. A footer-hash verification whose loop emitted a spurious `DOES NOT RESOLVE`, and a second
   attempt whose per-hash column resolved `${h}^^^^{commit}` — the fourth ancestor, not the
   commit. Both the agent's; the decisive check was the sorted set comparison, which held.
4. A `python3` heredoc that failed on quoting so the fix never applied, paired with a `grep`
   written in the same breath that matched the wrong line and reported success. The agent's.
5. An assertion in `test_render.py` excluding the string `"No version reported by the paper."`
   from the deferral line — correct when written, vacuous one commit later once `f44771a`
   retired that string entirely. The agent's, caught before it landed.

The sharper statement, and the one worth carrying: **a check written alongside a change is not
independent of it.** It inherits the change's assumptions in the same breath. Instances 4 and 5
are that specifically; 1, 2 and 3 are the weaker "a check that cannot fail".

**Verify against the checker that will actually run.** `814a1fc` was rejected by the
pre-commit `mypy` hook on a `no-any-return` that a local `mypy` had passed. The hook runs with
`additional_dependencies: []` and therefore cannot see the package, so `to_report` resolves to
`Any`; the local run had it importable and saw a real `str`. Reproduced with
`--no-site-packages` before fixing, rather than guessing. Local green is not hook green. Same
family as `verify-what-landed-not-what-you-sent`, one step earlier in the pipeline.

**Fifth predicate-from-consumer error, mine.** I predicted the negative control would return 2
changed, on the grounds that A3 changed exactly braun and viduarre's Software section. The
section-level claim is right — `braun` goes 1 to 0, `binder` stays 1 to 1 — but `c9c2951` also
moved `covered`, so the Software row shifted from "Not assessed by AESPA" into "Assessed by
AESPA" in the header of all seven no-version-row papers. A section-level prediction against a
byte-level instrument under-counts. The harness returned 7 and was right; the expectation was
wrong. Recorded in the script's docstring so the next reader is not told to expect 2.

**The DELTA implemented, in two commits so each diff attributes.** `d8c97c6` rules the wording
that §8 left open, before any code: one heading retained, because every case is the same
COBIDAS finding and a second heading would imply a deferral carries a different status; four
lines, because Goal 1 is actionable guidance and the action differs. The fourth line is not
polish. **The predicate alone emits the wrong sentence** — `_base_pipeline_name` returns `None`
when no `PipelineRef` resolves, so both deferring papers receive the bare line written for a
paper that named no software at all, which is A3's original complaint in a quieter register.

`59e732b` is the predicate plus the deferral line: 2 reports change, braun_2015 and
viduarre_2017, verified against `d8c97c6`. `f44771a` is the other three lines: 14 change, and
braun and viduarre are not among them. Doing all four at once would have moved 16 of 19 in one
diff and attributed none of them. The expected identical set for the second gate — derosa,
liu_2013, oconnor plus the two settled in the first — was derived before running and met
exactly.

Also ruled: `DEFERRED_TO_CITATION` leaves `_ADDRESSING_STATUSES` untouched. It is read at a
second site for the other 15 rows, where a deferral remains a report per CALL 1, and narrowing
the frozenset would have reversed a ratified protocol call as a side effect of what looks like
a one-line edit.

**The gate paid for itself on something no test asserted.** First render of the deferral line
gave viduarre `deferred to Glasser et al..` — the ref already ends in a period and the line
appended one. No test asserted it, and no reviewer reading a diff would have seen it; a
byte-level comparison did. Pinned by `test_deferred_software_line_does_not_double_the_terminator`,
using viduarre's real ref rather than a hypothetical. The gate's value is not only attribution.

**`#8` is not blocked on A5, and the 2026-09-07 entry says otherwise.** That entry
(`DEVLOG.md:1401`) records the `_tally` denominator defect as "deferred behind A5's design,
which must first settle whether the fix widens `_tally` or narrows the docstring". The design
already settled it, before the question was asked: `docs/TRACK_A_SCOPE.md:126-129` states that
`SUMMARY_COLUMNS` carries no D.3 content and that `RowCoverage` is the right per-paper unit to
aggregate over. Traced at HEAD: `_tally`'s output reaches `summary.csv` (batch.py:273-280) and
`extraction_json["counts"]` (batch.py:253), **nothing reads `["counts"]` back**, and
`assess_coverage` consumes `flatten()` rows and never the tally. A5 therefore cannot inherit
the gap. `#8` is a small independent fix — `_tally`'s docstring claims it buckets the targeted
fields, `base_pipeline` is targeted (cobidas.py:171-172), and it iterates `preprocessing.steps`
only — and it can land any time.

**A documentation defect found by implementing the document.** The DELTA's §7 lists two
superseded test artifacts. There are three: `test_software_violation_surfaces_agree_for_every_base_pipeline_state`
(test_render.py:880) carried a case asserting a deferred pipeline produces no violation. §7 was
written before anyone searched `test_render.py`, so it listed what `test_cobidas.py` held. The
test keeps its name and purpose — header/body agreement is orthogonal to which way the
predicate rules — and only its expected value moved. §7 is left uncorrected here deliberately,
so the fix does not ride inside the wording commit.

Two smaller agent errors worth recording. It recommended A2's import-HEAD-alongside method four
days after writing the `126ecd6` section documenting that exact hazard, which is citing a
precedent without checking whether the precedent's method is safe in the new context. And it
seeded the word "committed" for the `.md` files into a subagent prompt, where it propagated
into that agent's findings until an adversarial pass checked tracking and found `git ls-files`
returns 0 for that directory.

**Open.** A4 is the remaining critical-path item and carries a decision to settle first: live
demonstration versus pre-generated example reports (`docs/TRACK_A_SCOPE.md`), which changes
whether A4 needs polish or merely needs to work. Target 2026-10-31, poster 2026-11-14. A5 is
SHOULD, not MUST. `#8` and the §7 correction are small and independent. No labelling has
started for `base_pipeline.version`.

Commits: 814a1fc (re-render identity gate) · d8c97c6 (design — the Software-row wording ruled)
· 59e732b (predicate — a deferral answers identity, not the version; deferral line) · f44771a
(the other three lines state the action). All committed 2026-09-12. This DEVLOG entry committed
separately, last.

## 2026-09-12

Hours: ~20:15 - 21:45 ET. `2990965` is also in this entry's footer: it landed at 01:30, in the
tail of the 09-11 sitting but after that entry was already committed.

**A4 shipped, and the premise it was scoped on had expired.** A4's "Why" claimed `batch.py` is
PDF-in and never imports `render`. A1 (`214b55c`) had made that false months of reasoning ago in
document time and five days ago in real time: `batch.py:34` imports `to_report`, and
`_process_paper` already ran the whole chain. Re-estimated by building it — **small, not
medium**, about 35 lines of body reusing eight functions untouched through one call. `2990965`
corrects the scope doc; `815ec2f` is the entry point.

`demo.py` is not the host, and the scope doc's reason was weaker than the real one: `demo.py:71`
calls `extract_preprocessing` while `batch.py:30` calls `extract`, so it sits on the older entry
point and was skipped by the migration that moved every other runner. `_process_paper` is
promoted to `process_paper` — one caller, so two lines — and gains the docstring that promoting
it to API required.

**The command was run against a real PDF rather than declared correct.** One paper, one billed
call, through the installed console script rather than the module fallback:

    aespa-report .../Agtzidis_2020.pdf --paper-id agtzidis_2020 --output <path>
    wrote <path>        exit=0        wall=12s

That settles three things at once. A4 works end to end. **Bedrock authorization works** — the
question recorded as untested is now tested, and the profile the record named (`bedrock-extractor`,
`DEVLOG.md:533`) being gone did not matter. And 12 s confirms the 9-15 s band measured from the
corpus run, against the scope doc's 30-90 s, which was wrong by 3-6x and was part of the stated
case for pre-generated reports. The recommendation survives; that reason for it does not.

**The report reproduced byte-identically, and that is an observation, not a stability claim.**
The live extraction five days later rendered identical bytes to a replay of the stored
2026-09-07 JSON. Under temp-0 that is the expected outcome; `docs/findings/variance.md` documents
the nondeterminism, so the finding is that this paper did not hit it, not that the extractor is
stable. One paper, one draw, one confirming direction — the same evidence shape as the three
version strings, which cannot establish a rate either. It is not to be cited as stability.

**`pypdf` was a dev extra, and that was a correctness bug rather than a packaging one.**
`c76d60e`. `load_pdf_text` is on the only PDF-in path, and `pdf_loader.py:22-28` imports pypdf
inside a `try` returning `("", "failed")`. Without the dev extras — which is what an install
plus a console script produces — every PDF fails with `"pypdf returned no text"`, a message
blaming the PDF rather than the install, and `pdf_creation_date` returns `None`, **silently
disabling KB version inference**. That last part is the report saying something different, not
an install failing. `command_survey.py:41` and `doi_date_resolver.py:48` import it unguarded and
would fail at import instead.

**The checker that actually runs has a blind spot, and it is its own corrective.** Moving pypdf staled
`extractor_mvp/uv.lock`. `uv lock --check` reported it; `uv sync --all-extras --frozen`, which is
what CI runs, did not — `--frozen` takes the lockfile as given, so it installs from the stale
lock and stays green. Previous instances of this family were a LOCAL checker being weaker than
the real one; this is the real one being structurally unable to detect the failure. `f1db6c6`
adds a separate `uv lock --check` step to both jobs, separate on purpose because folding
`--check` into the sync would change what CI installs. Verified by mutation rather than
asserted: adding a dependency without relocking makes `--check` fail while `--frozen` still
passes.

The rule this yields is not "verify against the checker that will actually run" — that one
assumes the real checker CAN detect the failure. **A checker that takes its input as given
cannot validate that input.** `--frozen` is defined as trusting the lockfile, so no amount of
running it more carefully would help; the fix has to sit beside it, not inside it. Filed
separately from the 09-11 rule for that reason.

**The ruling to track the demo reports was made on a distinction nobody had measured, and is
void.** `d2864d5`. I ruled that the `.md` are derived summaries while the `.json` carry the
verbatim quotes. Both carry quotes. Measured: `.json` 55 quotes / 1454 words / longest 86;
`.md` 50 quotes / 574 words / longest 17, every fragment capped at 80 characters by
`_SPAN_QUOTE_MAX` (`render.py:118`). The premise was one command from being checked and the
licence question had already been raised. That one is mine — I stated the premise and the agent
acted on it.

Parked rather than resolved, and nothing built is lost: `scripts/rerender_reports.py` regenerates
the reports on demand and the identity gate works on any machine holding the run. If the licence
question is taken up, it should be framed **for the reports** — scholarly quotation of capped
fragments with attribution adjacent, which may resolve across the whole corpus — and not as the
JSON question, which is verbatim sentences and probably splits by publication year over a
1999-2025 corpus.

Recorded in the same commit as a **standing condition rather than a task**: 16 of 19 stored
reports no longer match HEAD's renderer, nothing regenerates them automatically, and anyone
reaching for a demo report before 2026-10-31 gets output the tool no longer produces. The free
replay command is recorded with it, and was run as written before being recorded — a command in
a deferred list is read six weeks later by someone who will not check it.

**`#8` closed by scoping rather than widening** (`a0ba287`), and the widening priced. `_tally`'s
docstring claimed it buckets "the targeted fields"; `base_pipeline` is targeted and is a sibling
of `steps`, so the walk never reaches it. Widening is not a one-liner: 14 of the 31
base-pipeline-family rows in the corpus carry reasons `_tally` does not map — 5
`no_base_pipeline_named`, 6 `version_deferred_to_kb`, 3 version rows with no reason — and would
fall through uncounted. Giving them buckets decides what the summary columns mean and belongs
with A5. So the scope is made explicit, the consequence is stated where it will be read
(**`n_deferred` counts deferred step fields, not papers that defer**), and a test pins the
exclusion, verified by mutation to fire when the walk is widened.

**`§7` of the DELTA listed two superseded artifacts; there were three** (`18b67e1`). The third,
`test_software_violation_surfaces_agree_for_every_base_pipeline_state`, is in `test_render.py`,
and §7 was written before anyone searched that file. It surfaced during implementation as a test
failure rather than as a decision, which is the shape that document exists to prevent.

**Check correctives, continued from 09-11.** The rule there was *a check must be able to fail for
the reason it exists*. Three more this stretch, plus the `--frozen` rule above. Two from the
agent's errors:

- **A claim about what someone else can verify has to name what they hold.** Asserted twice on
  the same footing: first that a hash manifest would make the identity gate verifiable by
  anyone, then that tracking the reports would make it clone-checkable. Both wrong for one
  reason — the inputs are under the same ignore rule as the outputs, so a clone holds neither.
- **A fingerprint must be invariant to everything except what it fingerprints.** The
  baseline-integrity check hashed `stat` output including the path as spelled, so calling it with
  an absolute path instead of a relative one changed the hash with the data untouched. It read as
  the baseline having been written to. Halting was still right: a false positive costs one
  command, a false negative costs the baseline. A content-only hash is the fix.

And a third, from the `.md`-versus-`.json` error above: **a property asserted of one artifact has
to be measured on each artifact it is asserted of.**

**Open.** A5 (SHOULD, not MUST). The demo reports' tracked home and the licence question under
it. Their staleness, standing until someone regenerates. No labelling has started for
`base_pipeline.version`. Target 2026-10-31, poster 2026-11-14.

Commits: 2990965 (A4 re-estimated small; the pypdf blocker recorded) · c76d60e (pypdf to runtime)
· 815ec2f (A4 — the PDF-to-report entry point) · d2864d5 (demo reports deferred; staleness
recorded) · a0ba287 (_tally scoped, widening priced) · 18b67e1 (DELTA §7 — three artifacts, not
two) · f1db6c6 (CI — lockfile currency). All committed 2026-09-12. This DEVLOG entry committed
separately, last.

## 2026-09-12 (late)

Two things after the 09-12 entry, whose own footer says it was committed last. It was not, and
the convention that a `Commits:` footer is written before the sitting ends is what produced that
— worth knowing rather than fixing, since the entry is pushed and a later entry correcting an
earlier one is how this log handles it. It is also an argument about the footer's form: **a
`Commits:` footer should state what it commits, not its position in the sequence.** "Committed
separately, last" is a claim about the future, and the future gets two more commits in it.

**Pushed.** `214b55c..dcc8e8a`, 21 commits across three sittings, and the first push in eleven
days — `git reflog show origin/main` dates the previous one to 2026-09-01 21:57, thirteen seconds
after `214b55c` was committed. Verified against the remote rather than the local ref: `git
ls-remote origin main` returns `dcc8e8a`, matching local HEAD. For those eleven days the §4.3
retraction, the deferral ruling and its implementation, the identity gate and A4 existed only on
this machine. I had said twenty-five commits; it was twenty-one. The count came from
adding up sittings rather than asking git, which is the same shape as every other number in this
log that turned out to need checking.

Worth holding as a fact about the cadence rather than about this stretch. Neither the §4.3
retraction nor the deferral ruling was reconstructible from the conversation alone — both rest on
measurements taken against the tree, and the reasoning that produced them lives in the commits and
the design doc, not in anything recoverable elsewhere. Eleven days of that on one machine reads as
fine until it is not.

Before pushing, two things were checked because the session had just spent hours deciding what
not to publish: that nothing under `results/` was in the push set (only its `.gitignore`, which
is the rule and belongs there), and that no corpus span of 12 or more words appeared in any
changed file. Neither found anything. The `/Users/cwook/` paths in the configs were already
public at `214b55c` in 9 files, so the 313 new occurrences are volume, not disclosure.

**`bcb763c` — the published configs overclaim.** `0982b84` tracked them because "a config is the
input that makes a run reproducible". With an absolute path on every `path:` and `output_dir:`
line they make a run identifiable rather than reproducible, which is the weaker claim, and it is
now public. `load_batch_config` already resolves relative paths against the config file's own
directory (`batch_config.py:48`, `:52`, `:56-58`), so the fix needs no new code. Recorded with
its limit attached so the fix is not followed by a second overclaim: zero PDFs are tracked and
the corpus lives outside the repository, so relative paths buy portability of the config, not of
the run.

**Which corrective is load-bearing, corrected.** The agent's closing read of the session was that
the gate was specified three times, wrong three times, and that each correction came from reading
the definition rather than the call site. That is the visible half and it is the wrong half to
carry forward. Each correction arrived because something FIRED — the negative control, the 7-vs-2
partition, the byte-level diff. Nobody re-read more carefully the second time.

The distinction matters for what gets built. *Read the definition, not the call site* describes
what the fix turned out to be, but it is not a method: under deadline nobody reads more carefully
on request. **Make the check able to fail for the reason it exists** is a thing that can be built,
and it keeps working when attention does not. The 09-11 entry already has the ordering right —
that rule is its headline and predicate-from-consumer sits under it as a diagnosis — but the
ordering was accidental there and is deliberate here.

**A hedge is an assertion, and needs the same verification as the claim it replaces.** Writing
the push paragraph, the agent asserted the previous push date, hedged it to "not recoverable from
here", then checked and found `git reflog show origin/main` had it exactly — 2026-09-01 21:57,
thirteen seconds after `214b55c` was committed. The hedge was not the safe version of the claim; it
was a different claim, about the evidence, and it was false.

This is the fourth corrective and the first that is not about a check. The other three are about
checks that cannot fail. This is a claim that cannot fail: "not recoverable from here" is
unfalsifiable as stated and reads as epistemic caution. The failure mode is **"I don't know" used
to avoid a check rather than to report one** — and it is harder to catch than a bad assertion,
because hedging looks like the careful choice.

**Open, unchanged.** The poster-number hardening is next: `score_target_space.py` counts only
error classes and writes no file, so every published rate was hand-transcribed with nothing
checking it against a rerun, and those numbers reach a board on 2026-11-14. The two traps to
encode as assertions are already recorded — read the 19-row CSV and not the 21-row XLSX, and name
the prediction vintage on the face of any emitted rate. A5 is SHOULD, not MUST. The three parked
items stand: the demo reports' tracked home and the licence question under it, their staleness,
and the absolute paths above.

Commits: bcb763c (the configs overclaim recorded, with its fix bounded), committed 2026-09-12.
This DEVLOG entry committed separately, last, on 2026-09-13.

## 2026-09-13

Hours: 09:21 - 09:23, then 20:43 - 22:01 ET. Two blocks; the first was two minutes.

**`abe7be1` — the v050 predictions carry their provenance, and it is emitted rather than written in.**
The CSV had no header at all, so a rate computed from it could not say what produced it, and "name
the prediction vintage on the face of any emitted rate" is one of the two traps `TRACK_A_SCOPE.md`
already records against this work. The frozen CSV has a hand-maintained header and the v050 one
cannot: `score_v050_reextraction.py` opens it with `"w"`, so a hand-added block would be silently
lost on the next run. The two files look alike and are not the same kind of artifact.

What the header claims is scoped to what it can support. The model pin is read from the tracked
configs rather than hardcoded, so it cannot drift from them quietly. The load-bearing line is
recomputed at every emit — `k3_status` against the on-disk draws, 19/19 today, with a
content-derived fingerprint — and if the draws are absent it raises rather than emitting a line
claiming a check that did not run. The frozen header is not thin — it runs thirteen lines — but its
`Source commit of the batch: 70eed84` is hand-written and nothing recomputes it, which is the
difference this one is drawing. And the claim names what its reader must hold: reproducible on a machine holding the run,
not on a clone, because `results/` is ignored in full. 2619 bytes became 3570.

**Verification must not be able to damage what it verifies.** The first draft called
`_provenance_header` inside the `with OUT_CSV.open("w")` block. `open("w")` truncates on entry, so
the verification meant to protect the artifact destroyed it: a deliberately-failed check left an
empty file where the predictions had been, and the file came back from `git checkout`. This is a new
shape and does not reduce to the earlier check correctives. Those are about checks that cannot fail;
this one failed correctly and did damage on the way out. The fix is ordering — build the header
before opening the file (`score_v050_reextraction.py:229-232`) — and the rule generalises past this
file: a check must not sit inside the resource it is checking.

**A determinism check that passed because both runs crashed.** Confirming the emit was deterministic,
`cmp` compared the CSV to itself: both runs had died before writing, so the file was untouched and
trivially identical. Same family as items 1 and 4 of the 09-11 list — the acceptance test satisfied
by a global absence, and the heredoc `grep` that matched the wrong line and reported success — a
check reporting success from the absence of the thing it measures. What makes this family hard is
that the successful result and the no-op result are indistinguishable at the check's output. The
check has to assert that the thing happened, not only that the result matches.

The silent-strip hazard is handled by a test rather than a reader, because nothing reads the file
yet: forgetting the `#`-strip parses 32 rows instead of 19 without erroring. That is a landmine with
a known date — it fires when `score_target_space.py` moves to v050 — so its existing strip site now
carries a forward pointer naming the test, on the argument that the comment belongs where the next
person will be looking rather than where the hazard was found.

**`ebf8fb2` — the README's headline rate had no vintage, and the vintage was the wrong one.** The
0.5.0 re-extraction has been committed since 2026-08-06 and gives a different rate from the same
labels under the same map. An unlabelled number there was not a stale number; it was a number with
no vintage at all. The headline is now blind 10/17 = 58.8% [36, 78], named on its face, with the
command that regenerates it printed in the section, and both scorers named because
`score_target_space.py` still reads the frozen file.

Reachable-only is retired rather than recomputed. The exclusion was identified after seeing the
score and drops rows because of how they scored; a rationale found after the fact is not
distinguishable from a tuned one, and the excluded leaks are real defects.

**The totals are why this mattered.** Both vintages score 11 correct / 8 error over 19, and both
partition 5 / 2 / 1. braun went correct to error and mueller error to correct; braun is blind and
mueller is not, so the rate moved while every total held still. The sanity check anyone reaches for
— did the numbers move? — is structurally blind to the thing it is checking. That trap is now
written into the section rather than left in a scorer comment.

**Changing a describing word to a grading word changes what the sentence asserts, and the old
sentence's truth does not transfer.** The correct-list had read "the 8 bare-MNI-family papers
(agtzidis, derosa, gordon, …) + cole (Talairach)". Rewriting it for the new vintage, the agent made
it "the 8 `family_specified` papers … then cole (Talairach)", which is false: cole grades
`family_specified` too. "Bare-MNI-family" described the verbatims; `family_specified` names the
grade. They coincide on seven of the eight, which is why the edit read as a tidy-up rather than a
claim change — and gordon is the eighth, family_specified on "EPI template" by the gesture test and
not by anything MNI.

It was caught by the derivation, not by rereading. Every figure in that section was recomputed from
the committed CSVs rather than transcribed, and the recount came back 9 family / 1 absent / 1
study_specific against a sentence that said 8 + 1 + 1. This is the argument for deriving numbers even
when they are already known: the derivation catches the prose, not just the arithmetic. The same pass
found `## The real defect` describing the `value_not_in_literal` false-absence in the present tense
while the finding it links had recorded it fixed and demonstrated 11/12 five weeks earlier, and the
deferral capability finding standing at 1-of-3 when braun's fresh K=3 makes it 0-of-3.

**The disclosure has to be on the line.** `score_target_space.py` already printed a four-line NOTE
under reachable-only saying it was a post-hoc exclusion, and the README's headline was still an
unlabelled v040 figure. A number leaves a terminal by being copied, and a copy takes the line the
number sits on; a disclosure one line down does not travel with it. Both scorers now put the
qualifier inside the printed line — vintage on the presentable rate, `DIAGNOSTIC ONLY, DO NOT
PUBLISH` on reachable-only — so a figure pasted anywhere arrives carrying its own warning. The
diagnostic stays, because removing it would cost a working number to solve a transcription problem.

**Five untracked spreadsheets, one of them annotated by hand.** `git status` has listed five
`extractor_mvp/sfn_review*.xlsx` since June. I reported them as newly appeared, which was wrong and
sent the session down a sharper alarm than the facts warranted. They are outputs of the tracked
`generate_sfn_review.py`, never tracked, covered by no ignore rule, and four of the five carry
nothing a person typed. The fifth, `sfn_review_first_pass_review.xlsx`, holds 69 non-empty cells in
`review`/`correction`/`notes` — 64 distinct paper/step/field adjudications, none conflicting across
sheets — and the generator emits those three columns EMPTY (`generate_sfn_review.py:459-461`), so
nothing can regenerate them.

The mtime evidence I gave for "old, not new" was weak. 2026-06-17 15:10 is shared by **489 files**;
it is a bulk-copy stamp and says nothing about any one of them. The check that settles it was inside
the file the whole time: `docProps/core.xml` gives `dcterms:created` = `2026-06-07T17:31:05Z`, and
identically for `sfn_review.xlsx`, which makes the annotated copy a Save-As of it. The conclusion
held; the evidence for it did not, and a stamp was presented as a fact about a file.

That stamp also dates the review against the work it seems to have driven: the workbook was created
13:31:05 ET on 2026-06-07, and `30eed0b` — *atlas-space resolution_mm scoping* — was committed at
15:24:11 ET the same day. Ordering is consistent with the review having caused the fix and does not
establish it.

**A packaging bug is not a safeguard.** `pd.ExcelWriter` opens `mode="w"`, which truncates, so
pointing `--output` at the annotated workbook destroys all 69 cells silently. Nothing automated runs
the generator — no CI job, Makefile, hook or script invokes it, and both documented commands name a
different output — but the only thing that made the file *unclobberable* was `openpyxl` being
declared in neither pyproject and installed in neither venv, so the module died on import before
reaching any file. Treating that as protection couples the data's survival to a bug's survival: one
`uv sync` and one documented command and it is gone. The file was copied out of the repo before
either was touched.

`write_excel` now refuses when the target has non-empty review columns, naming the file and the
counts. Three properties, each chosen against a failure this log already records. The detector is
stdlib zipfile/ElementTree rather than openpyxl, because a guard that needs a missing dependency is
a guard that is not there. It **fails closed** — an unreadable workbook raises instead of reporting
"no annotations". And it runs before the truncating open, which is the provenance-header bug from
this same entry, one file over.

**A negative result requires evidence that the detector works.** Asked whether the other four
workbooks held hand data, I ran a parser that returned *no columns at all* for those four and
reported the answer as "no hand content". A failed detection was presented as a measured absence.
Rewritten to find the header row and handle both string encodings, the answer came back the same —
but that is luck, not method: the same output would have appeared if all five were full.

This is the sharpest of the session's correctives because it is the project's own subject matter.
AESPA exists to stop a system reporting absence when it has not looked, and the agent auditing it
did exactly that. It is also why the guard's tests lead with a **positive control** rather than
clean-workbook cases: neutering the detector to always return `{}` fails 3 of the 6 tests and leaves
both negative controls passing. A suite of negative controls would have shipped a guard that never
guards, green.

**A number produced to support an accepted conclusion gets less scrutiny than the conclusion did.**
Three invented numbers in three turns, between both of us: an untracked-file count of eleven that
reconciles with nothing; a "third instance" of a packaging-bug series whose second member does not
exist; and mine, "45 adjudication cells", which is not the sum of anything — the figure is 69, and
the guard produced it.

What they share is not carelessness. Each arrived *after* its conclusion was already settled and
agreed, as decoration on it, and not one of them would have changed anybody's mind had it been
right. A load-bearing number gets checked because the argument fails without it. A number that
merely illustrates a point already accepted is never load-bearing, so nothing pushes back, and it
goes in from memory. Hence the rule, which is the actionable form: **numbers that support what you
already believe need deriving, not recalling** — the opposite of where scrutiny naturally goes. The
one that was caught mechanically was caught because a tool computed it independently while reporting
on something else; the guard printed 69 on its way to refusing a write.

**The same shape in time claims, which read as observed and are not.** Today's Hours line is two
blocks — 09:21-09:23 and 20:43-22:01 — because the session transcript says so; the single range
09:21-22:01 would have been true at both ends and false about the 79 minutes between them. Two
earlier instances are in this log, and both are hedges rather than fabrications. `DEVLOG.md:1754`
records "not recoverable from here" about a push date that `git reflog show origin/main` had
exactly. And `DEVLOG.md:1301` states the 09-07 start "is not recorded", offering a `.git` mtime of
12:48 as mere circumstantial evidence — the session transcript's first event that day is **12:48**,
so the start was recoverable and the hedge was unnecessary. That Hours line can be firmed up; it is
left as written, with this as its correction, because that is how this log handles a superseded
entry.

**What the file is actually worth, checked rather than assumed.** A four-angle audit with an
adversarial pass over each finding established that the judgement is largely *already tracked*:
smith_2013's "not a real study with data" became the corpus drop recorded at
`sfn_batch_v4_config.yaml:3-5`, and all ten target_space corrections are committed labels in
`target_space_labels_v1.csv`. So "human judgement that exists nowhere else" was an overstatement I
made and then built on. What is genuinely single-copy is the residue: eleven accuracy verdicts on
fields with no answer key anywhere — `resolution_mm`, `target_surface`, `surface_registration`,
intensity `convention` and `value`, none of which have a labels file — plus one correction
(`agtzidis_2020 / resolution_mm = 3.0`) that sits only on sheet 3 and that I missed entirely.

Tracking it is ruled but not done, because the check attached to the ruling found the exposure in a
different column than expected. The corrections are clean against the repo's own 12-word threshold —
18 values, longest 11 words, none over. `notes` is not: 19 of 20 are over, the longest 532 words, and
they are hand-pasted paper text distinct from the tool's own spans. The generator's `verbatim_quote`
adds 14 more. A `review + correction` projection carries the whole residue and crosses nothing; the
cost is three notes that are commentary rather than quotation and would need lifting by hand.

**A larger exposure, found while looking at a smaller one.** `extractor_mvp/results/` is ignored by
a bare `*` and holds 57 analysis `.md` files, at least 26 of which are named in no tracked file. The
one backup archive on disk contains **zero** `results/` entries. By contrast `blindness_pilot/`,
flagged in the audit as single-copy, is fully backed up there — the investigator called one zip "the
only backup archive present" and its refuter found the files inside it byte-identical. Not acted on;
recorded because it is the same shape at ten times the size.

**Open.** The `results/` backup
question above. The tally with per-label state counts, then moving `score_target_space.py` to v050 —
which is when the silent-strip landmine fires, and why its strip site now carries a forward pointer.
A5 is still SHOULD, not MUST. The three parked items stand: the demo reports' tracked home and the
licence question under it, their staleness, and the absolute paths in the configs. Target
2026-10-31, poster 2026-11-14.

The tracking call is made: the projection, not the workbook. `ground_truth/sfn_first_pass_review_v1.csv`
carries 27 rows — 25 verdicts, 19 corrections — and three notes lifted by hand, liu_2005's truncated to
its commentary prefix so the paper text appended to that cell is not reproduced. Its header states what
the file is not, since a review of extractor output sitting in `ground_truth/` will otherwise be read as
a labels file and scored.

Commits: `abe7be1` (the v050 provenance emitter, its test, and the forward pointer) and `ebf8fb2` (the
README on the 0.5.0 vintage), both 2026-09-13; then `43c2b7a` (the qualifier on the line that carries
the number) and `55e3a2f` (the clobber guard and its six tests) on 2026-09-14. This DEVLOG entry and
the review projection are committed after them, the day after the work they record.

## 2026-09-14

Hours: 17:00 - 17:06, 18:48 - 18:53, 20:01 - 20:38 ET. Three blocks, 48 minutes active, eight
commits — four in the first block and four in the third. Track A's critical path has been finished
since A4; everything here is hardening, and the remaining poster risk now sits in numbers rather
than in code.

**`43c2b7a` — the qualifier belongs on the line that carries the number.** `score_target_space.py`
already printed a four-line NOTE under reachable-only saying it was a post-hoc exclusion, and the
README's headline was an unlabelled v040 figure for five weeks anyway. The NOTE was not the fix
because a number leaves a terminal by being copied, and a copy takes the line the number sits on. A
disclosure one line down does not travel with it. Both rates now carry their qualifier inline —
vintage on the presentable one, `DIAGNOSTIC ONLY, DO NOT PUBLISH` on reachable-only. The diagnostic
stays: removing a working number to solve a transcription problem is the wrong trade when a label
solves it.

**`55e3a2f` — a packaging bug is not a safeguard.** `sfn_review_first_pass_review.xlsx` held 69
hand-entered cells that `generate_sfn_review.py` writes empty, and `pd.ExcelWriter` opens `mode="w"`.
Nothing automated runs the generator and neither documented command names that file, so the workbook
was one deliberately-typed command from gone. What actually protected it was `openpyxl` being
declared in no pyproject and installed in no venv, so the module died on import before touching a
file. That is protection that ends the day someone runs `uv sync` — the data's survival coupled to a
bug's survival. The file was copied outside the repository first, before either change, which cost
one `cp` and removed the coupling in both directions.

The guard refuses when the target carries non-empty review columns, naming the file and the counts.
Its detector is stdlib `zipfile`/`ElementTree` rather than openpyxl, because a guard that needs a
missing dependency is not a guard; it **fails closed**, so an unreadable workbook raises instead of
reporting "no annotations"; and it runs before the truncating open, which is yesterday's provenance
bug one file over. Six tests, led by a positive control: neutering the detector to return `{}` fails
three of six and leaves both negative controls green. A suite of negative controls would have
shipped a guard that never guards, passing.

**`8f5c7b2` — the projection, not the workbook.** Most of the judgement in that workbook turned out
to be tracked already: smith_2013's "not a real study with data" is the corpus drop recorded at
`sfn_batch_v4_config.yaml:3-5`, and all ten target_space corrections are committed labels. What is
single-copy is the residue — eleven verdicts on fields with no labels file anywhere, plus one
correction that sits only on the All Fields sheet. So `review + correction` as a 27-row CSV, with
three notes lifted by hand and liu_2005's truncated to its commentary prefix. Tracking the workbook
would have committed roughly twenty pasted paper excerpts in order to preserve judgement that is
mostly committed already.

The header leads with what the file is **not**, because a review of extractor output sitting in
`ground_truth/` will be read as a labels file and scored — which would be scoring the extractor
against a reading of its own output. One cell clears the 12-word check: mueller's 21-word note, the
reviewer's own prose. Named in the header, so the hit is not mistaken for a miss.

**`7ea0cb8` — the tally, and per-label state counts.** The headline totals are invariant across
prediction vintages: 11 correct / 8 error in both, partitioned 5 / 2 / 1 in both, while the blind
rate moves six points. Anyone asking "did anything change?" of the totals sees nothing. The
per-label breakdown does not cancel — `deferred` goes 1/3 correct to 0/3, `study_specific` 0/2 to
1/2, and in v050 the `deferred` COLUMN disappears entirely because no paper is graded deferred at
all. The deferral capability finding, previously a sentence, is now a table that regenerates. The
label distribution regenerates too, instead of living only as inline prose, and `--out` writes the
file so no rate reaches a document by hand.

One reader strips the provenance headers, and **32** is the measured unstripped row count — the
number the forward pointer at `score_target_space.py:152` already predicted. Three tests hold it,
including an AST check that exactly one `DictReader` exists in the module and sits inside
`read_rows`. Mutation-checked: removing the strip fails 7 of 12, pointing the labels at the
22-data-row workbook fails 8 of 12.

**Four of those twelve tests failed on first run, and all four were the assertions, not the module.**
That is the right ratio to find. A suite where every assertion passes first try is usually pinning
what the code does rather than what it should do. One of the four is worth naming: the AST check
began as a regex and counted **two** `DictReader`s, the second being the module docstring's own
warning about bare DictReaders — prose confounding a check about code. And one was a guessed **31**
against a measured **32**, which is yesterday's rule firing again: a number produced to fill a slot
in something already believed correct.

**`b61a960` — six authored analyses out of an ignored directory.** `results/` is ignored by a bare
`*` and holds 483 files: 360 paid JSON draws, 24 generated summaries, 19 generated reports. All of
that is regenerable or licence-questionable and all of it stays ignored. Six files were neither —
authored prose, 312 lines, and of 56 distinctive sentences across the four with testable prose,
**none** appears in any tracked file. No backup archive on this machine holds a single `results/`
entry.

Two of them are why this outranked the workbook. `v7-attribution-diff-halted.md` records a
pre-registered corpus re-derivation being WITHHELD because the chen canary failed.
`sfn-v1-v2-delta-coercion.md` records that the v2 aggregate gains were largely coercion and states
plainly that they are not all honest. Both are findings against this project's own numbers. **An
untracked negative result is the shape that disappears quietly.** One corpus span was removed rather
than parked — four cells quoting agtzidis's normalization sentence now read `[span withheld]` with a
pointer — which dissolves the licence question instead of deferring it, the same move the projection
made.

**`c2627b5` and `83c0c61` — supersession, and saying which of three causes.** The tracked hard-drop
finding reports 10 silent drops across 6 papers and reads as current; the re-measure gives 2 across
1 at the same pin on the same corpus, and had sat in `results/` for two months. A dated block now
points at it with the original text retained — 48 lines added, one deleted, and that deletion is the
headline replaced in place with a pointer appended.

"The numbers differ" is not a supersession, so the block says which cause. **A fix landed between the
runs**, and the evidence is a same-day timeline to the hour: the measurement at 11:38, `b9e8a42`
shipping span-resolver tier 5 at 18:34, the re-measure at 21:05, `2560bb1` consuming the recoveries
at 22:09. The other two candidates were ruled out rather than dismissed — the file already records
9-vs-10 across two pre-fix runs, so ±1 is the expected variance and 10-to-2 sits far outside it; and
the denominators are comparable at 52 extracted fields against 50, so it is not a smaller sample.

The two survivors confirm the mechanism instead of merely surviving it. Both are agtzidis_2020, the
`×`→`/C2` glyph mangle that tier 5 **deliberately excludes**, naming agtzidis at
`span_resolver.py:16-20`. The one class the fix declines to handle is the one class still dropping —
the resolver's own source agreeing, not an inference from the counts.

`83c0c61` separates the count from the classifier, because the re-measure's partition comes from an
auto-classifier the older document overrode by hand. `silent_drop` is set at
`hard_drop_audit.py:159` **before** `_classify_failure` runs at `:160`, and the headline counts
`len(drops)` without reference to the bucket — so both 10 and 2 are mechanical and the fix-landed
conclusion rests on nothing classified. What does rest on it is the reason partition, where
"RECOVERABLE mangle: 0 · genuine-mismatch: 2" is contradicted twice: by the hand adjudication, and
by the resolver's note holding that those quotes ARE in the source.

**"Shipped inert" described the caller; the audit measures the callee.** The commit that landed tier
5 says "SHIPPED INERT", and read as a claim about the system that means nothing changed — which
would have made the 8-drop gap unexplained and pushed the reading toward nondeterminism. Inert
described only the CALLER not consuming the `recovered` marker until three and a half hours later;
`resolve_quote` itself grounded those quotes from 18:34, and grounding is precisely what the audit
measures. Same shape as yesterday's describing-word-to-grading-word error: **a term accurate about
one layer, read as a claim about the system.** It nearly hid the whole explanation.

**When a check disagrees with what you expect, suspect the check before the subject.** This is the
session's halt rule turned on the instrument rather than the belief, and it covers both directions
now. Yesterday's instances were absences that were not: a parser returning no columns reported as
"no hand content". Today's three were problems that were not. A corpus-span detector keyed on the
wrong JSON field names returned an empty reference set, which would have made six clean-looking
zeros meaningless — caught only because the check printed its own reference-set size. A
line-comparison that dropped every `>` line stripped `delta_vs_v1.md`'s own blockquote along with my
header and reported the COERCION warning as lost in the move. And a line-based `grep` reported the
`[span withheld]` pointer's target missing, because the CSV field it points at wraps across lines.
All three were the method being measured instead of the subject.

**A property measured on one member, asserted of the set.** Distinct from the above, because here
the detector worked and the sample did not represent. Checking whether the generated reports carry
paper text, I read braun_2015's, found no quotes — correctly; its pipeline is deferred, so the
report renders a deferral line rather than a quote — and stated it of all nineteen. Measured: spans
in **15 of 19**. That settles the parked demo-reports item against the framing that made it look
simple: the reports carry corpus text, so tracking them was always the same licence question as the
JSONs, narrower only because of the 80-character cap. Recorded in `TRACK_A_SCOPE.md` with the raw
total flagged as an upper bound on matches rather than a quote count, so October does not re-derive
it and does not mistake 58 for 50.

**Open.** A5 (SHOULD, not MUST) or the 12-of-14 COBIDAS rows, which are scoped after the report
tool. Whether the hard-drop finding's Phase-2 design consequences need revisiting now that tier 5
has landed. The three parked items stand: the demo reports' tracked home — now with a measured
answer under it — their staleness, and the absolute paths in the configs. Target 2026-10-31, poster
2026-11-14.

Commits, all 2026-09-14: `43c2b7a` (the qualifier on the line that carries the number), `55e3a2f`
(the clobber guard and its six tests), `8f5c7b2` (the review projection), `8871313` (the 2026-09-13
DEVLOG entry), `7ea0cb8` (the tally with per-label state counts), `b61a960` (six authored analyses
tracked out of `results/`), `c2627b5` (the hard-drop supersession) and `83c0c61` (count separated
from classifier). This entry is committed after them.

## 2026-09-14 (late)

Hours: 20:38 - 20:45, then 21:12 - 21:17 ET. The 09-14 entry's third block is recorded there as
closing at 20:38 because that is when the entry was committed; the block actually ran to 20:45.
Same handling as the 09-12 (late) entry — a second entry rather than an edit to a pushed one.

**Pushed, and the open item from the entry above is closed.** `c6cd3c2..59dfcc4`, eleven commits,
verified against the remote with `git ls-remote` rather than the local ref. The push set contains
zero files under `results/`. The cadence is now 09-12, 09-13, 09-14 — the eleven-day gap that
prompted the rule has not recurred, and the rule this time was applied before anything else in the
sitting rather than at the end of it.

**Phase 2 is mostly done, and not in the form it was designed.** A seven-angle fan-out with an
adversarial pass over each answer settled the question the supersession left open. Of the three
Phase-2 consequences in `span-resolution-hard-drop.md`: consequence 2 (value-support rather than
quote-presence) is DONE and wider than specified — unconditional on every extracted base_pipeline,
not gated on `recovered`, via `efbe14a` on 2026-07-23, a commit none of the three docs-of-record
names. Consequence 3 is done for three of its four artifacts, the `×`→`/C2` class being the
deliberate exclusion. Consequence 1 was never built as written: `span_unresolved` appears in **zero**
Python files, and the positive control on the same tool finds `span_recovered` in eight. v0.4.0 took
the opposite route — resolve more spans, mark the recoveries — rather than keeping EXTRACTED on an
unresolved one.

Two gaps remain and both are cheap. `_build_base_pipeline` still has no diagnostic channel, which
was the original finding's named "worst case": driven directly at HEAD, a base_pipeline whose name
extracted but whose quote cannot be grounded returns a bare `MissingFromPaper` indistinguishable
from the model having said nothing. And `span_recovered` has **no downstream consumer** — it rides
on the extraction and is invisible in reports, batch summaries and coverage. Neither needs a paid
re-extraction, which makes them the cheapest honest work available.

**The 12 COBIDAS rows: scoped, and declined.** Not on schedule grounds. Three measurements decide it.

`covered_by_extractor` **never reads the paper.** It is 0/19 or 19/19 on every row, because
`_assemble` emits its seven steps unconditionally (`extractor.py:874-882`); a row flips for all 19
papers the moment one field's targeting flag changes. Coverage is a property of the code, not of
what any paper reported.

Which means the cheap version makes the reports **less honest**, and that was verified by rendering
rather than argued: flipping one `nuisance_regression` field strips "(no fields assessed by current
extractor)" from derosa_2025 and moves "Artifact and structured noise removal" into the bare
unaddressed-mandatory list — against a paper that wrote "motion correction via ICA-AROMA (version
0.3 beta)". The distortion pair is worse: one spec kind serves **both** D.3 rows and
`assess_coverage` never reads `DistortionSource`, so a paper reporting only susceptibility
correction would be credited with gradient distortion correction. That is a decision to make before
those rows are lit, not after.

And all twelve are **conditional** — `software` is the only unconditional mandatory row and is
already covered — so none of the twelve can yield a new citable violation. The poster's citable
claim does not move.

The poster premise was also partly false. The tool prints `Assessed by AESPA: N` and
`Not assessed by AESPA: N` — counts, never a fraction. There is no "2 of 14" line to improve, and
putting one on a poster would reinstate a form this repository removed twice.

Cost, for the record, since it was measured. The twelve split unevenly: **three are targeting-only**
(brain_extraction, segmentation, artifact_structured_noise_removal — their kinds are already emitted
19/19), **nine need construction and wiring** as well. The dominant cost is not edits but a paid
re-extraction, which does not multiply per kind because one call per paper carries the whole schema.
The reason to refuse is that the call is demonstrably **not inert** under prompt changes — v1→v2
coerced five of seven MNI terms — and that prompt currently drives the poster's headline
`target_space` number on a model already measured as non-stationary at an identical pin.

**Open, and first.** The supersession block committed in `c2627b5` **understates the current
residue**. Its "2 drops across 1 paper" comes from a re-measure produced before `efbe14a`; the batch
the repo treats as ground truth has three unresolved-quote diagnostics across two papers plus two
undiagnosed base_pipeline drops. The causal claim in that block stands — a fix landed, and the
excluded glyph class is still the residue's core — but the count is a stale vintage, stated in a
pushed document, and should be corrected before it is quoted. Then the two Phase-2 gaps. A5 stays
SHOULD-not-MUST; the twelve rows are declined rather than deferred, with the reasons above recorded
so the decision is not re-litigated from scratch in October. Target 2026-10-31, poster 2026-11-14.

Commits: none this sitting — the work was a push of the eleven already recorded above, and a
read-only scoping pass that wrote nothing. This entry is committed on its own.

## 2026-09-30

Hours: 19:26 - 19:39, then 20:43 - 20:44 ET. Sixteen days since the 09-14 entry, and nothing moved in
between: HEAD was still `f3017ee` with the same six untracked files, 316 tests still passing, and
both published rates still regenerating from committed data. Thirty-one days to the internal target,
forty-five to the poster.

**`3356d03` — the first open item, closed, and half of it withdrawn rather than fixed.** The
supersession written on 09-14 reported the post-fix span-resolution residue as "2 silent drops across
1 paper". That figure is a 2026-07-13 measurement and predates `efbe14a` (2026-07-23). Its own
denominator table is the proof: it records `viduarre_2017 base_pipeline_name EXTRACTED`, where the
current batch has viduarre `DEFERRED_TO_CITATION` with reason
`citation_shaped_name_value_unsupported` — the efbe14a guard firing. The causal claim is unaffected;
only the count was stale, and it was stale in the flattering direction.

Measured over all 19 papers of the ground-truth batch: **three unresolved-quote diagnostics across
two papers** — agtzidis_2020 on `target_space` and `resolution_mm`, liu_2005 on `resolution_mm`.
`liu_2005` appears **nowhere** in the re-measure document, which is the single clearest sign the two
are different vintages rather than two readings of one run.

**A count withdrawn as unmeasurable, which is a shape this log has not recorded before.** Both the
09-14 (late) entry and the first draft of this correction said "plus two undiagnosed base_pipeline
drops". That number is not derivable and should never have been written. Five papers carry
`base_pipeline` `MISSING_FROM_PAPER` and **all five carry the identical reason**
`no_base_pipeline_named`, so how many are silent drops rather than genuine absences cannot be told
from the output at all — which is precisely the missing diagnostic channel the original finding named
as its worst case. Putting a count on it asserted a distinction the artifact does not make.

The honest form is a bound, not a count: **the missing diagnostic hides the true state of up to 5 of
19 papers' base_pipeline fields.** That is stronger than the withdrawn figure, not weaker, and it
re-prices the second Phase-2 gap: adding a diagnostic channel to `_build_base_pipeline` would turn
five indistinguishable rows into five readable ones.

Where this came from matters for how the next agent output gets treated. The "two undiagnosed drops"
figure originated in a workflow refuter's report on 09-14, was flagged in that entry as something to
fix, and was carried into a pushed document without my ever having measured it. The rule it breaks is
the one already in this log — **a number produced to support an accepted conclusion gets less
scrutiny than the conclusion did** — with a new wrinkle: the conclusion here was itself a correction,
and corrections arrive with their own air of rigour. The adversarial pass was right that the residue
figure was stale, and wrong about what replaced it; being right about the first half bought the second
half an unearned pass.

**Open.** The two Phase-2 gaps, now priced: a diagnostic channel on `_build_base_pipeline` (worth up
to 5 of 19 papers' base_pipeline states becoming readable) and `span_recovered` having no downstream
consumer. Neither needs a paid re-extraction. A5 stays SHOULD-not-MUST and the twelve COBIDAS rows
stay declined. The three parked items stand. And the question this sitting did not take up: with
numbers settled and 31 days to the internal target, whether the 2026-08-26 "compute everything first,
render once" deferral still holds or whether figures are now the critical path.

Commits: `3356d03` (the residue correction). This entry is committed after it, and both are pushed
with `f3017ee`, which had been sitting unpushed since 09-14.

## 2026-10-01

Hours: 00:28-00:35, 02:45-03:50, 06:27-06:30, 10:52-11:12, 11:48-11:52, 16:34-16:35, 16:57-17:22,
17:44-18:03, 19:58-20:05, 21:18-21:29 ET. Ten blocks, 163 minutes active, nine commits. The long block
is the base-arm implementation; the short ones are rulings arriving between other work.

**The day's finding is not any of the nine commits. It is that both published accuracy rates are
K=3 plurality collapses, and the entire vintage difference rests on one 2-1 vote.**

It surfaced from a question that looked procedural. The K-draw stability design doc asserted, as the
consequence of its opt-in ruling, that the SfN figures "are computed from single-draw artifacts". That
was checked rather than taken, and it is false. `score_target_space.py:173` reads `extractor_status`,
which the frozen CSV's own header line 4 calls `status = K=3 MAJORITY`;
`score_v050_reextraction.py:183-185` takes `Counter(statuses).most_common(1)`, resolves a three-way tie
toward `draw_1` by insertion order, and lets the **winning draw supply the value that is graded**. Both
rates are aggregates and neither said so.

Then the margin. **braun_2015 is the only paper in either vintage whose three draws disagreed** —
frozen `DEFERRED/MISSING/DEFERRED`, collapsed to `DEFERRED_TO_CITATION`, which is exactly what makes it
*correct* at 11/17. Its v050 draws are `MISSING` 3/3. Re-score the frozen vintage with that one
plurality the other way and it reads 10/17 — identical to v050. braun is blind, so a six-point
difference written into the README, the tally, the DEVLOG and a pre-registration turns on a single
vote with a margin of one draw.

**`20bbd2a` — the disclosure.** Every rate in the tally and the README now carries its aggregation
rule beside its vintage, pinned by a test that fails if a rate line is not followed by an aggregation
line. Naming the rule says a vote happened; it does not say where the margin was, so the tally also
emits a *Where the plurality vote actually decided something* section listing the contested cell, what
it collapsed to, and whether it is blind. The argument is the vintage rule's own, one layer in: a rate
stated without the step that produced it hides that step.

**`215de21` — and the correction to my own correction.** The prereg amendment narrowed the
non-stationarity attribution on braun and then overclaimed on the other mover, saying the finding
"survives" there. mueller's 0/3→3/3 gives Fisher **p = 0.100** — which is **the floor K=3 can reach**.
A measurement whose best possible outcome is non-significant cannot establish anything; it can only
fail to rule something out. And mueller was *selected as the most extreme of 19 papers*, so the nominal
0.100 overstates it.

**The multiplicity penalty cannot be quantified, and that is the same limit biting twice.** Correcting
0.100 for having looked at 19 papers needs the per-paper per-draw flip probability — which is precisely
what K=3 cannot bound (rule of three: zero flips in 3 draws bounds it at 3/3 = 1.0). Real,
unquantifiable from this data, and in the direction of weaker. The supportable statement: non-stationarity
is **suggested** by one paper at the maximum strength K=3 allows and **established by neither**.

Two things were being conflated and the record now separates them: **nondeterminism** is sampling
varying within a fixed distribution; **non-stationarity** is the distribution itself shifting between
dates. braun's frozen draws already contained one MISSING in three, so 1/3 vs 3/3 (p = 0.400) is fully
consistent with a stationary distribution. Neither "non-stationarity moved the rate" nor "nothing
moved" is supportable — **the two vintages are not distinguishable at K=3**.

**`c299c2e`, `2018bd3`, `fd8570e` — the base_pipeline diagnostic.** Four conditions reached one
byte-identical bare `MissingFromPaper`, so the report told all four "no base pipeline named in source",
true of exactly one. The fourth was hiding inside the first: a deferral whose sentence would not ground,
told it had named nothing while it had named a citation. Ruled Arm 1 — a reason, not a new state — on
the ground that case B is irreducibly ambiguous: `quote_not_found` means either the model fabricated a
sentence or the resolver cannot find one that is there, and nothing at that site distinguishes them, so
a "could not determine" state would assert a determination the evidence does not support.

The blocking condition was verified rather than assumed and held worse than stated: `cobidas.py:191`
reads the *status*, so a case B/C paper was counted an unconditional COBIDAS violation **and** told "No
software named in the source" — two false statements, on the project's only citable claim. Ruled
`covered=False` scoped to the unverifiable conditions, on `cobidas.py:166-173`'s own NotApplicable
reasoning. That created a new collapse and the ruling refused it: a third count, because
"never targeted" and "targeted but unverifiable" are two facts the tool can distinguish, and accepting
their collapse inside the fix for the same defect would turn an inherited bug into a stated position.

**A rule, for any future reason-base decision: enumerate by truth of the rendered line, not by table
economy.** A reason base exists to select a sentence an author reads. Reusing one because it costs
fewer dict entries ships a false sentence to save a key, which inverts the only thing the reason is
for. It earned itself immediately — it is what surfaced that the fourth condition's existing sentence
was already true of it verbatim, which table-economy reasoning had missed in both directions. The
author's own suffix ruling was reversed the same day under it.

**`20f3694` — a drifting expectation, fixed at the root rather than the number.** The re-render gate's
negative control disagreed with its recorded "7 changed", returning 16/3. The reconciliation was exact
(f44771a moved 14, 59e732b moved 2; the 3 identical are the three papers with version `EXTRACTED` and
so no Software section), but updating the number would have left the real problem: the control compares
one fixed ref against the **working tree**, so its expected value is a function of whatever HEAD is. The
docstring now says 16/3 *at this HEAD* with the derivation, names the drift as structural, and flags the
fix — a second ref argument pinning two fixed refs, where `d31e8b7` against `c9c2951` is permanently 7.

**`90dd9ee` — a miscount that touched nothing binding, which was the point of checking.** Both variance
documents say 3 of 24 field-cells flipped; the raw table shows **2 of 24, 22 stable**. The prereg's
`K = 10` cites that file — so the question was whether a committed pre-registration rests on a wrong
count. It does not: `motion-method-reachability-prereg.md:7-8` cites `variance.md` for the *existence*
of nondeterminism, which 2 flips establish as well as 3, and separately cites an independent K=10
observation. No amendment needed. The likely source of the 3 is a summary table that lists
`surface_registration` among the chen rows while marking it `stable ×15` — the kind of error a table
invites when it mixes headers with outcomes.

**`7307491` — a broad catch that converted code bugs into data.** `batch.py` recorded every exception
from `extract` as that paper's `extraction_failed`. Two kinds of failure want opposite handling: a
data failure is one paper's property and should be absorbed; a code defect affects every paper
identically, and recording it as a paper status misattributes a tool failure to the corpus **and** lets
a batch finish green with every row corrupted. Re-raise the defects rather than enumerate the data
failures, for two measured reasons — `batch.py` imports neither `instructor` nor `litellm` and
`instructor.exceptions` is already deprecated, and `issubclass(litellm.exceptions.AuthenticationError,
litellm.exceptions.APIError)` is **False** because two classes of that name sit in one MRO, so a
data-failure base list would silently miss siblings.

**A success message that is not downstream of the success.** A script of mine printed "added and wired
in" while its replacement never ran: the first anchor matched, so the `if` skipped the branch doing the
work, and the `print` was unconditional. Caught by reading the rendered artifact rather than the
script's account of it. Same family as the determinism check that passed because both runs crashed —
**a print that is not downstream of the work reports intent, not outcome.**

**And an environment fact that silently changes a result**, now in CONTRIBUTING beside the interpreter
trap: the shell's `grep` is a function that filters git-ignored paths on a recursive search from a
directory. `grep -rl X .` returns 0 under `results/` where `/usr/bin/grep` returns 106. Explicit paths
are not filtered, which is why it goes unnoticed — it bites a recursive search used to establish an
absence, and returns a clean zero with no error. Found by an agent whose positive controls came back 0.

**Open.** The version arm of the base_pipeline diagnostic (§10 — nine papers against the base arm's
five, and "complete" is not claimable until it lands). `multi_acquisition_batch.py:109`, the same broad
catch, untested and left for its own change. The two-fixed-ref argument on the re-render control.
`span_recovered` still has no downstream consumer. And the render question, still standing by default
with thirty days to the internal target — the only open item with a date attached.

Commits, all 2026-10-01 and all pushed through `215de21`: `c299c2e`, `2018bd3`, `fd8570e`, `20f3694`,
`20bbd2a`, `056369e`, `215de21`, then `90dd9ee` and `7307491` after the push. This entry is committed
after them.

---

## 2026-10-01 (very late)

**The render question is decided, and the entry above is wrong about it.** `DEVLOG.md:2371` says the
render question is "still standing by default with thirty days to the internal target". It was true
when written and is not true now: rendering happens in November, from whatever state exists then.
Recorded at `docs/TRACK_A_SCOPE.md`, which retains the superseded 2026-08-26 text above the ruling.
Corrected forward rather than edited, which is the whole reason the stale line is still up there.

The 2026-08-26 deferral was "compute everything first, render once" — a condition on a computation set
nobody ever declared finished, which is how a decision becomes a default. The ruling removes the
condition rather than satisfying it. Its source is recorded as my ruling in conversation, dated
2026-10-01 — **the day it was written down, not the day it was said.** A ruling that exists only in a
conversation is not checkable, and this stale DEVLOG line is the demonstration: the record contradicted
a live decision because the decision had no record to contradict it with.

**The constraint that came out of checking it, which is new.** Demo reports are regenerated by replay
from stored per-paper JSON, and the base arm (`2018bd3`) changes only what a NEW extraction records. So
replay reads the stored reason. Driven over all five missing-base papers at HEAD — binder_1999,
cole_2013, liu_2005, poldrack_2015, power_2014 — every one still prints `Base pipeline: no base
pipeline named in source — you must specify` from stored `no_base_pipeline_named`. For **poldrack_2015**
that sentence is false: `predictions_v040_frozen.csv` has it `EXTRACTED` 3/3 as "Washington University
pipeline". A replayed poldrack panel would put the exact false statement the base arm was built to
remove on the poster. Two ways out and only two — demo from outside those five, or re-extract what you
want to show, which is a paid run on a model this project has measured as non-stationary. Recorded
before panel selection instead of discovered during it.

**The version arm's position: behind K-draw stability, per the ratified sequence** (`056369e` §6).
Recorded in `DELTA_base_pipeline_diagnostic.md` §10 with its two reasons, both about what landing it
early cannot buy: it does not block labelling, and it cannot move a committed number, because the nine
papers' stored JSONs carry the old reasons exactly as the five do. Its value lands on the next paid
re-extraction. "Complete is not claimable until the version arm ships" is unchanged — deferred is not
fixed.

**Open**, unchanged from the entry above except that the render question leaves the list and the version
arm now has a stated position in the queue: `multi_acquisition_batch.py:109`, the two-fixed-ref argument
on the re-render control, `span_recovered`'s absent consumer. Next: the K-draw stability implementation.

**And the test invocation, found while verifying the above and now in CONTRIBUTING** beside the two
environment traps it belongs with. The suite runs under the **root** interpreter from `extractor_mvp/` —
the opposite interpreter from the documented batch command. Both other combinations fail at
*collection*: the extractor's own `.venv` has no `pandas` (which `generate_sfn_review.py` imports), and
the root `.venv` from the repository root cannot import `tests.test_batch`. A wrong invocation here
therefore reads as a broken repository, not a wrong interpreter — which is why "333 tests pass" is only
a meaningful claim with the invocation attached to it.

No code in this entry: four documents, five records — `TRACK_A_SCOPE.md` carries both the render
ruling and the replay constraint. Follows `e769541`.

---

## 2026-10-02

**CI had been red for twenty days and nothing in the record said so.** The `extractor-mvp` job
failed every run from 2026-09-13 to 2026-10-02 — six runs, 32 commits, six pushes. Last green run
`33581368897` @ `214b55c2`; first red `34731990637` @ `dcc8e8a5`; failing step `#10 Pytest (offline)`
in both the first red and the latest, the latest completing in 32s. Two independent collection
errors, `tests/test_report_cli.py:14` (`No module named 'tests'`, from `815ec2f`) and
`tests/test_sfn_review_clobber_guard.py:34` → `generate_sfn_review.py:22` (`No module named
'pandas'`, from `55e3a2f`). Fixed in `ac63ada`.

**One import, three checkers blinded — and each blindness looked like a different local problem.**
`from tests.test_batch import _patch` broke CI collection; it hid the outcome of
`test_tally_scope_is_step_fields_only`, which was added in `a0ba2872` *into an already-red suite*
and had therefore never run anywhere but a laptop; and it truncated mypy across the entire
repository with `Source file found twice under different module names: "test_assemble_v0_3_0" and
"tests.test_assemble_v0_3_0"`. A full pre-commit mypy run at `f59609a` stopped at that one error;
with the import gone it reaches **109 source files**. Three checkers, one cause, three unrelated-
looking symptoms.

**The fix is structural, not a path setting**, and the reason is a second package. `pythonpath =
["src", "."]` would have worked and was staged for a day; it was the symptom fix, and worse, it was
load-bearing for a *test outcome* rather than only for collection, because the second cross-test
import sat in a function body (`test_batch.py:248`) where no collection-time check could reach it.
Making `extractor_mvp/tests` a package was the other tempting option and is worse still: the
repository root has its own `tests/` package, with `__init__.py`. Measured — from the root,
`import tests` resolves to `/fmri-repro-agent/tests/__init__.py` and `tests.test_batch` then fails,
which is exactly the `No module named 'tests.test_batch'` that the CONTRIBUTING section written the
night before had filed as an interpreter quirk. Two importable packages with one name, resolution
decided by `sys.path` order, permanently. So: `_patch` and `_assembled` moved into
`tests/conftest.py` as the `canned_batch` and `assembled` fixtures, both imports deleted,
`pythonpath` unchanged at `["src"]`, collected count unchanged at 335.

**Mutation results.** `canned_batch` (12 dependent items): body made a no-op → 11 fail. The
survivor is `test_run_batch_skips_and_records_excluded`, legitimately — exclusion happens before any
PDF load, so its assertion never needed the stub; it declared the same dependency before the move.
`assembled` (4): returns a step-less `Preprocessing` → 4 fail. `assembled_with_deferred_base` (1):
extraction arm stops deferring → fails on the test's own guard, *"fixture must actually defer, or
this test pins nothing"*. **My first attempt at that third mutation passed**, and the fixture was
not at fault: I mutated `inference`, and `extraction_status` reads the `extraction` arm. A mutation
that fails to kill is a claim about the test only once you have checked it is actually a mutation.

**The exposure, which is the part that outlives the fix.** `DEVLOG.md:2207` (`28b9d35`, 2026-09-30)
states "316 tests still passing" — true of a laptop, not of CI, 18 days into the red window. Worse,
`CONTRIBUTING.md` as committed in `f59609a` *prescribed* the invocation that hid both errors and
listed CI's two failures as the symptoms of using the wrong one. That section was written the night
before, after measuring both errors by hand. The invocation was validated by the fact that it
produced a green number. Replaced in `ac63ada` with CI's own command, and the generalisation is now
a rule in that file: **verify against the checker that will actually run.** A number produced by a
harness nobody else uses certifies the harness, not the code.

**Push verification is now a step, not a principle.** `git ls-remote` confirms what arrived and says
nothing about whether it was good. CONTRIBUTING now requires reading the remote's verdict on the
pushed head — both jobs, by `gh run view` — and records that CI runs per push, not per commit: the
push that went red carried 21 commits, of which 15 rode in on an already-broken suite without ever
being tested on their own. The bisect that found `815ec2f` was work the run history could not do.

**Recorded, deliberately not fixed here.** Seven mypy errors are now visible that the truncation hid:
six `var-annotated` in `extractor_mvp/tests/test_render.py` (`:916`, `:925`, `:956`, `:988`, `:997`,
`:1020`) and `extractor_mvp/tests/test_report_cli.py:15` `Module "extractor_mvp" has no attribute
"report"`. The last one is why `ac63ada` was committed with **`SKIP=mypy`** — the narrow bypass, not
`--no-verify`; every other hook ran and passed. That rejection predates the change: identical at
`f59609a` at `:16`, the one-line offset being the import `ac63ada` deletes, and it has been failing
or bypassed since `815ec2f` added the file. The cause is a hook–CI mismatch: the hook runs mypy from
the repository root under the root `pyproject.toml`, where `extractor_mvp` resolves to the directory
instead of `extractor_mvp/src/extractor_mvp`, and four test files import a submodule by attribute.
`MYPYPATH` does not fix it; the hook's env is isolated.

**Next change: the hook runs what CI runs, and nothing more.** A hook that checks something CI does
not — or checks it from a different working directory — recreates precisely the local-green /
CI-red divergence this entry is about. Excluding `extractor_mvp/tests` and calling it a policy was
rejected: it would write the gap into config as though it were a choice. Whether `extractor_mvp`'s
tests should be type-checked at all is a real decision, and it goes into CI and the hook together,
after the seven errors above are addressed — not into either one alone.

**And the lesson landed a third time, inside the fix for it.** The green run reports `326 passed, 7
skipped, 2 deselected`; my reproduction had reported `331 passed, 2 skipped`, and I had written 331
into CONTRIBUTING as the expectation to check CI against. Cause: `tests/test_methods_finder.py:12`
skips on `Path("/Users/cwook/.../tested_lit/sfn_batch")` — an **absolute** path, so those five corpus
tests resolve the laptop's corpus from *any* checkout on this machine, and a git worktree gives no
isolation from them. The reproduction was faithful on the question it was built to answer — it matched
CI's collection output character-for-character at `dcc8e8a5` (`291 items / 1 error / 2 deselected /
289 selected`) and at `e769541` (`323 / 2 errors / 2 deselected / 321`) — and unfaithful on pass
counts, which I did not re-check before writing one down. Corrected in `252ea37`. A sandbox is only
isolated with respect to the paths it actually controls, and absolute paths in tests are outside all
of them.

**Also mine, this stretch.** I called the `pythonpath` change "the minimal root-cause fix" when it
was the symptom fix. I argued openpyxl should stay undeclared because its absence protects the 69
adjudication cells — the reasoning this repo had already rejected in
`tests/test_sfn_review_clobber_guard.py:6` ("A packaging bug is not a safeguard"), in a file I had
read that day; it stays out because it is outside a CI fix's attributable diff, and the real
protections are the backup outside the repository, the tracked projection, and the mutation-tested
guard. And I reported a commit as succeeding when `git log` had not moved, because I read `$?` after
a pipe into `tail` — the same shape as the print that was not downstream of the work.

Commits: `f59609a` (the three records and the DEVLOG forward correction), `ac63ada` (the CI fix), and
`252ea37` (the count correction above). `ac63ada` is the first green `extractor-mvp` since
`214b55c2` on 2026-09-02 — run `37098275269`, both jobs `success`. This entry is committed after them.

---

## 2026-10-03

**The hook now runs what CI runs, and the diagnosis is a tool asymmetry the old hook inherited
silently.** `76bd8bc` replaces the `mirrors-mypy` hook with two `repo: local` hooks that are
literally `ci.yml`'s lines — `uv run mypy src` from the repository root (`ci.yml:57-59`) and
`cd extractor_mvp && uv run mypy src` from `extractor_mvp/` (`:98-100`). Verified identical to CI on
the same tree: clean, both report `Success: no issues found in 17 source files` / `26 source files`,
matching CI's own commands; with `return "not an int"` appended to
`extractor_mvp/src/extractor_mvp/report.py`, hook and CI both report
`src/extractor_mvp/report.py:93: error: Incompatible return value type (got "str", expected "int")`
and `Found 1 error in 1 file (checked 26 source files)`, and the hook blocks a real commit — checked
by staging the mutation and confirming HEAD did not move. Repeated against the root package at
`src/fmri_repro/spec/preprocessing.py`.

**ruff needed no change, and the reason is the whole finding: one tool resolves configuration per
file and the other does not.** ruff discovers the nearest `pyproject.toml` for each file, so the
existing ruff hooks already honour `extractor_mvp/pyproject.toml`'s own `line-length` and its
`per-file-ignores` for `span_resolver.py` — verified on exactly that file. mypy has no equivalent
discovery: run from the repository root it takes the root `[tool.mypy]`, under which `extractor_mvp`
resolves to the **directory** rather than to `extractor_mvp/src/extractor_mvp`. A hook configuration
that treated the two tools the same therefore inherited the difference without stating it, and the
inherited failure — `Module "extractor_mvp" has no attribute "report"` — had been rejecting every
extractor_mvp test that imports a submodule by attribute since `815ec2f` on 2026-09-12. Which means
it was being bypassed or ignored, and a check in that state is not a check: `ac63ada` and `252ea37`
each needed `SKIP=mypy`; `76bd8bc` needed none.

**Two sub-decisions for K-draw stability are recorded before any code**, in
`DESIGN_kdraw_stability.md` §4b, with acceptance items 8 and 9. They arrived in an implementation
prompt rather than from the design doc, which is the same gap that let the render ruling sit
unrecorded while `DEVLOG.md:2371` said the opposite — so they are written down first. **Value
agreement is exact equality** of `Extracted.value` serialized with no normalisation, excluding
`spans` (span agreement is a separate unit, and `SpecifiedTerm.verbatim` is value content while the
quote is `Extracted.spans`, so this does not collapse the two), `confidence` (the uncalibrated
placeholder), and `span_recovered` (absent on 299 of 601 stored arms, so including it would read
absence as disagreement). Strictness is free because fork 2 keeps the full per-draw record, so every
looser rule stays computable without a re-run; between two numbers computable from one record, the
one that cannot understate movement is the one to publish.

**The artifact is run output, gitignored, beside its draws — and the premise for that needed
correcting.** "Stability is a property of a run, not a label" does not by itself exclude
`ground_truth/`, because that directory is **not labels-only**:
`ground_truth/predictions_v040_frozen.csv` is tracked and is not a label, its emitted header calling
it "a durable snapshot of a NON-reproducible run … the record the first Tier-A/Tier-B number was
computed against", while the run's own `predictions_v040.csv` sits untracked under `results/`
(`results/.gitignore:7` matches `*`) with a bare column row. So fork 4's prediction-CSV precedent is
**two-stage**: emit into ignored `results/`, promote to a tracked snapshot when a number is computed
against it. The ruling stands on the narrower ground that the default artifact of an opt-in mode
never yet run is run output — and it now carries the condition that **no stability number may be
published from a gitignored artifact**, plus a refinement that the provenance header is written at
emit time rather than only on promotion.

**Also recorded**, beside the 313-absolute-paths item in `TRACK_A_SCOPE.md`:
`test_methods_finder.py:12` hardcodes the corpus directory, so its five tests run on one machine
rather than on any machine holding a corpus. Their never running in CI is fine and is now stated in
CONTRIBUTING; the machine-lock is the defect, and an env var skipped when unset removes it while
keeping the CI skip.

Commits: `76bd8bc` (the hook) and this entry. CI green on both jobs at `76bd8bc`, run
`37099247685` — which is also Phase 2's gate, met.

---

## 2026-10-19 / 2026-10-20

**A row the extractor could not verify is no longer reported as unreported.** `b5ae9c5` extends
`DELTA_base_pipeline_diagnostic.md` §4a's rule from the Software row to every row that maps to spec
kinds. Gate: **17 identical, 2 changed** — agtzidis_2020 and liu_2005, `intersubject_registration`
only. In both, `- Intersubject registration` became `- Intersubject registration  (examined; the
extractor could not verify what it found)`. The bare line it replaces asserted that the paper had not
reported intersubject registration, when in fact only the quote had failed to resolve. Design
`18de05f`, the KB reason prefixes `ee9b57a`, both preceding it.

**The identity gate shows WHICH reports changed, not whether the changed lines are TRUE. That is a
separate check and it now gets its own step.** This round is the argument for it. The gate was green
at 17/2 — the right two papers, the right single row — while an open question remained about whether
the new header parenthetical had kept a true sentence. `2018bd3`'s two-gaps variant was written for
the case where SOFTWARE is unverifiable, where it *replaced* the clause "The one unconditional,
citable COBIDAS claim here is the Software row" because that claim disappears. Here it fires on a
non-Software row for the first time, while the same report still carries "(incl. Software —
unconditional violation)" and its violation section. Reading the rendered line showed the clause
correctly survives: `render.py:832` gates it on `software_unverifiable` while the wording is gated on
`mand_unverifiable`. **But nothing pinned that split.** Tying both to `mand_unverifiable` passes all
343 other tests while silently dropping a true sentence from two real reports — measured by doing it.
Now parametrized over all four combinations, and the `isr_only` case is the one that fails.

**The prediction went 0 → 2 → 3 → 2 changed, and each move was a finding.** As first analysed the
precedence moved **0 of 304** rows, because step 1 is already the code and none of the three bases
that could be defended without a ruling occurs in the corpus. That predicted `19 identical, 0
changed` — which is also exactly what a silently failed `PYTHONPATH` override prints
(`rerender_reports.py:31-36`), so the acceptance criterion could not have failed for the right reason.
Classifying `extraction_quote_unresolved` made it 17/2 with two named papers, converting an untestable
criterion into a testable one; that is a stronger argument for the ruling than the classification
question alone. A first implementation attempt then measured **16/3**, because two rulings interact
through a shared frozenset: `_software_coverage:229` reads `_UNVERIFIABLE_GAP_BASES`, so growing the
set moves the Software row for viduarre_2017 **without touching one byte of that function**. "Byte-
unchanged" and "behaviour-unchanged" are not the same property, and the prompt asked for the first
while the prediction depended on the second.

**The resolution was a membership criterion, not a second list**, and it is better than the three
options the implementation offered. `_UNVERIFIABLE_GAP_BASES` holds **gap reasons only** — reasons on
a field whose status is neither `EXTRACTED` nor `DEFERRED_TO_CITATION`. That excludes
`deferred_to_citation` and `citation_shaped_name_value_unsupported`, both of which sit on deferrals
and both of which were **already** in `test_render._UNREACHABLE_REASON_BASES` — a set this entry's
author had classified past without reading. It also excludes `field_not_in_schema_version`, which
`migrations.py:97-104` builds with empty `searched_terms` and `sections_searched`: the extractor never
looked, so "unverifiable" is false of it. For step rows the criterion is self-enforcing, since step 1
consumes every addressing field; for Software it is load-bearing, since `:229` has no such guard.

**Software is unchanged by construction, not by corpus** — checked rather than assumed, because the
corpus-only version of that claim would have left the prediction hostage to the corpus.
`extraction_quote_missing` is produced only inside `_process_field` (`extractor.py:548`), and an AST
walk of `_build_base_pipeline` finds its reason literals to be exactly four, none of them that one.
`kb_ambiguous` writes to `pipeline_ref.version`, never to the `base_pipeline` field `:229` reads.

**A live leak, found by a classification question rather than by a bug report.** The KB
not-applicable reason had no colon before its prose, so `_gap_base` returned the whole string, which
matched neither reason table, fell through to `unclassified` and rendered as `unspecified (reason: CCS
1.0.0 does not apply this step (KB-marked not_applicable; couple_stages forbids Missing/Deferred +
NotApplicable so encoded as LeftMissing))` — implementation prose, in author-facing output. The AST
guard could not see it because the reason was free text, so `test_render.py:717`'s "No reason this
codebase produces may fall through" was an overclaim for two live producers. `ee9b57a` gives both
stable prefixes and the scan is widened to the third file. **0 of 360 stored JSONs contain the old
string** (positive control: `not_targeted_by_mvp` in 355, `extraction_quote_unresolved` in 67), so
replay cannot resurrect it and no demo paper is affected — the question that mattered, since demo
reports are replayed.

**And the verdict was wrong in both directions before it was right.** Classified first as a claim
about the paper, which would land it at "not reported" and tell an author they omitted something the
KB says does not apply. It is neither a gap nor a paper claim: it is `NotApplicable`, travelling in
the gap arm only because `couple_stages` permits no Missing/Deferred + NotApplicable pair. Recorded as
`TRACK_A_SCOPE` A7a — a missing slot in the spec, not a defect of the producer.

**`RowCoverage.__post_init__` now raises on `unverifiable` AND `covered`**, a state that was
previously **silent**: `render.py:770-771` build the unverifiable list from `mand_not_assessed`, so
such a row counted as assessed, never reached the third counter, and rendered as a bare line. Nothing
would have failed. Twelve tests added or rewritten, each mutation-checked — three precedence levels
plus their ordering, the invariant, the tag wording, both prefix matches — and the Software deferral
rule re-tested **positively**, because one rejected reading of the ruling would have overturned
`DELTA_software_row_deferral.md` silently. `test_only_the_software_row_can_be_unverifiable` is
replaced rather than deleted: its input already carried the reason on a motion row and its docstring
predicted it would fail first. It did.

**Also mine, and the worst of the day.** I asserted for two days that a local hook mechanically
enforced the commit window. Asked whether permission could override it, I searched `.git/hooks` and
`.pre-commit-config.yaml`, found no time check, and announced **"there is no hook"** as a correction.
There is: `.local/check_offhours.py`, allowlisted at `.claude/settings.local.json:45`, which exits 0
on `ALLOW_WORKHOURS_COMMIT=1` and whose own stderr documents that override. **The mechanism and the
flag were both recorded in my project memory for this repository**, which I did not read before
contradicting it. The first claim was right by luck and the correction was confidently wrong — a
negative from a search whose scope I never justified, which is the same uncontrolled-detector error as
the `git grep "not a report"` miss earlier the same day, twice in one session. Two files, two
greps, no positive control either time.

Commits: `18de05f` (the DELTA), `ee9b57a` (the KB prefixes), `b5ae9c5` (coverage and render), after
`4145d44`, `248e9a3` and `507263e` earlier in the queue. All six committed blobs verified against
disk; the gate reproduces 17/2 from the committed state; 347 passed / 2 deselected in extractor_mvp
and 235 in the root package. This entry is committed after them.

---

## 2026-10-21

**`motion_correction.method` is extracted by its own call, and the stanza was wrong four ways before
it ran.** `649c31c` pins every prompt constant sent to the model; `cb6b7c4` adds the call, the
stanza and the assembly; `b624c2a` adds the probe recorder, built and not run. Rulings A, B, C and E
of 2026-10-19 govern, and `DESIGN_motion_correction_extraction.md` records them.

**The premise that reframed the work: `MotionCorrection` already existed in the spec**
(`preprocessing.py:692-717`, ten fields, all four closed Literals retyped at 0.5.1). This was never
a schema change — only extraction was missing. The protocol's own `:66` locator and its `:75`/`:78-79`
claim that `transforms_combined` "does not exist in the spec today" were both stale.

**Separate call, not a stanza in the shared prompt** — ruling A. `EXTRACTION_PROMPT` is now
hash-pinned, so changing it is a deliberate vintage event rather than a side effect of adding a row;
the measured reason is the v1→v2 change coercing 5 of 7 MNI terms. Both constants are pinned, which
is not redundant: the composite is `prefix + EXTRACTION_PROMPT`, so a prefix-only edit moves one hash
and not the other, and mutation-testing all three directions shows which.

**Four corrections to the stanza, each found before a single draw ran.** The one that matters most:
the no-bound-tool rule emitted the fixed token `"other"`, and run through the pre-registration's own
frozen heuristic (`:97-111`) that token returns **undecided** — so every `described_only` cell would
have landed in the exact bucket whose count `:107-108` uses to judge whether ruling (b) is adequate.
The probe would have measured the stanza's choice of word instead of the thing it was pre-registered
to measure. It also made binder's pre-declared reading unobservable, since that turns on whether the
value is the algorithm description or the word "coregistered" — and `"coregistered"` returns
`operation_phrase`. The value is now the paper's own words. The other three: the subject gate halted
the whole extraction at the first anatomical alignment, which produces false `missing` on any paper
describing both realignment and EPI-to-T1 coregistration — the error class
`DESIGN_methods_finder.md:23` records as undetectable by any honesty check; `STEP 0` told the model to
"say so in the quote", contradicting the exact-copy rule that makes a quote resolvable; and `STEP 3`'s
example was derosa's own case, which would have made a probe paper's result circular.

**A reverse collision I had reasoned past.** `method` is now the bare `field_id` of TWO targeted
fields, and `SYNONYMS_BY_FIELD` is keyed on bare ids. I had kept motion out of the bare-id maps
because an entry added *for motion* would also hit `temporal_standardization.method` — and stopped
there. The other direction is the live one: a synonym written for temporal would silently resolve a
motion value, and nothing prevented it except `"method"` not being a key, which is a fact about the
map's contents rather than a property of the code. `extract_motion_method` now opts out explicitly,
and a structural test generalises it — no bare-id map may key on an id more than one targeted field
shares — so the next row built as its own call meets a failing test instead of a silent collision.

**And the test I wrote for it was worthless until a mutation said so.** The first version called
`_process_field(use_synonym_table=False)` directly, so it pinned that the parameter works rather than
that production uses it: deleting the opt-out from the call site left it green. Rewritten to drive
`extract_preprocessing`, it fails on that mutation, with the temporal field's successful resolution
as the positive control that the injection was live. Second time this month a guard of mine passed
the mutation that was supposed to kill it.

**A borrowed measurement, retracted.** The cost record gave the motion call "the measured mean of
11.87 s". That figure is `DESIGN_kdraw_stability.md` §3g's and it times the SHARED call — a
13,480-character prompt returning seven fields. This prompt is 3,887 characters and returns one
field, so its latency is **unmeasured**, and borrowing the number would both assert a measurement
nobody took and almost certainly overstate it. What the cost actually asserts is the call COUNT,
which doubles. Corrected in the code and corrected forward in the design doc with the original
retained, and `motion_probe.py` now logs per-draw `wall_seconds` so the first run measures it.

**The recorder makes only the motion call**, which is a scope decision and not an optimisation: a
full extraction would take incidental `target_space` draws on six papers that are part of no
pre-registered question, and those draws would exist, be stored, and invite later use. It records
both the raw `FieldExtractionResult` and the processed `SpecifiedTerm` layer, because the prereg asks
for the processed fields (`:8`) while Amendment 1 states the schema is the raw one (`:45-46`) and
never says how `verbatim=None` maps between them — so the run survives either ruling without a
re-run. A first version left the raw fields `None` with a comment saying the caller filled them; the
caller could not, because the function did not return them.

**It also records both deferral `target_kind`s**, because the extractor narrows `supplement` →
`paper` when building the frozen `Deferral` and keeps the original only on the `DeferralRecord` —
reading the stored one alone would make state-map row 5 (`supplement` → `unread`) unobservable.

**The provenance header carries the stanza's hash**, which is what turns prereg C2 ("committed BEFORE
the run") and C21 ("the vocabulary may not be extended after seeing output") from remembered
discipline into a checkable property: every draw names the stanza it ran under, and C11's licence to
iterate the wording on the six contaminated papers changes that hash, so an iteration appears in the
record rather than vanishing.

**Reask is counted, not inferred.** The probe's client wraps `litellm.completion` and counts raw
completions, so `reask_occurred = attempts > 1` per draw. `max_retries=2` means a draw is one or two
completions, and fork 1's mixture is only decomposable if that is recorded rather than derived.

Test sites moved with derivations beside each: the step list 7 → 8 kinds, the untargeted-callout count
19 → 29 (ten MotionCorrection fields, all untargeted in a fixture that makes no model call — a real
run gives 28), the batch's `n_missing_not_stated` 5 → 6. Identity gate **19 identical, 0 changed**;
negative control against `d31e8b7` **3 identical, 16 changed**, the value its docstring records
rather than the 19-identical signature of a broken override. 362 passed / 2 deselected in
extractor_mvp, 235 in the root package.

Open, and recorded rather than resolved: the four pre-run rulings the author is drafting; whether a
deferral the `extractor.py:792` guard infers should count as a deferral; whether the KB producer may
rewrite a field the extractor never targeted. The probe has not run.

Commits: `649c31c` (the pins), `cb6b7c4` (the call), `b624c2a` (the recorder). This entry is
committed after them.

## 2026-10-21 (late)

**The probe ran, and the positive control failed for two reasons, only one of which is the stanza's.**
60 draws, K=10 on six papers, 0 reasks and 0 retries, 8.07 s mean per draw. Five of six readings
matched what Amendment 2 declared: power_2014 and liu_2013 on state-map row 1, binder_1999 on row 3
`undecided`, derosa_2025 on reading 2 (`ICA-AROMA`) across all ten draws, and poldrack_2015 never
returning `applywarp`, which is the APPLY control's criterion. `described_only` is expressible — rows
1, 2 and 3 were all produced and the `verbatim=None` trigger never fired — which prereg `:158-159`
makes evidence and not proof.

**I reported the agtzidis failure wrongly, and the correction changed what it means.** I wrote "the one
`SPM12` draw discarded on a span failure". Seven of ten draws were discarded. Separating the causes
split one failure into two unrelated ones: 9 of 10 draws returned an operation phrase where the paper
names a tool, which is the stanza behaviour the control exists to detect; and 7 of 10 were discarded at
quote resolution because the PDF text layer carries `/C2` — a raw glyph name leaking from a
non-standard font encoding — where the page prints `×`. The model transcribed the page correctly, and
character-exact matching cannot accept a faithful reading of a corrupt text layer. All ten draws quote
the *same* passage, so the stanza located the right sentence every time; the three that resolved simply
returned a shorter quote that stops before the corrupt region, and were not better in any other way.

**The second cause deleted the only draw that would have passed.** `SPM12` carried the long quote, so
the pre-declared correct answer was thrown away by a matcher artifact. The control therefore cannot be
scored as a clean value failure, and iterating the stanza on its strength would be fixing the wrong
thing. The stanza is not being iterated, pending the author's ruling.

**The glyph leak is latent, not a property of agtzidis.** Scanning the six probe papers' methods text:
four have no leaks and no span failures, agtzidis has 5 leaks and 7 failures, and poldrack has 21
leaks and no failures — because its quotes did not happen to cross one. The defect discards a correct
extraction whenever a quote crosses a leaked glyph, silently, as `quote_not_found`. It needs its own
fix and its own regression test and is not a stanza change; whether it has been discarding extractions
in `base_pipeline` or `target_space` is an open question this probe did not ask. The scan covered the
six probe papers only — the three held-out papers were not loaded, not even to count characters
(C11/C26).

**Ruling 4's trigger fired and the decision it gates is held.** binder is `undecided` on 10 of 10
against a threshold of 6. Both readings are recorded rather than one chosen: the threshold is met as
written, and binder's ten values are identical, so one adjudication covers all ten and the count is ten
draws of one case. Revisiting option (c) — a model-emitted `value_kind` — on the strength of a positive
control that failed partly through a defect unrelated to `value_kind` would be premature, so it waits.

**A keyword no test read.** `extractor.py:1199-1200` and `:1246-1247` both pass `temperature=0.0` and
`max_retries=2`, and nothing asserted it: the response model is checked by dispatch, but the motion
call could have sampled at a provider default and every test would still have passed. The probe's whole
premise is non-determinism *at temperature 0*, so that would have measured a different quantity and its
draws would have read as instability — a wrong finding rather than a crash. An absent argument is now
recorded as a `"<<absent>>"` sentinel rather than defaulted, because `kwargs.get("temperature", 0.0)`
would make a *removed* argument pass, and omission is the likely failure. Mutation-checked three ways
on the motion call, each naming the offending value. Confirmed against the run: `git diff HEAD --
src scripts` was empty, so the probe ran the committed code at 0.0.

**The outcome is recorded, not just the run.** `motion-probe-v1-results.md` states the six results
against their declared readings and is labelled diagnostic: no rate, fraction or accuracy figure, per
`:9-10`. It is backed by a tracked projection of all 60 draws carrying status, heuristic class, row and
span offsets and **no quote or value text** — the corpus is absent from this repository for licensing
reasons, and tracking the returned sentences would redistribute exactly what the corpus withholds.
Verified by seven needles absent from the CSV and present in the run records. 376 passed, 2 skipped.

Commits: `8803ae5` (the sampling-settings tests), `7dfbceb` (the findings doc and the projection).
This entry is committed after them.

## 2026-10-22 (morning) — reconstructed on 2026-10-26 from the files that session staged

**This entry was not written by the session it describes.** That session staged ten paths on the
morning of 2026-10-22, left no DEVLOG entry, and its transcript is not on disk (the desktop app's
search returns fragments only). What follows is read off the staged files themselves — the protocol
diff, the amendment, the corrected findings, the DELTA and its script, the render change and its test,
the two target_space caveats, and `.rgignore` — on 2026-10-26, and claims nothing the files do not
carry. The three commits are `2099d04` (render + test), `d1eaf94` (the DELTA + its predictor),
`865f40b` (the documents). The blobs committed are byte-identical to the ones that session staged:
the index had been overwritten by later work, and each reconstructed version was matched against the
dangling blobs `git fsck` still held.

**The positive control was mis-specified, and the ruling that says so was made after seeing the run.**
Protocol v1.6 keeps CALL 1 v1.5's binding test and corrects its own worked example: agtzidis names
SPM12 once, two sentences before the step clause, for "the fMRI data analysis" as a whole, and binds no
tool to the realignment — derosa's procedure-set shape. v1.5's quotation had elided 121 characters and
two sentence boundaries to make it look bound. So agtzidis is `described_only` with SPM12 on the
inference arm; the competing COBIDAS §4.3 step-level reading is recorded as defensible, not dismissed;
and the ruling is dated to the day it was made, with the statement that a clarification which converts
measured errors into measured successes cannot also be cited as evidence the extractor performs well.
Prereg Amendment 3 retires the control's criterion, states what the probe therefore cannot show (no paper
in the six had a named tool as its correct answer), and binds the replacement: chosen after the run and
said so wherever its number appears; never liu_2005, tang_2025 or wheaton_2004.

**The findings document was corrected twice, and the second correction reversed the first.** The late
2026-10-21 entry reported agtzidis as a failed control; under the relabel the same nine draws are
consistent with the label and the one `SPM12` draw is the outlier. The count did not change; its reading
did. The seven discarded draws were then re-described: not a defect found in passing but a **decision
already taken** — `span_resolver.py:16-20` deliberately excludes the `×`→`/C2` glyph mangle from tier 5
— and the attribution of those drops was corrected against three records that disagree (the v0.4.0
remeasure's classifier, the later hand adjudication, the stale residue figure). The glyph-leak counts
for the six probe papers were re-done with a corrected regex (agtzidis 6 leaks, poldrack 31; the first
pass had 5 and 21 from a trailing `\b`). Ruling 4's trigger was recorded as fired on binder (10 of 10)
with the option-(c) decision held.

**A DELTA against a ratified exclusion, and the one piece of it that was built.**
`DELTA_glyph_leak_span_recovery.md` proposes that a `/C<digit>+` run in the source may stand for exactly
one character of the quote — a width claim, not the glyph-identity claim the docstring refuses —
quantifies it across every published vintage (no figure moves; 30 stored records recover, all agtzidis,
one clause; the `liu_2005` cell is declared unpredictable rather than read), and leaves the proposal
unimplemented. Its §2a found that the safety argument it leaned on was false: `Extracted.span_recovered`
had shipped in v0.4.0 with no consumer, so a repaired span was presented identically to a clean match.
That disclosure was built — `render.py` now tags such a field on both surfaces through one shared
constant, with a test — and the re-render gate against the parent reported 14 identical, 5 changed,
the five papers predicted before the change. `glyph_leak_prediction.py` prints booleans only, by
design, so the held-out cell's prediction can be derived without the operator seeing its text.

**Two smaller records.** `target_space_README.md` and `target_space_tally.md` now say that one of the
17 graded cells (agtzidis) is scored from the diagnostic's raw value under `scoring_mode = fallback`
while the rendered report says *not reported in source* — the rate measures the report for 16 cells
and the diagnostic for one. And `.rgignore` closes the `rg` path to the three held-out papers after two
`grep` incidents that morning printed held-out text out of `results/`; the file states that plain
`grep -r` does not read it and that the remaining protection is the explicit exclusion in two scripts.

Committed 2026-10-26 as `2099d04`, `d1eaf94`, `865f40b`. One departure from the staged bytes: the
pre-commit hook's `ruff format` rewrote three lines of `render.py` at commit time (one f-string split
across two lines joined into one); the file had not been formatted on 2026-10-22. `test_render.py`
passes against the committed file (49 passed). The two shared documents (`motion-method-reachability-prereg.md`,
`motion-probe-v1-results.md`) were committed from the morning's own staged blobs, recovered from
`git fsck --dangling` after the afternoon session had overwritten the index.

## 2026-10-22 (afternoon)

**The stanza was iterated once under C11, a second iteration was held, and the seven-paper re-run
disagrees with yesterday's on the paper whose label just changed.** A fresh session, as the 2026-10-21
results doc required: no held-out text read, `.rgignore` in place, no recursive `grep` over `results/`,
the recorder's refusal of the held-out ids checked before anything ran.

**Made: STEP 3 names the structured-noise row.** derosa returned `ICA-AROMA` on 10 of 10 yesterday, so
"BOUND BUT ROUTED ELSEWHERE" now names COBIDAS D.3's *Artifact and structured noise removal* row and the
tools p.57 lists under it — CompCor, ICA-FIX, ICA-AROMA — as belonging to that row and supplying nothing
here, "EVEN WHEN the text says 'motion correction via' one of them". Verified against the report, not
recalled. STEP 4's first rule gained "and not routed elsewhere". New hash `378a294f…`, superseded
`56bc6305…` retained in the pin's dated note and on every v1 artifact. **This re-admits, by choice, the
circularity correction 4 removed**: derosa's tool is named in the stanza, so derosa is fitted.

**Held: the deferral line, because the check I was told to run found a conflict.** The proposed line —
operation name under a cited pipeline defers; a description of how (algorithm, transform type,
reference) does not; poldrack `deferred`, liu_2013 `described_only` — was to be checked against CALL 6,
CALL 7 and CALL 2a first, with any conflict reported rather than resolved. CALL 6: none. CALL 2a:
consistent, carried by the "cited pipeline" qualifier. **CALL 7: conflict.** Its agtzidis case makes
*enumeration* sufficient for a citation to count as support — "had the paper not enumerated, the same
phrasing would substitute" — and poldrack cites and then enumerates in its own voice, so CALL 7 as
worded puts poldrack on `described_only`, which is what the CALL-7-shaped deferral arm returned on 10
of 10 both days. The label's `deferred` comes through CALL 10. And the line's own axis does not separate
its anchors: "realigned to correct for head motion" and "image coregistration to correct for head
motion" are both an operation plus a purpose under a cited pipeline, with no algorithm, transform type
or reference in either. What differs is the citing sentence's form, which is a CALL 7 distinction, not a
how-it-works one. Written up in Amendment 4 §3 for a ruling; the stanza was not edited for it.

**Named: ciric_2017 as the replacement positive control, post hoc.** Amendment 3 required one; the
author chose it after seeing the six-paper run, so it is reported as post hoc in the same sentence as
every count. Already contaminated twice over (co-adjudicated; CALL 10's fitting set) — no clean cell
spent. Pre-declared readings for it and for derosa under the new stanza went into Amendment 4 before
the run started; the commit lands after, because of the window, and the amendment says so.

**The run: 70 draws, 0 reasks, 0 retries, 0 errors, 1 unresolved span.** power and liu_2013 row 1 on
10 of 10, as before. **ciric `MCFLIRT` 10 of 10 with the ESTIMATE span** — the "(3) realignment …"
clause, none of the three CONSUME mentions — so named-tool emission, which Amendment 3 said the probe
could not test, is now exercised, on a post hoc control. **derosa `ICA-AROMA` 10 of 10**: the routing
edit changed nothing, which is the temporal-firewall shape again — the exclusion is in the prompt,
explicit, and overridden. Fitted and wrong, recorded as both. **poldrack row 1 on 10 of 10, `applywarp`
never** — control met, label mismatch, pre-declared as what CALL 7's wording predicts.

**agtzidis flipped: `SPM12` on 10 of 10, against 1 of 10 yesterday.** Under the author's relabel that is
the pre-declared mismatch on every draw; under HEAD's superseded label it would be ten targets. The
stanza changed and the day changed, and the project has measured temperature-0 movement across days
before, so this run cannot say which moved it. The experiment that would — agtzidis K=10 under
`56bc6305…` today — is inside the licence and costs ten calls, and I did not run it: it was not asked
for, and it belongs beside the ruling on what agtzidis's label is. Spans improved on their own: 9 of
10 resolved against 3 of 10, because the quotes stopped short of the corrupt `×` clause.

**binder produced an error the prereg did not declare.** `AFNI` or `MCW-AFNI` on 5 of 10, `undecided`
on 3, row 1 on 2. `MCW-AFNI` is in binder's text — in the Talairach-projection sentence 1,600
characters later, cited to Cox **1996a** — and every draw quoted the **1996b** sentence. The model
carried a package across two passages and two citations on a shared surname, which is the exact
assumption CALL 2a's verification flag says not to make. Ruling 3 anticipated "a tool name absent from
binder's own text"; this is a tool name present in a passage STEP 1 should have set aside. Ruling 4's
trigger did not fire on this vintage (3 of 10 against 6) after firing at 10 of 10 on the last one, so
the trigger is vintage-dependent, and option (c) stays held.

**A generator that did not exist.** The v1 projection's header says "Emitted by extractor_mvp/scripts/"
and no script there emits it; it was an ad-hoc script that was not kept. `motion_probe_projection.py`
now exists, and before it touched the new run it regenerated the v1 projection from the v1 records —
**every data row byte-identical**, CRLF included — so the two tracked projections are known to be the
same function of their runs. It also writes the resolver vintage into the header, which the DELTA asked
for and v1 lacked. Seven needles (`SPM12`, `MCFLIRT`, `ICA-AROMA`, `realign`, `coregist`, `Washington`,
`iterative`) absent from the new CSV, present in the run records.

**Two stale numbers.** The recorder's provenance header said the stanza "is 3,887 chars"; that was the
length two revisions before the first run, and the pinned stanza was 4,716 when it ran and is 5,090
now. It is computed at emit time from here on, and the manifest carries the count. The `--papers`
refusal said "six pre-registered papers" with seven in the table; it counts the table now. The
held-out refusal was re-tested after the edit and still fires on `liu_2005` before a client is built.

377 passed / 2 deselected in extractor_mvp (plain pytest in the existing venv — `uv sync` was not run
while the probe held that venv open); 235 in the root package. The author's agtzidis relabel is in the
workbook working copy, unstaged, for its own commit; the results doc reads agtzidis against it and says
so.

Commits, made 2026-10-26 (the window was closed on the day): `194c4a2` (stanza + pin), `9b07f40`
(recorder + projection generator), `374580c` (prereg Amendment 4), `a0b9e2b` (v2 findings + projection
+ the v1 pointer), `ad667dc` (the author's workbook relabel, on its own). This entry is committed after
them, with the 2026-10-26 entry.

## 2026-10-26

**Fourteen commits, in the order the two 2026-10-22 reports planned, the morning's three from blobs
recovered out of `git fsck`.** The morning session's index had been overwritten by the afternoon's
staging, so its versions of the two shared documents no longer existed anywhere named. Reconstructing
them from the working tree — the prereg truncated before Amendment 4, the v1 findings minus the
afternoon's six-line pointer — produced files whose sha256 matched dangling blobs `7102f86` and
`2461953` exactly, and the afternoon's own prereg version (through Amendment 4) matched `8751fd2` the
same way. Each shared-file commit was then checked against its parent for only that session's hunks
(+61, +177, +72, +36 on the prereg; +152/−30 then +5 on the v1 findings), and the last commit leaves
each file byte-identical to the working tree. Commit 1a (`2099d04`) was checked in a worktree equal to
its content before it existed: `test_render.py` passed, and the re-render gate against `3fc366f`
reported 14 identical, 5 changed, the five papers the glyph DELTA predicted, every changed line the
repaired-span tag. **One departure:** the hook's `ruff format` rewrote three lines of `render.py` at
commit time, so 1a's blob differs from the morning's by a joined f-string; recorded in its message and
in the reconstructed morning entry above.

**The window.** The author's instruction said to touch the index only after 17:00; at 12:30 the
author asked for the commits now and named the hook's override. Every commit and the push ran with
`ALLOW_WORKHOURS_COMMIT=1`, which `.local/check_offhours.py` documents as the off-duty exception.
Recorded so the timestamps are explicable.

**The value-in-quote check: rulings recorded, nothing built.** `86f9ab2` carries the author's four
rulings of 2026-10-26 in `DELTA_value_in_quote_motion.md` §4 — a post-check on the processed layer
with no reask (three agtzidis draws already quote the host sentence, which a reask would reward);
every motion value, inflection-tolerant, because a tool-only scope would put the scoring heuristic's
lists into extraction and give guard and scorer one set of blind spots; the D.3 structured-noise
tools routed in code, derosa fitted by construction; both new reasons placed in or out of
`_UNVERIFIABLE_GAP_BASES` on purpose, since a reason left out renders as *not reported*. Acceptance is
a replay over all 170 recorded draws: reject the 30 resolved cross-sentence carries, pass the inflected
phrases, list anything else. **And one of my numbers was wrong:** the 2026-10-25 report said 6
inflected phrases; the table it was summarising sums to 8 (poldrack 6, agtzidis 1, binder 1). Corrected
in the DELTA, in the same paragraph, with the ids.

**The stanza is `56bc6305…` again.** `8064bf1` restores `MOTION_METHOD_PROMPT` verbatim from the parent
of the commit that changed it — the committed constant hashes to `56bc6305…` and equals `3fc366f`'s —
and pins back with a dated note citing the same-day control. The 2026-10-22 edit moved agtzidis and
binder toward tool names from unquoted sentences and left derosa at `ICA-AROMA` on all 20 draws across
both versions; restoring a measured version creates no new vintage. The gap was ciric, run only under
`378a`: Amendment 6 (`5ccd3c5`) pre-declared K=10 under `56bc`, pass iff every draw returns `MCFLIRT`
with the ESTIMATE span. The manifest named `56bc…` before any record was read; **10 of 10 pass**, span
4410–4507 on every draw, no CONSUME mention, no deferral (`77eacc6`). The post hoc control now
exists for the stanza the pin names.

**Where the guard actually runs — Part D, report only.** `quote_supports_value`
(`span_resolver.py:400`) is called from exactly two places: `extractor.py:677` (`base_pipeline.version`)
and `extractor.py:778` (the pipeline name). The seven main-call step fields in `_FIELD_SPECS` and the
motion call all go through `_process_field`, which resolves the quote at `:569` and runs no value check
(`:571-573` says so; v0.4.0's scoping is recorded at `span-resolution-fix.md:27-29`). So the author's
10-19 description — a value has to be supported by its quote or it is not recorded as extracted — was
true of `base_pipeline` and its version only. Three documents repeat the wider claim for `target_space`:
`target_space-call7-unreachable.md:1,18-19,33-37` (the guard "structurally forbids" a CALL 7
extraction), `target_space-pending-runs.md:62-63` (the guard "forbids an EXTRACTED value with no
supporting quote"), `target_space-design-resolution.md:62` (the guard "keeps doing its job untouched").
`span-resolution-hard-drop.md:76-83` states the corpus-wide requirement that the fix then narrowed, and
`target_space-0.5.0-reextraction-prereg.md:19-20` credits the guard for agtzidis's `target_space` drop,
which was `resolve_quote`'s. The correctly scoped records are `span-resolution-fix.md`,
`cobidas-version-criterion.md:49-52`, `DELTA_base_pipeline_diagnostic.md`, and the harness diagram.
None edited; listed for the author.

**Suites on the final tree:** extractor_mvp by CI's two steps and the root package both green — 377 passed, 2 deselected, coverage 83.47%; 235 passed (counts
in the report); `ruff format --check` clean in both trees. Pushed once after this entry.

Commits: `2099d04`, `d1eaf94`, `865f40b` (the morning, reconstructed); `194c4a2`, `9b07f40`,
`374580c`, `a0b9e2b`, `ad667dc` (the afternoon, and the author's relabel); `f39b58c` (the same-day
control), `86f9ab2` (the DELTA with its rulings), `8064bf1` (the revert), `5ccd3c5` (Amendment 6),
`77eacc6` (ciric under `56bc`). This entry is committed after them.

## 2026-10-26 (late)

**The motion value-in-quote post-check is built, and it does on the record exactly what the DELTA
said it would.** `motion_guard.py` holds three pure functions — an inflection-tolerant support check,
the structured-noise routing table, and `motion_post_check` — and `extract_motion_method` applies the
last one after `_process_field` returns, on the processed layer only. No reask: the raw
`FieldExtractionResult` the recorder captures is untouched, so every count in v1, v2, the A/B and
ciric stands. Support is checked before routing, so a structured-noise tool that is not in the quoted
sentence is reported as unsupported, the more general finding. The two reasons are written as literal
prefixes at two inline returns, because `test_render.py`'s reason scan refuses a local bound to a
function return; both are in `cobidas._UNVERIFIABLE_GAP_BASES` and in render's bucket and wording
tables, so a demoted motion row renders *examined; the extractor could not verify what it found* and
never *not reported* — the rule the author asked for, and the one that keeps derosa's row honest.

**Replayed over all 180 recorded draws with no model calls**: 30 unsupported, and they are the 30
resolved cross-sentence carries by id; 20 routed, all derosa; 110 kept, among them ciric's 20 and the
8 inflected phrases; 20 untouched because their quote never resolved. No other change. The word-form
rule is deliberately small — nine suffixes, a four-character minimum stem, and a common-prefix clause
that joins `coregistration` to `coregistered` — and a mutation that makes it exact-only fails six
tests. Eight mutations in all (each branch, the order, the application site, each reason's membership,
the passthrough guard) each fail at least one named test; two of them had silently run against no
tests on the first pass, because zsh does not word-split an unquoted variable, and were rerun.

**The identity gate was derived before it ran.** No stored JSON under `batch_a1_acceptance` carries a
`motion_correction` step, so the expected result against HEAD was 19 identical, and it was. The
negative control against `d31e8b7` was derived as 0 identical, 19 changed — the two papers still
identical after `b5ae9c5` were among the five that `2099d04`'s repaired-span tag moved — and it was.

**The guard's scope, corrected where correction is honest.** Of the five documents that claim the
value-support guard covers more than `base_pipeline`, three got a dated note with the original text
kept — `target_space-design-resolution.md` (its routing conclusion stands without the guard),
`span-resolution-hard-drop.md` (a requirement that was scoped, not withdrawn), and the 0.5.0
re-extraction prereg (an erratum: the agtzidis drop was `resolve_quote`'s). Two are left exactly as
they are, because their conclusions rest on the claim: `target_space-call7-unreachable.md` argues from
its first line that the guard "forbids an absence-evidenced conclusion", and
`target_space-pending-runs.md` concludes binder "cannot score correct" on the same ground. Whether
those conclusions survive — CALL 7 `native_volume` was moved to the inference arm for reasons that may
hold without the guard — is the author's to rule, and editing them would have resolved it by stealth.

**Before the other seven fields get the check, the survey says what it would cost.** Over the 19 stored
results, `target_space` passes on all 12 non-held-out values. Eleven failures elsewhere: four numbers
the whole-token rule cannot match across forms, six synonym or canonical forms whose alias is in the
quote, and **one value absent from its quote outright** — liu_2013's temporal method. The held-out
three: 2 pass, 1 fail, nothing else said. So the honest description, the author's, holds: every
value's quote is found in the paper; for the pipeline name and version the value must also be in its
quote; motion has that check as of today; the seven step fields do not yet.

412 passed / 2 deselected in extractor_mvp by CI's two steps (coverage 83.91%), 235 in the root
package, `ruff format --check` clean in both trees, every touched file through the hooks before
staging. Built and verified before 17:00; committed after it, as instructed.

Commits: `0621d71` (the post-check and its tests), `e066769` (the replay and the DELTA's built note),
`c539f4e` (the three document corrections), `1aa90b5` (the step-field survey). This entry is committed
after them.

## 2026-10-26 (evening)

**The quote-support check now covers every targeted field, and on the stored record it demotes
nothing.** The author ruled (b) for the five Literal fields — supported means an alias of the returned
value, taken whole, is in the repaired quote — because the prompt asks the model for canonical tokens
and a value-in-quote test rejects correct extractions: 7 or 8 of the 32 stored values, the survey's
own mistake on liu_2013 made general. Numbers are digit-exact (equal as numbers, no tolerance; "3" and
"3.0" are one number). Motion keeps (a), its value being free text, with its matcher tightened to
digit-exact in the same change; the motion replay is unchanged, 0 of 160 resolved draws moved.
`quote_support.py` holds the matcher and the check; `_process_field` applies it at the Extracted return
on the text the resolver located (`extractor.py:601-606`); `value_unsupported_by_quote` is in the
unverifiable set and both render tables, so a demoted row reads *examined; could not verify*.

**The temporal field finally has the table build 2 §4c proposed.** `TS_METHOD_SYNONYMS`, seeded from
§4c's five phrasings (the ellipsis form split into its halves) plus z-scored / z-scoring stems for
Cho's wording, used by the check only: it is not in `SYNONYMS_BY_FIELD`, because that map is keyed on
the bare id `method` that two fields share and because the author's condition was that resolution
and raw outputs stay put. liu_2013's temporal method — the survey's one "absent", the field's
positive case, the miss build 3 calls the worse failure — passes on `temporally normalized`, which
the resolver's normaliser exposes by repairing the line-break hyphen in the stored span. **Replay over
the 19 stored results: 0 demotions**, 3 held-out values counted and not listed; which alias carries
each cell is in `docs/findings/step-field-support-replay.md`, offsets only.

**Three decisions inside ruling 1 were mine, and the DELTA says so.** `other` has no aliases and passes
through — a recorded limit, not a hole the check claims. An underspecified family term may match the
*start* of a longer identifier in the quote ("MNI152" against "MNI152NLin6Asym"), the safe direction;
the reverse never. An unrecognized value is its own only alias, which turns one 0.5.0 fixture around:
a free-text value absent from its quote is now demoted with the new reason and the raw value kept on
the diagnostic, never coerced and never `value_not_in_literal`. Two fixtures in
`test_temporal_standardization_routing.py` carry dated notes. **Aliases are never split** into
first-use variants: the mutation that splits them fails five tests, and the one that lets "MNI152 (FSL)"
yield a bare "MNI152" would have let a quote saying only MNI152 support the specific template.

**A matcher I had to fix twice before it was right.** The prefix clause that joined `mni152` to
`mni152nlin6asym` also joined `mode` to `model`; it is gone, and word forms now match only when both
tokens shed a suffix and their stems agree to within a character. And the suffix list stripped "es"
off "images" to leave "imag"; "es" is now an ending only after a sibilant. Both caught by tests
written before the fix, which is the order that catches them.

**Mutations and the gate.** Five mutations, each failing named tests with the sources restored after:
an alias removed demotes poldrack's convention cell 25523–25671; aliases split, 5 failures; a numeric
tolerance, 3; the temporal table emptied demotes liu_2013's 4733–4884, 6 failures; the digit rule
removed, 9, the motion leak regression among them. One mutation first ran against a stale anchor and
reported nothing — the same silence-as-success shape as yesterday's unsplit variable — and was rerun
against the current text. Identity gate against HEAD derived as 19 identical (the gate re-renders
stored JSONs, the check runs at extraction, 0 stored JSONs carry the new reason) and measured 19
identical; negative control against `d31e8b7` 0 identical, 19 changed, as derived.

**CALL 7 does not conflict with the FSL alias; CALL 2 might.** CALL 7 decides which volumetric state the
timeseries reaches and says nothing about how a named template resolves to a token. The rule the alias
at `synonym_resolver.py:38` touches is CALL 2 — "a tool-generic MNI reference is family_specified" —
under whose wording the phrase form "FSL MNI152" would be family-level while the resolver returns the
specific template; the file-form aliases are CALL 2's oconnor case and do not conflict. Open, for the
author, with the fact that `TargetSpace` has no less specific MNI152 token: a family-level value is
represented today as `resolution="underspecified"` with no member.

**The two documents left unedited this morning got their notes.** The guard they credited never
reached `target_space`; the claim held in the data (every stored value backed by its own quote) and
holds by design from this commit, citing `quote_support.py:194` and `extractor.py:601-606`. Original
text kept.

447 passed / 2 deselected in extractor_mvp by CI's two steps (coverage 84.14%), 235 in the root
package; hooks and `ruff format --check` clean on every touched file before staging. Built and verified
before 17:00; committed after it.

Commits: `78bd90c` (the check, the table, the tightened matcher, the tests), `65068b2` (the replay, its
findings, the DELTA's rulings and built note), `2e7fba4` (the two notes). This entry is committed after
them.

## 2026-10-26 (night)

**Ratified, removed, drafted, built — and not run.** Four things landed after the evening entry, in
that order, all under the rule that nothing is staged before 17:00.

**The three build decisions are ratified and a rule for mutations is on record.** `other` passes
through (nothing to test against); a family term may match the start of a longer identifier and never
the reverse; a free-text value must appear in its quote as motion's does. And: a mutation counts only
once its diff is shown non-empty before the run — written down because the split-alias mutation had
reported a pass against a stale anchor the day it was run.

**The FSL MNI152 phrase aliases are gone, at no cost.** The facts gathered first (§7 of the step-field
DELTA): no committed `target_space` cell in the stored results or in either prediction vintage had ever
resolved through "FSL MNI152", "FSL's MNI152" or "MNI152 (FSL)"; neither vintage contains an
`MNI152NLin6Asym` at all; only two tests pinned the phrase; the KB cannot carry "FSL ships NLin6Asym"
today (`recognize` matches pipeline documents only, `kb/tools` is empty and unread, the
dependent-defaults path is pipeline- and version-keyed); and `other` appears in 0 cells anywhere. The
author ruled: a tool-generic MNI reference is family-level per CALL 2, the template FSL ships is a
tool fact for the inference arm, file forms stay. The phrase now resolves `underspecified` through its
`MNI152` token; the replay over the 19 stored results changes 0 cells; the KB work is backlog. One side
note kept for the target_space stanza: oconnor names the template *file* and the model returned the
bare family in both vintages, so the file-form aliases have never fired either.

**Protocol v1.7 — CALL 11, the deferral line, rule A.** Drafted from the author's rule and ratified by
the commit: under a citation, naming the operation with none of the four details (algorithm,
transform type, reference image, cost function) defers; stating any one is `described_only`, whatever
is cited; citing nothing and binding no tool is `described_only` on the paper's own assertion. Checked
against CALL 2a (subsumed; its cole clause is stale on another ground), CALL 6 (no conflict), CALL 7
(narrowed, as instructed; its agtzidis bullet still says `named_tool`, stale since v1.6) and CALL 10
(one worked-case row superseded: liu_2013 → `deferred`). The workbook changes — liu_2013's method, a
pass over the other six deferred rows — are the author's, after this commit.

**Stanza version 3, built from v1.7 and not from any paper, with option (c).** STEP 4 carries CALL 11
as ordered steps; STEP 5 sets a new response-model field, `motion_correction_binding`, required on an
extracted draw and forbidden otherwise, so the model states the CALL 1 binding itself and a missing or
stray binding is a reask the recorder counts. The frozen heuristic keeps running as the independent
control; the projection carries both and counts disagreements, and the old projections still
regenerate byte-for-byte. Pinned `ea7b0084…` with a dated note; `56bc6305…` and `378a294f…` retained.
Amendment 7 pre-declares the seven papers at K=10 — poldrack and liu_2013 `deferred`, the first test of
whether that state is reachable after 0 of 180 draws — and supersedes ruling 4. Identity gate derived
as 19 identical and measured so; negative control 0 identical, 19 changed. One motion call per paper at
temperature 0.0, asserted by the existing counter tests. 449 passed in extractor_mvp, 235 root, hooks
and format clean. The author reviewed the stanza and said run.

**Before the run, two edits the review asked for.** The three stale protocol lines — CALL 2a's cole
clause, CALL 7's "`named_tool` stands" for agtzidis, CALL 10's liu_2013 row — carry dated supersession
notes with the original text kept. And Amendment 7 pre-declares one risk rather than fixing it:
poldrack's session-to-session registration sentence is EPI-to-EPI and names a reference, so detail (c)
might read it as a stated reference image; if so, the next iteration scopes (c) to within-run. It also
logs, not fixes, that STEP 1 folds a stated negative into `missing` while COBIDAS counts it as a report.

**The run: `deferred` is reachable.** 70 draws, 0 reasks (the binding was set correctly on the first
completion every time), 0 errors, manifest gated. liu_2013 returned `deferred` to the FCP scripts on 10
of 10 — the first `deferred` in 250 draws across every vintage — matching the pending relabel and
mismatching the HEAD label, both pre-declared. ciric `MCFLIRT` ×10 with the ESTIMATE span; power and
agtzidis `described_only` ×10 with no `SPM12` anywhere (agtzidis's spans all failed on the corrupt
clause, the recorded exclusion); derosa `ICA-AROMA` ×10 with the model binding it `named_tool`, routed
by the check on every draw. **poldrack stayed `described_only` ×10, and not through the pre-declared
risk**: every draw quoted the realignment sentence itself, which states none of CALL 11's four details.
The model applied the deferral step to liu_2013 and not to poldrack; the visible difference is a
pipeline named in the passage against a numbered citation, recorded for the next iteration and not
fixed. binder's `AFNI` returned (6 of 10) as it had under `378a`, and the value-in-quote check demoted
all six. Option (c) against the frozen heuristic over the 60 extracted draws: 58 agree, 0 disagree, 2
the heuristic cannot class. Counts only, in `docs/findings/motion-probe-v3-results.md` and a projection
that carries `model_state` and `model_vs_heuristic` and no paper text.

**Also from the facts pass, for the record:** the two documents the morning had left unedited got
their notes this evening; the `other` passthrough has nothing to catch on the record (0 cells); and
the FSL MNI152 phrase alias, removed, had never carried a committed cell.

**After the run, the author's relabel and the derived counts.** liu_2013's method went to `deferred` in
the workbook — the author's edit, verified on disk by hash before staging — and protocol v1.7.1
re-derives §7's co-adjudication list from the Notes flags by script rather than transcribing it: 14
flagged, overlap with CALL 10's seven now five, union 16 of 19 unchanged, clean three unchanged, all
reproduced by the script and asserted before the text was written. The author's pass over the six
other deferred rows found all six staying `deferred` under CALL 11 and three citation shapes the
stanza does not reach — a numbered citation (poldrack, the only one in the probe set), a wholesale
deferral with no operation named (braun, viduarre; STEP 1 returns missing by construction), and a
named-but-uncited pipeline (vanderwal) — held, with the version-4 stanza, for the author's call.

Commits: `18bbd25` (the DELTA's ratification and facts), `884810f` (the alias), `25d28c1` (protocol
v1.7), `af09dcb` (version 3 and its pin), `ef56453` (Amendment 7), `a678562` (the run's findings and
projection), `043ed08` (the author's liu_2013 relabel, alone), `c76716d` (protocol v1.7.1). This entry is
committed after them.

## 2026-10-26 (late night)

**Erratum, one line.** The subject of `9e7f206` says "stanza version 3 built and not run"; the entry
it carries records the run. The subject was written before the author said run and was not updated.

**Three deferral shapes joined the probe, and version 4 reached all three.** Amendment 8 (`fef37a7`),
written before any edit, added braun_2015, viduarre_2017 and vanderwal_2016 for the shapes the
version-3 run and the author's label pass found the stanza could not reach: a wholesale deferral with
no operation named (CALL 6's case) and a named, uncited pipeline. All three are co-adjudicated and
outside CALL 10's seven, so the contaminated union stays 16 of 19 and the clean three are untouched;
they are fitted from this version, and the record says so. Version 4 (`590c790`) is three general
edits from CALL 6 and CALL 11, none naming a paper: citation forms (author-year, a bare number the
text layer attaches to a word, a named pipeline as a target with or without a reference); the
wholesale branch when STEP 1 keeps no passage; "or a named pipeline" in STEP 4's trigger — and one
sentence the author kept on review, that a toolbox named as governing the analysis is not a
pipeline, drawn from CALL 1 v1.1, without which SPM12 and the FSL suite would have become candidate
targets. The refusal message's stale "six probe papers" now counts the table. Pinned `b0093774…`,
`ea7b0084…` retained.

**The run: 100 draws, 0 reasks, 0 errors, manifest gated.** braun deferred ×10 to refs 47 and 48
through the wholesale branch; viduarre deferred ×10 to Glasser et al., nothing for the check to
route; vanderwal deferred ×10 to C-PAC as a named pipeline, and the pre-declared ANTs risk did not
occur. Of the seven regression papers, four did not move (power, derosa, agtzidis, ciric), binder's
`AFNI` carry vanished on this vintage (0 of 10 after 6), **liu_2013 lost three draws to
`described_only`** on the operation sentence — the lesson of 2026-10-22 again, and why regression
runs on all ten — and **poldrack did not move**: edit (a) did not reach it. Its shape is now
narrower than "numbered citation": a bare number on an *unnamed* pipeline beside an operation
sentence STEP 1 keeps, where braun's and viduarre's numbers sit on wholesale deferrals with no
competing passage. Held for the author, with the question whether liu_2013's three draws are
version 4's cost or the day's. Model binding against the heuristic over 63 extracted draws: 61
agree, 0 disagree, 2 the heuristic cannot class. Findings and projection in `d8cf3ba`; counts only, no
paper text.

**The author's second liu_2013 edit**, committed alone in the commit that follows this entry: `method_value` set to the pipeline
name as the other deferred rows carry it, bullets 2–7 deferred under CALL 7's bullet-level default
with none stated in-paper, a dated note superseding the "pending" one with the original kept. All
eight deferred rows now follow one pattern; poldrack keeps its in-paper overrides. §7's list is
unchanged, so no protocol edit.

Commits: `fef37a7` (Amendment 8), `590c790` (version 4), `d8cf3ba` (the run's findings and projection),
then this entry, then the workbook alone after it, as the author ordered the sequence.

---

## 2026-10-26 (late night, second sitting)

**Amendment 9 and version 5 (`60dc817`, `2f0fe2e`).** The amendment, written before the edit, set a
same-day A/B of version 5 against version 4 on all ten papers at K=10 per arm, with an adoption rule:
version 5 is adopted if poldrack defers to ref 45 on at least 6 of 10 and no other paper loses more
than 2 matching draws against its same-day version-4 arm; otherwise version 4 freezes. Version 5 is
one general edit in STEP 4 — a kept passage is read with the sentence that introduces its procedure
set, whose citation or pipeline, named or unnamed, governs the operation sentences that follow —
pinned `fb5735fb…` with `b0093774…` retained.

**The A/B: 200 draws, 23:15:50–23:41:25 UTC, both gates passed before any record was read.** The
version-4 arm ran from a detached worktree at `d1292f6` with that commit's recorder, the version-5 arm
from the working tree; one interpreter, the import check done before the run; the worktree removed
after. **Version 5 was not adopted.** poldrack deferred on 3 of 10 — the first draws ever to defer this
paper, and half the pre-declared threshold. The second clause was not breached and is reported because
the rule names it: liu_2013 5 → 10, poldrack 0 → 3, binder 6 → 8 by state-map row (10 → 8 by the
model's own state, after 2 draws ended in error at the binding validator following 7 reasks — the one
paper to reask on either arm; version 4 today had none), every other paper 10 → 10. **liu_2013's
version-4 count today was 5 of 10**, neither of the two branches Amendment 9 wrote (10 = variation; 7 =
version 4's cost): a second day, a second count below 10, so the loss recurs under version 4 and is
recorded as the frozen version's cost, not within-run variation. viduarre's target split 6/4 between
its two pre-declared citations under version 5. Model binding against the heuristic: 61 agree / 0
disagree / 4 undecided on the version-4 arm, 55 / 0 / 0 on the version-5 arm. Findings and the two
projections (`b009`, `fb57`; fourteen needles absent from both) in `725dc6a`. Counts only, no paper
text.

**The freeze (`c5bfe6b`).** Version 4 is the frozen stanza under C11:
`b00937747b00f0f7dc46d6e68d54deca95d860e5b6c3b3e03542f07866f43837`. The five version-5 lines were
removed and the constant is version 4 verbatim (its diff against `d1292f6` is comment lines only; the
live hash checked after the edit); the pin returns to `b0093774…` with a dated note; the recorder
carries the value as `_FROZEN_STANZA_SHA256` and refuses to draw under any other hash before building
a client, and writes it into its manifest; a new test holds the three values equal and the refusal
live. Two mutations counted, each diff shown non-empty before its run: the guard call dropped (fails at
a stub client) and the comparison inverted (three of five fail); restored byte-identical. **One
unplanned live draw:** the first run of the dropped-call mutation, before the stub client existed,
let `main` proceed to a real K=1 draw on power_2014, written to pytest's temp directory and nowhere
else; the test was then rewritten so that a missing guard fails at the stub and can never reach the
model. The prereg carries a dated freeze section after Amendment 9: gates, both clauses with counts,
liu_2013's reading, the three guards, and the rule from here on — no stanza change without a new
amendment naming the new hash in the recorder, in the same commit. **Unreached under the frozen
stanza:** poldrack's shape (an unnamed pipeline cited by a bare number in the introducing sentence,
beside an operation sentence STEP 1 keeps), 0 of 10 on both days version 4 ran. Not a shape, a cost:
liu_2013 at 7 then 5 of 10.

**Next, for the author:** the full-corpus motion run — 19 papers under `b0093774…`, the held-out three
entering for the first time — is a design question, not yet pre-registered.

Commits: `60dc817` (Amendment 9), `2f0fe2e` (version 5), `c5bfe6b` (the freeze), `725dc6a` (findings and
projections), then this entry.

---

## 2026-10-27

**The night's work landed this morning under the author's override, in the order the author set.**
Four commits for the eighteen files staged on the night of the 26th: protocol **v1.8** (`f82b2e1`) —
CALL 1 gains an attribution level, `named_tool` = `step` or `package`, the realignment-capable list
frozen with a documented program and a source per entry (AFNI/3dvolreg, FSL/MCFLIRT, SPM/Realign,
ANTs/antsMotionCorr, BrainVoyager; FreeSurfer off it), the pipeline/wrapper rule, seven worked cases
from labels on the record, the v1.6 agtzidis case superseded with a dated note; prereg **Amendment
10** (`f99ef47`) — the freeze of Amendment 9 lifted once for a definitional change, not tuning, and
re-applied to the adopted version; the 13-paper probe set; readings with the level per paper; the
adoption rule; the matcher's **ruling 5** (`76a5f3f`) — a letter-ending value may be followed by a
digit run in the quote, under-claim only, the text layer's citation-number artefact; replay over all
nine recorded runs (550 draws) byte-identical before and after, the step-field replay identical;
and **stanza version 6** (`8592ab8`) — the package rule in STEP 3 and both levels in STEP 5, nothing
else from `b0093774…`; sha256 `8df070da…`, 7,934 characters; the binding literal `named_tool_step` /
`named_tool_package` / `described_only`; the pin and the recorder's constant moved with it, dated at
every citation of the freeze; the projection's `model_attribution` column; the recorder's
`_PROBE_SET` default of thirteen; five mutations with diffs. Two adjustments the author ratified
before the commit: the value is the package name token as written, a separate version staying in
the quote; and clause 1 of the adoption rule covers every `named_tool` paper. binder and power
confirmed `described_only` by the author from their text.

**The workbook, alone (`cd98904`)**: the author's v1.8 edits, staged blob verified at
`894c3bf5…`, 22,355 bytes — column R `attribution`, 17 cells, `co-adjudicated` on cole and gordon;
the held-out three untouched, their R cells pending the author. **Protocol v1.8.1 (`331af0e`)**: §7
and the contamination counts re-derived from the flags by script — 16 flagged, overlap with CALL
10's seven now 7, union 16 of 19 unchanged, clean three unchanged, 0 of 3 held-out rows flagged.

**The version-6 run: 130 draws, 13:39:31–14:04:58 UTC, manifest gated on `8df070da…`, no held-out
id admitted. Version 6 was not adopted.** Clause 1 — every `named_tool` paper returns its level on at
least 8 of 10 — failed on five of six: ciric 10, agtzidis 6 (package on all ten, row 2 on six), cole 4,
gordon 0 (`package` returned on all ten where the label is `step`), mueller 0 (`step` on all ten
where the label is `package`, the package then quoted against the realignment sentence and demoted
by the check on eight), derosa 0 (`ICA-AROMA` as `step` on all ten, routed). Clause 2 was not
breached: no paper lost a draw against its version-4 count, and **liu_2013 went 5 → 10, poldrack 0 →
8** — the unreached shape moved on a majority of draws under edits aimed elsewhere — binder 6 → 8 by
row. The rule is a conjunction: report and stop. The level was right where the sentence structure is
simplest and wrong on both papers where it turns on one sentence; six `named_tool` bindings carried
an operation phrase, the first model-versus-heuristic disagreements on any run (8 of 79 extracted
draws); cole's four package draws were kept under ruling 5. Findings and projection in `ad0e04a`
(53 needles derived from the records, 0 in the CSV). Counts only, no paper text.

**No stanza is frozen by adoption.** The pin and `_FROZEN_STANZA_SHA256` carry `8df070da…` as
Amendment 10's candidate. Held for the author: restore `b0093774…` by amendment, or a version 7 under
a new amendment; and whether the level belongs in the model's output at all or in the scoring map
alone. The full-corpus run waits on that ruling and on the held-out three's R cells.

Commits: `f82b2e1`, `f99ef47`, `76a5f3f`, `8592ab8`, `cd98904`, `331af0e`, `ad0e04a`, then this entry.
All under `ALLOW_WORKHOURS_COMMIT=1`, invoked by the author this morning.

---

## 2026-10-27 (afternoon)

**Version 7, under the author's override (`ALLOW_WORKHOURS_COMMIT=1`, invoked in the message).**
Amendment 11 (`205ddc6`) and the version-7 build (`b7dafd3`) landed first, since the amendment must be
on the record before its run: the attribution level removed from the model's output (the binding
literal `named_tool` / `described_only` again; STEP 3's package rule kept minus any mention of a
level; STEP 5's two `named_tool` bullets both set `named_tool` — a five-hunk diff from version 6,
quoted in the findings), the level derived in code on the processed layer (step iff the quoted
sentence carries one of the frozen heuristic's eleven operation phrases, else package; copied from
the script with a test holding the copy equal) and reported against column R, and the routing
fallback (a routed structured-noise tool whose quote names exactly one listed package yields that
package as the processed value, attribution package, with its own diagnostic reason; replayed over all
ten recorded runs, 680 draws: derosa's 70 routed draws all fall back to FSL, no other paper is
routed). Six mutations with diffs. **The workbook alone (`e624361`)**: sha256 `8cd9cbbb…`, 26,816
bytes, the staged blob verified; column R filled by the author on **2 of the 3 held-out rows** —
tang_2025's R cell is still empty — and no held-out state changed from `named_tool` (cells B, C and R
read by id only; D and Q unread; C kept in the scratchpad, never printed).

**The version-7 run: 130 draws, 16:25:50–16:51:46 UTC, manifest gated on `d353fb47…`, no held-out
id admitted. Version 7 was not adopted.** Clause 1 (every `named_tool` paper returns `named_tool`
with the label's value on at least 8 of 10): ciric 10, agtzidis 10 (up from 6), mueller 10 at the raw
layer (7 of them quoted against the realignment sentence and demoted by the check), derosa 10 at the
processed layer through the fallback — **gordon 7, cole 0** (the package rule never fired on cole: 6
draws deferred to its citation, 4 read the step list in the paper's voice). Clause 2 against the
version-6 counts: **liu_2013 10 → 5, poldrack 8 → 4, cole 4 → 0**, gordon −1, the rest held or gained;
a different day, as the amendment noted. The derived level against column R: 40 agree, 0 disagree, 20
without a level. By the rule as written, **Amendment 12 restores version 4 verbatim and freezes it**
(`dc649da`): the constant's body equal to `c5bfe6b`'s, `b0093774…` checked live, the pin and the
recorder's constant back with dated notes retaining the chain through `8df070da…` and `d353fb47…`;
the processed-layer code stays, since it is not the stanza; **no further iteration before the corpus
run**. Findings and projection in `7f51757` (50 needles derived from the records, 0 in the CSV). 501 passed
(not live), 235 root; hooks clean; identity gate 19 identical against HEAD and the negative control
0 / 19, derived before each run.

**Stopped before the held-out release amendment.** It states that the label checks are done, and they
are not: column R is filled on 2 of the 3 held-out rows. The release constant, the corpus run and its
findings wait on tang_2025's R cell. Counts only; no rates; no paper text.

Commits: `205ddc6`, `b7dafd3`, `e624361`, `dc649da`, `7f51757`, then this entry.

---

## 2026-10-27 (late afternoon) — the corpus run

**The release, under the author's override, after the workbook.** The workbook alone (`bc18447`):
column R filled on 3 of 3 held-out rows by the author, sha256 `350331c8…`, 26,822 bytes, the staged
blob verified; no held-out state changed from `named_tool` (cells B, C and R by id only; D and Q
unread; C in the scratchpad, never printed). Amendment 13 (`8099063`): the stanza frozen at
`b0093774…` by Amendment 12 and the label checks done, citing `bc18447`; `_CORPUS_RUN_LICENCE =
"Amendment 13"` in the same commit with its tests (the exact id admits a held-out paper to a stub
client, any other id or no flag is refused, the default-closed branch kept under test); one
pre-declared error class — agtzidis, cole and mueller expected to mismatch their package-attributed
labels, *package attribution unreached by the frozen stanza*; derosa FSL at the processed layer by
the fallback; gordon reported as found; `scripts/batch_motion_projection.py` with its test.

**The two runs, one session, every manifest gated.** The recorder over all 19 at K=10 (190 draws,
18:53–19:22 UTC; manifest: the hash, the frozen key, the licence, the three admitted) and the batch
into the config's `output_dir` (19:22–19:31 UTC; the launcher's provenance header: HEAD, the live
hash, the config's sha256, exit 0; 19 results, 18 success, liu_2005 `methods_not_found`). Findings
(`3dc1ac4`) by contamination class: **probe thirteen** — all ten draws match on eight (power, binder,
derosa by the fallback, ciric, braun, viduarre, vanderwal, gordon), cole 8 (`AFNI` reached by a
two-sentence quote, the derived level reading `step` against column R's `package` on all 8),
poldrack 5 (the unreached shape on half the draws under version 4, a third day's count), liu_2013 4,
agtzidis 0 and mueller 0 (the pre-declared class). **Co-adjudicated, not probed** — chen, oconnor,
weber: 0 of 10 each, the operation in the paper's own voice on 30 of 30: the poldrack shape with a
named wrapper, recorded as unreached. **The clean three, states and counts only** — 0 of 30 recorder
draws and 0 of 3 batch draws match a clean label; no row-2 draw, so no level to compare; liu_2005's
interleaved text layer named beside its result (`fallback_full_text` in the batch, every recorder
quote unresolved). Raw and processed layers side by side; the demoted-or-routed line: demoted 0,
routed-then-fallback 10 (derosa), routed without fallback 0, unresolved 20. Model vs heuristic 142
agree / 0 disagree / 0 undecided. The batch draw inside the recorder's set on 17 of 19. Identity gate
derived 19 identical and run 19 identical; negative control 0 / 19; the stored acceptance results
untouched. Two projections committed, no text; the batch output untracked, as results/ always has
been. **No corpus-wide rate.** The three clean cells are spent.

Commits: `bc18447`, `8099063`, `3dc1ac4`, then this entry. Under `ALLOW_WORKHOURS_COMMIT=1`, invoked by
the author in the message that started the run.

---

## 2026-10-28 — the inference arm

**Under the author's override, invoked in the message.** The design doc with the author's three
rulings from the corpus run and the seven fork rulings, and the reach pre-declared per paper and per
basis before the build (`79953e4`; the corpus findings carry the rulings). Then the build, each step
with tests and mutations shown:

- **Knowledge base** (`fmri-defaults-kb`, editable here): `6a608f5` — `kb/tools/`, five package
  documents with a realignment program and a source each, the reader (`recognize_tool`,
  `realignment_program`, `listed_package_tokens`), the validator choosing a tools document's
  schema by content; `fd4da34` — `realignment_tool` ranges in the five pipeline documents
  (fMRIPrep and HCP MCFLIRT stable; CCS 3dvolreg script-sourced; C-PAC 3dvolreg in two ranges,
  0.3.x recorded but not stable, 1.x stable; the FCP scripts document new, so `recognize` learns
  it), `get_realignment_tool` and `realignment_tool_over`; `802195e` its DEVLOG; pushed, CI green.
- `bc09a80` — `motion_guard`: the value-in-quote fallback reads the KB's package table (F7, one
  source; derosa's 70 routed draws still fall back to FSL); **ruling 1**, the derived level reads the
  sentence that contains the value token — replayed, the corpus projection re-emitted from the same
  records changes cole's 8 row-2 rows from `step` to `package`, agreeing with column R, and nothing
  else, the version-7 projection byte-identical; the frozen tool-shape rules copied with a test
  holding them equal.
- `b3104a7` — the inference arm: `motion_inference.infer_motion_method` under F1–F4 (the arm proper
  for deferred-to-pipeline and missing; the same inference as a diagnostic on the processed layer for
  `described_only`, the contract untouched; never for a named tool; P at 0.95 or 0.75 on a stable
  range; T at 0.70 from `base_pipeline.name`; a certain pipeline wins, else the package, the loser
  always an alternative), wired at the end of `_resolve_deferrals`, stored by the batch, rendered as
  "tool not stated; AESPA infers X (basis, source)" with identical wording on both paths; F5's flag
  flip with a dated catalog entry. Identity gate derived 19 identical and run 19 identical; negative
  control 0 / 19.
- `f3df35d` — the arm applied to `batch_motion_corpus_v1` as a processed vintage, no model call:
  arm 1 (agtzidis, SPM12 → Realign), diagnostic 5 (liu_2013 by the FCP scripts at 0.95; chen and
  weber at 0.75; mueller by SPM12), never 3, none 7 — vanderwal's conditional fill did not fire (its
  C-PAC range is the 0.3.x one the KB marks not stable) and oconnor's did not (its stated version
  `0.4.0` is not a listed C-PAC release, a KB timeline gap); the clean three 2 of 3 filled,
  filled-or-not only. Fifteen of sixteen as pre-declared.
- `9e146a7` — Amendment 14 and the recorder's `--slice-file` under its own licence; then the run
  (`1bd8308`): liu_2005 on its de-interleaved slice, K=10, gated on the hash, the licence, the paper and
  the slice's sha256 — **every quote resolves** (0 of 10 unresolved against 10 of 10 in the corpus
  run), the label match 0 of 10 on both layers, reported beside the corpus line and never pooled.

Held-out text unread throughout; ids and field states only. 529 passed in extractor_mvp (not live),
234 root (one spec case moved from the unflagged list with a dated note); hooks clean in both repos.
Commits here: `79953e4`, `bc09a80`, `b3104a7`, `f3df35d`, `9e146a7`, `1bd8308`, then this entry.

## 2026-10-28 (evening) — coverage expansion: the eleven uncovered D.3 rows

**What was asked.** Design first, then build, then run, under eight rulings given 2026-10-28 (R1–R8,
recorded verbatim in `docs/design/DESIGN_coverage_expansion.md` §0): extraction for all eleven
mandatory D.3 rows the extractor never examined, in two shared calls with their own pinned prompts;
`performed` first on every step; the four states and the quote through the one span path with the
support check by field type; the structured-noise tools on their own row; a per-row render with a
validation tag; every kind emitted; no labels; the three existing hashes unmoved. Held-out text
unread throughout; the three enter through the model only, their reports read as states and counts.

- `9c5359d` — the design doc: Part A read-only (D.3's own per-row items transcribed from the
  report for the eleven rows, the spec's fields beside them — no class carried `performed`; nine
  D.3 items had no field; `_assemble`'s eight-kind list, the two call sites, the coverage predicate,
  the render sites, the walkers, the pin's three hashes confirmed untouched); Part B under R1–R8,
  with the schema fork recorded (B9: the new fields OPTIONAL so the stored records render
  unchanged, against required-with-migration which would move all 19 reports and fire a latent
  predicate defect on `field_not_in_schema_version`) and the identity gate derived (19 identical).
- `86cba81` — the build. Spec 0.5.2: `performed` first and the D.3 items on the thirteen kinds, the
  closed Literals retyped to `SpecifiedTerm[X]` with a 0.5.1→0.5.2 hop, the examples regenerated,
  the schema exported (the large-file hook raised to 1 MB with a dated note: 523 KB). The calls:
  `coverage_fields.py` (38 + 25 fields with alias tables keyed by dotted id) and
  `coverage_extractor.py` (`TEMPORAL_VOLUME_PROMPT` `9e523824…`, `SPATIAL_PROMPT` `17742cbb…`);
  `_process_field` gains `value_kind` (term, term_list, number, int, bool, text) with the support
  check by type; performed=no makes the parameters `step_not_performed`; `_assemble` emits
  eighteen kinds; the batch records `wall_time_s`; render gains the per-row section with the
  validation tag and the 14-row header, emitted only when a record carries an expanded step. Pin
  test: five hashes, the three old ones asserted as literals. 549 extractor (not live), 234 root;
  hooks clean. **Identity gate** derived 19 identical and run: 19 identical against `9c5359d`
  (the pre-build code); negative control `d31e8b7` 0 identical, 19 changed. **Five mutations**, each
  diff shown non-empty before the run and each file restored after: the performed=no override
  removed (1 test fails), the expanded condition inverted (11), an alias table emptied (1), the
  spatial call skipped (13), the performed_no row state disabled (2).
- The run, `coverage_v1` (`results/batch_coverage_v1`, gitignored): 2026-10-28, 22:26:59–22:47:00
  UTC under `86cba81`, the launcher manifest carrying the five prompt hashes, the config's sha256,
  start, end and exit 0, gated before any record was read; 19 records, 18 success, liu_2005
  `methods_not_found` as before. `f6ffd03` — the findings: every mandatory row targeted on every
  paper; per row over the 16 contaminated papers addressed / performed=no / deferred / unverifiable /
  not reported (the artifact row addressed on 14, smoothing on 10, coregistration on 10; T1 on 5;
  slice timing 5 with 1 stated negative; censoring 3 with 1 stated negative; intensity correction and
  distortion 3 each); the held-out three as 42 row-cells summed (addressed 10, performed=no 2,
  deferred 1, unverifiable 7, not reported 22); 1,008 coverage cells on the sixteen: 175 extracted,
  10 deferred, 738 not stated, 25 behind a stated negative, 38 unsupported by their quote, 22 with an
  unresolved quote; wall time 50–84 s per paper for the four calls, 1,196.85 s over 19 (the corpus
  run's two-call batch took 8 min 35 s of launcher clock against 20 min 1 s). The three reports
  (ciric, chen, poldrack) were pasted in full in the session. Found, not pre-declared: a boolean's
  quote need not be about the step (chen's slice-timing `performed` quotes the de-spiking sentence —
  B3's no-token-check limitation, now observed), an alias miss by underscore spelling, sibling kinds
  listed without their name on one row line, the text layer's unresolved quotes on poldrack (9),
  power (6) and binder (4). Held for the author: the boolean's quote rule; the sibling-kind wording;
  the underscore alias.

No labels and no accuracy figure for the eleven rows; the three existing hashes unmoved; held-out
text unread; ids, states and counts only. 549 passed in extractor_mvp (not live), 234 root; hooks
clean. Commits here: `9c5359d`, `86cba81`, `f6ffd03`, then this entry.

## 2026-10-28 (night) — the six follow-ups, and coverage_v2

**What was asked.** After the coverage_v1 run: ratify the optional-fields fork; then six items in
order, each with tests, mutations and a replay where no model call is needed; then the nineteen
re-run as coverage_v2 with the per-row table beside coverage_v1's. Held-out text unread throughout;
the three enter through the model only, their reports read as states and counts.

- The fork ratified and the six items recorded verbatim in `DESIGN_coverage_expansion.md` B9/B14.
- `3850723` — **item 1**, tier 6 of the span resolver: a `/C<digits>` glyph run matches one quote
  character (the DELTA's wildcard, no claim which glyph), binder's `ª` matches `fi`, a quote symbol
  matches a source letter or digit; at most 3 per quote, unique or nothing, re-verified, named on
  `Span.repairs` (schema 0.5.3, a re-stamp) and rendered "quote matched after source-text repair:
  ×→/C2, ×→/C2". `ﬁ`/`ﬂ` keep folding silently at tier 3. Replay over every stored result and every
  recorded draw: 0 previously-resolved cells changed; 93 contaminated cells moved (agtzidis's
  ×→/C2 on 5 batch cells and 74 draws across nine runs, binder's 4 smoothing cells, poldrack's 2
  scrub cells); 0 on the held-out three. Four mutations: three killed, the re-verification drop
  survived (redundant by construction, kept as tier 5's precedent).
- `3361c1c` — **item 2**: `performed` never deferred (a model validator, a reask; the prompts move
  the deferral to the parameters) and a performed quote must carry a phrase from a frozen per-step
  table (pinned by sha256; four phrases added after the replay on the contaminated sentences,
  declared fitted). Replay: 3 contaminated cells move to unverifiable (power's coregistration and
  intensity correction, weber's nuisance), 8 deferred performed cells the validator now refuses;
  the held-out three 0 and 0.
- `5ba8d04` — **item 3**: underscore, space and hyphen one separator in alias matching (the shared
  seven fields included); "magnetic field inhomogeneit*" on susceptibility_fieldmap; Volterra →
  friston24; detrend takes the highest order the quote names (a diagnostic records the move). The
  replay found one wrong alias and it was removed (bare "surface" had resolved weber's exact member
  `native_surface` to template_surface). Replay: 230 stored terms re-resolve identically; moves:
  chen's underscore item → csf, three Volterra cells → friston24, weber's space → native_surface,
  ciric's detrend linear → quadratic; the held-out three 0 and 0.
- `ec7519a` — **items 4 and 6**: coregistration method = the tool, cost_function = bbr |
  mutual_information | correlation_ratio | other (SPATIAL_PROMPT 4ac7b0cb…; no coregistration cell
  moves on replay); kind-prefixed fields on rows with sibling kinds (re-render replay: 30 Rows lines
  change on the contaminated papers, 4 on the held-out three, 0 reports change outside the section).
- `a3ce6e3` — **item 5**: `multiple_pipelines` with quote and count on both calls, stored beside the
  record and rendered as a header line on the steps section when true; TEMPORAL_VOLUME_PROMPT
  18b47abf…, SPATIAL_PROMPT dd46672b… (every superseded hash retained in the pin with a dated note).
- `90392e4` the coverage_v2 config; the re-render script made arm-safe for the gate.
- `44c60db` — the re-render script passes `multiple_pipelines` only when the stored record carries
  it, so the identity gate's `--against` arm (which predates the keyword) keeps working: 19 identical
  against `da7fe97`, 0 of 19 against `d31e8b7`.
- The run, `coverage_v2` (`results/batch_coverage_v2`, gitignored): 2026-10-29, 00:09:38–00:30:18
  UTC, the manifest with the five prompt hashes, the phrase table's hash, the config's sha256, exit
  0. **18 records of 19: ciric_2017 `extraction_failed`** — `brain_extraction_performed` came back
  deferred on the first completion and both reasks, instructor raised, the batch recorded the
  failure. The validator's cost on this day; ciric not re-run; held for the author (coerce with a
  diagnostic, or a larger reask budget). `47788b4` — the findings, the per-row table over the 15
  contaminated papers BESIDE coverage_v1's 16, never merged: Intersubject registration 11 → 13 and
  Motion correction not-reported 1 → 0 (agtzidis's ×→/C2 spans resolve), Brain extraction deferred
  3 → 1, Intensity correction 3 → 1 (power's normalization sentence unverifiable under the phrase
  rule), Software unverifiable 0 → 2 (the shared call's own movement); eleven repaired spans on the
  contaminated papers (agtzidis 5, binder 4, poldrack 2 — including "<" as "o", twice), 0 on the
  held-out three; `multiple_pipelines` yes on liu_2013 and weber (counts not stated); wall time
  1,196.85 → 1,145.82 s over the recorded papers. The chen and poldrack reports were pasted in full
  in the session; ciric has no report.

Held-out text unread throughout; ids, states and counts only. 572 passed in extractor_mvp (not
live), 234 root; hooks clean. Commits here: `3850723`, `3361c1c`, `5ba8d04`, `ec7519a`, `a3ce6e3`,
`90392e4`, `44c60db`, `47788b4`, then this entry.

## 2026-10-29 — the validator bug, the repaired-text check, ciric re-drawn; two unseen papers

**What was asked.** The author named two problems in coverage_v2: the never-deferred validator (a
reask) cost ciric_2017 its whole report — "A rule about one field should never be able to remove a
paper's entire report" — and the number check read the unrepaired text, so poldrack's ">0.25"
(printed "40.25") failed. Also a correction to Claude Code's reading: chen's slice-timing
`performed` was right; the report shows only the start of the quote. Then: run `aespa-report` on
papers the tool has never seen and read the reports.

- `5af8be9` — `performed` deferred is a post-check on the processed layer (`performed_cannot_defer`,
  unverifiable, the deferral kept as a diagnostic, nothing sent back to the model); the support
  check reads the model's quote when tier 6 located the span; three mutations killed. Replay over
  every stored result: poldrack's v2 `scrub.threshold` moves (>→4); ciric's v1 distortion source
  moves through the earlier alias fix; 0 held-out; 11 repaired cells still supported. ciric_2017
  re-drawn alone under the coverage_v2 hashes (refused otherwise) into `batch_coverage_v2`, recorded
  as a re-draw after a code fix (`redraw_ciric_manifest.json`, a `redraw` block; the summary keeps
  the first draw's failure): success, 85 s; the v2 table regenerated over 16 in the findings
  addendum. The other 18 v2 records were drawn before the fixes and are not re-processed.
- `fec812b` — two unseen papers (Gracia-Tabuenca 2024, Shen 2013) through `aespa-report`, read against
  each methods text: eight things wrong, ranked — no temporal filtering, a template step order
  labelled as the paper's, structural sentences filling functional fields, task-GLM covariates read
  as preprocessing, a phrase-table miss ("orthogonalized"), the Software row blind to FreeSurfer v5.3
  and BioImage Suite, two over-resolutions, the multi-pipeline warning. The author's caveat: a model
  of the same family reading two papers is a bug list, not a measurement.

Held-out text unread. 573 passed in extractor_mvp (not live), 234 root; hooks clean. Commits here:
`5af8be9`, `fec812b`, then this entry.

## 2026-10-29 (afternoon) — report v2: a looser format and a checking pass; coverage_v3

**What was asked.** The author ratified `DESIGN_report_v2.md` with all eleven forks as recommended, F2
included ("leave the shared prompt alone and let the verifier flag those cases"), and ordered the
build in six steps, each with tests, mutations and a replay where no model call is needed; then
coverage_v3 on the 16 contaminated papers and the two unseen papers, with the unseen papers'
verifier verdicts withheld until the author confirms their own reading is recorded.

- `edaea4c` — the design, with the ratification recorded.
- `d888930` — schema 0.6.0: six fields become lists, a lift hop; replay 19 identical on three vintages.
- `b131c01` — `software_mentions` and the Software row over every named software ("partially reported").
- `4edbf49` — temporal filtering on call T, beyond COBIDAS; the band never trips the spec's validator;
  the KB held off the band (F1a).
- `708c37a` — the scope paragraph in both coverage prompts.
- `a9484da` — step order from the paper (every sentence must resolve), else the template, said so.
- `6560bfb` — the checking pass: one more call; supported / wrong / missed with a quote-checked sentence;
  wrong demotes to a flag, never replaces; it can never fail a paper; multiple_pipelines moved here;
  software not used for preprocessing shown, not counted. Identity gate 19 identical against HEAD,
  0 of 19 against d31e8b7. Mutations across the six steps: 14, every one killed.
- `03fa079` — coverage_v3 (2026-10-29 14:44:57–15:30:42 UTC, the staged build, tree `1e46ed66`): 18 of 18
  success; the Software row partially reported on 5 of 16; checking pass on the 16 — supported 1,164,
  wrong 89, missed 47, unverified 12, unvalidated; chen's slice timing supported (right); poldrack's
  threshold fixed live; ciric's multi-pipeline answer still yes. Wall time 93–291 s per paper (the
  checking pass 37–210 s of it). The unseen papers' reports were shown with the checking pass hidden;
  their verdicts are withheld here.

Committed after 17:00 ET as one commit per step from tree snapshots taken as each step passed (the
commit hook blocks 09:00–17:00). Held-out text unread; the held-out three not run. 590 passed in
extractor_mvp (not live), 235 root; hooks clean. Commits here: `edaea4c`–`03fa079`, then this entry.

## 2026-11-02 — the author's reading of the two unseen papers; the checking pass opened; six queued fixes

**What was asked.** The author recorded their reading of Gracia-Tabuenca 2024 and Shen 2013 as the
answer key, written before seeing the checking pass, and asked for it verbatim in the findings; then
both papers' checking-pass verdicts and a three-way comparison by counts (checking pass, Claude's
review, the author's); then six queued fixes, each with tests and a replay, no model calls.

- `82d3c39` — the six fixes. Software version "major only" for a fused SPM major version (COBIDAS §4.3,
  still not a reported version); the scope rule applied to `software_mentions` (SPATIAL_PROMPT
  `697c868b…` → `3c8d604b…`, dated note, not yet drawn); "orthogonalized" and "regressed out" in the
  frozen phrase table, declared fitted to shen_2013 (`02acd07d…` → `f77f032b…`); an operation word is
  not a convention value (new unverifiable reason `operation_word_not_value`); one band format; the
  Software header label on the partial segment. Mutations: 9, every one killed. Replays: the phrase
  table moves 1 stored cell (shen's nuisance `performed`; 0 under the old table); the operation-word
  check moves gracia-tabuenca and weber on v3; the scope rule's target is 58 of 98 v3 mentions.
  Identity gate derived before each run: 19 identical against HEAD on the acceptance batch and on
  coverage_v2, 0 of 19 against `d31e8b7`, coverage_v3 16 changed with binder and viduarre identical,
  every changed line one of the four intended kinds.
- `d81ffe2` — findings: the author's reading verbatim; the checking-pass verdicts on both papers; the
  comparison. Of the key's 8 wrong-or-missed items the checking pass caught 4 and Claude's 2026-10-29
  review 5, 2 by both, 1 by neither; Claude's review contradicted the key once (FreeSurfer in the
  Software row); the checking pass disputed Shen's order once and flagged 6 fields the key does not
  mention. Counts only, no rate.

Committed after 17:00 ET. Held-out text unread; the held-out three not run. 594 passed in extractor_mvp
(not live), 235 root; hooks clean. Commits here: `82d3c39`, `d81ffe2`, then this entry.

## 2026-11-02 (evening) — the scope rule restated; the checking pass's `unplaced` list; coverage_v4

**What was asked.** The author restated the scope rule: structural steps that feed the fMRI analysis
are in (brain extraction, segmentation for masks or regressors, bias-field correction, the
structural registration target), and structural-only analyses and first-level covariates are out,
citing D.3's "For structural images". It applies to both coverage prompts and the software list. The
checking pass gains an `unplaced` list. Then coverage_v4 on the 16 contaminated papers and the two
unseen ones, the key against v4, and a check that Hagler_2019.pdf exists. Commits were allowed in
working hours by the author for this set.

- `a3908c3` — the build. Three prompt hashes re-pinned with dated notes (T `a9230438…`, S
  `8b54be37…`, V `f078f100…`). The checking pass's own scope paragraph and software question were
  restated to the same rule, Claude's call, said so in the findings. 4 mutations, every one killed;
  identity gate 19/19/18 identical against HEAD, 0 of 19 against `d31e8b7`, derived before running.
- `4b125d7` — coverage_v4 (21:25:51–22:10:26 UTC, HEAD `a3908c3`), 18 of 18 success. The structural rows
  move toward reported or deferred: segmentation reported 6 → 9, braun_2015 deferred on eight rows.
  The checking pass on the 16: supported 1,152, wrong 75, missed 69, unverified 9, unplaced 42 (every
  sentence resolved), unvalidated. Against the key: Shen's SPM5 and nuisance `performed` fixed;
  Gracia-Tabuenca's FreeSurfer still counted in the Software row; its sMRI intensity correction and
  registration are now supported under the restated rule, which the key calls wrong (a ruling for
  the author). `unplaced` lists the motion filter and the FD 0.2 mm rest rule but not Shen's six
  motion parameters. First-level covariates refilled two Gracia-Tabuenca fields, both flagged. Wall
  time 93–269 s per paper, 2,670.9 s for all 18. Hagler_2019.pdf: present, 3,382,421 bytes, not opened.

Held-out text unread; the held-out three not run. 596 passed in extractor_mvp (not live), 235 root;
hooks clean. Commits here: `a3908c3`, `4b125d7`, then this entry.

## 2026-11-03 — the author's rulings on the Software row and the order verdict; the citation-hop design

**What was asked.** The author ruled on 2026-11-02: Gracia-Tabuenca's sMRI sentence feeds the fMRI
analysis (its ROIs come from the FreeSurfer segmentation, and ABCD registers the fMRI through the
T1), so the key is revised beside its original lines; the Software row is addressed only when every
named in-scope software has an exact version, a deferral renders "deferred to <ref>; version not
reported in this paper" with the violation kept, and FreeSurfer "5.3" is partial; an order verdict
proposing the current order is dropped in code; and the coverage prompts get one generic
first-level covariate example. Then a design for the citation hop, no model calls.

- `b4aad5b`: the rulings in code. T `c043aa86…` and S `87cf358d…` re-pinned with dated notes; the
  checking pass's prompt unchanged. The gate script now passes the stored checking-pass record,
  which it had never done, so no checking-pass content was under the gate from coverage_v3 on. Six
  mutations, each killed. Identity gate, derived before running: a1 17/2, v2 17/2, v3 5/13, v4
  8/10, the derived ids exactly; the first run without the checking-pass record disagreed with the
  derivation, which is how the gap was found. Negative control against `d31e8b7`: 0 of 19.
- `90dba8d`: the key revision; coverage_v4 re-rendered with no model calls (HEAD reproduces all
  18 stored reports; the working tree changes 10). Gracia-Tabuenca's Software row now reads partial
  with the Hagler deferral and the violation in place, which matches the revised key; Shen's order
  objection is dropped. weber_2024's "FreeSurfer v5.1" was missed by the first version of the rule
  and fixed before staging.
- `edc8b34`: `DESIGN_citation_hop.md`. The existing one-hop resolver has never run on a stored
  vintage (its cache folder resolves to `extractor_mvp/configs/citation_cache`, which does not
  exist) and is to be retired for paper targets. mueller_2021 records no deferral in v3 or v4, so
  the hop does not fire on it.

Tests: 601 extractor (not live), 235 root; hooks clean. Commits allowed in working hours by the author
for this set. Commits here: `b4aad5b`, `90dba8d`, `edc8b34`, then this entry.

## 2026-11-03 (afternoon) — the citation hop, case one, against the author's key

**What was asked.** The author recorded a co-adjudicated key for case one (gracia-tabuenca_2024 ->
Hagler et al. (2019)) and asked for the hop's values compared field by field; fork A widened to ask
the tool for a row the citing paper reports without one; the checking-pass retry fixed and the
data-release field built; the released-derivatives state designed; and KB backlog items for release
documentation and tool facts.

- `c7618ce`: the hop as built in the morning (values withheld then). Fork E retires the one-hop
  resolver for paper targets.
- `7f349ad`: the second round. Against the key, the first draw's 23 fields: agree 19, differ 1,
  hop-only 0, key-only 3; software, 5 entries: agree 2, hop-only 2, key-only 1. The three key-only
  fields failed their quote checks because call S quoted Hagler's dMRI and sMRI sentences; the
  checks held. The retry's cause, now on record: the checking pass copied a curly-quoted "drop-out"
  as straight unescaped quotes into its JSON. Replacing straight quotes only did not stop it (two
  draws retried at the same place); replacing every double quote one for one did, on one draw.
  Re-run of record: 4 calls, 110.9 s, $0.3559; the motion tool (AFNI 3dvolreg) and both of the
  citing paper's releases agree with the key, the intensity tool and Hagler's described releases
  differ. Fourteen mutations, three survived first and were killed after their tests were fixed.
  Identity gate, derived first: a1 19, v2 19, v3 18, v4 18 identical; control `d31e8b7` 0 of 19.
  The key is copied into `docs/findings/keys/hop1_case_key.txt` (one change: a final newline added
  by the end-of-file hook).

Tests: 623 extractor (not live), 235 root; hooks clean. Commits allowed in working hours by the
author for this set. Commits here: `c7618ce`, `7f349ad`, then this entry.

## 2026-11-03 (evening) — the hop scoped to Hagler's fMRI sections; the checking pass in tool-calling mode, measured

**What was asked.** Scope the hop's field calls to the cited paper's fMRI sections, with offsets, and
re-draw case one against the key; then the author's correction: every section whose heading names
fMRI, dMRI and sMRI excluded, and the software list from the whole paper keeping a tool only when
its quoted use is fMRI processing or feeds it. Two deterministic rules (a rigid transform makes the
nonlinear type not applicable; release ranges parse as ranges). Why distortion_correction.method
misses. Fork G decided (G1, design recorded, built after case one is stable). The instructor mode
checked, and the checking pass's retries measured on the 18 coverage papers in JSON and tool-calling
mode. One key copy, `docs/findings/keys/hop1_case_key.txt`.

- `d1aaf73`: `find_fmri_sections`; call SW for the software list with each tool's fMRI use quote,
  kept only when that quote is in the fMRI sections and names the tool; call RD for the releases the
  cited paper describes; `apply_rules` (`rigid_no_nonlinear`, beside the record); `parse_release`;
  `CallMeter.client("tools")`; `scripts/measure_checking_pass_retries.py`. Addendum re-pinned with
  dated notes; `CITED_RELEASE_PROMPT` pinned. A slicer bug was found by a red mutation baseline
  (each heading pattern took only its first match), fixed, and the mutation round re-run.
- `ca9aa88`: against the key, the draw of record (13:39 ET, $0.4122): fields 23, agree 22, key-only 1
  (the first draw: 19, differ 1, key-only 3); software 3 entries, agree 1 (AFNI), key-only 2
  (FreeSurfer, extracted with 5.3 but its use quote was the sMRI sentence; mri_vol2surf, not named).
  The software list did not recover. distortion_correction.method: a value-support miss in every
  draw, the model returning the field's tool names ("topup, gradunwarp" or "gradunwarp") for a quote
  that names neither; a verbatim value passes the same check. MMPS's quote resolves in §2.1 Overview,
  not in the fMRI sections. Retries: JSON 1 of 18 papers (liu_2013, the same unescaped-quote JSON
  failure as case one), tool calling 0 of 18, one draw each; tool calling proposed, not switched.
  Fork G and both rounds as built in `DESIGN_citation_hop.md`.

Model calls this round: case one drawn five times ($0.2226, $0.4191, $0.4199, $0.4099, $0.4122) and
the retry measurement ($3.4154 JSON, $2.9974 tool calling). Tests: 635 extractor (not live), 235 root;
hooks clean. Identity gate, derived before each run: a1 19, v2 19, v3 18, v4 18 identical; control
`d31e8b7` 0 of 19. Commits allowed in working hours by the author for this set. Commits here: `d1aaf73`, `ca9aa88`, then this entry.

## 2026-11-03 (late evening) — schema 0.6.1, the KB software scan, tool calling; case two

**What was asked.** The distortion method as a family with aliases, separate from the tool field,
re-pinned; the software list from a deterministic scan of the cited and citing paper for KB tool
names with one scoped question per mention, MMPS added to `kb/tools` with Hagler as the source and
the key's MMPS line corrected, dated; every client in tool-calling mode as a new vintage; case one
re-drawn; case two (poldrack_2015 -> ref 45, Power et al. 2014) with its motion answer compared to
power_2014's label and nothing else shown.

- `665b81d`: schema 0.6.1 (additive; stored 0.6.0 records re-stamp unchanged), `software_scan.py`,
  `INSTRUCTOR_MODE = "tools"`. In the KB repo: `1a3a057` (MMPS), `1596cc1` (its DEVLOG).
- `ca5d746`: case one, fields 22 of 23 agree (the distortion method now fails on the model's "other",
  which no quote can support); software agree 1 (AFNI), key-only 3 (MMPS answered "unclear"; FreeSurfer
  and mri_vol2surf are not in the KB). Case two: reference 45 resolved to Power_2014.pdf (no DOI on
  the entry); the hop returned "rigid body realignment" as the tool, quoting the label's sentence;
  the label is described_only: differ. Proposed, not built: the motion arm's tool-shape test on the
  hop's tool answer.

Model calls: case one /bin/zsh.4188, case two /bin/zsh.2045; no retry in either under tool calling. Tests: 649
extractor (not live), 236 root, 103 KB; hooks clean; every mutation killed (two after test fixes).
Identity gate, derived before each run: a1 19, v2 19, v3 18, v4 18 identical; control 0 of 19.
Commits allowed in working hours by the author for this set. Commits here: `665b81d`, `ca5d746`, then this
entry.

## 2026-11-03 (late evening) — tool shape, the distortion families, FreeSurfer in the KB; FREEZE

**What was asked.** The hop's tool answers through the first hop's tool-shape test, case two
re-rendered with the motion line only; the distortion family gradient_nonlinearity_correction and
"other" carrying the paper's phrase, call S re-pinned, case one re-drawn; the KB realignment program
optional and FreeSurfer added with sources, an "unclear" software answer shown unverified; then a
freeze.

- ``: schema 0.6.2 (additive), the tool-shape render, other's phrase, unverified software, the
  package basis for a package without realignment; CI pins the KB at `3c2427e`. In the KB repo:
  `a36477e` (FreeSurfer, the optional block) and `3c2427e` (its DEVLOG).
- `249e5b2`: case one, fields 23 of 23 agree; software agree 3 (AFNI, FreeSurfer 5.3, MMPS shown
  unverified), hop-only 1 (FSL, unverified), key-only 1 (mri_vol2surf, a program the package list
  does not name). Case two's motion line now reads "the cited paper describes the method without
  naming a tool: rigid body realignment", matching power_2014's label.

Model calls: case one /bin/zsh.5392 (no retry); case two re-rendered with none. Tests: 655 extractor (not
live), 237 root, 105 KB; hooks clean; every mutation killed. Identity gate, derived before running:
a1 19, v2 19, v3 18, v4 18 identical; control 0 of 19. Commits allowed by the author for this set.
Commits here: ``, `249e5b2`, then this entry.

**FREEZE (dated 2026-11-03, the author's instruction).** Frozen at `` (fmri-repro-agent) and
`a36477e` (fmri-defaults-kb). No feature work until after 2026-11-14, except fixes found while
building the poster; each such fix is committed alone, named as a poster fix, and passes the
identity gate derived before it runs.

## 2026-11-04 — FREEZE lifted (the author's decision)

**FREEZE lifted (dated 2026-11-04, the author's decision).** The freeze recorded on 2026-11-03 at
`3d451fe` (fmri-repro-agent) and `a36477e` (fmri-defaults-kb) is lifted. The clause in that note
"each such fix is committed alone, named as a poster fix, and passes the identity gate derived
before it runs" was Claude's addition, not the author's instruction; the author's instruction ended
at "except fixes found while building the poster". The FREEZE section of
`docs/design/DESIGN_citation_hop.md` is not changed by this entry.

**Correction to the 2026-11-03 (late evening) entry on tool shape and the FREEZE, as committed in `52aacec`.** The shell expanded
backticks and a dollar sign in the text handed to the commit, so four spans landed wrong and are
corrected here rather than rewritten in history: the code commit in the bullet list and in "Commits
here" is `3d451fe` (both landed empty); "Frozen at" names `3d451fe` (landed empty); the case one
model cost is $0.5392 (landed as a shell path). The commit subject of `52aacec` is cut off after
"FREEZE at" for the same reason; it should end "FREEZE at 3d451fe". The 2026-11-03 (late evening)
entry on schema 0.6.1 and case two has the same damage in its model-call line: case one $0.4188, case two $0.2045
(both landed as shell paths). In both entries the identity gate's control is `d31e8b7`, as in the
2026-11-03 (evening) entry. The fmri-defaults-kb DEVLOG has no such span.

## 2026-11-05 — work-hours commits allowed through 2026-11-14 (the author's standing instruction)

**Standing instruction (dated 2026-11-05, the author's).** Commits and pushes are allowed during
work hours, with `ALLOW_WORKHOURS_COMMIT=1`, through 2026-11-14 inclusive. From 2026-11-15 the
Mon–Fri 09:00–17:00 America/New_York block applies again. Recorded once, here.

## 2026-11-05 — the stress_v1 fixes (the author's list of 2026-11-05)

Fixes 1a to 5 from the stress run of 2026-11-04 (`results/stress_v1`, 12 papers), each with tests,
mutations (each diff shown non-empty before the run), and an identity gate derived before it ran over
`batch_a1_acceptance` (19), `batch_coverage_v4` (18) and `stress_v1` (12). The gate is a scratchpad
copy of `scripts/rerender_reports.py` that renders with the hop section, checks that each library
copy imports from where it should, and prints held-out ids as states only. Commits were allowed in
work hours by the author's standing instruction (entry above).

- `23d3f33`, `b82899f` — **1a**: a methods slice under 2,000 characters or 3% of the text is
  methods_not_found, with the reason rendered and stored. A text layer with more than 80% one-word
  lines is methods_not_found; that rule is Claude's call, because Cattarinussi_2026's slice otherwise
  ended at an in-sentence word. A lone "Supplementary" line no longer ends a slice, and "Experimental
  Procedures" is a methods heading. On a suspicious slice the checking pass reads the full text.
  8 + 1 mutations killed; gate 49/49 identical. Re-run at `23d3f33` ($1.5733):
  - Cattarinussi: was 0 of 14 rows addressed and 80 supported. Now the full text is read; 3
    addressed, 4 wrong, 9 missed; the base pipeline is named.
  - Bakker: now sliced at "Experimental Procedures", with no fallback warning; the base pipeline
    named AFNI.
  - Cole_2013's slice now ends 90 characters earlier, at its "Supplementary Material" heading.
- `c145aee` — **1b**: the fMRI gate is one call before extraction (`FMRI_GATE_PROMPT` pinned
  `14df0f33…`); only a "no" whose sentence resolves stops a paper. Tests are guarded against live
  calls: `litellm.completion` raises in every test. 8 mutations killed; gate 49/49 identical. Run on
  the 12 papers (12 calls, $0.6344): Gao_2026 stopped (`not_fmri`), the other 11 answered yes.
- `99985fd` — **1c**: a row the checking pass flags counts "flagged" in the header, never
  "addressed", and a flagged Software row claims no violation. 6 mutations killed. Gate as derived:
  coverage_v4 8 changed and stress_v1 6 changed, header line only.
- `e60f0c1` — **1d**: the checking pass sees an inferred field as the paper left it; the report
  labels the inference AESPA's and does not judge it, counted apart in the header. 7 mutations
  killed. Gate as derived: chen, vanderwal, weber (header); Hermans and Sims (header and motion line).
- `b776e2c`, `6838b6a` — **2**: `aespa-report` runs `full_report.run_paper`:
  - the gate, then extraction with the checking pass and the KB arm, on one metered client;
  - the hop per paper reference, then call R, then the KB software scan;
  - a run record beside the report, one entry per attempt, with totals.

  A crash prints the totals of the calls it made. The scratchpad harness is retired. 12 + 1
  mutations killed; gate 49/49; `render_record` equals the gate's render on 12 of 12.
- `a983239`, `cd79b3a`, `ef01f5b` (fmri-defaults-kb `1ae10d3`) — **3**: design first
  (`docs/design/DESIGN_kb_deferred_defaults.md`), then the build.
  - **KB:** fMRIPrep 20.2.0 and 1.5.3 (1.5.3 added to the timeline) get 12 fields from each tag's
    `__desc__` boilerplate and CLI defaults; CompCor's masks differ by version. HCP minimal
    preprocessing gets 6 fields from Glasser et al. (2013), each source saying the scripts at the
    tags were not read.
  - **`fill_deferred_defaults`** fills only deferred-to-pipeline fields, on the inference arm, as
    `version_default`. On a date-inferred version it uses the motion arm's stability rule under
    `date_inferred_version` (Claude's call against the list's wording).
  - **Defect in `cd79b3a`, fixed in `ef01f5b`:** the fill wrote inferred defaults on fields whose
    FieldMeta forbids inference. The first live runs of Hermans and Sims crashed; both were billed
    and unmetered. Eleven flags were flipped to `inference_applicable=True` with a dated catalog
    note, and the fill now re-validates the whole step.
  - **Gate prediction wrong:** first derived as 49/49 identical; it was wrong. Re-derived: Hermans
    and Sims change, their motion rows naming the deferral they already carried. The run matched.
  - 18 mutations killed. Dry run on the stored records (no model call): Hermans 10 of 20 pipeline
    deferrals filled, Ladouceur 8 of 11, Sims 6 of 12.
  - **Run that counts for no commit:** a Ladouceur run launched from the working tree imported fix
    4 mid-edit ($1.5966).
- `50a4f0e` — **4**: "see Supplementary Material" is not a citation. A `<stem>_supp.pdf` is read
  with the paper; a supplement under 500 characters is not read. A field sent there renders "in this
  paper's supplement, not read". Supplements are never hopped. 10 mutations killed; gate 49/49.
- `097329f`, `9d43615`, `d1e354a` (fmri-defaults-kb `bda087b`) — **5**:
  - **`pass_type`, schema 0.6.3**, after confirming the cause: all six of the checking pass's
    `filter_type` misses proposed a pass type. Call T was re-pinned `2ab16fbf…`.
  - **kb/tools adds fMRIPrep, CONN and CAT12.** Title-case "Conn" matches only inside a toolbox
    phrase.
  - **The Software row gives a version once.** Gate as derived: weber_2024 and Li_2024.
  - **NIH author-manuscript reference lists** split at "Surname INITIALS," and after "]". Sims went
    from 5 entries to 105. This is broad across the corpus (e.g. Power_2014 3 → 32, Ciric_2017 8 →
    73).

  10 mutations killed (pass_type 5, version 2, parser 3); 1 survived (a redundant rule, removed).

**Re-run of the 8 affected papers at `d1e354a`** (from a worktree pinned at that commit;
`results/stress_v1_rerun`; 8 of 8 exit 0, no crash; $7.2354, 1,404.9 s in all):

| paper | fix | change |
|---|---|---|
| Achuthan, Dimitrova, Li, Sims | 5 | `pass_type` filled (band/high/band/band); the `filter_type` "missed" verdict gone |
| Hermans, Ladouceur | 5 | `pass_type` high_pass; Ladouceur's checking pass unavailable, see below |
| Hermans | 4 | supplement read (18,743 characters); 26 fields specified (was 10); deferrals 22 → 1 (base_pipeline, to the supplement); the two "not read" hop sections gone |
| Ladouceur | 4 | supplement read (58,771 characters); 38 specified (was 20); deferrals 11 → 0 |
| Bakker | 4 | supplement read (18,892 characters) |
| Cattarinussi | 4 | supplement read (136,624 characters) |
| Sims | 3 | supplement not read (313 characters); four pipeline deferrals filled from Glasser 2013 (parameters, transform, cost function, interpolation) under `date_inferred_version` |
| Sims | 5 | "Glasser et al. (2013)" now resolves in the reference list |
| Achuthan, Li | 5 | the KB scan keeps CONN |
| Hermans, Ladouceur | 5 | the KB scan keeps fMRIPrep |
| Li | 5 | "SPM 12 12" is now "SPM 12" |

Because the supplements were read, fix 3 filled nothing live in Hermans or Ladouceur.

**Open.**
- Deferred by the list: pipeline-variant detection (Silchenko) and glyph repair (Dimitrova).
- Found in the re-run:
  - **Glasser PDF not found.** The hop finds no local PDF for Glasser 2013. The local-file rule
    wants exactly `Glasser_2013.pdf`; the file is `Glasser_2013_HCP_pipelines.pdf`.
  - **Ladouceur's checking pass unavailable.** It failed validation twice and the run went on
    without it; the meter recorded both attempts.
  - **KB scan line hidden.** The scan's result renders only when the paper has a hop section, so
    the CONN and fMRIPrep finds are in the record but not on the page.
  - **Bakker's base pipeline** reads "value present in source but span unresolved".
  - **Cattarinussi** cost $2.2813 with its supplement.
  - **Two runs unmetered.** The two crashed fix 3 runs left no record of their cost.

**Model calls today** (metered): $11.0397. The two crashed runs are not metered.

Commits here: `7c4d579`, `23d3f33`, `b82899f`, `c145aee`, `99985fd`, `e60f0c1`, `b776e2c`, `a983239`,
`cd79b3a`, `50a4f0e`, `097329f`, `ef01f5b`, `6838b6a`, `9d43615`, `d1e354a`, then this entry.
fmri-defaults-kb: `1ae10d3`, `bda087b`.

## 2026-11-05 (afternoon) — the author's rulings on the stress_v1 fixes; four more fixes; stress_v2

**Rulings (dated 2026-11-05, the author's).**
1. The `inference_applicable` flips of `ef01f5b` stand, on the condition that a field takes an
   inferred value only from a sourced KB entry, otherwise LEFT_MISSING. Built and tested in
   `77ec42a`.
2. Sims_2021's basis rule (date_inferred_version under the motion arm's stability rule) stands as
   built.
3. The one-word-per-line detector stands. Line reflow before slicing joins glyph repair on the open
   list.

**Fixes.** Each has tests, its mutations shown non-empty and killed, and a gate derived before
running over a1 (19), coverage_v4 (18) and stress_v1 (12).

- `b87f867` — **Ladouceur_2023's checking pass.** Its rejected responses were not truncated: each
  ended with `finish_reason` `tool_calls`, at 6,727–10,110 output tokens. Each sent the verdict
  array as a JSON string, and the string was broken by an unescaped double quote from a copied
  sentence; I read the structure with letters masked. No output limit was raised and no split made.
  The checking pass's text and its draft's quotes now go through `json_safe`, and a list sent as a
  valid JSON string is read as the list. 3 mutations; gate 49/49 identical. In stress_v2 the pass
  ran on Ladouceur (80 supported, 8 wrong, 6 missed) with no retry.
- `77ec42a` — **ruling 1.** FieldMeta gains `inference_requires_kb_source`, set on the eleven
  flipped fields. The step validator refuses an inferred value there unless its basis is a sourced
  KB basis; the fill refuses an unsourced entry, and the citation resolver's fill skips these fields.
  4 mutations; gate 49/49 identical.
- `9cac678` — **the reference list out of the extraction text.** This covers a full-text fallback,
  the checking pass's full text, and a supplement's own reference list. 4 mutations; gate 49/49.
  Bakker re-run at `9cac678` ($0.5561): 1,595 characters of its supplement's references were cut.
  Its base pipeline still reads "span unresolved"; the recorded reason is `quote_ambiguous`, not
  the references (see below).
- `3941bf9` — **the local-PDF lookup.** Candidates come by first author and year from the file name
  (`<FirstAuthor>_<year>`, alone or followed by `_`/`-`). Each is confirmed by the DOI printed in
  the PDF: equal to the entry's DOI when the entry has one; otherwise the DOI's CrossRef record has
  the entry's first author and year. The second route is Claude's reading of the ruling: Sims's
  Glasser 2013 entry carries only a PubMed ID, and case two's ref 45 carries neither. Live check:
  Glasser_2013_HCP_pipelines.pdf and Power_2014.pdf both resolve through CrossRef. 6 mutations; gate
  49/49.
- `fd5ab8c` — **the KB software-scan line on every report** that carries it. 2 mutations. The gate,
  as derived: the 10 stress papers without a hop gain the section, additions only; the other 39
  reports are identical.
- `1051709` — **found by stress_v2.** The per-row section named a missed field by the text after
  its first dot, and the Software row's `base_pipeline` has none. Silchenko_2023's checking pass
  marked it missed, and the final render raised after a complete extraction. Silchenko's report was
  rendered from its saved record after the fix, with no model call. 1 mutation; gate 49/49.

**stress_v2.** All 12 papers, full `aespa-report`, from a worktree pinned at `fd5ab8c` with
fmri-defaults-kb `93199df` ($9.3625, 1,944.0 s; v1 was $6.2979, 1,756.0 s). The per-paper tables are
in `results/stress_v2/V1_V2.md`. In short:

| paper | what moved |
|---|---|
| Gao | stopped by the gate ($0.0846) |
| Cattarinussi | 0 → 2 rows addressed |
| Hermans | deferrals 22 → 0 |
| Ladouceur | deferrals 11 → 0, 2 fields KB-filled |
| Sims | 4 KB-filled fields; the Glasser hop now runs |

v1's header counted flagged rows as addressed, and the tables show them apart.

**New failure modes in stress_v2.**
- **Silchenko's render raised** on a dotless path (fixed in `1051709`).
- **Bakker's ambiguous quotes.** Reading its supplement made 6 quotes ambiguous (0 in v1),
  including the base pipeline's: the supplement repeats sentences of the paper, so a quote matches
  twice.
- **Cattarinussi's unresolved quotes.** With the full text and the supplement it has 10 quotes not
  found (0 in v1), all on nuisance regression and temporal filtering; the cause is unread.
- **Cattarinussi's retry.** Its shared extraction call retried once: the model set a deferral
  sentence on an extracted `base_pipeline_ref`. Its cost was $2.4175, up from $0.4459.
- **Sims's cost.** It doubled ($0.5794 → $1.1405) now that the Glasser hop runs.

**Open.**
- Line reflow before slicing, and glyph repair (ruling 3).
- Pipeline-variant detection.
- Quote resolution when a supplement repeats the paper.
- Cattarinussi's unresolved quotes.

Commits here: `b87f867`, `77ec42a`, `9cac678`, `3941bf9`, `fd5ab8c`, `1051709`, then this entry.

## 2026-11-05 (evening) — the author's third-round list: supplement slicing, per-document quotes, Sims explained, reflow

**Rulings (dated 2026-11-05, the author's).**
1. The CrossRef confirmation stands, with a generic client name and no email in the request. The
   request already sent only the DOI and a client name; `47958c0` names the client constant and pins
   the ruling with a test (no mailto parameter, no From header, no contact in the client name).
2. Held-out DOIs: the clean cells were spent on 2026-10-27, so there was no contamination. Held-out
   ids stay out of tracked files.

**Fixes.** Each has tests, its mutations shown non-empty and killed, and a gate derived before
running over a1 (19), coverage_v4 (18) and stress_v1 (12): 49/49 identical each time, as derived (no
render path reads what these change, and the render change in `893c3f6` applies only to records
carrying a supplement slice, which no stored record does). The 11 extracted stress_v2 records also
re-render identically under `893c3f6`.

- `7c2e130` — **Line reflow (item 4).** A text layer with more than 80% one-word lines over at least
  50 lines is reflowed before slicing: a line with a leading space joins the line before it, and a
  whitespace-only line ends one. Only line breaks and whitespace-only lines are removed. It is
  applied to the paper and its supplement, and to the text the scan and call R read. Of 58 local PDFs
  only Cattarinussi_2026 is reflowed (10,334 lines at 99.1% one-word, to 543 at 14.9%). Its Methods
  heading now slices to Results (13,168 characters), where fix 1a had made it methods_not_found.
  6 mutations; one survived (a whitespace-only line not ending the line) until a test for the 6
  such places in Cattarinussi's layer was added.
- `71e64ed` — **Per-document quotes (item 2).** A quote is resolved in the paper first; only a quote
  the paper does not hold is resolved in the supplement. Ambiguity is only within one document. The
  resolver splits on the marker line batch writes, and a test checks the two agree. Bakker_2012's 6
  ambiguous quotes in stress_v2, re-resolved offline, all resolve to the paper. 5 mutations.
- `893c3f6` — **Supplements sliced (item 1).** `find_supplement_mri_section` starts at the first
  heading-shaped line naming MRI, acquisition, preprocessing, imaging or fMRIPrep. It runs to the next
  heading-shaped line opening results, discussion, references, acknowledgements, a table or figure,
  or a sensitivity analysis. With no such heading, or a slice under 500 characters, the supplement is
  read whole and the record says why. Spans keep offsets into the supplement's own text, and the
  report line names the headings and the characters read. 9 mutations; one survived (a sentence
  opening with a section word ending the slice) until "Reference image creation" was added to the
  test.
- `4fa8c63` — **Sims (item 3), a test only.** 19 → 16 specified and 2 → 7 inferred. The KB fill took
  none of the stated fields.
  - The 5 new inferences (coregistration cost_function, interpolation and transform,
    brain_extraction parameters, segmentation method) were deferred to HCP in v1, and filled from
    Glasser on the date-inferred version.
  - 4 stated fields were lost, none to the KB: scrub criterion (its quote no longer states the
    value), scrub interpolation_method, nuisance motion_expansion and filtering_integrated (now not
    reported, the model's own answer in v2).
  - pass_type is new in schema 0.6.3 (+1). Net 19 → 16.
  - intensity_correction method and target went from deferred to not reported, by the model's
    answer, not the fill.
  - The test sets a stated cost_function in the deferral list: it is not filled and is unchanged.
    With both of the fill's guards mutated away, the step's schema still refuses the fill. 2
    mutations.
- `c416da1` — **Found by the re-run.** `fill_dependent_defaults` looked up the version exactly as
  written and caught only an unknown pipeline. Ladouceur_2023 at `893c3f6` extracted fMRIPrep
  "v1.5.3", the KB lists "1.5.3", and the paper ended extraction_failed after 5 billed calls
  ($0.5886, no report). Present since `471e6d4` (2026-06-06): any stated version the KB lists
  differently, or not at all, failed the paper. It is now matched as the deferred fill matches it,
  and an unlisted version fills nothing. Both tests fail before the fix. 3 mutations.

**Re-runs**, each from a worktree pinned at the commit under test, KB `93199df`. Tables are in
`results/stress_v3/V2_V3.md`. Cost beside stress_v2:

| paper | stress_v2 | re-runs |
|---|---|---|
| Bakker_2012 | $0.5440 | $0.5491 (`71e64ed`); $0.4971 (`893c3f6`) |
| Cattarinussi_2026 | $2.4175 | $1.5125 (`7c2e130`); $0.5641 (`893c3f6`) |
| Hermans_2024 | $0.6717 | $0.6342 (`893c3f6`) |
| Ladouceur_2023 | $1.2329 | failed $0.5886 (`893c3f6`); $0.8687 (`c416da1`) |

This round's billed total is $5.2143. Characters of supplement read, before → after slicing:
- Bakker: 17,297 → 5,410
- Cattarinussi: 133,419 → 6,846
- Hermans: 18,743 → 6,078
- Ladouceur: 58,537 → 20,596

Bakker's ambiguous quotes went 6 → 0, and its base pipeline resolves. Ladouceur's brain_extraction
method and parameters are now taken from its supplement where v2 inferred them from the KB.

**Cattarinussi's unresolved quotes.** Reflow did not resolve them: 11 in v2, 10 at `7c2e130`, 11 at
`893c3f6`, all on nuisance regression, temporal filtering and step order. Reflow changes only
whitespace, and the resolver already absorbs whitespace. The cause is an inline superscript
citation number, with no brackets, between two sentences of the preprocessing paragraph. The
resolver drops only bracketed markers. With that number removed, all 11 resolve, in v2's text and in
the `893c3f6` run's.

**New failure modes.**
- `fill_dependent_defaults` failed a paper on a version spelling. Fixed in `c416da1`.
- Cattarinussi's matched methods header is "32\nMethods". The header pattern's optional section
  number matched a citation number at the end of the line before. The slice starts 3 characters
  early; this is cosmetic.

**Open.**
- Unbracketed inline citation numbers in quote resolution (Cattarinussi).
- Glyph repair.
- Pipeline-variant detection.
- A section number on the line before a methods header.

Commits here: `7c2e130`, `71e64ed`, `893c3f6`, `4fa8c63`, `47958c0`, `c416da1`, then this entry.

## 2026-11-05 (night) — smoothing and filtering labels committed, scored, and the report tagged

- `4db6fa6` — **`ground_truth/smoothing_filtering_labels_v1.xlsx`**, the author's, committed alone
  by explicit path.
  - sha256 `edbeb0ffbae0010b61eba28e2cfcd270db3f3018a2bbaff79837f2e75f1be1d5`, 13,907 bytes; the
    staged blob (`74e3bff`) hashed to the same.
  - Checked before the commit, printing ids and counts only (22 rows on each sheet, 19 papers): every
    state is in the README sheet's vocabulary, applies_to is non-empty, every reported row has a
    value and a quote, and no adjudication says pending.
  - No failures. A copy with one planted defect of each kind failed all four checks.
- `d62e411` — **`extractor_mvp/scripts/score_smoothing_filtering.py`**: no model calls, counts and no
  rates.
  - **Vintage.** It reads `batch_coverage_v4`, read with the current code. That is the latest store
    of the 16 corpus papers carrying both steps (schema 0.6.0). The three clean papers have no record
    in it: v3 and v4 excluded them, their clean cells having been spent on 2026-10-27. coverage_v2
    holds them but has no temporal filtering step, and a1 (0.5.1) has neither step.
  - **Matching.** A label row matches by paper and applies_to. One "all" row matches the record's
    single stream. A paper with two or more rows on a sheet is "stream not separable" unless the
    record carries applies_to. No stored record carries it yet, and one that does stops the scorer
    until per-stream reading is built.
  - **States** are the report's own (`cobidas.row_state`, `kind_state`). On coverage_v4 they equal
    the current-code report's row state on all 34 rows compared. The other 2 (binder_1999 and
    ciric_2017 smoothing) show in the report as flagged by the checking pass; the scorer scores the
    extractor's state.
  - **Values** are compared as stated: FWHM 6 agrees with 6.0, and a sigma width or a cutoff in
    seconds or cycles is a measure or unit mismatch, never converted.
  - **Classes.** liu_2005 is author-ruled with assistant exposure, wheaton_2004 author alone, and the
    rest co-adjudicated, tang_2025 included. liu_2005, tang_2025 and wheaton_2004 print states and
    match or no match only.
  - 20 tests. 13 mutations; two survived until tests were added (a two-row paper with one "all"
    row; a record carrying applies_to).
- **Counts on coverage_v4** (rows; the full table is in
  `extractor_mvp/results/smoothing_filtering_score_coverage_v4.md`). 14 papers scored on each sheet.

  | sheet | class | label state | agree | disagree | not separable | no record |
  |---|---|---|---|---|---|---|
  | Smoothing | co-adjudicated | reported | 9 | 0 | 2 | 1 |
  | Smoothing | co-adjudicated | not_reported | 1 | 1 | 1 | 1 |
  | Smoothing | co-adjudicated | stated_not_performed | 1 | 0 | 1 | 0 |
  | Smoothing | co-adjudicated | deferred | 1 | 1 | 0 | 0 |
  | Smoothing | author-ruled, exposure | stated_not_performed | 0 | 0 | 0 | 1 |
  | Smoothing | author alone | reported | 0 | 0 | 0 | 1 |
  | Filtering | co-adjudicated | reported | 6 | 1 | 3 | 2 |
  | Filtering | co-adjudicated | partially_reported | 0 | 2 | 0 | 0 |
  | Filtering | co-adjudicated | not_reported | 3 | 0 | 1 | 0 |
  | Filtering | co-adjudicated | deferred | 0 | 2 | 0 | 0 |
  | Filtering | author-ruled, exposure | reported | 0 | 0 | 0 | 1 |
  | Filtering | author alone | reported | 0 | 0 | 0 | 1 |

  State disagreements, by paper:
  - Smoothing: binder_1999 (label not_reported for stat-map smoothing, record reported) and
    viduarre_2017 (deferred, record not_reported).
  - Filtering: braun_2015 and viduarre_2017 (deferred, record not_reported); ciric_2017 (partially
    reported, record reported); cole_2013 (partially reported, record performed: no); gordon_2014
    (reported, record unverifiable).

  Values:
  - poldrack_2015's width is labelled as sigma, and the record has no FWHM.
  - derosa_2025's cutoff is labelled in seconds, and the record has no cutoff.
  - pass_type is not in schema 0.6.0, so it is not scored on this vintage.
- `cfef398` — **the report tag.** Spatial smoothing and Temporal filtering read "validated against
  labels (diagnostic, 14 papers)", naming `d62e411` in `cobidas.DIAGNOSTIC_ROWS`. Temporal filtering
  has no D.3 row, so its tag joins "beyond COBIDAS".
  - Gate, derived from the records first: a1 19 identical; coverage_v4 18 and stress_v1 12 changed,
    on exactly the two tag lines.
  - As run, 30 of 30 changed reports differ only there, and the same after the hooks' reformatting.
  - 4 mutations.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted, as asked.

Commits here: `4db6fa6`, `d62e411`, `cfef398`, then this entry.

## 2026-11-06 — the three clean papers through the full report, scored; gordon_2014's filtering diagnosed

**Runs.** liu_2005, wheaton_2004 and tang_2025 through the full `aespa-report`, from a worktree
pinned at `35e4081`, KB `93199df`, into `results/heldout_sf_v1` (gitignored). Records went to
`papers/<id>.json` via `--record`, so the scorer reads them unchanged. Only each run's summary line
was printed; the reports, records and logs were not read.

| paper | status | calls | cost | wall |
|---|---|---|---|---|
| liu_2005 | methods_not_found (extracted from the full text) | 8 | $0.7136 | 136.4 s |
| wheaton_2004 | success | 9 | $0.4894 | 131.3 s |
| tang_2025 | success | 9 | $0.5573 | 161.4 s |

Total $1.7603.

**Scored** with `scripts/score_smoothing_filtering.py` (`d62e411`). The output is committed as
`ground_truth/smoothing_filtering_score_heldout_sf_v1.md`: its held-out rows carry states and
match or no match only, and the other 16 papers read "no record" there. States, and match or no match:

| paper | sheet | label state | record state | values |
|---|---|---|---|---|
| liu_2005 | Smoothing | stated_not_performed | stated_not_performed (agree) | no match, no match |
| wheaton_2004 | Smoothing | reported | reported (agree) | match, match |
| tang_2025 | Smoothing | 2 rows | stream not separable | — |
| liu_2005 | Filtering | reported | unverifiable (disagree) | no match, no match |
| wheaton_2004 | Filtering | reported | reported (agree) | band no match, pass type match |
| tang_2025 | Filtering | 2 rows | stream not separable | — |

- **No match** here also covers "nothing to compare". A stated_not_performed row has no labelled
  width or kernel, which is why liu_2005's smoothing values read no match.
- **tang_2025** stays "stream not separable" until records carry applies_to
  (`DESIGN_applies_to.md`, staged, not built). It was not worked around.

**gordon_2014, filtering unverifiable on `batch_coverage_v4` (co-adjudicated); diagnosis only.**
- **Values:** the model answered `performed` yes, `effective_band_hz` 0.01-0.1, and
  `relative_to_regression` after. Each is right against the label.
- **Quote:** each quote is the paper's sentence on the band-pass filter (the third also includes the
  sentence before it).
- **Rejected by:** the span resolver (`span_resolver.resolve_quote`, called at `extractor.py:654`)
  found none of the three. All tiers fail, both in the methods slice and in the full text, so each
  field is MISSING_FROM_PAPER with reason `extraction_quote_unresolved:quote_not_found`.
- **Why it reads unverifiable:** `kind_state` makes a step whose only gaps are unresolved quotes
  unverifiable (`cobidas.py:151-155`, `_UNVERIFIABLE_GAP_BASES`).
- **Cause:** a page break inside the sentence. pypdf's text puts the journal's running header (the
  author line, the page number and its glyphs) between "signal" and "variation". The quote resolves
  for its first 71 of 252 characters and breaks there. The resolver's tolerant tier deletes
  whitespace, hyphens and bracketed citation markers, not a page header.
- This is the same class as the "page header broke the text" the labels' README notes for its own
  quotes. Not fixed.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `f51a687` (the score file), then this entry.

## 2026-11-06 (afternoon) — GROBID as a text source behind a flag; the gate

- `84154b8` — **GROBID as a text source.** `batch.load_text` is now the one text-layer interface
  for the paper, its supplement and full_report's re-read.
  - **Default** is pypdf, unchanged. The current default is pypdf, not pdftotext, and records say
    `pypdf`.
  - **With `AESPA_TEXT_SOURCE=grobid`** (or `aespa-report --text-source grobid`), the PDF goes to a
    running GROBID server. Its TEI is cached by PDF sha256, image label and version
    (`extractor_mvp/.grobid_cache`, ignored), and the text is the flattened `<body>` (each head and
    p a line; citations as `[n]`; figures, tables and back matter out).
  - **Fallback:** an unreachable server, or a reply that is not TEI, falls back to pypdf, and the
    record says why. Every record carries `text_source` (`grobid-<version>-<image>` or `pypdf`).
  - **Tests:** the fixtures keep gordon_2014's and cattarinussi_2026's TEI structure with synthetic
    prose, so no paper text is committed. 15 tests; 12 mutations killed.
  - **Gate:** 49/49 identical with the flag off, as derived. No model calls.
- `9ab2b08` — **`docs/findings/grobid_gate.md`** (GROBID 0.9.1, full image, amd64, 37.4 GB; CRF
  image, arm64, 1.7 GB).
  - **cattarinussi_2026:** its 11 unresolved quotes all resolve on the bracketed flattening, with
    nothing stripped.
  - **gordon_2014:** its 3 filtering quotes come out with the sentence whole and no page header.
    They still fail, because each ends with an author-year citation the flattening renders `[5]`;
    each resolves up to the citation.
  - **Quote gate, three record sets:** 747 quotes, 690 found on pypdf, 472 on GROBID. 232 lost:
    - A, 171: the `[n]` rendering of citations inside a quote.
    - B, 6: outside the body (Silchenko_2023).
    - C, 55: not in the TEI. viduarre_2017 has none of its 74 pypdf methods sentences in the body;
      Hermans_2024, agtzidis_2020, Sims_2021 and liu_2005 have the rest.
    - 14 quotes were gained.
  - **Quote gate, label workbooks:** 67 quotes, 49 on pypdf, 35 on GROBID; 14 lost (A 10, C 4).
  - **Methods slice:** the end heading changes for 9 of 19 papers.
    - 4 papers become methods_not_found: GROBID runs the section heading into the first
      subsection's.
    - viduarre_2017 also becomes methods_not_found: no heading in its body names methods.
    - poldrack_2015 and oconnor_2017 lose their end heading to `<back>`.
    - cole_2013 and gordon_2014 end elsewhere.
  - **CRF against full:** cattarinussi_2026 identical; gordon_2014 and power_2014 differ only inside
    citation markers.
  - Starting the CRF container beside the full one killed the full one by memory (exit 137). It was
    restarted and is running.
  - Held-out papers appear as counts only; no quote text is reproduced in the report.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `84154b8`, `9ab2b08`, then this entry.

## 2026-11-06 (late afternoon) — three GROBID flattening fixes; the gate re-run

- `e157475` — **the author's three fixes.** The default text source stays pypdf.
  1. **Citations:** a `<ref type="bibr">` is printed as its own text, bracketed only when bare
     numerals. A numeral inside a bracket the paper already opened stays as printed (my addition:
     weber_2024 prints "[5, 25, 35]" as three refs). The reference index is never used.
  2. **Back matter:** `<back>` is flattened after `<body>`; only `<listBibl>` is excluded (with
     figures and tables).
  3. **Methods finder, GROBID text only:** a short heading line whose first words are a methods
     keyword opens the section. Callers pass the source: the batch slice and call R's slice.
  - **Checks:** 49/49 identical vs `4c14054`; positive control 12/12 changed. My first control
    attempt perturbed a function the gate does not call; it is reported and not counted.
  - **Mutations:** 18 shown and killed (3 after added tests). 799 passed.
- `66cbc59` — **`docs/findings/grobid_gate_v2.md`.**
  - **Diagnosis first.** v1's 65 cause-B and cause-C quotes:
    - viduarre_2017, 24: in a `<back>` annex div.
    - Silchenko_2023, 6: in a figure with no label or graphic.
    - 35 begin in the body and diverge. Hermans_2024 (22) and Sims_2021 (4): GROBID rewrites the
      second ref of a same-author year list. agtzidis_2020 (7): the multiplication sign. liu_2005,
      held out: 2.
    - v1 had counted viduarre's 24 as absent: its whole-TEI search text repeated div text, and the
      quotes came back ambiguous. Corrected.
  - **Citation test:** cattarinussi_2026 11/11; gordon_2014's 3 filtering quotes all found.
  - **Quote gate:** lost 232 → 52 in the record sets and 14 → 3 in the workbooks. The 55 are:
    - N, 14: bare numerals that pypdf prints inline, now bracketed (cole_2013, poldrack_2015,
      tang_2025);
    - R, 26;
    - G, 7;
    - F, 6;
    - X, 2 (held out).
  - **Methods slice:** 16/16 papers with a pypdf slice keep one. The end heading changed on 5 of 19
    (binder, cole, gordon, oconnor, poldrack), each at a heading GROBID places differently.
  - **CRF vs full** (from the cached TEIs, no container started): gordon and cattarinussi identical.
    power differs by one 9-word competing-interests paragraph in the full TEI's `<back>`.
  - **Flip criterion:** the slice and gordon parts are met; lost quotes near zero is not.
  - Docker's VM memory is unchanged (8.3 GB). The full container is running.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `e157475`, `66cbc59`, then this entry.

## 2026-11-06 to 2026-11-07 — citations as skippable regions; CRF; the GROBID corpus re-run

- `4c3b4b4` — **the author's rulings 2 and 4, and the hop answer.**
  - **Citations:** GROBID text carries each citation between U+FFF9 and U+FFFB. Tiers 3 to 6 drop
    the delimiters. A new tier 5b matches a quote with or without any text at a citation, provided
    that text is drawn from the citation's own digits and letters, and is bounded.
  - **Image:** CRF is the expected image and the default label.
  - **Hop:** on GROBID text it reads the reference list from pypdf text.
  - **Quote gate:** lost 52 → 14 in the record sets and 3 → 1 in the workbooks; full and CRF give
    the same counts.
  - **Checks:** 49/49 identical vs `ac6f998`; positive control 12/12 changed. 17 mutations: 16
    killed, 1 equivalent (the re-verification on the slice, unchanged on all 69 gate rows).
- `1488ffb` — **`scripts/score_motion.py`** (the author's answer): bullet 1 under the
  pre-registered state map. 16 tests, 6 mutations killed.
- **Docker:** VM memory set to 16 GB (Docker Desktop's `settings-store.json`, then a restart). The
  full container was replaced by `lfoppiano/grobid:0.9.1-crf` on port 8070; the full image is kept.
- `9613c6f` — **`docs/findings/grobid_rerun_v1.md`.**
  - **Run:** 19 papers, aespa-report `--text-source grobid`, from a worktree pinned at `4c3b4b4`. No
    fallback. $11.1419 metered over 186 calls.
  - **Interruptions:** the machine slept mid-run, and two papers hung on open AWS connections. A
    watchdog relaunch made 20 killed attempts while it slept. None wrote a record; their cost is
    unmetered. The last ten papers were re-run on 2026-11-07, awake.
  - **Side by side against the pypdf vintage** (code `a3908c3` / `35e4081`, so code differs too):
    - unverifiable D.3 rows: 15 → 7;
    - quote-unresolved fields: 28 → 14;
    - `quote_not_found` diagnostics: 37 → 15;
    - state agreements: 34 → 31 (smoothing 14 → 12, filtering 10 → 11, motion 10 → 8).

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `4c3b4b4`, `1488ffb`, `9613c6f`, then this entry.

## 2026-11-08 — GROBID the default; the same-code pypdf control

- `cdca5c9` — **the author's ruling 1: GROBID (CRF) is the default text source.** pypdf by
  `--text-source pypdf` or `AESPA_TEXT_SOURCE=pypdf`; an unreachable server still falls back to
  pypdf and says so. README gains a "Text source" section.
  - **Tests:** an autouse fixture pins tests to pypdf so none reaches the local GROBID server; the
    default's tests delete it and stub the server. 838 passed.
  - **Checks:** 68/68 reports identical vs `da368f8` (a1, coverage_v4, stress_v1,
    corpus_grobid_v1); positive control 31/31 changed. 4 mutations shown and killed.
- `536463d` — **`docs/findings/text_source_ab_v1.md`** (the author's ruling 2).
  - **Run:** 19 papers, `--text-source pypdf`, worktree pinned at `cdca5c9`, under `caffeinate -i`.
    19/19 on the first attempt; $12.1298 metered over 193 calls.
  - **Same code against corpus_grobid_v1** (pypdf / GROBID):
    - unverifiable D.3 rows: 15 / 7;
    - quote-unresolved fields: 41 / 14;
    - `quote_not_found` diagnostics: 50 / 15;
    - state agreements: 29 / 31 (smoothing 12 / 12, filtering 9 / 11, motion 8 / 8).
  - **12 differing states:** evidence present in both texts for 7, not for 5 (cole motion, gordon
    filtering, liu_2005 smoothing, filtering, motion).
  - **liu_2005:** GROBID's text is 3,196 characters in 5 lines (pypdf 50,672 in 507); evidence lost
    in GROBID for `spatial_smoothing.performed` only.
- **Bedrock billing for 2026-11-06** (ruling 4) not checked: the `bedrock-extractor` IAM user is
  refused `cloudwatch:GetMetricStatistics` and `ce:GetCostAndUsage`.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `cdca5c9`, `536463d`, then this entry.

## 2026-11-08 (evening) — the GROBID plausibility check; liu_2005 re-run

- `45a1878` — **the author's ruling after liu_2005: a short GROBID body falls back to pypdf.**
  - **Rule:** under 25% of pypdf's text for the same PDF, or under 5,000 characters, the record says
    `text_source_fallback_reason: grobid_short_output` with both lengths. It fires only when pypdf's
    text is the longer. The unreachable-server fallback now records `grobid_unavailable`.
  - **Tests:** 12 new (the 5-line fixture falls back, a normal body does not, the bounds, the guard,
    the record). 850 passed.
  - **Checks:** gate derived first (render never calls `load_text`; of 19 corpus PDFs only liu_2005
    trips the check), then run: 87/87 identical vs `2231164`; positive control 31/31 changed.
    10 mutations shown and killed.
- `1b69fa8` — **`text_source_ab_v1.md`: gordon restated; section 5.**
  - **gordon filtering:** the pypdf run's quotes resolve on GROBID text, not on pypdf's (0 of 4);
    the GROBID run's spans resolve on GROBID text, not on pypdf's (0 of 3).
  - **liu_2005's short output:** no pdfalto warning or error in the container log for the request.
    The TEI holds 15,768 characters in all (pypdf 50,672). The full image is as short.
  - **liu_2005 re-run** (default source, pinned at `45a1878`): fallback fired; $0.7371 over 8 calls.
  - **Side by side with the re-run** (pypdf / GROBID): unverifiable D.3 rows 15 / 14;
    quote-unresolved fields 41 / 26; `quote_not_found` 50 / 31; state agreements 29 / 32. liu_2005's
    empty GROBID record had been contributing zeros: 7 of section 2's unverifiable gap was liu_2005.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `45a1878`, `1b69fa8`, then this entry.

## 2026-11-08 (night) — the current-code footprint; the 18-paper view; the freeze tag

- `e79cd85` — **`docs/findings/freeze_report.md`** and **`text_source_ab_v1.md` section 6.**
  - **Census:** 267 stored reports under `results/` re-rendered with the current code, 77
    identical; 45 distinct papers in scope by DOI (compared in memory, not written); 19 extracted
    at or after `4c3b4b4`.
  - **corpus_full_v1:** the 26 papers without a current-code record, aespa-report with the default
    source, pinned at `50551fc`, under `caffeinate -i`. 26/26 on the first attempt: 20 full
    reports, 4 `methods_not_found`, 2 not-fMRI stops; all GROBID, no fallback; all 26 reports
    re-render identically. $17.9334 over 389 calls. Reported as held out (statuses, counts, cost,
    time). glasser_2013_hcp_pipelines, smith_2013 and hagler_2019 marked pipeline-description
    papers.
  - **Footprint:** 45 of 45 papers by DOI with a current-code report; $29.4475 with the 19
    labelled records.
  - **18-paper view** (the author's choice: liu_2005 left out), pypdf / GROBID: unverifiable 8 / 7,
    quote-unresolved 30 / 14, `quote_not_found` 35 / 15, agreements 28 / 31.
- **Tag `sfn2026-freeze`** (the author's choice): annotated, on this entry's commit, pushed.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `e79cd85`, then this entry.

## 2026-11-09 — the labeler page and the label merge script

- `4d403c9` — **`tools/labeler/labeler.html`** and **`scripts/merge_labels.py`**.
  - **Labeler:** one self-contained file opened from disk. PDF.js 3.11.174 from cdnjs with
    subresource integrity (hashes checked against cdnjs's published values), worker loaded as a
    plain script so it runs from `file://`. Selectable text layer; paper_id; motion, smoothing and
    filtering cards; "use selection as quote" per card; "add stream" on smoothing and filtering,
    applies_to defaulting to "all"; export validates and downloads `<paper_id>.labels.json`.
    Collapsible panel: state definitions and the three standing rulings, from the workbook
    READMEs.
  - **State vocabularies** are the workbooks' dropdown lists. For motion that is five states:
    the request named three (named_tool, described_only, deferred); the workbook's list also has
    absent and stated_not_performed, and both are kept, since a paper with no motion statement
    could not be labelled without absent.
  - **Merge:** appends to `Labels`, `Smoothing` and `Filtering`; new rows only. A paper_id that
    already has a row in a sheet the file would write to is refused as a whole and named; nothing
    of it is written. adjudication = "author alone, <date>" or "<rater>, <date>". The motion sheet
    had no adjudication column; one is added on its first append. Motion bullets 2–7 stay blank.
  - **Checks:** 22 tests on synthetic JSON (root suite 278 passed, coverage 95.21%; extractor_mvp
    850 passed). Six mutations, each diff shown non-empty first, each killed (refusal, width as
    number, default adjudication, dry run, repeated applies_to, the HTML's motion list). In the
    browser pane on a synthetic one-page PDF: text layer aligned with the canvas, selection
    copied into a quote, an extra stream added, three invalid exports refused, a valid export
    merged into copies of the real workbooks (2 rows appended), a second merge refused.
  - **Dependency:** openpyxl added to the root dev group; `uv.lock` and `extractor_mvp/uv.lock`
    relocked (the latter records the root's dev group, one line).

No model calls; no paper text in the repository.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `4d403c9`, then this entry.

## 2026-11-09 (afternoon) — the resolution call; value checks for numbers and tool names; one multiplication glyph; the GROBID ref-target hop

The author's five items, in priority order; all five done.

- `9badfb8` — the code for items 1 to 4.
  - **Item 1, `resolution_call.py`:** one tool-calling call after the software scan and call R.
    It replaces `motion_inference.infer_motion_method`, which no longer runs in `extract()`.
    Provenance is decided by code: INFERRED_DEFAULT when the KB confirms the tool, INFERRED_MODEL
    otherwise ("inferred by the model, unconfirmed"), EXTRACTED for a stated sub-item whose quote
    resolves. The paper's phrase stays the EXTRACTED method; only a MISSING or DEFERRED method
    gets the KB-confirmed program on its arm.
  - **Item 2, `quote_support.py`:** literal matching for numbers and tool names only (the frozen
    tool-shape test); number words read as digits. The tool-shape test misses names such as
    FreeSurfer and topup; those go to the checking pass. `rechecks.checker_supplied` renders
    `[checker-supplied]`.
  - **Item 3, `span_resolver.py`:** the multiplication sign, U+2AFB and U+03EB fold to x; /C2,
    U+00C2 and x fold between digits; ligatures fold.
  - **Item 4 (built by a subagent, checked here):** `grobid_source.py` and `citation_hop.py`
    follow `<ref target>` to the `<biblStruct>`, in the paper's or the supplement's TEI.
  - **Tests:** 13 existing tests restated to the new rules. Mutations killed: 10 of 10 on items 1 to
    3 (one survivor at first, then killed by a new test) and 11 of 11 on item 4.
- `971b2b5` — **the metered run at `9badfb8` found two problems.**
  - The model echoed the KB index prefix ("tool spm"), so no answer matched a KB id.
    `resolution_call.kb_id` now maps answers through `recognize` / `recognize_tool`.
  - The stored-record re-check now covers the motion method. `scripts/recheck_records.py` added.
- `31db9f4` — a re-render shows a record's resolution call in place of its stored lookup clause, and
  `docs/findings/resolution_and_rechecks_v1.md`.
- **KB:** fmri-defaults-kb `263e461` (CONN in `kb/pipelines`, SPM Realign at all seven GitHub
  tags) and its DEVLOG `5df094f`; CI pins `5df094f`.
- **Results (counts only):**
  - Unverifiable fields across the 45 stored records: 222 before, 150 after the no-model re-check,
    140 after 10 checker-supplied values. dimitrova_2002 goes from 6 to 0. agtzidis_2020 has 5 of
    its 7 quote failures restored.
  - Items 1 and 4 on seven papers at `971b2b5`: $0.0859, 7 calls. Six realignment tools are
    KB-confirmed; cattarinussi's is unknown. The superseded run at `9badfb8` cost $0.0855.
  - **Cattarinussi's hop does not reach hagler_2019.** "[3,][4]" is in the supplement and points at
    its b2 and b3; Hagler 2019 is its b1.
- Gate: extractor_mvp 919 passed, ruff / format / mypy clean; root 278 passed.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `9badfb8`, `971b2b5`, `31db9f4`, then this entry; fmri-defaults-kb `263e461`, `5df094f`.

## 2026-11-09 (evening) — the reconstructed preprocessing as pseudo-code

- `74dc5ca` — **`pseudocode.py`:** `## Reconstructed preprocessing` in the report and
  `<paper>.preproc.txt` beside it (aespa-report), from the stored record with no model call.
  - **Layout:** one line per step in the record's order (the paper's where stated; template order
    said in the header). Function-call syntax with named arguments.
  - **Tags:** every argument is tagged [E] quote-backed, [D] KB default with source, [M] model
    inference unconfirmed (resolution call, checker-supplied), [C] from a cited paper (hop value,
    prior publication, or `see("<ref>")`), [?] not reported, or [x] stated not performed (the
    step as one line).
  - **Comments:** a quote clipped to 80 characters, or the KB source.
  - **Omissions:** fields the extractor never examined are left out, and a step with nothing
    reported is one [?] line.
  - **Header and footer:** the header gives the pipeline and resolved pipeline, tool versions,
    data release and order; the footer gives the COBIDAS section's mandatory-row lines.
  - **Streams:** one block per stream when steps carry `applies_to`, which no schema version does
    yet. Otherwise one block, with a note when the checking pass reports more than one variant.
- `6946523` — an empty KB value renders as `none`, not as the string "None" (found on sims_2021).
- **Gate:** 45 stored records (`results/corpus_full_v1_rechecked`) render every existing section byte
  for byte; 43 gain the block (the two not-fMRI stops none). A one-character change is detected.
  Tests: 9 on a synthetic record carrying every tag; 9 mutations killed. extractor_mvp 928 passed;
  root 278 passed.
- **Seen in the renders, not fixed here:** yassa_2010's "co-registered to correct for head motion"
  sentence is still extracted as a coregistration with performed = True. Item 1's instruction is in
  the resolution call only; the extraction prompt that fills the coregistration field is unchanged.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `74dc5ca`, `6946523`, then this entry.

## 2026-11-09 (night) — the KB additions wired into the resolution call; a six-paper dry run

The author's KB list ahead of the 45-paper re-run.

- **KB** (fmri-defaults-kb `5b54ee9`, DEVLOG `0fecffb`):
  - pipelines `abcd_daic` (3dvolreg), `abcd_bids` (MCFLIRT, checked at every DCAN release) and
    `dparsf` (SPM Realign); `tools/bioimage_suite`;
  - `kb/datasets`: HCP S900/S1200 (v3.1 as their manuals state it), HCP-D 2.0, ABCD 3.0/4.0/5.0,
    NDA collection 3165;
  - realignment defaults for SPM12 r7771, MCFLIRT and 3dvolreg, each from the program's own source
    file, help text or docs. Anything without a source is omitted (MCFLIRT's reslice default).
- `ea6c946` — the resolution call:
  - **Pipeline:** a data release, or a release alias, resolves the pipeline "via data release".
  - **Tool:** a KB pipeline's documented package confirms the tool when the model names none.
  - **Sub-items:** the KB tool defaults fill reference scan, interpolation and similarity metric as
    INFERRED_DEFAULT with their source. This happens only for a tool the paper names that no KB
    pipeline wraps, and not when the paper states another version (SPM99 against SPM12).
  - **CI:** pins `0fecffb`.
  - **Tests:** 930 passed; 7 mutations killed. The 45 stored records re-render byte for byte.
- **Dry run** (metered, pinned at `ea6c946`, under `caffeinate -i`, written to the scratchpad
  only): cattarinussi, marek, sims, yang, achuthan and yassa. 6 calls, $0.0774.
  - All six realignment tools are KB-confirmed:
    - four as their pipeline's default: cattarinussi via abcd_daic, sims and yang via
      hcp_minimal, and marek, which resolves to abcd_bids and names FSL;
    - two named in the paper: achuthan's SPM (inside CONN) and yassa's AFNI.
  - **Tool defaults:** applied for yassa only (AFNI 3dvolreg: reference, interpolation, cost). The
    other five run inside a KB pipeline, so the defaults are not applied, and the model's
    sub-items stay "unconfirmed".
  - **The data-release path did not fire:** in all six the model's own pipeline answer resolved
    first, so that path is so far exercised only by tests.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `ea6c946`, then this entry; fmri-defaults-kb `5b54ee9`, `0fecffb`.

## 2026-11-09 (late) — configurable realignment in the resolution call; three C-PAC lookups

- `9093f01` — **the resolution call reads a pipeline's realignment at the versions that apply.**
  - **Configurable at those versions:** the default is INFERRED_MODEL ("pipeline default; the
    pipeline lets the user choose"), never INFERRED_DEFAULT, and never fills the method arm.
  - **Read in a cited paper by a hop:** EXTRACTED [C].
  - **Findings:** `docs/findings/realignment_configurable_v1.md`.
  - **KB** (fmri-defaults-kb `20b210a`): the field for every pipeline, with source lines. It
    corrects hcp_minimal (v3.4.0 is FLIRT-based, not MCFLIRT) and the ccs script path. CI pins
    `cd22005`.
- **Lookups (no model calls):**
  - NITRC 9275, oconnor ref 64, is served: an HBN-SSI C-PAC config, sha256 7897a6f1…f532af. It
    has no motion-correction setting.
  - Hong et al. 2019 is not on disk (doi:10.1038/s41467-019-08944-1).
  - vanderwal's C-PAC sentence cites only Avants 2008.
- **What they resolve to:**
  - oconnor (0.4.0, never released; read at 0.3.9.1 and 1.0.0) and vanderwal (0.3.9.1 by date):
    3dvolreg, INFERRED_DEFAULT. No C-PAC release before 1.6.2 offers a choice, so vanderwal is not
    configurable-default as asked.
  - weber (1.8.7 by date): 3dvolreg, INFERRED_MODEL, configurable default.
- Tests: 938 passed; root 278.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `9093f01`, then this entry; fmri-defaults-kb `20b210a`, `cd22005`.

## 2026-11-09 (night, 2) — HCP releases resolve to FLIRT; Europe PMC hop; shared rules; corpus_full_v2; the freeze tag moved

- `1b9265e`
  - **The resolution call:** a data release's pipeline version, which the provider applied, now
    outranks the date-inferred version. HCP S900/S1200 (v3.1) resolve into the FLIRT range as
    INFERRED_DEFAULT.
  - **The hop:** an entry with no PDF on disk is read from Europe PMC's open full text. The DOI is
    the entry's own, or the one CrossRef records for its reference text.
  - **The hop follows every citation of a deferred step** across the paper and its supplement.
  - **The four rules** are in the extraction and coverage prompts and in the checking pass. The
    pre-registered motion stanza is unchanged, because its probe recorder refuses any other.
  - **Provider-applied steps** are marked `applied_by=data_provider`.
- `5dd74fa`
  - **The fix:** a hop's tool answer is now EXTRACTED [C].
  - **How it was found:** the first run at `1b9265e` was stopped after 8 papers ($3.8094 metered,
    kept in `results/corpus_full_v2_aborted_1b9265e`) because cattarinussi's hop to Hagler 2019 was
    read only from `fields`.
- **KB** (fmri-defaults-kb `3e9c6a3`, DEVLOG `2883fcb`)
  - `realignment_tool_at`, and the hcp_minimal FLIRT range sourced to Glasser 2013 and the v3.1 and
    v3.4.0 tags.
  - The note the author asked for ("the v3.1 tag is not public") was not written: HCPpipelines v3.1
    exists, and was read.
- `5773e4e` — `docs/findings/corpus_full_v2.md` and `docs/findings/preproc_all_45.txt`.
  - **The run:** all 45 papers at `5dd74fa`: 38 full reports, 5 `methods_not_found`, 2 not-fMRI
    stops, $31.3235.
  - **glasser2016:** its supplement was placed beside it at the author's request, and it was re-run.
  - **gracia-tabuenca:** re-run after a network outage.
  - **Unverifiable fields:** 222 → 72.
  - **Scorer states on the 19:** unchanged.
  - **cattarinussi → Hagler 2019:** EXTRACTED [C], AFNI's 3dvolreg.
  - **weber → Hong 2019** via Europe PMC: the cited sentence names no program, so the tool stays the
    configurable default.
- **Tag `sfn2026-freeze` moved** from `58d3b64` to this entry's commit, at the author's request.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `1b9265e`, `5dd74fa`, `5773e4e`, then this entry; fmri-defaults-kb `3e9c6a3`, `2883fcb`.

## 2026-11-09 (night, 3) — the realignment tool by precedence; resolved_tool in the motion labels; the freeze tag moved again

- `7d96e0b`
  - **The tool by precedence:** a program the paper names (EXTRACTED), then a cited program
    (EXTRACTED [C]), then a named package (INFERRED_DEFAULT), then a pipeline (INFERRED_DEFAULT, or
    INFERRED_MODEL when configurable or version-dependent), then the model. A lower tier never
    overrides a higher one, and a disagreement is kept as "conflict: paper names X, pipeline
    default Y".
  - **The package tier** reads the mention's use: bound to the step, or to the preprocessing or
    analysis as a whole. An APPLY use does not count, and two packages are not attributable.
  - **The raw answer is stored** from now on.
  - **`reresolve.py`** re-resolves stored records with no model call.
  - **The motion labels:** `resolved_tool` and `resolved_basis` are filled by code for the 9
    named_tool labels; the other 10 are left blank for the author. `score_motion_resolved` added.
  - Tests: extractor_mvp 967 passed; root 287. CI pins KB `8ea0350`.
- **KB** (fmri-defaults-kb `ef27524`, DEVLOG `8ea0350`): `recognize_program`.
- `c776c36` — `docs/findings/resolution_precedence_v1.md`.
  - **The 45 re-resolved, no model call:** 18 rows changed, 2 of them display only.
    - derosa → fsl MCFLIRT (FSL named; conflict with CONN's SPM).
    - greene → spm Realign (SPM12 named; conflict with HCP's FLIRT).
    - glasser_2013 → FLIRT, EXTRACTED.
    - ciric, hermans, ladouceur and hagler → EXTRACTED (program named).
    - dimitrova and liu_2005 → model-only (no qualifying package use).
  - **The raw answers** for records before `7d96e0b` are rebuilt from the stored resolution.
  - **Resolved-tool score on the 19:** KB-confirmed 8 agree, 0 disagree, 5 label blank; model-only
    0 / 1 / 5.
- **Tag `sfn2026-freeze` moved** from `4b909b6` to this entry's commit, at the author's request.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `7d96e0b`, `c776c36`, then this entry; fmri-defaults-kb `ef27524`, `8ea0350`.

## 2026-11-10 — agent prototype on the 19 labelled papers, scored against corpus_full_v2

- `1e48066` — `docs/findings/agent_proto_v1.md` and `docs/findings/agent_proto/`. An experiment
  outside the pipeline; no repo code changed.
  - **The agent:** v2 tools (the methods text up front; outline, search and read; reference lists
    of the paper and of an opened reference, 2 citations deep; the defaults KB), one submit, six
    provenances (EXTRACTED, CITED, DEFERRED_UNREAD, KB_DEFAULT, MODEL, NOT_REPORTED), quotes
    checked with `span_resolver`.
  - **The runner:** Sonnet 4.5 (the pipeline's model) through headless Claude Code on the author's
    plan. The only command is the paper's wrapper; the only writable file is its `submit.json`.
  - **The 19, agent / pipeline:**
    - motion 6 / 8 agree;
    - resolved tool, KB-confirmed agree 8 / 8;
    - smoothing 12 / 13 agree;
    - filtering 11 / 11 agree.
  - **Calls and cost:** 453 turns, USD 12.82 API-equivalent, against 208 calls, USD 11.33 metered.
  - **All 23 runs submitted.** 11 refusals (`cat`, `ls`) in 8 runs.
  - **Variance:** three papers run twice give the same tool and the same three states.
  - **The scripts are archived verbatim as `.py.txt`.** The ruff hooks would rewrite a `.py`, and
    the doc cites the hashes of what ran.
- **Bedrock before it:** USD 24.28 metered over 8 batches, all stopped or crashed.
  - Throttled to about 1 call a minute after a 23-run burst; one refusal read "Too many tokens per
    day".
  - The account's listed Sonnet 4.5 quotas are 50 requests and 5,000,000 tokens per minute; the
    quota that throttled is not determined.
  - A DNS outage ended the last batch.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `1e48066`, then this entry. The tag `sfn2026-freeze` is not moved.

## 2026-11-10 (2) — CONN's realignment settings fill the motion sub-items; the freeze tag moved

- **KB** (fmri-defaults-kb `e2364e6`, DEVLOG `baf06f4`): `realignment_settings`.
  - **CONN:** conn_setup_preproc.m was read at all 7 listed tags. The realign&unwarp step sets
    eoptions.rtm=0 (register to first) and, from v22.06.27, uwroptions.mask=1. It leaves einterp,
    quality, sep, fwhm and uwroptions.rinterp to SPM.
  - **SPM:** `unwarp_defaults` records the Realign & Unwarp job's defaults at r7771.
- `0214e79` — the resolution call:
  - **When the settings apply:** a KB pipeline wraps the resolved tool and the KB records its
    `realignment_settings`.
  - **What they fill:** the sub-items, as INFERRED_DEFAULT with `set_by` (pipeline or inherited).
    An inherited setting's source is the CONN line plus spm_defaults.m.
  - **When they don't:** a tool the pipeline does not wrap, a stated tool version outside the
    documented one, or a setting whose value differs across versions.
  - **Tests and gates:** extractor_mvp 973 passed (coverage 90.03%); root 287 (95.21%). Two
    mutations caught: the wraps check, and the range filter.
  - **CI** pins KB `baf06f4`.
- **Re-resolved from stored answers, no model call**
  (`results/corpus_full_v2_conn_settings`). Text was read from the cached GROBID TEI under each
  record's own text source; the GROBID server was down.

  | paper | sub-item | before | after |
  |---|---|---|---|
  | achuthan_2023 | reference_scan | first volume (INFERRED_MODEL) | register to first (INFERRED_DEFAULT, set by CONN) |
  | | interpolation | 4th degree B-spline (INFERRED_MODEL) | estimate: 2nd degree B-spline; reslice: 4th degree B-spline (INFERRED_DEFAULT, inherited) |
  | | similarity_metric | least squares (INFERRED_MODEL) | least squares (INFERRED_DEFAULT, inherited) |
  | | susceptibility_correction | unwarping (EXTRACTED) | unchanged |
  | schwartz_2018 | reference_scan | first volume (INFERRED_MODEL) | register to first (INFERRED_DEFAULT, set by CONN) |
  | | interpolation | trilinear (INFERRED_MODEL) | estimate: 2nd degree B-spline; reslice: 4th degree B-spline (INFERRED_DEFAULT, inherited) |
  | | similarity_metric | least squares (INFERRED_MODEL) | least squares (INFERRED_DEFAULT, inherited) |
  | | susceptibility_correction | unknown | unchanged |
  | li_2024 | all four | SPM Realign defaults (register to mean) | unchanged: no pipeline resolved; realignment in SPM12, CONN used after it |

  The control, derosa_2025 (FSL named inside CONN), is unchanged. Its reason now reads "the tool
  (fsl) is not the one conn wraps (spm)".
- **Tag `sfn2026-freeze` moved** from `3fa32b6` to this entry's commit, at the author's request.

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `0214e79`, then this entry; fmri-defaults-kb `e2364e6`, `baf06f4`.

## 2026-11-11 — KB and labels after the freeze: washu_4dfp, verification, resolved_tool on all 19

`sfn2026-freeze` is **not moved**. The poster's numbers stay at `e437668`, which pins KB `baf06f4`.
Everything below is the post-freeze state.

- **KB** (fmri-defaults-kb `5ffc547`; DEVLOG `7b1e9f7`, `f6fb7e9`, `84d417b`; CI fix `f176e24`):
  - washu_4dfp (cross_realign3d_4dfp, manual, no reference frame asserted, paper-anchored Power2014);
  - `verification` on every realignment entry;
  - the AFNI timeline (3dvolreg documented from 2.21, November 1998; imreg/2dImReg as the 2D
    alternatives);
  - `realignment_settings` by version for fmriprep, cpac and hcp_minimal (two blocks);
  - FSL's reslice and flirt defaults.
- `501588a` — **the motion workbook alone** (sha256 1ef2cc6f42bff106213e3a3c1f2c7e1029b4d46216b6b33ad0b20a89aaab380f,
  22,980 bytes; the committed blob verified).
  - resolved_tool/resolved_basis set for 10 rows by the author's decisions of 2026-11-10/11.
  - Column U, resolved_adjudication: "author ruled 2026-11-11; assistant proposed".
  - 31 cells, none previously set; no other cell changed.
- `9915933` — the renderer and the scorer; CI pins KB `84d417b`.
  - **The renderer:** the program's [D] now carries the KB's verification, e.g. [D: manual].
  - **score_motion_resolved:** an unknown group, and the package-only and "unknown" label forms.
  - **Tests and gates:** extractor_mvp 976 passed (coverage 90.06%); root 295 (95.21%).
- **Re-resolved from stored answers, no model call:** poldrack_2015 and power_2014 are unchanged.
  - Their stored pipeline answers are "hcp_minimal" and "none". Resolution maps only the model's
    pipeline answer (and data releases) to the KB, so the new WashU entry is not reached. A new
    resolution call, or a rule reading the paper's own words ("a pipeline developed at Washington
    University, St Louis"), would be needed.
  - poldrack stays model-only fsl (HCP version-dependent); power stays unknown.
- **score_motion_resolved on the 19** (`results/corpus_full_v2_post_freeze`: the re-resolved
  records, with poldrack and power re-resolved):

  | group | agree | disagree | label blank |
  |---|---|---|---|
  | KB-confirmed | 13 | 0 | 0 |
  | model-only | 2 | 2 | 0 |
  | unknown | 1 | 1 | 0 |

  - Model-only agree: binder (afni, no program), weber (afni 3dvolreg). Model-only disagree:
    poldrack (labelled 4dfp, record fsl), and liu_2005 (held out).
  - Unknown: braun agrees (unknown); power disagrees (labelled 4dfp, record none).

`docs/design/DESIGN_applies_to.md` stays staged, uncommitted.

Commits here: `501588a`, `9915933`, then this entry.

## 2026-11-11 (2) — option inventories for fMRIPrep and C-PAC (KB); CI pin

- **KB** (fmri-defaults-kb `e66d7d3`, DEVLOG `4fb49dc`): every fMRIPrep CLI option (91, over 21
  versions) and every C-PAC default-config key (766, over 34 versions), extracted at each tag.
  - Also the values their code fixes (fMRIPrep 32 parameters, C-PAC 19).
  - Lookups: `pipeline_options`, `step_parameters`, `options_at_date`. From a paper's date,
    they give the version released by then, its earlier alternatives, and each one's options
    and fixed values.
  - C-PAC 0.3.2-1.0.2 options are flagged as from a shipped example config.
- `c75331f` — CI pins KB `4fb49dc`. extractor_mvp 976 and root 295 passed against it. No agent code
  changed; nothing reads the inventories yet. Using them for the pseudo-code is the next step.

`sfn2026-freeze` stays at `e437668`; this is post-freeze. `docs/design/DESIGN_applies_to.md` stays
staged, uncommitted.

Commits here: `c75331f`, then this entry.

## 2026-11-11 (3) — the option inventories' gaps filled; the pseudo-code shows release defaults

- **KB** (fmri-defaults-kb `ff83a7f`, DEVLOG `57bf49c`): the inventories filled out.
  - Every release tag (fMRIPrep 143, C-PAC 34).
  - C-PAC's GUI defaults wherever the GUI exists (0.3.2-1.8.0).
  - C-PAC's own 1.7-1.8 key map.
  - Curated step maps, and step_defaults / options_at_date by date.
- `7a43a75` — the pseudo-code, for a paper resolved to fMRIPrep or C-PAC: a comment block of what
  the pipeline's releases would have run, step by step.
  - **Which releases:** the release the paper states, else those out by the paper's date (the
    PDF's creation date): the latest, plus the last release of each of the two minor versions
    before it. An earlier candidate is named where it differs.
  - **C-PAC:** the GUI value beside the config value, and a note for a shipped example config.
  - **Tagged** [D: KB option inventory]; comments only.
  - **Examples:**
    - oconnor_2017 (C-PAC, PDF dated 2017-03-16): 1.0.1 and 0.3.9.1, fwhm=[6] (GUI: 4).
    - hermans_2024 (fMRIPrep, 2024-09-11): 24.0.1, 23.2.3 and 23.1.4, with --bold2t1w-dof=null
      [23.2.3: 6] beside --bold2anat-dof=6, the 24.0 rename.
  - **Tests and gates:** extractor_mvp 979 passed (coverage 90.07%); root 295 (95.21%). Two
    mutations caught (the GUI annotation, the stated release).
  - **CI** pins KB `57bf49c`.

`sfn2026-freeze` stays at `e437668`; post-freeze. `docs/design/DESIGN_applies_to.md` stays staged,
uncommitted.

Commits here: `7a43a75`, then this entry.

## 2026-11-11 (4) — the pipeline-defaults block's date and header

- **KB** (fmri-defaults-kb `7649464`, DEVLOG `12a82e3`): step-option claims, tested at every
  claimed release (the author's item 2).
- `a0ede47` — the date (the author's item 1).
  - **Order:** a stored paper_date; CrossRef's issued date for the paper's own DOI (page-1 DOIs,
    title match >= 0.90); the printed accepted date, then the printed received date; the PDF's
    creation date.
  - **Privacy:** generic client name, no email. The cache keeps {matched, issued} per sha256 of
    the DOI, so no DOI is stored or printed.
  - **Header:** "<pipeline>: not stated by the paper; pipeline defaults at candidate releases,
    out by <date> (<which date>)".
  - **Examples:** oconnor_2017 the printed accepted date (2016-12-05; the PDF said 2017-03-16);
    hermans_2024 the CrossRef issued date (2024-10-01); vanderwal_2016 the CrossRef issued date
    (2016-11-02).
  - **Tests and gates:** extractor_mvp 988 passed (coverage 89.99%); root 295 (95.21%). Two
    mutations caught (the title gate, accepted before received).
  - **CI** pins KB `12a82e3`.
- **Another session's staged files** were not touched and not committed: 20 files, including
  .gitignore, ground_truth/ label CSVs, corpus_paths.py and test_heldout_quote_redaction.py.

`sfn2026-freeze` stays at `e437668`; post-freeze. `docs/design/DESIGN_applies_to.md` stays staged
until Stage 1 lands.

Commits here: `a0ede47`, then this entry.

## 2026-11-11 (5) — DESIGN_applies_to Stage 1 (built, no re-run)

- `94fd078`, the author's forks: A1, B1 (normalized same-string match plus the same-phrase
  instruction), C2, D1, E2, F1.
  - **Schema 0.7.0** (additive re-stamp): the `Varied` arm and `step_order_parts`
    ("by_part"). Every stored value stays `Extracted`, i.e. "all".
  - **Prompts:** one shared variant paragraph in the extraction, T and S prompts, with no
    corpus example. The checking pass judges `<field>[<part>]` lines; `multiple_pipelines` is
    asked nowhere now. Five hashes re-pinned with dated notes (a new vintage, not yet drawn).
  - **Render:** variant lines; a "Values differ by" header (stored records keep their old
    warning line); D1 counting; pseudo-code one block per part.
- **Scorer** (`applies_to_scoring.py` in `score_smoothing_filtering.py`), on stored
  `batch_coverage_v4`: collapsed for chen_2015 and ciric_2017 (smoothing), and chen_2015 and
  power_2014 (filtering).
  - tang_2025 has no record in that vintage.
  - Single-stream rows are unchanged against the HEAD script.
  - Equality skips a field the record's schema lacked (`pass_type` before 0.6.3).
- **Checks:**
  - 68/68 reports identical vs `868ec27` (a1 19, coverage_v4 18, stress_v1 12,
    corpus_grobid_v1 19); positive control 12/12 changed.
  - 18 mutations, each diff non-empty, all killed. The first KB-gate test was vacuous
    (`_find_step` does not know `spatial_smoothing`); it was rewritten on
    `temporal_filtering` with a control.
  - extractor_mvp 1015 passed (90.20%); root 300 (95.38%).
- **Not done here:** no `applies_to` column in the label CSVs. No case varies in those fields,
  and another session has them staged. The scrub, nuisance and step-order labels of the case
  papers are the author's to key before Stage 2.
- **Untouched:** the other session's 19 staged files are not committed.

`sfn2026-freeze` stays at `e437668`; post-freeze.

Commits here: `94fd078`, then this entry.

## 2026-11-11 (6) — labeler and merge path for the remaining COBIDAS rows (no extraction change)

- `4d779a3`, the author's request of the same day.
  - **Labeler:** new cards for slice_time_correction, nuisance_regression (compcor, ica_denoise as
    sub-cards), volume censoring (scrub, despike as sub-cards), nonsteadystate_removal,
    coregistration, distortion_correction, brain_extraction, segmentation and
    intensity_correction.
    - Each card has the five states and the step's `*_FIELD_META` names as free-text "as
      stated" boxes. `performed` is not a box; the state carries it.
    - Each card also has applies_to with "add stream", quote via selection and notes.
    - The help panel gives the five standing rulings. Checked in the browser pane: sub-cards
      nest, the export carries the new keys, and the filled-without-state and repeated
      applies_to checks fire.
  - **Workbook:** `ground_truth/preproc_rows_labels_v1.xlsx` has a README (vocabulary, rules,
    rulings, columns) and one sheet per card and sub-card (12), each with the state dropdown.
    It is created empty by `scripts/make_preproc_rows_workbook.py`, which refuses to
    overwrite.
  - **Merge:** `merge_labels.py` writes those sheets under the same refuse-on-existing rule. It
    saves a workbook only when it appended to it, so the motion and smoothing/filtering
    workbooks are untouched by a rows-only merge (tested on copies).
  - **Walk list and progress:** `preproc_rows_walk_v1.csv` holds the 19 corpus ids (the
    smoothing/filtering workbook's).
    - `preproc_rows_progress_v1.csv` has one row per paper, a column per sheet and
      `last_merged`.
    - The merge adds the row counts; a dry run or a refusal leaves it unchanged.
  - **Scorers:** `preproc_rows_scoring.py` and 12 `score_rows_<sheet>.py`, pre-registered
    before any label exists. The test pins each file's sha256 (rules file `b7e49ab1…`).
    - Scoring: state by `kind_state`; values as stated (numbers digit-exact, units never
      converted; terms against verbatim or resolved; lists item by item); applies_to classes.
    - Records: the newest results dir holding every walk paper (today
      `corpus_full_v2_post_freeze`).
    - The no-labels run prints the expected schema and exits 0 (all 12, against the real
      empty workbook).
- **Columns follow `*_FIELD_META` source order,** read once at import. An existing test
  (`test_step_bijection_rejects_missing_registry_entry`) monkeypatches an entry out and back
  in, which moves it to the end of the dict for later tests. That test was left alone. Note
  that `model_fields` order differs from `*_FIELD_META` order for 5 of the 12 steps.
- **Checks:**
  - 68/68 identical vs `11901e7` (a1 19, coverage_v4 18, stress_v1 12, corpus_grobid_v1 19);
    positive control 12/12 changed.
  - 16 mutations, each diff non-empty, all killed. One survived first: the canned record has
    no extracted `performed`; a test with one was added.
  - One equivalent mutation was not run: progress counts adding vs overwriting cannot differ
    under refuse-on-existing.
  - Root 313 passed (95.38%); extractor_mvp 1044 passed.
- **Untouched:** the other session's 19 staged files are not committed.

`sfn2026-freeze` stays at `e437668`; post-freeze.

Commits here: `4d779a3`, then this entry.

## 2026-11-11 (7) — the public repo: held-out prose and local paths

Both commits are by the author's instruction, after 17:00, with no override.

- `81dbb77`: the security-scan session's 19 staged files, committed as staged. It verified them
  green at `4786707`, and so did I: root 313, extractor_mvp 1044.
  - `corpus_paths.py` replaces 11 hardcoded home-directory corpus paths.
  - Held-out `supporting_quote` and `notes` are withheld at derive time, and the two CSVs are
    regenerated.
  - `.gitignore` covers the `sfn_review*.xlsx` workbooks.
  - `CORPUS_AND_QUOTATION.md` is new.
- `18dce1d`: the author's ruling (option 2, untrack).
  - The six `ground_truth/*.xlsx` label workbooks are removed from the index (`git rm --cached`;
    the files stay on disk) and added to `.gitignore`. Examples will be published deliberately
    later.
  - `merge_labels.py` writes a held-out paper's `quote`/`notes`/`method_quote` cells as a
    marker, and appends the prose to the gitignored
    `ground_truth/heldout_label_prose.local.jsonl`. States and values are written as for any
    paper.
  - Tests that read the real workbooks skip in CI with that reason; every merge test builds its
    own.
  - Checks: 5 mutations, each diff non-empty, all killed. Without the workbooks, root gives 313
    passed and 3 skipped; with them, 316. extractor_mvp 1044.
- **Not undone:** the workbooks and the earlier CSV prose remain in git history. No history
  rewrite was made (`CORPUS_AND_QUOTATION.md` gives why).

Commits here: `81dbb77`, `18dce1d`, then this entry.

## 2026-11-11 (8) — DESIGN_applies_to Stage 2: the variant papers re-run

- `7733759` — `docs/findings/applies_to_stage2.md` (numbers and quoted lines only).
- **Run:** nine papers with `aespa-report` defaults, from a worktree pinned at `4786707`
  (imports confirmed from it), KB `12a82e3`, GROBID 0.9.1-crf, under `caffeinate -i`, into
  `results/applies_to_v1`.
  - $7.3483 metered over 118 calls, 1836 s.
  - 8 reports. yang_2025 is `extraction_failed`: all three attempts gave `base_pipeline_ref`
    as extracted with no quote. It succeeded in `corpus_full_v2` and was not re-run.
- **Scored vs the coverage_v4 baseline:** chen_2015 (both sheets), ciric_2017 (smoothing) and
  power_2014 (filtering) are still collapsed. tang_2025 now has a record: 3 label variants
  matched correct, 1 missed, 1 spurious.
- **Observed, not fixed here:**
  - chen_2015 returned no field with a part.
  - ciric_2017 gave one variant per model (14 models) where C2 asks for one compared-models
    entry.
  - power_2014's three nuisance fields carry the C2 phrase as a value, not null, so the code
    read them as ordinary variants and marked them unverified.
  - All 25 diagnostics on parts are `applies_to_unverified` (one per field); 50 values were kept
    unverified. (Corrected: this line first read "30 of the 38", a figure I did not compute.)
- The security-scan session's four further staged files are not in these commits (they await
  the author's own word).

`sfn2026-freeze` stays at `e437668`; post-freeze.

Commits here: `7733759`, then this entry.

## 2026-11-11 (9) — the security session's four follow-ups; yang_2025 re-run

- `2496d88` — the security-scan session's four staged files, by the author's direct instruction.
  - `CORPUS_AND_QUOTATION.md`: the merge_labels.py path is corrected, and its merge-path paragraph
    is moved to the past tense.
  - The deriver comments and the redaction test no longer state a count of `_HELD_OUT` copies.
  - Root 316 passed, extractor_mvp 1044.
- `b7e28cc` — yang_2025 re-run at the author's instruction, from the worktree pinned at `4786707`.
  - Into `results/applies_to_v1_yang_rerun`: success, 8 calls, $0.5723, 119.7 s, no field with a
    part.
  - Stage 2 total: $7.9206; 9 of 9 papers reported.

Commits here: `2496d88`, `b7e28cc`, then this entry.

## 2026-11-11 (10) — applies_to Stage 2b

- `1cb7383` — the author's items 1-5 (DESIGN_applies_to.md §9).
  - **Compared models:** one variant per described model. The null "varied across compared models"
    entry is used only when the models are undescribed, and the phrase is recognised in the value
    or in `applies_to`.
  - **Pseudo-code:** a part table for more than four parts that differ only on confound fields.
  - **The two part rules** are in `PREPROCESSING_RULES`, so they reach the extraction prompts and
    the checking pass. Five prompts were re-pinned with dated notes, a new vintage.
  - **`applies_to`** is looked for in the whole methods text, with its location kept (schema
    0.7.1: `StepOrderPart.applies_to_spans`, an additive re-stamp).
  - **`base_pipeline_ref`:** a bare citation marker with no quote is a deferral grounded on its
    sentence, never a validation failure.
  - **`merge_labels`** fails closed.
  - **Variant spans** get full-paper offsets.
  - **Checks:** 12 mutations, each diff non-empty, all killed. The gate is 68/68 plus 8/8
    (`applies_to_v1`) identical vs `c96a804`; positive control 12/12. Root 318, extractor_mvp 1055.
- `5741b6d` — `docs/findings/applies_to_stage2b.md`.
  - **Run:** chen_2015, gracia-tabuenca_2024, power_2014 and ciric_2017, from a worktree pinned at
    `1cb7383`, under `caffeinate -i`, into `results/applies_to_v2`. $3.2618 metered over 44 calls.
  - **Smoothing:** chen_2015 and ciric_2017 are no longer collapsed. 3 label variants matched
    correct, 1 missed, 2 spurious.
  - **Filtering:** chen_2015 is missed. Its record has the ReHo part with the right band, but the
    label quote begins with "…", so the overlap test finds no match.
  - power_2014's filtering spans all failed to resolve this draw; ciric_2017 is split.
  - gracia-tabuenca_2024 still has no parts.
  - ciric_2017 has 17 parts and smoothing differs among them, so no compact table was rendered.
  - chen_2015 spells one part two ways across fields, and the same-string rule does not join them.

`sfn2026-freeze` stays at `e437668`; post-freeze.

Commits here: `1cb7383`, `5741b6d`, then this entry.

## 2026-11-11 (11) — applies_to Stage 2c

- `97218c7` — the author's items 1-3 (DESIGN_applies_to.md §10).
  - **Scorer:** leading and trailing ellipses and quote marks are stripped before the overlap test.
    A label variant with no quote, or no overlap, is then matched by part name (same string, or
    same content words). Quote overlap runs for every label first. `FieldScore.routes` records the
    route; the scope table has two new columns for it.
  - **Pseudo-code:** more than four parts gives every step once and a table per step whose fields
    differ, whatever the fields. A row is printed for each part that states one of them.
  - **Part joins** (`part_names.py`): content-word subset after dropping punctuation, parentheses
    and stopwords. Never two names that one field carries side by side, and never an ambiguous group.
    "a" is kept as a content word, because it labels parts ("Model A").
    - Every join and refusal is logged in the record's `part_joins`. Joins are shown in the header
      line and the pseudo-code.
    - The scorer's streams, the pseudo-code's parts and the header group by the joined key.
  - `scripts/rerender_records.py` re-renders stored records with no model call.
  - **Checks:** 16 mutations, each diff non-empty, all killed. Gate 68/68 + 8/8 (`applies_to_v1`)
    identical vs `755508c`; positive control 12/12. Root 318, extractor_mvp 1061.
- `2ceea60` — `docs/findings/applies_to_stage2c.md`.
  - **Records:** the four Stage 2b records (`results/applies_to_v2`), re-rendered into
    `results/applies_to_v2c`, no model call. The render path reproduces all 8 stored files at
    `755508c`.
  - **chen_2015 filtering, ReHo:** now matched correct by quote (band and pass type agree).
    ALFF/fALFF is still missed: the record has no filtering part for it. No other row moved.
  - **The name fallback** matched nothing on these four papers.
  - **One join:** chen_2015's "global connectome (DCw and ECw)" into "global connectome metrics
    (DCw, ECw)".
  - **ciric_2017:** 17 parts as tables by step, 155 lines against 368. One part, "all regressors",
    is `temporal_filtering.applied_to`'s value taken as a part.
  - **power_2014 (diagnosis):** the filtering quote joins two sentences and skips the one between
    them, so `quote_not_found`. The text layer is unchanged: same source, same slice, and the
    Stage 2 quotes resolve at their stored offsets.
  - **gracia-tabuenca_2024 (diagnosis):** the rest-fMRI paragraph is in the slice, the sentence
    straight after the 0.9 mm scrub sentence. No extraction call returned a part. The checking pass
    flagged MISSED with per-part values (0.9 mm task, 0.2 mm rest).

Commits here: `97218c7`, `2ceea60`, then this entry.

## 2026-11-11 (12) — four more labeler rows

- `185a0cb` — the author's request: cards, sheets and pre-registered scorers for four more rows,
  same conventions as `4d779a3`. No extraction change.
  - **Cards:** gradient_distortion_correction (method, tool); intersubject_registration (method,
    volume_or_surface, template, resolution, warp_type, interpolation, cost_function; applies_to);
    resting_state_feature (measure, band_hz, reho_neighbourhood, reho_measure; applies_to per
    measure); software (one row per package, keyed by name: version_as_stated, used_for).
    - Software has an "add package" button. A paper naming no software gets one nameless
      not_reported row.
    - These fields are the label's own (`merge_labels.ROW_LABEL_FIELDS`), not one schema step's.
  - **Merge:** every new value column is a label column, so a held-out paper loses only its quote
    and notes. A paper needing a sheet the rows workbook lacks is refused, with the fix named.
  - **Workbook:** `make_preproc_rows_workbook.py --add-sheets` adds missing sheets and their README
    notes without touching existing cells. It refuses a changed header, and widens the progress
    header while keeping its rows. The author's workbook gained the four sheets this way: existing
    cells unchanged, still no labels.
  - **Scorers:** `preproc_rows_scoring_v2.py` and four `score_rows_<sheet>.py`, sha256-pinned before
    any label. The twelve's pinned files are untouched.
    - Gradient and intersubject: the state is the report's own D.3 row state. Gradient values count
      only when the record's source is gradient_nonlinearity. Intersubject values map onto the
      spatial_normalization and surface_projection fields.
    - resting_state_feature is scored as not assessed, since the extractor does not cover that row.
    - Software is matched per package by name or content words, versions digit-exact; unmatched
      record packages are counted.
  - Walk list unchanged.
  - **Checks:** 17 mutations, each diff non-empty, all killed (the pin test excluded from each run).
    Labeler checked in the browser: the four cards render, "add package" adds a row, and the export
    check refuses an empty or repeated name. Root 329, extractor_mvp 1082.

Commits here: `185a0cb`, then this entry.

## 2026-11-11 (13) — pre-rerun bundle; corpus_full_v3 (incomplete)

- `bf05d8b` — item 1: a value's evidence is 1-3 verbatim spans.
  - `additional_quotes` sits beside `verbatim_quote` on the step fields and variants of the
    extraction, temporal/volume and spatial calls. Each span is resolved; the value is supported
    only if every span resolves, and it is checked against their texts together.
  - QUOTE_RULES: never stitch. Four prompts re-pinned. Schema 0.7.2 (re-stamp).
- `4873f67` — item 2: checker-supplied values.
  - A MISSED or WRONG verdict with a value and a resolved sentence goes through `_process_field`.
    Passing, it fills a MISSING field, marked `checker_supplied` (schema 0.7.3) and tagged
    `[checker-supplied]` / `[E†]`. Failing, it stays a flag.
  - Parts are created from per-part verdicts. An extracted value is never overridden. The log is in
    `verifier.supplied`. The 2026-11-09 beside-the-field path is off for records carrying that log.
- `d411763` — item 3: a part names a subset of the data; a value is never a part. Four prompts
  re-pinned.
- `fe1f0e5` — item 4: `Deferral.source_could_not_be_opened` (schema 0.7.4).
  - It is set after the hop for refs all of whose hop records are `not_retrievable`, on fields from
    every call.
  - Rendered as such; still counted as deferred.
- `80f0c63` — item 5: the reference-list fallback.
  - With no heading, the longest consecutively numbered run is the list; the source is recorded in
    `hop_reference_list`.
  - braun_2015's GROBID listBibl is not empty (62 entries). Its hop failed because GROBID did not tag
    the sentence's refs and its pypdf text has no heading.
- **Checks:**
  - 36 mutations across the five items (item 1: 9, item 2: 13, item 3: 1, item 4: 7, item 5: 6),
    each diff non-empty, all killed; three first survived and their tests were strengthened.
    `bf05d8b`'s message says 11 for item 1; 9 were run (1a-1i). This entry first said 50; corrected
    in the commit after it.
  - Gate 68/68 + 12/12 identical after every item; positive control 12/12. Root 332, extractor_mvp
    1116.
- `26058e3` — `docs/findings/corpus_full_v3.md`, **incomplete.**
  - **Run:** 40 of 45 records, $31.6542 metered.
  - **Token limit:** the Bedrock daily limit failed 5 papers and cut 2 papers' last calls.
  - **No `--corpus` (my error):** the runner left it out, so the hop results, item 4's marks and the
    hop-fed resolution are wrong for 10 papers.
  - **What stands:** the extraction-side results on the 40.
  - **Still to do:** 16 papers to re-run with `--corpus` once the limit allows (about $13).

Commits here: `bf05d8b`, `4873f67`, `d411763`, `fe1f0e5`, `80f0c63`, `26058e3`, then this entry.

## 2026-11-15 — Fable 5.2 arms; model on every call; labeling rulings 6-10

- `a71f6b7` (committed 2026-11-14, logged here) — `adapt_request` drops temperature/top_p/top_k and
  turns a forced tool choice into "auto" for Opus 5.5 and Fable 5.2.
- **Fable 5.2 arms, not committed** (`docs/findings/prompt_audit_fable52.md` and `.patch`, untracked).
  - B = a71f6b7 + an `AESPA_EFFORT` switch; C = B + the audit's prompt patch. Effort medium, Anthropic
    API, every tested_lit folder as `--corpus`. 24 papers, then a second draw of 3. $104.42 metered
    ($82.59 + $8.91 + $12.92). Records in `extractor_mvp/results/fable_arms_bc*` (gitignored).
  - Against the existing labels (counts): motion method state Sonnet v3 2 agree / 8 disagree, B 8 / 2,
    C 8 / 2; smoothing and filtering near-equal across arms; B and C identical on every label set.
  - The run-1 B/C deferral split on chen_2015 and poldrack_2015 did not reproduce in run 2;
    agtzidis_2020 C deferred nothing in both runs, B deferred in both.
- `ab6fd45` — `CallMeter` records `model_requested` and `model_response` on every call. On Bedrock
  Converse LiteLLM copies the requested name into the response, so there it confirms nothing.
- `c5b1bc9` — C-PAC 0.4.0 rechecked: the pre-1.0 development line (PR #564), never a tag or release.
- `e0ba260` — standing rulings 6-10 for the remaining COBIDAS rows, from the author's answers D1-D5
  (deferral, physiological regressors, inference from stated steps, statistical-map smoothing, one row
  per variant), in `merge_labels.ROW_RULINGS` and the labeler; the untracked workbook's README too.
  Ruling 8 (inference allowed) is the opposite of the extraction prompts' current rule; no prompt is
  changed here.
- **Checks:** the model test fails without `ab6fd45`'s change; the rulings sync test fails with the
  labeler reverted. Root 332, extractor_mvp 1123 (2 live skipped). pre-commit clean on the second pass.

Commits here: `ab6fd45`, `c5b1bc9`, `e0ba260`, then this entry.

## 2026-11-24 — 17 papers labeled and merged; rulings 11-13; vocab-contract coverage

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- `8d3bd6f`:
  - **Rulings 11-13** in `merge_labels.ROW_RULINGS` and the labeler:
    - 11: global signal handling;
    - 12: a parameter inferred from the named tool's convention;
    - 13: a cited method paper names that step's method; the row is labeled and its notes say
      "cited:".
  - **Vocab contract** (`tests/kb_client/test_vocab_contract.py`): the payload unwrap now covers
    Optional/Union fields and list items. A positive control showed four shared fields were not
    reached before:
    - nuisance_regression.tissue_regressors;
    - scrub.criterion;
    - temporal_filtering.filter_type;
    - temporal_filtering.pass_type.
    `test_contracts_cover_known_shared_fields` now pins all four.
  - **Merge:** 17 papers drafted by the assistant and checked by the author, merged with
    `--rater "assistant-drafted, author-checked"`; 17 appended, 0 refused. Rows appended:
    - Labels: 17;
    - Smoothing: 22;
    - Filtering: 27;
    - preproc rows: 360 across 16 cards.
    The progress CSV is the only tracked output. The workbooks are gitignored and were read back
    after the merge; none of the 17 papers is held out.
  - **Sources settled from code or the published text, recorded in label notes:**
    - marek_2022: the ABCD nuisance chain, partially_reported with a CONFLICT note.
    - yang_2025: HCP slice timing, partially_reported with a CONFLICT note citing HCPpipelines;
      XCP-D defaults from the KB's new `xcp_d.yaml` (fmri-defaults-kb `2be379b`).
    - dimitrova_2002: registration method from Friston 1995.
  - **Checks:** tests/kb_client 37 passed; KB 214 passed. pre-commit clean on the second pass.
- **Not committed:** the 2026-11-15 Fable arms files, unchanged (see that entry).

Commits here: `8d3bd6f`, then this entry.

## 2026-11-24 (2) — intersubject registration can be partially reported; merge_labels tests

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- `7d86388` — `tests/test_merge_labels.py`.
  - **Why:** three tests required the progress CSV to hold exactly the 19 walk-list papers.
    `8d3bd6f` appended 17 papers, so main failed them from that commit on. Before committing it, I
    ran only `tests/kb_client`, not the root suite.
  - **Now:** the CSV must start with the walk list; the smoothing workbook must contain it; a new
    paper must add exactly one row; and every existing row must be left as it was.
  - **Positive controls:** a walk-list paper appended instead of filled, and a merge that stamps
    every row. Both fail the tests.
- `a272fac` — the author's ruling of 2026-11-24 ("over extracted fields"), from the intersubject
  registration disagreements in score_arms.
  - **Rule:** `cobidas.INTERSUBJECT_FIELDS` lists the fields the extractor asks for, per kind:
    target_space and resolution_mm for volume; surface_registration and target_surface for
    surface. The row is partially reported when a kind states one of its fields and another is
    `not_stated_in_text`.
  - **Not counted as unstated:** fields the extractor never targets (method, warp), and values it
    found but could not use (value_not_in_literal, value_unsupported_by_quote, quote failures).
  - **Counting:** as for the Software row, a partial row is not addressed.
  - **Scope:** only records with a `.performed` row. That check matched `is_expanded` on all 753
    stored records.
  - **Render:** the row line names what is missing ("not stated: ..."). A partial row is no longer
    listed under "Not reported whether performed".
  - **Gate:** five record sets re-rendered at `91c63aa` and with the change, then diffed:
    - the 42 files from pre-0.5.2 records are identical;
    - changed files differ only in the coverage header and the Intersubject line (papers changed:
      B 11, S 10, batch_coverage_v1 9, corpus_full_v3 16).
  - **score_arms re-run** (`results/arms_2026-11-15/scores_2026-11-24_partial`, gitignored): only
    the intersubject reports changed. State agree / disagree:
    - S: 1 / 9 → 7 / 3;
    - B and C: 1 / 9 → 6 / 4.
  - **Still disagreeing:**
    - dimitrova_2002, li_2024 and schwartz_2018: template and resolution are stated, but the labels
      also want method and warp, which the extractor never asks for;
    - ladouceur_2023 (B, C): unverifiable.
  - **Checks:** 6 mutations, each diff non-empty, all killed. Root 332, extractor_mvp 1127
    (2 live skipped). pre-commit clean on the second pass.

Commits here: `7d86388`, `a272fac`, then this entry.

## 2026-11-24 (3) — slice timing can be partially reported

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- `7219629` — the author's ruling of 2026-11-24 ("reference + interpolation", the two parameters
  COBIDAS asks for), from the slice timing disagreements in score_arms.
  - **One table:** `cobidas.PARTIAL_FIELDS` holds the partial rule of each row and replaces
    `INTERSUBJECT_FIELDS`. `partial_unstated(row_id, mapped)` replaces `intersubject_unstated`. The
    intersubject rule is unchanged: a kind counts as stated by one of its listed fields.
  - **The slice timing rule:**
    - the step counts as stated when any of its fields is reported (extracted or deferred);
    - it is then partially reported when reference or interpolation is `not_stated_in_text`;
    - performed = no is never partial;
    - only records with a `.performed` row are affected.
  - **kind_state:** applies the same rule for a step that is its own D.3 row. The row scorers read
    `kind_state` (`scripts/preproc_rows_scoring.py` line 223), and the first re-score, with the rule
    in `row_state` only, moved nothing. The pinned scorer scripts are unchanged. Render calls
    kind_state only for temporal filtering: re-rendering three record sets before and after this
    step changed no report.
  - **Render:** the row names what is missing ("not stated: reference, interpolation"). Kinds are
    prefixed only on rows that span two kinds.
  - **Gate:** five record sets re-rendered at `dc445df` and with the change, then diffed:
    - the 42 files from pre-0.5.2 records are identical;
    - changed files differ only in the coverage header and the slice timing line, and no
      Intersubject line moved (papers changed: B 9, S 10, batch_coverage_v1 5, corpus_full_v3 11).
  - **score_arms re-run** (`results/arms_2026-11-15/scores_2026-11-24_stc`, gitignored): only the
    slice timing reports changed. State agree / disagree went from 4 / 7 to 10 / 1 in S, and from
    5 / 6 to 11 / 0 in B and C. The one left in S is achuthan_2023 (label deferred, record
    not_reported); B and C defer it.
  - **Value mismatches left:**
    - exact-string matching (a post-hoc scorer change): "before (as listed)" against "before";
      "3dTshift (AFNI v16.2.07)" against afni_3dtshift; "CONN" against its long name;
    - hermans_2024's order relative to motion correction is labelled as prose, so nothing can match
      it;
    - extraction misses: the method, where the paper names only the package (li_2024 SPM12,
      maheu_2011 SPM99); the order relative to motion correction, inferred from the listing
      (ruling 8, not yet in the prompts).
  - **Checks:**
    - 8 mutations, each diff non-empty, all killed;
    - `test_a_single_row_run_credits_only_that_row` now counts a partial row as credited;
    - root 332, extractor_mvp 1133 (2 live skipped); pre-commit clean.

Commits here: `7219629`, then this entry.

## 2026-11-24 (4) — coregistration can be partially reported; deferral-only rows; a post-hoc value column

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- `d7ee153` — the author's ruling of 2026-11-24 ("transform + cost_function", what COBIDAS asks for
  coregistration).
  - **The rule:** coregistration joins `cobidas.PARTIAL_FIELDS` with the "step" trigger. Once the
    step is stated, the row is partially reported if the paper does not state the transform or the
    cost function.
  - **How it was chosen:** every subset of {transform, method, cost_function, interpolation} was
    tried on the 10 single-pipeline rows. No set got Fable past 7, so the field set follows COBIDAS
    rather than a fit to 10 rows.
  - **Fix to `a272fac` and `7219629`:** a row reported only by deferral turned partial; it now stays
    deferred. Partial replaces "reported" only, so a field the paper states (EXTRACTED) is now
    required, in `assess_coverage` and in `kind_state`. The gate found one case: braun_2015's
    Intersubject registration (batch_coverage_v1), which had read "partially reported" for a
    deferred target_space and now reads "deferred". braun_2015 has no arm record, so no score was
    affected. `test_performed_is_never_deferred_but_a_parameter_may_be` caught the coregistration
    case.
  - **Gate:** five record sets re-rendered at `b32f743` and with the change, then diffed:
    - the 42 files from pre-0.5.2 records are identical;
    - changed lines are the coverage header and the coregistration line, plus braun_2015's line.
  - **score_arms re-run** (`results/arms_2026-11-15/scores_2026-11-24_coreg`, gitignored): only the
    coregistration reports changed. State agree / disagree:
    - S: 5 / 7 → 5 / 7 (glasser2016_nature turns partial: S did not record its transform);
    - B: 6 / 6 → 9 / 3;
    - C: 6 / 6 → 7 / 5.
  - **Left for the prompt change:**
    - bakker_2012 and dimitrova_2002: coregistration is stated, but every arm records it as not
      stated;
    - schwartz_2018: deferral to CONN's default pipeline missed in all arms;
    - hermans_2024: 9 DOF recorded as affine.
- `5692bb1` — `scripts/posthoc_value_containment.py`, the author's ruling of 2026-11-24 ("add a
  second column"). **Not pre-registered.**
  - **Why:** exact matching scored correct values as disagreements. For example, ladouceur_2023's
    four coregistration values are right in every arm, and none agreed.
  - **What it adds:** a disagreeing value agrees when the record's verbatim words or resolved term
    is a whole-word phrase of the label, or the other way round. Numbers, yes/no fields and forms
    under three characters are unchanged, and every value it turns into an agreement is listed.
  - **What it leaves alone:** the pinned scorers, imported unchanged (their sha256 tests pass).
    Their states, part matching and as-stated results stand.
  - **Run on the three arms** (`posthoc_containment.md` in the scores folder), as stated → with
    containment:
    - S: 20 / 79 agree / disagree → 45 / 54;
    - B: 25 / 88 → 52 / 61;
    - C: 22 / 92 → 49 / 65.
  - **Audit:** of B's 27 additions, 25 are right. The 2 false agreements are hermans_2024's prose
    order label, which contains "before", and dimitrova_2002's template, where Talairach is only the
    reference system. The column is an upper bound to audit, not a replacement.
- **Checks:**
  - 8 mutations (4 per commit), each diff non-empty, all killed;
  - root 332, extractor_mvp 1139 (2 live skipped); pre-commit clean.

Commits here: `d7ee153`, `5692bb1`, then this entry.

## 2026-11-24 (5) — nuisance regression reviewed; ruling 11 amended; the extraction error list

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- **Nuisance regression, from the stored arms (no model calls):**
  - **No partial rule.** Every field set of up to three was tried on the 9 single-pipeline rows.
    The best reach 6 of 9, and `method` alone does too, so the partial labels (CompCor without a
    component count, an unstated motion model) are judgments no field captures. A rule would only
    fit 9 rows.
  - **Vocabulary gap:** `MotionExpansion` holds none, 6param, friston24 and volterra
    (`src/fmri_repro/spec/preprocessing.py` line 1214), with nothing for six parameters plus their
    first derivatives. li_2024 resolves to 6param in all arms. achuthan_2023 resolves to 6param in
    S and stays unresolved in Fable. ladouceur_2023's 24-parameter model is 6param in S and fails
    its quote check in B.
  - **Mapping conflict:** bassett_2011 ("normalized globally") and dimitrova_2002 ("proportional
    scaling") were labelled under nuisance regression by ruling 11. Every arm recorded them as
    `intensity_normalization.convention`.
- `f58e493` — the author's ruling of 2026-11-24 ("keep the step separate").
  - **Ruling 11 now reads:** global signal regression is labelled in nuisance_regression; global
    scaling is intensity normalization, so the nuisance row is labelled as if it were absent, with
    the scaling and its quote in notes. It is changed in `merge_labels.ROW_RULINGS` and the labeler;
    the sync test passes.
  - **Untracked edits:**
    - the workbook README is updated;
    - bassett_2011 (reported) and dimitrova_2002 (partially_reported) are relabelled not_reported
      in the gitignored workbook and in their `labels_2026-11` files;
    - adjudication now reads "...; relabelled 2026-11-24 (ruling 11 amended)";
    - no other row, held-out or not, labelled scaling on this card.
  - **score_arms re-run** (`scores_2026-11-24_relabel`, gitignored): only the nuisance reports
    changed. State agree / disagree:
    - S: 5 / 5 → 7 / 4;
    - B and C: 5 / 6 → 7 / 5.
  - **Checks:** root 332, extractor_mvp 1139; pre-commit clean.
- **The extraction error list** that the free checks of 2026-11-24 leave for one prompt and schema
  change (a vintage event; the design comes to the author first):
  1. a MotionExpansion member for six parameters plus first derivatives;
  2. method and warp fields for intersubject registration (never targeted: all 753 stored records);
  3. one row per dataset for multi-pipeline papers (glasser2016_nature, marek_2022, greene_2022);
  4. method fields hold the technique, not the tool (CONN, clpipe, DCANBOLDproc, BioImage Suite;
     freesurfer_recon given as a registration method);
  5. no forced vocabulary term: keep the paper's words unresolved (Sonnet's 6param, bold_pct and
     fieldmap_less);
  6. rulings 8, 12 and 13 in the prompts: inference from stated order, a parameter from the tool's
     convention, a cited method paper;
  7. a step stated without detail counts as performed (hermans_2024 "denoised"; bakker_2012 and
     dimitrova_2002 coregistration);
  8. deferral to a pipeline's defaults (schwartz_2018 to CONN);
  9. dimitrova_2002's template taken from its reference system; hermans_2024's 9 DOF recorded as
     affine.

Commits here: `f58e493`, then this entry.

## 2026-11-24 (6) — the vocabulary resolver audited and fixed; the prompt and schema design

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- **The audit, no model calls:**
  - **Scope:** every stored wording of the 39 vocabulary fields in `results/*/papers` (304
    distinct field and wording pairs; held-out papers counted, never shown). Each was re-resolved
    with the code at `0d9122c`.
  - **Still wrong:**
    - ten motion-expansion wordings resolved to 6param through the alias "6 parameters", three of
      them 24-parameter models and one stating "12 parameters";
    - "optiBET" resolved to bet through "BET", matched inside a word;
    - two "outlier scans entered as regressors" wordings resolved to censor (debatable, kept).
  - **Older flags were stale:** "cubic" → quadratic, "linear, quadratic" → quadratic and
    native_surface → template_surface were stored by older resolvers; today's code does not
    produce them.
  - **Corrections to the 2026-11-24 analysis:**
    - the motion `6param` values counted against Sonnet were the resolver's, not the model's; the
      verbatim words were right in every case except schwartz_2018, whose own 6param token is
      correct;
    - "volterra" → friston24 (55 values) is item 3 of 2026-10-28, not a fault;
    - recon-all → freesurfer_recon is a deliberate alias.
- `ed97a8d` — the author's ruling of 2026-11-24 ("audit all fields first", then fix).
  - **Whole words:** aliases match as whole words, with a plural "s" allowed. On the 304 pairs this
    changes only optiBET.
  - **Exact first:** an exact member token is that member before another member's alias can claim
    it, unless a dated ruling sends it elsewhere (`TermRules.exact_overrides`: volterra →
    friston24).
  - **`coverage_fields.TERM_RULES`** for motion expansion:
    - six with derivatives and squares (or quadratic terms) is friston24;
    - any derivative, square, quadratic, expansion or regressor count blocks 6param.
    12param waits for schema 0.8.0, so derivative-only wordings keep their words for now.
  - **Result:** 13 of the 304 pairs change, all as intended: 5 to friston24, 7 to unresolved, and
    optiBET unresolved.
  - **Tests:** `tests/test_resolver_audit.py`, 25 cases built from the audited wordings.
- `9b09f18` — `scripts/reresolve_terms.py`.
  - **Why:** stored records keep the member resolved at extraction, so a resolver change reaches
    them only through this script (the design draft had said "on re-read"; corrected). It re-runs
    the resolver on the stored words and writes copies. A stored `other` is left as stored, since
    its "other (phrase)" wrapper is not in the record; the first run dropped three of them, and
    that was fixed before commit.
  - **Run on the 2026-11-15 arms** (into `S_rr`, `B_rr` and `C_rr`, gitignored): motion expansion
    and optiBET change; ciric_2017's stale "linear, quadratic" → quadratic becomes unresolved.
  - **Re-score:** no score changed. The as-stated scorers do not see a corrected member whose words
    differ from the label. The containment column adds one agreement in C.
- `1f8737f` — `docs/design/DESIGN_prompt_schema_2026-11.md`.
  - **The design** for the one prompt and schema change (a vintage event): items B1-B12 and the
    author's rulings C1-C6. Schema 0.8.0 (multi-echo becomes 0.9.0); method fields stay the tool;
    rulings 8, 12 and 13 go in the inference arm, which needs two new inference statuses.
  - **C6:** no run yet. Measured cost is $2.00 per paper (arm B, 21 papers, $42.10), with the call
    shares from the stored meters; replaying unchanged calls and skipping the gate would bring it
    to about $1.45.
  - **Added after the audit:** B11 (the report says when a term is not in AESPA's vocabulary) and
    B12 (a standing audit of unrecognized terms after every run).
- **Checks:**
  - 7 mutations, each diff non-empty, all killed;
  - root 332, extractor_mvp 1167 (2 live skipped);
  - pre-commit clean on the second pass, after a mypy fix and an escaped character in a test.

Commits here: `ed97a8d`, `9b09f18`, `1f8737f`, then this entry.

## 2026-11-25 — D1 of the prompt and schema design: every stored token traced, every alias table checked

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- **What ran (2026-11-24, read-only):** D1 of `docs/design/DESIGN_prompt_schema_2026-11.md`. No
  prompt, schema, pin or code changed, and the project code made no model call. The two cases D1
  was to trace turned out to be instances, so the trace was widened to every stored token and
  every alias table.
- `56c421e` — the design gains section A6 (the facts), B13, decisions C7-C9 (put to the author,
  not ruled) and a longer D2b.
- `128969b` — two wording corrections to A6: what the agents read, and where the critic's 45
  probes fall. No number changed.
- **The two tokens of B5:**
  - both are the model's, as `_SHARED_RULES` instructs ("use the canonical value when the paper's
    term maps to one", coverage_extractor.py:102-105). The returned string is stored as
    `verbatim`, so for a mapped value the paper's term is only in the quote;
  - bold_pct (schwartz_2018) is forced: the quote states a threshold on the average signal, not
    percent BOLD change;
  - fieldmap_less (ladouceur_2023) is not forced. The supplement says "Fieldmap-less" and the
    main text describes field maps; the label follows the main text (the author's decision of
    2026-11-19). hermans_2024 has the same conflict. No prompt carries that rule.
- **Tokens, not words:** arm S holds 407 vocabulary values, 323 of them bare member tokens, and
  the alias tables resolved 20 of the 83 given in words (B: 277 of 360, and 14 of 81; C: 282 of
  365, and 13 of 83).
- **Table self-check:** 15 of 448 aliases do not resolve to their own member: slice timing
  reference 6, coregistration method 3, distortion source 2, distortion method 2, target surface
  2. "middle slice" is ambiguous because "slice" is another member's alias. All 15 predate
  `ed97a8d`; before it there were 16.
- **Token trace** (arms S, B and C of 2026-11-15, 24 papers): 564 distinct (paper, field, token,
  quote) cases. Code settles 370. The other 194 were coded twice by independent agents, with 18
  disagreements adjudicated by a third.

  | | S | B | C |
  |---|---|---|---|
  | Token values | 313 | 272 | 272 |
  | A term in the quote that the tables resolve | 218 | 219 | 218 |
  | A term in the quote that the tables do not resolve | 17 | 12 | 14 |
  | Described without a term (an order word, a stated band) | 13 | 11 | 14 |
  | Inferred (nothing said, listing order, a convention, a tool's default) | 55 | 30 | 25 |
  | Unsupported or contradicted by the quote | 10 | 0 | 1 |

- **Sweep of constructed wordings** (written from how papers and tool boilerplates word each
  step, not from the corpus): 1,839 probed over the 39 fields; 60 reported as sent to the wrong
  member, and all 60 reproduce. 52 hold under the field definitions and the dated rulings; a
  second verifier judged 18 of those realistic. A critic added 45 more failing probes, 28 of
  them in the list splitter and the "other" rule; all 45 reproduce.
- **Corrections to earlier entries:**
  - entry (5), item 5, lists fieldmap_less as a forced vocabulary term. It is a conflict between
    the main text and the supplement (B13), not a forced term;
  - entry (6) says the whole-word rule changes only optiBET on the stored pairs. That holds: the
    322 stored (field, wording) pairs of this scan (`results/**/papers/*.json` and
    `*.record.json`; entry (6) counted 304 under `results/*/papers`) change in the same 13
    places. But the rule also stops versioned SPM names ("SPM12", "SPM8", "SPM5", "SPM99") from
    resolving, which no stored wording shows because the model wrote tokens. The fix is in D2b;
  - two of the 194 codings were corrected by hand: the case file had listed their quote spans in
    stored order, which differs from text order in 20 of the 55 multi-span cases.
- **Put to the author (not ruled):**
  - C7: what the model returns for a vocabulary field. Recommended: the paper's term and the
    member, with the alias table as a check on the member;
  - C8: the main text wins over a supplement's generated summary (B13);
  - C9: smaller schema, table, prompt and inference additions, each a yes or no.
- **Method and limits:**
  - 40 Claude Code subagents in one workflow: session usage, not an extraction run. Their
    transcripts show reads of the allow-listed source files and the scratch files only, no git,
    no network, and no write under the repository;
  - held-out papers were excluded by file name where every input was built, and no data file of
    the audit names one;
  - the sweep's wordings are constructed, and "realistic" is a verifier's judgment;
  - outputs, scripts and every list: `extractor_mvp/results/d1_token_audit_2026-11-24/`
    (gitignored).
- **Checks:** root 332, extractor_mvp 1167 (2 live skipped); pre-commit clean twice. No code
  changed, so no mutation was run.

Commits here: `56c421e`, `128969b`, then this entry.

## 2026-11-25 (2) — D2b of the prompt and schema design: the table faults fixed, the report's note, the standing audit

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- **The author's rulings (2026-11-25):** "C7 ok, C8 ok, C9 ok. start D2b".
  - C7 (the model returns the paper's term and the member it reads it as; the alias table checks
    the member) and C8 (the main text wins over a supplement's generated summary) are built in D3
    and D4.
  - Two items of C9 had two options and no recommendation, and stay open as C10.
- **What D2b is:** code, scripts and tests. No prompt, schema or hash pin changed, and the project
  code made no model call. No stored record was rewritten.
- `50c8d3c` — the resolver.
  - **The longer alias wins.** An alias inside a longer alias of another member does not count
    ("slice" inside "middle slice", "FLIRT" inside "FLIRT BBR", "fieldmap" inside
    "fieldmap-less"). The 15 aliases D1 found resolve to their own member. The self-check is a
    test: 451 aliases, 0 fail (448 at D1, plus the three below).
  - **Text repair, for matching only:** span_resolver's character table, five Unicode hyphens
    and six invisible characters; a word split at a line break is rejoined when the first
    reading names no member. The stored words are never changed.
  - **Three aliases from the papers that print them:** "B 0" (hagler_2019 and four more, whose
    text layers split "B0"), "32 k fs_LR" (marek_2022), "ICA+FIX" (glasser2016_nature).
  - **Blocks** (`TERM_RULES`): `fieldmap` and `susceptibility_fieldmap` on "-less" and "-free"
    forms; `bet` on "HD-BET"; `specific_slice` on "slice acquisition range"; `template_surface`
    on a subject's own "cortical surface"; `6param` on "differenc".
  - **The list splitter:** nested parentheses; a comma or slash between two digits; a unit ratio
    ("mm/TR") as one token; an "and" joined by a hyphen; an alias that holds a separator
    ("blip-up/blip-down") kept whole; a coordination that shares its head noun completed ("white
    and gray matter").
  - **The "other" rule:** "other - X", "other, X", and a phrase with parentheses of its own.
    Where the prompt offers "other" and the vocabulary has no such member (the coregistration
    cost function), the value stays unresolved and no alias inside the phrase can claim a member.
- `73ae243` — B11. The note "not in AESPA's vocabulary" in the report and the pseudo-code, and
  absent from the draft the checking pass is sent.
  - On arm S it is on 49 of the 63 unresolved terms; on arm B, 52 of 67; on corpus_full_v3, 61
    of 90. Held-out papers: 3 unresolved terms, 0 marked (counts only).
- `b332fef` — B12. `scripts/term_audit.py`: the table self-check, every stored wording with its
  member and flags, unresolved wordings by recurrence, the token trace, held-out counts.
  `scripts/reresolve_terms.py` covers the four shared fields, lists each change with `--show`,
  and keeps held-out papers out of its per-field counts (one total for them).
  - On arm S the audit counts 407 values and 323 bare tokens, as D1 did: 215 with an alias of
    their member in the quote, 11 with a competing member beside it, 97 with none.
- `2469939` — the design: the rulings in section 0, D2b as built in Part D, and C10-C14.
- **Where the build differs from the plan of 2026-11-24:**
  - **SPM releases are two field rules, not aliases.** As aliases they resolved "CONN toolbox
    (SPM12)", "DPARSF (SPM8)" and "CAT12 (SPM12)" to SPM's own tool, and a block list of
    toolboxes could not be closed (the second review found six names the first list missed).
    - A listed release resolves as the whole wording ("SPM12"; with the "b" of a beta, which
      maheu_2011 and silchenko_2023 print as "SPM99b" and "SPM12b").
    - Inside a longer wording it names the SPM member and does not resolve: "SPM12 in MATLAB"
      was `custom` and is now unresolved, and the token trace finds a release in a quote.
  - **A digit-final alias wins only when its number ends the phrase.** "fsaverage 6" is
    `fsaverage6`. "fsaverage 6 mm FWHM", "fsaverage 6 millimetre kernel" and "fsaverage 6
    surface" stay unresolved, as before D2b; with no limit the first two had resolved to the mesh.
  - **B11 is narrower than written.** The note is printed only where no part of the term is a
    name the field's vocabulary knows. An ambiguous term, a blocked alias, a family name
    ("fs_LR", "MSM", "CompCor"), a member token in another case and an inferred value are not
    marked.
  - **The repair is not `normalize_with_offset_map`.** Its NFKD fold joined "™" and superscripts
    to tool names, and its split-measurement rule joined an article to a number.
  - The tests are in `tests/test_resolver_d2b.py` (247), not in `tests/test_resolver_audit.py`.
- **Corrections to earlier entries:**
  - **Entry 2026-11-24 (6), the detrend field.** It says "cubic" → quadratic and "linear,
    quadratic" → quadratic "were stored by older resolvers; today's code does not produce them",
    and that the re-resolve leaves "ciric_2017's stale" value unresolved. Both statements are
    wrong, and the error was the audit's.
    - Today's extractor produces both members: the highest-order rule of 2026-10-28
      (`coverage_extractor._apply_detrend_highest_order`) runs after the term is resolved. 19
      stored values carry them (15 and 4).
    - The audit and `reresolve_terms.py` (`9b09f18`) re-ran `_resolve_term` alone. The script
      therefore wrote ciric_2017's "linear, quadratic" back unresolved; `S_rr/papers/
      ciric_2017.json` holds that one wrong term. The re-score of that day is unaffected ("no
      score changed" included it).
    - Both scripts now apply the rule (`coverage_extractor.detrend_highest_order`), to a value
      the coverage call extracted. On the six record sets below the new script differs from
      `9b09f18`'s in 3 terms, all ciric_2017's detrend value.
  - **Entry 2026-11-24 (6), the motion rules.** "Any derivative ... blocks 6param" was written
    as the pattern "deriv", which also matched "derived". So "six motion parameters derived from
    the realignment" stayed unresolved, and "six motion parameters derived from MCFLIRT and
    their squares" resolved to `friston24`. No stored wording showed it. The pattern is now
    "derivat", or "deriv(s)" as a word.
  - **Today's first entry** says the fix for versioned SPM names "is in D2b" and the design then
    listed them as aliases. They are the two rules above.
- **Gates (HEAD `f59372b` against the tree that was committed):**
  - stored wordings: 1 of 322 resolves differently ("32 k fs_LR" → `fsLR_32k`);
  - the 17,920 wordings the three reviews probed: 16,204 the same, 979 gain a member, 308 split
    into other items with the same members, 429 lose or change a member. Each of the 429 is
    attributed to a rule above; the largest groups are an SPM release beside another member
    (247) and the block on `template_surface` (37);
  - `reresolve_terms.py` on six record sets (arms S, B and C of 2026-11-15, corpus_full_v3,
    batch_coverage_v1, batch_v7_full; 1,944 terms): 3 terms differ from the `9b09f18` script, as
    above. Held-out papers: 0 terms changed;
  - re-render of five record sets: every changed line is the old line plus the note;
    batch_v7_full is identical; no held-out file changed;
  - the checking pass's draft (`verifier.compact_draft`): 148 of 148 byte-identical;
  - mutation: 193 single-change mutants on a scratch copy, each diff non-empty before its run.
    192 killed; the survivor (a space before the punctuation that ends a phrase) got a test and
    is killed on rerun;
  - each of the three code commits passes the extractor_mvp suite on its own in a scratch export
    of HEAD (1412, 1421 and 1446 passed there). The committed source and scripts are
    byte-identical to the ones the gates ran on; the one change after them added two test rows.
- **Reviews:** three rounds, each finding re-checked by a second agent that had to reproduce it.
  They confirmed 38, 22 and 10 findings. Among them:
  - round 1: NFKD hid tool names; Unicode hyphens bypassed the blocks; the SPM aliases resolved
    toolboxes; the note marked ambiguous terms;
  - round 2: the detrend rule missing from both scripts; `--show` revealing which fields of a
    held-out paper changed, by subtraction from the per-field counts; the toolbox blocks too
    narrow;
  - round 3: "fsaverage 6 millimeter" still read as the mesh; family names marked as outside the
    vocabulary; the detrend rule applied to values the checking pass supplied, which the
    extractor does not do.
- **Put to the author (not ruled), in the design:**
  - C10: "N3" as an alias of `n4` (recommended: remove); smoothing_approach (recommended: the
    inference pass);
  - C11: "or" as a list separator. "FD > 0.2 mm/TR or DVARS > 5%" resolved before only because
    the slash cut it; recommended for scrub.criterion alone;
  - C12: the bare alias "SPM" still resolves "CONN toolbox (SPM)" to `spm`; and whether the
    release list gains SPM94 to SPM97;
  - C13: alias candidates from stored records, the family names, what may follow a mesh
    density, and the D1 sweep findings D2b did not take;
  - C14: the detrend rule raises `none` and skips checker-supplied values; negation is not read;
    the 2026-06 collapse.
- **Method and limits:**
  - 29 Claude Code subagents in three workflows (13, 8 and 8): session usage, not an extraction
    run. Their transcripts show no write under the repository, no git write, no network call,
    and no read of results (beyond one allowed script), labels, ground truth, tested_lit, this
    log or a held-out file;
  - the reviewers' wordings are constructed, and "realistic" is a verifier's judgment;
  - the gates compare resolution on wordings at hand and on stored records. No extraction was
    run, so the effect on new model output is not measured;
  - gate scripts and outputs: `extractor_mvp/results/d2b_gates_2026-11-25/` (gitignored). The
    rendered reports and re-resolved copies the gates made are not kept there, since they hold
    held-out text.
- **Checks:** root 332, extractor_mvp 1448 (2 live skipped); pre-commit clean on the second pass.

Commits here: `50c8d3c`, `73ae243`, `b332fef`, `2469939`, then this entry.

## 2026-11-25 (3) — D3 of the prompt and schema design: schema 0.8.0

- **The author's rulings (2026-11-25):** "C10 ok, C11 ok, C12 ok, C13 ok, C14 ok. start D3".
  - The table and code items of C10 to C14 are step D2c of the design, not started.
  - C12's rule for the bare alias "SPM" is built with C7 in D4.
- **What D3 is:** the models, one migration hop, extractor code, two scripts and tests. No prompt
  text, request schema or hash pin changed, and the project code made no model call. No stored
  record was rewritten: `parse_any_version` lifts an older document when it is read.
- `8c413ef` — schema 0.8.0, one structural bump from 0.7.4.
  - **Three members, each with no alias:** `12param` (motion expansion), `global_signal` (scrub
    criterion) and `fieldmap_less` (distortion method). Each resolves by its token or by one
    closed pattern that must match the whole wording (`coverage_fields._TWELVE_PARAM_WORDING`,
    `_GLOBAL_SIGNAL_ITEM`, `_FIELDMAP_LESS_ITEM`).
    - `12param`: the count six, motion nouns, a connective and the derivative ("the 6 realignment
      parameters and their temporal derivatives"), or the count of twelve written out ("12 motion
      related regressors", "12P"). Six with derivatives and squares stays `friston24`.
    - `global_signal`: the signal with a threshold in standard deviations beside it ("> 3
      standard deviations of average signal").
    - `fieldmap_less`: "fieldmap-less" in any spelling of its joints, with at most the
      registration it runs on or the word for the step ("fieldmap-less SyN").
  - **`other`** on the coregistration cost function. The D2b stopgap for "other (phrase)" on that
    field is removed.
  - **The scrub thresholds are a list** (`Scrub.threshold: list[float]`). The hop wraps a stored
    number in a one-item list. The extractor still reads one number, and a one-item list is shown
    as the number.
  - **Method and warp of spatial normalization are terms** (`SpecifiedTerm`). No call asks for
    either field yet.
  - **`model_mapped`**, a resolution value for a member the model read from the paper's words
    (C7). Nothing writes it until D4. Four readers take it already: the quote check, the citation
    hop, `reresolve_terms.py` and `term_audit.py`.
  - **`INFERRED_FROM_TEXT` and `INFERRED_FROM_CITATION`**, two values of the status of
    `InferredDefault` (B6), each bound to its kind of basis. Nothing writes them until D5, and
    `render.flatten` refuses a record that carries one.
  - The exported schema (`schema/study_spec-0.8.0.schema.json`), the two examples re-stamped, the
    version pins in tests/spec.
- `fc41355` — the design: the rulings on C10 to C14 in section 0, D3 as built and D2c in Part D.
  It was committed before `8c413ef`, so for one commit the design describes code that is not in
  the tree. It changes one file, and both suites pass at it as they do at `7df91eb` (root 329 and
  extractor_mvp 1653 in a scratch export).
- **Where the build differs from the plan of 2026-11-24:**
  - **One bump.** B1 planned a patch bump to 0.7.5 for `12param`; the member rides the 0.8.0 hop.
  - **Closed patterns, not aliases.** B1's rule was two patterns anywhere in the wording, and C9's
    members were to be aliases. Each form that was built gave a wrong member in review: "six
    motion parameters and the global signal derivative" was `12param`, "global signal
    regression" was a scrub criterion, "field map less than ideal" was `fieldmap_less`, and
    "SyN-based" met SyN used for normalization. D3 was built three times. Every repetition in the
    three patterns is possessive, so a wording that does not match is refused in one pass (2 ms at
    20,000 characters); the second build's patterns backtracked for seconds.
  - **One threshold is read, not several.** A first build split the model's string on commas and
    "and". It stored a citation year and a count of volumes as thresholds ("0.5 mm (Power et al.,
    2012)"), each of them in the quote. Several thresholds need a format the prompt states (D4).
  - **The two statuses are values, not classes.** Two classes would have added about 300 KB to
    the exported schema, and the design called them additive enum values.
  - **The report's note** ("not in AESPA's vocabulary") is kept off a term that holds a word of
    one of the two rules (`coverage_fields.RULE_WORDS`). Seven stored terms lose the note.
- **Gates (`7df91eb` against the tree that was committed).** Two comments were reworded after
  the last capture, and no code; the audit was run again and its report is the same.
  - The gates were first run against `9d5ddc6`. `7df91eb` (the number reading, built in another
    session) was committed while D3 was under review. Both commits were exported and captured
    again: the two give the same content for each of the 1,613 files the gates compare.
  - request schemas of the seven calls and the eight prompt hashes: byte-identical;
  - the checking pass's draft (`verifier.compact_draft`): 148 of 148 byte-identical;
  - every wording at hand (19,594): 70 resolve differently, each from unresolved to a new member
    (`12param` 34, `fieldmap_less` 19, `other` 16, `global_signal` 1);
  - `reresolve_terms.py` on six record sets (1,944 terms): 22 terms change, 20 to `12param`
    (achuthan_2023, ciric_2017, li_2024, power_2014) and 2 to `global_signal` (schwartz_2018).
    Held-out papers: 0 terms changed;
  - every stored record read through `parse_any_version` (1,031 files): 1,009 parse under both
    trees and 5 fail under both. The migrated documents differ by the stamp, the migration note
    and 149 thresholds that became one-item lists;
  - re-render of five record sets: 40 lines change in 9 reports and their pseudo-code, each the
    old line with the note taken off. No held-out file changed;
  - the 18 scorers on arms S, B and C: each of the 54 reports identical. On corpus_full_v3, 17 of
    the 18 stop under both trees on a record file with no preprocessing block;
  - `term_audit.py` on the six sets: 26 lines differ (seven wordings now resolved by a rule,
    scrub.criterion among the fields with rules, a note in the trace);
  - mutation: six runs on a scratch copy of both trees, each mutant's diff non-empty before its
    run. The first four left 15, 5, 7 and 3 survivors (of 109, 159, 155 and 183 mutants); each
    was then killed by a new test, or the code it stood in was rewritten or taken out. The last
    two killed 203 of 203 and 212 of 212;
  - both suites pass in a scratch export of `8c413ef` (root 372 and extractor_mvp 1899; the
    tests that read untracked files skip there, as in CI). Its 26 files are the ones the last
    mutation run used, but for the two comments.
- **Reviews:** six rounds, each finding re-checked by a second agent that had to reproduce it.
  They confirmed 42 of 47, 31 of 40, 16 of 21, 5 of 5, 2 of 3 and 1 of 1 findings. Among them:
  - round 1: the two-pattern rule and its aliases gave a wrong member on both sides of a list;
    the aliases "global signal" and "average signal" took nuisance regressors, a description of
    DVARS and a tissue's average; the list reader stored a citation year as a threshold; the
    report showed the two new statuses as "unspecified";
  - round 2: patterns that backtracked for seconds to minutes; trailers that let arbitrary text
    follow the wording; a rejoined line wrap that glued a word onto "derivatives";
  - round 3: the alias "fieldmapless" under the 2026-06 collapse; "and" counted as a motion word;
    the note's words narrower than the rules;
  - round 4: "field map less than ideal" read as fieldmap-less; `reresolve_terms.py` keeping a
    term marked `model_mapped` that held no member; the audit reading a model's `other` as an
    "other (phrase)" term;
  - round 5: in the audit, a model's member and a table's member for the same words shared one
    row, and the row's flags were those of whichever paper was read first;
  - round 6: a comment that claimed more about the order of those two rows than the sort gives.
- **Put to the author (not ruled), in the design under D2c:**
  - found in code D3 does not change: the friston24 rule reads no negation; a misspelt derivative
    lets the `6param` alias through; "no fieldmap" resolves to `fieldmap`; the source field's
    aliases of `fieldmap_less` read "field map less than ideal"; the list splitter cuts a
    qualifier off an item and is quadratic on a long run of spaces (6 s at 20,000);
    `_apply_resolved_citations` writes past the `inference_applicable` gate;
    `migrate_to_current` overwrites `written_under` on a document that already states its origin;
  - left unresolved by D3 on purpose: "motion parameters and their derivatives" with no count;
    six with derivatives followed by anything, a citation included; first differences and "6P";
    the global signal with no threshold in standard deviations; "fieldmap-free" and "SyN-based"
    on the method field.
- **Method and limits:**
  - 44 Claude Code subagents in seven workflows (8 to map the code D3 touches, then 12, 10, 6, 4,
    2 and 2 for the six review rounds): session usage, not an extraction run. Their transcripts
    hold 1,465 tool calls and 93,418 lines of output. File-tool writes went to the scratch folder
    only. The git commands are diff, show, log and status, and `ls-files` twice in the mapping.
    No call reached the network; the copies into scratch were local. No line of output comes
    from results, labels, ground truth, tested_lit, this log or a held-out file. Two ground-truth
    file names and this log's name were shown as names, in a commit's file list and in a listing
    of the repository root;
  - one allowed test file, `tests/test_render.py`, holds a test that reads the stored chen_2015
    record of batch_v6_full, and two agents of round 1 ran that file. Held-out ids occur in the
    agents' scratch only as the names of six records they made up, to check that the audit counts
    such a record and shows nothing of it;
  - the reviewers' wordings are constructed, and "realistic" is a verifier's judgment;
  - the gates compare resolution on wordings at hand and on stored records. No extraction was
    run, so the effect on new model output is not measured;
  - the three rules are narrow by design. A wording they leave unresolved keeps its words, and
    the audit lists it; the cases known today are in D2c;
  - nothing writes `model_mapped` or the two statuses yet. The readers that do not know them are
    listed in the design, for D4 and D5;
  - gate scripts and outputs: `extractor_mvp/results/d3_gates_2026-11-25/` (gitignored). The
    rendered reports, re-resolved copies and migrated documents the gates made are not kept
    there, since they hold held-out text.
- **Checks:** root 375, extractor_mvp 1901 (2 live skipped); pre-commit clean on the second pass.

Commits here: `fc41355`, `8c413ef`, then this entry.

## 2026-11-26 — D2c of the prompt and schema design: the table and code items of C10, C11, C13 and C14

Committed and pushed under the author's override of the working-hours hook
(ALLOW_WORKHOURS_COMMIT=1), on a holiday. Claude Code ran the commands at the author's request.

- **The author's go-ahead (2026-11-25):** "start D2c".
  - It is read as the go-ahead for the items already ruled: C10, C11, C13 and C14.
  - What the reviews of D3 found in older code, and what the mapping and the reviews of D2c
    found beyond the ruled items, has no ruling and is not built. Each is put to the author as
    a decision, C15 to C22, with the facts and a recommendation. What the reviews found in
    D2c's own code is fixed or, where the fix is the author's call, put to the author with the
    rest.
- **What D2c is** (built and gated on 2026-11-25, committed on 2026-11-26): alias tables, field
  rules, extractor code, two scripts and tests. No prompt text, request schema, spec schema,
  hash pin or pinned scorer changed, and the project code made no model call. No stored record
  was rewritten.
- `5910cf8` — the resolver change (15 files).
  - **C10.** "N3" is no alias of `n4`; the term stays in the paper's words. One block came with
    it: a term that names N3 beside FAST would otherwise resolve to `fast_bias` alone.
  - **C11.** An item of scrub.criterion is parted at its "or"s only where every item that makes
    is a criterion of its own, with another member than the item beside it
    (`extractor._parted_at_or`, `_or_member`, `coverage_fields.bare_criterion`).
    - A criterion of its own is one measure with at most its threshold, or a wording the
      field's rule reads whole. A name too weak to make a criterion alone does not count
      (`coverage_fields.OR_WEAK_ALIASES`: the name of a measure's author, and the bare "root
      mean square"); beside a name that is not weak it stands as a name. A unit the threshold
      carries is one of its own measure, from a closed list (`coverage_fields.OR_UNITS`).
    - Where one item is none, the rule makes nothing of the item. An item with more than eight
      "or"s stays whole (those inside round brackets and in "than or equal to" are not
      counted).
    - An "or" that opens an item is dropped where the rest of the item is a criterion or parts
      into criteria.
    - The rule changes the member of nothing but its own items. Where an item it makes would
      change the member of an item the rule did not part (give it one, another, or none), the
      value is split as it was before D2c (`extractor._field_items`), and an "or" that opens an
      item stays.
    - No other list field parts at "or".
  - **C13, two aliases**, each the paper's wording and no shorter form: "24-regressor model of
    motion" (`friston24`) and "ICBM 152 Nonlinear Asymmetrical template version 2009c"
    (MNI152NLin2009cAsym).
  - **C13, five family names** ("fs_LR", "MSM", "Montreal Neurological Institute", "ICBM",
    "CompCor") are underspecified terms of their tables. The quote check reads an
    underspecified value that holds only such a name by its own words, the check an
    unrecognized term met before D2c (`quote_support._family_term_supported`).
  - **C13, a noun after a mesh density.** One of "surface", "space", "template" or "mesh" may
    follow the density of fsaverage5 or fsaverage6 written apart from the name, where the term
    is the mesh and its noun and nothing else ("fsaverage 6 surface", "the fsaverage 5
    template"). The design lists what may stand around the wording ("the" before it, brackets,
    quote marks, closing punctuation and folded separators) and the plural "s" the alias table
    allows on the density.
  - **C13, the eight matches** are each a block: the member is kept out and the paper's words
    stay. Five are on coverage fields. Three are on fields of the shared call, which read no
    rule until now and resolve through `coverage_fields.resolve_shared`; the two mirror scripts
    do the same.
  - **C14.** The detrend rule leaves the member `none` alone, and `checker_promotion.promote`
    applies it to an order the checking pass supplies
    (`coverage_extractor.detrend_field_raised`, one function for both paths).
  - Tests: `tests/test_resolver_d2c.py` is new; six older test files changed with it.
- `14e7003` — the design: the go-ahead in section 0, D2c as built in Part D, decisions C15 to
  C22 at the end of Part C. The two lists that stood under D2c in Part D (faults the reviews of
  D3 found in older code, wordings D3 left unresolved) are now C20 and C21, each with a
  recommendation. C20 also holds faults in older code that came up during D2c (among them the
  word edge of the HD-BET block, the dashes the text repair does not map and the quote check's
  word reader).
- `d969747` — the design, eight passages corrected after the check of this entry (under
  "Method and limits").
- **Where the build differs from the rulings:**
  - **"or" is no plain separator.** A plain one gave wrong members and junk items: "FD computed
    per Power or Jenkinson" became two criteria, "FD > 0.5 mm or no DVARS" recorded DVARS, and
    "0.5 mm or more" left an item "more". The first three forms of the rule let any text stand
    beside an alias and listed what to refuse; each review found the next description that held
    an alias and became a criterion after "or". The fourth form closes the positive side, a
    bare criterion, and two more builds tightened it: the last item is read again once a later
    "or" has grown it, the items the rule did not part are guarded, a number alone is no
    threshold, and a threshold takes the unit of its own measure.
  - **The noun after a mesh density** counts only where the term is that wording and nothing
    else, and no other alias that ends in a digit takes a noun.
  - **The blocks read more than the ruled wordings, on the safe side.** FreeSurfer's
    registration is blocked wherever the term holds "MSM" at the start of a word, or
    "multimodal surface matching" with its words apart. The asymmetric template is blocked
    wherever the term holds "sym" as a word, or a word that begins with "symmetr" (a digit may
    touch either), or one of them glued to the release ("2009cSym"). The three fsaverage meshes
    are blocked on the two word forms wherever they stand in the term, and on the word glued to
    the name of the mesh; the form glued to the release is the template's alone. "SynthSeg" is
    blocked on the segmentation method and on the brain extraction method, the two fields that
    have the member `freesurfer_recon_all`. A spelling the blocks do not read ("symm.") keeps
    the member it had (C17).
  - **In `promote` the detrend rule leaves a term that resolved to nothing alone.** The checking
    pass can say that no detrending was done only in words, and the rule would have given such
    a term the order its sentence rules out. In the first build a supplied "omitted", beside
    the sentence "Linear detrending was omitted for the task data.", took `linear`.
- **Eight builds.** Each rebuild followed a review. The last two came after the gates of the
  sixth had passed.
  - The seventh came from the eighth review, which read the design text sentence by sentence
    against the code: the block on the symmetric fsaverage read its word only next to the mesh.
    It now reads the word wherever it stands, and "SynthSeg" is blocked on brain extraction too.
  - The eighth came from the eighth and ninth reviews: the noun after a mesh density had only
    to end its phrase, so a term could go on after a comma and say that the mesh is another
    one. "fsaverage 6 template, symm." then had the member `fsaverage6` under D2c, where it had
    none under HEAD. No list of what may not follow can be closed, so the rule is closed to the
    whole wording.
  - Every gate below was run again on the eighth build. After that capture one comment was
    reworded and test rows were added; the code is the same (compared as syntax trees), and
    each of the 441,216 wordings resolves in the committed tree as it did in the capture.
- **Gates (run on 2026-11-25, `4dd097b` against the eighth build):**
  - request schemas of the seven calls and the eight prompt hashes: byte-identical;
  - the checking pass's draft (`verifier.compact_draft`) for 148 stored records:
    byte-identical;
  - every wording at hand on the 39 fields that have a vocabulary (441,216: 23,370 from D3's
    gates and reviews, and the rows the mapping and the first nine reviews of D2c probed):
    372,615 resolve the same and 68,601 differently. Each changed row is attributed to one item
    of the rulings by a condition written in the comparison script; none is left over;
  - the 35,121 wordings the "or" rule changes, by six checks written apart from the code: no
    row fails one. The same checks flag the third, fourth and fifth builds;
  - every wording of the target surface that holds "sym" or a longer form of it as a word
    (55,329), and every wording of brain extraction or segmentation that names SynthSeg
    (3,752): none has the blocked member. Under HEAD 12,722 and 1,171 had it, and under the
    sixth build 10,543 and 708;
  - every wording of the target surface that has a member where HEAD gives none (547): each is
    the mesh, its density and one of the four nouns and nothing else. Under the seventh build
    4,270 of 4,817 such wordings held more than that;
  - the value-in-quote check on the 441,216 wordings, each against a sentence that holds it, a
    sentence without it and one sentence per family term of its field (1,388,508 checks per
    tree): a row whose member D2c leaves as it was has the same outcome on each of them. 1,677
    rows whose member or items changed have another outcome on some quote;
  - `reresolve_terms.py` on six record sets (1,944 terms): 7 terms change. The two aliases
    resolve (oconnor_2017, ladouceur_2023), and "MSM folding" and "MSM multimodal" (smith_2013)
    take the status underspecified. Held-out papers: 0 terms changed;
  - every stored record read through `parse_any_version` (1,031 files): 1,009 documents
    identical, 5 fail under both trees;
  - re-render of five record sets: 12 lines change, each the old line with the note taken off;
  - the 18 scorers on arms S, B, C and corpus_full_v3: each of the 72 reports identical;
  - `term_audit.py` on the six sets: the two aliases resolve and leave the alias candidates,
    the two MSM terms change status, and 451 aliases become 452;
  - mutation: eleven runs on a scratch copy of both trees, each mutant's diff shown non-empty
    before its run. Five runs left survivors (4 of 112, 8 of 162, 4 of 236, 1 of 353, 5 of
    388). Each was then killed by a new test, or the code it stood in was simplified or taken
    out; one of them was left out as equivalent. Six mutants in all are left out as equivalent,
    each with its reason, and none changes the resolution of a wording at hand. A seventh was
    left out on that ground until the tenth review found a wording on which it differs; it is
    listed now. The last three runs killed 420 of 420 on the sixth build, 430 of 430 on the
    eighth and 443 of 443 on the committed tree. One more run, on the seventh build, was
    stopped when that build was replaced (164 of its 422 mutants had run, each killed);
  - both suites pass in a scratch export of `4dd097b` with the 15 files of `5910cf8` laid over
    it (root 372 and extractor_mvp 2570; the tests that read untracked files skip there, as in
    CI).
- **Reviews:** ten rounds, each finding re-checked by a second agent that had to reproduce it.
  - Rounds 1 to 6 read the whole change and confirmed 29 of 36, 19 of 25, 15 of 23, 16 of 19,
    14 of 21 and 3 of 10 findings. Nine of them are in older code.
  - Rounds 7 and 8 read the design text alone, sentence by sentence against the code: 7 of 11
    and 4 of 6 confirmed, each a sentence wider than the code. One of them was also a fault in
    the code, the one that led to the seventh build.
  - Round 9 reviewed the seventh build: 6 of 8 confirmed, among them the wording that led to
    the eighth, three rows the tests lacked and one fault in older code.
  - Round 10 reviewed the eighth build: 5 of 7 confirmed, none a wrong member (a comment, three
    sentences and rows the tests lacked). Its code reviewer constructed 729,276 values of the
    target surface: every member D2c gives where HEAD gives none is right for the words.
  - Among the findings: a block written with `\b` missed "N3_FAST" (an underscore is no word
    edge there); the first build let the status choose the quote check for the family names,
    which refused "fs_LR32k" on a quote that holds it, and it did not make "MSM" an
    underspecified term because that check would pass "MSM" on a quote that names only
    FreeSurfer; the "or"
    rule made criteria of descriptions that hold an alias ("the RMS of the volume-to-volume
    BOLD change"), of negated sides and of sides whose threshold is in another measure's unit
    ("relative RMS > 0.5% BOLD"); an item the rule made let the list resolver give a member to
    the item before it.
- **Put to the author (not ruled), in the design as C15 to C22:**
  - C15: one reading of a family value in the quote check;
  - C16: the bare alias "FreeSurfer" ("SAMSEG (FreeSurfer)" resolves to
    `freesurfer_recon_all`);
  - C17: neighbours of the eight matches and of the "or" rule ("semi-rigid", "Fourier series
    regressors", "RMS framewise displacement", "fsaverage (symm.)", the bare alias "root mean
    square");
  - C18: "MSM folding" and "MSM multimodal" as aliases;
  - C19: the detrend rule and a negation in its quote;
  - C20: faults in older code (the friston24 rule, the 6param alias behind a derivative the
    rule does not read, the negations no alias table reads, the word edge of the HD-BET block,
    the source field's aliases, the list splitter, the dashes the text repair does not map, the
    quote check's word reader, the pseudo-code's "none" for an inferred term,
    `extractor._apply_resolved_citations`, `migrate_to_current`);
  - C21: wordings D3 left unresolved on purpose;
  - C22: for D4, a block and the model's member. Recommended: a member the field's block
    refuses for the term is refused from the model too.
- **Method and limits:**
  - 82 Claude Code subagents in eleven workflows (8 to map the code D2c touches, then 16, 10,
    8, 8, 8, 6, 6, 4, 4 and 4 for the ten review rounds): session usage, not an extraction run.
    Their transcripts hold 2,304 tool calls and 120,636 lines of output. The agents worked in
    code-only copies of the trees under the session's scratch folder. No call names a path
    under the repository but the two interpreters, none runs git, and none reaches the network.
    No line of output begins with a path under results, labels, ground truth, tested_lit, a
    corpus folder or this log. The copies were checked after the reviews: no file in them
    changed but Python's bytecode caches;
  - this entry was checked before it was committed (2026-11-26), sentence by sentence against
    the committed code, the earlier builds and the design text, in four more rounds: 22 agents,
    each finding re-checked by a second one. They confirmed 7 of 15, 4 of 10, 2 of 3 and 0 of 2
    findings, each a sentence that did not match the code or credited a thing to the wrong
    build; none is a fault in the code. Eight passages of the design had such faults too and
    are corrected in `d969747`: what was built or fixed and what was put to the author; where
    C20 comes from; how the quote check reads a value that holds only a family name (C13,
    C15), and what the first build did with "MSM"; what the guard of the "or" rule guards; the
    words the block on the fsaverage meshes reads; the example under C14; and, added under
    C10, what the quote check does once "N3" has left `n4`. Their transcripts (479 tool calls,
    27,530 lines of output) pass the same audit, and the copies they read are unchanged;
  - the reviewers' wordings are constructed. The gates compare resolution on wordings at hand
    and on stored records. No extraction was run, so the effect on new model output is not
    measured;
  - the "or" rule reads a bare criterion and nothing wider. A criterion with a citation, a
    qualifier or a unit in another spelling stays inside its item, and the rule leaves that
    item whole;
  - a block reads the whole term, so a term that names the member properly beside the blocked
    form loses it too ("rigid-body, not non-rigid");
  - the quote check follows the alias tables: with "N3" gone from `n4`, a value "N4" is no
    longer supported by a quote that names only N3. The gate above reads no quote of that kind;
  - the two mirror scripts do not split a stored record's items again. The re-check reads a
    stored raw value through the extraction's own path, so the "or" rule reaches a value it
    restores. No stored scrub criterion holds an "or" (193 stored terms, none of them in a
    held-out paper);
  - gate scripts and outputs: `extractor_mvp/results/d2c_gates_2026-11-25/` (gitignored). The
    rendered reports, re-resolved copies and migrated documents the gates made are not kept
    there, since they hold held-out text.
- **Checks:** root 375, extractor_mvp 2572 (2 live skipped), run again on the committed tree
  before the push; pre-commit clean on both passes. CI on `14e7003`: both jobs passed.

Commits here: `5910cf8`, `14e7003`, `d969747`, then this entry.

## 2026-11-26 (2) — the example in the docstring of the detrend rule

Committed and pushed under the author's override of the working-hours hook
(ALLOW_WORKHOURS_COMMIT=1), on a holiday. Claude Code ran the commands at the author's request.

- **The author's go-ahead (2026-11-26):** "go ahead and commit both and push when done". Asked
  which two things and when, the author chose "Comment fix + DEVLOG" and "Now, with the
  override".
- **`f13b9ad`, two docstrings reworded; no code changed.** The check of the entry above
  corrected the example under C14 in the design (`d969747`) and in the entry. The docstring of
  `coverage_extractor.detrend_field_raised` still carried it.
  - The example. The docstring said: "the review of D2c: "linear detrending was omitted" gave
    linear". Those words, supplied as the term, resolve to `linear` through the alias table,
    with no rule, in each of the four trees run (`4dd097b`, the first build, the second build,
    the committed tree). The docstring now gives the design's example: in the first build a
    supplied "omitted", beside the sentence "Linear detrending was omitted for the task
    data.", took `linear`. The other three trees leave that term without a member.
  - Three clauses of the same sentence were wider than the code.
    - "Such a term resolves to nothing": a supplied "none applied" resolves to `none`. The
      docstring now names two wordings that do resolve to nothing ("omitted", "no
      detrending").
    - "The rule would hand it the order its sentence rules out": the rule hands such a term
      the highest order its sentence names, also one the sentence affirms. Beside "Quadratic
      detrending was applied; linear detrending was omitted." the rule without `raise_only`
      gives a supplied "omitted" the member `quadratic`. The docstring now says "the highest
      order its sentence names, also one the sentence rules out".
    - "The member none for a sentence that holds the word": the rule gives such a term `none`
      where the sentence holds the alias "none" and no alias of linear or quadratic, and only
      there. Beside "None of the task runs were detrended." the rule without `raise_only`
      gives `none`, and beside "None of the task runs were detrended beyond a linear fit." it
      gives `linear`. The docstring now gives that condition.
  - The docstring of the test that pins the case
    (`test_a_supplied_term_that_resolved_to_nothing_is_given_no_member`) had the first two of
    the three clauses and is reworded with them.
- **Checks.**
  - With docstrings removed, the syntax tree of each of the two files is the one it had at
    `469776b`. The same comparison reports a changed token in a copy of each.
  - The sentences were run: `promote` on twelve pairs of a supplied wording and a sentence in
    the four trees, and the rule with and without `raise_only` on fourteen pairs in the tree
    with the fix.
  - Fresh agents read the reworded docstrings and this entry against the code in three
    rounds (the third on the one clause reworded after the second), in code-only copies of
    five trees (the four above and the tree with the fix), each finding re-checked by a
    second agent: 8 agents; 2 of 4 findings confirmed, then 0 of 2, then no finding. The two
    confirmed were the second clause above, which the first rewording had kept, and a
    sentence of this entry on the third. A reader of the first round and a reader of the
    second found the wording of the third clause unclear (not confirmed); it was made exact
    before the third round. Their transcripts (71 tool calls, 5,421 lines of output) pass the
    audit of the entry above, and the copies they read are unchanged.
  - root 375, extractor_mvp 2572 (2 live skipped); pre-commit clean on both passes.
  - Scripts and outputs: `extractor_mvp/results/d2c_gates_2026-11-25/post_commit/comment_fix/`
    (gitignored).

Commits here: `f13b9ad`, then this entry.

## 2026-11-28 — D4 of the prompt and schema design: the prompts, and the term with its member

- **The author's go-ahead (2026-11-26):** "start D4", and later the same day "commit and push
  when done".
  - It is read as the go-ahead for the items already ruled: the prompt lines of B1 and B2,
    B3 to B5, B7 to B10 and B13, C7, C8, C9, the prompt line of C10 and C12, with C2 for the
    partial rule of the intersubject row. B6 is the inference pass (D5) and changes no prompt.
  - C22 had no ruling. It was put to the author for D4 with a recommendation, and C7's member
    check cannot be built without deciding it one way. It is built as recommended and put to
    the author again (C25). C16 had no ruling either and is not built (C34).
  - What the build leaves to the author is put as the decisions C23 to C44, each with the
    facts and a recommendation: the choices the build had to make to build the ruled items,
    what it, its mapping and its reviews found beside them, one part of a ruled item that is
    not built (C32) and one earlier recommendation carried over (C34). What was found beside
    the ruled items has no ruling and is not built.
- **The author on the checks (2026-11-28).** The review rounds used up the account's weekly
  usage limit in the night to 2026-11-27, and a sixteenth round stopped there before any of its
  readers reported. When the limit came back the author asked: "what are all these checks? are
  they necessary?" Asked how much more review to run before the commit, the author chose "One
  narrow check": one reader and one verifier on what the sixteenth build changed, then the
  commit with no further round.
- **What D4 is** (built on 2026-11-26 and in the night to 2026-11-27; the last test cases, the
  gates on the committed tree and the commits on 2026-11-28): prompt text, request schemas,
  extractor code, three scripts and tests. No spec schema and no pinned scorer changed, no stored
  record was rewritten, and the project code made no model call. Five prompt hashes are
  re-pinned; the new vintage is not yet drawn.
- `a0f445c` — the change (25 files).
  - **The prompts that changed:** EXTRACTION_PROMPT, PER_ACQUISITION_EXTRACTION_PROMPT (which
    contains it), TEMPORAL_VOLUME_PROMPT, SPATIAL_PROMPT and VERIFIER_PROMPT. The hop's two
    prompts are call T's and call S's with the unchanged addendum. Every other prompt is
    byte-identical, MOTION_METHOD_PROMPT among them.
    - EXTRACTION_PROMPT: the five fields that have members return the paper's words and the
      member (C7, B5), with "other" and "-" told apart; target_space is the template (B9) and
      lists study_specific, as every line lists its field's members; surface_registration
      says a pipeline is not its tool (B4); datasets,
      cohorts and samples are parts (B3); the main text wins over a supplement's generated
      description (B13); the audit patch's text cleanups (B10).
    - TEMPORAL_VOLUME_PROMPT: every line of a field that has members lists them, and the rule
      "Fields with members" asks for the paper's words and the member (C7, B5); B4 on five
      lines; B7 and B8 in the shared rules; "none" only when the text says so, the threshold
      format and the member global_signal (C9); 12param (B1); B3, B13, B10.
    - SPATIAL_PROMPT: as call T, with B4 on seven lines; the method and the warp of spatial
      normalization (B2); the count rule on the coregistration transform and the
      normalization warp (B9); fieldmap_less on the distortion method (C9); flirt_bbr,
      boundary_based and ssd on their lines; smoothing_approach only where the text says which
      (C10).
    - VERIFIER_PROMPT: the reason slot of a draft line may hold a note on the value, and a line
      shows `member (paper: "words")` (C7); B3; B7 and B13 through CHECKING_RULES; B10.
    - Re-pinned in `tests/test_prompt_pin.py`, each with a dated note and the superseded hash:
      EXTRACTION_PROMPT `1981f3873077f8dd28ee49134ac5521dd95528cbe341d55ebe95b1a0c0440bfa`,
      PER_ACQUISITION_EXTRACTION_PROMPT
      `af4d89c4942a313188aa8704ed7d136c8263a71c5d09eb9eb04820575159ed7d`,
      TEMPORAL_VOLUME_PROMPT
      `1911edb9b2b8c1f84b59e56e4ae1e2f7b0b501e14f45f999fc448ef02cc44fa0`, SPATIAL_PROMPT
      `e2f1b7d864ad972f5d6f35378a599128c5958490c18ec9579b9696c791d51ce1`, VERIFIER_PROMPT
      `7e8c457ff318ebb6a9d574fe1279c8624413d6f41af1c508a6f2eef338d2e09f`.
  - **The answer (C7).** A field that has members answers with `TermFieldResult`: `value` is the
    paper's words and `member` the member the model reads them as, or "-" for none. An empty
    member says nothing about the reading: the table's reading stands. A list gives one
    member per item. Used for the 37 coverage fields of kind `term` or `term_list` and for
    the five fields of the shared call that have members.
  - **The model's member against the table** (`extractor._checked_term`).
    - The table resolves the words to the same member: resolved, as before.
    - To another member, or to a member where the model wrote "-": the value is kept in the
      paper's words with no member, and a note says which two readings differ.
    - The table has no member for the words: the model's member stands, with the status
      `model_mapped`. Three refusals leave the term as the table had it, each with a note: a
      block of the field keeps the member off the words (C22), the words are a family term,
      the table ties the member to a number that is not there.
    - A string that is not one of the field's members is no reading.
    - The notes are kept on the record's diagnostics (`member_notes`), and the checking pass
      reads one sentence for each of four of them in its draft.
  - **"A member returned with no term from the quote is refused" (C7).** For an answer that has
    the member slot, every term that has a member must come from one of its quotes: its own
    words stand in the quote, or, for a member the table resolved, the quote holds a name of
    the member. A value that fails is refused whole (`value_unsupported_by_quote`). Before D4
    only a tool-shaped value was checked against its quote. An answer with no member slot is
    read as before, but for a wording C12 stops from resolving: a value the checking pass
    supplies, and a re-check of an older record.
  - **C12.** The bare alias "SPM" resolves only as the whole wording (`TermRules.alone`).
    "CONN toolbox (SPM)" keeps its words, and a member from the model stands for it. A listed
    release may be written apart ("SPM 12", "SPM-8").
  - **B2.** Call S asks the method and the warp of spatial normalization, with their tables.
    `cobidas.PARTIAL_FIELDS` lists both for the intersubject row (C2), and the citation hop
    asks a cited paper for them.
  - **C9.** Several scrub thresholds are read from one stated format, numbers separated by
    semicolons.
  - **Readers.** The report marks a member that is the model's reading. `reresolve_terms.py`
    and `term_audit.py` leave as stored two kinds of the extraction's own term that holds no
    member: one the member check kept against the table, for as long as today's table reads a
    member for its words, and a detrend term from which the highest-order rule was withheld.
    The audit lists the notes in a section of its own. A re-check rebuilds an answer of D4
    with its member and its extra quotes, and reads its intensity convention with the model's
    intensity value where the record holds none.
  - **Tests:** `tests/test_term_member_d4.py` (new, 104 tests) and ten older test
    files.
- `77bf082` — the design note: the go-ahead in section 0, the decisions C23 to C44, and
  D4 as built in Part D. That entry says, item by item, where an earlier build of D4 did
  otherwise and what its review found.
- **Where the build differs from the plan.**
  - C7's refusal is read as the later ruling beside item 2 of 2026-11-09, for the fields that
    have members (C23).
  - The model's member is refused in three cases C7 does not name (C25), and in no other
    (C26).
  - A block reads a term, and a quote only for a value whose own words stand in no quote
    (C27).
  - The quote of a wording that C12 alone stops from resolving is read as it was while the
    alias resolved it (C39).
  - A faithful copy that the quote's tokens join otherwise ("rigid-", line break, "body"; "a
    24-parameter model") is found by a second reading: the tokenizer's own tokens, cut again
    at its two joins. One half of a word that a line break split is no word there ("BET" in
    "opti-", line break, "BET").
  - "ANTs SyN" and "SyN" are aliases of `ants_syn`. A block keeps the plain alias "ANTs" off
    a wording that names SyN in one of the three forms the block reads, and no rule resolves
    such a wording (C42).
  - B13's mark in the report, for a value quoted only from the supplement, is not built
    (C32).
  - B7 stands in the shared rules of calls T and S and in the checking pass, as ruled, and
    not in the shared call (C41). B3's and B13's sentences are the rulings' word for word;
    B7's and B8's differ from the rulings' in the words for the statuses and in what C40
    lists.
  - The line of the coregistration method offers `flirt_bbr` for the plain forms the alias
    table reads as that member, and says that FLIRT beside BBR in any other way is `flirt`
    (C40).
- **Gates**, `ffdc07b` against the seventeenth build, the committed tree (the baseline is a `git
  archive` export of `ffdc07b`), on stored records and on every wording at hand:
  - The 15 prompts and the 12 request schemas: 8 prompts and 7 schemas are byte-identical.
    Changed: the five re-pinned prompts and the hop's two composites; the schemas of the shared
    call, of calls T and S and of the hop's two calls.
  - `reresolve_terms.py` on six record sets: each of the 150 files it writes is byte-identical
    under the two trees. C12 changes no stored term.
  - Re-render of five record sets: 376 of 376 files identical.
  - The checking pass's draft (`verifier.compact_draft`) for 148 stored records: identical.
  - Every stored record through `parse_any_version` (1,031 files): 1,009 parse under both trees,
    5 fail under both and 17 hold no preprocessing block. The 1,009 migrated documents are
    identical.
  - The 18 scorers on arms S, B and C: each of the 54 reports identical. On corpus_full_v3, 17 of
    the 18 stop under both trees on a record file with no preprocessing block, and the one that
    runs gives the same report.
  - Every wording at hand: 258 of 23,384 and 464 of 441,216 resolve differently, each from an SPM
    member to no member. Each meets a condition written apart from the code (the old tree
    resolved it through the bare alias inside a longer wording), and every wording that meets the
    condition changed. The control, the old tree against itself, reports the 258 as unchanged.
  - `term_audit.py` on the six sets: 4 lines are replaced by 29. The aliases checked go from 452
    to 475, the two fields of spatial normalization join the list of fields with rules, section 5
    is new, and the held-out line has two more counts (both 0).
  - The phrases the new prompts hold between quotation marks and no prompt of `ffdc07b` quotes
    (16, two of them listed by hand), looked for in the 1,031 record files: one is found, the
    checklist's row name "Intersubject registration", in one record file, in the checking pass's
    own words (bakker_2012). The control, two words of B7's own example, is found in 4 files.
- **Reviews and mutation.**
  - Mutation: sixteen runs on a scratch copy of the tree (every build but the second), each
    mutant's diff shown non-empty before its run. Six left survivors (5 of 91, 2 of 105, 2 of
    125, 4 of 148, 2 of 152 and 1 of 190 mutants, on the first, the third to the sixth and the
    twelfth build): eleven are killed since by new tests, the code four stood in was rewritten or
    taken out, and one is left out as equivalent, with its reason beside the list and a check of
    it on the six fields it concerns. The reviews ran mutants of their own: the seventh to the
    fifteenth found eight, five, two, four, four, four, nine, one and three alive that the list
    did not hold, each with an input that tells it from the code. Each is killed since and stands
    in the list. The thirteenth review also named two more, in the audit's flags, that no input
    was found to tell from the code. The runs on the seventh to the eleventh and the thirteenth
    to the sixteenth build killed every mutant of their lists (155, 163, 173, 178, 184, 207, 217,
    219 and 226), and the run on the seventeenth build killed 228 of 228. The pin test is left
    out of every run.
  - Reviews: fifteen rounds of read-only agents, each finding re-checked by a second agent that
    had to reproduce it: 32 of 58 findings confirmed, then 33 of 55, 38 of 50, 28 of 39, 21 of
    30, 23 of 30, 13 of 19, 17 of 24, 14 of 21, 8 of 13, 7 of 9, 9 of 14, 8 of 14, 6 of 8 and 11
    of 11. No round confirmed nothing. From the fourteenth round on, a finding says whether HEAD
    does the same on the same input, in which case its verifier judges it older than D4, and
    whether it is a gap in the tests: of the fourteenth's six, four are sentences of the texts or
    of tests, one is a gap in the tests and one was judged older than D4; of the fifteenth's
    eleven, one is a fault of D4, four are sentences of the texts or of tests, three are gaps in
    the tests and three were judged older than D4. The last eight rounds also read the decisions,
    the DEVLOG entry and every sentence about what an earlier build did, each run on the sandbox
    of every build. Every confirmed finding is fixed or, where the fix is the author's call,
    listed under C23 to C44. A sixteenth round, launched on the sixteenth build, did not run: its
    eight readers stopped at the account's usage limit before any of them reported. On the
    author's choice of 2026-11-28, one reader and one verifier then read what the sixteenth build
    changed and the sentences edited since the fifteenth round. The fix and the sentences held,
    and three low findings were confirmed: two gaps in the tests of the fix, each shown by a
    mutant that the list now holds and kills, and one test comment. The seventeenth build closes
    them in the test file and was not reviewed. A mapping of the code D4 touches ran before the
    first build. The agents worked in code-only copies of the trees. Their transcripts were read
    by script (260 agents, 9,891 tool calls, 668,281 lines of output): no call runs git, none
    reaches the network, no output line begins with a results, labels, ground-truth or held-out
    path, and no review agent names a path under the repository but the two interpreters. The
    pattern for network tools flags one search string, which holds no command. One mapping
    agent's search had an empty path list and read the working tree instead (about 30 matching
    lines in three tracked files, none a record, a label or a held-out file); it said so in its
    report, and every prompt since requires a path on every search. Another mapping agent
    searched the installed instructor package under the repository's virtual environment.
- **Method and limits.**
  - No extraction was run. What the re-worded prompts change in a model's answers is not
    measured, and the gates above read stored records, which hold no member from a model.
  - The quote test is lexical: a name of the member that is also a common word passes it.
  - A value cut out of a blocked form keeps the member the table gives its words, as before
    D4 ("rigid" quoted from "a non-rigid transformation").
  - `reresolve_terms.py` reads again, with today's table, every term of the fields it reads but
    those it leaves as stored: a stored `other` and a member that is the model's reading, as
    before D4, and the two kinds named under Readers above. The scripts cannot put a term before
    the member check again, and where the same words stand twice in one list they tell a kept
    copy from one the model declined only by today's table (C38).
  - The design note lists the other limits under D4.
  - Gate scripts and outputs: `extractor_mvp/results/d4_gates_2026-11-26/` (gitignored). The
    rendered reports, re-resolved copies and migrated documents the gates made are not kept
    there, since they hold held-out text.
- **Checks:** extractor_mvp 2,690 passed (2 live skipped), root 375; pre-commit clean on both
  passes. The code commit passes on its own in a scratch export of `ffdc07b` (2,688 and 372
  passed; the tests that read untracked files skip there, as in CI). Both suites were run again
  on the committed tree before the push. CI on `77bf082`: both jobs passed.

Commits here: `a0f445c`, `77bf082`, then this entry.

## 2026-11-28 (2) — D4b: six rulings built; no table work before the run

- **The author's rulings (2026-11-28).** Shown the open decisions C15 to C44, the author asked:
  "did we go too far into text matching again". Six of them were then explained (C30, C36, C37,
  C40, C41, C43), and the author answered: "ok approve - please STOP complicating".
  - Read as the ruling on those six, each as recommended.
  - No alias, block or matching rule is added before the run. C15 to C20, C31 and the fourth
    and fifth items of C44 wait for what the run shows.
  - Nothing else is ruled.
- `30e00c8` — the change (8 files).
  - C37: calls T and S carry the shared call's sentence, that "-" is also for a term that does
    not say which member.
  - C41: B7 holds "for the step the sentence names", and its parameters are missing "unless the
    sentence attributes the step to a citation or a pipeline", in calls T and S and in the
    checking pass. The per-acquisition prefix says that it holds over the rule on datasets
    that are preprocessed differently.
  - C36: on the warp's line, a registration in several stages takes the class of its last
    stage.
  - C30: the request schema of each of the twelve response models is hash-pinned in
    `tests/test_prompt_pin.py`.
  - C43: `term_audit.py` and `reresolve_terms.py` read `temporal_standardization.method`, by its
    member tokens.
  - C40: the prompt wording D4 wrote stands as written.
  - Re-pinned, each with a dated note and the superseded hash: TEMPORAL_VOLUME_PROMPT
    `93ac9ede4d22e4ad203ae1b077344941d1affdd4c50b7c8ee5f7c360e882bb92`, SPATIAL_PROMPT
    `244516a18157aa8276c103325d9af7174fb85e8e0b129bacfe9922d065ed3c80`, VERIFIER_PROMPT
    `ef90ca96aa0b9f7816f0c11abfd7368c158bcb3c351ee9386724bb6d3557bcd3`,
    PER_ACQUISITION_EXTRACTION_PROMPT
    `7fcf0eefcb279b2c92c996e6e0ba71d87a4672cfbd284a81f088469e8512e36e`. EXTRACTION_PROMPT,
    MOTION_METHOD_PROMPT and the twelve request schemas did not move. The new vintage is not
    yet drawn.
- `4837a9d` — the design note: the ruling in section 0, and D4b as built in Part D.
- **Gates**, the D4 tree as committed (`a0f445c`) against this one, on stored records:
  re-resolve (150 files), re-render (376 files), the checking pass's draft, the migrated
  documents (1,010) and the scorer reports (73 files) are identical. The audit report gains
  the stored wordings of the one field (32 lines added). Log:
  `extractor_mvp/results/d4_gates_2026-11-26/gates/2_gates_d4b.log` (gitignored).
- **Checks:** extractor_mvp 2,693 passed (2 live skipped), root 375, run again on the committed
  tree before the push; pre-commit clean on the second pass (the first sorted one import and
  reformatted two files). CI on `4837a9d`: both jobs passed. On the author's word no review
  agents and no mutation run were used for this step.
- **Not done:** no extraction was run, and no model call was made.

Commits here: `30e00c8`, `4837a9d`, then this entry.

## 2026-11-29 — the 17 fully labelled papers run on the API and on the author's plan; unread supplements; a second pairing of software names

- **The run of 2026-11-28**, on the author's word ("run the 17"): `6968a9d` in a pinned worktree
  with the three-line effort switch of design note B10 (not committed), Fable 5.2 at effort medium
  on the Anthropic API, GROBID text, six corpus folders. 17 records, 227 calls, 0 retries, 0 parse
  errors, USD 37.57 metered. silchenko_2023 has status `methods_not_found` and was read whole.
  - Pinned scorers, label rows: 229 agree, 104 disagree, 93 missed, 15 collapsed, 2 split. On the
    12 papers that have a record in arm B of 2026-11-15: 179 / 61 / 65 / 15 / 1, against arm B's
    173 / 64 / 66 / 15 / 3.
  - Term audit: the model's member and the table's named two different members 0 times; the
    member check wrote 4 notes in all.
  - `extractor_mvp/results/run17_2026-11-28/` (gitignored) holds the runner and the scores.
- **The same 17 through the Claude Code CLI on the author's plan**, 2026-11-29, on the author's
  word: `6968a9d`, the worktree not edited; each model call sent as one `claude -p` (2.1.309,
  effort medium, prompt caching off) in place of `litellm.completion`. 228 calls, 0 failed, 0
  re-asks, tokens worth USD 38.37 at the API's prices, nothing billed.
  - Label rows: 223 / 115 / 88 / 15 / 2. Against the API run, 24 of 426 rows changed verdict
    (the 17 paper-level software states are not among the 426): 5 to agree, 10 from agree.
  - What the CLI sends that the API run did not: a one-line system prompt, an environment note
    after the prompt, and the tool under the CLI's own name and description. In the ten requests
    of bassett_2011 the schema equals the response model's, and the effort setting is the same
    (captured against a local stand-in, in key mode; the request under the plan login was not
    seen).
  - The usage meter rose from 34 % to 45 % of the weekly Fable limit while 16 of the papers ran.
    Two other sessions of the account were active, so the run's share is not known.
  - `extractor_mvp/results/run17cc_2026-11-29/` (gitignored).
- **The 214 rows of the API run that do not agree, sorted by mechanism** from the scorers' own
  reports (no row was checked against a paper's text): three papers with several datasets 69;
  "deferred" on one side only 43; software 38 (30 packages missed, 8 paper-level states); the
  resting-state feature card, which the extractor does not fill, 18; partially_reported against
  reported 18; motion, where the label is a named tool and the record's `method` holds an
  operation's words, 6; other state disagreements 11; other missed or split rows 11.
- `a7c1802` — supplements.
  - `batch.load_supplement` read only `<stem>_supp.pdf`. A `<stem>_SI.pdf` is read too when no
    `_supp` file is there. Yang_2025's and Bassett_2011's are the two supplements of the corpus
    under that ending; neither had been read.
  - `methods_finder.find_supplement_mri_section`: when an MRI heading is found, the slice starts
    at it or, earlier, at the first paragraph that opens with one of the same words. In
    Yang_2025's supplement the heading of the fMRI section is one line with its paragraph, and
    the slice began at "Diffusion MRI data processing" below it. The finder of `6968a9d` and this
    one, on the eight supplement PDFs of the corpus: seven are read, and the slice differs for
    Yang_2025 alone (start 6599 to 2457).
  - Re-run on the plan of bassett_2011 and yang_2025, from a worktree at `6968a9d` carrying this
    diff. yang_2025's 33 label rows (its paper-level software state apart) go from 2 agree, 8
    disagree, 23 missed to 11, 6, 13 and 3 collapsed. bassett_2011's 21 rows go from 16, 2, 3 to
    15, 2, 4. With the two records in place of the plan run's, the 17 papers read
    230 / 114 / 79 / 18 / 2.
  - sims_2021's supplement holds figures and about 300 characters of text; it is not a case.
- `3ae3de6` — `scripts/posthoc_software_pairing.py`, a second reading beside the pinned software
  scorer, on the author's approval of 2026-11-29. Not pre-registered; the pinned scorer is
  imported and not changed. A label package it left missed is paired with a record package it
  left unmatched when the tool table reads both names as one tool, or one name is a whole-word
  phrase of the other. Over the 67 label packages of the 17 papers: the API run has 30 missed as
  scored, and the second pairing adds 11 (the state agrees for 8, disagrees for 3); the plan run
  32 and 10 (6, 4); the plan run with the two re-run records 31 and 11 (7, 4).
- **Checks:** extractor_mvp 2,699 passed (2 live skipped), root 375, run on the committed tree
  before the push; pre-commit clean on the second pass (the first reformatted the two new
  files). Controls, both run: with the lookup as it was, the `_SI` file is not found; with the
  finder as it was, the new slice test fails. No review agents and no mutation run, on the
  author's word of 2026-11-28.
- **Not done:** no prompt changed and no pin moved. The motion labels' `resolved_tool` is blank
  for the 17 papers, so `score_motion_resolved.py` scores none of them. The rule for "deferred"
  against "not reported" and the per-dataset rows are not started.

`extractor_mvp/results/fix1_supplements_2026-11-29/` (gitignored) holds the re-run and the tables.

Commits here: `a7c1802`, `3ae3de6`, then this entry.

## 2026-12-01 — the rule on a named pipeline; two wider questions; the model may read that a step was performed

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).
The work ran from 2026-11-29 to 2026-12-01 and was held uncommitted on the author's word.

- `37ee552` — the author's rule of 2026-11-29: "if it says hcp pipeline, or whatever default
  pipeline, then having the pipeline steps listed as deferred is good. However, say slice timing
  isn't mentioned in the step AND it's not part of the pipeline AND there's no explanation or
  explicit writing saying 'we did not run...' then it's not reported."
  - `pipeline_steps.py`: seven pipelines by sixteen steps (yes, no, depends). The assistant
    drafted the table from its knowledge of the pipelines' documentation without re-reading it,
    and the author accepted it as drafted. No cell carries a source; it is here and not in
    `fmri_defaults_kb` for that reason.
  - `render.flatten` marks every step row with the listed pipelines the record names (its base
    pipeline, and what its fields are deferred to). `cobidas`: where no field of a step or report
    row is extracted, "not reported" becomes "deferred" when the pipeline performs the step, and
    "deferred" becomes "not reported" when it does not and every deferral is to such a pipeline;
    in `kind_state` and `assess_coverage`. A report row the rule decided says why.
  - On the 17 records of 2026-11-29 (the plan run with the two re-run records), pinned scorers,
    no model call: 230 / 114 / 79 / 18 / 2 before, 240 / 104 / 79 / 18 / 2 with the rule. 22 rows
    changed: 14 to agree, 4 from agree, 4 still disagreeing. The 4 are achuthan_2023's
    coregistration, despike, intensity correction and initial volumes, where the table says CONN's
    default pipeline does not perform them and the labels say deferred. Re-render gate against
    `668c149`: 12 reports identical, 5 changed.
  - Not reached: three rows of sims_2021 deferred to the pipeline's citation in another sentence;
    yang_2025, whose record holds no base pipeline.
- `cbb88b9` — prompts, on the author's words "let's not make the prompt narrow (remember let the
  llm do what it's made for please)" (2026-11-30) and "let the model make these inferences.
  doesn't need implied its obvious to a human" (2026-12-01).
  - `segmentation_performed` asks whether the structural image was segmented "in any way the
    text reports"; `coregistration_performed` whether the functional and structural images were
    aligned "in whatever words the text uses". No exclusion was added. Six papers re-run on the
    plan (79 calls, tokens USD 12.28 at the API's prices): 240 / 104 / 79 / 18 / 2 to
    248 / 99 / 77 / 18 / 1; 9 rows changed, none from agree. dimitrova_2002's coregistration is
    read; sims_2021's "V1 eccentricity segments" and the "co-registered" that bakker_2012 and
    yassa_2010 use for head motion were not misread.
  - The FIREWALL of the shared rules of calls T and S: a tool or a value is still never
    inferred; whether a step was performed is read "as a reader in the field would", and a step
    the text does not name "was still performed when what the text does state needs it". No new
    status. li_2024 alone first (segmentation now "yes", from the regression of white-matter and
    CSF signals; no other performed answer of that paper changed), then the other 16 on the plan
    (212 calls, tokens USD 36.80): 4 more performed answers went from missing to yes
    (segmentation in schwartz_2018, silchenko_2023 and greene_2022; coregistration in
    cattarinussi_2026) and none from yes to missing. Label rows 248 / 99 / 77 / 18 / 1 before,
    245 / 89 / 88 / 20 / 1 after; 35 rows changed (10 to agree, 12 from agree), 4 of them moved
    by the performed answers and 10 in marek_2022 with the draw.
  - SPATIAL_PROMPT and TEMPORAL_VOLUME_PROMPT are re-pinned with dated notes.
  - Tried and not in this commit: the SCOPE paragraph without its lists of what is in and out of
    scope, run on li_2024 on 2026-12-01; no row moved, and the paragraph was put back.
- **Checks:** extractor_mvp 2,709 passed (2 live skipped), root 375, run on the tree as
  committed, before the push; pre-commit clean. The tests of the rule fail with the rule switched
  off (run on 2026-11-29). No review agents and no mutation run, on the author's word of
  2026-11-28.
- **Not done:** the design note does not yet carry these rulings. The report states "partially
  reported" for three rows only (the rulings of 2026-11-24); on the latest records 20 of the 25
  rows where the label says partially reported and the record reported are on cards with no such
  rule. The per-dataset rows are not started.

Notes and runs (gitignored), under `extractor_mvp/results/`: `fix1_supplements_2026-11-29/`
(the rule), `fix5_broad_questions_2026-11-30/`, `fix6_scope_2026-12-01/`,
`fix7_infer_performed_2026-12-01/`, `fix7b_infer_performed_16_2026-12-01/`.

Commits here: `37ee552`, `cbb88b9`, then this entry.

## 2026-12-01 — "partially reported" on four more steps, by what D.3 asks

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- `2cd323c` — the author's ruling of 2026-12-01: the states follow COBIDAS. A step is reported
  when the paper gives what D.3 asks for it, and partially reported when it is performed and asked
  items are missing. Until now only three report rows had such a rule (the rulings of 2026-11-24).
  - `cobidas.PARTIAL_FIELDS` gains four steps, read through `kind_state`, with the items the
    prompts quote from D.3: nuisance regression (the regressors; tissue and signal definition when
    tissue signals are regressed; the number of physiological regressors when some are used),
    segmentation (method), scrub (criterion, threshold, censor or interpolate; the interpolation
    method when interpolated), ICA denoising (method). `_PARTIAL_WHEN` holds the conditions. An
    item deferred to a citation counts as given and the tool name is not an item, as before.
    Motion expansion is left out: D.3 asks it only for motion regressors, and no field says
    whether a paper used any (silchenko_2023 regresses tissue signals alone).
  - Not given a rule, on the same ruling: distortion and gradient distortion correction (D.3 asks
    only whether it was used), CompCor (the name D.3 asks is CompCor itself), temporal filtering
    (not a D.3 row).
  - Sized before building on the 17 records of
    `fix7b_infer_performed_16_2026-12-01/scoring/all17`, the rule patched into an export of
    `0388200` (control: the export without the patch scored those records row for row as before).
    The author approved the four steps with motion expansion left out ("Yes, build four").
  - Pinned scorers on the same records, no model call: 245 / 89 / 88 / 20 / 1 before,
    248 / 86 / 88 / 20 / 1 after. 10 rows changed: 6 to agree (nuisance regression in li_2024,
    sims_2021 and greene_2022's HCP rows; segmentation in li_2024 and silchenko_2023; scrub in
    bakker_2012), 3 from agree (nuisance regression in greene_2022's Yale rows, ladouceur_2023 and
    yang_2025, where the record has no tissue definition and the label says reported), 1 other
    (greene_2022 segmentation, now partially reported against a label of not reported). In the
    sizing I told the author 7 rows would turn to agree; the simulation's own list held 6.
  - Re-render gate against `0388200`: 15 reports identical, 2 changed (greene_2022 and
    silchenko_2023, the Segmentation row with "not stated: method"). li_2024's Segmentation row
    stays flagged by the checking pass, which outranks the partial state.
- **Checks:** extractor_mvp 2,714 passed (2 live skipped), root 375, pre-commit clean. The five
  new tests fail with the four steps removed, and the two that test the conditions fail with
  `_PARTIAL_WHEN` emptied (run). One existing test changed: its canned scrub step states only the
  censoring and now reads partially reported, and reads reported once its items are given.
  No review agents, on the author's word of 2026-11-28.

Notes (gitignored): `extractor_mvp/results/fix8_partial_d3_2026-12-01/`.

Commits here: `2cd323c`, then this entry.

## 2026-12-01 — the rows labelled per dataset: a second reading of a whole-paper answer

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- `7927bc9` — `scripts/posthoc_whole_paper_answer.py`, a second reading beside the pinned
  scorers, on the author's words "start the per-dataset rows" and, of the two ways offered,
  "Second reading". Not pre-registered.
  - The cause, counted on the records of `fix7b_infer_performed_16_2026-12-01/scoring/all17`:
    of the 97 label rows split by dataset (software apart), 75 were not compared. The record gives
    the step one answer for the whole paper, and the pinned rule (`applies_to_scoring.score_field`,
    DESIGN_applies_to.md section 5) scores that "collapsed" when the answer equals one dataset
    row's and "missed" otherwise.
  - The reading: a whole-paper answer is scored against each dataset row by the scorer's own test
    (state, and the values as stated). Everything else is the pinned scoring. The pinned scorers
    run in-process with `score_field` replaced; no pinned file changes. The reports are written
    as `score_arms.py` writes them.
  - Sized before building with the rule patched into an export of `3f65a10`; the built script's
    reports equal that simulation's, report by report, apart from the records path.
  - Counts on the same records: pinned 248 / 86 / 88 / 20 / 1, second reading
    276 / 119 / 47 / 0 / 1. 61 dataset rows are now compared: 28 agree (marek_2022 10,
    yang_2025 9, greene_2022 5, four others), 33 disagree (marek_2022 22, mostly its HCP data,
    which came preprocessed; yang_2025 6; greene_2022 4; ladouceur_2023 1). 16 dataset rows stay
    missed: the record has parts of its own under other names, or leaves a dataset out.
- **Checks:** extractor_mvp 2,717 passed (2 live skipped), root 375. pre-commit clean on the
  second pass; the first, run before the commit, joined one line of the new test. The first test
  fails with the pinned rule in place of the new one (run). No review agents, on the author's word
  of 2026-11-28.
- **Not done:** the prompt change the 33 rows point to (an answer per dataset where datasets were
  processed differently; live runs on marek_2022, yang_2025 and greene_2022).

Notes (gitignored): `extractor_mvp/results/fix9_whole_paper_answer_2026-12-01/`.

Commits here: `7927bc9`, then this entry.

## 2026-12-02 — provider-preprocessed data deferred to its release; Sonnet 5.5 on the 17 papers

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).
The runs below were made on 2026-12-01; the commit is of 2026-12-02.

- **Sonnet 5.5 on the plan** (the author: "test sonnet 5.5 on all the 17 papers using my
  account"). Every run since 2026-11-28 had passed Fable 5.2 explicitly. Worktree at `0a5cf3c`,
  `claude -p`: 17 papers, 217 calls, 0 failed, tokens worth $7.04 at API prices (Fable about
  $38). Pinned 234 / 87 / 107 / 14 / 1 against Fable's 248 / 86 / 88 / 20 / 1; second reading
  278 / 127 / 37 / 0 / 1 against 276 / 119 / 47 / 0 / 1. One draw per model. The author chose to
  do prompt work on Sonnet ("Yes, on Sonnet"). Notes: `extractor_mvp/results/sonnet55_17_2026-12-01/`.
- **Tried and dropped:** a `VARIANT_RULES` bullet asking for an answer per dataset where datasets
  were preprocessed differently. On the API with Fable (`fix10_per_dataset_2026-12-01`, $7.76) it
  made marek_2022 split by dataset but moved 1 of the 49 targeted rows; on Sonnet the model hardly
  splits at all. Dropped on the author's word ("Keep rule, drop bullet").
- `1d078df` — `PREPROCESSING_RULES`: preprocessing a data provider applied to a released dataset
  is deferred to that release, the author's ruling ("Deferred"); until then it was reported as
  applied (item 3 of 2026-11-09). Through `CHECKING_RULES` the checking pass reads the same.
  - Drawn on Sonnet 5.5, 17 papers, together with the bullet above (`fix11_provider_deferred_2026-12-01`,
    $8.26). Against the Sonnet baseline: pinned 237 / 87 / 99 / 20 / 0, second reading
    277 / 126 / 40 / 0 / 0; 31 rows changed, 12 to agree, 13 from agree. silchenko_2023 +5 (the
    deferrals to its ICA-FIX release); 6 from agree on papers with no release, which the change
    does not reach. One draw per arm, so the headline is within the run-to-run spread; the
    release deferrals did rise (sims_2021 1 to 19 fields, cattarinussi_2026 22 to 49).
  - Five pins moved with dated notes. The checking pass's text is the one drawn; the extraction,
    per-acquisition, temporal and spatial prompts moved again when the bullet was dropped, so as
    committed they are not yet drawn alone.
  - `provider_applied.py` marks extracted fields only, so it no longer finds these steps.
- **Checks:** extractor_mvp 2,717 passed (2 live skipped), root 375; pre-commit clean at the
  commit. No review agents, on the author's word of 2026-11-28.

Notes (gitignored): `extractor_mvp/results/fix11_provider_deferred_2026-12-01/`.

Commits here: `1d078df`, then this entry.

## 2026-12-02 — seven pipeline-table cells marked as performed

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- **Sized and skipped first:** "partially reported" rules for distortion correction, gradient
  distortion correction, filtering and brain extraction. On the records of
  `fix11_provider_deferred_2026-12-01` the best field set gained 5 rows (distortion with the tool
  name, against the coregistration ruling); filtering and brain extraction lost rows on every
  field. The author: "Skip it". Nothing built.
- `2719a60` — `pipeline_steps._TABLE`, on the author's ruling ("Yes, mark them"): CONN
  coregistration, distortion correction, gradient distortion correction, intensity correction,
  non-steady-state removal and despiking, and ABCD-BIDS non-steady-state removal, each marked as
  performed (were no, or depends). These were the rows where the label says deferred and the record
  not reported because the draft table of 2026-11-29 said the pipeline does not perform the step,
  or did not decide.
  - Of the 22 such rows on those records, the other 10 were left: 6 where a cell change trades
    rows (fMRIPrep scrubbing and smoothing, ABCD-BIDS despiking and slice timing), 5 where no
    pipeline is named, 1 the other way round (cattarinussi_2026 brain extraction).
  - Re-scored the stored records (no model calls): pinned 237 / 87 / 99 / 20 / 0 to
    247 / 77 / 97 / 22 / 0; second reading 277 / 126 / 40 / 0 / 0 to 289 / 114 / 40 / 0 / 0.
    12 rows changed in each reading, none from agree: achuthan_2023 5, schwartz_2018 6,
    marek_2022 2 (pinned: marek's two dataset rows collapsed, from missed).
- **Checks:** extractor_mvp 2,717 passed (2 live skipped), root 375; pre-commit clean on the second
  pass (ruff format rewrapped the test on the first). No review agents, on the author's word of
  2026-11-28.

Notes (gitignored): `extractor_mvp/results/fix12_pipeline_cells_2026-12-02/`.

Commits here: `2719a60`, then this entry.

## 2026-12-03 — the software card lists every package

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- `bcee909` — `SPATIAL_PROMPT`, on the author's ruling ("Yes, every package"): `software_mentions`
  lists every piece of software the methods name as used in the study, whatever it was used for.
  It had listed only software used for a preprocessing step in scope, while the labels list
  analysis and statistics software too. The spatial pin moved with a dated note; the scope test
  was rewritten for the ruling.
- **Run:** Sonnet 5.5 through `claude -p`, 17 papers, 0 failed calls, tokens worth $8.52 at API
  prices. Before: the records of `fix11_provider_deferred_2026-12-01` re-scored with the code of
  `ada7ca7`.
  - Pinned 247 / 77 / 97 / 22 / 0 to 262 / 71 / 92 / 18 / 0; second reading
    289 / 114 / 40 / 0 / 0 to 311 / 110 / 22 / 0 / 0.
  - Software card: 13 rows to agree, 2 from agree (hermans_2024 FreeSurfer, maheu_2011 Matlab, not
    listed this draw); 44 agree, 20 missed, 3 disagree of 67.
  - Other cards, second reading: 14 to agree, 8 from agree; the change does not reach them, so of
    the size of the draw.
  - Still missed: about 10 name mismatches (SPM against SPM12 or SPM99, AFNI's and FSL's long
    names, ABCD-BIDS); the rest not listed (MATLAB, R, GraphPad Prism, Rex, HCP pipelines,
    FreeSurfer in two papers). One draw.
- **Checks:** extractor_mvp 2,717 passed (2 live skipped), root 375; pre-commit clean. No review
  agents, on the author's word of 2026-11-28.

Notes (gitignored): `extractor_mvp/results/fix13_all_software_2026-12-03/`.

Commits here: `bcee909`, then this entry.

## 2026-12-04 — resting-state features, beside the schema

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).
The work ran on 2026-12-03.

- `30c36db` — on the author's rulings ("Yes, build it", "Option 2, beside"): call T
  (`TEMPORAL_VOLUME_PROMPT`) lists each resting-state measure the study computes (measure, band,
  ReHo neighbourhood and measure, quote), an empty list when none. It is stored in the record's
  own key `resting_state_features`, not a schema field, so the schema version did not move. Each
  entry is marked verified when its quote resolves and holds the measure's words, and kept
  either way. The report shows the measures after the coverage, not as a D.3 row and not
  counted. The v2 scorer reads the key; after the run the author ruled "Yes, count them all", so
  every listed measure counts, verified or not; a record without the key stays not_assessed.
  The prompt, request-schema and scorer pins moved with dated notes.
- **Run:** Sonnet 5.5 through `claude -p`, 17 papers, 0 failed calls, tokens worth $7.99 at API
  prices. Before: the records of `fix13_all_software_2026-12-03`, scored with the same code.
  - Pinned 262 / 71 / 92 / 18 / 0 to 281 / 55 / 85 / 22 / 0; second reading
    311 / 110 / 22 / 0 / 0 to 324 / 93 / 26 / 0 / 0.
  - Resting-state card: 0 to 16 of 18 agree; bassett_2011 and silchenko_2023 listed no measure.
    Counting verified measures only, as first built: 9 agree.
  - Other cards, second reading: 9 rows to agree, 11 from agree; on the cards call T reads, 1 and
    5. One draw.
  - Values agree 106 to 104 (second reading). All 17 papers' labels count functional
    connectivity; none labels ALFF or ReHo, the measures D.3 names.
- **Checks:** extractor_mvp 2,722 passed (2 live skipped), root 375; pre-commit clean. No review
  agents, on the author's word of 2026-11-28.

Notes (gitignored): `extractor_mvp/results/fix14_resting_state_2026-12-03/`, with the value
mismatches sized by cause in `values/`.

Commits here: `30c36db`, then this entry.

## 2026-12-05 — software names paired in the second reading; a per-dataset test dropped

- **Tried and dropped, nothing built:** who applied each step to each dataset, asked as one
  question per paper (the author: "Yes, draft it", "Yes, run the test"). Sonnet 5.5 through
  `claude -p` on marek_2022, greene_2022 and yang_2025, 3 calls, $0.37 at API prices; scored by
  state against fix14's second-reading rows: of 68 dataset rows, 4 to agree and 7 from agree.
  marek_2022's HCP steps came back "not stated" against labels of deferred; where the model said
  the data provider applied a step (yang_2025, greene_2022), the labels read it reported or
  partially reported. Notes: `extractor_mvp/results/fix15_dataset_steps_test_2026-12-05/`.
- `266eb20` — `scripts/posthoc_whole_paper_answer.py`, on the author's words ("Look at software
  names", "Yes, build both"): inside the second reading, the software scorer's `same_package`
  also accepts the second pairing of 2026-11-29 (`posthoc_software_pairing.how_paired`: the tool
  table, or one name a whole-word phrase of the other), which until then was listed for review
  only. The pinned scorer is unchanged.
  - Of fix14's 21 missed software rows, 12 were in the record under other words and 9 not
    listed. The rule pairs 10 of the 12; dimitrova_2002's two stay missed.
  - Re-scored fix14's records, no model calls; the built script's reports equal the simulation's.
    Software 54 / 9 / 21 to 58 / 15 / 11; all cards 324 / 93 / 26 to 328 / 99 / 16. 4 to agree
    (marek_2022 ABCD-BIDS, silchenko_2023 FSL and ICA-FIX, yang_2025 Rex); 6 now compared and
    disagreeing (SPM in four papers and AFNI in yassa_2010 with no separate version in the record;
    bassett_2011 MATLAB, with a version the label does not give).
- **Not built:** a version fused into the name ("SPM12"). The prompt keeps it whole with no version
  on purpose (`597e42e`; COBIDAS 4.3 gives SPM12 as a major-only version); the author, asked:
  "Leave it".
- **Checks:** extractor_mvp 2,723 passed (2 live skipped), root 375; pre-commit clean on the second
  pass (ruff fixed the script on the first). No review agents, on the author's word of 2026-11-28.

Notes (gitignored): `extractor_mvp/results/fix16_software_names_2026-12-05/`.

Commits here: `266eb20`, then this entry.

## 2026-12-07 — a repeat draw (run-to-run noise); values judged by a model

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

- **Repeat draw, nothing committed for it** (the author: "Size a second draw", "Yes, run one").
  Sonnet 5.5 through `claude -p`, worktree at `fca1cf1`, whose extraction code equals the fix14
  draw's (same patch-id). 17 papers, 0 failed calls, $8.57 at API prices.
  - Pinned 281 / 55 / 85 / 22 / 0 against 277 / 59 / 91 / 16 / 0; second reading
    328 / 99 / 16 / 0 / 0 against 328 / 102 / 13 / 0 / 0.
  - Row by row, of 426 label rows: 19 (pinned) and 23 (second reading) change agree, in both
    directions; net -4 and 0. Over half are silchenko_2023 and greene_2022.
  - So about 20 rows churn per draw; a net change of about 5 is noise. The resting-state card
    (16 to 17 of 18) and software (58 to 60) held.
  - Notes: `extractor_mvp/results/repeat_draw_2026-12-07/`.
- `7ef5c44` — `scripts/posthoc_value_judge.py`, on the author's words ("Yes, size it", "Yes,
  build it"). Not pre-registered. Every value the second reading scores "disagree" with a value
  on both sides is judged "same", "partly" or "different" by Sonnet 5.5 through `claude -p`, one
  call per paper; only "same" agrees. The judgements and reasons are stored in the arm's
  `value_judgements.json`, and the column reads that file alone. The pinned scorers and the
  second reading are unchanged. Motion and smoothing/filtering values are not read, as in the
  containment reading.
  - Sized first (`results/value_judge_size_2026-12-07/`, 32 calls, $0.36): by eye, about 42 of
    draw 1's 47 new "same" pairs right, about 5 generous.
  - Built and run on both draws: values agree 54 to 134 (judged same 80, partly 59, different
    30) and 55 to 141 (86, 69, 21). Against the sizing's judgements of the same pairs, "same"
    differs on 5 and 12 pairs.
- **Checks:** extractor_mvp 2,727 passed (2 live skipped), root 375; pre-commit clean on the second
  pass (ruff format rewrapped the test on the first). No review agents, on the author's word of
  2026-11-28.

Notes (gitignored): `extractor_mvp/results/repeat_draw_2026-12-07/`,
`extractor_mvp/results/value_judge_size_2026-12-07/`.

Commits here: `7ef5c44`, then this entry.

## 2026-12-07 (2) — KB defaults on pipeline steps (dropped); motion read as the named package

- **KB defaults on steps the base pipeline performs, dropped** (the author: "Infer from the KB",
  "Build smaller part one", then "Drop it"). Fields missing from the paper in a step its base
  pipeline performs were filled from the KB, and the second reading compared the inferred values.
  Replayed on the stored records of both draws, no model calls: 5 and 7 fields filled; values
  judged agree 134 to 137 and 141 to 144; 1 and 2 new wrong values (intensity correction target:
  the KB's bias field, the labels' fMRI series). An HCP `coregistration.method` KB entry was tried
  and taken back: fix 3 (2026-11-05) left it out on purpose (FLIRT-BBR, then bbregister). Most
  values these rows lack depend on the acquisition or the data release, not the pipeline. Nothing
  committed in either repository. Notes: `extractor_mvp/results/kb_fill_replay_2026-12-07/`.
- `8b2c418` — motion in the second reading (the author: "Yes, size motion", "Yes, check labels",
  "Build it anyway"). Sized first: of motion's 11 disagreeing rows, 6 were papers that name a
  package and only describe the operation; the labels give that package as the tool in 4 of them
  (li_2024, dimitrova_2002, yassa_2010, bakker_2012). Inside the second reading, a method read as
  described or undecided is read as named_tool with the record's base pipeline as the tool, when
  that is extracted and is a package, not a listed pipeline (CONN is left out: schwartz_2018's
  label says described). The pinned motion scorer is unchanged.
  - Motion 6 / 11 to 11 / 6 (fix14 records) and 5 / 12 to 9 / 8 (the repeat draw); all cards
    328 / 99 / 16 to 333 / 94 / 16 and 328 / 102 / 13 to 332 / 98 / 13. No row lost.
  - bassett_2011 moves too (base FSL; the label's tool is MCFLIRT, so its tool disagrees).
    yassa_2010's draw-2 method is VARIED and does not move.
- **Checks:** extractor_mvp 2,728 passed (2 live skipped), root 375; pre-commit clean on the second
  pass (ruff format rewrapped the test on the first). No review agents.

Notes (gitignored): `extractor_mvp/results/kb_fill_replay_2026-12-07/`,
`extractor_mvp/results/motion_package_2026-12-07/`.

Commits here: `8b2c418`, then this entry.

---

## 2026-12-08 — per-dataset steps: one call per paper, read by the second reading

- `17d235b` — the multi-dataset rows (the author: "let's first fix the multi dataset issue",
  "Yes, run the check", "Yes, model pairing"). Labels split some papers into one row per dataset;
  the record answered each step once for the whole paper, and the scorer's name rule paired 0 of
  11 dataset names.
  - `full_report.run_paper` makes one more call after the resolution call
    (`src/extractor_mvp/dataset_steps.py`, the prompt tested 2026-12-05): for each dataset and step,
    who applied it (study, data provider, not done, not stated), with a quote checked against the
    text. Stored as `record["dataset_steps"]`, beside the extracted fields, not in them; the report
    lists it last when the paper has two or more datasets.
  - Inside the second reading, a dataset row takes its state from that answer: described keeps the
    reading's state; not done is stated_not_performed; not stated is deferred when the dataset came
    preprocessed, else not_reported. A row for several datasets takes a state only when they agree.
  - `scripts/posthoc_dataset_pairs.py`: a model pairs each label part with the answer's dataset
    names, one call per paper, stored in `<arm>/dataset_pairs.json`. The second reading itself
    makes no model calls.
  - The pinned scorers are unchanged.
- **Run:** only the new call, added to the stored records of both draws (fix14's and the repeat
  draw's), claude -p Sonnet 5.5 medium; 34 calls, 0 failed, about $2.70. marek_2022, greene_2022
  and yang_2025 answered 3 datasets each, every other paper 1. Quotes found: 158 of 160 and 156 of
  158. Pairing: 18 label parts per draw, 6 calls, the same pairs in both draws, all read right.
- **Scores:** second reading 333 / 94 / 16 to 347 / 82 / 14 (draw 1) and 332 / 98 / 13 to
  346 / 86 / 11 (draw 2); 19 rows to agree and 5 from agree in both draws. Pinned rows and judged
  values unchanged.
  - The 5: marek_2022 HCP CompCor, despike and ICA and greene_2022 HCP smoothing (labels not
    reported, read as deferred); marek_2022 ABCD and UKB non-steady-state removal (labels deferred,
    read as not reported). Adding the pipeline step table was sized on the test answers and lost
    more than it won (net +12 against +13), so it is not in.
- **Cost:** every paper now makes one extra call.
- **Checks:** extractor_mvp 2,736 passed (2 live skipped), root 375; pre-commit clean on the second
  pass (ruff format rewrote 5 files on the first). No review agents.

Notes (gitignored): `extractor_mvp/results/fix17_dataset_steps_2026-12-07/`.

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

Commits here: `17d235b`, then this entry.

---

## 2026-12-08 (2) — gradient row and per-dataset values sized (not built); schema 0.8.1 and four prompt fixes

- **Sized and not built** (the author: "okay next", "Yes, size them", "Yes, test them").
  - Gradient distortion row: two of its four wrongly credited rows per draw already moved with the
    per-dataset call (marek_2022 HCP, yang_2025 EFNY). Taking the state from the per-dataset answer
    on every paper: 2 gained and 1 lost (draw 1), 3 and 1 (draw 2). Not built.
  - The values judged "different" (30 and 21), by cause: another dataset's value on a dataset row
    15 and 14, real reading errors 12 and 7 spread over about 9 causes, the intensity target's
    meaning 3 and 0.
  - Per-dataset values, tested on greene_2022, marek_2022 and yang_2025 (12 calls, about $0.60):
    every "different" goes, but "same" drops 13 and 17 (a paper that says the other datasets were
    done the same way gets no values for them); kept only where given, same +2 and +4. Not built.
    Notes: `extractor_mvp/results/fix18_dataset_values_2026-12-08/`.
- `4c414a4` — four fixes (the author: "k let's fix all the others", then all four choices).
  - Schema 0.8.1, a pure re-stamp: ScrubRemediation gains regression (flagged volumes entered as
    regressors, CONN's scrubbing); IntensityCorrectionTarget gains structural and functional, the
    image corrected (the labels' meaning). The artifact members stay so stored documents are
    valid, and are no longer offered (`coverage_fields.NOT_OFFERED`).
  - "scrubbed" and "scrubbing" are no aliases of censor; the intensity target has no aliases. The
    model reads the words.
  - Call T and call S prompts, re-pinned with a dated vintage note: the scope puts the segmentation
    of the structural image in scope whatever it feeds (tissue maps and volumes included); the
    distortion method is how the distortion was corrected, its cause being the source.
  - Run: worktree at ffda413 plus the tracked diff committed here (identical), Sonnet 5.5 through
    claude -p, 17 papers x 2 draws, 0 failed calls, $8.83 and $8.82 API-equivalent.
  - Values judged same on the seven fixed fields 19 to 23 and 20 to 23; different 14 to 7 and 7 to
    9. hermans_2024 and yang_2025 HCP intensity target right in both draws; cattarinussi_2026 and
    li_2024 tissue classes wrong to partly; scrub remediation right for schwartz_2018 and
    achuthan_2023 in draw 1 only; glasser2016_nature's distortion method gone in draw 1 only.
    glasser2016_nature and marek_2022 HCP intensity target still wrong (labels mean the fMRI series).
  - All values judged agree 134 to 137 and 141 to 140. Second reading rows 347 to 345 and 346 to
    343; pinned 281 to 272 and 277 to 269. Of the 27 pinned rows lost over both draws, 23 are on
    papers or cards the fixes do not touch (silchenko_2023 8, software names 9, greene_2022 parts 3,
    marek_2022 scrub parts 2, bakker_2012 1); the fixes' own: li_2024 segmentation in both draws
    (record now reported, label partially reported, the method agrees), schwartz_2018 remediation
    missing in draw 2; one gained (cattarinussi_2026 segmentation, draw 2).
- **Checks:** extractor_mvp 2,740 passed (2 live skipped), root 376; pre-commit clean. No review
  agents.

Notes (gitignored): `extractor_mvp/results/fix18_dataset_values_2026-12-08/`,
`extractor_mvp/results/fix19_four_fixes_2026-12-08/`.

Commits here: `4c414a4`, then this entry.

---

## 2026-12-20 — brainlife checked; freeze for the held-out run

- **brainlife.io, checked and not used** (the author: "Check brainlife first", "check for pipeline
  defaults for the KB"). Its 77 publications are almost all diffusion; none carries a paper
  citation, and the 16 papers citing a brainlife app DOI are all diffusion. Its 38 fMRI apps wrap
  fMRIPrep and C-PAC with a few switches (the defaults are the tools' own, already in the KB per
  release); the CONN and fMRI-to-connectivity apps carry their authors' own settings. What a study
  ran is on the datasets, behind a login. Nothing added to the KB. Another session found three
  papers that ran fMRIPrep on brainlife (one with a public run record).
- **The held-out labels:** liu_2005, tang_2025 and wheaton_2004 had labels only on motion,
  smoothing and filtering (11 rows), none on the 15 row cards or software. The author labels them
  with the labeler; the assistant checks the labels against the paper, so their rows are merged
  as "author-ruled, assistant exposure".
  - liu_2005 checked (the author's choices 5-7): slice timing in two rows (the localizer scan
    had none), linear trend removal on nuisance regression, three software rows, coregistration
    partially reported, brain extraction and tissue classes inferred, the Talairach method and
    resolution. Its export named the paper `Liu_2005`, which would have bypassed the held-out
    redaction; the merge-ready copy (outside the repository) has the id lowercased and the
    already-labelled motion, smoothing and filtering cards removed. Dry run: 21 rows, 14 prose
    cells withheld. Not merged yet.
- `c954394` — the freeze (the author: "Yes, freeze first", "Commit it here", "Commit the freeze").
  - The report defaults to Claude Sonnet 5.5 through the Anthropic API at effort medium; the
    runs since 2026-11-28 set the effort from outside the code. Sonnet 5.5 rejects non-default
    sampling values and a forced tool choice, so it joins Opus 5.5 and Fable 5.2 in
    `adapt_request`. The request was checked against a local server that only records it: no
    temperature, tool choice "auto", effort medium, adaptive thinking.
  - `score_arms.py` (another session's runner of the pinned scorers, untracked until now)
    committed with a test.
  - `docs/FREEZE_heldout_2026-12-20.md`: the code, model, effort and transport; 3 draws per
    paper; the pinned scorers as the headline, the second reading and the judged values named
    post hoc. liu_2005 was checked before this commit, with no code change after the check;
    tang_2025 and wheaton_2004 are checked after it.
- **Checks:** extractor_mvp 2,746 passed (2 live skipped), root 376; pre-commit clean on the second
  pass. The first commit attempt failed: the signing key was not loaded in the SSH agent.

Commits here: `c954394`, then this entry.

---

## 2026-12-20 (2) — held-out labels and the held-out run at the freeze

- `e00c812` — labels for liu_2005, tang_2025 and wheaton_2004 on the 15 row cards and software
  (the author: "check the labeling I did", "I feel like you can just fill out tang and wheaton",
  "Yes, defer them", "Merge and run"). liu_2005 labelled by the author and checked by the
  assistant; tang_2025 and wheaton_2004 drafted by the assistant from the methods text the author
  pasted, the author ruling the open calls: Tang's CVR steps it does not list are deferred to its
  refs 9 and 25 (the 2026-11-15 ruling); Wheaton's slice-timing order is left blank (the text lists
  the two steps without an order); RTIPS and mni2tal.m are kept as software. 58 rows merged with
  the rater "author-ruled, assistant exposure" before the first draw; 50 prose cells went to the
  gitignored side file. The workbooks are untracked; the commit is the progress file.
- **Held-out run** (`extractor_mvp/results/heldout_2026-12-20/`): worktree at `c954394` with nothing
  uncommitted, Sonnet 5.5 through claude -p, effort medium, 3 draws, 0 failed calls, $4.09
  API-equivalent. liu_2005's methods section was not found in any draw (read as full text).
  - Pinned scorers, 76 label rows: 42 / 15 / 6 / 12 / 1, 42 / 15 / 6 / 12 / 1, 44 / 16 / 7 / 8 / 1
    (agree / disagree / missed / collapsed / split). The 17 development papers: 281 and 277 of 443.
  - Causes of the rows not agreeing (32, 32, 30 in the row breakdown): a step done two ways
    within one paper (Tang's CVR and FC, Wheaton's group and single-subject analyses) that the
    record answers once, 13 / 13 / 9; liu_2005 read as whole text, 11 / 11 / 10; motion labels
    naming the package, 3 each; software states, 3 each; Tang's deferred CVR slice timing, 2 each.
  - Second reading (post hoc): 50, 49, 50 of 76. Six dataset parts stayed unpaired
    (`posthoc_dataset_pairs.py` leaves held-out papers out).
  - The pinned reports class wheaton_2004 "author alone" and tang_2025 "co-adjudicated" by paper
    id; their rows are assistant-exposed.
- **Checks:** extractor_mvp 2,746 passed (2 live skipped), root 376, with the new labels.

Commits here: `e00c812`, then this entry.

---

## 2026-12-22 — NARPS as a second test set: built, labels drafted, not run

- `3c1f316` — the build (the author: "Write the plan", "Build it"; decisions of 2026-12-20: answers only,
  drafted labels with a ten-team check, all reproduced pipelines, every call on the Claude plan).
  Plan and as-built notes: `docs/design/DESIGN_narps.md`.
  - **Source:** NARPS Open Pipelines (MIT) at `7310c8a`: 70 teams' answers to a form that follows
    COBIDAS, one box per step, and a derived smoothing column.
  - **Text input:** `load_text` reads a `.txt` file as it is; `find_methods_section` takes all of it
    as the methods section. Without that every team would have been "methods not found".
  - **Team texts:** answers only. An answer of five words or fewer ("None", "5mm FWHM") is led by its
    step's name, an addition to the plan; no-answers and NARPS's coded boxes are left out.
  - **Labels:** drafted by Opus 5.5 through claude -p, one call per team, $7.82 API-equivalent (three
    pilot calls before it). 70 of 70 pass the label checks and a trial merge into workbooks of
    NARPS's own; 1,531 rows. Three quotes do not stand word for word in the answers. The older ruling
    that a provider's step is labelled as applied is left out of the prompt ("Deferred" replaced it).
  - **Checks no model of ours wrote:** NARPS's smoothing and software columns (70 teams); smoothing,
    high-pass and motion regressors read from the code of the 22 reproduced pipelines (the plan had
    said 25, counting three debug files). Empenn wrote that code from the same descriptions, so it is
    not wholly independent.
  - The drafted smoothing width equals NARPS's column for 67 of 70 teams. X1Y5, 0C7Q and 3TR7
    smoothed contrast or t maps, not the time series (ruling of 2026-11-15); the check corrects the
    column for them, and 3TR7 has no width in the code settings.
  - `score_arms.py --labels-dir` scores against another folder's workbooks; a missing one is an error.
- **Open:** the author's check of ten teams (`results/narps_2026-12-22/review.md`), then the merge, a
  freeze commit and two draws. The extractor has not run on NARPS.
- **Checks:** extractor_mvp 2,766 passed (2 live skipped), root 376; pre-commit clean on the second
  pass.

Notes (gitignored): `extractor_mvp/results/narps_2026-12-22/`.

Commits here: `3c1f316`, then this entry.

---

## 2026-12-22 (2) — NARPS: labels merged, frozen, run and scored

- `a808a29` — the freeze (the author: "Pretty sure they're fine ... If you think they're fine then merge
  labels, freeze commit and run"). The author did not check the ten teams and left the check to the
  assistant, who read them beside their answers and corrected three rows of 1,531 (4TQ6, VG39, 98BT).
  No human has checked this key; `docs/FREEZE_narps_2026-12-22.md` says so.
- **Run:** 70 teams x 2 draws, worktree at `a808a29`, Sonnet 5.5 through claude -p, 0 failed calls,
  $51.01 API-equivalent.
- **Pinned scorers:** 1,066 and 1,061 of 1,531 label rows agree; 59 rows changed verdict between draws.
- **Against NARPS's own table and the pipelines' code:** smoothing width right for 70 of 70 teams and
  22 of 22 pipelines, in both draws. Analysis software 73 of 83, two of the ten others real misses.
- **An error in the key, the assistant's:** the drafting prompt put first-level motion and tissue
  regressors under nuisance regression, against the ruling of 2026-11-02, which the extractor follows.
  It is behind most of that card's 59 rows. The frozen score stands; without the card, 1,054 and
  1,049 of 1,460 (post hoc).
- **Two checks tested nothing:** the high-pass cut-off (the record has no place for seconds) and the
  motion regressors (out of scope in the first-level model).
- **A counting fault in every tally so far:** `tally_scores.py` also counts the software report's
  summary line per paper. True label rows: held-out 41, 41, 43 of 73 (given as 42, 42, 44 of 76);
  development papers 264 and 260 of 426 (given as 272 and 269 of 443). No conclusion changes.
- Results and causes: `docs/design/DESIGN_narps.md`, "Results".

Notes (gitignored): `extractor_mvp/results/narps_2026-12-22/`.

Commits here: `a808a29`, then this entry with the results.

---

## 2026-12-22 (3) — NARPS re-scored with the nuisance card corrected (post hoc)

- The author: "Fix and re-score". The nuisance regression labels of all 70 teams redrafted under the
  ruling of 2026-11-02 (first-level covariates are analysis), blind to the records; five of them
  corrected on reading, before scoring; none after. Same records, $1.95 for the redraft.
- Label rows agreeing: 1,066 to 1,103 and 1,061 to 1,100 (of 1,530; one row fewer than the frozen
  key). The card itself 12 to 49 and 12 to 51 of 70; every other card unchanged. The frozen score
  stays the headline.
- In 11 and 8 rows the extractor itself reports nuisance regression from first-level covariates,
  against the ruling.
- `scripts/narps.py`: the drafting prompt states the ruling, with a test.

Notes (gitignored): `extractor_mvp/results/narps_2026-12-22/` (`labels_v2/`, `ground_truth_v2/`,
`redraft_nuisance.py`, `rows_v2_draw*.json`).

---

## 2026-12-22 (4) — first-level model terms are analysis: CompCor and high-pass filters too

- The author asked for a literature search and a new reading of COBIDAS ("ugh can we do a lit search and
  re-read what cobidas says"), then: "Apply to both". COBIDAS Table D.4 puts the first-level model's
  movement, nuisance and drift regressors under Statistical Modeling, which bears out the ruling of
  2026-11-02; it now covers CompCor components entered in the model and the model's own high-pass filter.
- **Labelling rules:** a new ruling in `merge_labels.ROW_RULINGS` and the labeler, the labeler's
  filtering ruling amended, and the ruling appended to the README sheet of the author's rows workbook
  (backed up first; every label sheet unchanged, compared cell by cell).
- **Prompts:** the SCOPE paragraph of calls T and S and the checking pass's; three pins moved with
  dated notes. **Not yet drawn:** no extraction has run under them, so the extractor is a new version
  after the NARPS freeze and its scores are not known.
- **NARPS re-scored** on the stored records with the two cards redrafted blind: 1,130 and 1,126 of
  1,529 label rows (frozen 1,066 and 1,061 of 1,531). Post hoc.
- **The 20 labelled papers:** read for filters and CompCor that sit in a first-level model. One row
  fits: dimitrova_2002's temporal filtering, stated within SPM's statistical analysis. Changed from
  partially reported to not reported on the author's word ("Change it, then commit"), the filter kept in
  the notes; no other cell changed. The workbook is untracked. glasser2016_nature's task filter was run on the data
  and stays.
- **Checks:** extractor_mvp 2,767 passed (2 live skipped), root 376; pre-commit clean.

Notes (gitignored): `extractor_mvp/results/narps_2026-12-22/` (`labels_v3/`, `ground_truth_v3/`,
`redraft_model_terms.py`, `rows_v3_draw*.json`).

Commits here: `6d4d8cf` (this entry and (3)), then this entry.

---

## 2026-12-23 — the first-level-model prompts run on the 17 papers

- The author: "Run the 17 papers", then "Can we run the papers with my claude subscription". Worktree at
  `e0954ae`, Sonnet 5.5 through claude -p on the author's Claude plan, 17 papers x 2 draws, 0 failed
  calls; the plan's weekly meter went from 9% to 10%.
- **Nothing real was lost:** the 11 papers whose filter was applied to the data keep it in both draws, and
  so do the 11 with nuisance regression and the 2 with CompCor applied.
- **dimitrova_2002**, the one paper whose filter is its model's: gone in draw 1; in draw 2 still extracted,
  and marked WRONG by the checking pass, which had passed it in both draws under the old prompts.
- **Pinned scorers:** 267 and 267 of 426 label rows agree, against 264 and 260 with the old prompts (same
  labels). Within run-to-run noise (12 rows differ between two draws of one version), so not a gain.
- One case among 17 papers cannot show that the wording works in general. The NARPS records can:
  the old prompts reported a model's filter as preprocessing in 15 and 16 rows there.
- **A correction.** `docs/design/DESIGN_narps.md` said every call since 2026-11-29 had gone through the
  Claude plan. The run logs show one that did not: `fix10_per_dataset_2026-12-01`, three papers on
  the paid Anthropic API ($7.76), as this log says under 2026-12-02. The plan's wording is fixed. No run since
  2026-11-28 used AWS.
- The three prompt pins' notes say when the prompts were drawn.

Notes (gitignored): `extractor_mvp/results/fix20_model_terms_2026-12-23/`.

---

## 2026-12-23 (2) — the first-level-model prompts on NARPS, one draw

- The author: "Run one draw". 70 teams at `e0954ae` on the author's Claude plan, 1,633 calls, 0 failed; the
  plan's weekly meter went from 10% to 12%. Post hoc; the frozen score stays the headline.
- **The wording works.** By where the teams put the filter on NARPS's own form, with no drafted label: of
  28 teams that give a filter only for their model, the record reported it as preprocessing for 8 and 9
  under the old prompts and for none now; of 12 that list it as a preprocessing step, 11 and 11 were read
  before and 10 now.
- Against the corrected key: temporal filtering reported in error 15 and 16 to 6, nuisance regression 12 and
  10 to 7, CompCor 3 and 3 to 2; all nine real steps kept. The rows were fixed before scoring.
- **A second fault in the key, the assistant's.** The drafting prompt said FEAT's high-pass filter never
  counts as filtering, beyond the ruling. All six filter rows left are FSL teams that list the filter as
  preprocessing themselves, as bassett_2011 and glasser2016_nature do, which are labelled reported. Open for
  the author; eight labels.
- **All rows:** 1,130 of 1,529 (old 1,130 and 1,126). The three cards 155 and 156 to 171 of 210; the other
  cards 975 and 970 to 959 of 1,319, mostly software, which did not fall on the 17 papers.
- Results: `docs/design/DESIGN_narps.md`, last section.

Notes (gitignored): `extractor_mvp/results/fix21_narps_model_terms_2026-12-23/`.

---

## 2026-12-23 (3) — a filter the paper itself lists as preprocessing counts

- The author: "Yes, count it", on the question left open in (2). The paper's own words decide, whatever the
  tool: listed as a preprocessing step, a filter is filtering, FSL's FEAT included; stated only with the
  model's settings, it is the model's. Recorded in `merge_labels.ROW_RULINGS`, the labeler, and the README
  sheets of the rows workbook and the smoothing and filtering workbook (untracked; backed up first; no label
  cell changed). The latter's README also has the ruling of 2026-12-22 now, which amends its own of 2026-11-05.
- **Eight NARPS labels rewritten** from the teams' own text (43FJ, 51PW, C22U, I52Y, T54A reported; 1KB2, L9G5,
  P5F3 partially reported), after the scores had been seen. All 70 teams were searched again; no other lists
  a filter. 4SZ2 is borderline and left. The prompts and the 20 papers' labels needed no change.
- **On that key**, same records: a model's filter reported as preprocessing for 8 and 9 teams under the old
  prompts and for none under the new; listed filters read 11 and 11, now 10, of 12; the filtering card 57 and
  55, now 65, of 70; all label rows 1,134 and 1,130, now 1,133, of 1,529. Post hoc; the frozen score stays the
  headline.
- **Checks:** extractor_mvp 2,767 passed (2 live skipped), root 376; pre-commit clean.

Notes (gitignored): `extractor_mvp/results/narps_2026-12-22/` (`labels_v4/`, `ground_truth_v4/`,
`correct_listed_filters.py`, `count_v4.py`).

Commits here: `b836216` (the three entries of 2026-12-23), then this entry.

---

## 2026-12-24 — the gradient distortion row fixed; the current version on every paper set

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).
The work ran on 2026-12-23.

- The author: "fix the gradient distortion - then re-run all needed on my claude plan".
- **The fault**, left open on 2026-12-08: both D.3 distortion rows read the record's one distortion step, so a
  field-map correction was credited as gradient distortion correction. The gradient row now counts the
  step's extracted fields only when its source or method names gradient nonlinearity, or when the paper says
  no distortion correction was done (`cobidas._gradient_rows`). The citation step skips the gradient row: its
  fields are the distortion row's. No prompt, schema or pinned scorer changed; the docstring of the pinned
  `preproc_rows_scoring_v2.py` is out of date on this row.
- **Stored records scored again, not run again.** 17 papers 267 and 267 to 270 and 270 of 426; NARPS draw 1
  1,133 to 1,147 of 1,529, and steps reported that the text does not give 29 to 10 of 653. Only that card moved
  and no row that agreed was lost. Of 113 stored reports 33 change, in the gradient row, its entry in the
  not-reported list and the header counts.
- **Run now** at `8f15706` plus this fix, on the author's Claude plan (weekly meter 15% to 16%): the held-out
  papers on the current prompts for the first time, 42, 42, 41 of 73 (frozen: 41, 41, 43); NARPS draw 2, 1,161
  of 1,529. 1,730 calls, 1 failed: held-out draw 1 stopped after it and its last two papers were run right
  after. A second look at both sets, not a blind test; the frozen scores stay the headline.
- **Software on NARPS is lower with the current prompts in both draws** (199 and 201 against 211 and 207 of 252;
  the 17 papers rose), which corrects "this looks like chance" in `DESIGN_narps.md`, written on one draw. Not
  explained.
- **Open, for the author:** 25 NARPS labels, 18 of them on this row, where the team leaves to fMRIPrep a step it
  does not do ("used fmriprep data"). The key says deferred; the report says not reported for 18 and 23 of them.
- **Checks:** extractor_mvp 2,771 passed (2 live skipped), root 376; pre-commit clean. Six tests fail on the
  code before the fix.
- Results: `docs/design/DESIGN_narps.md`, last section.

Notes (gitignored): `extractor_mvp/results/fix22_gradient_row_2026-12-23/`.

Commits here: `2daf536`, then this entry.

---

## 2026-12-24 (2) — the tool installs from GitHub with one command

Committed under the author's override of the working-hours hook (ALLOW_WORKHOURS_COMMIT=1).

**Standing instruction (dated 2026-12-24, the author's):** "override always until jan 3". Commits and pushes are
allowed during work hours, with the variable above, through 2027-01-03. From 2027-01-04 the Mon–Fri 09:00–17:00
America/New_York block applies again. Recorded once, here.

- The author: "okay now make the tool installable".
- **Before:** no route worked on a fresh copy. `uv` looked for the knowledge base in a folder beside this one,
  `pip` for `fmri-repro-agent` on PyPI, and an ordinary install of the knowledge base had none of its data
  (fixed there, `b0f46aa`).
- **One package.** The root `pyproject.toml` builds `fmri_repro` and `extractor_mvp` together, with the runtime
  dependencies and the `aespa-report` command. `extractor_mvp/pyproject.toml` is now only the extractor's
  development environment.
- **The knowledge base is pinned** to `b0f46aa` in the root `pyproject.toml`, in place of the folder beside this
  one and of CI's `KB_REF`. Its data is that of `05f202f`, which local runs have read since 2026-11-24; CI had
  been on `12a82e3`. A local checkout is read only when `FMRI_DEFAULTS_KB_PATH` points to it (CONTRIBUTING).
- **Exact versions** of litellm, instructor and pypdf, as in the lock files. A fresh install took pypdf 7.4.2,
  whose text differs from 6.13.0's for 51 of 55 local PDFs.
- **Python 3.12 and 3.13 only.** litellm 1.87.1 does not support 3.14. The first push (`ae28379`) allowed it, and
  CI's new job failed there: `pip` keeps that limit and `uv` ignores it, so the local check, which used `uv` on
  3.14, had passed. Fixed in `55f1812`.
- **GROBID's cache** of an installed copy is `~/.cache/aespa/grobid`; it would have been inside Python's own
  `lib/`. A checkout keeps its own.
- **CI:** a third job installs with `pip` on 3.12 and 3.13, runs the command outside the checkout, and runs the
  extractor's tests on the installed copy.
- **Checked** in an empty home with no keys: the README's three routes from GitHub (`uv tool`, `pip`, clone and
  lock file). In the first two the 119 source and data files equal the pushed ones. The extractor's tests pass on
  `pip` installs of the same tree on 3.12 and 3.13 (2,770 passed, 4 skipped).
- **One paper** (schwartz_2018) read from an installed copy on the author's Claude plan: 15 calls, 0 failed. Its 15
  report rows equal those of both stored draws, though it was read with pypdf (no GROBID server) and they with
  GROBID. Not run: a paper with an API key.
- The README has install and run sections; the rest of it still describes the planned system.
- **Checks:** extractor_mvp 2,772 passed (2 live skipped), root 376; pre-commit clean; CI passed on `55f1812`.

Commits here: `ae28379`, `55f1812`, then this entry.

---

## 2026-12-24 (3) — the README describes the tool as it is today

- The author: "Rewrite the README", then "yes commit and push all".
- **Before:** outside its install and run sections the README described the planned system, a replication package
  with BIDS metadata, an fMRIPrep configuration and a BIDS Stats Models file. The code has none of it. It is now
  one paragraph, marked as planned.
- **Now:** a worked example, install and run, what leaves the computer, how to read a report, how it works, the
  test counts, the limits. `pyproject.toml`, `CITATION.cff` and `extractor_mvp/README.md` carry the same
  description.
- **The example** is a made-up methods paragraph read by a copy installed from GitHub at `2abbd1c`, on the
  author's Claude plan: 10 calls, 0 failed.
- **Counts in the README that no earlier entry has**, from the stored rows scored at `2daf536` (NARPS draws 1 and
  2; held-out draws 1, 2 and 3):
  - NARPS rows the report gives as done: 571 and 574. The text has the step in 527 and 528, only names the
    pipeline that does it in 34 and 34, and does not have it in 10 and 12.
  - Rows the report gives as not reported: the text has the step in 7 of 480 and 7 of 483 (NARPS), and in 1 of 30
    in each held-out draw. In another 56 and 58 NARPS rows the team wrote that it did not do the step.
  - The 36 steps and packages stated in the held-out papers: 15, 14 and 14 given. Not given because the paper does
    the step in more than one way: 8, 9 and 9. Not given because one paper's quotes do not match the PDF's text:
    6 each.
  - Cost, 20 papers in 43 runs: 9 to 35 calls and 1.0 to 3.2 minutes a paper. The token counts come to $0.31 to
    $1.01 a paper at Claude Sonnet 5.5's price ($2 in, $10 out per million). The runs were on the author's plan.
- **Found while writing, not changed:**
  - With GROBID the text in tables does not reach the model: 0 of 46 tables in the 86 papers read so far, and 3 of
    505 captions. The README says so.
  - Every report still marks most rows "unvalidated", though every row now has labels (`cobidas.VALIDATED_ROWS`,
    `DIAGNOSTIC_ROWS`). The README says so.
- **Checks:** every number and the example compared by script with the stored rows and the stored report;
  extractor_mvp 2,772 passed (2 skipped), root 376; pre-commit clean.

Notes (gitignored): `extractor_mvp/results/readme_example_2026-12-24/`.

Commits here: `4ab855d`, then this entry.

---

## 2026-12-26 — five papers drawn at random: labels merged, frozen, run and scored

The work was done on 2026-12-24.

- The author: "can you download another paper set for us to test - maybe like 5", "Draft the labels", "Keep all
  three", "Merge, freeze, run". Aitken 2022, Bachtiar 2015, Jia 2026, Pennick 2012 and Sajid 2023, drawn by a rule
  and a seed written first (`docs/FREEZE_random5_2026-12-24.md`).
- **Labels:** 112 rows drafted by the assistant from the PDFs, three open calls ruled on by the author, merged
  before the run. No other label cell changed, and the stored draws of the 17 papers and the three held-out papers
  score the same as before.
- **Run:** `b2549af`, 3 draws, Sonnet 5.5 through claude -p on the author's Claude plan, 183 calls, 0 failed.
- **Pinned scorers:** 94, 91 and 91 of 112 label rows agree. Of the 62 steps and packages the papers state, the
  report gives 56, 54 and 53. Of the other 50 rows it reports none.
- **Causes of the 18, 21 and 21 rows that do not agree:**
  - Not found, the same five in every draw: Pennick's high-pass filter and linear detrending (stated with its
    connectivity analysis), Sajid's five dummy scans (only in a table), and connectivity computed from task runs
    (Pennick, Sajid).
  - Found, but reported against partially reported: 5 in each draw. SPM12 and SPM2, whose version is in the
    name: 3 in each.
  - Motion correction named for the package: 3, 3 and 4. The report's tool line names the right package in all 15.
  - A package under another spelling (ANTs, E-Prime 1.2): 0, 2 and 2. Two ways of saying no: 2, 3 and 2.
- **A wrong value that these counts do not show.** Bachtiar's high-pass filter at 100 s is printed as "low-pass
  100.0 Hz" in draws 1 and 2 (`extractor._parse_band` reads the seconds as Hz), and Aitken's 128 s cutoff is left
  out in every draw. Eleven labeled papers and teams give a cutoff in seconds in their own text (these two,
  bassett_2011, glasser2016_nature, seven NARPS teams), and no stored report gives one of them correctly. The
  other numbers checked in these five papers are right wherever the report gives them. Fixed in the next entry.
- **How to read it:** these papers have one answer per step, so the largest cause on the 17 papers (several
  datasets, one answer) cannot occur here. The labels were drafted by a Claude model and the extractor is
  another, so readings they share count as agreement. No second person has labeled these papers.
- **Checks**, on the merged labels: extractor_mvp 2,772 passed (2 skipped), root 376; CI green on `1a9201e`.

Notes (gitignored): `extractor_mvp/results/random5_2026-12-24/`.

Commits here: `1a9201e`, then this entry.

---

## 2026-12-26 (2) — filter cutoffs in seconds reach the report

The work was done on 2026-12-24.

- The author: "Fix the cutoffs" (the entry above found them lost or misread).
- **Cause:** call T asked for a band in Hz and nothing else, so "128 s" had no field. The checking pass's words for
  it went to the band, where "high-pass temporal filtering equivalent to 100 s" was parted at its "to" and read as
  a low-pass at 100 Hz.
- **Change:**
  - One new line in call T, `filter_cutoff`: a cutoff the text gives in another unit than Hz, in its words. It
    fills the record's `cutoff`, which existed and was never asked, and which now takes words as well as a number
    (schema 0.8.2, a re-stamp). Each number of it must be in its quote, as for a band.
  - An edge in seconds is no edge of a band.
  - When the paper gives one of band and cutoff, the report shows no gap for the other.
  - No other prompt and no scorer changed.
- **Before the run:** the 198 stored records of the current paper sets give the same rows and the same report. Of
  the 61 band strings in 1,787 stored records, only Bachtiar's is read differently.
- **Run** on the author's Claude plan, Sonnet 5.5, 2 draws of 28 papers (the 17; Aitken, Bachtiar and Jia; the eight
  NARPS teams that state a cutoff): 995 calls, 0 failed. The 17 papers took as many calls as before (237 and 240).
  - The 11 papers and teams with a cutoff in seconds or as a sigma: 10 have it right in both draws (none before).
    Glasser has two, sigmas of 1,000 s and 100 s: one draw gives only the first, the other gives both without the
    word sigma.
  - Two of these teams have code settings in the key. T54A's 100 s is its code's cutoff. 51PW writes a sigma of 50 s
    and its code sets a cutoff of 50 s: the same number, another filter (in FSL a sigma of 50 s is a cutoff of
    100 s). `narps.py check` compares the numbers only and counts both as the same.
  - Also new: the two sigmas of greene_2022 and the 128 s of hermans_2024.
  - The nine papers with a band in Hz give the same band as before in both draws.
  - Label rows agreeing, which do not read the cutoff: the 17 papers 270 and 273 of 426 (270 and 270 before);
    Aitken, Bachtiar and Jia 60 and 59 of 69 (60, 58 and 59); the eight teams 123 and 122 of 191 (118 and 128).
- **How to read it:** the papers were seen before the line was written, so this is no blind test. The random-five
  counts of the entry above stay as they were scored.
- **Left as it is:** silchenko_2023's filter, which its label marks as deferred, is not in the report, as before.
  ladouceur_2023 writes 0.008 mHz and the report says 0.008 Hz, as before; the checking pass now flags it.
- **Checks:** extractor_mvp 2,782 passed (2 skipped), root 377; pre-commit clean. With each part of the change taken
  out in a copy, a test fails.

Notes (gitignored): `extractor_mvp/results/fix23_filter_cutoff_2026-12-24/`.

Commits here: `d246dec`, then this entry.

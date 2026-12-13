# Methodology Evidence Profile — Migration Inventory and Risks (migration inventory)

> Status: **Design basis (future version)** — this file does not occupy v0.0.9
> scope, it only registers "where we are now,
> where we're going, what we'll step on along the way". For the spec body see
> `docs/architecture/methodology-evidence-profile.md`; for the superior law see
> `docs/adr/0006-identity-observation-inference.md` (**Accepted** — owner 2026-12-06
> six rulings, verbatim file `docs/instructions/2026-12-06-v009-owner-decisions.txt`).
> Inventory baseline: REPO branch baseline commit `d4cddbf` (line numbers are based on this; when the migration knife starts work, each must be re-verified).

## 1. Current State: A Methodology's Vocabulary Is Scattered Across Five Places

> **Terminology note (12/06 controller ruling)**: this section follows current
> source-code vocabulary such as "Adapter descriptor" for **historical
> inventory**; "methodology adapter" is a misnomer, the correct name = Methodology
> Evidence Profile (ADR-0006 + ruling 3), details in §7(d) — this knife only puts it in writing, zero code renaming.

The descriptive face that "adding one methodology" actually has to touch today — the same methodology knowledge is cut into five places,
no single "profile" gathers them (obtained from research report §1.3 inventory):

### ① Adapter descriptor (identity + workflow sections)

`argus/adapters/superpowers.py` (455 lines, pure data + deterministic pure functions):

| Location | Content | Target attribution (profile section) |
|---|---|---|
| :42 `_MARKER_RE` | fingerprint regex `superpowers:[A-Za-z0-9][A-Za-z0-9._-]*` | `identity.fingerprints[]` |
| :127 `WORKFLOW` / :149 `PHASE_ORDER` | 15 skills→6 phases topology | `workflow.phases` / `phase_order` |
| :170 `RULES` | detection rules table (includes `counterexample_fixture` column, :175/:180 reference test names) | `conformance.counterexamples[]` |
| :235 `EVIDENCE_CLASSES` | 10-class closed observation vocabulary table | `workflow.evidence_classes[]` |
| :255 `SKILL_STEPS` | 11 skills steps table (verbatim English headings) | `workflow.skill_steps{}` |
| :450 `STAGE_DIRECT_SKILLS` | 4 stage-direct skills | `workflow.skill_steps{}` (as-is, no-fabrication face) |

### ② evidence_grammar tables (grammar section)

`argus/evidence_grammar.py` (525 lines; R15 placement law host):

| Location | Content | Target attribution |
|---|---|---|
| :102 `SDD_PLAN_ROOT` / :114 `SDD_CONTRACT_FILES` (compile out `SDD_CONTRACT_PATH_RE`) | contract path root | `grammar.contract_paths[]` |
| :145 `LEDGER_LINES` / :190 `FIX_ROUND_RE` | 7-type ledger line forms | `grammar.lines[]` |
| :329 `SDD_SCRIPTS` | 5 scripts (mechanical layer) | `grammar.scripts[]` |
| :364 `WRITE_CHANNELS` / :390 `APPEND_CHANNELS` | two file-landed carriage channels | `grammar` (channel grammar, matcher stays in same module) |
| :470 `CLAIMS` | prose claim lines (claim-only layer) | `grammar.claims[]` |
| :211 `_mask_shell_text` | costume protection grammar view | cross-profile enforcement mechanism (R-1, left in shared function library) |

### ③ check_grammars (verification summary grammar)

`argus/check_grammars.py`: `TEST_OBSERVED_PATTERN` + `CHECK_COMMAND_CLASSES` +
`CHECK_SUMMARY_GRAMMARS` (since v0.0.10 M8 **19 rows** = 7 starter rows
pytest/…/tsc + 12 cite-verified runner expansion rows rspec/phpunit/dotnet/
maven-surefire/gradle/gtest/ctest/prove/mix/unittest/nose2/mocha, each row
carries `cite` (URL + capture date, JOURNAL = docs/evidence/v010-m8/JOURNAL.md);
R15(3) "add framework = one row + one pin" + M8 "no cite, no launch")
→ target `grammar.checks[]` (framework-neutral face can also stay as a global table — details belong to the implementation knife,
this file only pins "the same knowledge is not allowed to have a second source of truth").

### ④ Query gates (gate section — §15 current identity_scoped code form)

`argus/backend/query.py`: :44 `from ..evidence_grammar import
EVIDENCE_METHODOLOGIES`, :1129 `if f["methodology"] in EVIDENCE_METHODOLOGIES`
(`evidence_grammar.py:109` registry `frozenset({"superpowers"})`).
→ target: gate judgment reads `gating.observation_gate` (per-profile),
`EVIDENCE_METHODOLOGIES` migrates to a profile attribute (research report §9 P2);
`argus/steps.py:1467`'s comment-referenced caller-side application point synchronously changes to read profile iteration.

### ⑤ Web copy tables (presentation section — ADR-0003 ruling 5 debt's frontend form)

- `web/src/stepsModel.ts:156` `recognitionCopy` (four states + ambiguous copy table)
- `web/src/views/RunDetail.tsx:90,:832` (import + methodology string hard-code fork point)
- `web/src/views/SuperpowersWorkflow.tsx` (exclusive view: :632 `SddEvidenceList` family)
- `web/src/evidence.ts:27` `findEventByFingerprint`, :50 `isDeclaredRef`
  (fingerprint drill-down static source)

→ target: `meta.labels`/`view_hints`-driven profile registry (P3),
replacing hard-code that imports specific methodology strings; drill-down family carried over.

**Registration seam current state**: `argus/backend/runtimes_registry.py` `RuntimeSpec` five slices
(:207-208 fingerprints/workflows columns) — target adds a sixth slice `profile`.

## 2. Target State Comparison (One-Sentence Version)

Five scattered places → `argus/profiles/<id>.py` six sections one booklet + registry sixth slice bridging;
derived code changes to iterate profile rows (R15 scan target for zero-methodology-vocabulary source code extends to profiles/ along the way);
frontend fork driven by `meta.view_hints`. Three-plane semantics zero change (ADR-0006).

## 3. Compatibility Risks and Mitigation (Migration Knife Must Read)

| # | Risk | Trigger face | Mitigation (existing convention upgraded) |
|---|---|---|---|
| M-1 | **Byte-compat goldens**: consolidation refactor touches any RunDetail column's bytes | wire family (steps/sdd_evidence/tasks/rework/recognition) | golden byte-identical column-by-column before/after refactor is the **acceptance definition** ("reversal only allows adding states, not changing old states" same discipline); `classify_recognition` old call-site golden carried over |
| M-2 | **RE-PIN protocol**: `tests/test_storage_migration_v006.py`'s hash-pin table (files legitimately touched must RE-PIN inside the file + reason) | any migration knife touching a pinned Core file | profile porting **should have zero touch** on pinned files; if touch is truly needed, follow that file header's "owner: whichever blade legitimately edits these files re-pins inside" protocol, silent pin change forbidden |
| M-3 | **Contract text pins**: `contracts/semantic-pipeline.md` §2 same-string pin selection fingerprint regex (:43); anchor tests (`tests/test_backend_interpretation.py`, `tests/test_contracts.py`) | identity section porting | regex string **moved verbatim**, contract lines untouched; anchor tests must stay green (this docs knife has already proven append-only untouched via pytest) |
| M-4 | **API shapes**: `sdd_evidence` etc. existing READ key rename/relocation | web + openapi | name frozen (contract-breaking red line, profile spec §5); new profile goes `<id>_evidence` new name family; required lists byte frozen (R7/ADR-0004 feature-probe) |
| M-5 | **Grammar rows drift**: "fixing grammar along the way" during porting | ②③ all tables | porting commit forbidden semantic change (diff only allows move); drift check (SKILL_STEPS 52/52 convention) and provenance column follow |
| M-6 | **Dual-write**: content fork during profile and old table coexistence | transition period | single adaptation point (profile priority, old table fallback, or vice versa — set one, write into migration knife plan); two places each evolving forbidden |
| M-7 | **Frontend hard-code removal breaks rendering** | ⑤ | only touch web/ at P3, and dual-state copy acceptance (unrecognized ∧ has observation column; Q4 has been ruled — ruling 5 sets principle, string finalized at P3) |

## 4. Sequence and Trade-offs (owner-ruled parts recorded as-is, unruled left in §6)

1. **Superpowers = first complete profile (Path C baseline)**: container stress test with all six sections filled;
   **acceptance = behavior byte-identical golden** (§3 M-1) — the value is not in new capability,
   but in proving profile can hold the heaviest current state.
2. **SDD family (Kiro-style / Spec Kit) as next tier (Path B prototype) — but only when appearing in real usage context**:
   grammar rows must come from file-landing conventions or official docs that **actually appear** in owner workflow (source pinned cite),
   must not build empty profiles from spec imagination (research report §6.3, Q6).
3. **"No credibility-for-coverage trade" explicit rule**:
   a methodology being "famous" **does not constitute** a registration reason; each profile section can only be fed by
   "already-observed carriers" or "citable official grammar". A profile without real grammar = not registered
   (better to stay in `unrecognized` + general view — the correct form of ADR-0002 Consequences).
4. **Phased (each phase independently stoppable, all additive, research report §9 adopted)**:
   P0 docs (this knife) → P1 Registry consolidation (superpowers porting + golden) →
   P2 grammar_scoped gate + first Path B profile → P3 presentation fork (view_hints
   driven) → P4 consistency suite factory (coverage/assertion matrix + challenge convention).
   Any phase stoppage does not break contract (columns all optional, profile absent = old behavior).
   **Target version attribution for each phase is scheduled by owner, this file does not set version numbers.**

## 5. Misjudgment Risk List (Research Report §7.2 Full Table Valid)

R-1 costume bytes / R-2 filename collision / R-3 cross-run contamination / R-4 declaration typo /
R-5 dual-grammar conflict / R-6 truncation misjudgment / R-7 binary residual / R-8 observation read as compliance /
R-9 grammar mis-wired back to identity (**ADR-level red line**, ADR-0006 decision 1 + §18 red line) /
R-10 dual-arm grammar drift — re-read that table before each migration knife starts; profile document lists residual face as-is.

## 6. Open Questions → Ruling Status (owner 2026-12-06 six rulings, verbatim file `docs/instructions/2026-12-06-v009-owner-decisions.txt`; Q→ruling mapping: Q1→1, Q2→2, Q3→3, Q5→4, Q4→5, Q6→6 — mapping is non-monotonic, audit traceback uses ADR-0006 end-of-file mapping table as standard)

1. **Q1 (contract)**: is the `evidence[].type` two-type law explicitly frozen as identity-plane-exclusive (rejecting grammar becoming a third type)? — research report strongly recommends "yes" (§8 rule 1). **→ Ruled (ruling 1)**: "Identity: accept only Deterministic Fingerprint or Explicit Declaration." Two-type law frozen as identity-plane-exclusive, grammar never enters identity.
2. **Q2 (gate)**: is the §18 amendment with `observation_gate=grammar_scoped` approved into contract? (if not approved, Path B all merges into Path A: external methodologies must first declare to have observation columns.) **→ Ruled (ruling 2)**: "Observation: allow \"grammar_scoped\", not restricted by whether Identity is confirmed." Approved into contract and explicitly releases identity binding; code gate widening's landing impact see §7(a).
3. **Q3 (debt)**: ADR-0003 presentation profile column currently has zero implementation — whether to use profile `meta` section as its only legal form, and register "frontend hard-code removal" as P3 acceptance item? **→ Main question ruled (ruling 3)**: unified registration unit adopted, "blocks modular, optional, independently versioned" — profile `meta` section is the presentation profile column's only legal form. **Residual ruled (owner 12/06 "Q3 can move")**: "frontend hard-code removal" upgraded to P3 (profile-ization phase) acceptance item, registration carrier follows CHECKLIST convention (each acceptance item = commit + test dual evidence, removed from this section); this file §1⑤ and M-7 inventoried scatter points are the acceptance list source. **→ Closed (2026-12-12, K5 knife)**: "frontend hard-code removal" acceptance complete — pure projector `ui_plan = project(workflow + view_hints, steps observation)` launched (structurally no methodology-name branch, source code pin constraint); view_hints closed vocabulary activated (lane_by/layout/tone/emphasize, each ≤16); §4c migration list executed (runRow name→color table removed changed to state-driven, RunDetail carrier changed to projector selecting by layout slot, stepsModel reserved group wire-first parsing, methodology-exclusive carriers all deleted — Roy 12/12 "no need to keep backward compatibility" ruling, web/src zero residual); reserved_groups additive+dark wire (schema side RE-PIN bc1c7a42→3df540ba, runtime golden 1f41b393… byte-equivalent). Dual evidence: K5 commit + test (frontend vitest 981 all green including zero-residual/nameless pin; backend pytest 1369 passed/9 skipped including wire dark leg).
4. **Q4 (wording)**: with `unrecognized` ∧ observation column present dual-state same-screen, how should the UI main copy be written so it doesn't imply "identity failure = data failure"? (under §10 "UI wording is not contract" clause this is a presentation-layer decision, but worth setting a convention first.) **→ Principle ruled (ruling 5)**: identity and observation evidence clearly separated into columns, partial evidence must never be presented as methodology conformance success; example syntax already exists (§18 "identity not recognized, but these landings were observed"), verbatim copy belongs to P3 presentation layer, constrained by ruling 5 to finalize. Current copy audit result see §7(b) (clean).
5. **Q5 (conflict law)**: when two grammar-only profiles hit the same bytes, should the observation face analogize `ambiguous`'s aggregate state, or always rely solely on provenance side-by-side? **→ Ruled (ruling 4)**: "multiple profiles may render in parallel; keep provenance; no automatic arbitration" — provenance side-by-side, zero automatic arbitration, no observation-face aggregate state introduced; verbatim consistent with §18 co-occurrence law.
6. **Q6 (first launch)**: who to choose as P2's first external profile — Kiro-style SDD (research report demo), GitHub Spec Kit (`.specify/` grammar), or one that actually appears in owner's own workflow? **→ Method ruled (ruling 6)**: "prioritize researching SDD methodologies with actually obtainable data; evaluate Spec Kit and OpenSpec; do not fabricate evidence" — first launch changed to data-driven evaluation, Spec Kit and OpenSpec evaluation first version see `docs/architecture/methodology-evidence-profile.md` §8; **still open (residual)**: "who to choose for P2 first launch" final decision awaits owner's endorsement of that evaluation (this knife does not self-rule per "no credibility-for-coverage" rule §4.3).

## 7. Owner Ruling vs Existing Architecture Conflict List (ruling-attached law: "Where implementation or existing architecture conflicts, list the problem and its impact; do not alter these principles.")

### (a) Ruling 2 (grammar_scoped) vs Current Code Gate — The Most Substantive Conflict

**Current code**: the observation face gate is an **identity-membership seam**, not the §18-approved per-profile `observation_gate` attribute —

- `argus/evidence_grammar.py:109`: `EVIDENCE_METHODOLOGIES = frozenset({"superpowers"})`, file header comment (:103-108) explicitly states "The RunDetail wire derives sdd_evidence ONLY for a run whose methodology resolves to one of these ids";
- `argus/backend/query.py:44` imports that seam, `:1129` `if f["methodology"] in EVIDENCE_METHODOLOGIES:` only then calls `steps.derive_sdd_evidence`;
- `argus/steps.py:1465-1470` comment confirms gate is applied on **caller side**: "The methodology gate (EVIDENCE_METHODOLOGIES, applied by the caller) is what keeps a run outside the evidence-grammar roster from ever paying this face".

**Behavioral consequence**: today a run with `methodology == unrecognized` (or outside registered names), even if its event stream is full of verbatim hits from registered external grammar (e.g. `openspec/changes/*/proposal.md` landing), **zero sdd-style evidence faces will render** — wire key directly absent. Ruling 2 "not restricted by whether Identity is confirmed" has taken effect at the contract layer, at the code layer is an **unfulfilled promise**: the gate's input domain (identity string ∈ constant set) and ruling 2's required input domain (profile registration ∧ grammar hit) are not isomorphic.

**What's needed to fulfill (future code knife, see §8)**: widen the single membership test to "`methodology ∈ identity_scoped roster` ∨ `∃ profile: gating.observation_gate == grammar_scoped ∧ that profile's grammar hits ≥1 in this run's event stream`"; superpowers-family existing columns go through identity_scoped branch with **zero behavior change** (§18 "changes NOTHING for them" + this file M-1 golden law).

**Tests that will change**: `tests/test_v0081_evidence.py::test_wire_absent_for_non_superpowers_run` (:708) — its "ordinary run carries NO sdd_evidence key" assertion must be restated after external grammar-only profile registration as "**no registered profile hit** ordinary run still zero evidence columns", and add a positive degradation matrix case "hits registered grammar_scoped profile → `<profile_id>_evidence` column present while `methodology=unrecognized`" (profile spec §4.4 has pre-written that key case). Existing superpowers goldens and byte-goldens all untouched (M-1).

### (b) Ruling 5 vs Current Frontend Copy — Audit Conclusion: Clean, but One Naming Red Line to Record

File-by-file audit (current rendered text):

- `web/src/stepsModel.ts:146` "Run end observed; no decisive evidence of a registered methodology observed", :149-150 "not yet decidable", :288 "counts are never completion evidence" — observation subject, no conformance assertion;
- `web/src/views/RunDetail.tsx:61` "unobserved is never a failure claim", :370 "Methodology ladder — adapter evidence" + :375 recognized tier rendered with success color — **recognition tier** coloring, not conformance judgment; ruling 5 requires this color spectrum not extend into "methodology qualified" semantics when future grammar_scoped columns are same-screen (implementation knife acceptance item);
- `web/src/views/SuperpowersWorkflow.tsx:577` "no event surface can evidence it", :593 "step evidence = event-level observation — count is never completion evidence";
- `web/src/sddEvidenceModel.ts:67` "Not observed", :72 claim-only "claims alone: the warning shape".

No current copy reads partial evidence as methodology conformance success — ruling 5 has zero conflict with **current state**; conflict face is only in the **future**: when adding `<profile_id>_evidence` columns, the title verb must be observed/not observed (§18 red line), forbidden to emit "conforms / follows X" phrasing.

### (c) Ruling 6 vs File Observation Limits — Structural Lower Bound of External Profile Observability

Both arms' file facts come from **in-run tool-call carriage** (v0.0.7 design "dual-arm artifact production end": `docs/superpowers/specs/2026-12-03-argus-v007-design.md` §1 — normalizer and live mapper extract file declarations from complete args into `artifact` events; §15 grammar placement law reads event stream, not working directory). Therefore: **Spec Kit / OpenSpec artifacts existing in repo before run start (previously `openspec init`-produced `openspec/config.yaml`, already-committed `.specify/` and `specs/` trees) are invisible to the observation face** — a run that only "reads" these files without writing in-run, event stream zero carriage → grammar_scoped column entirely absent per iron law 2 (this is honest absence, not a missing report). Contrast why superpowers is all green: its carriers (marker, ledger writes) inherently happen in-run. Evaluation implication (counted into `methodology-evidence-profile.md` §8 data availability): Path B profile's **hit rate ceiling is constrained by "whether methodology usage happens exactly inside the observed run"**; if owner needs "repo-level static scan" as supplementary data source, that is a new observation plane extension (infeasible within current contract events/collector zero-diff red line), owner must issue a separate directive — this list registers as-is, does not rule on owner's behalf.

### (d) "methodology adapters" Terminology Misnomer (owner naming question 12/06, controller ruling; not one of the six rulings, registered here for audit)

**Ruling**: the word "adapter" in `argus/adapters/` is a misnomer — the code in that package is **not GoF Adapter** (does not wrap objects, does not do interface conversion adaptation), but a **deterministic run→interpretation-field Translator / Mapper**, dispatched via registry. The true Ports & Adapters boundary lives in **collector / normalizers** (raw payload→canonical event adaptation layer).

**Evidence (current code, cited file by file)**:

- `argus/adapters/superpowers.py:73` `detect_superpowers(run, children=None)` and `:101` `classify(run, children=None)` = module-level pure functions; `classify`'s return is `dataclasses.replace(run, methodology="superpowers", stages=stages)` (:113, also :98 same-style `replace(stage, kind=…, name=…)`) — **data rewrite, not interface adaptation**;
- Zero shared Protocol / ABC in package: `argus/adapters/__init__.py` + `superpowers.py` scanned by `class|Protocol|ABC` = 0 hits (no class declarations, no inheritance); the only same-name nominal Protocol is `argus/interfaces.py:60` `MethodologyAdapter` (structural typing), but its docstring self-proves "a pure neutral-Run -> methodology-shaped-Run **rewriter**", and is only used by `tests/test_interfaces.py:46`'s isinstance structural check — production path does not go through it;
- Dispatch is **data-driven via registry**: `argus/backend/runtimes_registry.py:73` directly imports `_MARKER_RE/SKILL_STEPS/WORKFLOW`, `argus/backend/interpretation.py:149-165,:216-217` (`_fingerprint_hits` → `min(fp_adapters)`) — adding a methodology = registering one data row, not implementing an adapter class;
- True Ports & Adapters boundary contrast: `argus/interfaces.py:55` `canonicalize(raw: RawEvent) -> CanonicalEvent | None` (event-layer port) + `argus/backend/normalizers/hermes.py`, `collector/mapper.py` (hooks→canonical mapping table) — raw→canonical adaptation is **there**, not in `argus/adapters/`.

**Terminology retirement**: per ADR-0006 (three-plane method) + ruling 3 (unified registration unit), the term "methodology adapter" retires, correct name = **Methodology Evidence Profile**; this file §1①'s "Adapter descriptor" heading is the existing written trace of that misnomer (kept as historical inventory, no rewrite). "Directory renaming" (`argus/adapters/` → profile form landing point) is **explicitly deferred to future code knife** (see §8 item 5) — this knife docs-only, zero code moves.

## 8. Subsequent Phases (Awaiting Owner's Separate Directive; **Not Part of v0.0.9 Scope**, This File Has Zero Self-Ruling on Version Attribution)

Code knife work needed to land rulings, listed by dependency order (registration only, no scheduling):

1. **profile loader + sixth slice**: `argus/profiles/` module convention (stdlib-only, zero I/O) + `runtimes_registry.RuntimeSpec` adds `profile` slice + registration-is-lint (profile spec §4.1-4.2).
2. **Gate widening**: §7(a)'s grammar_scoped branch into `query.py` call side + `test_wire_absent_for_non_superpowers_run` restatement + degradation matrix new case (§18 clause-formalization contract knife synchronously).
3. **superpowers porting baseline** (Path C): five scattered places → one six-section profile, acceptance = wire byte-identical (§3 M-1/M-3 goldens all carried over).
4. **First Path B profile**: decided by owner per `methodology-evidence-profile.md` §8 evaluation result (Q6 residual) + frontend `meta.view_hints` fork (P3, hard-code removal acceptance registration ruled 12/06).
5. **Terminology / directory correct naming** (§7(d) ruling's code face): `argus/adapters/`'s name and its reality (registry-dispatched deterministic Translator) mismatch — renaming or merging into `argus/profiles/` form belongs to **future code knife**, must accompany goldens; docs-only phase zero code moves.

**Q7 (new, exposed by owner 12/06 follow-up question)**: grammar module's five slots (contract_paths/lines/scripts/claims/checks) all presuppose "standard carriers" — a methodology with zero standard artifacts has only Canonical Event sequence observable, but sequence rules currently have no slot. Whether to add `sequences` to grammar section (event-class partial order rules, carrier = our own event protocol)? Impact face: profile contract rev + §18 wording + loader validator; does not affect identity-plane law.

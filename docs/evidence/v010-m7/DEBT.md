# v0.0.10 M7 — DEBT.md: the evidence-gated abstraction journal

Knife: M7 evidence-gated REFACTOR (owner 12/07: scan technical debt + use abstraction well / design
patterns). Discipline: karpathy three laws + ADR-0005/0006 — an abstraction is paid
for by DUPLICATION EVIDENCE (the same logic in N places), inheritance loses to
composition/registry by default, and a pure rename/move never counts as a
result. Every target-pool line number below was verified live against the
pre-M7 tip `33f369d` before touching (the 12/07 debt audit's pool confirmed:
evidence_grammar.py:115, runtimes_registry.py:117-130, trace.py:66,
steps.py:58, check_grammars.py:78-114, web/runRow.ts:73).

Patterns named per item, with rejected alternatives (esp. why not
inheritance), and lines before→after. The wire golden over the full corpus
(superpowers families + fakeflow-tagged trap run) is BYTE-IDENTICAL before /
after (`GOLDEN-SHA256 1bfc11afc2e2d65e…`, docs/evidence/v010-m7/GOLDEN.sha256)
— zero intentional delta; see REPORT.md §golden.

---

## LANDED — pool 1: `EVIDENCE_METHODOLOGIES` hand-maintained gate → DERIVED

**Duplication evidence (pre-M7):**
- `argus/evidence_grammar.py:115` — `frozenset({"superpowers"})`, the §15
  identity-membership seam, kept "for import compat" by M2.
- `argus/steps.py:1276-1279` (`_evidence_view`: `prof.grammar is None →
  None`) + `argus/steps.py:1301-1313` (`evidence_plane_open`) — the LIVE
  grammar-capability predicate, contracts §20's seam successor.
  Two homes for ONE fact ("does id X have an evidence grammar?"); the
  hand set can silently drift from the table (its comment even admits it
  is dead weight nobody consults).
- `contracts/semantic-pipeline.md:347` + `:650` — both spellings of the
  same seam are contract-visible, so neither can simply be deleted.

**Pattern chosen: Registry Projection + Shared Predicate (derived read-time
view).** One predicate — `profiles.has_grammar(profile)` — and one derived
view — `profiles.grammar_profile_ids()` (argus/profiles/__init__.py, the
table's own package: the §20 read-roster pin keeps live-table reads confined
to the doors + the ONE adaptation point, so the derivation legally lives
INSIDE the table's owner). The compat name `EVIDENCE_METHODOLOGIES` survives
via PEP 562 module `__getattr__` answering from that derivation at every
access — the wire lane (`steps.evidence_plane_open`) is UNTOUCHED.

**Why not the alternatives:**
- *Static set computed at import* — registration order-dependent (the table
  is empty until the registry tail wires the built-in profile) and a frozen
  snapshot that lies the moment a mutation proof registers/unregisters.
- *Live `frozenset` subclass with overridden `__contains__`* — smuggles a
  mutable identity into a hashable/set-algebra surface (`==`, `|`, hashing)
  that is half-static; the compat consumers only ever do `in`, so the extra
  surface is unearned (karpathy law one).
- *Class-per-methodology with a `has_grammar()` override* — inheritance:
  rejected outright by ADR-0006 (identity/observation is data-driven; the
  profile system IS the composition alternative and already exists).
- *Deleting the constant* — §15 contract text (frozen §§1–20) and the
  `test_semantic_pipeline_15_is_additive_only` word-pin still name it;
  deletion is a contract knife, not a refactor knife.

**Behavior law kept:** superpowers remains `identity_scoped`
(profiles/superpowers.py:553 UNTOUCHED); the derived set feeds the
grammar_scoped/roster lane only. §15's "stdlib-only" phrasing is preserved
transitively and now ENFORCED: the re-homed AST pin
(test_v0081_evidence.py::test_grammar_module_is_pure_stdlib) allows exactly
ONE deferred relative import of the stdlib-only pure-leaf package and scans
THAT package's imports too.

**Lines:** evidence_grammar.py 531→545 (1 data line → 7-line derived face +
provenance); profiles/__init__.py 427→450 (+2 accessor fns). New regression
pins: `tests/test_v010_m7_debt.py` — register a throwaway profile with
grammar rows → it appears in BOTH faces (constant AND gate) and the sdd
face DERIVES evidence from its rows, unregister → everything gone, zero
hand lists touched; plus the anti-reintroduction scan and the m2_port
gate-vs-static-roster cross-check re-homed verbatim.

---

## LANDED (partially) — pool 2: the three bridge dicts → ONE adaptation point

**Duplication evidence (pre-M7):**
- `argus/backend/runtimes_registry.py:117` `_ADAPTER_MARKERS = {"superpowers":
  _MARKER_RE}`, `:123` `_ADAPTER_WORKFLOWS = {"superpowers": WORKFLOW}`,
  `:130` `_ADAPTER_SKILL_STEPS = {"superpowers": SKILL_STEPS}` — three
  hand-keyed rows binding profile ids↔objects, while since M2 the authority
  for "what a methodology is" is `argus.profiles.PROFILES`
  (`:114-152, 352` of the same file merge that table through the 6th slice).
  A new methodology landing a profile needed FOUR coordinated edits (profile
  module, spec slice, this bridge, nothing else) — exactly the drift the
  §19 single-source law exists to kill.

**Pattern chosen: Registry-derived read face (Composition), applied where
object identity permits; a DOCUMENTED MINIMAL bridge where it does not.**

- `skill_steps()` is now DERIVED from `_PROFILES` (`prof.workflow.skill_steps`
  of each registered profile with a non-empty step table): hand row deleted,
  registration auto-surfaces the column, proven by test (register → steps surface; unregister → the
  stage-direct degradation returns). The contributed object is the §20
  frozen VIEW over the module table — the object-identity test proves no
  copy was made (`table[skill] is sp.SKILL_STEPS[skill]`). The read face
  `derive_step_layers` widened its `isinstance(dict)` guard to
  `collections.abc.Mapping` — a frozen view is a legal plain-data input
  (§19 "profiles carry no judgment"; the guard's non-mapping degradation
  branch is unchanged).
- `_ADAPTER_MARKERS` / `_ADAPTER_WORKFLOWS` are PROVEN to stay (this is the
  knife's second OR-branch — documented, kept minimal at 2 rows):
  the §19/§20 profile row roster carries the marker as a PATTERN STRING
  (validate: "must be a non-empty regex string"), while the identity plane
  binds the COMPILED OBJECT — `interpretation.FINGERPRINTS["superpowers"]
  is _MARKER_RE` (M-3 pin, test_backend_interpretation) and `reg.
  adapter_workflow("superpowers") is WORKFLOW` (test_steps_pure.py:719).
  A profile-table derivation would `re.compile` / rebuild a DIFFERENT
  object and redden those pins; making the blocks carry compiled objects
  changes the frozen §19 roster law — not this knife's authority. The
  consumers (normalizers/hermes.py:594-595) sit behind the pure-read-plane
  red line (spec §7.4). Code comments at :114-141 carry the proof.

**Why not the alternatives:** a `ProfileBridge` base class or a
`bridge_objects()` method on Profile = behavior entering the pure-data leaf
(forbidden, spec §1 pure-data law, and inheritance-flavored — ADR-0006 default
loses). One shared `dict[str, dict]` keyed by adapter for all three slices
= re-introduces the pre-M2 aggregate the registry already replaced.

**Lines:** runtimes_registry.py 542→569 (net: 1 hand dict deleted, 1
derived accessor, 2 documented bridges, +provenance comments).

---

## LANDED — pool 3: `trace.py` Literal type-lock → honest open str

**Duplication evidence (pre-M7):** `argus/trace.py:66`
`Literal["superpowers","unrecognized"]` versus
- `contracts/argus.openapi.yaml:753, :879, :2357` — every wire `methodology`
  field is `type: string` with NO enum (the open value space, ADR-0003 §1);
- `argus/backend/interpretation.py:217` — the projection already writes ANY
  registered adapter id into the same semantic slot;
- `argus/profiles/superpowers.py` registration roster — the real membership
  authority.
Three places describe the value space; the Literal was the only CLOSED one,
i.e. a type-level lie that a second methodology id (P-091) would trip in
every type-checked consumer while runtime never cared (dataclass without
`__post_init__` validation).

**Pattern chosen: boundary-validation law, open interior (the house's own
ADR-0003/§19 shape):** WHO may claim a name is validated at the
registration doors; the pure trace model carries `str` and stays judgment-
free. No runtime validator added — that would duplicate the doors' law in
a leaf that must not know them (import-direction lint).

**Why not the alternatives:**
- *Literal with a per-profile union (`Literal["superpowers","unrecognized"]`
  + generated members)* — generation-time coupling of a pure leaf to the
  live table; impossible without an import edge the lint forbids.
- *Keep Literal for "legacy importers" (subclass per methodology)* — the
  type adds nothing a str + door validation doesn't already enforce, and
  the repo runs no type checker (grep: zero mypy/pyright config), so the
  lock was pure documentation that DOCUMENTED THE WRONG CONTRACT.
- *Widen AND runtime-validate at the field* — a second validation home
  (§19 says validation at register-time only, "register-means-lint").

**Wire impact: ZERO, no RE-PIN** — proven by (a) the new pin scanning EVERY
openapi schema carrying `methodology` for absence of `enum`
(test_wire_has_no_methodology_enum_no_repin_needed), and (b) the byte-
identical golden. Contracts untouched (§§1–20 frozen; nothing to append —
ADR-0003 §1 already ships the open space; no law text changed).

**Lines:** trace.py 90→106 (1 field line → 1 field line + 17-line provenance).

---

## LANDED — pool 4: test-recognition vocabulary: two homes → ONE global policy module

**Duplication/fragmentation evidence (pre-M7):** the knowledge "which
runner names say a test ran" was split across
- `argus/steps.py:58` — `"test-observed": re.compile(r"pytest|npm (run
  )?test|cargo test|vitest|jest")` (hints plane, design §5.3),
- `argus/check_grammars.py:78-96` (`CHECK_COMMAND_CLASSES` — whose "test"
  row is documented THERE as "the INCREMENT over the design §5.3 hints-
  plane pattern (VERIFICATION_PATTERNS["test-observed"], which stays byte-
  pinned in steps.py)") and `:98-127` (`CHECK_SUMMARY_GRAMMARS` upgrade
  rows),
- composed AGAIN at `argus/steps.py:358-370` (`CHECK_PATTERNS["test"]`
  concatenates both sources).
One policy, three mention sites, two homes, and a source-scan law
(R15 `test_grammar_law_code_holds_no_tool_names`) that had to carve out an
exemption for exactly this split. Owner ruling 12/07 (ledger M7/M8 blade split):
the test-execution recognition table stays global, does not enter the profile; M7 = consolidation, M8 = extension.

**Pattern chosen: Policy Table in a single global module (Strategy-free,
pure data) — relocated INTO the existing R15 policy home
(`argus/check_grammars.py`), which already owns the classifier + upgrade
planes.** `TEST_OBSERVED_PATTERN` joins it VERBATIM; steps.py compiles the
REFERENCE (`re.compile(TEST_OBSERVED_PATTERN)`) and the CHECK_PATTERNS
composition is unchanged (pin proves `hints + "|" + increment` byte-for-
byte). The module header now states the language-axis GLOBAL law and the
"profiles may only reference" clause (the profile's `checks` rows already
reference — pin `test_recognition_stays_global_not_profile_scoped` keeps it
that way).

**Why not the alternatives:**
- *A brand-new `global_test_recognition.py`* — would leave check_grammars
  as a SECOND global home (the split this item exists to close) and force
  every existing R15 pin to move twice; relocation into the established
  policy module is the smaller, more honest edit (a pure move of the OTHER
  half into new territory would be a rename-and-move without payoff).
- *Driving the hints regex from profile grammar rows* — directly violates
  the owner ruling (methodology-bound test recognition = language coupling
  through the profile axis).
- *Inheritance ("RunnerGrammar" base per tool)* — vocabulary is regex DATA,
  no behavior varies; ADR-0006 default composition/registry, no evidence
  for a class.

**Pure relocation, zero behavior delta:** every pattern string byte-
identical (the design-§5.3 verbatim pins still pass IN PLACE on the public
`steps.VERIFICATION_PATTERNS` surface, now with a provenance comment;
the single-source leg is ADDED in test_v010_m7_debt.py; the R15 zero-tool-
names scan is WIDENED to the VERIFICATION_PATTERNS construction block —
symmetric with its CHECK_PATTERNS sibling). No new runners added — that is
M8, untouched here.

**Lines:** check_grammars.py 127→147; steps.py:55-62 (comment+reference),
guard at 366 unchanged.

---

## LANDED — pool 5: web `runRow.ts:73` ternary → roster constant

**Duplication evidence (pre-M7):** the law string "superpowers" lived in
TWO web homes: the tokens.css header mapping comment (the SOLE mapping
table, law-pinned) and the `methodology === "superpowers" ? "success" :
"info"` ternary at `web/src/runRow.ts:73`. The ternary shape also FORCES
an edit per future id (each new success-tone methodology = code change +
test change); a roster decouples the two lanes without a view system.

**Pattern chosen: Data-Driven Selection (policy table), 1 entry.** Same
law-pinned strings, verbatim (`SUCCESS_TONE_METHODOLOGIES = ["superpowers"]`).
Behavior byte-identical: `toContain("superpowers")` ≡ the old `===`.

**Why not the alternatives:**
- *A full view_hints system (per-methodology tone/label maps)* — P3 owns
  that lane; M7 building it here would be over-abstraction with zero
  registered demand (one methodology exists on the wire).
- *Deriving the tone from `profile.meta.view_hints`* — the web bundle has
  no profile table access (pure data flow: wire → api types); an api-level
  hints face is P3's deliverable, not a debt-sweep side effect.
- *Leaving the ternary + comment* — the ledger explicitly names this row
  as the item's target; a comment is documentation, not an abstraction
  the audit asked for.

**Register row untouched:** `RunsList.tsx:355` placeholder copy
("methodology, e.g. superpowers") is filter-input guidance, not a tone
mapping — recorded under REJECTED (P3-owned copy lane).

**Lines:** runRow.ts 125→135 (ternary line replaced by `includes` + the
roster export); +1 vitest leg (991→992, zero loss).

---

## REJECTED — scans that surfaced candidates NOT touched

| # | Candidate (file:line @33f369d) | Evidence scanned | Verdict & reason |
|---|---|---|---|
| R1 | `runtimes_registry.py:394-414` `_owner_of` / `_owner_of_workflow` / `_owner_of_profile` triplicate loops | 3× same shape, different slice attr | REJECTED — karpathy law one (single-purpose param helper for internal error strings only); zero read-face/behavior exposure, no drift incidents; a 4th slice would pay for the fold — note kept for M8+ |
| R2 | hand tables in `evidence_grammar.py` (`LEDGER_LINES`, `SDD_SCRIPTS`, `CLAIMS`, `WRITE_CHANNELS`) | "hand-maintained" at first glance | NOT DEBT — they are THE source; profiles/superpowers.py DERIVES its rows from them at import (§20 extraction edge, zero dual source pinned by test_v010_m2_port) |
| R3 | `argus/adapters/superpowers.py` compatibility shim (re-export shell) | appears to be dead duplication | REJECTED — §20 M-1/M-3 import-identity law: registry + adapter tests bind the crossed objects THROUGH the shim; deleting it is a contract knife, not a refactor |
| R4 | web methodology string literals in `RunDetail.tsx` / `RunsList.tsx:355` / `SuperpowersWorkflow.tsx` component name | several "superpowers" mentions left | REJECTED — copy/label lane owned by P3 (profile `view_hints`); M7's pool row is scoped to runRow.ts:73; roster-izing UI copy without the hints mechanism = half-abstraction |
| R5 | `trace.py` `Literal` fields for `Worker.status` / `Stage.kind` / `Stage.status` (:33, :51, :52) | sibling Literals next to pool 3 | REJECTED — those mirror FROZEN wire enums (openapi `enum: [done,failed,running,unknown]`, `stage.kind` enum): the contract IS closed there; widening would be a breaking wire edit, the opposite of pool 3's open-space fix |
| R6 | `steps.py` `_LEGACY_EVIDENCE_VIEW` module-table default | second grammar row home | REJECTED — §20 no-inheritance law pins it (pre-port call-site byte-equivalence + the trap-direction tests); deleting it changes the derive default contract |
| R7 | profiles/superpowers.py `_CHECK_ROWS` referencing check_grammars rows | profile carries global vocab? | NOT DEBT — it is the REGISTRATION BOOK mirror of the global table (migration §1(3)); the serving consumer still reads check_grammars directly; pool 4's global-not-profile law pinned both ways (test_recognition_stays_global_not_profile_scoped) |
| R8 | `web/src/api.ts` types / openapi `methodology: string` | open space already there | NO ACTION — consistency anchor used as pool 3 evidence, not debt |

## Cross-cutting checks

- **semantic-pipeline.md: ZERO touch** — no law text needed to change:
  §15's seam sentence and §20's gate-successor text describe the DERIVED
  state the constant now actually implements ("an id has an evidence face
  exactly while a REGISTERED profile with a grammar block claims it" — the
  constant IS that reading now). No §21, no APPEND (§§1–20 frozen, honored).
- **Sentinels/anchors:** the §2 marker-string sentinel is untouched (the
  string is byte-identical in profiles/superpowers.py and the bridge keeps
  object identity); APP_BASE-style redline pins were RE-HOMED with
  provenance, not silently widened (tests/test_v009_h1_tasks.py minus-roster
  + test_v0081_evidence purity-pin amendment).
- **opencc:** all Chinese added by this knife is traditional
  (the register auto-surfaces phrase / the test-execution-recognition-stays-global, not-in-profile ruling — REPORT.md §gates).

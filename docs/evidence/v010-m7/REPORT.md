# v0.0.10 M7 — evidence-gated debt refactor (KNIFE M7 report)

Baseline tip: `33f369d` (heads/v0.0.10, ledger "M6 settled; M7 auto-
follows"). Branch: `v0.0.10-m7`. No tag, no merge, no flag flip.

The abstraction journal — duplication evidence (file:line at the baseline,
all verified live), the named pattern per landed item, the rejected
alternatives (esp. why not inheritance), lines before→after, and the
REJECTED-not-touched ledger (R1-R8) — is **DEBT.md** in this directory.
This report carries the gates.

## 1. Items landed

| pool | what changed | pattern |
|---|---|---|
| 1 | `EVIDENCE_METHODOLOGIES` (evidence_grammar.py:115 hand frozenset) is now a **derived live view** (`profiles.grammar_profile_ids()` behind a PEP 562 module `__getattr__`); the §15 purity law was STRENGTHENED into an AST-proven transitive-stdlib pin. Superpowers gating UNTOUCHED (identity_scoped per §18/§20); the wire seam remains `steps.evidence_plane_open` (unchanged M2 code) | Registry Projection + Shared Predicate |
| 2 | `_ADAPTER_SKILL_STEPS` hand bridge RETIRED — `skill_steps()` derives from `PROFILES` (registration auto-surfaces the column); `_ADAPTER_MARKERS`/`_ADAPTER_WORKFLOWS` PROVEN to stay (§19 string-roster vs compiled-object identity pins M-3 + `is WORKFLOW`; normalizers red line) — documented minimal bridge, 2 rows | Registry-derived read face + documented exception |
| 3 | `trace.Run.methodology: Literal["superpowers","unrecognized"]` → `str` with the open-space provenance; boundary law = registration doors validate (§19), pure model stays judgment-free. **Zero wire impact — NO RE-PIN**: no openapi schema's `methodology` carries an enum (new pin scans EVERY schema) | open value space (ADR-0003 §1), validation at the boundary |
| 4 | test-execution recognition consolidated into the ONE global policy module `argus/check_grammars.py` (+`TEST_OBSERVED_PATTERN`, verbatim from steps.py:58); steps compiles the reference; CHECK_PATTERNS composition byte-identical; R15 zero-tool-names scan WIDENED to the hints construction block. NO runners added (M8's mandate) | Policy Table (language-axis GLOBAL; profiles reference-only — owner ruling 12/07 exit condition pinned both directions) |
| 5 | `web/src/runRow.ts:73` ternary → roster constant `SUCCESS_TONE_METHODOLOGIES` carrying the SAME law-pinned string (tokens.css sole-mapping table); register row untouched; view_hints lane left to P3 | Data-Driven Selection (1 row) |

## 2. Wire golden (v0.0.10-m2 manifest pattern)

Harness: `docs/evidence/v010-m2/golden_wire.py` (reused, corpus unchanged:
all sdd_home families through the live door + the fakeflow-tagged trap
run; full endpoint sweep, 44 responses, created_at/interpretation_id
scrubbed identically both sides).

* BEFORE  (tree @ `33f369d`, worktree /workspace/.m7-base): run1 = run2
  `GOLDEN-SHA256 1bfc11afc2e2d65e067d052e72642ce277ff639d3d4c2a5d2a96865c31f231d2`
* AFTER   (this branch, after commit): run1 = run2 = the SAME SHA
  (`golden/golden-after1.txt`, `golden-after2.txt`)
* **DELTA: EMPTY** — 0 of 44 responses differ (per-key diff recorded,
  `golden-diff.txt`). The corpus is superpowers + profile-less-fakeflow;
  per the knife's discipline the intentional-delta window (unrecognized +
  grammar faces) never opens because pool 1 changed NO emission — the
  gate predicate it derives from is the one §20 already ships.
  `GOLDEN.sha256` holds the committed digest.

## 3. Gates (all at this branch tip)

| gate | result |
|---|---|
| pytest full | baseline @33f369d 1120p+3s → **run2 = run3: 1133 passed, 3 skipped, counts identical, zero loss** (+13 new M7 pins in tests/test_v010_m7_debt.py; `pytest-run2.txt`, `pytest-run3.txt`). An earlier mid-knife run1 is superseded — 2 re-homed pins were landing the same hour (`pytest-baseline-33f369d.txt` = pre-edit proof) |
| baseline proof | pre-edit tree @33f369d: 1120 passed, 3 skipped (`pytest-base.txt`) |
| vitest | **992 passed** (baseline 991, +1 M7 roster leg, zero loss) |
| tsc | 0 errors |
| vite build | OK, 421.53 kB (base @33f369d builds 421.52 kB — +0.01 kB = the roster constant; ledger's 423.xx figures are stale tips from M3-M5 era) |
| e2e trio ×2 | `e2e_v0081` 30 legs, `e2e_v5` 23 legs, `e2e_v008_r5` 44 legs — verdicts + normalized run1/run2 byte-compare: see `trio/` and `gates-verdicts.txt` (known volatile lines: wall-clock/digest legs — normalized equal; raw note per leg) |
| wire golden | byte-equal x2 both sides (§2 above) |
| sentinels/anchors | §2 marker-string sentinel byte-identical (bridge keeps object identity — pin `test_surviving_artifact_bridges_keep_object_identity`); contract-text pins untouched; redline pins RE-HOMED with provenance (tests/test_v009_h1_tasks.py minus-roster M7 amendment; test_v0081 purity pin M7 exception scoped + transitively enforced); **no wire touched → no RE-PIN** |
| contracts | ZERO diff (semantic-pipeline.md, openapi.yaml, ADRs) — §§1-20 frozen honored, no §21 append needed (no law text had to change; pool 3's openness is ALREADY §1/ADR-0003 law, pool 1's derivation IS the §20 sentence) |
| red lines | `argus/events.py`, `collector/`, storage DDL, ingest, normalizers/, sse: zero diff (the existing `test_redline_files_zero_diff_vs_base` passes with the amended steps.py roster) |
| opencc | added CJK: 32 chars, all traditional (s2t per-char scan = NONE); evidence docs scanned too (gates-verdicts) |

## 4. Files touched

* `argus/evidence_grammar.py` (derived compat face),
  `argus/profiles/__init__.py` (`has_grammar` + `grammar_profile_ids`)
* `argus/backend/runtimes_registry.py` (skill_steps derived; bridges
  documented), `argus/steps.py` (reference-compiled hints pattern; Mapping
  guard), `argus/check_grammars.py` (GLOBAL test-recognition section),
  `argus/trace.py` (open methodology)
* `web/src/runRow.ts` (roster), `web/src/runRow.test.ts` (+1 leg)
* `tests/test_v010_m7_debt.py` (NEW — 13 pins), re-homed pins in
  `tests/test_v009_h1_tasks.py`, `tests/test_v0081_evidence.py`,
  `tests/test_v010_m2_port.py`, `tests/test_steps_pure.py` (provenance
  comments; no pin deleted)
* `docs/evidence/v010-m7/**` (this report, DEBT.md, golden + gate logs)

## 5. Register / follow-ups (honest, no silent closures)

* M8 (runner-vocabulary extension) inherits ONE home:
  `argus/check_grammars.py` — each new family = one row + one pin there
  (owner 12/07 blade split confirmed viable by construction).
* P-091 grammar_scoped lane: the derived `grammar_profile_ids()` is its
  read face when it lands — no hand list to update then.
* P3 (profile view_hints) OWNS the web label/tone roster lane; M7's
  `SUCCESS_TONE_METHODOLOGIES` is the minimal honest bridge, migrate when
  the hints wire exists.
* R1 (`_owner_of*` triplicate) parked for a 4th registry slice.

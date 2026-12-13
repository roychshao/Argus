# Argus v0.0.10 — knife M2 delivery report (superpowers → full Profile port)

**Branch:** `v0.0.10-m2` (worktree `.superpowers/wt-m2`), base 8b51f41
(M1-merged tip of `v0.0.10`).
**Scope law:** ROADMAP v0.0.10 §Scope ②③⑤; owner rulings
`docs/instructions/2026-12-06-v009-owner-decisions.txt` (12/07 MEP block);
`docs/architecture/methodology-migration.md` §1–§8; profile spec
`docs/architecture/methodology-evidence-profile.md` §2/§4/§5;
M1 review MINORS 1–5 (`../sdd-v010/m1-review.md`) — all carried, all closed.

## 1. What landed

| Mandatory item | Where | Status |
|---|---|---|
| (1) M1 pre-fixes | `runtimes_registry._withdraw_slice` (identity + co-owner guards on ALL THREE slices — M-C/M-D closed, warn = honest degradation); `profiles.freeze()` at BOTH doors (MappingProxyType views over the SAME dicts — no copy, no dual source); §19 deferral-scope + lint-scope wording via §20 (pure append — editing §19 itself would mint `-` lines against its own additive pin); §19 stray-§ heading: **fix-NEITHER chosen** (heading + sentinel stay mutually consistent — see §5) | DONE |
| (2) derivator parameterization | `steps.derive_sdd_evidence(…, *, methodology=None)` + `evidence_grammar` matcher family (`script_of_command/script_task_n/classify_append/matched_ledger_lines/matched_claims` take optional row args, DEFAULT = module tables = pre-port bytes exactly); profile path passes the run's methodology; rework's `FIX_ROUND_RE` read stays a module-table row (R15-extended law, justified §4) | DONE |
| (3) `argus/profiles/superpowers.py` | six blocks; grammar/identity/workflow/conformance/gating rows **derived by expression** from `evidence_grammar.py` tables, `check_grammars.py` rows and the descriptor tables (the latter MOVED verbatim, profile owns them now); provenance comments cite origin file:line per block; `identity.fingerprints` is the marker authority, `RuntimeSpec.fingerprints` bridges to the SAME compiled object (§20; owner ruling 12/07 last line) | DONE |
| (4) consumer switch | ONE adaptation point — `argus/steps.py::_evidence_view` (the only shipped read of `profiles.PROFILES` outside the registry doors — roster-pinned by test); `evidence_plane_open` gate face (identity_scoped preserved = behavior-preservation law); profile-less methodologies get NO view — never the legacy rows (M1-review risk item closed + mutation-proven guard) | DONE |
| (5) byte-golden | BEFORE (8b51f41) + AFTER (this tip), SAME corpus fixtures (sdd_home famA–famE through the real /ingest door + fakeflow trap stream), 44 responses over ALL wire endpoints: **GOLDEN-SHA256 `e4b868bc…084e9` EQUAL**, per-response manifest 44/44 equal, AFTER deterministic ×2 → `golden_wire.py` + `golden/manifest.json` + `GOLDEN.sha256` + `golden-diff.txt`. No shadow dual mechanism: the harness IS the comparison. Adapter retired to a THIN RE-EXPORT shim (§3) | DONE |
| (6) gates | fakeflow suites untouched-green (carrier assets zero diff); e2e trio ×2 below; full pytest ×2 below; §20 pure-append (0 `-` lines); openapi ZERO-touch (no RE-PIN — wire byte-identical, no new READ key) | DONE |

## 2. The trap (dual-direction regression pair, `tests/test_v010_m2_port.py`)

* `test_trap_direction_foreign_tag_claims_nothing` — fakeflow-tagged run
  whose bytes are verbatim superpowers contract landings: ZERO records,
  gate closed.
* `test_trap_direction_superpowers_claims_everything` — same bytes,
  tagged superpowers: the file-landed record ships.
* `test_trap_mutation_silent_global_fallback_is_dead` — deliberately
  breaking the resolver the FORBIDDEN way (profile-absent → legacy rows
  globally) makes the foreign leg non-empty: the pair has teeth, the
  green state is not a tautology.
* `test_wire_gone_without_profile` — unregister the profile at runtime →
  even the superpowers-tagged face goes empty (live table, no snapshot).

## 3. Adapter retirement state

`argus/adapters/superpowers.py`: 455 → ~190 lines. Data = a single
`from ..profiles.superpowers import (...)` re-export block; what REMAINS
is the deterministic run→run rewriter (`detect_superpowers`,
`classify`, `_reclassify_delegate`, `_REVIEW_RE`, `methodology_id`) —
identity-plane CODE per spec §3 (profiles carry no judgment), so the
module cannot vanish entirely. The re-export is load-bearing and NOT
removable this knife because import identity is pinned at:
`runtimes_registry.py:82` (the single crossing),
`test_backend_interpretation.py:339` +
`test_extensibility_fake_runtime.py:187` (FINGERPRINTS object pin),
and five adapter-path test imports (test_superpowers_adapter,
test_v0071_detection, test_v0071_relations, test_steps_pure,
test_v008_wire_language). Deleting those edges is migration §8.5's
rename knife — declared here per the "else justify" clause.

## 4. Declared deviations / residuals (honest list)

1. **§20 appended** (`contracts/semantic-pipeline.md`, pure addition,
   0 minus lines — contract law intact). Parent steer said M2 is
   zero-touch on contracts "unless §20 required": the port's read law,
   withdraw law, freeze law, deferral scope and the §19
   "stdlib only" extraction-edge clarification are exactly what §20
   must carry, so §20 exists. openapi stays byte-zero → **no RE-PIN**.
2. **v0.0.9 K1 redline roster amended**
   (`test_v009_h1_tasks.py::test_redline_files_zero_diff_vs_base`): the
   steps.py minus-line allowance grows from 1 (K1's signature) to 15
   (K1's + 14 enumerated M2 parameterization lines), exact-equality
   preserved; the events/storage/ingest/sse/normalizers/collector
   ZERO-diff assertion untouched and green. K1's own DECLARED AMENDMENT
   is the precedent (same-branch, same discipline).
3. **FIX_ROUND_RE** stays a module-table read in `rework.py:226` — the
   R15-extended row says the capture regex is "a row of THIS table's
   plane… re-declared nowhere"; its input (sdd records) already passed
   through the gated, methodology-parameterized derivator, so the
   no-inheritance law holds end-to-end. Re-stating it as a profile
   `lines` row would create a SECOND pattern source (the ledger
   fix-round row differs: `\d+/5` literal vs capture groups) — rejected
   under M-5.
4. **`EVIDENCE_METHODOLOGIES`** kept as a compat constant (its §15
   contract-text word and the openapi-adjacent pins stay green); no read
   path consults it.
5. **§19 heading `## 19. §Profile-Registration`**: fix-BOTH is
   mechanically impossible without minting a `-` line against the
   file's own pure-additive pin (`test_contracts_diff_vs_base_is_
   pure_additive`, an M1 zero-loss pin), so the review's "or neither"
   branch was taken; the sentinel and the heading stay mutually
   consistent and the M1 test passes unchanged.
6. **checks rows** in the profile are registration-book mirrors: the
   framework-neutral SERVICE table (`check_grammars`) stays the serving
   source for `derive_verifications` (migration §1③ explicitly allows
   the framework-neutral plane to stay in the global table); drift is impossible (derivation expressions).
7. **normalizers/** never touched: the built-in profile is merged at the
   registry module tail through the same 6th-slice door semantics
   (validate→ownership-record→freeze→store), so unregistering hermes
   withdraws it with the carrier (roundtrip-pinned in the M2 suite).

## 5. Gate numbers

* Full pytest: **1093 → 1129 collection** — see RUN section below
  (×2 runs; board delta = +26 new `test_v010_m2_port` legs + 2
  inverted M1 boundary sentinels, zero baseline loss).
* fakeflow: `test_extensibility_fake_methodology.py` +
  `test_extensibility_fake_runtime.py` — files ZERO diff, green in all
  full runs (carrier-assets proof claim holds: the only registry behavior they
  see added is slice withdraw hygiene + the tail wiring).
* e2e trio (uvicorn doors): `e2e_v008_r5` 44 legs, `e2e_v5` 23 legs,
  `e2e_v0081` 30 legs — run1/run2 byte-compare each → below.
* web: **zero diff** (`git diff -- web/` empty); vitest **971 passed**;
  `tsc --noEmit` 0; `npm run build` green (423.16 kB unchanged).
* goldens: 44/44 responses byte-equal vs pre-port tip
  (`e4b868bc2fc46ba7d3cc7d2b4f39b399f046bf5f84524932deed5086826084e9`).

## 6. Files touched

`argus/profiles/superpowers.py` (new), `argus/profiles/__init__.py`,
`argus/adapters/superpowers.py`, `argus/steps.py`,
`argus/evidence_grammar.py`, `argus/backend/query.py`,
`argus/backend/runtimes_registry.py`, `contracts/semantic-pipeline.md`
(append §20), `tests/test_v010_m2_port.py` (new),
`tests/test_v010_m1_profiles.py` (2 sentinels inverted by design),
`tests/test_v0071_detection.py` (owner-scan exemption — data ownership
moved to the profile), `tests/test_v009_h1_tasks.py` (declared roster
amendment), `docs/evidence/v010-m2/*`.

---

# AMENDMENT — owner law folded in mid-knife (Roy 12/07: "A Profile must not depend on a
# runtime — the same profile must not only run through hermes")

## A.1 Portability audit table (every block × every runtime-shaped surface)

| Profile field (block) | Value family | Runtime coupling? | Disposition |
|---|---|---|---|
| `identity.fingerprints[0].pattern` | `superpowers:[A-Za-z0-9]…` TEXT | NO — marker text in ANY raw bytes | law-pinned: foreign-shaped (claudecode) event yields the SAME identity hit (§A.3 test 3) |
| `identity.fingerprints[0].cite` | provenance prose | history only | cites are legal history, never matchers (§20) |
| `grammar.contract_paths[*].pattern` | file paths (`.superpowers/sdd/…`) | NO — path text | carried through write/args surfaces arm-blind (fullflow precedent) |
| `grammar.lines[*].pattern` | ledger line shapes | NO | text only |
| `grammar.scripts[*].invoke_pattern/task_arg` | COMMAND text (`bash scripts/task-done 2`) | NO — command bytes, never tool name | `task-brief`/`task-done` are skill artifacts, runtime-neutral |
| `grammar.claims[0].pattern` | assistant PROSE forms | NO | |
| `grammar.checks[*].pattern` | pytest/vitest/tsc… FRAMEWORK summaries | framework, not runtime | framework-neutral by R15(2) design; global table keeps service role (§4.6) |
| `workflow.phases/phase_order/skill_steps/evidence_classes` | skill→phase, step titles, abstract classes (`delegation`,`artifact`,`tool-call`) | NO — canonical event-class ROLES | per-runtime NAME→class mapping is the v0.0.6 read-path vocabulary law, module-side, not profile |
| `conformance.pins/counterexamples.test_id` | repo test ids | NO | existence-pinned at collection (§20 deferral scope) |
| `gating.observation_gate` | `identity_scoped` | NO | |

Token scan (`test_portability_audit_zero_runtime_tokens_in_matcher_fields`,
`skill_view|delegate_task|execute_code|write_file|terminal|args_excerpt|
tool_calls|worker_id|session_id|state.db|hermes`, word-anchored, matcher
fields only): **ZERO hits.** The only raw-grep occurrences in the file
were substring false positives inside PROVENANCE cites — "disPatch" in
the task-start cite, the "authorized skill_view CHANNEL" extraction
record in `conformance.provenance`, and the `VERIFIED@hermes` probe
stamp — none of them matchers. The runtime-coupled surfaces that DO
exist — `WRITE_CHANNELS` tool-name rows (write_file/patch/edit…) and
`_call_command`'s per-runtime arg keys — live exactly where the owner
law puts them: the grammar module / read path (v0.0.6 vocabulary-mapping
law), NOT the profile; pinned structurally by
`test_portability_runtime_coupling_lives_in_the_slice` (the grammar block
has no channels slot at all in the §19 roster, so no tool name can
enter it by construction).

**Verdict: the superpowers profile ships CLEAN — no runtime-bound row,
no BLOCKER.**

## A.2 Portability golden (dual-arm, new §20 enforcement artifact)

`tests/test_v010_m2_port.py::test_portability_dual_arm_identical_profile_
observations`: ONE logical superpowers corpus (marker-bearing call,
ledger `write` to a contract path, `bash scripts/task-brief 2` command,
assistant claim prose) landed through BOTH doors — live `/ingest`
(payload raw twins, foreign runtime id `xrun`) and the importer
(real-format state.db home, sqlite-row raw twins) — the
profile-served `sdd_evidence` multisets (task_n/status/line-kind/text/
strength/path × script/green; zero ids) are **IDENTICAL** and non-empty.
This extends the v0.0.7/v0.0.7.1 dual-arm multiset-equality pattern
(test_v0071_fullflow) to the evidence plane. The test PASSED first run
— the derivator was already arm-blind because every row it iterates keys
on canonical bytes.

## A.3 New conformance artifacts

1. static matcher-field audit (table above, machine-enforced);
2. dual-arm portability golden;
3. identity arm-agnostic proof (foreign runtime shape, same marker text
   → same fingerprint hit → methodology superpowers);
4. channels-slot-absence complement pin.

`contracts/semantic-pipeline.md` §20: RUNTIME-NEUTRALITY LAW appended
(pure addition, 0 minus lines) naming the enforcement artifacts.

## A.4 Gate numbers (final tip 864839b)

* pytest ×2: 1120 passed, 3 skipped (253.97s) / 1120 passed, 3 skipped (283.46s) — counts identical (identical counts; argus/** byte-zero
  between da80ee5..864839b — the amendment is tests+contract only — so
  the da80ee5 e2e/golden verdicts CARRY to this tip by that diff
  evidence).
* golden AFTER ×2 at final tip: e4b868bc…084e9 ×2, == committed == BEFORE (== committed `GOLDEN.sha256`
  == BEFORE tip 8b51f41 → the four-way byte-equality chain).
* e2e trio (run at da80ee5, shipped code identical at this tip):
  * `e2e_v008_r5` 44 legs ×2 — both ALL GREEN; run1/run2 byte-compare:
    single differing line = leg ④'s embedded PYTEST WALL-CLOCK TEXT
    (`in 373.32s` vs `in 174.44s`), counts equal (1116+3 both); with
    that wall-clock token normalized: **BYTE-EQUAL** (proof:
    `.superpowers-tmp/r5-norm{1,2}.txt` cmp, retained in the ledger).
  * `e2e_v5` 23 legs ×2 — both ALL GREEN; single differing line =
    leg [B]'s raw-plane digest hex (uuid7 event ids minted per run —
    the DOCUMENTED v0.0.9 delivery-report point-7 caveat; the
    historical green v0.0.9 settle runs differ on exactly the same
    line). Normalized: **BYTE-EQUAL**.
  * `e2e_v0081` 30 legs ×2 — both ALL GREEN, **raw BYTE-EQUAL** ×2.
* web: zero diff vs base; vitest 971; tsc 0; build green (unchanged).

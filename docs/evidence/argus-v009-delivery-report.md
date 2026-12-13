# Argus v0.0.9 Delivery Report (closing blade T4 — 2026-12-07)

Delivered item by item per the eleven points of §7 of the development
instruction `docs/instructions/2026-12-06-argus-v009-instruction.txt`.
**This report is not an approval document**: no flag flip, no tag, no merge;
the approval gate is with Roy (instruction §0/§7). Full-process SDD record =
`docs/superpowers/plans/2026-12-06-argus-v009-ledger.md`; design mapping =
`docs/superpowers/specs/2026-12-06-argus-v009-design.md`.

---

## 1. Version and commit information

- Branch: `v0.0.9`, cut from the v0.0.8.1 tip `686cc89` (tag `v0.0.8.1`,
  personally approved by Roy on 12/06; the v0.0.8 tag `a5998ac` is also in
  the lineage).
- Pre-blade tip = A-1 ruling enrolled `7d6df37` (previous stop = F1
  settlement blade `f1f0d2b`); `686cc89..HEAD` totals **64 commits**
  (56 non-merge + 8 merge). The T4 closing blade (this report + docs +
  trio) counts one more entry.
- **Inter-blade steering (recorded truthfully)**: during T4 the owner ruled
  on A-1 = option A; the walker fix and the original ruling text were
  enrolled by the controller into `7d6df37` — this blade accordingly folded
  in point 9/point 7 and all documentation wording (RED→RESOLVED), without
  touching the walker again.
- Version trio = **0.0.9** (`query.RELEASE_VERSION` + `app.py FastAPI
  version` + `tests/test_backend_api.py` pin, all three layers moved
  together).
- `CONTRACT_VERSION` stays at **0.0.3** (additive, no contract bump —
  ADR-0004); openapi `info.version` stays at 0.0.2; **`interpretation.PRODUCED_BY`
  deliberately stays at `@0.0.7.1`** — this version is read-time derivation
  (see point 6 ruling), scan logic has zero changes.
- APP_BASE drift-prevention hash re-pinned in the same blade
  `d1d73847ae30ff4f230a712ac01f62f6af9c1d7135f1943a9679106e5cd19590`
  (full app.py diff against the tag = version line + two comment lines).

## 2. Implementation scope (mapping to the instruction's five groups)

| Group | Blade | Commits |
|---|---|---|
| 0 Kickoff (instruction archiving + ROADMAP + design + ledger) | — | `7952129` |
| 1 v-next register ledger cleanup | **N1** | `a7aeef4` (M-B4), `27c31b1` (F-FIN-B1), `b9580f3` (F-FIN-B2), `4aaca15` (1.D re-review), `6b4d480` (deletion registration) → merge `43d5bc9` |
| 2 Task hierarchy backend | **H1** | `9d3ae07` → merge `dbd3183` |
| 2 Task hierarchy UI | **H2** | `8be7c85` → merge `aa5882a` |
| 3 Rework analysis | **K1** | `1ac4f3f` → merge `66be429` |
| 4 Workflow visualization | **W1** | `7680e1c`, `f0b6fbe`, `032b137`, `94a85af` → merge `88842ac` |
| 5 UI refinement | **U1** | `53a3e7c` + repair blade `4baea76` → merge `ddf565f` |
| Verification + dual-seat final review | **F1** | `f1f0d2b` |
| Design blade (ADR-0006/§18/profile contract, owner's six rulings landed) | **D1/D2** | `5c3c4a4`→`597fc81`, `53ae461`→`229a448` (code diff 0) |

The remaining commits are ledger progress lines (28 entries) and governance
registrations (P-091/092 scheduling and freeze, owner ruling archiving,
v0.0.8/0.0.8.1 approval records, MEP evaluation package — the latter being
an owner-assigned evaluation blade outside the v0.0.9 scope, noted
truthfully).

## 3. Changed files/modules and reasons

- **Backend derivation layer (new)**: `argus/tasks.py` (read-time task
  projection: identity/status/worker/FK containment edges/malformed
  declaration), `argus/rework.py` (three deterministic signals,
  attempt-sequence derivation).
- **Backend (touched)**: `argus/steps.py` (`derive_verifications` adds a
  keyword-only `attempt_trace`, default False = byte-equal to existing call
  sites), `argus/evidence_grammar.py` (`FIX_ROUND_RE` enters the grammar
  table = R15 downstream zero re-parse), `argus/backend/query.py` (RunDetail
  additive `tasks`/`rework` keys + release label).
- **Frontend**: `web/src/tasksModel.ts` + `reworkModel.ts` +
  `workflowView.ts` (pure model, three layers), `views/TaskHierarchy.tsx`,
  `views/ReworkSection.tsx`, `views/WorkflowLanes.tsx` (lanes + proximity
  fan), `RunDetail.tsx` (§5.2 reading order), `SuperpowersWorkflow.tsx`
  (M-B4 repair + rail), `StatusChip.tsx` (ghost class removal),
  `theme.css`, `api.ts` + corresponding `*.test.ts` (vitest 971).
- **Contracts**: `contracts/argus.openapi.yaml` (pure additive RE-PIN),
  `contracts/semantic-pipeline.md` (§16/§17 append-only).
- **Red-line files untouched** (against `refs/tags/v0.0.8.1`):
  `argus/events.py`, `collector/`, `storage.py`, `interpretation.py`,
  `ingest.py`, `sse.py`, `normalizers/`.
- **Tests/evidence**: `tests/test_v009_h1_tasks.py`,
  `tests/test_v009_k1_rework.py` (new), `test_contracts.py`/
  `test_storage_migration_v006.py` (RE-PIN chain),
  `web/src/views/WorkflowLanesGeometry.test.ts` (F1 adversarial geometry,
  6 tests), `docs/evidence/v009-{n1,w1,u1}/` (rendered evidence +
  facts.json), `docs/instructions/` (instruction and ruling archiving).

## 4. Data sources (task hierarchy/dependencies/rework/workflow)

All existing facts, zero new event kinds (survey file:line in design doc
§0):

- **Task identity**: `stage_marker(stage_kind=plan_task)` +
  `worker_spawned(goal_excerpt)` + superpowers descriptor task refs.
- **Containment edge (sole deterministic source)**: `worker_spawned` trace
  `worker_id` → normalizer session-FK walk `parent_worker_id`
  (`hermes.py:287-315`).
- **Rework three signals**: 1) ledger `Task N: fix round R/5` (v0.0.8.1
  `LEDGER_LINES` same table); 2) `order_notes` phase-rank demotion
  (`steps.py:189`, = dashboard hotspot same unit); 3) verification
  failed→re-run chain (R9 grading ready-made).
- **Workflow**: phases (WORKFLOW descriptor) + `_worker_groups` +
  `occurred_at` interval-overlap evidence.
- **Evidence grading**: the v0.0.8.1 three levels (mechanical/file-landed/
  claim-only) carried over as-is — self-report is still not evidence.

## 5. Unsupported cases (always "Not observed", truthful list)

1. **Task-level parent edge**: the Hermes `delegate_task` call parameters
   carry no parent_task_id (only goal text) — only **worker-level** FK can
   prove it.
2. **Dependency edges (all)**: the nine-kind vocabulary carries zero
   dependency, tool args have no `depends_on` corpus = no connection lines
   drawn, standing declaration. Minimal additive instrumentation proposal =
   add `depends_on[]` to task-bearing tool_call payload — **not done in
   this version** (instruction §0 prohibition: no data source to fill =
   fake fields).
3. **Rework cause**: never inferred (standing note verbatim "Observed
   repetition; cause not inferred."); **rework rate** has no denominator =
   not done.
4. **Parallel claims**: only where interval overlap is provable; runs
   without a clock = sequence-positioning declaration.
5. **Task-level cross-worker execution**: presented only where explicitly
   linked via FK.
6. Methodology attribution is **never** inferred from layout structure
   (instruction §4.1).

## 6. API/event contract changes

- **Event Protocol/collector/storage/interpretation: zero changes** (pure
  READ-plane self-proof, byte-zero movement against the tag).
- openapi = RunDetail **two additive optional keys** `tasks` (H1) +
  `rework` (K1) + new components (TaskNode/TaskEdge/ReworkInstance/
  ReworkAttempt family), required list byte-identical. RE-PIN chain:
  `041871c0…` (v0.0.8.1) → `f2d3aaac…` (H1) → **`bfea40b9…`** (K1, current
  board, pin value recomputed and matching); W1/U1/F1 zero backend diff =
  zero RE-PIN.
- `semantic-pipeline.md` §16/§17 pure append (§1–§15 anchor pins green).
- **PRODUCED_BY ruling (issue named in this version)**: `interpretation.py`
  + `storage.py` byte-zero movement against `refs/tags/v0.0.8.1`; the
  tasks/rework added in this version are **query-time pure views** (not
  entered into storage, not entered into the revision comparison tuple),
  exactly the same case as v0.0.8.1 `derive_sdd_evidence`; the only diff in
  `steps.py` is the `derive_verifications` kwarg (the scan path's sole
  steps entry `classify_recognition` untouched). Following the "**stamp
  follows scan logic, not the release label**" precedent
  (v0.0.6/0.0.7.1/0.0.8/0.0.8.1) — **keep `@0.0.7.1`, no bump**; full text
  enters the CHANGELOG v0.0.9 release-trio section + `query.py` provenance
  comment.

## 7. Backend/frontend tests, type checks, build results

| Gate | Result |
|---|---|
| pytest (full) | **1039 passed + 0 skipped** (this board's scratch is sufficient; skip-dispatch environment-difference note see A-3) |
| vitest | **971 passed/39 files** (chain: 812→869→948→962→965→971, only grows never shrinks, zero loss) |
| tsc --noEmit | 0 errors |
| vite build | green, 423.16 kB js (same size as baseline) |
| `.superpowers/sdd-v0081/e2e_v0081.py` | **30 legs ALL GREEN ×2, run1==run2 byte-identical** |
| `.superpowers/sdd-v008/e2e_v5.py` (F1 re-pin) | **23 legs ALL GREEN ×2**; the only difference between the two runs = one event-id hash line per run (the raw-plane leg's digest value is inherently random) — **byte-identical after masking that line** (digest caveat, recorded truthfully) |
| `.superpowers/sdd-v008/e2e_v008_r5.py` (after the A-1 ruling) | **44 legs ALL GREEN ×2** (structural-exemption version probe, `7d6df37`; this blade re-ran and kept the files) |
| sentinel group (REDLINE_SENTINELS + git-history-pinned 8 files) | green (no git copy: 8 skipped, 0 error — F1 MINOR-2 gatekeeping) |
| APP_BASE drift-prevention pin | after re-pin `d1d73847…`, `test_zero_core_diff_promise` green |
| §5.4 rendering matrix (`docs/evidence/v009-u1/u1_shots.py`) | 65 legs, 0 RED |

## 8. Responsive/keyboard verification and screenshot paths

- Five viewports 1440/1024/768/390/360: horizontal overflow 0, label
  overlap 0, chip clipping 0; touch floor ≥40px (rail exception band per
  the v0.0.8 N1 registration); drawer/Tree|List keyboard open/close +
  visible focus; dense plane 5/5 real-mouse drawer opening, narrow screens
  go through the nested list fallback.
- Screenshots (real rendered): `docs/evidence/v009-n1/` (M-B4/wt-seg/
  zone-6, with facts.json), `docs/evidence/v009-w1/` (before/after +
  five widths), `docs/evidence/v009-u1/` (§5.4 seven-plane matrix +
  PROVENANCE.txt + facts_u1.json), v0.0.8 baseline before comparison =
  `.superpowers/sdd-v008/shots/v-before/`.

## 9. Known defects and deferred work

- **A-1 = closed (owner 12/07 ruling A, folded in during the T4 inter-blade;
  not introduced by this version)**: the r5 walker was once 41/44 — 3 red =
  the 2/7 chrome probes hitting 5 demo-corpus `goal_excerpt` task titles
  (button-scope CJK = 48, full-DOM CJK = 48/paren = 9, bracket-hits = 4) =
  **source-data rendering, not UI copy degradation**. Original ruling
  (last section of `docs/instructions/2026-12-06-v009-owner-decisions.txt`,
  `7d6df37`) = option A: add a **structural exemption** to the probes, the
  scope being exactly the task data carriers (`task-node`/`task-edges`; 7
  DATA widened the same way), chrome/copy plane still scanned — a lineage
  extension of ruling 3A (run title = corpus data). Current
  **e2e_v008_r5 44/44 ALL GREEN ×2** (this blade re-ran and kept the
  files).
- **P-093** (register still open): dual **task-kind** parent conflict
  fixture coverage gap (code correct, `>=1` mutation green).
- **P-094** (register still open): merge commit `Co-authored-by` trailer
  policy pending one owner ruling (7 merges missing, history not rewritten).
- **Owner-optional items (not touched)**: class-guard-surfaced ds-section/
  ds-tooltip documented-negative; "1 rework instance attach(s)…" grammar
  (both-or-neither law).
- **Frozen (out of scope)**: P-091/P-092 pending the MEP architecture
  evaluation ruling (`docs/evidence/argus-mep-architecture-evaluation.pdf`);
  D2 carry C-1 (§18 PROPOSED marker promotion)/C-2 (OpenSpec reference-line
  re-pin) belong to future documentation blades.
- **Instrumentation gap registration**: `depends_on[]` (see point 5) —
  suggestion, not commitment.

## 10. Docker/GX10 verification status

**NOT RUN** (instruction §6 explicitly places it outside this version's
scope; local tests may not substitute). `docker/CHECKLIST.md` v0.0.9
section **0/6**; v0.0.8.1 (0/5), v0.0.8 (0/8) and earlier sections' open
items remain booked truthfully.

## 11. Updated ROADMAP/CHANGELOG cross-reference

- `docs/ROADMAP.md`: the v0.0.9 section status line turned to "**implementation
  complete, pending approval**" + progress line (board numbers/red lines/
  A-1 settlement/open items); the v-next formal register keeps P-093/P-094
  open; the current-status line CHECKLIST nine sections NOT RUN.
- `CHANGELOG.md`: new `## v0.0.9` section added (law/red lines and
  contracts/blade groups and review settlement/review wording
  corrections/release trio/board).
- Approval package: `docs/evidence/argus-v009-approval-package.{html,pdf}`
  (before/after rendered comparison; build pin at this blade's tip).

---

*End. This blade flips no flag, cuts no tag, merges nothing — awaiting Roy.*
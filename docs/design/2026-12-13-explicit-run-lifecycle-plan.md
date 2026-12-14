# Explicit Run Lifecycle + Worker Inner Profiles — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use subagent-driven-development (recommended) or executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A run exists only when the main session declares it via `argus import-profile` (which binds the run to that profile); a subagent's import binds that worker to an inner profile (never mints a run); the workflow DAG shows a quiet bridge chip on subagent-executed phases, expanding **at the node** into the worker's inner workflow (or a plain summary) — no STAGES cross-referencing.

**Architecture:** The collector tracks a per-session **current run**: the main session's import mints a UUIDv7 run_id (vendored minter) and emits `run_started`+`profile_bound`; a subagent session rides the run its parent was in **at spawn time** (pin recorded in `subagent_start`). Undeclared events drop at the mapper door. `profile_bound` carries worker identity through the existing `trace.worker_id` envelope field; ingest routes worker-carrying binds to a new `worker_profile_bind` table (first-wins) and run-level binds to `run_profile_bind` (unchanged). The read plane exposes each worker's inner-profile face; the frontend projector derives the per-phase worker list (query-time, nothing stored) and renders the at-node expansion — inner diagram through the same projector, plain summary when no inner profile is bound.

**Tech Stack:** Python 3.13 (FastAPI backend, stdlib-only event contract), SQLite store, a Hermes-plugin collector (standalone, stdlib-only), React/TypeScript frontend.

**Spec:** `docs/design/2026-12-13-explicit-run-lifecycle-design.md` — **approved by Roy 12/13**.

## Global Constraints

- Backend API version string stays `0.0.10.3` — do NOT bump it.
- `contracts/argus.openapi.yaml` is the single source of truth; `argus/events.py` mirrors it; the mirror tests enforce it. Re-pin honestly, never bypass.
- `tests/test_backend_storage.py::test_store_module_has_no_update_or_delete` forbids `"UPDATE "` and `"DELETE FROM"` in `argus/backend/storage.py` — every binding write is `INSERT OR IGNORE` only.
- SKILL.md is pinned by `tests/test_v00103_k6_schema.py` c1–c4 (VALUE-DOMAIN block byte-exact; keyword lists; `key absent`/`empty string`/`null`/`empty list`). Add content only; never delete a pinned string.
- Iron law: absence means the source never said. Never fabricate a run, a binding, or an inner diagram. An undeclared session records nothing; a worker without an inner profile gets a summary, never a fake workflow.
- Run law: main-session import = new run; a worker NEVER mints a run; workers ride their spawn-time pin.
- Repo law (Roy 12/13): the repo is methodology-agnostic — process docs live in `docs/design/`; no superpowers-branded paths in the repo.
- Commit convention: author `Roy <roych.shao@gmail.com>`, trailer `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`.
- Verification law: every task verifies on committed-state (`uv run pytest` green; frontend tasks also `tsc --noEmit` + `vitest run`) before the next.
- No Simplified Chinese in new text.

## Review Focus

- **No auto runs:** a session that never imports produces NO run and NO stored events (pre-import events drop at the door) — `/api/v1/runs` shows nothing for it. Behavior change vs today's hidden session run; pin it.
- **worker_id semantics change:** root-session events carry NO `trace.worker_id` (they are the root face); only true subagent events carry `worker_id` (= the subagent session id). `_worker_groups` (query.py L112) must still classify main=lead group, subagent=worker groups. The old `elif` (worker_id=session_id on every non-run event) was built for session-as-run and MUST NOT survive — it would misclassify every main-session event under a minted run_id.
- **Worker binding law:** a subagent import never mints a run; first-wins per worker; the event is recorded even when the binding will not change.
- **Spawn-time pin:** a main-session re-import while a worker is active does NOT drag the worker into the new run; the worker keeps its pin.
- **Chip/expansion honesty:** the chip appears only on phases with ≥1 subagent event; the expansion shows an inner diagram ONLY when the worker has a bound inner profile; otherwise a plain summary (status + event count) — never a fabricated diagram.
- **Demo path intact:** the demo corpus ingests run-level `profile_bound` (no worker field) → run binding → dashboard not dark.
- **Golden digest moves** (worker faces change the read-plane wire) — the re-pin records the drift line; Roy's design approval (12/13) is the authorization, same law as the v0.0.12 full-mask re-pin.

---

### Task 1: Collector — run declaration (main session) + worker_id semantics

**Files:**
- Modify: `collector/hermes/mapper.py` (state in `__init__` L129; `run_id_for` L135; `derive_run_id` L110 retires; `_on_session_start` L151; `_on_session_end` L160; `_pre_tool_call` L188; `_event` L289)
- Test: `tests/test_collector_rebuild.py`

**Interfaces:**
- Produces: `Collector._current_run: dict[str, str]` (main session → minted run_id); `run_id_for(session)` resolves the CURRENT run (None when undeclared); `_event` drops events with no current run; root events carry no `worker_id`.

- [ ] **Step 1: Write the failing tests** — (a) a root session's `pre_tool_call` args `argus import-profile /x/p.toml` (valid TOML, `meta.id="prof-1"`) → emits `run_started` (title/model from the session-start cache) + `profile_bound{profile_id:"prof-1"}` under a NEW minted run_id; (b) events before any import → dropped (no stored event, no run); (c) `on_session_start` emits nothing; (d) `on_session_end` with a current run → `run_status` (honest, never default done); without a current run → nothing; (e) root-session events carry NO `trace.worker_id`.
- [ ] **Step 2: Run tests to verify they fail.**
- [ ] **Step 3: Implement** — add `self._current_run` and a per-session start-info cache (title/model) in `__init__`; `_on_session_start` caches and returns `[]`; retire `derive_run_id` (keep `is_child`); `run_id_for` returns `self._current_run.get(sid)` (child pins land in Task 2); in `_pre_tool_call`, when `_profile_bound_from_args` matches AND the session is NOT a child: mint `run_id = new_event_id()` (u7.py), set `_current_run[sid]`, emit `run_started` (cached title/model) + `profile_bound`; `_event`: when the resolved run_id is None → return the drop sentinel the hooks filter; DELETE the `elif kind not in ("run_started","run_status")` auto-worker branch and replace it with a child-only branch (`elif self.is_child(session_id): trace["worker_id"] = session_id` — child events self-identify; root events stay worker-less).
- [ ] **Step 4: Run tests to verify they pass**; re-pin any existing test that asserted the old session-derived run_id / auto worker_id HONESTLY (semantics change, note it in the commit).
- [ ] **Step 5: Commit.**

---

### Task 2: Collector — worker inner binding + spawn-time pin

**Files:**
- Modify: `collector/hermes/mapper.py` (`__init__` state; `subagent_start` L247; `_pre_tool_call` L188)
- Test: `tests/test_collector_rebuild.py`

**Interfaces:**
- Produces: `Collector._spawn_pin: dict[str, str]` (child session → parent's current run at spawn); a child-session import emits `profile_bound` with `trace.worker_id = child sid` under the spawn pin — never mints; an unpinable worker drops its events.

- [ ] **Step 1: Write the failing tests** — (a) `subagent_start(parent=P, child=C)` while P has a current run R → `_spawn_pin[C]=R`, `worker_spawned` under R with worker_id=C; (b) a `pre_tool_call` import in session C (pinned to R) → `profile_bound` with worker_id=C under R, and NO run minted; (c) import in C when C has no pin (P had no current run at spawn) → dropped; (d) main re-import (new run R2) while C is active → C's subsequent events still ride R (pin unchanged); (e) sub-subagent: `subagent_start(parent=C, child=G)` → G pins to C's pin (recursion); (f) second import by C → event recorded, binding first-wins (storage law, Task 3 — here just assert the event exists).
- [ ] **Step 2: Run tests to verify they fail.**
- [ ] **Step 3: Implement** — add `self._spawn_pin`; in `_subagent_start`, BEFORE emitting: `pin = self.run_id_for(str(parent))`; if pin: `self._spawn_pin[str(child)] = pin`; emit via the normal `_event` path (child self-identifies worker_id via Task 1's child-only branch; run resolves through the pin). `run_id_for` for a child session returns `self._spawn_pin.get(sid)`. `_pre_tool_call`: when the import matches AND `is_child(sid)`: emit `profile_bound` (no mint, ever); `_event`'s drop rule (no current run) covers the unpinable case.
- [ ] **Step 4: Run tests to verify they pass.**
- [ ] **Step 5: Commit.**

---

### Task 3: Storage — `worker_profile_bind` table + faces

**Files:**
- Modify: `argus/backend/storage.py` (`_DDL` L185 area — add the table; methods near `record_profile_binding` L505)
- Test: `tests/test_backend_storage.py`

**Interfaces:**
- Produces: `Store.record_worker_binding(worker_id: str, profile_id: str) -> None` (first-wins `INSERT OR IGNORE`); `Store.inner_profile_for(worker_id: str) -> str | None`.

- [ ] **Step 1: Write the failing tests** — (a) record then read back; (b) a second, DIFFERENT binding for the same worker keeps the FIRST; (c) the no-UPDATE/no-DELETE red-line pin still passes.
- [ ] **Step 2: Run tests to verify they fail.**
- [ ] **Step 3: Implement** — append to `_DDL`: `CREATE TABLE IF NOT EXISTS worker_profile_bind (worker_id TEXT PRIMARY KEY, profile_id TEXT NOT NULL)`; `record_worker_binding` = `INSERT OR IGNORE INTO worker_profile_bind (worker_id, profile_id) VALUES (?, ?)`; `inner_profile_for` = `SELECT profile_id FROM worker_profile_bind WHERE worker_id = ?`.
- [ ] **Step 4: Run tests to verify they pass** (including the red-line pin).
- [ ] **Step 5: Commit.**

---

### Task 4: Ingest — route `profile_bound` by worker presence

**Files:**
- Modify: `argus/backend/ingest.py` (the accepted-branch binding write, L208–211)
- Test: `tests/test_backend_ingest.py`

**Interfaces:**
- Consumes: Task 3 faces. Produces: `profile_bound` WITH `trace.worker_id` → worker binding; WITHOUT → run binding (demo path unchanged); missing `profile_id` → nothing (existing presence guard holds).

- [ ] **Step 1: Write the failing tests** — (a) a `profile_bound` event with `trace.worker_id="w1"` + payload.profile_id → `inner_profile_for("w1")` returns it, and NO run binding written; (b) a `profile_bound` without worker_id → run binding (existing behavior); (c) missing profile_id → neither face written.
- [ ] **Step 2: Run tests to verify they fail.**
- [ ] **Step 3: Implement** — inside the accepted branch: `wid = ev["trace"].get("worker_id")`; `if wid is not None: store.record_worker_binding(wid, pid) else: store.record_profile_binding(ev["trace"]["run_id"], pid)` (keep the pid presence guard).
- [ ] **Step 4: Run tests to verify they pass.**
- [ ] **Step 5: Commit.**

---

### Task 5: Read plane — workers carry their inner profile face

**Files:**
- Modify: `argus/backend/query.py` (the worker-entry build in `run_detail`, L198–216; resolve inner profiles via the existing `_declared_profiles()` helper)
- Modify: `contracts/argus.openapi.yaml` (worker projection — optional `profile_id` + `inner_meta`, additive)
- Test: `tests/test_backend_query.py` (+ contract mirror pins)

**Interfaces:**
- Consumes: Task 3 `inner_profile_for`. Produces: each stage/worker entry gains `profile_id` (bound inner profile id or absent) and `inner_meta` (the inner profile's declared structure — same shape as the run-level profile face, so the frontend projector can render it unchanged). Phase↔worker mapping is NOT stored and NOT derived backend-side — the frontend projector derives it from events (query-time law).

- [ ] **Step 1: Write the failing tests** — (a) a worker bound to an inner profile → its stage entry carries `profile_id` + `inner_meta` (phases/edges present); (b) an unbound worker → both fields absent (None==NOT-DECLARED law), no crash; (c) the run-level face is untouched (first-wins binding still renders).
- [ ] **Step 2: Run tests to verify they fail.**
- [ ] **Step 3: Implement** — in the worker-entry build: `pid = store.inner_profile_for(wid)`; if pid, resolve the profile from `_declared_profiles()` and attach `profile_id` + `inner_meta` (the declared structure); else leave absent. Add the two optional fields to the worker schema in openapi (additive; `contract_version` unchanged).
- [ ] **Step 4: Run tests to verify they pass**; re-pin contract mirror tests honestly (additive).
- [ ] **Step 5: Commit.**

---

### Task 6: UI — bridge chip + at-node expansion

**Files:**
- Modify: `web/src/uiProjector.ts` (`UiPlanNode` += `workers: string[]`, derived at projection time from events' `trace.worker_id` landing on that phase)
- Modify: `web/src/views/WorkflowDag.tsx` (chip render; node click)
- Modify: `web/src/views/RunDetail.tsx` (expansion panel under the workflow section, L245–260 area)
- Modify: `web/src/theme.css` (quiet chip style — neutral, small, no loud border)
- Test: `web/src/views/RunDetail.test.ts`, `web/src/views/WorkflowPlan.test.ts` (+ a DAG chip test)

**Interfaces:**
- Consumes: Task 5 faces (`profile_id`/`inner_meta` per worker) + events already in run_detail. Produces: chip "w" ("w×N" when N>1) on phases with ≥1 subagent event; clicking a chip node expands a panel: who executed this phase (main / worker list + status) → per worker WITH an inner profile: the inner workflow diagram (the SAME uiProjector, fed the worker's events + `inner_meta`); per worker WITHOUT: plain summary (status + event count). STAGES unchanged. Nodes without subagents: no chip, no expansion.

- [ ] **Step 1: Write the failing tests** — (a) a phase with a subagent event → chip present; without → absent; (b) expansion of a chip node with an inner-profile worker → renders the inner diagram (node count == inner phases); (c) expansion with a worker lacking an inner profile → summary text, NO diagram element; (d) main-only phase → clicking opens nothing.
- [ ] **Step 2: Run tests to verify they fail** (`npx vitest run` on the web tests).
- [ ] **Step 3: Implement** — projector: accumulate worker ids per phase node; DAG: render the chip + wire the click; RunDetail: the expansion panel (content per the interfaces); theme.css: the quiet chip.
- [ ] **Step 4: Run tests to verify they pass** — vitest green + `npx tsc --noEmit` clean.
- [ ] **Step 5: Commit.**

---

### Task 7: SKILL.md — the client contract

**Files:**
- Modify: `skills/argus-profile-forge/SKILL.md` (the import/reuse guidance, L21/L33/L40–43 area)
- Test: `tests/test_v00103_k6_schema.py` (pin baseline first)

**Interfaces:**
- Produces: the contract says — main agent: at each task start, `argus import-profile <file>` DECLARES A NEW RUN (the run's door); reuse = re-import = new run. Workers: import an inner profile ONLY when the client wants that worker's workflow recorded and visualized; a worker never mints a run. Additive only — c1–c4 pins intact.

- [ ] **Step 1: Baseline** — `uv run pytest tests/test_v00103_k6_schema.py -v` → green before the edit.
- [ ] **Step 2: Edit SKILL.md** — add the run-declaration law (main) and the worker law (inner profile = optional, never mints); keep every pinned keyword.
- [ ] **Step 3: Run the pin tests** → PASS (c1–c4 unchanged).
- [ ] **Step 4: Commit.**

---

### Task 8: Golden re-pin + full verification

**Files:**
- Modify: `docs/evidence/v0104-profilespec/golden-run/GOLDEN.sha256` (new digest)
- Modify: an evidence note / commit message recording the drift
- Test: `tests/test_v00103_k4_wire_additive.py::test_dark_proof_golden_digest_byte_equal`, `tests/test_v00103_k6_schema.py::test_dark_proof_empty_profiles_dir_golden_digest_unchanged`

- [ ] **Step 1: Run the golden harness** on the current tree → capture the new digest (the worker faces move the read-plane wire).
- [ ] **Step 2: Update the pin** in `GOLDEN.sha256`.
- [ ] **Step 3: Run the dark-proof tests** → PASS.
- [ ] **Step 4: Record the drift line** — commit message: "read-plane wire moves under worker inner faces (profile_id/inner_meta); golden digest re-pinned honestly; authorized by Roy 12/13 (explicit-run-lifecycle design approval), precedent: v0.0.12 full-mask re-pin."
- [ ] **Step 5: Full-suite verification** — `uv run pytest -q` all green; web `tsc --noEmit` + `vitest run` green; Simplified-Chinese scan of new text CLEAN; `contract_version` unchanged.
- [ ] **Step 6: Commit.**

---

### Task 9: Storage hygiene — drop the dead faces

**Files:**
- Modify: `argus/backend/storage.py` — remove the dormant `activity_index` writer (~L628–656) and its DDL (L168) + the `import_manifest` DDL/index (L176/L182) + the `interpretation` INSERT writer (~L577) and DDL; the R-J hooks (activity_index assignment + interpretation scan_run) were CUT with the registry/interpretation modules, and the historical importer is CUT (12/12 full-cut) — these faces have NO live caller and sit at 0 rows.
- Test: `tests/test_backend_storage.py` (audit first: no test pins the dropped methods; the no-UPDATE/no-DELETE red-line pin stays green)

**Interfaces:**
- Produces: the store no longer carries `activity_index` / `interpretation` / `import_manifest` — schema honesty. New DBs won't create them; existing empty tables are harmless (optionally `DROP ... IF EXISTS` in a migration since they hold zero facts).

- [ ] **Step 1: Audit** — grep tests + code for every reference to the three faces; confirm zero live callers (R-J cut, importer cut). If anything still writes, STOP and re-scope.
- [ ] **Step 2: Drop** the dormant write methods + their DDL + the manifest index. No fact-stream table (raw/canonical) is touched.
- [ ] **Step 3: Run the storage tests** — the no-UPDATE/no-DELETE pin intact, no regressions.
- [ ] **Step 4: Commit.**

**NOT in this task (law):** no prune of legacy pre-v0.0.12 hidden unbound runs — full-mask already hides them, and deleting recorded facts violates the append-only / no-DELETE red line (iron law). Storage volume is addressed by Task 1 (undeclared sessions store nothing), not by deletion.

---

## Self-Review notes

- **Spec coverage:** design §1 (run declaration) → Task 1; §2 (worker binding + spawn pin) → Task 2; §3 (data faces) → Task 3; §4 (ingest routing) → Task 4; §4 read plane → Task 5; §5 (UI bridge + expansion) → Task 6; §6 (SKILL.md) → Task 7; verification plan → Task 8. **Task 9 (storage hygiene) is Roy's post-approval addition, not design-derived** — the volume law it rests on: Task 1 already stops undeclared-session storage; Task 9 only removes dead schema, never recorded facts. Edge rulings (drop-before-declare, unpinable worker, active-worker-vs-new-run, recursion, honest session-end, demo intact) are pinned in Tasks 1–4 tests and the Review Focus.
- **Type consistency:** `record_worker_binding`/`inner_profile_for` (Task 3) consumed identically by Tasks 4–5; the worker identity is the envelope's `trace.worker_id` (existing field) — no new payload key; `inner_meta` has the same shape as the run-level profile face (the projector reuses it unchanged).
- **Proportion:** task/signature-level; bodies only where signature + tests do not determine them (the ingest routing lines, the mapper state).
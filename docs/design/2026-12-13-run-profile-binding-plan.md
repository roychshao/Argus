# Run-Carries-A-Profile Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A run is presented as a development run only when it is bound to a Profile; unbound runs are hidden from the run list, and each run-detail shows its own bound Profile.

**Architecture:** A new append-only event kind `profile_bound` carries the binding (profile id) through the one ingest door; the backend materializes it into a `run_profile_bind` table (first-wins); the read plane filters the run list to bound runs and resolves run-detail's Profile per-run instead of globally. The client-side collector detects an `argus import-profile` tool call and emits the bind event.

**Tech Stack:** Python 3.13 (FastAPI backend, stdlib-only event contract), SQLite store, a Hermes-plugin collector, React/TypeScript frontend (read-only consumers of the new `profile_id` field).

**Spec:** `docs/design/2026-12-13-run-profile-binding-design.md`

## Global Constraints

- Backend API version string stays `0.00.10.3` — do NOT bump it (a bump shifts the golden digest).
- `contracts/argus.openapi.yaml` is the single source of truth; `argus/events.py` mirrors it; `tests/test_events.py` + `tests/test_contracts.py` enforce the mirror. Re-pin honestly, never bypass.
- `tests/test_backend_storage.py::test_store_module_has_no_update_or_delete` forbids `"UPDATE "` and `"DELETE FROM"` in `argus/backend/storage.py` — the bind write must be `INSERT OR IGNORE` only.
- SKILL.md is pinned by `tests/test_v00103_k6_schema.py` c1–c4 (VALUE-DOMAIN block byte-exact; keywords `Name`/`Purpose`/`Phase split`/`what you will see when`, `auto-triggers`/`development`/`Argus`/`import`, `key absent`/`empty string`/`null`/`empty list` must all remain). Add content only; never delete a pinned string.
- Iron law: absence means the source never said. Never fabricate a binding. An unbound run stays unbound (hidden), never given a fake Profile.
- Binding law: FIRST-WINS. A run binds at most one Profile; a second, different `profile_bound` for the same run is recorded but not applied.
- Commit convention: author `Roy <roych.shao@gmail.com>`, trailer `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`.
- Verification law: every task verifies on committed-state (`uv run pytest` green) before the next.

## Review Focus

- A run that never imported a profile must NOT appear in `/api/v1/runs` (full-mask) — but its events stay in storage and a direct `#/run/<id>` must render a sane empty state, not crash.
- A run bound twice (same profile, re-import) stays bound once (idempotent); a run bound to a *different* second profile keeps the FIRST (first-wins, no UPDATE).
- The collector must not emit a bind event when the matched command's file is missing/unreadable/invalid (skip → run stays hidden; never fabricate).
- The golden digest moves under full-mask — the re-pin must record the drift line, not silently pass.
- The demo corpus must stay visible (its runs bound) so the dashboard is not shipped dark.

---

### Task 1: Contract — add the `profile_bound` event kind

**Files:**
- Modify: `contracts/argus.openapi.yaml` (EventKind enum ~L370, add `ProfileBoundPayload` component near the other `*Payload` schemas, add `profile_bound: ProfileBoundPayload` to root `x-argus-payload-by-kind` ~L17)
- Modify: `argus/events.py` (`KINDS` L36, `PAYLOAD_BY_KIND` L60, `_PAYLOAD_FIELDS` L76)
- Test: `tests/test_events.py` (mirror test — re-pin the enum/payload-map counts)

**Interfaces:**
- Produces: `KINDS` now includes `"profile_bound"` (10 values); `PAYLOAD_BY_KIND["profile_bound"] == "ProfileBoundPayload"`; `_PAYLOAD_FIELDS["profile_bound"] == frozenset({"profile_id"})`.

- [ ] **Step 1: Write the failing test** — in `tests/test_events.py`, assert the new kind mirrors: `assert "profile_bound" in KINDS`, `assert PAYLOAD_BY_KIND["profile_bound"] == "ProfileBoundPayload"`, and the OpenAPI `EventKind.enum` length is 10 with `profile_bound` present, and `x-argus-payload-by-kind` maps it.
- [ ] **Step 2: Run test to verify it fails** — `uv run pytest tests/test_events.py -v` → FAIL (kind absent).
- [ ] **Step 3: Add the kind to both sides** — events.py: append `"profile_bound"` to `KINDS`; add `"profile_bound": "ProfileBoundPayload"` to `PAYLOAD_BY_KIND`; add `"profile_bound": frozenset({"profile_id"})` to `_PAYLOAD_FIELDS`. openapi: add `- profile_bound` to `EventKind.enum`, add a `ProfileBoundPayload` schema (`profile_id: string`, required), add `profile_bound: ProfileBoundPayload` to `x-argus-payload-by-kind`.
- [ ] **Step 4: Run test to verify it passes** — `uv run pytest tests/test_events.py -v` → PASS.
- [ ] **Step 5: Re-pin test_contracts.py honestly** — update the `len(EventKind.enum)` / payload-map pins to 10/`profile_bound`; add a comment line recording the additive change. Run `uv run pytest tests/test_contracts.py -v` → PASS.
- [ ] **Step 6: Commit** — `git add contracts/argus.openapi.yaml argus/events.py tests/test_events.py tests/test_contracts.py && git commit` (author Roy + trailer).

---

### Task 2: Storage — the `run_profile_bind` table + read/write faces

**Files:**
- Modify: `argus/backend/storage.py` (`_DDL` L128 — add the table; add three methods near `run_ids` L480)
- Test: `tests/test_backend_storage.py`

**Interfaces:**
- Produces: `Store.record_profile_binding(run_id: str, profile_id: str) -> None` (first-wins `INSERT OR IGNORE`); `Store.bound_run_ids() -> list[str]` (run_ids that have a binding, same MIN(occurred_at)/run_id ordering as `run_ids()`); `Store.profile_bound_for(run_id: str) -> str | None` (the bound profile id or None).
- Consumes: nothing (foundation task).

- [ ] **Step 1: Write the failing tests** — three tests: (a) `record_profile_binding` then `profile_bound_for` returns the id; (b) recording the same run twice with DIFFERENT profiles keeps the FIRST (`profile_bound_for` returns the first id) and the storage source still has no `UPDATE `/`DELETE FROM`; (c) `bound_run_ids()` returns only bound runs in the same order as `run_ids()`.
- [ ] **Step 2: Run tests to verify they fail** — `uv run pytest tests/test_backend_storage.py -v` → FAIL (method/table absent).
- [ ] **Step 3: Add the DDL + methods** — append to `_DDL`: `CREATE TABLE IF NOT EXISTS run_profile_bind (run_id TEXT PRIMARY KEY, profile_id TEXT NOT NULL)`. Add `record_profile_binding` (`INSERT OR IGNORE INTO run_profile_bind (run_id, profile_id) VALUES (?, ?)`), `bound_run_ids` (join canonical with run_profile_bind, `GROUP BY run_id ORDER BY MIN(occurred_at) ASC, run_id ASC`), `profile_bound_for` (`SELECT profile_id FROM run_profile_bind WHERE run_id = ?`).
- [ ] **Step 4: Run tests to verify they pass** — `uv run pytest tests/test_backend_storage.py -v` → PASS.
- [ ] **Step 5: Confirm the red-line pin still holds** — `uv run pytest tests/test_backend_storage.py::test_store_module_has_no_update_or_delete -v` → PASS (no UPDATE/DELETE introduced).
- [ ] **Step 6: Commit.**

---

### Task 3: Ingest — record the binding when a `profile_bound` event lands

**Files:**
- Modify: `argus/backend/ingest.py` (the post-write hook slot at L196, inside the `if disposition == "accepted":` branch)
- Test: `tests/test_backend_ingest.py` (or the existing ingest test file)

**Interfaces:**
- Consumes: `Store.record_profile_binding(run_id, profile_id)` (Task 2).
- Produces: ingesting a `profile_bound` event writes the binding; ingesting the same run with a different profile keeps the first (first-wins, via Task 2's INSERT OR IGNORE).

- [ ] **Step 1: Write the failing test** — build a `profile_bound` event dict (valid raw_ref `raw://live/<uuid7>`, trace.run_id, payload.profile_id), POST it through `ingest_events`, assert `store.profile_bound_for(run_id) == profile_id`; then a second `profile_bound` for the same run with a different profile → `profile_bound_for` still returns the first.
- [ ] **Step 2: Run test to verify it fails** — FAIL (no binding written).
- [ ] **Step 3: Add the write** — in the `if disposition == "accepted":` branch of `ingest_events`, after the SSE publish, add: `if ev["kind"] == "profile_bound": store.record_profile_binding(ev["trace"]["run_id"], ev["payload"]["profile_id"])`.
- [ ] **Step 4: Run test to verify it passes** — PASS.
- [ ] **Step 5: Commit.**

---

### Task 4: Query — full-mask run list + per-run run_detail + unbound empty state

**Files:**
- Modify: `argus/backend/query.py` (`list_runs_page` L293 — use `bound_run_ids()`; `run_detail` L463 — replace `_declared_profile()` L392 with the per-run bound Profile; add `profile_id` to the RunSummary/RunDetail projections)
- Modify: `contracts/argus.openapi.yaml` (RunSummary/RunDetail — add optional `profile_id`)
- Test: `tests/test_backend_query.py` (or the existing query test file)

**Interfaces:**
- Consumes: `Store.bound_run_ids()`, `Store.profile_bound_for(run_id)` (Task 2); `_declared_profiles()` (existing, L376) to resolve a bound profile id → its full profile.
- Produces: `/api/v1/runs` lists ONLY bound runs; each RunSummary carries `profile_id`; `run_detail(run_id)` resolves the run's bound Profile (None → declared faces absent, sane empty state); a direct run_detail of an unbound run does not crash.

- [ ] **Step 1: Write the failing tests** — (a) a store with one bound + one unbound run: `list_runs_page` returns only the bound run; (b) the bound run's summary carries `profile_id`; (c) `run_detail(bound_run)` shows the bound profile's meta; (d) `run_detail(unbound_run)` returns a detail with NO profile_meta (absent, not fake) and does not raise.
- [ ] **Step 2: Run tests to verify they fail** — FAIL.
- [ ] **Step 3: Implement** — `list_runs_page`: iterate `store.bound_run_ids()` (not `run_ids()`); add `profile_id` to each RunSummary from `store.profile_bound_for(run_id)`. `run_detail`: `pid = store.profile_bound_for(run_id)`; if `pid`, resolve the matching profile from `_declared_profiles()` and use it for the declared faces + set `profile_id`; if None, leave declared faces absent (the existing None==NOT-DECLARED law) and set `profile_id` absent. Add optional `profile_id` to RunSummary/RunDetail in the openapi.
- [ ] **Step 4: Run tests to verify they pass** — PASS.
- [ ] **Step 5: Re-pin any run-summary/detail contract pins honestly** (additive `profile_id`); run the full query + contract tests → PASS.
- [ ] **Step 6: Commit.**

---

### Task 5: Collector — detect `import-profile` and emit `profile_bound`

**Files:**
- Modify: `collector/hermes/mapper.py` (`_pre_tool_call` L171 — detect + append a `profile_bound` event; add a helper `_profile_bound_from_args`)
- Test: `tests/test_collector_mapper.py` (or the existing collector test file)

**Interfaces:**
- Consumes: `CollectorMapper._event(kind, hook, sid, kw, payload=...)` (existing); `tomllib` to read the file's `meta.id`.
- Produces: when a `pre_tool_call` args string matches an `argus import-profile <file>` invocation (any documented grammar: `argus import-profile <f>`, bare `argus <f>`, `python -m argus.backend.profile_files <f>`), the mapper emits an ADDITIONAL `profile_bound` event with `payload.profile_id` = the file's `meta.id`; if the file is missing/unreadable/invalid, NO bind event is emitted (skip, never fabricate).

- [ ] **Step 1: Write the failing tests** — (a) `_pre_tool_call` with args `argus import-profile /x/p.toml` where `/x/p.toml` is a valid TOML with `meta.id = "prof-1"` → the returned list includes a `profile_bound` event with `payload.profile_id == "prof-1"`; (b) args referencing a missing/invalid file → NO `profile_bound` event (only the normal `tool_call`); (c) a non-import command (e.g. `ls`) → only `tool_call`.
- [ ] **Step 2: Run tests to verify they fail** — FAIL.
- [ ] **Step 3: Implement** — add `_profile_bound_from_args(args) -> str | None`: regex-match the import-profile grammars, extract the `<file>` path, `tomllib.load` it, return `meta["id"]` or None on any error. In `_pre_tool_call`, after building the normal `tool_call` event, `pid = self._profile_bound_from_args(args)`; if `pid`, append `self._event("profile_bound", "pre_tool_call", sid, kw, payload={"profile_id": pid})`.
- [ ] **Step 4: Run tests to verify they pass** — PASS.
- [ ] **Step 5: Commit.**

---

### Task 6: Demo — bind the demo corpus so the showcase stays alive

**Files:**
- Modify: `argus/demo.py` (the ingest/seed path ~L539-554, and the profile import ~L577)
- Test: `tests/test_demo.py` (or the existing demo test)

**Interfaces:**
- Consumes: the `profile_bound` event shape (Task 1); `ingest_events` (Task 3).
- Produces: the demo generator emits a `profile_bound` event for each demo run that has a profile, so the seeded dashboard shows bound runs (not a dark list).

- [ ] **Step 1: Write the failing test** — seed the demo into a tmp store, then assert `bound_run_ids()` is non-empty (the demo runs are bound) and `/api/v1/runs` (via the read plane) returns them.
- [ ] **Step 2: Run test to verify it fails** — FAIL (demo runs unbound → full-mask hides them).
- [ ] **Step 3: Implement** — in the demo seed path, after importing each demo profile, emit a `profile_bound` event (run_id = the demo run, payload.profile_id = the demo profile's `meta.id`) through the ingest door so the binding is recorded.
- [ ] **Step 4: Run test to verify it passes** — PASS.
- [ ] **Step 5: Commit.**

---

### Task 7: SKILL.md — make the import step unconditional (reuse = re-import)

**Files:**
- Modify: `skills/argus-profile-forge/SKILL.md` (the "When this runs" / reuse section — state that even when reusing a past profile, the agent runs `argus import-profile` so the run binds)
- Test: `tests/test_v00103_k6_schema.py` (the pin tests must still pass — additive only)

**Interfaces:**
- Consumes: nothing.
- Produces: SKILL.md instructs the client agent that reusing a past profile still requires running `argus import-profile <file>` (so the collector emits the bind event and the run is visible). No pinned string is removed.

- [ ] **Step 1: Write/confirm the pin guard** — run `uv run pytest tests/test_v00103_k6_schema.py -v` FIRST to baseline (all green before the edit).
- [ ] **Step 2: Edit SKILL.md** — add a sentence/section making the import step unconditional for reuse (e.g. under the reuse guidance: "Reusing a past profile still means running `argus import-profile <file>` — the run binds only when the import tool call is seen."). Keep every pinned keyword intact.
- [ ] **Step 3: Run the pin tests** — `uv run pytest tests/test_v00103_k6_schema.py -v` → PASS (c1–c4 unchanged).
- [ ] **Step 4: Commit.**

---

### Task 8: Re-pin the golden digest + record the drift line

**Files:**
- Modify: `docs/evidence/v0104-profilespec/golden-run/GOLDEN.sha256` (the live pin `caa7fdc3…` → the new digest)
- Modify: the commit message / an evidence note recording the drift (per Roy's option-a ruling)
- Test: the dark-proof tests (`tests/test_v00103_k4_wire_additive.py::test_dark_proof_golden_digest_byte_equal`, `tests/test_v00103_k6_schema.py::test_dark_proof_empty_profiles_dir_golden_digest_unchanged`)

**Interfaces:**
- Consumes: Tasks 1–6 landed (the read-plane wire output now filters).
- Produces: the golden pin reflects the post-full-mask wire output; the drift is recorded honestly.

- [ ] **Step 1: Run the golden harness to get the new digest** — run the harness against the current tree; capture the new `GOLDEN.sha256` value.
- [ ] **Step 2: Update the pin** — write the new digest into `docs/evidence/v0104-profilespec/golden-run/GOLDEN.sha256`.
- [ ] **Step 3: Run the dark-proof tests** — `uv run pytest tests/test_v00103_k4_wire_additive.py tests/test_v00103_k6_schema.py -v` → PASS (pin matches the new wire).
- [ ] **Step 4: Record the drift line** — in the commit message (and/or an evidence note), state: "full-mask cut moves the read-plane golden digest from caa7fdc3… to <new>; authorized by Roy 12/13 (option a), precedent test_contracts.py:43." 
- [ ] **Step 5: Full-suite verification** — `uv run pytest -q` → all green on committed-state.
- [ ] **Step 6: Commit.**

---

## Self-Review notes

- **Spec coverage:** Task 1 (kind), 2 (bind table), 3 (ingest write), 4 (full-mask + per-run detail), 5 (collector emit), 6 (demo), 7 (SKILL.md), 8 (digest re-pin) — all six Roy rulings + the design's decided-how are covered.
- **Type consistency:** `record_profile_binding(run_id, profile_id)`, `bound_run_ids()`, `profile_bound_for(run_id)` are defined in Task 2 and consumed identically in Tasks 3–4; the `profile_bound` payload key is `profile_id` everywhere (Tasks 1, 3, 5, 6).
- **Proportion:** the plan is task/signature-level; bodies are only given where the signature + tests do not determine them (the ingest one-liner, the collector helper).
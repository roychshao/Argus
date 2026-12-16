# Observation Face Reintroduction — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make workflow nodes light up from evidence: a rules-first, query-time derivation matching DECLARED artifact rows (with a new machine-matchable `path` field) against OBSERVED write-tool declarations, riding a restored `steps.phases` wire face — existing demo runs light up retroactively via a one-time transcript backfill.

**Architecture:** Resurrect the pre-cut `artifacts_grammar.py` vocabulary discipline (write-semantic tools declare verbatim paths; everything else declares nothing). The collector (observation layer, standalone — vendored copy) extracts declarations from FULL hook args and sends them through an additive optional `/ingest` key into a new internal `artifact_decl` table; a one-time backfill script reads the runtime transcript (`messages.tool_calls`, full args) for retroactive lighting. `query.py` assembles `steps.phases` from declared rows × stored declarations × the run's events. The web renders the new `observed` status and consumes the wire face (replacing tasks-derived phases at run level).

**Tech Stack:** Python 3.13 / FastAPI / sqlite (repo `_DDL`, no migration framework by ruling) / React+TS (vite, vitest) / TOML profile spec (single-source `FIELD_DOMAINS` → K6 generator → equality pins).

**Spec:** `docs/superpowers/specs/2026-12-15-observation-face-reintroduction-design.md` (REV2, owner-approved B + builder-check resolutions)

## Global Constraints

- Client agent ONLY writes profiles — zero client load; collector IS the observation layer (extraction from full hook args is derivation, not a duty shift).
- Canonical events stay byte-identical: NO new event kinds, NO canonical payload changes. The `/ingest` request gains ONE additive optional key (`artifact_declarations`) — last-resort channel (excerpt-only matching proven infeasible), request-side only.
- Wire response change = the owner-signed `steps.phases` face only; openapi amendments are conscious (status enum += `observed`; instances item shape; required list untouched — `phases` rides as an OPTIONAL property, absence law).
- Rules-first: vocabulary TABLE, verbatim path equality (no normalization, no glob, no regex-salvage of truncated excerpts, no prose matching). 不抽不猜: read-class/terminal/execute_code declare NOTHING (documented negatives in the table).
- Absence law: no artifact rows with a path → `steps.phases` ABSENT (never an all-unobserved carrier); zero instances → `unobserved` (display state, never a failure claim); run-level status untouched (#3 lifecycle truth).
- Knife discipline: TDD red-first; full pytest WITHOUT --basetemp (storms 704 setup errors); NO CHANGELOG/README version edits (knife rides the ledger; controller commits the ledger line); wire golden BEFORE(base×2)==AFTER(tip×2) with conscious re-pin; opencc per-char s2t scan on added CJK; traditional Chinese only in CJK prose; redline test needs no amendment (additive knife, no removed lines).
- Schema single-source law: `path` rides FIELD_DOMAINS (table-driven); K6 schema regenerates via `scripts/gen_profile_schema.py`; equality pins updated CONSCIOUSLY (schema change, not bypass); the client skill VALUE-DOMAIN block is copied VERBATIM from generator output (never hand-retyped; case-exact asserted keywords survive).
- Demo verification: screenshot + vision self-check BEFORE showing the owner (visual delivery discipline); ASCII screenshot filenames.

## File Structure

- Create: `argus/artifacts_grammar.py` (resurrected pure vocabulary+extraction module, stdlib-only, zero I/O)
- Create: `argus/backend/observation.py` (pure query-time matcher: declared rows × declarations × events → phases)
- Create: `collector/hermes/artifact_vocab.py` (VENDORED copy of the vocabulary table + extraction — plugin is STANDALONE by law, same convention as u7.py)
- Create: `scripts/backfill_artifact_decls.py` (ONE-TIME repair: runtime transcript → artifact_decl; not a permanent surface)
- Create: `tests/test_artifacts_grammar.py`, `tests/test_observation_derivation.py`, `tests/test_ingest_artifact_decls.py`, `tests/test_backfill_artifact_decls.py`
- Modify: `argus/profiles/domains.py` (artifacts row += `path`), `docs/schema/profile-spec-v1.json` (regenerated), `tests/test_v00103_k6_schema.py` (conscious pin updates), `skills/argus-profile-forge/SKILL.md` (VALUE-DOMAIN block regenerated verbatim)
- Modify: `argus/backend/storage.py` (`artifact_decl` DDL + Store helpers), `argus/backend/ingest.py` (optional key), `argus/backend/query.py` (steps.phases assembly)
- Modify: `contracts/argus.openapi.yaml` (steps.phases face, amended shape), `collector/hermes/mapper.py` + `collector/hermes/entry.py` (live arm)
- Modify: `web/src/api.ts`, `web/src/wfTerms.ts`, `web/src/uiProjector.ts`, `web/src/views/RunDetail.tsx` (web knife)
- Data (not repo): `/root/argus-demo-data/profiles/{tasklog-dev,my-workflow}.toml` (artifacts rows), demo hermes home transcript (backfill source)

## Review Focus

The five inputs most likely to bite, each pinned by the task named:
1. **write_file events are content-first** — the excerpt never carries the path; only FULL args do (Task 3 positive pin uses the measured content-first shape; Task 6 pins extraction at hook time from full args).
2. **Truncated/malformed args JSON** — a declaration is the source's CLAIM; unparseable → declares nothing, never guessed (Task 3 negative pins: truncated JSON, empty, non-dict).
3. **Near-miss paths** — case/normalization differences must NOT match (verbatim equality; Task 4 costume pin: `Plan.MD` vs `plan.md` → unobserved).
4. **Profile declares NO artifact rows with a path** — phases face ABSENT, not an all-unobserved carrier (Task 4 + Task 5 absence pins).
5. **Backfill re-run + runs without transcripts** — idempotent (INSERT OR IGNORE), missing transcript → zero rows, never an error (Task 2 idempotency pin + Task 7 smoke on the real demo home).

---

### Task 1: Schema — `path` field on artifacts rows

**Files:**
- Modify: `argus/profiles/domains.py` (artifacts block, ~line 185: add `"path"` entry after `"node"`)
- Modify (regenerated): `docs/schema/profile-spec-v1.json`
- Modify: `tests/test_v00103_k6_schema.py` (conscious pin updates; a6 baseline MUST stay green)
- Modify: `skills/argus-profile-forge/SKILL.md` (VALUE-DOMAIN block, regenerated verbatim between markers)

**Interfaces:**
- Produces: FIELD_DOMAINS["workflow"]["artifacts"]["path"] = `_fs("str", "optional", max_len=255)` — rows may carry a verbatim file path; optional keeps every existing legal row legal (absence law; K6 a6 baseline green by construction).

- [ ] **Step 1: PROBE the door first** (schema-knife law) — **DONE (Task-1 implementer run, evidence in task-1-report.md): the original candidate `carries{kind="path", ref}` is INFEASIBLE post-cut** — L8 `_law_l8_ref_integrity` reddens `kind="path"` unconditionally (`resolves()` returns False for the CUT path/line/script/claim families, `argus/profiles/__init__.py:844-858`); probe-verified door-legal carries shapes: `kind="event"` (open set, format-only ref, no existence check) and `kind="check"` (must resolve to an existing checks row). **RULING R6 (controller):** rows use the door-legal `carries{kind="event", ref="report"}` shape (a6 baseline); `carries.ref` plays NO role in the matcher — the new `path` field IS the machine-matchable binding. Do NOT restore the path grammar family (contradicts the owner's minimal-B ruling). CARRIES_KINDS dead-vocabulary divergence recorded as R7 (follow-up, NOT this blade).
  Run (re-verify only if needed): `cd /workspace/artifacts/argus && .venv/bin/python -c "..."` with `import_profile_file` on a candidate artifacts row `{id, node, requiredness, carries{kind="event", ref="report"}, path="x.md"}`.
  Expected pre-implementation: RED `unknown slot name(s) ['path']` (row roster is closed — this IS the TDD red); post-implementation: DOOR-PASS.
- [ ] **Step 2: Write the failing pin** — in `tests/test_v00103_k6_schema.py`: artifacts row (door-legal shape `carries{kind="event", ref="report"}` per R6) with `path` present validates; `path` absent validates (existing a6 baseline); over-255 `path` reds per the table. (`path=""` is DOOR-LEGAL — the non-empty law is prose-only; the derivation ignores empty paths, pinned in Task 4 — pre-flight ruling R1.)
- [ ] **Step 3: Run pin to verify FAIL** — Run: `uv run --extra dev pytest tests/test_v00103_k6_schema.py -q` → Expected: new pins FAIL (field unknown to the table).
- [ ] **Step 4: Implement** — add the FIELD_DOMAINS entry (exact `_fs` call above); regenerate the schema via `scripts/gen_profile_schema.py` (byte-stable: `serialize(build_schema()) == committed file`); copy the regenerated VALUE-DOMAIN block VERBATIM into the skill between the markers (never hand-retype; case-exact asserted keywords survive — grep the pin test for asserted strings first).
- [ ] **Step 5: Run pins to verify PASS** — the new pins + ALL three equality legs + a6 baseline green; full suite: `uv run --extra dev pytest -q` → Expected: all pass (1 skipped environmental allowed).
- [ ] **Step 6: Commit** — `git add -A && git commit` "feat(profiles): artifacts row path field (machine-matchable binding)" + Co-authored-by trailer.

### Task 2: Storage — `artifact_decl` internal table

**Files:**
- Modify: `argus/backend/storage.py` (`_DDL` addition + Store helpers)
- Create: `tests/test_storage_artifact_decl.py` (or extend `tests/test_backend_storage.py` — follow the file's existing convention)

**Interfaces:**
- Consumes: nothing (DDL runs at connect, IF NOT EXISTS — no migration framework by ruling; existing DBs pick the table up on restart).
- Produces: `Store.add_artifact_decl(event_id: str, run_id: str, path: str) -> None` (INSERT OR IGNORE — idempotent); `Store.artifact_decls_for_run(run_id: str) -> list[dict]` (rows `{event_id, run_id, path}`). DDL: `CREATE TABLE IF NOT EXISTS artifact_decl (event_id TEXT NOT NULL, run_id TEXT NOT NULL, path TEXT NOT NULL, PRIMARY KEY (event_id, path))` + `CREATE INDEX IF NOT EXISTS artifact_decl_run ON artifact_decl (run_id)`.

- [ ] **Step 1: Write the failing tests** — table exists on connect (fresh + pre-existing DB); add+read roundtrip; double-add same (event_id,path) → one row (idempotency, Review Focus 5); run scoping (rows for other runs never leak).
- [ ] **Step 2: Run to verify FAIL** — `uv run --extra dev pytest tests/test_storage_artifact_decl.py -q` → FAIL (no table/methods).
- [ ] **Step 3: Implement** — DDL + the two helpers exactly as signed above.
- [ ] **Step 4: Run to verify PASS**; then full suite green.
- [ ] **Step 5: Commit** — "feat(storage): artifact_decl internal declaration table (observation layer)".

### Task 3: Resurrect `argus/artifacts_grammar.py` (pure vocabulary + extraction)

**Files:**
- Create: `argus/artifacts_grammar.py` (resurrect from `git show 04be2e3~1:argus/artifacts_grammar.py`, then amend per Interfaces)
- Create: `tests/test_artifacts_grammar.py`

**Interfaces:**
- Consumes: nothing (pure stdlib, zero I/O — old discipline verbatim).
- Produces: `ARTIFACT_TOOLS: dict[str, tuple[str, ...]]` = `{"write_file": ("path",), "patch": ("path",), "write": ("path", "file_path"), "edit": ("path", "file_path"), "execute_code": (), "terminal": ()}` (terminal ADDED as a documented negative — hermes writes via shell, never guessed); `artifact_candidates(tool_name, args) -> list[dict]` returning `{"path": str, "artifact_kind": "file"}` — args = COMPLETE args (dict | JSON str | bytes); AMENDMENT: drop the `__bytes_b64__` envelope branch (hook args never carry a storage envelope — recorded, not guessed); lenient parse: dict passthrough, else `json.loads` guarded (ValueError/TypeError/RecursionError → []); non-empty string values only; verbatim (NO normalization); dedup within the call in table order.

- [ ] **Step 1: Write the failing tests** — positives: write_file/patch with `{"path": "a.md", "content": "..."}` CONTENT-FIRST shape (the measured real shape, Review Focus 1) → one candidate; write/edit with `file_path` fallback; negatives: `terminal`, `execute_code`, `read_file` (not in table), truncated-JSON excerpt (Review Focus 2), empty/None args, non-dict JSON → all `[]`; verbatim pin: `"./A.MD"` stays `"./A.MD"`; dedup pin: same path under two keys → one candidate.
- [ ] **Step 2: Run to verify FAIL** → FAIL (module absent).
- [ ] **Step 3: Implement** — `git show 04be2e3~1:argus/artifacts_grammar.py > argus/artifacts_grammar.py`, then apply the signed amendments (terminal negative; drop envelope branch; keep the honesty docstring + ADR-0001 neutrality note; cite the resurrection in the module docstring: "resurrected from a4b66ec lineage, amended 12/15 (observation-face design REV2)").
- [ ] **Step 4: Run to verify PASS**; full suite green.
- [ ] **Step 5: Commit** — "feat(argus): resurrect artifacts_grammar (verbatim path vocabulary, 不抽不猜)".

### Task 4: Query-time matcher — `argus/backend/observation.py`

**Files:**
- Create: `argus/backend/observation.py` (pure: no I/O, no Store — the caller feeds rows/events)
- Create: `tests/test_observation_derivation.py`

**Interfaces:**
- Consumes: Task 2 rows (`artifact_decls_for_run`), Task 3 vocabulary (indirectly — declarations already extracted), Task 1 declared rows (`wf.artifacts` with `path` + `node`), canonical tool_call events (for seq/ts/worker_id).
- Produces: `derive_phases(node_ids: list[str], artifact_rows: tuple, decl_rows: tuple, tool_events: tuple) -> list[dict] | None` — None when NO artifact row carries a non-empty `path` (absence law — no carrier); else one phase per declared node IN DECLARATION ORDER: `{"phase": node_id, "status": "observed"|"unobserved", "span": {"start": ts, "end": ts} | None, "instances": [{"event_id", "seq", "ts", "worker_id"?, "path"}]}` — instance = decl row whose path EXACTLY equals a tool_call event's declared path for that row's node (rows without `node` light nothing — run-level artifacts stay out of per-node observation, recorded); span = min/max instance ts (null when no ts — no invented clocks); status `observed` iff ≥1 instance.

- [ ] **Step 1: Write the failing tests** — positive: node with a matching decl row → observed + instance fields + span min/max; zero instances → unobserved (never a failure claim); NO artifact rows with path → None (Review Focus 4); costume: case/normalization near-miss (`Plan.MD` declared vs `plan.md` observed) → unobserved (Review Focus 3, verbatim equality); decl row for an event NOT in tool_events (orphan) → ignored; multi-instance → span covers all, instances carry seq order.
- [ ] **Step 2: Run to verify FAIL** → FAIL (module absent).
- [ ] **Step 3: Implement** — pure function exactly per signature; no Store/HTTP imports.
- [ ] **Step 4: Run to verify PASS**; full suite green.
- [ ] **Step 5: Commit** — "feat(backend): observation matcher — declared artifacts × observed declarations → phases".

### Task 5: Wire — `steps.phases` face (openapi + query assembly + golden re-pin)

**Files:**
- Modify: `contracts/argus.openapi.yaml` (steps face += OPTIONAL `phases` property; amended shape: status enum `["done","failed","running","unknown","unobserved","observed"]` — conscious amendment; instances items `{event_id, seq, ts, worker_id?, path}` per Q3 — no marker/skill; required list UNTOUCHED, phases optional per absence law)
- Modify: `argus/backend/query.py` (run_detail assembly: when the run's bound profile declares artifact rows with a path, `steps["phases"] = derive_phases(...)`; else the key stays ABSENT)
- Modify: the wire-golden harness/pin file (find via `grep -rn "golden" tests/ | head` — conscious digest re-pin; BEFORE(base×2)==AFTER(tip×2) discipline: recognition is read-path, the re-pin is the signed wire change)
- Test: extend `tests/test_backend_query.py` (or the run_detail test file's convention)

**Interfaces:**
- Consumes: Task 4 `derive_phases`, Task 2 `artifact_decls_for_run`, bound-profile resolution (existing `_declared_profiles` + run binding pattern from the title fix, 6c8ec08).
- Produces: run_detail wire `steps.phases` (list per Task 4 shape) when declared; ABSENT otherwise. List face (list_runs_page) unchanged — phases ride DETAIL only.

- [ ] **Step 1: Write the failing tests** — a run bound to a profile WITH artifact rows + decl rows → detail `steps.phases` present, shape per Task 4; profile WITHOUT artifact rows → `steps` carries NO `phases` key (absence, Review Focus 4); unbound run → no phases.
- [ ] **Step 2: Run to verify FAIL** → FAIL (key never assembled).
- [ ] **Step 3: Implement** — query.py assembly (KEEP-four helpers stay verbatim; the matcher is a NEW call alongside); openapi amendment; golden re-pin (run the harness, update the digest consciously, note the amendment in the pin's comment).
- [ ] **Step 4: Run to verify PASS**; full suite green; wire golden stable (base×2 == tip×2 except the signed amendment).
- [ ] **Step 5: Commit** — "feat(wire): steps.phases restored (amended shape, owner-signed) + golden re-pin".

### Task 6: Live arm — collector-side extraction → `/ingest` optional key → storage

**Files:**
- Create: `collector/hermes/artifact_vocab.py` (VENDORED copy of Task 3's table + `artifact_candidates` — plugin is STANDALONE by law (mapper.py docstring), same convention as u7.py; header comment: "vendored from argus/artifacts_grammar.py — keep in sync (pinned)")
- Modify: `collector/hermes/mapper.py` (`_pre_tool_call`: after minting the tool_call event, run `artifact_candidates(name, FULL args)`; buffer `{event_id, path}` declarations; add `declarations_drain() -> list[dict]` (lock-protected, like the seq counters))
- Modify: `collector/hermes/entry.py` (POST body += `"artifact_declarations"` when non-empty — read the file for the current body assembly; the body shape is `{events, origin}` today)
- Modify: `argus/backend/ingest.py` (optional `artifact_declarations` key: list of `{event_id, path}` non-empty strings; each event_id MUST exist in the batch or already be stored → else 400 invalid-request WHOLE batch (door strictness law); store via `add_artifact_decl(event_id, run_id_from_event, path)`; canonical events untouched — byte-identical)
- Create: `tests/test_ingest_artifact_decls.py`; extend the plugin test convention with a SYNC pin: vendored `ARTIFACT_TOOLS` == `argus.artifacts_grammar.ARTIFACT_TOOLS` (drift guard)

**Interfaces:**
- Consumes: Task 2 (`add_artifact_decl`), Task 3 (vocabulary, vendored).
- Produces: `/ingest` accepts the optional key; `CollectorMapper.declarations_drain()`; deployed plugin carries `artifact_vocab.py`.

- [ ] **Step 1: Write the failing tests** — ingest: valid declarations stored (event exists in batch); unknown event_id → 400 whole batch; canonical events byte-identical with/without the key (the byte-identity pin); mapper: a write_file hook with content-first FULL args yields the declaration with the minted event_id; a terminal hook yields none; drain empties. Sync pin: vendored table == argus table.
- [ ] **Step 2: Run to verify FAIL** → FAIL.
- [ ] **Step 3: Implement** — vendor module (verbatim copy + header), mapper buffer + drain (args come from the hook kwargs — the SAME full args Task 5's import-detection already parses; client pays zero load), entry body attachment, ingest validation + store.
- [ ] **Step 4: Run to verify PASS**; full suite green; `hermes plugins validate`-equivalent if the plugin has a door (check plugin.yaml).
- [ ] **Step 5: Commit** — "feat(collector+ingest): live artifact-declaration arm (additive optional key; events byte-identical)".

### Task 7: One-time backfill (transcript → artifact_decl) — retroactive lighting

**Files:**
- Create: `scripts/backfill_artifact_decls.py` (CLI: `--home <hermes-home> --db <argus.db>`; reads `<home>/state.db` `messages.tool_calls` (FULL args), matches each write-family item to a canonical tool_call event by `metadata.tool_call_id == item["id"]` (verify the mapper mirrors tool_call_id — `_MIRROR_KEYS` includes it; if a canonical event lacks it, fall back to (run, tool name, order) and pin the fallback), extracts via Task 3 vocabulary, writes via Task 2 helper — direct storage write (internal repair, NOT the /ingest door; demo-seed precedent), INSERT OR IGNORE idempotent; prints a summary count)
- Create: `tests/test_backfill_artifact_decls.py` (matching logic unit-tested on synthetic transcript + canonical rows; the REAL demo-home run is Task 9's verification)

**Interfaces:**
- Consumes: Tasks 2+3.
- Produces: the script; after running on the demo home, the 4 demo runs' write events carry declarations → Task 5's face lights them.

- [ ] **Step 1: Write the failing tests** — synthetic: transcript write_file item (content-first FULL args with path) + canonical event with matching metadata.tool_call_id → decl row created; non-write item → none; re-run → no duplicates (idempotent); missing state.db → zero rows, clean exit (Review Focus 5).
- [ ] **Step 2: Run to verify FAIL** → FAIL.
- [ ] **Step 3: Implement** the script per the CLI above.
- [ ] **Step 4: Run to verify PASS**; full suite green.
- [ ] **Step 5: Commit** — "feat(scripts): one-time artifact-declaration backfill (transcript repair arm)".

### Task 8: Web knife — render `observed` + consume the wire face

**Files:**
- Modify: `web/src/api.ts` (StepPhase status union += `"observed"`; instances item type `{event_id, seq, ts, worker_id?, path}`; StepsFace += optional `phases`)
- Modify: `web/src/wfTerms.ts` (`stepStatusWord`: `"observed"` → `"Observed"` (the evidence word — NOT "done": reusing done would re-create the #3 overclaim confusion); `phaseDotClass`: `"observed"` → the lit dot class (reuse the done hue — visual evidence-present, no new CSS claim))
- Modify: `web/src/uiProjector.ts` (progress counts `observed` alongside `done` toward lit nodes; the `input.phases` face stays as typed)
- Modify: `web/src/views/RunDetail.tsx` (run-level observation face source swap: `phases: detail?.steps?.phases ?? []` REPLACES the tasks-derived `observedPhases(...)` at RUN level — single source, no coexistence/double-count (Q4); the WORKER inner face (`observedPhases(detail.tasks, wid)`, line ~216) stays as-is — it is a different projection)
- Test: extend the vitest convention (`web/src/views/*.test.ts` / wfTerms tests)

**Interfaces:**
- Consumes: Task 5 wire face.
- Produces: lit nodes with the word "Observed"; progress math; RunDetail single-source phases.

- [ ] **Step 1: Write the failing vitest pins** — status "observed" → word "Observed" + lit class; progress counts observed; RunDetail passes wire phases (a detail without steps.phases → empty, renders unobserved words per declared nodes — the honest post-cut-aligned state for profiles without artifact rows).
- [ ] **Step 2: Run to verify FAIL** — `cd web && npx vitest run <files>` → FAIL.
- [ ] **Step 3: Implement** the four files per the signed semantics.
- [ ] **Step 4: Run vitest green**; `npm run build` (dist is gitignored — build before any e2e/visual check).
- [ ] **Step 5: Commit** — "feat(web): observed status + wire-phases single source (Q2/Q4 resolutions)".

### Task 9: Demo verification — declare, backfill, restart, see it light up

**Files:**
- Data: `/root/argus-demo-data/profiles/tasklog-dev.toml` + `my-workflow.toml` (artifact rows authored as demo data — the client-side declaration role; node ids per the ACTUAL declared workflow in each file; paths = the paths the demo agent actually wrote (transcript-verbatim, e.g. decisions.md / plan.md / tasklog/*.py — read the backfill output to declare honestly; the verify node lights only if an honest artifact row matches); carries MUST be door-legal: `carries{kind="event", ref=<honest ArtifactKind-style name>}` — `kind="path"` is unconditionally RED at L8 post-cut (ruling R6); the matcher binds on the `path` field, NOT carries.ref)
- Run: backfill on the demo home; backend restart; local + public verification

- [ ] **Step 1: PROBE the door** with the candidate artifact rows (Task 1 Step 1's lesson — `import_profile_file` on the edited TOMLs in a throwaway copy first) → door-green before touching demo data.
- [ ] **Step 2: Run the backfill** — `.venv/bin/python scripts/backfill_artifact_decls.py --home /root/argus-demo-home --db /root/argus-demo-data/argus.db` → summary counts > 0; re-run → zero new (idempotent).
- [ ] **Step 3: Restart the backend** — kill the listener by EXPLICIT pid (never pkill -f; NOTE: ss/netstat/lsof are ABSENT in this sandbox — verify by curl, not by socket tools) → `bash /tmp/argus-demo-backend.sh` (background) → curl local `/api/v1/runs/<id>` → `steps.phases` present with observed nodes.
- [ ] **Step 4: Verify the public tunnel** — curl the trycloudflare URL → phases present; screenshot the run-detail workflow diagram (playwright, ASCII filename) → **vision_analyze self-check** (nodes lit, word "Observed", no regression on titles/#1 fix) BEFORE showing the owner.
- [ ] **Step 5: Commit demo-data notes in the ledger** (Task 10) — demo TOMLs live outside the repo; record their content in the ledger entry.

### Task 10: Ledger + full gates + closeout

**Files:**
- Create: the ledger entry per the repo knife convention (`docs/superpowers/plans/` ledger pattern — check an existing ledger's shape first)
- Data: `ISSUES.md` (I25 entry: the knife, the verification evidence, the #2 closure)

- [ ] **Step 1: Full gates** — `uv run --extra dev pytest -q` (NO --basetemp; 1 environmental skip allowed); `cd web && npx vitest run`; wire golden stable; opencc per-char s2t scan on every added CJK string (repo law: traditional only, zero simplified); redline test green (no amendment needed — additive).
- [ ] **Step 2: Ledger entry** — the knife's shape (files, pins, amendments signed: status enum, instances shape, ingest key, backfill one-time), the builder-check provenance (Q1-Q4), the verification evidence (backfill counts, curl outputs, screenshot path).
- [ ] **Step 3: Commit** — "docs(ledger): observation-face knife closeout" + trailer; NO CHANGELOG/README version edits (law).
- [ ] **Step 4: Report to owner** — plain language, no issue-codenames: what lights up now, what stays honestly dark (verify node if no artifact evidence), the one-time backfill nature, the additive ingest key (last-resort channel justification).

---

## Self-Review (run against the spec, fix inline)

1. **Spec coverage**: schema field (T1) ✓; live extraction (T3+T6) ✓; backfill (T7) ✓; matcher (T4) ✓; wire face + amendments (T5) ✓; web knife Q2/Q4 (T8) ✓; demo lighting + acceptance (T9) ✓; absence law + honesty pins (T3/T4/T5) ✓; ledger/gates/closeout (T10) ✓.
2. **Step scan**: every step = one action with a checkable result; probe steps carry the door-first law; no "handle edge cases" lines.
3. **Type consistency**: `derive_phases(node_ids, artifact_rows, decl_rows, tool_events)` (T4) == T5's call; `add_artifact_decl(event_id, run_id, path)` (T2) == T6/T7 callers; `artifact_candidates(tool_name, args)` (T3) == T6 vendored copy + T7; `declarations_drain()` (T6) == entry.py body; StepPhase instances `{event_id, seq, ts, worker_id?, path}` (T5 wire == T8 web type).
4. **Review Focus**: all five lines pinned (T3×2, T4×2, T7, T6 content-first positive).
5. **Proportion**: plan ≈ spec length; code blocks are signatures/assertions only.

---

## Closeout (ledger entry — observation-face knife, 2026-12-15)

**The knife:** revive the observation face — workflow nodes light up from evidence via a rules-first, query-time derivation (declared artifact `path` bindings × observed write-tool declarations × the run's canonical events), riding the restored `steps.phases` wire face. Owner-approved minimal-B (reintroduce derivation, not align-to-cut). Closes #2 (the 12/12 full-cut residue).

**Files (branch `feat/observation-face`, base e2d9080 → tip 01fc326):**
- Schema: `argus/profiles/domains.py` (artifacts `path` field, FIELD_DOMAINS single-source) + `scripts/gen_profile_schema.py` + `docs/schema/profile-spec-v1.json` + `skills/argus-profile-forge/SKILL.md` (VALUE-DOMAIN verbatim).
- Storage: `argus/backend/storage.py` (`artifact_decl` internal table + helpers, INSERT OR IGNORE idempotent).
- Grammar: `argus/artifacts_grammar.py` (resurrected from 04be2e3~1 lineage; write-family verbatim-path vocabulary, 不抽不猜 — read/terminal/execute_code declare NOTHING).
- Matcher: `argus/backend/observation.py` (`derive_phases` pure: declared × observed × events → phases; verbatim path equality; absence law).
- Wire: `argus/backend/query.py` (`steps.phases` assembly) + `contracts/argus.openapi.yaml` (status enum += `observed`; instances item shape; `phases` OPTIONAL, required list untouched).
- Live arm: `collector/hermes/artifact_vocab.py` (vendored, SYNC-pinned == argus) + `collector/hermes/mapper.py` (`_pre_tool_call` extraction from FULL hook args) + `collector/hermes/entry.py` + `argus/backend/ingest.py` + `argus/backend/app.py` (R10: `/ingest` allow-list += `artifact_declarations` additive optional key).
- Backfill: `scripts/backfill_artifact_decls.py` (ONE-TIME transcript repair: runtime `messages.tool_calls` full args → artifact_decl; idempotent; honest-absence).
- Web: `web/src/api.ts` + `web/src/wfTerms.ts` (observed word + lit class) + `web/src/uiProjector.ts` (isLit = done||observed, R2) + `web/src/views/RunDetail.tsx` (Q4 run-level single source) + `web/src/views/WorkflowDag.tsx` (R11: observed arm → lit done class, concern-1 fix).

**Signed amendments (owner-law compliant):** status enum += `observed` (distinct from `done`/Completed, Q2); instances item `{event_id, seq, ts, worker_id?, path}` (pure observed facts, Q3); `/ingest` additive optional `artifact_declarations` (last-resort channel — excerpt-only infeasible, request-side only, canonical events byte-identical); backfill = ONE-TIME repair (not a standing client duty).

**Builder-check provenance (Q1-Q4):** Q1 excerpt-only INFEASIBLE (write_file content-first, path never in ≤200-char excerpt) → collector extracts FULL hook args + one-time backfill; Q2 +`observed` enum (not reuse `done`); Q3 instances = pure observed facts; Q4 web MUST change (run-level single source).

**Rulings (controller):** R1 `path=""` door-legal; R2 progress counts observed (LIT = done||observed); R3 process ledger gitignored, closeout evidence → ISSUES.md + ledger; R4 blade = branch in main checkout, merge = ask Roy; R5 dispatch hygiene; R6 door-legal carries kind="event" (path family CUT, L8 unconditional RED); R7 CARRIES_KINDS dead-vocab = follow-up; R8 grammar docstring rides T6; R9 dispatch slimming; R10 /ingest wire-face completion; R11 concern-1 WorkflowDag observed arm (mechanical completion, consistent R2).

**Verification evidence:**
- Full gates (Step 1): backend `uv run --extra dev pytest -q` = **543 passed, 1 skipped (environmental), 1 warning (pre-existing starlette)**; web `npx vitest run` = **520 passed (24 files)**; wire golden stable (base×2==tip×2, conscious re-pin); opencc per-char s2t = **PASS (traditional only, zero simplified — added CJK 不抽猜 s2t-identity)**; redline green (additive, no amendment).
- Backfill (demo home): 37 transcript items → 32 matched → **15 declarations**; idempotent (re-run = 15 rows not 30). Census reconciled w/ Task 7 (16 write / 15 join / 1 dropped).
- Demo (run 01a2771b-0256, tasklog-dev): curl local + public → `steps.phases` PRESENT: brainstorm/plan/implement = `observed` (instances carry verbatim paths), verify = `unobserved` (honest). Run-level status untouched (#3 lifecycle truth).
- Vision self-check (controller gate): `task9-rundetail.png` (concern-1: observed dag nodes HOLLOW) → R11 fix → `task9-rundetail-fixed.png` (re-vision: Brainstorm/Plan/Implement LIT filled, Verify hollow honest, title #1-fix live, no regression). Served asset index-v0eNRcyn.js.

**Commits (oldest→newest):** e2d9080→231efd3→e561661→36f3495→a7cf21f→6fea642→9e0c0e5→b1e5322→d19640b→b223e96→4d467b2→d3e2262→01fc326. All author Roy + exact `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`.

**Honest-dark (by law):** verify node (no artifact evidence); #3 run-level status = lifecycle truth (session ended → done, NOT "all nodes observed"); profiles without artifact rows → `steps.phases` ABSENT (never an all-unobserved carrier).

**State:** Tasks 1–10 complete; branch `feat/observation-face` ready; merge-to-main = owner decision (ask Roy, R4/SDD stop-rule). NO CHANGELOG/README version edits (law).

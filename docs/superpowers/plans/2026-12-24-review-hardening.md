# Review-Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Harden Argus and clean the repo against the external review's six points — all six verified accurate against the source — without changing the frozen wire or the product boundaries.

**Architecture:** Four independent blades, each a working/testable unit: (1) backend security posture, (2) collector data-loss/retry correctness, (3) repo hygiene (dead code, version drift, CI), (4) comment hygiene. The frontend contract, the openapi, and the event vocabulary are untouched.

**Tech Stack:** FastAPI backend (`argus/backend/`), stdlib-only collector plugin (`collector/hermes/`), React+vite frontend (`web/src/`), GitHub Actions CI.

**Spec:** the external review (Claude) — six points, each verified in-repo before this plan:
1. CORS `*` + no auth + `/ingest` ignores Content-Type — `app.py:122` `allow_origins=["*"]`; `ingest.py` json-loads the raw body regardless of Content-Type.
2. Secrets can enter the store — `collector/hermes/artifact_capture.py:64` reads file bytes; redaction (`web/src/redact.ts`) is wired only into `RunDetail.tsx`, never the artifacts/capture path.
3. Query perf — deferred by the review itself ("等資料量大了再做").
4. Collector silent loss / retry holes — `entry.py:49` `_QUEUE_MAX=10_000`, `:67` deque, `:90` silent `extend` eviction, `:141` 200-ignore-rejected (ingest.py:29,43 confirm the 200 body carries per-event `rejected`), `:154-155` 413 sub-batch re-queues 400 while `:159` main loop drops it.
5. Repo construction site — `web/src/themes.ts` (live) vs `web/src/themes/` (dead, nothing imports it); five `web/THEME_*.md`; version drift 0.0.3 (package) / 0.0.18 (release) / 0.0.19 (comments); no CI.
6. Comment archaeology — "Roy 12/12 裁決", "R-DUAL-4MB", "v0.0.19 Task 3" throughout.

## Global Constraints

- **Version stays 0.0.18.** Roy ruled (this session): 留 0.0.18, 不建 tag. Align the drifted 0.0.3 package metadata UP to 0.0.18; do NOT bump to 0.0.19.
- **TDD per blade**: write the failing test, watch it fail, implement, watch it pass.
- **Gates per blade**: `pytest` (backend board) + `npx vitest run` + `npx tsc --noEmit` + `npm run build` + a committed-state rerun.
- **Commit**: Author `Roy Shao <roych.shao@gmail.com>`, trailer `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`.
- **Do not touch**: `contracts/argus.openapi.yaml`, the event `KINDS` vocabulary, or any product-boundary behavior. Security/cleanup only.
- **Copy law**: zero CJK in any shipped `.ts`/`.tsx` source or comment (web knife guard). Backend/collector comments stay English.

## Review Focus

- A non-localhost browser origin must NOT be able to read `/api/v1/*` (CORS allowlist) — pinned by a TestClient origin test.
- A cross-site `text/plain` POST to `/ingest` must be rejected (Content-Type gate) — pinned by a TestClient test.
- A captured `.env`/credential file must never write its bytes to the store — pinned by a capture test.
- A full collector queue must surface the evicted count, not drop silently — pinned by a collector test.
- A 200 ingest body carrying `rejected` must not retire those observations as posted — pinned by a collector test.
- A 413 sub-batch that 400s must drop (not re-queue), matching the main loop — pinned by a collector test.

---

### Task 1: Backend security posture (CORS allowlist + /ingest Content-Type & Host)

**Files:**
- Modify: `argus/backend/app.py` (CORS middleware ~:120-122; `/ingest` route ~:177)
- Test: `tests/test_security_posture.py` (new)

**Interfaces:**
- Produces: `build_app(cors_origins: list[str] | None = None)` reads an env/config allowlist; `/ingest` rejects non-`application/json` Content-Type with 415 and a foreign/unexpected `Host` with 400 (configurable allowed hosts).

- [ ] **Step 1: Write failing tests** — TestClient: (a) request with `Origin: http://evil.example` gets no `access-control-allow-origin` echo; (b) `Origin: http://localhost:<port>` is allowed; (c) POST `/ingest` with `Content-Type: text/plain` → 415; (d) POST `/ingest` with `Content-Type: application/json` → proceeds.
- [ ] **Step 2: Run, verify FAIL.**
- [ ] **Step 3: Implement** — replace `allow_origins=["*"]` with a configurable allowlist defaulting to localhost origins (env `ARGUS_CORS_ORIGINS`, comma-separated); add a Content-Type guard on `/ingest` (415 on non-JSON) and a Host guard.
- [ ] **Step 4: Run, verify PASS.**
- [ ] **Step 5: Commit** `fix(backend): CORS allowlist + /ingest content-type & host guards`.

### Task 2: Secret exclusion at capture

**Files:**
- Modify: `collector/hermes/artifact_capture.py` (the `open(path,"rb")` read ~:64 and candidate filter)
- Test: `tests/test_collector_secret_exclusion.py` (new)

**Interfaces:**
- Produces: a path denylist (`.env`, `*.pem`, `*.key`, `id_rsa`, `credentials`, `*secret*`, `.netrc`, etc.) checked BEFORE any file read, so denied paths yield no capture row and never touch the store.

- [ ] **Step 1: Write failing test** — a tool call declaring a `.env` path produces zero artifact rows + the file is never opened.
- [ ] **Step 2: Run, verify FAIL.**
- [ ] **Step 3: Implement** — filter denied paths in `artifact_candidates` consumption before `open()`.
- [ ] **Step 4: Run, verify PASS.**
- [ ] **Step 5: Commit** `fix(collector): exclude secret/credential files from artifact capture`.

### Task 3: Collector data-loss & retry correctness

**Files:**
- Modify: `collector/hermes/entry.py` (`handle` eviction ~:90; 200 handling ~:141; 413 sub-batch ~:146-155)
- Test: `tests/test_collector_retry.py` (new or extend)

**Interfaces:**
- Produces: (a) `handle()` counts + logs evictions when `_pending` is full; (b) on a 200 body with `rejected`, those events are NOT retired as posted (they re-queue); (c) the 413 sub-batch loop applies the SAME retryable/non-retryable split as the main loop (400 → drop+warn, not re-queue).

- [ ] **Step 1: Write three failing tests** — full-queue eviction increments a drop counter; 200-with-rejected re-queues the rejected events; 413 sub-batch 400 drops.
- [ ] **Step 2: Run, verify FAIL.**
- [ ] **Step 3: Implement** the three fixes.
- [ ] **Step 4: Run, verify PASS.**
- [ ] **Step 5: Commit** `fix(collector): count queue eviction, honor ingest rejected, align 413 sub-batch retry`.

### Task 4: Repo hygiene — dead code, stray docs, version drift

**Files:**
- Delete: `web/src/themes/` (whole dir — confirmed unimported), `web/THEME_COLOR_GUIDE.md`, `web/THEME_MIGRATION_COMPLETED.md`, `web/THEME_MIGRATION_PLAN.md`, `web/THEME_REDESIGN_SUMMARY.md`, `web/THEME_STATUS.md`
- Modify: `pyproject.toml` (0.0.3 → 0.0.18), `web/package.json` (0.0.3 → 0.0.18)
- Test: existing build/tsc must stay green; add no new test (deletion + version align)

- [ ] **Step 1: Verify `themes/` is unimported** (grep) — already confirmed; re-confirm in-blade.
- [ ] **Step 2: Delete** the dead dir + stray docs.
- [ ] **Step 3: Align versions** to 0.0.18.
- [ ] **Step 4: Run** `npx tsc --noEmit && npm run build && pytest` — all green.
- [ ] **Step 5: Commit** `chore: remove dead themes/ + stray THEME docs; align package version to 0.0.18`.

### Task 5: CI

**Files:**
- Create: `.github/workflows/ci.yml`
- Test: the workflow itself (runs the board on push/PR)

**Interfaces:**
- Produces: a GitHub Actions workflow running backend `pytest`, frontend `npx vitest run` + `npx tsc --noEmit` + `npm run build`.

- [ ] **Step 1: Write the workflow** (python + node jobs, uv/pip + npm ci, run the gates).
- [ ] **Step 2: Commit** `ci: add pytest + vitest + tsc + build workflow`.

### Task 6: Comment hygiene

**Files:**
- Modify: `argus/backend/app.py`, `collector/hermes/entry.py`, `web/src/views/*.tsx`, `web/src/themes.ts` — strip "who/when/roy-ruling/blade/knife/vX.Y.Z Task N" archaeology; keep the one-line "why it is this way now".
- Test: none new (comments only); gates must stay green.

- [ ] **Step 1: Grep** the archaeology markers (`Roy`, `裁決`, `blade`, `knife`, `R-DUAL`, `Task \d`, `v0\.0\.\d+`).
- [ ] **Step 2: Rewrite** each hit to a present-tense "why" (or delete); NEVER rewrite CHANGELOG/ADR history (those are records).
- [ ] **Step 3: Run** full gate green.
- [ ] **Step 4: Commit** `docs: strip decision archaeology from code comments, keep the why`.

## Deferred (not in this plan)

- **Query performance** (review point 3) — the review explicitly defers it ("等資料量大了再做 summary 表"). Revisit when data volume warrants.

## Rulings (agent-decided, ledgered; Roy can veto)

- **Ruling: auth = CORS allowlist + Content-Type + Host, no token.** The review's own #1 fix is exactly this; for a local-first tool a localhost allowlist + Host check is the proportionate gate. A shared-token auth is a larger change the review did not ask for. — *cost if wrong: a hostile process ON the localhost could still reach the API (but it already could via any local tool); the browser-based attack the review flagged is fully closed.*
- **Ruling: comment hygiene keeps "why", deletes "who/when".** History lives in CHANGELOG/commit messages/ADRs, not inline. — *cost if wrong: a future reader loses the "why we ruled X" trail — recoverable from git log.*
- **Ruling: version aligns UP to 0.0.18, not 0.0.19.** Roy ruled 留 0.0.18 this session. — *cost if wrong: none, matches the explicit ruling.*

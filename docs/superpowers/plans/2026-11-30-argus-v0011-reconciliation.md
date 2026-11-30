# Argus v0.0.1.1 — Real-Format Reconciliation Plan

> **For agentic workers:** execute via superpowers:subagent-driven-development (per-task implementer + reviewer). Steps use checkbox syntax.

**Goal:** Replace v0.0.1's synthetic-schema guesses with the verified real Hermes persistence format (state.db `sessions` + `messages` tables), clearing every `# UNVERIFIED` tag in `sources._mapping`.

**Spec/baseline:** `docs/ROADMAP.md` §v0.0.1.1. Ground truth: `fixtures/real/probe-report.json` + `fixtures/real/state.db` (READ via `mode=ro` only; `fixtures/real/**` is git-ignored and MUST NOT be imported by any test — tests rebuild equivalent homes synthetically).

**Verified format facts (measured 2026-11-30 against hermes-agent main @ git.14c58b5, Python 3.13):**
- Sessions: `sessions(id TEXT PK, source, parent_session_id → sessions.id FK, started_at REAL, ended_at REAL, end_reason, model, title, message_count, tool_call_count, input_tokens, output_tokens, estimated_cost_usd, archived INTEGER, hidden INTEGER, pinned, cwd, git_branch, ...)`. Top-level runs: `parent_session_id IS NULL AND archived=0 AND hidden=0`, ordered `started_at DESC`. Child sessions: `source='subagent'`, id like `20261130_072840_1d341c`, parent via FK, `end_reason='agent_close'`.
- Transcripts: `messages(id AUTOINCREMENT, session_id FK, role('user'|'assistant'|'tool'|'system'), content TEXT, tool_name TEXT, tool_call_id TEXT, tool_calls TEXT(JSON), timestamp REAL, active, compacted, ...)`. Assistant rows' `tool_calls` = JSON array of `{"id","call_id","type":"function","function":{"name","arguments"(JSON string)}}`; one row may carry MULTIPLE calls. Tool result rows: `role='tool'`, `tool_name=<name>`, `content=<result JSON>`.
- delegate_task result content: `{"results":[{"task_index","status"("completed"|...),"summary","api_calls","duration_seconds","model",...}], ...}`. Goals: from the call's `arguments.tasks[].goal`.
- skill_view call: `function.name='skill_view'`, `function.arguments='{"name": "superpowers:brainstorming"}'`; the marker string appears in args AND in the result content (success payload or not-found error).
- `sessions/*.jsonl` pending-cache files may not exist at all post-flush; `request_dump_*.json` are error dumps. The jsonl read path in `sources` is retired.

## Global Constraints

- Read-only everywhere; `fixtures/real/state.db` opened `mode=ro`; never copied into tests/fixtures tracked paths.
- Trace model gains ONE neutral field: `ToolCall.args: str | None` (first 200 chars of the call's JSON arguments) — methodology-neutral; no other model changes.
- Every `sources._mapping` fact flips from `# UNVERIFIED` to `# VERIFIED@hermes main git.14c58b5 (2026-11-30) probe-report cited`; anything still unproven keeps UNVERIFIED and stays in the README checklist.
- Tests: synthetic real-format homes via conftest builder (new `make_real_format_home`); existing synthetic-format tests are replaced, not kept dual-path (YAGNI).
- Commits: author Roy, trailer `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`, explicit paths.

## Review Focus

- `tool_calls` JSON with multiple calls per row → one ToolCall each, correct names; malformed/None → skip row with warning counter, never crash.
- delegate result JSON missing `results` or malformed → stage status `unknown` (+ warning), never `done`.
- Child linked ONLY via FK (no pool-order guessing left in code — delete that logic).
- `archived=1` / `hidden=1` sessions absent from listings but still resolvable by direct detail id (a linked child IS hidden? verify: no — children are source='subagent' with parent set; they must not appear as top-level runs).
- Empty home (no sessions) and db-with-rows-but-deleted-messages (retention pruned) degrade to honest `unknown` workers.

## Task 1: sources v2 — DB-only reads

**Files:** Modify `argus/sources.py` (major rewrite of row/detail loaders); `tests/conftest.py` (add `make_real_format_home`); replace `tests/test_sources.py` cases; `argus/trace.py` (add `ToolCall.args`); API passthrough needs no change (`to_dict` grows the field).
**Produces:** same public functions (`list_runs`, `get_run_detail`, `UnknownSession`, `iter_jsonl` MAY be deleted if unused — check probe doesn't import it).
**Key contracts:** list rows carry `title` from `sessions.title` (fallback: first user message excerpt), `started_at` REAL iso-normalized at API edge as already; detail: assistant tool_calls rows → ToolCalls (with `args` excerpt); `delegate_task` calls → stages (goal per task_index) linked to child sessions via `parent_session_id` FK; child stage worker filled from child's messages (tools, status: result-JSON `status` first, then `end_reason`, then fail-markers — order now grounded in real fields); main worker status from parent's last-row shape + `end_reason`.
- [ ] Steps: failing tests for each Review-Focus bullet → implement → GREEN → commit `feat: sources read real hermes format`.

## Task 2: adapter on real markers + cost/model fields

**Files:** `argus/adapters/superpowers.py`, `tests/test_superpowers_adapter.py`, `fixtures/synthetic/superpowers_run/` (rebuild in real format via conftest builder), `dashboard/dist/index.js` ONLY if a field name changed (it didn't — except optional cost display: show `estimated_cost_usd`? NO — out of scope, ledger it).
**Key contracts:** detection = regex `superpowers:[\w.-]+` over `ToolCall.args`/`name`, stage goals, summaries (keep, now args-grounded); review-kind from goal text `review|VERDICT` (unchanged); drop any jsonl-era assumptions.
- [ ] Steps: RED (real-format fixture not detected by current adapter? it may already pass — then the new test asserts args-based path specifically: marker ONLY in args) → implement → GREEN → commit `feat: superpowers adapter reads real tool-call args`.

## Task 3: acceptance + docs closeout

**Files:** `tests/test_e2e_real_format.py` (NEW: build real-format superpowers home → API → dev_serve+chromium → dump-dom shows `superpowers` badge + plan_task/review rows), also drawer heading `Tools (N)` -> print `tools_total` (frontend one-liner carried from v0.0.1 parked list). README (strike reconciled checklist items; add version-drift re-probe note: `python3 -m argus.probe ~/.hermes --json > /tmp/probe.json && diff <(jq -S del(._synthetic,errors) ) ...` keep simple), roadmap: mark v0.0.1.1 status; tag `v0.0.1.1` (annotated).
- [ ] Steps: full suite green → E2E render check committed as `docs/evidence/v011-pipeline.png` → README/ROADMAP updates → commit + tag.

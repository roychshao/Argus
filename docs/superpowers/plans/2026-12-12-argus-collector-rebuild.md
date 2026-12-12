# Argus live collector — minimal rebuild (Route B)

**Date:** 2026-12-12 · **Author:** Hermes Agent (for Roy) · **Status:** 開工
**Decision:** Roy 12/12「B」— rebuild a minimal standalone live collector on the
surviving `events.py`/`ingest.py`, NOT fish back the 全砍-deleted collector
(which depended on the deleted 574-line `runtimes_registry` + 605-line
`normalizers/hermes`).

## Goal
A Hermes native plugin that installs into `~/.hermes/plugins/argus-collector/`,
registers observer hooks, maps them to CanonicalEvent, and POSTs them live to
`/ingest`. Standalone (stdlib-only, `python_dependencies: []`).

## Non-goals (cut for minimal — additive later)
- reconciler 對帳臂 (state.db reconciliation)
- spool write-ahead buffer / dead-letter queue
- skeleton tier transform
- artifacts grammar fan-out
- delivery ledger

## Design
- `plugin.yaml` (manifest_version 2, api_version 1, `python_dependencies: []`,
  `config_schema` base_url/profile).
- `__init__.py` exposes `register(ctx)` at PACKAGE level (load-time contract).
- `entry.py` — `register(ctx)` registers exactly the 8 consumed hooks; a
  `Collector` holds an in-memory bounded queue + a daemon push thread; every
  callback is fail-open (never raises to host; logs class name only).
- `mapper.py` — hook→event; run_id = root session via parent-FK walk;
  status tables INLINED (status_map/end_reason_map/fail_markers/args cap);
  `_excerpt` inlined. No argus import.
- `u7.py` — vendored UUIDv7 `new_event_id` (byte-compatible with
  `argus.events.new_event_id`) so the plugin is host-standalone.
- `config.py` — `CollectorConfig` + `from_env()` (ARGUS_COLLECTOR_BASE_URL /
  _PROFILE), env-override seam per native-plugin guide.
- Push: chunk ≤500 / ≤3.5MB, POST `{events, origin:"live"}`, raw_ref
  `raw://live/<uuidv7>`; retryable (0/408/429/5xx) → re-queue + exp backoff
  (1s→60s, full jitter); non-retryable 4xx → drop + warn; 413 → split.

## Hook → event map (8 hooks)
| hook | event(s) |
|---|---|
| on_session_start | run_started |
| on_session_end | run_status (status never defaulted done) |
| on_session_reset | (FK link only, no event) |
| post_llm_call | message(user) + message(assistant) |
| pre_tool_call | tool_call {name, args_excerpt(200)} |
| post_tool_call | tool_result {name, ok tri-state, text_excerpt(400)} |
| subagent_start | worker_spawned {goal_excerpt(500)} |
| subagent_stop | worker_status {status} |

## Verify (sandbox has venv hermes vgit.14c58b5)
1. `hermes plugins validate collector/` + `hermes plugins doctor` (isolated).
2. mapper unit tests: each hook → contract-valid CanonicalEvent (passes
   `CanonicalEvent.from_dict` + /ingest raw_ref/uuid rules).
3. E2E: real backend + plugin in isolated HERMES_HOME + a session → events
   land in /ingest.

## Red lines
- No wire/openapi/RE-PIN/golden/sealed change (collector is an /ingest CLIENT).
- Repo pure 繁中; no simplified chars.
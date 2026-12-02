# Changelog

All versions ship as local annotated tags on branch history (no remote);
detail per blade lives in `docs/ROADMAP.md` and
`docs/superpowers/plans/*-ledger.md`.

## Unreleased — v0.0.6 Task 3: contract amendment (2026-12-02)

**AMENDMENT 2026-12-02 (v0.0.6), OWNER-approved additive** (Roy 12/02:
contract touch limited to additive; no existing consumer, Event Protocol,
or collector contract may break — pinned). Code-before-contract: this
blade ratifies the wire shapes Task 2 already ships; product code zero
diff (the T2 jsonschema test accommodation F-T2-R1 is retired: responses
now validate against the REAL schema, nested `steps`/`hints` content
included).

- `contracts/semantic-pipeline.md` — append-only addendum: §10
  §Recognition (four-state ladder table; UI wording explicitly non-
  contractual per Roy amendment 2; import/live arm asymmetry registered
  as observed fact, not a bug to fix; legacy-NULL read-time fallback,
  never a rewrite), §11 §Derivation (`steps`/`verification_hints` are
  query-time views — not stored, not revision-compared; the ledger-R5
  output shape frozen verbatim; declared evidence never a step; markers
  locate but never establish status; orphan canonicals skipped;
  `unobserved` is a display state), §12 §Revision amendment (comparison
  tuple now `(methodology, dev_activity, recognition)`; original §§1–9
  untouched).
- `contracts/argus.openapi.yaml` — `RunDetail` gains OPTIONAL
  `recognition` (string|null, four-state enum), `steps` (frozen
  derivation-output object), `verification_hints` (array);
  `InterpretationRecord` gains OPTIONAL `recognition`; both `required`
  lists and every other component byte-identical vs BASE — hash-pinned
  in `tests/test_contracts.py` (aggregate digest over all unamended
  components + per-component pins for the protocol/ingest trio).

## v0.0.5 — Hermes Collector Plugin (push) — 2026-12-02

Real-time event push replaces scheduled pulling as the primary Hermes
integration. Implementation complete, awaiting owner approval;
**contracts/, backend product code, web/ and dashboard/ are zero-diff.**

- **Collector plugin** (`collector/`, repo top level, install runbook:
  [`docs/collector-install.md`](docs/collector-install.md)): official
  observer hooks → Event Protocol → `POST /ingest` (origin `live`),
  fail-open wrapper (host never sees a collector exception), dedicated
  push thread, run_id derivation identical to the importer arm.
- **Offline buffer (reliability-spec §5 honored for the first time)**:
  append-only JSONL spool with write-ahead ordering, dead-letter file
  for every non-retryable outcome (incl. rejected-inside-a-200),
  repair-on-open for torn tails, exponential backoff 1s→60s with full
  jitter as the contract-mandated default, restart-resume with seq
  reseed from buffer + db high-water.
- **Reconciler arm (對帳臂)**: `state.db` messages-id cursor +
  sessions content-hash enumeration (catches zero-message child
  sessions); cross-arm dedup via time-free fact signatures (never
  event_id equality); SIGKILL crash convergence proven slot-for-slot
  against the importer terminal; unended-snapshot defer rule keeps the
  live arm's sequence slots (review F-R1).
- **Privacy tiers (R-COL-1)**: `full` (default, same-machine) and
  `skeleton` (opt-in, per-profile) — skeleton pushes structure + the
  fingerprint whitelist channel (tool name + methodology markers
  extracted from args); message/result prose is honestly absent and the
  tier rides every event's `metadata.tier`. Fingerprint survival is
  e2e-proven through the unchanged backend/UI evidence path.
- **Delivered-ledger trim (C2)**: bounded growth — open runs keep every
  line (F-R1 evidence), closed runs keep their last 8, compaction past
  a line trigger; convergence is guarded by cursor+manifest+hash legs,
  so trimming never loses truth.
- **Live e2e latency** (same-machine loop, full-speed hook flow against
  real uvicorn): hook→SSE-visible p50 ≈ 13–28 ms, p95 ≈ 18–38 ms
  (two measured rounds; artifact `.superpowers/sdd-v005/latency.json`).
- **Methodology seam twin**: fake second methodology adapter
  (`tests/fixtures/fakemethodology/`) proves "adding a methodology
  touches no Core" with hash-pinned `interpretation.py`/`storage.py`.
- **Cron-scheduled importer DEPRECATED** (owner ruling 12/02): the
  reconciler arm wins on precision and latency; the one-shot onboarding
  import command remains (runbook §3).
- Tests: 437 pytest + 1 environmental skip (438 collected), 283 vitest,
  tsc/build green. Docker/GX10 **NOT RUN** (sandbox has no daemon;
  checklist `docker/CHECKLIST.md` v0.0.5 section, 0/8, GX10 optional by
  owner ruling).

## Earlier releases

| Tag | Date | Headline |
|---|---|---|
| v0.0.4.1 | 2026-12-01 | typography: identifier truncation system (web-only) |
| v0.0.4 | 2026-12-01 | extensibility hardening: registry seams, `/stats`, demo generator |
| v0.0.3.2 | 2026-12-01 | SQLite read-path concurrency, Warm Gruvbox design system |
| v0.0.3.1 | 2026-12-01 | audit-driven fixes (S2 loopback bind, masking) |
| v0.0.3 | 2026-11-30 | standalone backend + dashboard, SSE, docker |
| v0.0.2 | 2026-11-30 | contracts layer (no runtime change) |
| v0.0.1.1 / v0.0.1 | 2026-11-30 | Hermes plugin: real-format replay |

(v0.0.2.1 was a reconciliation release without its own tag — see the
`2026-11-30-argus-v0021-v003` plan/ledger pair.)

See `docs/ROADMAP.md` for the full per-version narrative.

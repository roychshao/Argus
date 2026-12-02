# Changelog

All versions ship as local annotated tags on branch history (no remote);
detail per blade lives in `docs/ROADMAP.md` and
`docs/superpowers/plans/*-ledger.md`.

## v0.0.6 — Methodology Observability Deepening — 2026-12-03

Superpowers runs open as a drawn workflow (cockpit rail: phase nodes,
status dual-coding, rework arcs, delegation dots, per-node evidence
drawer); unrecognized runs are honestly SPLIT into
`unrecognized` / `insufficient-evidence` / `unknown` — all four
recognition states derived from canonical events only (no guessing, no
confidence — ADR-0002). Implementation complete, awaiting owner
approval. Version plan (Roy amendment 3, 12/02): Artifact Intelligence
moved intact to **v0.0.7**, Advanced Observability deferred to
**v0.0.8**; roadmap otherwise unreordered.

- **Steps derivation** (`argus/adapters/superpowers.py` WORKFLOW
  descriptor — the 15-skill inventory table-pinned — plus new pure
  module `argus/steps.py`): phases/instances/spans/order-notes derived
  **query-time** from the run's canonical events and the same-pass raw
  full-text fingerprint sweep — never read from the interpretation
  record, so markers arriving AFTER the last record append stay visible
  (builder-check #6; e2e-proven: instances grow while
  interpretation_id stays identical). Phase status is judged ONLY by
  run/worker status events — a marker locates, never completes
  (Roy correction 1); the fold order sends interrupted/timed_out/
  ambiguous to `unknown`: **interrupted is not done** (review
  F-T1-R1). Skipped phases read 「未觀察到」 (observed-absence),
  repeats 「第 N 次觀察」, rework 「順序回收」 — no compliance, no
  cause claimed (ADR-0002).
- **Contract amendment 2026-12-02 (ledger-R5 freeze, OWNER-approved
  additive)** — landed by the T3 blade, ratified here: (a)
  `contracts/semantic-pipeline.md` append-only §§10–13 (§Recognition
  four-state ladder, UI wording explicitly non-contractual per Roy
  amendment 2, import/live arm asymmetry registered as observed fact,
  legacy-NULL read-time fallback never a rewrite; §Derivation —
  steps/hints are query-time views, not stored, not revision-compared,
  the ledger-R5 output shape frozen verbatim, declared evidence never
  a step, markers locate but never establish status, `unobserved` is a
  display state; §Revision amendment — comparison tuple now
  `(methodology, dev_activity, recognition)`, original §§1–9
  untouched); (b) `contracts/argus.openapi.yaml` RunDetail gains
  OPTIONAL `recognition`/`steps`/`verification_hints`,
  InterpretationRecord gains OPTIONAL `recognition` — both `required`
  lists byte-identical vs BASE, every other component hash-pinned in
  `tests/test_contracts.py` (aggregate digest + protocol/ingest trio
  pins). The T2 test-only validation accommodation (F-T2-R1) is
  RETIRED at this landing point: wire responses validate against the
  REAL schema, and nested strictness is pinned BEHAVIOURALLY at all
  four frozen sites (F-T3-R3 carried fix — each site's
  `additionalProperties` flip mutation kills exactly its own test,
  1:1 proven).
- **Verification hints** (§5.3): deterministic raw-text regexes
  (`test-observed` / `vcs-observed`) ride the same sweep, associate
  into phase spans by ts, and cite only the events' verbatim `ok`
  booleans — no exit-code parsing, no pass/fail claims. The TEST/VCS
  activity-taxonomy mapping stays honestly vacant in the hermes map
  (command-text parsing must not enter runtime vocabularies);
  `hermes.toml`, the four contract files, collector/ and the
  fact-stream DDL are ZERO diff (red-line pinned).
- **`recognition` column**: interpretation table +1 (idempotent
  ALTER-then-ensure migration; legacy-NULL rows surface via read-time
  derivation, never a rewrite). The import/live arm asymmetry (an
  interrupted run reads `unrecognized` via the folded history door,
  `insufficient-evidence` via live) is registered in the contract
  addendum, not a bug to fix.
- **Web: methodology-specific split (R6 redesign)**: recognized
  superpowers runs render the owner-approved cockpit rail ("draw the
  workflow, not list it") — horizontal phase rail with shape-coded
  glyphs + status words, dotted rework arc, bootstrap dashed
  pre-node, connector-grammar legend, right drawer (instance timeline,
  verification strip, evidence drill to raw), everything else demoted
  to hairline fold rows; <640px becomes a vertical spine, drawer
  below-rail <1280px (pure CSS, zero JS width branching). All other
  runs keep the generic view + paged 事件流 + honest artifact
  empty-state. In-app href-hash jumps are extinct (F-T4-R1: the hash
  router proved to unmount the view — worker attribution is now a
  button driving `details.open` + `scrollIntoView`, e2e
  regression-pinned). The generic zone-5 card tells the version-gating
  truth instead of blaming the source (F-T4-R2 carried copy).
  Design-system discipline preserved: tokens single-source,
  `methodologyTone` sole table, state never color-only, 40px floors.
- **Release label**: product version 0.0.6 (sidebar InstanceInfo +
  FastAPI app.version + test pin; `contract_version` stays "0.0.3" —
  additive read-model amendment, feature-probe discovery per ADR-0004;
  openapi info.version untouched at "0.0.2" — three-for-three check,
  R-T4-1 lesson).
- **e2e**: `.superpowers/sdd-v006/e2e_v006.py` — seed-door inventory,
  wire/DOM structural split (sp-rail 1/0 vs events-page 0/1), node
  glyph↔wire-status per-node comparison, drawer single-line timestamp
  geometry, anchor regression, the live
  insufficient→unrecognized→recognized transition with the
  record-staleness nail, empty-db companion shot, five viewports ×
  both arms zero h-overflow (one real find fixed en route: edge-node
  skill-chip popover spilled the scroll box at all desktop widths —
  clamped in CSS, F-T5-R1). Two consecutive green rounds.
  RunDetail-with-steps GET latency: **p50 1.4–2.8 ms / p95 2.4–3.6 ms**
  (N=20, seeded store; `.superpowers/sdd-v006/latency-v006.json` —
  v0.0.5's latency.json measured the hook→SSE pipe, a different
  quantity; no >10× flag).
- Tests: **545 pytest + 1 environmental skip**, **332 vitest**,
  tsc/build green, e2e green ×2. Docker/GX10 **NOT RUN** (sandbox has
  no daemon; checklist `docker/CHECKLIST.md` v0.0.6 section, 0/5 —
  the v0.0.5 0/8 list remains open and is not claimed closed here).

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

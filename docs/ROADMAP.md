# Argus — Product Roadmap (v3, 2026-11-30, Roy's 2nd revision)

> This file is the baseline for the Argus development plan, task breakdown, and architecture decisions, superseding the same-day v2.
> Before adjusting version order or scope, you must explain the reason and get Roy's confirmation.
> ⚠️ Everything except the "✅ Done" markers is planned, not necessarily implemented or approved.
> Rule: when this instruction conflicts with the v0.0.1 original Design doc, v0.0.1/v0.0.1.1 defer to the original approved scope; the new architecture direction applies from v0.0.2 onward.

## Product Positioning

Argus is a **Standalone, Local-first, Agent-Agnostic Observability Platform**: it observes, understands, and replays how AI Agents complete software work; it is not bound to a single Agent Runtime, nor to a single development methodology. Argus is not Mission Control, nor is it an Agent Control Plane.

## Product Composition and Responsibility Split

| Component | Responsibility | Explicitly Not Done |
|---|---|---|
| **1. Agent Integrations** | Plugin/Hook/Adapter installed in the Agent environment: capture events → convert to Argus Event Protocol → send to the Ingestion Endpoint; Offline Buffer+Retry when needed | Half of the Collector System (combined with 2, see Principle 1); does not do storage or normalization |
| **2. Ingestion Layer** (inside Backend) | Receive/validate events, Event ID and Idempotency, buffering and reliable writes, ordering metadata, **preserve Raw Events** | Does not interpret methodology |
| **3. Processing & Semantic Layer** | Runtime Normalization (Hermes/Claude Code/Codex native semantics → Canonical) + Methodology Interpretation (Superpowers/Kanban/… → Stage semantics; interpretation outputs go into the Interpretation Store, not into the fact stream — ADR-0001) | Does not fabricate semantics the source does not have |
| **4. Argus Core** | Canonical Trace Model (Run→Stage→Worker→Event/Activity→Artifact), Storage, Query API; preserves source_runtime/native_id/native_type/timestamp/raw_reference/metadata/provenance | Does not erase runtime-specific metadata |
| **5. Datasource-driven Dashboard** | Connects to Argus Backend via the **Datasource Registry** (Name/Endpoint/Connection type/Auth/Status); one Dashboard can connect to multiple Argus Instances (local/LAN/remote) | **Does not directly read any Agent Runtime raw data** |

**The Integration Contract is unified, but the install mechanism is not required to be consistent** — each Runtime may use a Plugin, Hook, Session Log, or other means.

## Architecture Principles

1. **Collector System = the collective term for Integration + Ingestion** (terminology finalized 12/01, no new third component added): the two responsibilities remain distinct — Integration captures and sends (installed on the Agent side), Ingestion receives and processes (HTTP `POST /ingest` = **the receiving endpoint provided by Argus Server**, or CLI batch, same storage model).
2. Runtime and Methodology are two separated axes (Normalizer ≠ Adapter); missing semantics are not force-mapped.
3. **Raw Events and Canonical Data are stored separately**: Parser upgrades can re-parse history, debug, replay, and be migration-compatible.
4. **Historical Import and Live Ingestion coexist**; both paths import into the same Canonical Trace Model and Query API.
5. Local-first and reliability: Offline Buffer, Retry with Backoff, Idempotency, ordering metadata; the Backend can collect independently without a Dashboard.
6. Read-only observability; steer/stop/restart are not on the roadmap.
7. Borrow OpenTelemetry's layering and pipeline concepts, **but do not implement OTLP** — first define the Event Protocol with Argus semantics, evaluate OTLP compatibility later; do not introduce complexity just to imitate OTel.
8. Gradual migration; do not rewrite stable code for new technology.
9. Unrecognized methodology still goes through the generic Run/Event view; data does not disappear and is not misclassified.

## Current Stage

**Current = v0.0.1→v0.0.10 all ✅ (12/06 approved 0.8/8.1; 12/07 approved 0.9/0.10 — tags landed by the controller; earlier v0.0.6/6.1 12/03, v0.0.7/7.1 12/04 personally approved)** (v0.0.7 board: 614 pytest + 1 skip / 417 vitest, e2e_v006 (after flipping) + e2e_v007 all green. v0.0.6 = methodology observability deepening: step-level / three-state / cockpit-rail / verification clues; v0.0.6.1 = datasource quick-switch + read-side narrow CORS; v0.0.7.1 = Superpowers observability deepening: ambiguous 5th state / verification derivation v2 / graded relations / four-badge UI / analytics + e2e_v0071 (DoD 10 items) all green, board: 734 pytest + 1 skip / 495 vitest). See the per-version sections under the version roadmap below for details (v0.0.1→v0.0.7 all ✅). (See the "Development Management Requirements" insert-version entries for details); v0.0.9/v0.0.10 are both approved and delivered (delivery report + combined report at `docs/evidence/argus-v009-010-combined-report.pdf`) — no pending mainline currently, the next version is decided by Roy. **Open (non-sandbox)**: `docker/CHECKLIST.md` v0.0.3.2/v0.0.4/v0.0.5/v0.0.6/v0.0.7/v0.0.7.1/v0.0.8/v0.0.8.1/v0.0.9/v0.0.10 ten sections all NOT RUN = Roy host actions.

## Version Roadmap

### v0.0.1 — Hermes Replay MVP ✅ Done

- **Goals**: minimal viable Hermes history replay.
- **Scope** (original approved scope, not expanded): read Hermes state.db + sessions JSONL; Run→Stage→Worker→Artifact model; Superpowers Adapter; Replay; Hermes Dashboard Plugin; basic test docs.
- **Deliverables**: `argus/` (trace/probe/sources/adapters), `dashboard/`, tests, packaging.
- **Dependencies**: none.
- **Acceptance (achieved)**: synthetic superpowers run renders end-to-end; read-only safe.
- Note: after verification, the authority for transcripts is the DB `messages` table (JSONL is only a cache) — fixed in v0.0.1.1, do not retroactively rewrite this version's scope.

### v0.0.1.1 — Real Data Validation ✅ Done

- **Goals**: real-format reconciliation, clear schema assumptions.
- **Scope**: 2–3 real sessions to validate the Parser (achieved by building a real Hermes in the sandbox); delegate/child/tool-call reconstruction verification; fix constants; stable fixtures + regression tests; presentation of incomplete/pruned/interrupted data; confirm Historical Import data boundaries (= the four README § Still UNVERIFIED items + truncation/isolation discipline, already recorded in the ledger).
- **Acceptance (achieved)**: real-format e2e + mutation bidirectional proof; 71 green.
- **Leftover**: four UNVERIFIED open items → to be closed in the v0.0.2/v0.0.3 contract and storage design.

### v0.0.2 — Core & Integration Architecture ✅ Done (2026-11-30, Roy approved Event Protocol + Ingestion API)

- **Goals**: **finalize first** the interfaces and data contracts of the "six-stage pipeline", without requiring implementation of all Runtimes.
- **Dependencies**: v0.0.1.1 ✅.
- **Scope**:
  - Extract the Argus Core boundary (existing sources/adapters code relocated, behavior unchanged).
  - Define: **Agent Integration Contract, Argus Event Protocol, Ingestion API Contract, Runtime Normalizer Interface, Methodology Adapter Interface, Canonical Event/Trace Schema, Raw/Canonical storage strategy, Historical+Live coexistence, Datasource/Backend API Contract**.
  - **Specs** for Event ID, Idempotency, Ordering, Retry, Offline Buffer (implementation in v0.0.3).
  - Architecturally separate Hermes-specific parsing and methodology interpretation (Normalizer vs Adapter).
  - Keep the existing Hermes Plugin as a compatibility entry point.
- **Deliverables**: architecture design doc, Event Schema doc, Integration/Normalizer/Adapter interface code skeletons, API contract (format = OpenAPI, Roy finalized 11/30; event schema embeds components/schemas), data flow and component responsibility diagram, contract tests.
- **Acceptance Criteria**:
  1. One doc that lets someone unfamiliar with Argus correctly implement a new Runtime Integration.
  2. Contract tests: existing Hermes replay data round-trips through the new Event Protocol (raw→canonical→query) without losing semantics.
  3. All existing tests green (refactor is relocation only, zero behavior change).
  4. The four leftover UNVERIFIED items each filed to a clear contract entry (resolved or marked as a v0.0.3 prerequisite).
- **Exit Criteria**: Roy approves the two contracts, Event Protocol and Ingestion API.

### v0.0.2.1 — Semantic-Pipeline Contracts Addendum (depends on v0.0.2 ✅; insertion reason in docs/adr/0001–0004)

- **Goals**: fill in the semantic-pipeline contracts not covered by v0.0.2 — Activity Taxonomy, Workflow Detection/Resolution, Methodology Interpretation and interpretation records; fix the three contract conflicts C1–C3 from the calibration report. **Spec-only, zero behavior change, do not touch the existing four files under contracts/** (modifying existing contracts is in-blade work for this version).
- **Scope**:
  - Add `contracts/semantic-pipeline.md`: evidence model (fingerprint|declared, no confidence score), interpretation record schema (ADR-0001 field table), full judgment-text rules (ADR-0002 §6).
  - Add `contracts/activity-taxonomy.md`: standard activity vocabulary and the storage location for tool_call→activity mapping (ADR-0003 §4; core schema does not collect methodology-specific proper nouns).
  - Minimal openapi revision: open up the `methodology` enum, rewrite `stage_marker` description, `InstanceInfo.capabilities.contract_version` (ADR-0003/0004).
  - ADR-0003 §5 display-profile field definitions (UI implementation not in this version).
- **Deliverables**: two new contracts, openapi revision diff, updated Contract Gap Matrix (3.2/3.3 with no Missing leftovers), contract tests update.
- **Acceptance**: existing 142+ tests green; Gap Matrix re-verified; backward compatible (approved value semantics unchanged, only relaxed not tightened).
- **Exit Criteria**: Roy approves `semantic-pipeline.md` and `activity-taxonomy.md`.

### v0.0.3 — Standalone Argus Backend & Dashboard (depends on v0.0.2.1)

- **Goals**: Argus can start independently, no longer depending on Hermes Web Server/SDK.
- **Backend**: standalone Ingestion API (implementation of the v0.0.2 contract: validation/dedup/error handling), Raw Event Storage, Canonical Trace Storage, **Interpretation Store (interpretation records + revision chain, ADR-0001)**, Query API, Historical Import pipeline (**including full judgment-text rule implementation**: fingerprint match looks up full text via raw_ref, clearing the goal 500-char truncation debt — ADR-0002 §6).
- **Dashboard**: standalone Web UI; **Datasource Registry** (add/edit/remove/test connection); Project/Run browsing; Runtime filter; Trace/Worker/Artifact view; mobile-friendly responsive.
- **Deployment**: Local-first; Docker Compose; Backend collects independently without a Dashboard; Hermes Plugin demoted to an optional compatibility entry.
- **Proposed tech selection (not finalized)**: FastAPI / React+TS / Tailwind+shadcn-ui / SQLite / SSE.
- **Acceptance**: on a machine without Hermes installed, `docker compose up` → a run imported via Hermes Historical Import can be fully replayed; events received via the Ingestion API can be viewed live (SSE); when the Datasource disconnects the UI honestly degrades; **a run first judged unrecognized, when clear evidence is later obtained, can be replayed and the recognition history is visible (revision chain, ADR-0001)**.

### v0.0.3.1 — Audit Fixes + UI Information Architecture Upgrade (depends on v0.0.3 ✅; 2026-12-01)

- **Goals**: fix the confirmed items from the v0.0.3 audit (pagination cursor correctness, 405 error semantics, error message does not echo back input, display redaction), complete the three-page UI information architecture revamp (Runs list / Run detail / **Datasources page**) on a design-tokens foundation, and land the Docker binding default convergence (S2).
- **Scope amendment (OWNER-approved contract touch, the only one)**: `RunSummary` adds an **optional** `runtime` field (additive, wire-compatible, Roy 12/01 "add" → T6a `f81879f`); the other four contract files + semantic-pipeline + activity-taxonomy + openapi other parts have zero character changes.
- **UI**: all three pages follow the "color + text dual-coding / no large-area blue or cream-yellow / missing data shown as Not available" discipline; time format follows the user's system locale (Roy 12/01 steer, international users); nav bar "Datasources"; runtime chip placed first on the second row of the list (comma list shown verbatim).
- **Docker live NOT RUN**: this version's sandbox has no daemon — S2 (`127.0.0.1:8230:8230` binding) and CHECKLIST annotations are config/manual-review artifacts, **no GX10 live verification done**; together with R-D1 to be closed on the Roy host.
- **Acceptance**: 286 pytest + 80 vitest green; old `o:` offset cursor HTTP walkthrough compatible (can open, will terminate, no duplicates no omissions); contract/plugin lineage tests untouched (zero waves); screenshot vision check (1280/420) passed.
- **Exit Criteria**: Roy approves this version's delivery (tag `v0.0.3.1`).

### v0.0.3.2 — Blade: T1–T6 Concurrency Fixes + Masking Corpus + Warm Gruvbox (depends on v0.0.3.1; 2026-12-01)

- **Goals**: land SQLite read-path concurrency safety (clearing the v0.0.4 prerequisite debt), bidirectionally pin the masking regression corpus, fully move the UI onto the Warm Gruvbox design system (design spec §3 is the only color table), finalize Adapter naming.
- **✅ Done**:
  - Concurrency fixes (`a9daafc`/`6e31a4a`): all `_con` read points locked + busy_timeout + on busy, rollback inside the lock then retry; BASE 8x200 concurrency pressure reproduces 500 rate http 14.5%/raw 4.6% → after fix **0%/0%** (cross-process real race test on record); pytest baseline 286→299.
  - Masking regression corpus (`034db35`): positive/negative bidirectional corpus + display-path static audit (allow-list matches per expression, T6 tightened); mask-first-then-truncate holds on both args/evidence sides.
  - Warm Gruvbox tokens (`8b629b4`) + `docs/design-system.md`; T4 shell (dark sidebar + runs table + master-detail ≥1280px), T5 detail/datasource adaptation + all v0.0.3.1 transitional aliases retired.
  - T6 wrap-up: chip adaptation (td right-edge clipping fix, base-vs-head pixel evidence), 768–1023 band switched to topnav (content column ≥640px measured), 7 dead colors removed from tailwind config, directive §7 full flow 1–12 E2E scripted (`.superpowers/sdd-v0032/e2e_v0032.py`, live app + chromium).
  - Five viewports (1280/1024/768/420/360) zero horizontal overflow (per-viewport scrollWidth assertion + screenshot evidence); 256 vitest / 299 pytest / tsc / build all green.
  - **Naming finalized**: methodology interpretation component = **Methodology Adapter** (finalized in `docs/architecture.md`, 12/01 Roy).
- **❌ Not done (honestly declared this version)**:
  - **Docker/GX10 live NOT RUN**: sandbox has no daemon — `docker/CHECKLIST.md` v0.0.3.2 follow-up verification list is only **produced not executed**, to be closed together on the Roy host (continuing the v0.0.3.1 R-D series).
  - Screenshot naked-eye vision recheck only at the T5 round endpoint degraded (replaced with element-sweep + PIL measurement and honestly declared); T6 round endpoint restored, 7/7 screenshots all went through real vision recheck.
- **⏭ Deferred**:
  - Stats cards / aggregation endpoints (Roy F1 decided: do in v0.0.4 when there is real data).
  - Pagination of `iter_raw` snapshot under lock (bounding lock-hold time) → v0.0.4.
  - Methodology Adapter second one (the 12/01-named implementation belongs to v0.0.5).
- **Acceptance**: e2e_v0032.py 12/12 PASS; offset cursor compatibility walkthrough no regression; contracts/ zero diff vs the v0.0.3.1 branch (`19b9a13`).
- **Exit Criteria**: Roy approves this version's delivery (tag `v0.0.3.2`).

### v0.0.4 — Extensibility Hardening (depends on v0.0.3) [OWNER 12/01 reroute: original Multi-Runtime implementation deferred]

- **Progress (12/02)**: T1–T5 all done — **implementation done, awaiting approval** (tag `v0.0.4`; 339 pytest + 1 environmental skip (340 collected) + 270 vitest; tsc/build green; **Docker/GX10 live NOT RUN**). Demo usage see README "Demo dataset generator (v0.0.4 T4)" section.
- **Reroute reason (OWNER directive)**: do not add Claude Code/Codex/other agents for now; this version only **ensures existing code is easy to extend** (seams exist and are test-proven), real multi-runtime docking scheduled later. The original Scope is kept item-by-item below under "Deferred", not deleted.
- **This version's Goals**: turn "hooking a new runtime should not touch the core" from a claim into a **testable guarantee**; keep Hermes runtime + superpowers/unrecognized as the only operating status quo.
- **✅ Delivered (T1–T5, 12/02)**:
  - **T1 RuntimeRegistry consolidation**: single dispatch point + import-direction lint (AST 6 tests, incl. positive control); throwaway fake runtime walks the full pipeline, **zero core diff proven by storage.py/app.py BASE-hash pin** (mutation blade all RED; the pin's subsequent legitimate updates are re-pinned by the touching task per its comment — T3=/stats route, T5=release-label description line). The CLI having no `--runtime` flag (hermes-only) fact is documented.
  - **T2 `iter_raw` chunking**: bound lock-hold — 250k baseline single-shot read reader-wait 1.4–2.1s → chunked max 13.5ms; order-identity byte-proof + 40-combination mutation. raw_id keyset (not rowid) deviation justified by measurement.
  - **T3 `GET /api/v1/stats`**: additive contract amendment (OWNER 12/01; contracts/ diff only the /stats endpoint + StatsResponse schema, required fields/Event Protocol/SSE events zero change); by_status four buckets + **sum==runs honest law** (R-T3-1 footnoted); interpretation chain only takes latest.
  - **T4 demo generator + stats cards**: `python -m argus.demo seed` enters the store via the **front door** (full replay all duplicate, zero rewrite); each event's provenance verifiable to the generator file; banner driven **solely** by the `synthetic_datasets` field; UI stats cards have zero hard-coded counts (anti-constant pin); the product never auto-seeds (F1 ruling 12/02; Roy-facing screenshots always manual seed + empty-store honest contrast).
  - **T5 release label (F4 blade close)**: sidebar shows **product version `v0.0.4`** (Dashboard reads `InstanceInfo.version` — query.py's RELEASE/CONTRACT constants already diverged); `capabilities.contract_version` keeps **contract identity `0.0.3`** — additive /stats discovered by clients via 404 feature-probe (ADR-0004 §Decision.4 + openapi /stats section OWNER ruling), no need and should not bump the contract key.
- **This version's Acceptance**: ✅ fake second-runtime fixture walks the pipeline, passes with zero Core diff (achieved, see above); e2e_v004.py **16/16 PASS** (v0.0.3.2 flow 1–12 kept as-is + step 13 release label/14 stats truth table (DOM==API, demo-seeded)/15 empty-store true 0 contrast/16 five viewports reshoot). "Three Runtimes same Dashboard filterable view" together with interrupted-session multi-source acceptance moved to deferred items.
- **❌ Docker/GX10 live NOT RUN**: sandbox has no daemon — `docker/CHECKLIST.md` v0.0.4 list **produced not executed**, to be closed together on the Roy host.
- **⏭ Deferred (original v0.0.4 Scope, OWNER 12/01 reroute, not deleted)**: Claude Code/Codex real Integration, cross-source run/session identity mapping, worker/subagent cross-runtime relations, artifact refs multi-source, per-Runtime install/upgrade docs — **activation conditions are ready**: seams proven to exist via T1 fake runtime, `docs/runtime-integration-guide.md` runbook on file, what awaits docking is only the source itself; by priority Hermes → Claude Code → Codex.
- **Principle**: semantics a Runtime does not have are honestly missing, not force-mapped into the same concept (this version validates with a fake fixture that this principle can be caught).
- **Base fix**: SQLite read-path concurrency safety — **done in v0.0.3.2** (all reads locked + busy retry; BASE 8x200 concurrency 500 rate 14.5%→0%, see v0.0.3.2 section), v0.0.4 benefits directly, no longer prerequisite debt; T2 further bounds lock-hold time.
- **Exit Criteria**: Roy approves this version's delivery (tag `v0.0.4`, on the local repo — no remote).

### v0.0.4.1 — Text Wrapping Layout Fix (depends on v0.0.4; 2026-12-02) [Roy 12/02 ruling: identifiers auto-wrapped look ugly, too long must truncate + ...]

- **Progress (12/02)**: T1–T2 done — **implementation done, awaiting approval** (tag `v0.0.4.1`; pytest **339+1 environmental skip unchanged — zero backend/contracts diff** proven by git diff; 283 vitest; tsc/build green). Only touches `web/src/**` + wrap-up docs.
- **✅ Delivered**:
  - **Site-wide truncation system (T1)**: `.truncate-1`/`.clamp-2` utility classes into theme.css (recipe see `docs/design-system.md` §2); runtime/methodology/declared names, run_id, worker session, endpoint URL, in-row chip, legend, card title (clamp-2) all **single-line truncate + ellipsis**, full value brought back by `title` (run_id also keeps CopyButton 40px touch target); status dot never shrinks. **Inventory proof: identifier-break lines 51→0** (live probe per viewport); static scan measures both directions pinning "identifier container forbids break-words/all" (stuffing back RED, deleting content exemption also RED); `e2e_v0041_t1.py` six viewports (360–1600) × four flows PASS — zero horizontal overflow anchors undying, zero multi-line identifiers, zero missing title; before/after contrast screenshots went through vision recheck.
  - **Boundary fix (T2, audit F-1 Roy ruling)**: truncation/wrapping boundary based on **value shape** (no-whitespace token→truncate; free text→wrap), **no longer by evidence channel** — InterpretationPanel fingerprint evidence value switched to the same `.truncate-1`+title as declared value, wrapping only kept in the expanded payload `pre` (allowlist synchronously tightened); single-line ellipsis proven by DOM + pixels (right-edge 14px band inner diffs, outer 0) + vision triple evidence.
- **❌ Not done**: none (this blade has no deferred items).
- **⏭ Docker/GX10**: **NOT RUN** — pure web layout blade, deployment side zero change, verification **follows `docker/CHECKLIST.md` v0.0.4 list**, not re-listed.
- **Exit Criteria**: Roy approves this version's delivery (tag `v0.0.4.1`, on the local repo — no remote).

### v0.0.5 — Methodology Extensibility (depends on v0.0.4) [OWNER 12/01 reroute: do not add methodology, only solidify status quo + expansion seam]

- **Reroute reason (OWNER directive)**: up to v1.0.0, base everything on **hermes runtime + superpowers/unrecognized**, do not implement Kanban-based or other second methodology; this version only needs to ensure the "add methodology without touching Core" seam holds.
- **This version's Scope (12/02 OWNER add-on, mainline)**:
  - **Hermes Collector Plugin (push)**: upgrade the current scheduled importer into a resident plugin installed in the Hermes environment — events converted to Event Protocol on generation, POST /ingest push, with offline buffer + retry (reliability-spec existing obligation, fulfilled for the first time); importer kept as the historical backfill path (dual-door discipline unchanged).
  - Methodology expansion seam (original 12/01 reroute content): superpowers adapter kept as-is (the only operating Methodology Adapter); without decisive evidence always `unrecognized` (ADR-0002, achieved). A throwaway "fake second methodology" adapter fixture proves adding a methodology only needs adding an adapter + fingerprint-table entry, zero Core diff (removed after verification). Each methodology's own profile-presentation mechanism (profile field = ADR-0003 §5) kept in code, not activated unless a new methodology is hooked.
- **Progress (12/02) — T1–T4 all done, implementation done awaiting approval** (tag `v0.0.5`; 437 pytest + 1 environmental skip (438 collected) + 283 vitest; tsc/build green; **contracts/, backend product code, web/, dashboard/ zero diff throughout**). ✅ Details:
  - **T1** plugin skeleton + 8 hooks→Event Protocol mapping + same-machine push loop (real backend) + fail-open eight-hook injection — `collector/` (new directory, repo top level).
  - **T2** spool hardening: reliability-spec §5 fulfilled item-by-item — dead-letter, repair-on-open, exponential backoff 1s→60s + **full jitter contract MUST be product default** (R-T2-1), restart-resume, 413/count/bytes triple batch-split, disk-full rollback.
  - **T3** reconciler reconciliation arm: messages.id cursor + sessions content-hash enumeration dual legs (F-4 zero-message child session gap-fill), fact-sig cross-arm dedup (not event_id equality — Q4), SIGKILL crash convergence identity (48=42+6+0, slot-exact == importer terminal state), F-R1 yield rule (ledger live-origin evidence indefinitely defers unended snapshots). Verification home ground = sandbox's own Hermes (anchor table in task-3-report; design "0 runs" premise overturned by board measurement).
  - **T4** distribution runbook (`docs/collector-install.md`: wal hung as CHECKLIST first item, day-1 conflict wave + boundary table, F-R3 write order, cron-scheduled import **DEPRECATED** + one-shot onboarding kept), privacy tier switch (`collector/skeleton.py`, full default per-profile; **fingerprint channel survival e2e proven** — skeleton run's superpowers badge and fingerprint evidence enter the panel as usual, text honestly absent, backend zero change), delivered-ledger bounding (C2: unended runs keep all / ended keep last 8), live e2e latency measurement (same-machine loop hook→SSE **p50≈13–28ms / p95≈18–38ms**, two measured rounds; `latency.json` persisted), methodology symmetry supplementary test (`tests/test_extensibility_fake_methodology.py` + `fixtures/fakemethodology/` — the v0.0.4 T-symmetry contrast item for "add methodology without touching Core", Core file hash pinned proof).
- **❌ Not done (honest list)**: **GX10/Docker all NOT RUN** — `docker/CHECKLIST.md` v0.0.5 list **0/8** (wal first item, F-R3 write order, live-file concurrency U6, sessions UPDATE form U7…) awaiting Roy host execution; **U6 sandbox live concurrency unproven** (no local Hermes currently writing state.db, covered semantics with frozen snapshot + synthetic same-format home + in-process dual connection); U1–U4/U5 plugin-side on-host contrast unresolved; multi-datasource aggregation not started (next item).
- **⏭ Deferred (original v0.0.5 Scope, not deleted)**: Kanban-based workflow semantics, native/unstructured auto-presentation — activate when OWNER decides to include a second methodology.
- **⏭ Still planned (not deleted)**: Multi-Datasource / Multi-Instance aggregation — see next item, v0.0.5 scope clearly does not include it (12/02 OWNER add-on mainline is collector plugin).
- **Acceptance**: superpowers run correctly labeled, rest unrecognized go through generic Run/Event view with complete data; fake fixture proves adding methodology does not change Core — **achieved** (`test_extensibility_fake_methodology.py`); collector-side Acceptance (buffer honest chain, dual-arm idempotent merge, fail-open host-insensitive, skeleton fingerprint survival, latency has numbers) proven item-by-item with fault injection + chaos + live e2e (reports T1–T4).
- **Multi-Datasource / Multi-Instance (12/01 addendum)**: cross-Argus-Instance aggregation browsing planned (Registry already supports multi-entry registration and switching — v0.0.3; aggregation view only starts "implementation" in this section, current status honestly marked Planned, not assuming it exists).
- **Exit Criteria**: Roy approves this version's delivery (tag `v0.0.5`, on the local repo — no remote; whether the GX10 list is closed on host does not block this tag, per the 12/02 "GX10 turned optional" ruling).

### v0.0.6 — Methodology Observability Deepening (depends on v0.0.5) [✅ Done — Roy 12/03 personally approved, tag `v0.0.6`]

- **Version sequencing (Roy 12/02 correction 3)**: this version = "methodology observability deepening"; original v0.0.6 **Artifact Intelligence moved intact to v0.0.7** (content zero change, only section title and reference number moved); **Advanced Observability pushed to v0.0.8 because a slot was squeezed** (also only title moved) — the rest of the Roadmap zero reordering.
- **This version's Scope (Roy written directive four key points, design §2)**: ① superpowers **step-level observation** — 15 skills workflow descriptor, phases status/time/instances/evidence, skipped = **not observed** (observed-absence), retry = **Nth observation**, rework = **order recovery**, Subagent Delegation attribution; **phase completion claims only supported by run/worker status events, skill names never constitute completion evidence**; ② **three-state honest distinction** unrecognized/insufficient-evidence/unknown (all from fact-stream verifiable events, no guessing, no confidence — ADR-0002); ③ **methodology-specific UI split** — superpowers run goes through cockpit-rail workflow diagram (R6: "draw it, not list it"), rest go through generic Trace/Events/artifact honest empty state — **structural-level difference**, e2e DOM assertion; ④ **Outcome/Verification clues** — raw full-text deterministic regex (test-observed/vcs-observed) attributed to phase span, success/failure only cites event `ok` raw value, does not parse exit-code.
- **Progress (12/02–12/03) — T1–T5 all done**: baseline 437 → **545 pytest + 1 environmental skip**; vitest 289 → **332**; tsc/build green; **collector/, Event Protocol, Ingestion, Raw/Canonical DDL, contracts four files + reliability + storage-policy + activity-taxonomy zero diff throughout** (red-line test pinned) — contract touchpoints only semantic-pipeline §10–§13 addendum sections + openapi read-model additive fields (all optional, existing required zero change, Roy 12/02 approved). ✅ Details:
  - **T1** `adapters/superpowers.py` WORKFLOW descriptor (15 skills↔phases table pinned) + `argus/steps.py` pure derivation (steps/recognition/hints query-time) + F-T1-R1 amendment: fold order **interrupted/timed_out/ambiguous→unknown — interrupted is not completion** (design §5.2 iron law).
  - **T2** interpretation table + `recognition` column (minimal ALTER migration, idempotent pin) + scan_run discrimination + RunDetail additive wiring; E gate = `/ingest` front door → wire steps instances all backtrack to raw twin (non-circular fixture); Core pin re-pin declared in commit body.
  - **T3** contract addendum finalized (semantic round-trip zero re-judgment; frozen surface aggregate + per-component hash pinned); F-T2-R1 concession retired — wire switched to real schema validation.
  - **T4+R6** web dual-view split → **cockpit rail redesign** (Roy 12/02 saw t4 screenshot and ordered directly; mock approved→§5.5 amendment): horizontal track hero (6 phase nodes + bootstrap dashed pre-node), status dual-coding, dot-arc recovery line, right-side node drawer, hairline fold; **F-T4-R1 MAJOR** (href-hash collides with router full-page jump) playwright proven then eradicated with button + details.open + scrollIntoView, in-site href-hash jumps zero (regex pinned).
  - **T5** e2e_v006 full set (this blade, two consecutive rounds all green): structural split (sp-rail 1/0 vs events-page 0/1), glyph and wire status per-node comparison, drawer timestamp single-line (geometry pin), **F-T4-R1 worker attribution click regression** (hash unchanged + track still hung + fact-stream expansion), **live timeliness pin (#6): insufficient→unrecognized→recognized sequence contrast within same run + after record last append, marker ingestion instances 1→3 while interpretation_id identity — proves query-time derivation not reading record**, empty-store contrast, five viewports × two views zero h-overflow; carried fixes all landed: **CF1** (F-T3-R3 nested strictness behavior-level pin 4 sites, per-site additionalProperties mutation 1:1 RED proven), **CF2** (zone-5 generic view copy change — "this version's verification clues only produced for recognized methodology run", retired sentence "needs v0.0.4+ collector data side" grep-pin removed), **CF3** (release label 0.0.6 three places moved together + APP hash pin re-pinned same commit per convention; contract_version unchanged — ADR-0004); e2e new find **F-T5-R1**: edge node skill-chip popover overflows window at all desktop viewports (1298>1280), theme.css two-end clamp fix + CSS pin. Latency: RunDetail-with-steps GET **p50 2.8ms / p95 3.6ms** (N=20, seeded store, `latency-v006.json`; v0.0.5 baseline is hook→SSE different quantity — honestly marked, no >10× trigger).
- **❌ Not done (honest list)**: **GX10/Docker all NOT RUN** — `docker/CHECKLIST.md` v0.0.6 list **0/5** (old-store in-place ALTER rechecked on host as top item); v0.0.5 list 0/8 honestly unresolved, this version does not claim to solve it; TEST/VCS **vocabulary mapping into dev_activity still honestly vacant** (§5.3 ruling: command-text parsing must not enter runtime vocabulary — limited by contract shape, clues only live in the read path, so dev_activity derivation path zero change); Artifact **producer** not done (owner moved to v0.0.7); arm asymmetry (same interrupted run history import reads unrecognized, live reads insufficient — STATUS_MAP fold semantics only apply to run/worker layer) **registered as observed fact not bug**, normalizer zero move; stage_marker fact-stream event not produced (steps/hints both derived views, replay identity — ADR-0001 fulfilled).
- **⏭ Moved**: original v0.0.6 Artifact Intelligence → **v0.0.7** (as-is); Advanced Observability → **v0.0.8** (only section title and dependency number moved, Roy correction 3).
- **Acceptance**: design §9 five items each measurable proven (node/instance drill to raw, negative example not landing in grid, three-class wording grep pin, recognition four-state matrix + "default change to unrecognized must RED" mutation, two-view DOM structure difference e2e assertion) — **achieved**; proof details `.superpowers/sdd-v006/task-1..5-report.md` + ledger.
- **Exit Criteria**: Roy approves this version's delivery (tag `v0.0.6`, on the local repo — no remote).

### v0.0.7 — Artifact Intelligence (depends on v0.0.6) [✅ Done — 12/03 settlement + tag]

- **Scope**: code changes, files created/modified, plans, reports, test results, build outputs, artifact relations and provenance.
- **Acceptance**: any run can answer "which worker produced this file in which stage"; when the source lacks this info, honestly mark it.
- **Delivery summary (path A, design `2026-12-03-argus-v007-design.md` approved)**:
  - **T1** `argus/artifacts_grammar.py` (pure grammar table, dual-arm single-source) + normalizer/collector two-end fan-out (full args extraction, before 200-char excerpt; `execute_code` empty key group = documented negative) + importer stored-seq preservation + tail-append (builder-check #2 defect terminated; R8).
  - **T2** RunDetail `artifacts[]` (contract's only additive touchpoint; three-lane pairing evidence→raw_ref hit order→live adjacency; stage at occurrence layer, D3; `ok` three-state incl. not observed).
  - **T3** UI file track replaces static empty card (laneState four-state, x=occurred_at, drawer four words + cross-run bounded scan; five-viewport geometry gate).
  - **T4** `fixtures/synthetic/artifact_home/` (dual-arm material family) + `e2e_v007.py` (acceptance questions + replay proof, two consecutive rounds all green) + doc wrap-up + release trio **0.0.7** (`interpretation.PRODUCED_BY` per contract semantics **stays @0.0.6** — scan logic zero change this blade).
  - **Board**: pytest 614+1/vitest 429 zero loss; red-line self-check `git diff df17faf..HEAD`: contracts = artifacts zone additive only; events/ingest/semantic-pipeline/taxonomy/maps/skeleton **zero diff**; collector only mapper.py (scope release, design §7).
  - **Open (non-sandbox)**: docker/CHECKLIST.md v0.0.7 section **NOT RUN 0/4** — listed with historical version open items as Roy host actions.

### v0.0.7.1 — Superpowers Observability Deepening (depends on v0.0.7) [✅ Roy 12/04 personally approved delivery]

- **Scope**: ambiguous 5th state + evidence-graded detection, Verification derivation v2 (exit-code aware, R9), graded relations + nested steps (R14′/R15), UI four badges / step expansion / verification panel, Analytics additive + full-flow fixture family.
- **Acceptance**: directive §8 DoD 10 items (per-item evidence = `.superpowers/sdd-v0071/e2e_v0071.py`, two consecutive rounds all green).
- **Delivery summary** (design `2026-12-03-argus-v0071-design.md` approved; five blades):
  - **T1** `9bc992c` evidence-graded detection + `ambiguous` 5th state (R-C conflicts lift: ≥2 DISTINCT STRONG adapter same scene→ambiguity no longer silently collapsed by `min()`; old stored value domain backward compatible, v0.0.6 per-value regression pin) + SKILL_STEPS descriptor frozen (Provenance marked).
  - **T2** `55d8680` verification derivation v2: RunDetail additive `verifications`; exit_code/status only derived on read side (`ok` plane bytes unchanged); RED→GREEN anti-false (no RED→"tests passed; RED not observed" never claims complete cycle); self-report≠verification (`self_reported` status always not_observed).
  - **T3** `0432459` relations graded (confirmed/inferred + basis, zero temporal guessing promotion) + steps nested additive (v0.0.6 shape byte-compatible) + R14′ three-layer signal method landed + R15 registry `argus/check_grammars.py` (derived code zero tool names).
  - **T4** `64f947e` four-badge overview (run state≠recognition state≠outcome≠evidence completeness, each independent source, single green badge does not exist), step-expansion drawer, VerificationPanel; five-viewport geometry gate + visual recheck passed.
  - **T5** this blade `query.stats_view` additive (verification/rework/tool_calls/avg_step_duration + per-metric n/missing_n; token/cost = "source not provided" always marked), `fixtures/synthetic/fullflow_home/` dual-arm full-flow fixture family, nine carried fixes (F-T3-R1…R5/F-T4-R1…R4), e2e DoD walker, release trio **0.0.7.1** + doc wrap-up.
  - **Board**: pytest **734+1 skip**/vitest **489** zero loss (baseline 614+1/417 only increase not decrease); red-line self-proof vs `refs/tags/v0.0.7^{commit}`: events/ingest/semantic-pipeline/taxonomy/maps/skeleton/storage **zero diff**; openapi only additive (enum append ×2 + RunDetail/Stats fields); interpretation `PRODUCED_BY` per scan logic actual change (T1) rises `@0.0.7.1` — origin recorded in CHANGELOG (storage zero diff unchanged).
  - **Open (non-sandbox)**: docker/CHECKLIST.md v0.0.7.1 section **NOT RUN** — listed with historical version open items as Roy host actions.

### v0.0.7.1.1 — System-One Decision Model Evaluation (depends on v0.0.7.1; docs-only) [✅ Evaluation version — no product code]

Owner brief v0.0.7.1.1 evaluates whether Kev-0.8B/4B can replace deterministic rules for evidence interpretation. Full 360 questions (`eval/v00711/` @ `111ffcb`, law-aligned revised board) measured: **RULES 360/360 = 1.000; Kev-0.8B 138/360 = 0.383**, and divergence matrix `kev✓rules✗` **= 0** (model's correct set is a strict subset of rules' correct set — zero bonus), confident answers with p≥0.8 40.6% wrong (cannot be thresholded), 8 fabric eslint/tsc banner questions all fooled by prose answering `passed` (reward-hacking proof). Kev-4B INFEASIBLE in this sandbox (bf16 8.3GB>5GB; Q4 projection ~273h) **not measured**, public figures .817/.756 also below the .90 benchmark (cited not measured). Per brief §3 integration rule, lands the "neither meets" branch. **Ruling = keep Deterministic Rules; Kev not integrated; 4B not-measured registered** — codified in ADR-0005 (incl. three re-evaluation trigger conditions). Authorization side not a blocking factor: kev repo/weights/Qwen3.5 base all Apache-2.0 (verified). Details = `docs/adr/0005-system-one-decision-model-evaluation.md` + `.superpowers/kev-eval/FINAL-REPORT.md`.

### v0.0.8 — Advanced Observability (depends on v0.0.7) [✅ Done — Roy 12/06 personally approved, tag `v0.0.8`]

- **Scope**: run duration, token usage (when source provides), tool usage stats, worker performance, failure analysis, bottleneck identification, historical trends (cross-runtime comparison deferred together with multi-runtime body itself, see v0.0.4 reroute).
- **Iron law**: each statistic marks data source and availability, missing not fabricated.
- **Acceptance**: all numbers can be expanded to the raw/canonical events that produced them.
- **Addendum (Roy 12/04 work-start directive)**: this version also includes **in-progress screen text rework** — (1) site-wide UI copy **all English** (incl. backend derived strings shown via API); (2) **retire excessive parenthetical explanations and small explanatory text**, semantics carried by UI presentation, necessary explanations taken by dedicated docs later. Existing version promise zero reordering, this clause is additive scope not replacement. Design = `docs/superpowers/specs/2026-12-04-argus-v008-design.md` (awaiting approval).

### v0.0.8.1 — Superpowers Evidence Grounding (depends on v0.0.8; insert position = .1 convention) [✅ Done — Roy 12/06 personally approved, tag `v0.0.8.1`]

- **Motivation (Roy 12/05 evidence principle)**: "what the agent says itself does not count; only what lands in files per the superpowers skill counts as evidence". Verdict/progress claims existing only in chat text = self-reported (always not_observed); existing in skill contract artifacts = reconcilable observed fact.
- **Scope**: superpowers two execution modes (`subagent-driven-development` ∥ `executing-plans`) workspace grammar — `.superpowers/sdd/<plan>/` four-piece set (brief/report + fix append/review package/retained test output) + ledger line grammar (`Task N: complete`/`fix round R/5`/`Ruling:`/`parked`/`Final review: self-review`/`minor (deferred)`); `task-done` mechanical completion line (directive + result embedded, failure not recorded = strongest signal) recognition; per-phase evidence badge lands on cockpit rail/Methodology zone; each badge expandable to raw (write event + ledger line body). Derivation = deterministic grammar rules (R15 registry discipline, zero model, zero tool names hard-coded in derived code).
- **Iron law inheritance**: self-report never promoted (ADR-0002/§10-§13 four-state unchanged); inline mode per-task review = observed-absence not guessing; when claim and file content disagree, file prevails, divergence honestly shown in the file evidence entry.
- **Acceptance**: any superpowers run can answer "Task N claims complete — which file's which line supports it, observed by which event"; wherever no file carries it must mark not_observed; mutation pin (sample change ledger grammar→corresponding badge RED).
- **Exit Criteria**: Roy approves delivery (tag local, no remote). Before work-start, first deliver design + implementation plan for Roy confirmation (§9 convention); this version's scope touches superpowers adapter descriptor + read derivation layer, collector/Event Protocol red line unchanged.

### v0.0.10 — Methodology Architecture Convergence (MEP Phase 1: Strategy+Specification+Registry) [✅ Done — Roy 12/07 personally approved, tag `v0.0.10`]

- **Dependency**: v0.0.9 closure (approval or not does not block planning; rebase-on-fixes during repair period). **Design base** = Strategy + Specification + Registry (SPL variation discipline; "Hybrid" term retired); canonical criteria and touch list = `docs/architecture/methodology-migration.md` §6-§8 + evaluation two volumes (`docs/evidence/argus-mep-architecture-evaluation.pdf`).
- **Scope (owner order)**: ① profile mechanism landed (pure Python module + enumerated typed slots, no runtime schema validator); ② **superpowers ported into the first complete Profile**, acceptance = same corpus new/old wire JSON **byte-by-byte equivalence golden standard** (original measured contrast, not a claim); ③ grammar↔methodology binding first-class citizen (derivator methodology parameterization — §1.1 bidirectional trap forced fix); ④ P-092 sequences = explicit declared variation point (design into register, implementation awaits zero-artifact methodology need); ⑤ fingerprint registration authority single-point (profile identity section authoritative, RuntimeSpec.fingerprints bridge).
- **Not done**: OpenSpec/Spec Kit registration (Q6 = data decision, deferred); YAML/TOML loader; any external author interface.
- **Red line**: Event Protocol/collector/storage DDL zero move; contracts additive + RE-PIN; v0.0.9 all pins zero loss; three-plane method (ADR-0006) constitutional rank.
- **Exit Criteria**: golden-standard equivalence evidence + dual-seat recheck + delivery report, awaiting Roy — do not flip flag, do not tag, do not merge. **Wrap-up delivery (owner 12/07 order) = v0.0.9 + v0.0.10 combined report one copy (incl. both versions' features/mechanisms/screenshots, format follows argus-v008-0081-combined-report precedent, PDF).**
- **Progress (12/07, T4 wrap-up blade + M4/M5 micro-blades) — blade group M1→M2 (+M3 stop-blade, M4/M5) all done, Roy 12/07 personally approved**:
  M1 `67313f7`→merged `b1bccd4` (profile mechanism: six-block typed slots + register-time
  lint + registry 6th slice + §19 pure append); M2 `da80ee5`+`864839b`+`3173e1d`→
  merged `bc628de` (superpowers full port + golden standard 4-way byte-EQUAL
  `e4b868bc…084e9` + derivator parameterization + §20 + runtime-neutral dual-arm proof); M2 recheck
  **PASS**, only MINOR (M2-1 empty-pin freeze pin) closed in place `3e3a6e1` (mutable inner-slot line +
  negative control). Recheck settlement: M1 **APPROVE WITH MINORS** (M-C/M-D dual-gate withdraw two holes,
  frozen-shallow non-immutable, lint scope — all merged into M2 close). Board pytest **1123 passed+0
  skipped** ×2 finalized/vitest **971**/tsc 0/build green 423.16 kB (web zero diff);
  e2e trio v0081 30/v5 23/r5 44 legs each ×2 (this blade rerun retained
  `.superpowers/sdd-v010/`). Red line = openapi/events/collector/storage/
  interpretation/ingest/sse/normalizers vs v0.0.9 branch tip `aca2438` byte
  zero move; contracts pure append §19/§20 = RE-PIN exempt; **PRODUCED_BY deliberately stays
  @0.0.7.1** (scan logic zero move — derivator signature = read-time adaptation point parameterization, default
  byte-equal; full ruling see CHANGELOG v0.0.10 release-trio section).
  **Open**: Docker/GX10 (CHECKLIST v0.0.10 section 0/6 NOT RUN);
  P-091 grammar_scoped wire branch (§20 self-declared, left for later blade); P-092 `sequences`
  slot implementation (design already into register); P-093/P-094 both closed 12/07 (see v-next removal record). Delivery report =
  `docs/evidence/argus-v010-delivery-report.md`; wrap-up delivery (combined report) is
  the next blade.
- **Approval settlement (12/07, this blade)**: Roy "approve 0.0.9, 0.0.10". M3 stop-blade
  (`b60a245`, zero commit) + M4 `8640720` (Tree|List misleading affordance removal,
  owner ruling) + M5 `18497f8` (fact-gate anchor chips) merged into this version's blade group — final board
  vitest **988** (971→972→988 zero loss)/pytest **1123 intact**/build
  423.45 kB. Combined report re-pin re-produced (tip10 = `d433328` lineage). tag `v0.0.10`
  landed by controller (this blade does not cut tag, does not merge).

### v-next — Carry-forward observation formal register

- **This section's status (V-cycle final review settlement blade, 12/05 landed)**: prior carry-forward items only
  existed as ledger prose lines (Seat B F-B3/Seat A N-2 named = "cross-cycle fragile").
  From this section on, v-next observations use this section as the only formal register; subsequent blades must check this section before work-start.
- **P-091 (owner 12/07 ruling: merged into **v0.0.10** = Strategy+Specification+Registry port blade group; this section's original freeze order lifted, governed by v0.0.10 section instead)**: grammar_scoped gate widening + Profile loader code stage — implement ADR-0006/§18 ruling 2 (unrecognized run presents observation field per registered grammar), details = `docs/architecture/methodology-migration.md` §7(a)/§8. Schedule = insert version (.1 convention, version number pending owner) after v0.0.9 settlement (W1→U1→F1); Q6 already directed by owner 12/06 = want to register real external Profile (not only fixture), and explicitly **not in v0.0.9 scope** — absorbed as P-091 exit condition (loader needs a real profile to walk both axes to count as verified); candidate (Spec Kit/OpenSpec) pending owner decides per their workflow actual carrier.

  Closure criteria same as v0.0.8 discipline: each item when absorbed is removed from this section with commit + test dual evidence.

- **P-091 progress (v0.0.10 T4, 12/07)**: **mechanism part already merged into v0.0.10** — profile
  loader/typed slots/register validation = M1 (`67313f7`→merged `b1bccd4`, §19),
  read-side single adaptation point + §20 read/withdraw/freeze three methods = M2 (`bc628de`). **Not closed**:
  ①`grammar_scoped` §7(a) wire branch — §20 explicitly self-declares "belongs to the P-091
  knife with its own wire additions and RE-PIN", this version deliberately does not connect (golden standard = wire
  zero move); ②Q6 real external Profile registration dual-axis verification — v0.0.10 "not done" item (owner deferred,
  candidate TBD). This item **removal awaits** ①②both legs landed with commit + test dual evidence.

| No. | Observation item | Current board landing (rechecked exists) | Source | Absorption direction |
|---|---|---|---|---|
| P-093 | **✅ Closed (12/07, this table removal record see below)** H2-M2: dual **task-kind** parent conflict fixture not filled (code correct; current conflict fixture only matches unresolved-type edge, `length===1`→`>=1` mutation all green = coverage gap) | `web/src/tasksModel.test.ts` + `web/src/views/TaskHierarchy.test.ts` dual task-kind conflict fixture (closed blade `d19135b`); `tests/test_v009_h1_tasks.py::test_conflicting_parent_references_surfaced_both_edges_ship` (task+unresolved leg kept) | h2-review.md find 1; final-review-A A-4/G-5; final-review-B MINOR-3 (this blade into table = prose carry formalized) | Add one fixture (two resolved spawn mutually conflict) + mutation rerun green; zero code change — **already fulfilled as numbered** |
| P-094 | **✅ Closed (12/07, this table removal record see below)** merge commit `Co-authored-by` trailer policy: v0.0.9 61 commits among 54 precisely in register, 7 merge commits lack (ddf565f, 229a448, aa5882a, 597fc81, 66be429, 43d5bc9, dbd3183) — established fact not rewritten; full inventory (larger than this line's original claim) see roster | `docs/evidence/v010-p094/inventory.txt` + `scripts/settle_merge.sh` + `tests/test_v010_p094_merge_trailer.py` (closed blade `41bc05d`) | final-review-B §3 MINOR-1 | Ruling settles = not rewrite established fact + **forward-looking unified via `scripts/settle_merge.sh`** (merge must carry precise trailer) — **already fulfilled as numbered** |

- **Removal record (P-094 closed blade, 12/07, branch `v0.0.10`)**: **P-094 removal (line kept marked closed)**:
  Ruling = **not rewrite established fact + forward-looking unified**. Inventory (`41bc05d`, roster
  `docs/evidence/v010-p094/inventory.txt`): branch tip `0221206` lineage merge commit
  total 31, lacking trailer **30** (register table original line only counted v0.0.9 blade section 7, full picture honestly as left:
  tag `v0.0.8` section 8, `v0.0.8.1` section 19, `v0.0.9` section 26, `v0.0.10` tag section 28,
  post-tag M7/M8 settlement merge again +2); only `88842ac` (W1) carries trailer = `-m` template
  given is valid proof. Those lacking trailer are all ≥1 tag's ancestor, or rewriting must cascade-affect descendants
  (M7/M8 two) = history pinned, **zero rewrite** (honest ledger: honestly into register not changed).
  Permanent fix = settlement merge always `scripts/settle_merge.sh <branch> "<subject>"`,
  internally precisely executes
  `git -c user.name=Roy -c user.email=roych.shao@gmail.com merge --no-ff <branch> -m "<subject>` + blank line +
  `Co-authored-by: Hermes Agent <noreply@nousresearch.com>"`, dirty tree immediately reject.
  Pin = `tests/test_v010_p094_merge_trailer.py` (pure string assertion, does not execute git; negative control =
  remove trailer/author flag pin immediately dies, `docs/evidence/v010-p094/negative-control.txt`).
  Gate: pytest 1210→**1212 passed+1 skip** zero loss, `bash -n` green (this board has no
  shellcheck, honestly recorded), opencc zero simplified, backend zero diff. No tag, no merge.
- **Removal record (P-093 closed blade, 12/07, branch `v0.0.10`)**: **P-093 removal (line kept marked closed)**:
  dual task-kind parent conflict fixture both sides shipped — `web/src/tasksModel.test.ts`
  (§2.4 tree-layout describe, model side: child not nested in any one leg, branches=3, `edge`
  undefined, two task-type edges verbatim carry raw_ref source, anomaly in list) +
  `web/src/views/TaskHierarchy.test.ts` (render side: three columns all visible, zero "Child tasks" nesting,
  conflict flag + two parent annotations first screen all present). payload = wire shape projection dict
  (detail string verbatim taken from derive_tasks, zero backend move). Negative control = scratch worktree flip
  `edges.length === 1`→`>= 1` (h2-review mutation M2 body), only two new pins turn red, rest 45
  green = mutation really dies (`docs/evidence/v010-p093/negative-control.txt`). Gate: vitest
  992→994 zero loss, tsc/build green, pytest 1210+1 skip intact (web-only diff).
- **Removal record (v0.0.9 settlement blade F1, 12/07, branch `v0.0.9`)**:
  - **Seat B MINOR-2 (git history sentinel 8 tests in no-git checkout ERROR not skip) removal**: all git-dependent sentinel tests add
    `pytest.mark.skipif(not (ROOT/".git").exists())` guard (tests/test_v009_h1_tasks.py ×3,
    test_v009_k1_rework.py ×1, test_v0081_evidence.py ×2, test_v008_usage.py ×2; Seat B reported 7, actual check 8 —
    eighth test_openapi_run_status_payload_additive_shape also goes through `_base_doc()`'s git show); where git exists law same as usual executes.
  - **Seat B MINOR-3 (registration discipline: prose carry not into table) closure** = P-093 into table itself (see above).

- **P-092 (owner 12/07: merged into v0.0.10 = explicitly declared variability point, design within port blade group, do not leave anonymous DSL hole)**: grammar section adds `sequences` slot (event-class partial-order rule, carrier = Canonical Event Protocol) — zero-standard-artifact methodology (pure TDD) observable path; scope = profile contract spec rev (doc) + loader validation (code, merged with P-091) + §18 wording check; details = `docs/architecture/methodology-migration.md` Q7.
  **Progress (v0.0.10 T4, 12/07) = design already into register** (v0.0.10 section scope ④ + §19 six-block
  grammar section no sequences slot current status honestly carried — zero-artifact methodology currently still goes
  Canonical Event generic view); **implementation not started**, trigger condition (zero-artifact methodology need
  appears) not established, this item stays open.

- **Removal record (v0.0.9 blade N1, 12/06, branch `v0.0.9-n1`)** — closure criteria commit + test/render dual evidence verified item-by-item then removed:
  - **M-B4** removal: fix `a7aeef4` (`{" "}` carrier + comment); test `web/src/views/SuperpowersWorkflow.test.ts`
    (renderToStaticMarkup render text pin×2, remove `{" "}` immediately RED = measured); render proof
    `docs/evidence/v009-n1/n1-01-mb4-rail-foot-1440.png` (innerText verbatim = "…skills: Not observed…").
  - **F-FIN-B1** removal: ruling = ghost class **not needed**→remove class (not filled meaningless CSS, directive B red bar) `27c31b1`;
    test `web/src/components/components.test.ts` F-FIN-B1 section: primitives all ds-* token scan (theme.css
    declared or missing reference allowlist, ds-section/ds-tooltip = R1 on file no style hook reference annotation exemption) + ghost returns immediately RED (measured 3 pins kill);
    all chip variants (6 tone×sm/md+disabled) dual-coding pin green; evidence-tier chips go `.sdd-tier`, zero touch.
  - **F-FIN-B2** removal: `b9580f3` (describe wording five→six, `RUN_TABLE_COLUMNS`=6 check); adjacent assertion recheck =
    Duration side already covered by same-file R3b re-pin section, no residual stale, not expanded battlefield (directive C).
  - **1.D wt-seg ≤390 slivers exception = re-review after maintain registration (not removal, not silent)**: `4aaca15` +
    `docs/evidence/v009-n1/` (facts.json = 0 red: board 6 <24px slivers reproduced, ≥24px section 40px hit column
    elementFromPoint zero miss, keyboard focus + Enter flip aria-pressed measured). Not-absorbed reason = no target fix can widen hit without causing
    inter-section mutual-grab (later DOM sibling wins overlap) = breaks no-collision guarantee; exception text stored in `.superpowers/sdd-v008/v3-exceptions.json`.
  - **1.D zone-6 line height +10px decision = re-review after maintain original trade-off (not removal)**: same commit measured dense row
    min=max=40px×20, 390/360 hscroll=0, focusable — V3 density note no regression evidence, maintain unchanged.

### v1.0.0 — Production-ready Agent Observability Platform

- **Criteria**: stable standalone deployment, **Runtime/Methodology expansion seams test-proven** (up to v1.0.0 current status = Hermes + superpowers/unrecognized, multi-source is expansion after seam verification passes, see v0.0.4/0.0.5 reroute), complete Trace/Replay, Raw/Canonical management, Artifact tracking, Datasource management, basic Analytics, docs/tests/upgrade/backup, Integration/Normalizer/Adapter interface frozen, **Agent→Backend authentication and permission boundary**.

## Finalized vs Pending Verification

**Finalized (this doc)**: six-stage pipeline responsibility split; Collector System = Integration + Ingestion collective term (12/01 rename, responsibility division same as before); Datasource = against Backend not against Runtime; Raw/Canonical separation; dual import paths same model; read-only; OTLP not implemented for now.
**Finalized (11/30 addendum)**: API contract format = OpenAPI; events adopt **flat CanonicalEvent + tree-reference**, not OTel three-layer wrapping (design = docs/superpowers/specs/2026-11-30-argus-v002-kickoff.md).
**Finalized (11/30 addendum 2, architecture calibration; Roy ruling)**: interpretation layer and fact stream separated, re-judgment goes through revision chain not overwrite (ADR-0001); methodology recognition only uses decisive evidence fingerprint/declared, no match always unrecognized, no confidence score and behavior inference (ADR-0002); methodology column opened and stage_marker retired direction (ADR-0003); contract version goes through capabilities negotiation (ADR-0004); hephaestus removed from roadmap; non-dev run shown as usual + marked.
**Finalized (v0.0.2 closure)**: Event Protocol field-level details (9 kind finalized), Idempotency/ordering mechanism (reliability-spec blade 4), Ingestion API form (HTTP POST batch).
**Pending v0.0.3 finalization**: tech selection all (React/SSE/Docker etc. all proposed).
**Pending future verification**: OTLP compatibility, multi-Argus-Instance federated query, Claude Code/Codex actually interceptable data side.

## Development Management Requirements

- Each version must have Goals / Scope / Deliverables / Dependencies / Acceptance Criteria / Exit Criteria; dependencies as marked in each section, prerequisite not done do not implement subsequent.
- Insert-version position convention (Roy 12/02 correction 3 + 12/03 activated): when revision needed between two mainline versions use **.1 position** (v0.0.5.1, v0.0.6.1…); v0.0.6.1 = datasource quick-switch (✅ 12/03 delivered). v0.0.6.1 revision round: cross-origin read **enabled per design** (principles table item 5 = one Dashboard connects multiple Instance; backend hung GET/HEAD-only narrow CORS, no credentials, e2e already changed to verify with pure product app); authentication still an open item (v1.0.0 authentication-boundary).
- Version-string red-line exception (v0.0.5 R-T4-1/v0.0.6 FB-02 codified): release label three layers (query.py RELEASE_VERSION, app.py FastAPI version, pin test) bump per version belongs to **allowed touch**, files subject to hash-pin re-pinned within the current blade commit per their UPDATE convention; besides those three lines red line still zero diff.
- Must not skip prior version acceptance; unimplemented features must not be marked as done.
- This version (ROADMAP v3) only updates planning, did not touch any feature code.

### v0.0.9 — Task Hierarchy · Rework Analysis · Workflow Visualization · UI Refinement (depends on v0.0.8.1) [✅ Done — Roy 12/07 personally approved, tag `v0.0.9`; directive `docs/instructions/2026-12-06-argus-v009-instruction.txt` = scope canonical]

- **Scope (directive five groups, verbatim mapping = design `2026-12-06-argus-v009-design.md`)**: ① v-next register account settling (M-B4/F-FIN-B1/B2 + wt-seg/zone-6 re-review clauses); ② Task Hierarchy — read-time projection, inclusion edge **only recognizes session-FK** (worker_spawned.parent_worker_id), task-level parent edge/dependency edge no explicit event = **Not observed** (gap honestly registered, no fake field); ③ Rework — three decisive signals (ledger `fix round` grammar v0.0.8.1/order_notes retreat/failed→re-run chain), attempt-sequence expandable, forbid same-name pure duplicate count, no denominator no make rate; ④ Workflow visualization — lane/parallel/sequence/dependency connector grammar (solid line = explicit, dashed = unprovable, never make causality from order); ⑤ UI refinement — reading order §5.2, 360px, render screenshot recheck.
- **Red line**: collector/Event Protocol zero move (all rely on existing fact), openapi additive + RE-PIN, three-separation/missing four-state/three-level evidence/no LLM/visual identity all inherited, existing v0.0.8/0.0.8.1 pins zero loss.
- **Acceptance**: directive §1-§5 each Acceptance subsection item-by-item + §6 verification matrix + §7 delivery report eleven points.
- **Blade path**: N1∥H1→H2∥K1→W1→U1→F1 (dual-seat). Docker/GX10 per directive NOT RUN.
- **Exit Criteria**: delivery report produced, awaiting Roy — do not flip flag, do not tag, do not merge.
- **Progress (12/07, T4 wrap-up blade; approval settlement 12/07) — blade group N1∥H1→K1∥H2→W1→U1(+fix blade)→F1(dual-seat) all done, Roy 12/07 personally approved (tag `v0.0.9`@`aca2438` landed by controller; this section body settlement blade zero revision needed — M4/M5 belong to v0.0.10 blade group, this version's delivery side untouched)**:
  board pytest **1039 passed+0 skipped** (this board finalized)/vitest **971** (812→869→948→962→965→971 only increase not decrease)/
  tsc 0/build green 423.16 kB; e2e_v0081 30 legs ×2 + e2e_v5 23 legs ×2 all green byte-equal (event-id hash
  caveat see delivery report point 7); §5.4 render matrix 65 legs 0 RED (`docs/evidence/v009-u1/`).
  Red line = events/collector/storage/interpretation vs tag byte zero move; openapi pure additive RE-PIN
  `bfea40b9…`; **PRODUCED_BY deliberately stays @0.0.7.1** (read-time derivation not touch scan logic — ruling see CHANGELOG
  v0.0.9 release-trio section). **A-1 closed (12/07 owner ruling A, T4 between-blade steering absorbed)**: r5 walker 3 red
  (48 CJK = 5 demo corpus task titles = source data render, not introduced this version) via **structural exemption** (probe scope exactly excludes
  task-node/task-edges data carrier = 3A lineage, chrome side scans as usual) → e2e_v008_r5 **44/44 ALL GREEN**
  (ruling original text + walker change `7d6df37`; three walkers 30+23+44 all green). **Open**: Docker/GX10 (CHECKLIST
  v0.0.9 section 0/6 NOT RUN); P-093 (dual task-kind parent conflict fixture) closed 12/07
  (v-next removal record), P-094 (merge trailer policy) closed 12/07 — full lineage 30
  lacking-trailer merge honestly into register not rewritten, forward via `scripts/settle_merge.sh` (v-next removal record);
  P-091/P-092 maintain frozen awaiting MEP ruling. Delivery report = `docs/evidence/argus-v009-delivery-report.md`;
  approval package = `docs/evidence/argus-v009-approval-package.pdf`.

<!-- ledger-insert v-next P-091 2026-12-06 -->

- **P-095 (architecture ruling archived, 12/07)**: Microkernel (plugin bus) formally listed as **REJECTED** — per `argus/runtimes_registry.py:31-33` anti-plugin ruling + fakeflow zero-Core expansion proof (tests/test_extensibility_fake_methodology.py), no blade in this repo may reopen this discussion.

<!-- ledger-insert v0.0.10.2 2026-12-10 -->

- **v0.0.10.2 (honesty insert version, 12/10)**: v0.0.11 rollback after v0.0.10.x line behavior fix — H1 unregistered end_reason wording→unknown, H2 goal-less delegate no longer fabricates plan_task, U1 honest-unknown census (/census, ADR-0005 trigger condition 1 measurement track); contract §22 pure additive (H6/H7 registration). H3/H4 belong to red-line files, another blade awaiting approval. plan+ledger = `docs/superpowers/plans/2026-12-10-v00102-honesty.md`.

- **H4 tool_result three-stating = closed (12/10, owner "H4 do" approval immediately RE-PIN authorization)**:
  `ok ∈ {true,false,absent}`, write side two arms + openapi relax + sentinel full set
  re-key done; ledger = `plans/2026-12-10-v00102-h4-tristate.md`.
- **Removal record (12/10 owner ruling "P-091, 92 both not done, can delete")**: **P-091 and
  P-092 removed from v-next register** — not completion closure, but **owner active abolish**
  (Profile port wire branch + sequences slot direction no longer goes; completed mechanism part
  M1/M2 as usual stay in v0.0.10 lineage, unchanged). These two items no longer counted as open items.
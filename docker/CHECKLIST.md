# Docker deployment checklist — v0.0.3 blade 8 (PARTIAL by design)

**Why PARTIAL:** this sandbox has NO docker daemon (`docker` CLI absent —
`command -v docker` empty). `docker build` was never run. Every directive
below was verified by reading the official docs and/or first-principles arg
reasoning, per the plan's "hadolint unavailable → manual checklist into the ledger" ruling.
`hadolint` is also unavailable (pip/apt image only) — this list is the
manual lint. Statuses: PASS = reasoned/doc-backed and safe; UNVERIFIED =
needs one `docker build` on Roy's host to confirm.

## Directive-by-directive (docker/Dockerfile)

| # | Directive | Verdict | Basis |
|---|-----------|---------|-------|
| 1 | `# syntax=docker/dockerfile:1` | PASS | Standard frontend pragma (docs.docker.com BuildKit); enables stable 1.x parsing incl. here-docs-free multi-stage. |
| 2 | `FROM node:24-alpine AS webbuild` | PASS | Tag live & multi-platform on Docker Hub (verified 2026-11-30 search results: `24-alpine` == 24.13.x, "krypton" LTS line). Node 24 is the toolchain vite 6 / vitest 2 / react 19 CI runs on (web/package.json). |
| 3 | `WORKDIR /build` | PASS | Auto-created; conventional non-root-safe path for a builder stage. |
| 4 | `COPY web/package.json web/package-lock.json ./` + `RUN npm ci` | PASS | npm ci requires BOTH files, lockfile present in repo (web/package-lock.json, git-tracked). Lockfile-first layer = documented caching pattern. UNVERIFIED (minor): a stale lock vs package.json would fail `npm ci` — lockfile was green in CI-equivalent local `npm run build` (vite output 248 kB). |
| 5 | `COPY web/ ./` + `RUN npm run build` | PASS | `build` == `tsc --noEmit && vite build` (package.json scripts); produces /build/dist (vite default outDir). web/.gitignore excludes dist/node_modules from the repo, so the layer is source-only. |
| 6 | `FROM python:3.13-slim` | PASS | Tag live, multi-arch (`3.13.18-slim`, trixie). Repo's whole test suite runs on 3.13 (tomllib needs 3.11+; pyproject declares >=3.13; sandbox baseline is 3.13.18). |
| 7 | `RUN useradd --system --create-home argus` | PASS | Adduser on debian-slim; system uid <1000 typically — see RISK R-D2 re bind-mount ownership. |
| 8 | `COPY pyproject.toml README.md ./ ; COPY argus/ ./argus/ ; RUN pip install --no-cache-dir .` | PASS (docs) — UNVERIFIED (build) | pyproject.toml exists (blade 8, NEW file: the repo had NO packaging before; plugin install is cp-r per README §Install). `packages.find include=["argus*"]` so setuptools doesn't auto-discover `web`/`tests`/`dashboard`; `argus.backend.normalizers` carries maps/*.toml via package-data (ingest.py opens MAPS_DIR via __file__ → resolves inside site-packages). README.md is NOT referenced by pyproject (no dynamic metadata) — the COPY is a harmless cache anchor for the pyproject layer. |
| 9 | `COPY --from=webbuild --chown=argus:argus /build/dist ./web/dist` | PASS | Multi-stage COPY; `--chown` supported by BuildKit classic COPY. Dist then lives at /app/web/dist, advertised to the app via `ARGUS_WEB_DIST` (argus/backend/app.py web_dist seam). |
| 10 | `ENV ARGUS_DB=/data/argus.db ARGUS_DATA=/data ARGUS_WEB_DIST=/app/web/dist` | PASS | Exactly the three env knobs the zero-arg factory reads (argus/backend/app.py build_app / web_dist; ingest.declared_with_warning for ARGUS_DATA). |
| 11 | `RUN mkdir -p /data && chown argus:argus /data` BEFORE `VOLUME /data` | PASS | Documented volume-init behaviour: an ANONYMOUS volume inherits the image path's contents+ownership; the chown must therefore run before VOLUME (done). Bind mounts do NOT (RISK R-D2). |
| 12 | `USER argus` after the installs | PASS | Least-privilege pattern (docker docs "Use a non-root user"); nothing after it needs root. |
| 13 | `EXPOSE 8230` | PASS | Cosmetic/contractual; matches CMD --port and the openapi example ports. |
| 14 | `CMD ["uvicorn","argus.backend.app:build_app","--factory","--host","0.0.0.0","--port","8230"]` | PASS | uvicorn docs: `--factory` treats APP as `() -> ASGI` callable, called with NO arguments — precisely CT1's build_app(); entry verified working LOCALLY (daemon-free) by the blade-8 smoke: `uvicorn argus.backend.app:build_app --factory --port <free>` served /api + dist + SSE (report task-8-report.md, evidence CT1/CT5). exec-form avoids shell; `0.0.0.0` binds in-container all-ifaces. |
| 15 | compose.yml `build.context: ..` `dockerfile: docker/Dockerfile` | PASS | Compose spec v2 schema; context must be repo root (COPY paths). One service, port 8230:8230, `./argus-data:/data`, `restart: unless-stopped`. UNVERIFIED: `docker compose config` never executed (no daemon/CLI). |
| 16 | `VOLUME /data` (capital) | PASS (accepted, lint warning) | hadolint DL3004 flags capital VOLUME as deprecated-style vs lowercase `volume` — still supported; kept because the plan's docker directive names it. |

## Risks / residual (to close on Roy's host)

- **R-D1 (UNVERIFIED):** `docker build -f docker/Dockerfile .` end-to-end
  (npm ci network, pip resolution fastapi/uvicorn wheels).
- **R-D2 (design):** bind-mount `./argus-data:/data` keeps HOST ownership.
  The container runs as a <1000 system uid; on hosts where ./argus-data is
  not world/group-writable for that uid, sqlite open fails. Mitigation
  options for the host test: `install -d -g <container-gid> -m 770
  argus-data`, or add `user: "0:0"` temporarily, or switch to a named volume
  (inherits image ownership). NOT silently "fixed" — documented here per
  honest-degradation policy; if Roy prefers root, deleting `USER argus` is
  the one-line change.
- **R-D3:** declared.toml is read from /data — dropping a file into
  ./argus-data at runtime reaches scan_run without rebuild (by design,
  §Declared).
- **R-D3-bind (v0.0.3.1, audit S2):** compose.yml `ports` default was
  tightened from `8230:8230` to `127.0.0.1:8230:8230` (loopback-only host
  publish; see README §Deployment trust boundary). The bind-default change LANDED but is
  NOT real-host verified — `docker compose config` / `ss -tlnp` checks require a
  daemon; **this version explicitly NOT RUN** any Docker runtime validation
  (GX10 or otherwise). Close on Roy's host together with R-D1.

## Host verification commands (for the approval round)

```sh
docker build -f docker/Dockerfile -t argus:0.0.3 .
mkdir -p argus-data && docker compose -f docker/compose.yml up
python -m argus.backend.importer ~/.hermes   # after `docker exec` OR via /ingest
open http://localhost:8230/                  # dashboard served by build_app
```

## v0.0.3.2 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This blade's sandbox has no daemon: every item below is **prepared but NOT run**,
to be closed on Roy's host (GX10) together with R-D1/R-D3-bind. The build files
are identical to v0.0.3 (Dockerfile zero-change this version), so items 1–3 are
regression re-checks, not new-configuration verification.

1. `docker build -f docker/Dockerfile -t argus:0.0.3.2 .` — fresh
   node:24-alpine `npm ci && npm run build` (vite 6/tailwind 3.4 config already
   slimmed in T6: seven dead colors removed — confirm the dist output carries no
   alias-utility residue).
2. `docker compose -f docker/compose.yml up` → `ss -tlnp | grep 8230` still only
   127.0.0.1 (S2 binding settled in v0.0.3.1; compose untouched this version).
3. After starting the container, open `http://localhost:8230/`: Warm Gruvbox UI
   (dark sidebar ≥1024px, 768–1023px topnav), Runs table five columns, detail
   five zones.
4. **SQLite concurrency-fix real-host confirmation (core of this version)**: under
   the same stack, run `python -m argus.backend.importer ~/.hermes` × 2
   concurrently + a browser left open (SSE + list polling) for 5 minutes — target
   zero 500s, no "database is locked" in the error log. Sandbox equivalence already
   proven: 8x200 concurrency BASE 14.5%/4.6% → HEAD 0%/0% (README v0.0.3.2 section
   / task-1-report).
5. SSE: while an import is in progress the list should auto-append without
   flicker (sandbox e2e step 11 already proved the same shape).
6. Size/startup: `docker image ls argus` layer cache as usual; `/api/v1/instance`
   200.
7. GX10-only: chromium screenshot comparison on arm64 (optional, non-blocking) —
   the sandbox has no GX10.

Status:**NOT RUN** (0/7) — every item awaits execution on Roy's host; this
checklist is itself one of the deliverables.

## v0.0.4 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This version's sandbox has no daemon: the items below are **prepared but NOT run**,
to be closed on Roy's host (GX10) together with the v0.0.3.2 checklist (incl.
R-D1/R-D3-bind). Dockerfile/compose zero-change this version; items 1–2 are
regression re-checks.

1. `docker build -f docker/Dockerfile -t argus:0.0.4 .` — fresh
   node:24-alpine `npm ci && npm run build` (this version's web/src touched only
   the <768px td flex-wrap line in theme.css — confirm the narrow-screen runs row
   wraps without truncation) + python 3.13-slim `pip install .` (the argus.demo
   module is now in the package).
2. `docker compose -f docker/compose.yml up` → `ss -tlnp | grep 8230`
   still only 127.0.0.1; `/api/v1/instance`'s `version` field should be **0.0.4**
   (sidebar shows v0.0.4), `capabilities.contract_version` still **0.0.3**
   — this is v0.0.4's release/contract split, not drift.
3. **`/api/v1/stats` endpoint**: `curl localhost:8230/api/v1/stats` →
   200 JSON (totals/by_status four buckets with sum==runs / duration with
   count/synthetic_datasets); any query string → 400 invalid-request.
4. **demo generator (core new feature of this version)**: in the container or on
   the host, `python -m argus.demo seed ./argus-data` (ingested through the
   front door) → refresh the dashboard: every stat card shows API numbers and
   the "Demo data — synthetic, through the normal import pipeline" banner is
   present; the `python -m argus.demo verify` table matches GET /api/v1/stats
   column by column. With an empty DB the cards show real 0 / Not available and
   no banner — both states were already verified in sandbox e2e_v004 steps
   14/15.
5. SSE/concurrency/import: same as v0.0.3.2 checklist items 4–5 (this version
   changed iter_raw to chunked, so concurrent reads no longer stall the reader —
   re-check in passing that the 500 rate stays 0% with no regression).
6. Size/startup: `docker image ls argus` as usual; startup does NOT auto-seed
   (Ruling F1 — seed is a manual operator command).

Status:**NOT RUN** (0/6) — every item awaits execution on Roy's host; this
checklist is itself one of the deliverables.

## v0.0.5 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

The collector plugin is a Hermes-side install (in-repo `collector/hermes/`); the
backend proper has ZERO Dockerfile/compose change this version. Full install
steps live in `README.md` (the Docker / per-runtime install sections); this
section is the cross-check face for the GX10 / sandbox-Hermes first run. **The
wal confirmation hangs on item 1** (design §1 12/02 anchoring fix: the sandbox
self-proof target journal=delete already proved cursor equivalence; the wal
assumption only awaits confirmation on GX10).

1. **state.db WAL confirmation (item 1)**: on GX10,
   `sqlite3 ~/.hermes/state.db 'PRAGMA journal_mode;'` → record the actual
   value. wal → the read-your-commits assumption holds as designed; delete → the
   sandbox equivalence argument applies (single-writer append-only +
   AUTOINCREMENT cursor, task-3-report anchoring table).
2. **F-R3 write-order verification**: does Hermes commit the sessions row first,
   then write that session's message rows (run a session set including a
   subagent, compare both arms' end states). Reverse order would root child
   session facts wrong forever (run-partition divergence) — the sandbox
   write-order measurement is correct; the real host awaits the check.
3. **Live-file concurrency cadence (U6)**: collector resident + real Hermes
   writing state.db continuously for >=30 minutes → reconcile tick with no
   error, dead-letter without abnormal growth, cursor monotonic.
4. **sessions-row UPDATE shape (R2/U7)**: when ended_at/end_reason land (the
   content-hash enumeration arm is immune by design; one look at the
   grace/finalize timing suffices).
5. **cron-scheduled import retirement**: confirm the importer's cron/systemd
   timer entries on the host were removed (DEPRECATED, Roy 12/02 ruling); the
   one-time onboarding backfill (`python -m
   argus.backend.importer ~/.hermes`) still runs at install step 0.
6. **Reading the day-1 conflict wave**: on first reconcile against an old home,
   a batch of seq-conflicts appearing in dead-letter is expected (runbook §3/§5
   boundary table) and goes quiet from tick2; if the second tick still adds
   dead-letter = unexpected, report it.
7. **Install verification**: after the plugin lands in
   `~/.hermes/plugins/argus-collector/`, run one session → visible in
   `/api/v1/runs`, `status()['spooled']` falls back to 0.
8. **skeleton tier (optional)**: set a profile to
   `ARGUS_COLLECTOR_TIER=skeleton` → that run's dashboard detail: the
   superpowers badge and fingerprint evidence remain (the args channel is
   alive), the message body is honestly absent.

Status:**NOT RUN** (0/8) — every item awaits execution on Roy's host; GX10
turned **optional** per the 12/02 ruling (the verification home = the sandbox's
own Hermes, settled in the task-3-report anchoring table).

## v0.0.6 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This version's changes all sit on the read path + interpretation layer + web;
`docker/` deploy files zero diff, collector / Event Protocol / fact stream zero
diff. This section collects the items that ONLY a real machine (with daemon /
with a real old DB) can close:

1. **Old-DB in-place ALTER (headline item)**: take a **v0.0.5-era argus.db** and
   start the v0.0.6 image directly → no startup-log errors,
   `PRAGMA table_info(interpretation)` shows the `recognition` column, and the
   old run's detail page renders as usual (NULL → read-time derivation, no
   backfill). Idempotency: restarting the same DB N times stays green (the
   migration tests already pinned the semantics; one re-check on the host
   suffices).
2. **Startup + version**: `docker compose -f docker/compose.yml up --build` →
   the sidebar InstanceInfo shows **0.0.6**, `capabilities.contract_version`
   stays **0.0.3** (additive does not bump the contract — ADR-0004); startup
   does not auto-seed (R-F1).
3. **seed front door + workflow view**: after `python -m argus.demo seed` in the
   container, open a superpowers run → the cockpit rail renders (nodes/legend/
   recycle arcs/drawer) with zero structural difference against the sandbox
   e2e_v006 screenshots; a plain run → generic view + event-stream pagination.
4. **live push → timeliness (cross-version linkage)**: host Hermes + collector
   plugin pushes an in-progress superpowers session → opening the page mid-run
   reads "No run-end event observed…", and after the run ends a plain refresh
   flips the state with NO restart and NO backfill; markers stored only after
   the record was appended remain visible (the host re-check of the #6
   timeliness pin; the sandbox already proved it in e2e step 5).
5. **Downgrade both directions**: new web dist against an old server (no
   steps/recognition columns) = generic view with zero JS errors; old web dist
   against a new server = extra fields ignored, no crash (the host-face re-check
   of the backward-compatibility iron law; the sandbox pins it via
   vitest/e2e).

Status:**NOT RUN** (0/5) — every item awaits execution on Roy's host; the
v0.0.5 checklist's (0/8) unclosed items are honestly carried on the books, and
this version does not claim to have resolved them.


## v0.0.7 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This version's changes: normalizer / collector-mapper fan-out + importer
tail-append + query read face + openapi additive in ONE place (RunDetail
`artifacts`) + the web file track; Event Protocol / Ingestion / fact-stream
fields, storage DDL, maps, skeleton zero diff (the collector scope lift: design
§7). This section collects the items only a real machine can close:

1. **Old-DB replay recovers artifacts (headline item)**: take a **v0.0.6-era
   argus.db** (with a run containing write tools) and start the v0.0.7 image
   directly → that run's file track shows the write-calls-silent notice "write
   tool calls; no file event observed" (with the "rerun under the same
   dataset-id to recover file evidence" wording); rerun the importer under the
   SAME dataset-id → `rejected=0`, existing events zero-rewritten, artifact
   tail-append, and after a refresh the track flips to data state. (FB-07-1
   fix: the server label does not proxy the DB era — the old "this DB has no
   file evidence yet" arm has retired.)
2. **Version + contract**: `docker compose -f docker/compose.yml up --build` →
   the sidebar InstanceInfo shows **0.0.7**, `contract_version` still **0.0.3**
   (additive does not bump the contract — ADR-0004); the interpretation
   record's `produced_by` stays `argus-backend/interpretation@0.0.6` (the scan
   logic untouched, semantics honest).
3. **Both arms, same DB**: host Hermes + collector plugin run the live +
   reconcile arms against the same run → artifacts converge with the importer
   arm (multiset equivalence), and the drawer's four words (path / worker /
   stage / result) plus the raw hop are reachable on real-DB data, with zero
   structural difference against the sandbox e2e_v007 screenshots.
4. **Truncation negative-case real-host re-check**: in a real home, pick a
   write_file row with args >200 chars and the path deep inside args → the
   artifact event's path is complete (extraction happens before truncation),
   and the lane point plus the drawer title filename are readable (the
   two-row layout after the F-T3-R1 fix).

Status:**NOT RUN** (0/4) — every item awaits execution on Roy's host; the
v0.0.6 checklist (0/5) and the earlier sections' unclosed items are honestly
carried on the books, and this version does not claim to have resolved them.


## v0.0.7.1 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This version's changes: the recognition 5th state (ambiguous — adding a state
does not change the column) + verification derivation v2 (exit_code/status on
the read face only) + tiered relations / nested steps + the four-badge UI /
step expansion / VerificationPanel + stats additive columns + the
fullflow_home fixture family; Event Protocol / Ingestion / storage DDL / maps /
skeleton / taxonomy / semantic-pipeline zero diff, openapi additive only (R7).
This section collects the items only a real machine can close:

1. **Old-DB five-state compatibility (headline item)**: take a **v0.0.7-era
   argus.db** and start the v0.0.7.1 image directly → an existing run's stored
   recognition NEVER becomes `ambiguous` (adding a state only allows new
   projections, never changing old values — Review Focus 1); rescanning the
   same verdict run → interpretation **zero appendices** (the host face of the
   replay-pair pin).
2. **Version + stamp**: `docker compose -f docker/compose.yml up --build` → the
   sidebar InstanceInfo shows **0.0.7.1**, `contract_version` still **0.0.3**
   (additive does not bump the contract — ADR-0004); the interpretation
   record's `produced_by` = **`argus-backend/interpretation@0.0.7.1`** (T1 —
   the conflicts lift moved the scan verdict; provenance: CHANGELOG v0.0.7.1 T5
   section; not a release-number drift).
3. **Real Hermes terminal failure leg**: run a **destined-to-fail** `pytest` on
   the host (tool-layer ok=True, structured exit_code≠0) → the Verification
   panel reads that record `failed` (R14' first layer; the real-host re-check
   of the F-T2-R1 in-flight-leg blind spot — the sandbox already pinned it via
   live_twin).
4. **Full-flow fixture real-DB landing**: import `fullflow_home` with both arms
   → the rail shows Stage→Step→Activity, the internal-step row reads "internal
   steps are not recorded, per source principle", the `ffh-claim-1` outcome
   badge reads "Claimed complete; verification evidence not observed", and
   `ffh-nochild-1` reads "Worker linkage unconfirmed" — the wording matches the
   e2e_v0071 evidence lines word for word.
5. **Analytics large-DB face**: `/api/v1/stats` against a real DB (multi-run)
   returns the additive columns + `missing` denominator; each StatsCards card
   (sample n | missing m) is readable; the token/cost card always shows "Not
   provided by source", never 0. Note /stats is a heavy-aggregation face —
   refetch rides the list-invalidate cadence, do not poll.

Status:**NOT RUN** (0/5) — every item awaits execution on Roy's host; the
v0.0.7 checklist (0/4) and the earlier sections' unclosed items are honestly
carried on the books, and this version does not claim to have resolved them.


## v0.0.8 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This version's changes: Event Protocol additive (run_status + optional
`usage`, owner-1B authorization + declaration RE-PIN) + the six-face stats
deepening (read-time pure derivation, R-B) + backend on-screen strings turned
English (2A) + frontend copy fully Englished + parenthetical explanations
retired + the Analytics views (tokens card / trends SVG / failure facets /
disclosure collapse) + release trio 0.0.8; storage / interpretation / ingest /
sse / spool / maps byte-zero-change, semantic-pipeline §14 append only. This
section collects the items only a real machine can close:

1. **usage-bearing run_status replay (headline item)**: the host's real Hermes
   home (state.db carrying `session_model_usage`) imported through the front
   door → the run_status end state carries `usage`; **rerun under the SAME
   dataset-id** → `rejected=0`, all duplicate, existing payload bytes untouched
   (the host face of the idempotency pin). Note the CHANGELOG §usage semantics:
   on a DB where the usage row only grew after first arrival, a re-import is
   permanently refused with id-conflict (it is a conflict, not a backfill) —
   register it honestly in the ticket; it is not a bug.
2. **mixed-offset cohort through the UI**: the real-DB event clock mixes
   +08:00 / Z notations → the Stats page Trends chart's sum(runs_n) ==
   totals.runs and sum(failed_n) == by_status.failed (the host face of the
   F-T2-R1 parse extreme-value law; the sandbox pins
   `test_trends_mixed_offset_cohort_equality`).
3. **Honest absence on stats-face expansion**: the six new faces have no
   event_id/raw_ref carrier against the real DB → the panel offers no
   click-to-expand (honest, not a defect); the existing carrier paths
   (interpretation evidence rows expanding to the canonical event,
   verification/artifact raw hops) remain reachable on real data as before.
4. **Token & Cost card**: a real home with usage → the seventh card's big
   number = the server canonical sum (may exceed the four columns' sum;
   cache_write counts in), `n runs with usage | missing m` readable; no usage
   source → the single line "Source provided no token or cost data." and it
   counts into missing, **never showing 0**.
5. **Version + EN-copy spot review**: `docker compose -f
   docker/compose.yml up --build` → the sidebar InstanceInfo shows **0.0.8**,
   `contract_version` still **0.0.3**, interpretation `produced_by` still
   `argus-backend/interpretation@0.0.7.1` (this version's scan logic
   zero-change; provenance: CHANGELOG v0.0.8 release-trio section; not a
   version drift); Chrome (sidebar / Runs / Stats / RunDetail /
   Interpretation) zero CJK, zero parenthetical explanations — verifiable word
   for word against the `.superpowers/sdd-v008/e2e_v008.py` evidence lines +
   `docs/copy-en.md` (the corpus demo's Chinese = data, 3A, off the scan
   face).

**v0.0.8-REDESIGN addenda (the R1–R5 knife group, appended to this section):**

6. **Route walkthrough**: on the real machine `#/` = Dashboard (full-width four
   zones + KPI band, no runs table), `#/runs` = Runs Explorer (≥1280
   master-detail / ≤1279 stacked), `#/run/:id` six zones. Stage-click filtering
   goes **only through the worker carrier** (`trace.worker_id ==
   worker.session_id` equality, zero time guessing) — a carrier-less segment
   must show "the stream cannot be narrowed" with the row count unchanged; the
   drill-to-events interaction contract (evidence ref → /events landing) is
   semantically identical to pre-refactor.
7. **Responsive matrix**: 3 routes × 1440/1280/1000/768/390 = 15 cells of
   real-machine screenshots + zero horizontal-overflow assertions (the sandbox
   board `.superpowers/sdd-v008/shots/r5/r5-overflow.json`: 15/15 offPageN=0,
   scrollW==vw); the 768 band shell flips to topnav, and 390 keeps every column
   reachable.
8. **Timeline collision re-measure + zero cross-face**: RunDetail under
   root-width forced 379/461 + natural 1440, the subtree leaf text bbox
   collision pairs must = 0 (the sandbox `r5_shots.py` 0/0/0, same as
   r4_overlap_probe); a real-DB second-level clock's zero-span stage
   (started==ended) must render the **true-position micro-tick** (title carrying
   the two original timestamps) and must NOT stretch to the window end — the
   running-to-end face belongs only to ended absence (the F-R4-R1 amendment
   law).

Status:**NOT RUN** (0/8, of which 3 are redesign addenda) — every item awaits
execution on Roy's host; the v0.0.7.1 checklist (0/5) and the earlier sections'
unclosed items are honestly carried on the books, and this version does not
claim to have resolved them.


## v0.0.8.1 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This version's changes = pure READ face — query-time SDD evidence derivation
(`evidence_grammar` + `steps.derive_sdd_evidence`) + RunDetail additive
`sdd_evidence` (openapi RE-PIN `041871c0…`, required list zero-change) +
semantic-pipeline §15 append + rail tier chips / drawer evidence list +
sdd_home synthetic corpus + release trio 0.0.8.1; events / collector / storage
/ interpretation / ingest / sse / normalizers byte-zero-change (against the
lineage base `ea8ec66`). This section collects the items only a real machine
can close:

1. **Version spot review**: `docker compose -f docker/compose.yml up --build` →
   the sidebar InstanceInfo shows **0.0.8.1**, `contract_version` still
   **0.0.3** (a patch insert does not bump the contract — ADR-0004),
   interpretation `produced_by` still
   `argus-backend/interpretation@0.0.7.1` (this version's scan logic
   zero-change; provenance: CHANGELOG v0.0.8.1 release-trio section; not a
   version drift).
2. **Real-home evidence face**: the host's real Hermes home (a superpowers run
   with a real `.superpowers/sdd/<plan>/` ledger) imported through the front
   door → the rail chip tiering matches the ledger's actual state; every
   evidence row in the drawer expands to the verbatim line of the raw event
   carrying it (this repo's own v0.0.8.1 ledger is ready-made corpus). The
   sandbox corpus uses synthetic clocks; the real-DB offset / worker difference
   face can only be closed here.
3. **Disguised-command real-corpus regression**: any host session run carrying
   `git commit -m '...task-done...'` / `grep -rn task-done` strings → the
   evidence face gets zero mechanical promotion (the real-data anti-regression
   pin of the F-T1-R1 disguise method; the sandbox pins it via famB).
4. **Replay idempotency real-machine face**: re-import under the same
   dataset-id → the evidence face byte-identical position-by-position, the
   canonical rows digest stable (the real-machine twin of the sandbox E leg).
5. **UI real-render face**: drawer-open geometry re-measured at 1440/1280/1000/
   768/390 five-window (collision 0 / overflow 0) + touch law ≥40px + the
   three-tier chip shape+word dual-encoding eyeball re-check; one screenshot
   each of the honest empty states for a non-superpowers run and a
   recognized-zero-evidence run, kept as evidence.

Status:**NOT RUN** (0/5) — every item awaits execution on Roy's host; the
v0.0.8 checklist (0/8) and the earlier sections' unclosed items are honestly
carried on the books, and this version does not claim to have resolved them.


## v0.0.9 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This version's changes: pure READ face — read-time tasks projection
(`argus/tasks.py`, containment edge = session-FK only) + rework derivation
(`argus/rework.py` three decisive signals) + RunDetail additive `tasks`/
`rework` keys (openapi RE-PIN chain `f2d3aaac…`→`bfea40b9…`, required list
zero-change) + workflow lanes / Task Hierarchy / Rework three UI faces + §5.2
reading order + release trio 0.0.9; events / collector / storage /
interpretation / ingest / sse / normalizers byte-zero-change against
`refs/tags/v0.0.8.1`. This section collects the items only a real machine can
close:

1. **Version spot review**: `docker compose -f docker/compose.yml up --build`
   → the sidebar InstanceInfo shows **0.0.9**, `contract_version` still
   **0.0.3** (additive does not bump the contract — ADR-0004), interpretation
   `produced_by` still `argus-backend/interpretation@0.0.7.1` (this version's
   additions = read-time derivation, scan logic zero-change; provenance:
   CHANGELOG v0.0.9 release-trio section; not a version drift).
2. **Real-home task-tree face**: the host's real Hermes home (with a run that
   actually `delegate_task`-spawns) imported through the front door → the
   containment edges match the session-FK actual state, the dependency standing
   sentence is present, a generic (non-methodology) run with task facts still
   shows the tree face (fact gate, not methodology gate — only real-machine
   corpus can close this face); a run with no task facts = honest empty state.
3. **rework real-corpus regression**: a real-ledger run carrying `Task N: fix
   round R/5` lines → instance counts reconcile line-by-line against the
   ledger, the attempt sequence expands to the verbatim raw event; the
   verification-retry lane (kwarg pre-OFF) spot-checks byte-equality against
   existing calls (real-DB re-runs must not change face because of this
   version).
4. **Replay idempotency real-machine face**: re-import under the same
   dataset-id → the `tasks`/`rework` face byte-identical position-by-position,
   the canonical rows digest stable (the real-machine twin of the sandbox E
   leg).
5. **UI real-render face**: lanes/fan geometry re-measured at 1440/1024/768/390/
   360 five-window (collision 0 / overflow 0) + 40px touch floor + drawer
   keyboard open/close; real-data RunDetail reading order (§5.2) desktop +
   mobile screenshots one screen each kept as evidence — the §5.4 matrix's
   65 legs are the sandbox corpus face, reproducible on real corpus only
   through this item.
6. **A-1 exemption-boundary real-data face**: owner 12/07 ruling A = probes
   structurally exempt the two data carriers `task-node`/`task-edges` (the
   sandbox e2e_v008_r5 already 44/44 all green, `7d6df37`). The real-machine
   item = re-run the same ②/⑦ probes on a host real-corpus run, confirming
   the exemption scope is neither more nor less — chrome full-width still zero
   CJK, only the corpus data face exempt (the 3A lineage boundary closes
   through this item).

Status:**NOT RUN** (0/6) — every item awaits execution on Roy's host; the
v0.0.8.1 checklist (0/5), v0.0.8 checklist (0/8), and the earlier sections'
unclosed items are honestly carried on the books, and this version does not
claim to have resolved them.

## v0.0.10 follow-up verification checklist (produced but NOT executed — Docker/GX10 NOT RUN by directive)

This version's changes = pure architectural face (MEP Phase 1):
`argus/profiles/` encapsulation (six typed slots + register-time validate +
freeze) + registry 6th slice + superpowers ported as the first complete Profile
(derivator `methodology=` parameterization, single adaptation point
`steps._evidence_view`, §20 read/withdraw/freeze three methods). **Approval
settlement note (12/07)**: the knife group's back half includes the M3
stop-knife (zero commit) and the M4/M5 two web micro-knives (`8640720`
Tree|List misleading-affordance removal, `18497f8` fact-gate anchor chips) —
the "pure architectural face" claim is henceforth limited to the M1/M2 body;
the web face honestly has two changes (vitest 971→972→988, pytest 1123
untouched). openapi / events / collector / storage / interpretation /
normalizers byte-zero-change against the v0.0.9 tip `aca2438` (Roy personally
approved v0.0.9 on 12/07; the `v0.0.9` tag landed by the controller);
contracts pure append §19/§20 = RE-PIN exempt. Gold standard = fixture corpus
44 endpoints 4-way byte-EQUAL (`e4b868bc…084e9`, `docs/evidence/v010-m2/`).
This section collects the items only a real machine can close:

1. **Version spot review**: the sidebar InstanceInfo shows **0.0.10**,
   `contract_version` still **0.0.3**, interpretation `produced_by` still
   `argus-backend/interpretation@0.0.7.1` — **the deliberate no-bump ruling**
   (this version did not touch the scan logic; derivator parameterization =
   read-time adaptation point; provenance: CHANGELOG v0.0.10 release-trio
   section), not a version drift.
2. **Real-corpus gold-standard twin**: the host's real superpowers run (real
   `.superpowers/sdd/` four-piece set + ledger lines) imported through the
   front door → each of the sdd_evidence / workflow rail / lanes faces
   **byte-identical** to the pre-port render — the sandbox 44-endpoint gold
   standard only proves the fixture corpus face; real-data coverage must be
   reproduced on the host through this item.
3. **Registration dual-gate real-machine face**: hermes carrier
   register→unregister→re-register replay + (if any) second-runtime mount →
   single-table identity (the two gates' writes mutually visible), the §20
   withdraw warning channel **zero false-fires** on the real path; the profile
   freeze slot immutable under the real lifespan.
4. **generic run regression**: a real run of non-superpowers / profile-less
   methodology → the `sdd_evidence` key still **ABSENT** (silent global grammar
   inheritance = forbidden item, real-data proof); the unrecognized run's
   generic view as-is from v0.0.9.
5. **UI-face-change self-proof (approval settlement knife correction)**:
   RunDetail five-window screenshots pixel-compared against the v0.0.9
   baseline — apart from the two registered faces M4 (wide-face Tree|List
   toggle removal, narrow-container list-band flip) and M5 (fact-gate anchor
   chips row below Run Overview), the rest must be pixel-identical; any
   **other** difference = port leakage into the wire plane, report immediately.
   (The original "this version web zero diff" claim holds only for the M1/M2
   body; after M4/M5 it honestly lapses.)
6. **Replay idempotency real-machine face**: re-import under the same
   dataset-id → each derived face read through the profile table
   byte-identical position-by-position (the real-machine twin leg of the gold
   standard).

Status:**NOT RUN** (0/6) — every item awaits execution on Roy's host; the
v0.0.9 checklist (0/6), v0.0.8.1 checklist (0/5), v0.0.8 checklist (0/8), and
the earlier sections' unclosed items are honestly carried on the books, and
this version does not claim to have resolved them.


## v0.0.10.1 follow-up verification checklist (produced but NOT executed — Docker NOT RUN by directive; the patch-insert knife group's sandbox face is already all green)

This version's changes = post-approval patch-insert (precedent v0.0.8.1): trio
0.0.10→0.0.10.1 + M6–M9 knife group + P-093/P-094 closed knives.
interpretation / storage / normalizers / events / openapi / collector
byte-zero-change against the v0.0.9 tip `aca2438` (this knife's per-file
`git diff` re-check = 0 lines); the gold-standard digest `1bfc11af…31f231d2`
unchanged throughout — this section collects only the items a real machine can
close:

1. **Version spot review**: `docker compose -f docker/compose.yml up --build`
   → the sidebar InstanceInfo shows **0.0.10.1**, `contract_version` still
   **0.0.3** (a patch insert does not bump the contract — ADR-0004),
   interpretation `produced_by` still
   `argus-backend/interpretation@0.0.7.1` (scan logic zero-change; provenance:
   CHANGELOG v0.0.10.1 section + query.py provenance block; not a version
   drift).
2. **M8 runner real-corpus face**: the host's real runs carrying 12 new
   runners' (rspec / phpunit / dotnet / maven / gradle / gtest / ctest /
   prove / mix / unittest / nose2 / mocha) actual output → correct
   recognition + the F-M8-1 failure guard (word-first colon vocabulary) with
   zero false-promotion / zero missed verdicts on real variants (the sandbox
   pins it via 68 pins + 6 guard pins).
3. **M9 fold real-render face**: Relations collapse/expand geometry
   re-measured at 1440/1024/768/390/360 five-window (collision 0 / overflow 0)
   + one screen of the zero-edge run's honest folded state kept as evidence;
   the `u1r_*` six-face re-shoot already proved the sandbox corpus face, the
   real-data difference can only be closed through this item.
4. **Replay idempotency real-machine face**: re-import under the same
   dataset-id → each derived face byte-identical position-by-position (the
   real-machine twin leg of the gold standard).

Sandbox-closed faces (recorded as-is): pytest 1212+1 skip, vitest 1003, tsc 0
errors, e2e trio (v0081 30 / v5 23 / r5 44 legs) re-run all green at this tip,
gold-standard digest unchanged, and the CHECKLIST directive-table #3/#5/#6/
#7/#8 build-equivalence legs actually run in the sandbox (see the v0101
release report NOT RUN table).

Status:**NOT RUN** (0/4) — every item awaits execution on Roy's host; the
v0.0.10 checklist (0/6), v0.0.9 checklist (0/6), v0.0.8.1 checklist (0/5),
v0.0.8 checklist (0/8), and the earlier sections' unclosed items are honestly
carried on the books, and this version does not claim to have resolved them.

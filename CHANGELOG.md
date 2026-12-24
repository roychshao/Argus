# Changelog

All versions ship as annotated tags on the branch history (pushed to
`roychshao/Argus`).

## v0.0.19 — Review-hardening wave — 2026-12-24

External review found security holes + repo cruft; this wave closed them and
added CI. All work is comments-only-or-bugfix; the canonical trace model,
product boundaries and the OpenAPI contract are untouched.

- **Backend CORS allowlist (option C)**: the wildcard `allow_origins=["*"]` is
  replaced by a configured allowlist (`ARGUS_CORS_ORIGINS`) plus a localhost
  `allow_origin_regex`. The cross-origin datasource-read feature survives via
  explicitly-configured origins. `/ingest` gained Content-Type (415) and Host
  (400 `invalid-host`) guards, scoped to the write door only — read faces keep
  their CORS-gated behavior.
- **Secret capture exclusion**: `.env` family, key/cert suffixes (`.pem`,
  `.key`, …), SSH keys and credential files (`.netrc`, `.pgpass`, …) are never
  captured — the denylist is checked before any disk read at all three capture
  faces (pre / post / replay). Exact-shape matching, so ordinary files that
  merely contain "env"/"secret" are not over-blocked.
- **Collector no-silent-loss**: `handle()` queue overflow is now counted; a 200
  `/ingest` body's per-event `rejected` dispositions are not counted as posted;
  a 413 split drops non-retryable 4xx instead of re-queueing them. `status()`
  surfaces the dropped count so loss is visible.
- **Dead-code cleanup + version alignment**: the unreferenced `web/src/themes/`
  system, `themes-new.ts`, `theme-system-doc.ts` and orphan `THEME_*.md`
  removed; the live theme system (`themes.ts`) untouched.
- **CI**: `.github/workflows/ci.yml` — backend `uv run --extra dev pytest`
  (Python 3.13) + web `npm ci` / vitest / tsc / vite build (Node 20), on push
  to main and all pull requests.
- **Comment hygiene**: production comments across `argus/`, `collector/`,
  `web/src/` and `theme.css` keep the substantive "why" and strip the
  who/when/ruling archaeology. Comments-only — verified by an identical
  pure-code AST for every changed Python file and a byte-identical
  strip-comments diff for the CSS.

## v0.0.18 — Marking taxonomy + inner-profile client-wiring — 2026-12-20

- **Marking taxonomy: mark-stage / mark-gate / mark-iteration (clean cut)**:
  the progress vocabulary is now three distinct verbs (Roy ruling 12/20, 乙).
  `mark-stage <node-id>` — a worker STARTS a declared node (the worker chip +
  `plan_task` marker); the new stage-declaration verb. `mark-gate <check-id>`
  — a check PASSED at a boundary (renamed from `mark-phase`; clean cut, no
  deprecated alias). `mark-iteration <id>` — a fix-loop attempt (unchanged).
  The collector emits `mark-stage` from child sessions (`trace.worker_id`
  stamped); the convention STAGE step + `argus-progress-mark` skill teach it;
  the backend `_mark_noop` accepts all three. Backend tasks projection,
  frontend, wire contract: zero changes.
- **Inner-profile client-wiring (nested sub-workflow DAG)**: a main agent that
  dispatches a worker whose task is a SEQUENCE of ordered steps (≥2 stages)
  forges an inner profile (standard TOML) for that worker, validates it, and
  names its absolute path in the dispatch context; the worker imports it at
  start (binds, never mints a new run). Single-action workers get none. The
  run-detail dashboard renders a bound worker's inner profile as a nested face
  (DAG / strip / rail — the same projector as the run-level workflow) inside its
  phase expansion; an unbound worker shows a plain summary (absence law — never
  a fabricated workflow). Client-side only: a convention clause + RUN-LAWS
  shape-based trigger; the backend chain (profile_bound + worker_id → inner_meta)
  already shipped.
- **Collector plugin 0.0.13.0**: the mark-stage blade changed the collector's
  marking grammar (`mapper.py`) — `plugin.yaml` bumped minor, and the demo-home
  collector was re-synced (diff-verified identical) so the e2e exercises the
  shipping code, not a stale pre-mark-stage build.
- **Chore**: explanatory CJK removed from comments across the tree (zero-CJK
  rule for tracked code/docs); test bodies and fixture data keep their CJK.
- **Verification**: backend suite 703 passed, 4 skipped (incl. the relational
  release-label trio pin); frontend vitest 544 passed / `tsc --noEmit` clean /
  production build green; demo-home collector diff-identical to the repo.

## v0.0.17 — Marker reliability: pre-import evidence replay + retroactive mark law — 2026-12-19

- **Pre-import replay buffer (collector)**: while a session has no declared
  run, the collector buffers tool-call evidence in MEMORY (per-session,
  bounded) and replays it at the moment `argus import-profile` declares the
  run. Three marker legs mirror live `post_tool_call`: check-hit (command
  string hits a bound check's match tokens -> `stage_marker`),
  `argus mark-phase <id>` -> `stage_marker`, and `argus mark-iteration <id>`
  -> `iteration_marker` (fix-loop replay — Roy ruling 12/19). Plus artifact
  declaration replay (a buffered write/patch whose path verbatim-matches a
  declared workflow artifact -> `tool_call` + declaration). Honest timeline:
  replayed events carry `occurred_at` = the buffered observation time.
  Fail-open: a replay defect never takes down the declaration events. The
  buffer is memory-only — the iron law (no run, nothing stored) is untouched.
- **Retroactive-mark law (progress-mark skill)**: new "Phases completed before
  import" section — when a phase finished before the import, the agent emits
  `argus mark-phase <check-id>` for each check that phase depended on right
  after importing; retroactive marks are sanctioned emissions.
- **A<->C drift pin**: a drift test pins the progress-mark skill's command
  grammar to the collector's regex so the two faces cannot silently diverge.
- **e2e honesty fix**: the honesty guard now checks the real path-form marker
  (the emitted command form, not a prose mention).
- **Verification**: collector suite 89 passed; backend contract/unit suite
  green; live e2e verified (an agent that declared its run before writing any
  code — 4/4 markers flowed, zero drops, zero errors).

## v0.0.16 — Live feed + raw events beautification + empty-card suppression + Windows install support + collector config/observability — 2026-12-18

- **F1: raw events live feed (append-only + cap + resync)**: SSE invalidation
  effect split — events list uses existing `loadEvents(after)` append branch
  (no reset), run_detail continues refetching as before (R1a). New
  `eventsFeed.ts` module with `appendCappedEvents` (cap at latest 500) and
  `needsResync` (status→"live" triggers full refetch to close offline gap).
  `live.ts` comment updated (append-only no longer self-heals via invalidate
  pattern).
- **F2: raw events visual hierarchy (kind-family accent + head/body
  layering)**: Added kind-family accent classes in `theme.css` using existing
  design-system color tokens only (census-guarded). 5 kind families:
  lifecycle (info hue), tool/worker/marker/content (non-hue tonal). EventRow
  head applies family class based on `ev.kind` while preserving
  `rd-event-head min-h-[40px]` touchLaw pin. Head vs body hierarchy
  separation via spacing/typography/contrast.
- **UI hygiene: hide empty usage surfaces**: `statsViewModel` metrics rows
  (Token/Cost) conditionally rendered — no data → rows not in DOM.
  `kpiBandModel` tokens cell conditionally rendered — no data → cell omitted,
  other cells' `colClass` spans redistribute to fill 12 cols (full-width, no
  hole). R2a: brief width-shift during loading accepted (loading is
  momentary).
- **Wording fix**: "Not observed" → "No progress reported" — reflects that
  client agent actively reports progress, not that Argus is passively
  observing.
- **Profile simplification**: Removed `WorkflowBlock.skill_steps` and
  `evidence_classes` (observation-related fields unnecessary when client agent
  actively reports). Updated `V1_LEGACY_WORKFLOW_SLOTS` and tests
  accordingly.
- **Time format**: `fmtTime` uses `en-US` instead of browser locale — raw
  events times always in English regardless of system locale.
- **Verification**: web vitest 544 passed; `tsc --noEmit` clean; backend
  pytest 621 passed / 5 skipped; live-test harness verified (append, resync,
  cap all working). Design doc + plan doc translated to English.


### 12/18 additions (ride this tag — Windows install support + collector config/observability)

Second round of Windows-installer feedback (item #9): the "empty dashboard"
trap — a run must be DECLARED (`argus import-profile`) before a session's
events are accepted, and that prerequisite was undocumented, drops were
silent, and the Windows `.exe` invocation form never matched.

- **drops are now observable** (the iron law itself is unchanged — events for
  an undeclared session still drop): the mapper counts `dropped_no_run`,
  `status()` exposes it, and the gateway log gets ONE INFO line per session
  (never per event — zero spam) carrying the fix command. 5 new tests
  (`tests/test_collector_no_run_observability.py`).
- **`_IMPORT_PROFILE_RE` tolerates `.exe`**: `argus.exe import-profile …`,
  `python.exe -m …`, `.venv\Scripts\argus.exe …` now match (a bare-argus-only
  regex silently missed them → the run was never declared). Bare forms still
  match. The mark-phase/mark-iteration regexes deliberately stay bare-`argus`
  (they match convention STRINGS the client emits, not binary invocations).
- **README**: an IMPORTANT callout (a run must be declared before events flow)
  + a "Why is my dashboard empty?" troubleshooting section.
- **not done (owner ruling)**: observer mode (`auto_declare_runs`) — rejected,
  it tensions with the iron law. The double-escape hardening — skipped: Roy
  verified (hermes_cli/plugins.py:1328 passes hook args as a dict; Win32 folds
  consecutive backslashes in drive-letter paths) that `open()` is unaffected.


Responds to the Windows-installer feedback (Python 3.14 / Node 26 /
`core.autocrlf=true`). Windows is a supported Argus target.

- **collector config default is now cross-OS** — `_default_config_path()`
  anchors to the plugin's own directory (`config.toml` next to `config.py`)
  instead of a hard-coded `~/.hermes`, so it resolves the same on Windows
  (`%LOCALAPPDATA%\hermes`) and Linux/macOS (`~/.hermes`). The installer hit
  this: a home-relative default missed the config on Windows.
- **`scripts/settle_merge.sh` now ships** — it was gitignored but a contract
  test asserts it must ship + be executable, so a clean clone failed. Removed
  the ignore rule and tracked it (mode 100755).
- **`.gitattributes` added** — `* text=auto eol=lf` so byte-pinned contract
  files keep identical bytes on checkout; a CRLF checkout on Windows would
  break their sha256 pins.
- **README** — Windows `xcopy` install variant for the collector; a `## Versions`
  section clarifying the three version numbers (release / package / plugin);
  the native-install section now builds the dashboard (`npm run build`) before
  the backend serves `web/dist`; the client-skills section names both skills
  (`argus-profile-forge`, `argus-progress-mark`) with concrete copy commands
  and a post-install checklist.


- **collector: persistent config file** — the Hermes collector reads its
  settings from `~/.hermes/plugins/argus-collector/config.toml` (or
  `$ARGUS_COLLECTOR_CONFIG`), precedence config file > env vars > defaults,
  resolved per key. A present-but-invalid file or an unknown key logs a warning
  and falls back — never silent. The install README's `export` env vars were
  ephemeral (a custom backend vanished on terminal close / gateway restart);
  the file persists. 12 unit tests (`tests/test_collector_config.py`).
- **K6 leg (c) re-pinned** (owner ruling, Roy 12/18) — the 22KB→6KB
  argus-profile-forge simplification (95a9a52) split the prompt across
  SKILL.md + LAWS.md + RUN-LAWS.md and retired the machine-embedded
  VALUE-DOMAIN block for a hand-written table. The leg-(c) pins now read the
  whole package and pin the new structure (five must-answer things; the
  value-domains section names the schema as its source). Single-source
  enforcement stays in legs (a)+(b). Full suite: 641 passed / 4 skipped.


### run-declaration root fix (F1–F7) + import-grammar hardening A/B (ride v0.0.16) — 2026-12-18

The "empty dashboard" root cause: a run was minted only when the profile READ
succeeded, so an import whose path failed to open (MSYS `/c/…` mount form,
quoted path with spaces, flags before the subcommand, cwd-relative default
home) minted NO run — every event the session emitted was dropped and the
dashboard read permanently dead. Fixed at the root, in order:

- **F1 `61565fd`**: mint the run on the import grammar-MATCH (the command
  ran), not on read success; the bind defers and self-heals on a later tool
  call once the file is readable. A failed re-read on an already-declared
  session never re-mints (no orphaned live run).
- **F2 `1743d3c`**: MSYS candidate-chain path resolution (`/c/…` → `C:/…`) —
  git-bash mount paths now open.
- **F3 `8a021af`**: import grammar captures quoted paths (double/single, a
  path with spaces) and tolerates flags between the binary and the
  subcommand.
- **F4 `440cf15`**: a deferred bind logs ONE INFO line per session — the old
  bare-except silence is gone; the gateway log now says WHY a run is unbound
  and how to fix it.
- **F5 `1dbb5c2`**: the CLI's default profile home is `~/.argus` (was
  cwd-relative `./argus-data`), matching app/demo/store — CLI, backend, and
  probe agree on one home; the forge skill's auto-trigger check follows.
- **F6 `f95930a`**: `argus.probe` reports declaration health: minted-but-
  unbound run count + ids (derived read-only from the store), the
  `~/.argus/profiles` file count, and the last deferred-bind path. Store
  resolution mirrors the backend (ARGUS_DB/ARGUS_DATA env, else `~/.argus`);
  the store opens mode=ro, an absent store is reported absent, never created.
- **F7**: README "Why is my dashboard empty?" + the IMPORTANT callout updated
  for the new behavior (probe first, deferred-bind log line, quoted/flag
  grammar); IMPORT.md gains "What the import declares" + the `~/.argus`
  default note.

Follow-on from the 2026-12-18 snake-game live diagnosis (a run that never
showed + a ghost run), verified against the real code before fixing:

- **A `c012f48`** (false-negative): the grammar's three alternatives assume a
  bare binary — a quoted binary (`"C:/…/argus.exe"`, raw `"` or the JSON `\"`
  form) broke the match, so the run was never minted + every event dropped (the
  empty dashboard, with no error). Fix: tolerate an optional closing quote after
  each binary; verified against all 10 diagnosis cases.
- **B `85cccb1`** (false-positive): `_pre_tool_call` scanned the WHOLE args
  string, so prose in memory/write_file/patch fields quoting the command minted
  a ghost run + misattributed the session's early events. Fix: scan ONLY the
  command-carrying fields (`COMMAND_KEYS`), keyed on field-NAME shape
  (runtime-agnostic, not a tool_name whitelist). Verified against the actual
  Hermes tools (terminal → `command`, execute_code/browser_exec → `code`;
  process_manage/computer_use carry no command field).
- **Windows test cross-platform `fd8f918`**: `select.select` on pipes (Windows:
  sockets only) → background thread + `queue.Queue`; the exec-bit assertion →
  `os.name=="posix"` guard (`exists()` stays cross-platform). Test-side only.
- **Docs `c72b481`**: README step 5 (quotes around the binary OR the profile
  path are both fine) + the forge skill's IMPORT.md PATH-fallback note.

Suite: 669 passed / 5 skipped (the 5 are the known environment set).


## Unreleased — live worker-chip faces (the 12/17 live-test fix)

- **the live chip carrier was unreachable**: the subagent bridge chip on a
  workflow node reads the phase<->worker fact "worker W STATED phase P".
  The only live carrier is a `stage_marker` with `trace.worker_id` (a
  worker's `argus mark-phase` command) — but the chip face read ONLY the
  tasks projection (`plan_task` markers), which live Hermes runs never
  produce (the demo corpus synthesizes them). In a live run NO node ever
  carried a chip and the worker's inner workflow DAG was unreachable in
  the UI, even though the binding facts (`worker_profile_bind` +
  `inner_meta`) landed perfectly. Found by the 2026-12-17 live test (T3).
- **backend: `phase_workers` face** (run_detail, ADDITIVE optional): the
  phase<->worker facts derived query-time from worker-stated markers —
  the marker's `stage_name` resolves to a declared node either as the
  node id DIRECTLY, or as a check id some node's `done_when` references
  (`check:<id>` — the same resolution the done overlay uses). Pure
  (`observation.worker_phase_facts`, stdlib-only, zero argus imports).
  No fact -> the key stays ABSENT (the absence law — never an empty
  carrier). The frozen Event Protocol is untouched (read-plane additive).
- **backend: `inner_phases` on each worker entry** (ADDITIVE optional):
  the worker's OWN inner-face observation — the inner declaration x the
  WORKER's events x the WORKER's stored decl rows, through the SAME
  `derive_phases` + `mark_done` engine as the run-level face. ABSENT
  when the inner declaration carries no artifact path (the absence law
  rides) or the worker is unbound.
- **frontend**: `pickPhaseWorkers` (phaseModel) consumes the wire face
  with the tasks-face derivation as the fallback; the worker inner face
  prefers the wire's `inner_phases` (the tasks projection stays its
  fallback). Wire types additive-optional (api.ts).
- **client contract (additive)**: the forge skill's Worker law now tells
  the worker to mark the PARENT-NAMED check when the delegated work is
  truly done — that marker (carrying the worker identity) is how the run
  records that THIS worker executed that phase. The client emits no new
  signal (the `mark-phase` convention command IS the sanctioned
  emission); nothing derived is stored; absence is never 0/empty.
- Verification: backend pytest 621 passed / 5 skipped (12 new chip-face
  tests, TDD red->green); web vitest 531 passed; `tsc --noEmit` clean;
  live re-run asserted (ground truth: API + sqlite — never the client's
  self-report).

## v0.0.15 — workflow nodes as status balls + collector session-cwd fix — 2026-12-17

- **workflow nodes as status balls**: the DAG carrier's nodes are now BALLS
  (circles) filled with the status hue + a shape glyph (check / cross / ring /
  ? / hollow) for the dual-coding law — the label and status word are pulled
  OUT below the ball and wrap in a foreignObject (no boxes, never clip). Edges
  reconnect ball-to-ball; the rework arc dips under the whole node face.
  Roy 12/16: nodes as balls + color, no boxes; text pulled out, wrap when too wide.
- **collector relative-import session-cwd fix**: a relative `import-profile`
  path now resolves against the agent session's cwd (hermes public plugin API
  `session_cwd`) — never the gateway process's cwd, where the collector runs.
  Absolute paths pass through untouched. An unresolvable relative path falls
  back to the raw arg so `open()` fails and the bind drops (the iron law:
  never fabricate a profile_id).
- **validate-profile skill laws**: the profile-forge skill now tells the agent
  to `validate-profile` (a DRY RUN that stores nothing + mints no run) BEFORE
  `import-profile`; adds the structure laws validate rejects (L2 forward-DAG,
  L6 strict gate, RC2 `on=` placement) + the must-answer-5 artifacts law
  (`carries.kind = "event"`, byte-for-byte path form).
- Verification: backend pytest 525 passed; web vitest 525 passed; `tsc
  --noEmit` clean; live agent-in-the-loop e2e PASS (62 events, 4/4 phases,
  profile bound via the session-cwd fix).

## v0.0.14 — repo-wide Englishization + theme build-fix — 2026-12-14

- **repo-wide de-Sinicization**: every Chinese string/comment translated to
  English (zero semantic change) across ~136 tracked files — run in parallel
  via subagents; the contract + sentinel files re-pinned by hand. Functional
  CJK kept where it IS the subject under test: real captured session fixtures,
  simplified/traditional detection char-sets (`eval/` + evidence build
  scripts), CJK-mask / fullwidth-paren test inputs, the zh→EN copy comparison
  column.
- **honest re-pins** (no bypass): `contracts/argus.openapi.yaml` and
  `semantic-pipeline.md` §1–§15 changed language → their sha256 pins updated
  with drift recorded (`test_contracts`, `test_storage_migration_v006`,
  `test_v009_h1_tasks`). backend API version stays `0.0.10.3` — golden digest
  untouched (red line).
- **theme build-fix**: finished the two light themes (gruvbox-light,
  solarized-light) — added their 12 runtime-consumed status/accent fields from
  the v2 palette (fixes `undefined` CSS vars when selected) and made 28
  unconsumed / v2-style fields optional → `tsc --noEmit` clean, unblocking
  `npm run build` (`tsc --noEmit && vite build`). Pre-existing since v0.0.13.
- **Workflow Demo removal finished**: dropped the orphaned route/import/render
  + `WorkflowDemo.tsx` (the nav itself went in v0.0.13).
- Verification: backend 459 passed/1 skipped; web vitest 505 passed; `tsc
  --noEmit` clean.

## v0.0.13 — run project grouping + theme system v2 — 2026-12-14

- **run project grouping**: optional `project` field on profile meta; project
  derived from the profile binding; project filter on the runs list.
- **theme system v2**: 134-field `ThemeConfig` (`themes-new.ts`), 9 dark +
  2 light themes, ThemeSettings page (`#/themes`) with live preview, red FAIL
  edge labels, gruvbox accent orange → cream; removed the Workflow Demo nav +
  CopyButton; demo data (nested workflow + bound-worker inner profile).

## v0.0.12 — cut-time hygiene — 2026-12-14

- runtime-integration-guide: retired `derive_run_id` (run_id is now an
  import-minted UUIDv7); a post-reset session is a child → cannot mint → its
  events drop → the run terminates by event starvation.
- design docs (explicit-run-lifecycle, run-profile-binding) marked implemented
  + approved.
- WorkflowDagChip.test: pinned the anchored-expansion backward-arc yield.
- Verification: backend 441 passed/1 skipped; web vitest 504 passed; `tsc` clean.

## v0.0.11 — collector reorganization + repo cleanup + client skill into repo — 2026-12-13

- **collector reorganization (Route B)**: cut the hollowed-out Hermes live collector entirely, reorganized into `collector/hermes/` as a standalone
  minimal version (8 observer hooks → CanonicalEvent →
  `POST /ingest`; stdlib-only, does not import `argus`, host side needs no Argus install). Other
  runtime collectors leave space as sibling directories.
- **client skill into repo**: `skills/argus-profile-forge/` (forge + import profile).
- **README rewrite**: added three sections — Docker launching backend+dashboard, each runtime installing collector
  plugin (currently only hermes), client side installing skill + importing profile.
- **Cleanup**: cut SDD process docs `docs/superpowers/` (35 plans + 15 specs; conclusions already recorded in
  vault / this CHANGELOG / ROADMAP) + outdated `docs/collector-install.md`
  (references the cut old collector files, new README already covers installation).
- backend API version unchanged (`0.0.10.3`) — bump would move `/api/v1/instance` → golden
  digest (red line, only jumps after Roy sign-off + full harness re-pin).
- Verification: full set 413 passed/0F, `hermes plugins validate` + `doctor collector/hermes/`
  green (8 hooks registered), E2E truly runs through (events land + `/api/v1/runs` queryable).

## v0.0.10.2 — Honesty insert version (Stage-0 honesty blade) — 2026-12-10

owner 12/10 "open" approval (System 1 pivot roadmap phase 0). v0.0.11 rollback
(`f7b0341`) after, a behavior-fix insert version on the v0.0.10.x line, convention precedent v0.0.8.1/
v0.0.10.1. Three places of "treating unknown as known" silent defaults changed to honest output:

- **H1** `runtimes/hermes.py`: `end_reason` is an unmapped unregistered wording →
  `unknown` (originally borrowed `done`). Known corpus 0 triggers (census see plan file)
  = golden neutral.
- **H2** `adapters/superpowers.py`: delegate stage with no goal / no child title
  keeps factory `kind="other"` (originally fabricated `plan_task` into task plane).
  Existing behavior pin `test_unlinked_delegate_defaults_to_plan_task` →
  re-key `test_unlinked_delegate_stays_unlabeled` (nameset diff = that line,
  disclosed here).
- **U1** `dashboard/plugin_api.py`: added honest-unknown census
  (`GET /census`, pure function `census_from_runs`) — ADR-0005 trigger condition 1's
  measurement track. Zero wire-side touch.
- Contract: **§22 pure additive** (H6 400 truncation registration, H7 recognition fifth-state code supplementary note;
  §1–§21 verbatim discipline observed — inline insertion violating §15/16/19 additivity guard then switched to
  append section, lesson into ledger).
- **H3** `collector/skeleton.py`: fingerprint scan fail-open **turned vocal** (warnings.warn;
  return value and all wire bytes unchanged) — fingerprint channel failure no longer impersonates "legitimate unrecognized".
  Red line adopts DECLARED AMENDMENT convention (three sentinel legs h1/k1/v0081 add arm +
  authorization citation, behavior-level keeper = this blade 2 differential legs).
- **H4 (Knife-3, owner "H4 do" 12/10) tool_result `ok` three-stating**: historical arm
  (normalizers role_tool/analyzer) and live arm (collector mapper) unified
  to "only say what is read" — readable with no failure marker = true, read failure = false, **unreadable /
  blocked / cancelled / status absent = field entirely not written** (iron law 2 absence,
  no null emitted nor guessed). Read side zero change (`steps._ok_of`/carrier gate already
  None-safe — this blade self-proves via existing code). Contract side = ToolResultPayload
  `required:[ok]`→optional (pure relaxation, not breaking, CONTRACT_VERSION stays 0.0.3);
  openapi full-file pin RE-PIN `bfea40b9→6cab6c70` + frozen-aggregate bilateral equivalence proof
  `ddf7264b` (BASE/current minus roster bit-identical = zero drift outside roster) + h1/m1
  openapi guard leg declares revision arm + required-list leg registration exemption; red line normalizers/
  collector two files go DECLARED AMENDMENT×3 legs. Behavior pin re-key×2
  (test_sources malformed leg True→None, mapper blocked/cancelled param
  False→absent, both cite owner ruling).
- H5 (min() tie-break) actually read code = v0.0.7.1 T1 already fixed, closed not redo.

release trio 0.0.10.1→0.0.10.2 (APP_BASE re-pin `91c8ba48…`→`5028bcf4…`,
only diff = version line + comment); STORAGE pin byte-zero unchanged (this version storage zero touch).
Gate: board **1251P+1S 0F** nameset 1252 (H1/H2/U1 seven legs + H3 two legs + H4 seven legs),
golden zero drift (incl. bulk-10k/m2 port side), vitest 1004 (+1 chip source pin),
tsc/build clean, openapi schema legs green.
plan=`docs/superpowers/plans/2026-12-10-v00102-honesty.md` +
`2026-12-10-v00102-h4-tristate.md`.

## v0.0.10.1 — Post-approval insert version (patch-insert: M6–M9 + P-093/P-094) — 2026-12-07

owner 12/07 ruling: the blade group after v0.0.10 approval (M6–M9 + P-093/P-094 + ROADMAP
v0.0.11 opening section) closed via **insert version** = `v0.0.10.1`, convention precedent = v0.0.8.1
(`24608ab`/`4deaee4`). release trio 0.0.10→0.0.10.1
(`query.RELEASE_VERSION` + `app.py FastAPI version` + `test_backend_api`
pin; APP_BASE re-pin `e70d78ea…`→`91c8ba48…`, only diff = version line + comment);
`CONTRACT_VERSION` stays **0.0.3**, `PRODUCED_BY` deliberately stays **@0.0.7.1**
(scan logic zero move — see below).

### Blades collected this version (item-by-item attribution)

- **M6** (`bab9956`) Methodology ladder retired + in-zone ordering refresh — pure web side
  (RunDetail), ladder outdated narrative removed, order re-arranged within zone.
- **M7** (`8676cc8`) evidence-gated debt knife — evidence gate live-derived,
  skill_steps bridge retired, Literal→str (zero wire touch), TEST_OBSERVED moved
  byte-ident, global test-recognition family + web roster; DEBT account = **5 landed
  + 8 REJECTED** (evidence listed, review seat independently re-derives golden standard four runs same hash).
- **M8** (`418158f`→`002ffb3`, fix `64762d2` = F-M8-1) global runner table
  **7→19 rows** (rspec/phpunit/dotnet/maven/gradle/gtest/ctest/prove/mix/
  unittest/nose2/mocha, all official cite); wire golden ×4 byte-equal;
  F-M8-1 = failure guard word-first colon vocabulary (order-free).
- **M9** (`086c49a` + figure reshoot `0221206`) Relations fold — in-room disclosure
  convention (aria-expanded + edge-count summary + empty-state default fold), pure rule
  `runModel.relationsDisclosure`; report six v009-u1 era side with `u1r_*`
  reshoot against current tip (original images honestly kept, history not rewritten).
- **P-093** (`d19135b`) conflict dual-row fixture gap-fill — dual task-kind parent
  conflict out model + view two sides, wire-shaped payload verbatim refs; negative control
  = h2-M2 mutation (`===1`→`>=1`) dies exactly at these 2 pins.
- **P-094** (`41bc05d`) merge-trailer discipline law-ized — settlement merge always via
  `scripts/settle_merge.sh` (precise trailer + dirty tree immediately reject); inventory 30 lacking
  trailer merge pinned at tag lineage = **zero rewrite**, forward-looking only.
- **ROADMAP v0.0.11 opening section** (`cadfbbd`) — Q6 redefined = Hermes Kanban
  methodology (not started).

### Impact on v0.0.10

**Zero wire drift** = this closure's headline: interpretation/storage/normalizers/
events/openapi/collector vs `v0.0.9` tip `aca2438` per-file `git diff`
= **0 lines**; golden standard digest `1bfc11af…31f231d2` since M2 **unchanged
after every blade** (M6–M9 + P-093/P-094 throughout rechecked; this blade against final tip actually runs
golden_wire = 43/44 legs byte-equal, only differing leg = `instance`'s version
label field 0.0.10→0.0.10.1 = trio itself, swap leg rebuild matches original hash,
`docs/evidence/v010-101/golden-reverify.txt`). Board: pytest **1212 passed
+ 1 skip**, vitest **1003**, tsc 0 errors.

### Open items

docker host side **intact** — `docker/CHECKLIST.md` v0.0.10 list (0/6) and
earlier sections' open items honestly carried, this insert version does not claim to solve them; v0.0.10.1 section new items see that file.

## v0.0.10 — Methodology Architecture Convergence (MEP Phase 1: Strategy+Specification+Registry) — ✅ Roy 12/07 personally approved delivery (blade group M1/M2 + M2-1 + wrap-up blade T4 + combined report blade + M3 stop-blade + M4/M5 micro-blades)

owner 12/07 MEP ruling finalized (`docs/instructions/2026-12-06-v009-owner-decisions.txt`
+ ROADMAP v0.0.10 section = scope canonical). Branch cut from v0.0.9 tip `aca2438`
(v0.0.9 also got Roy 12/07 personal approval — tag `v0.0.9` landed by controller, lineage is
v0.0.8.1→v0.0.9 full chain). This version **zero new feature side** (M4/M5 two micro-blades = UI honest side
fix, not feature expansion — see blade group settlement section): turn the methodology layer from scattered code into **registered data**
— Methodology Evidence Profile
(strategy+specification+registry, SPL variation discipline; "Hybrid" term retired) landed as
registry 6th slice, superpowers ported into the first complete Profile, acceptance relies on **golden standard measured
byte-by-byte equivalence** not a claim.

### Laws (newly established this version, item-by-item)

- **Profile = pure Python module of six-block typed slots** (`meta/identity/grammar/
  workflow/conformance/gating`), enumerated declaration, **zero runtime schema validator**;
  register-time validate-before-mutation (malformed profile never half-lands) +
  passing gate immediately freeze (trust-after-register, §19/§20 freeze law).
- **Single-table law (§19)**: live table only = `argus.profiles.PROFILES`; direct gate and
  runtime-slice gate write **the same object** (object identity proven by test), registry `profiles()`
  is that object — no second data source, no drift.
- **Withdraw law (§20 withdraw law)**: three slices (fingerprints/workflows/profiles)
  withdraw only pop keys whose "table still points to **the same object** and has no co-owner" — cross-gate replacement or shared object
  when **keep + warning** (honest downgrade, never silent spec↔table drift); M1 recheck caught out
  M-C/M-D two holes exactly this law's closure.
- **Single adaptation point + read law (§20)**: methodology→grammar rows resolution only happens in
  `steps._evidence_view` **one place**; derivator `methodology=` is keyword-only
  param, default `None` = binds module table original object = **all existing calls byte-equal**;
  **no-profile has no evidence side — forbids silent inheritance of global rows** (M1 review risk item,
  closed; §15 safety-direction law as-is). `EVIDENCE_METHODOLOGIES` demoted to compatibility data.
- **runtime neutrality (owner 12/07 mid-order, §20)**: Profile must not depend on runtime
  — matcher field zero runtime token (reflective all-six-block audit + 10-token roster dual-verify),
  identity fingerprint cross-runtime **dual-arm portability golden** passes first run.
- **Golden standard acceptance law**: port behavior preserved or not = same corpus new/old wire JSON (44 endpoints)
  SHA-256 **4-way equivalence** (before×1 + after×2 + committed manifest,
  `e4b868bc2fc4…084e9`); scrub only `created_at` + `interpretation_id` two
  declared fields, **no-scrub attack** recheck raw diff = exactly 12×2 declared leaves, content minus id
  byte-by-byte same — golden standard itself is the "global rollback" ban's mutation killer (MUT-1: rollback
  immediately golden standard shifts + 4 tests red).
- **Fingerprint registration authority single-point**: profile identity section is the authoritative declaration side,
  `RuntimeSpec.fingerprints` is the bridge carrier (same regex object, not a second source).

### Red line and contracts

`contracts/argus.openapi.yaml`, `argus/events.py`, `collector/`,
`storage.py`, `interpretation.py`, `ingest.py`, `sse.py`, `normalizers/`
vs v0.0.9 branch tip `aca2438` **byte zero move** (this blade per-file `git diff --stat`
recheck = 0 lines; normalizers/ is permanent pure-read-plane red line, built-in profile
assembly lives at `runtimes_registry` module tail = §7.4 red-bar compliant). contracts
`semantic-pipeline.md` = **§19 + §20 pure append** (minus lines 0, §1–§18 verbatim
unchanged) → **RE-PIN exempt**, sentinel pin values unchanged. import direction lint new file
`tests/test_import_direction.py`: `argus/profiles/` = pure data leaf, never imports
backend (reverse guarded by test). v0.0.9 red-line roster 1→15 items (declared deviation ②: item-by-item equivalence list
-ized, other six files still hard zero diff).

### Blade group and review settlement

- **M1** (`67313f7`→merged `b1bccd4`): profile mechanism + registry 6th slice + §19;
  board 1093 green, fakeflow carried assets zero diff. Recheck **APPROVE WITH MINORS**:
  M-C cross-main withdraw hole, M-D cross-gate pop hole (reproduced on live), M-3 shallow non-immutable (pre-freeze-law
  transitional hole), M-4 lint scope overclaim, M-5 cosmetic (§19 title stray § =
  fix-neither, sentinel pin same word) — **all merged into M2 close**, withdraw account in §20 three laws.
- **M2** (`da80ee5`+`864839b`+`3173e1d`→merged `bc628de`): superpowers full
  Profile port (adapter 455→~190 lines: data = re-export single block, stayers = decisive
  rewriter = identity-plane code, profile does not carry judgment, spec §3) + derivator parameterization +
  §20 + bidirectional trap RED→GREEN pair. Recheck **PASS** (review seat self-built worktree re-derive
  before tip independently reproduce golden standard 4-way EQUAL, scrub attack, four mutations, 1123=1120+3
  count reproduced). Three declared deviations item-by-item approved (§20 add, K1 roster 1→15,
  `FIX_ROUND_RE` stays module = second data source ban, listed M-5).
- **M2-1 (only MINOR, test-strength)**: registry gate freeze pin slot is existing
  tuple = assertion idles (remove freeze all green). Closed in place `3e3a6e1` (review-minor quick knife,
  before this wrap-up blade): change to carry **mutable inner-slot
  line** (dict slot→TypeError) + **negative control** (mutation remove freeze→that test must red, measured
  RED then re-green) — empty pin turns from coverage to real pin.
- **M3 (stop-blade, `644e072`→`b60a245`)**: owner 12/07 order "if have then must do" opens dependency-side
  knife, then according to order **stop-blade** — zero commit (only walks 20-step survey), worktree + branch cleared.
  Direction changed by owner to "remove misleading source" = M4.
- **M4 (`8640720`, baseline `0243006`) — misleading affordance removal law (owner ruling
  "just remove the tree option directly")**: TaskHierarchy's Tree|List toggle entire set
  removed (button + aria-pressed roster) — **an option that changes no fact side is not an option**,
  keeping = misleading users into thinking there is a choice. Inclusion nesting (F-1 fact layer) kept as wide-side only face;
  list face **always in DOM**, narrow container flips face (lanes-face mode, zero JS width
  branch); `Dependencies: Not observed` disclosure line as-is. pin re-pinned in place + 1 new
  regression pin: vitest **971→972** all green zero loss, pytest 1123 intact (diff all in
  web). Before/after evidence `docs/evidence/v010-m4/` (seed 42, @1440/@390).
- **M5 (`18497f8`, baseline `bc2d5f4`) — anchor navigation fact-gate law**: RunDetail anchor
  chips row = Run Overview directly below, list produced by **pure derivation `anchorModel`**,
  with section mount same ds gate — **unobserved sections must not imply existence on navigation side**
  (absence face zero chip, empty-shell section zero chip, declared-empty face belongs to rendered so kept);
  label = section accessibility name, real button + scrollIntoView absolutely not href-hash (F-T4-R1),
  narrow viewport wrap no horizontal scroll (@390/@360 overflow 0 measured). IntersectionObserver
  current-view highlight **deliberately not done** (zero JS branch safety then overall omitted, ruling see m5-report).
  vitest **972→988** (40 files) all green zero loss, pytest scope proof = diff all in
  web + evidence. Before/after evidence `docs/evidence/v010-m5/` (@1440 strip + click
  landing + @390 wrap face).
- **deferred into register (prose zero omission)**: adapters re-export retired eight edges = migration
  §8.5 renaming knife scope; `test_interfaces.py:43` import side belongs to rewriter side stayer —
  NOTES-1 already in its §3 roster footnote.

### review wording correction

- M1 account "deferral doc not scoped" → §19 adds one sentence declaring coverage-matrix check
  belongs to port knife (M2 already implemented that check), docstring "leave to implementation knife" reference synchronously corrected —
  reading §19 and reading spec §4.2 no longer "omitted requirement vs deferred requirement" two faces.

### release trio 0.0.10 (version-string red-line exception agreement, same blade)

`query.RELEASE_VERSION` + `app.py FastAPI version` + `test_backend_api`
pin three layers moved together; `tests/test_extensibility_fake_runtime.py` APP_BASE hash
same blade re-pin `d1d73847…`→
`e70d78ea51d782244134aba802f52ed5aeb7c17b3b15d81c9779612c7b06375a`
(app.py full diff vs v0.0.9 branch tip = version line + two comment lines).
`CONTRACT_VERSION` stays **0.0.3** (this version openapi byte zero move — not even additive
has), openapi info.version stays 0.0.2.
**`interpretation.PRODUCED_BY` deliberately stays `@0.0.7.1`**: v0.0.10 did not move any
**scan logic** — `interpretation.py` vs v0.0.9 branch tip **0 lines diff** (its
only steps entry `classify_recognition`'s scan path as-is); `steps.py`'s
diff entirely limited to **query-time view side**: `derive_sdd_evidence`'s keyword-only
`methodology=None` (default binds **same batch module table objects** = byte-equal by
construction) + read gate `evidence_plane_open` — both **never enter storage,
never enter revision comparison tuple**, with v0.0.8.1 (derive_sdd_evidence first voyage),
v0.0.9 (tasks/rework pure view) same case. Declared ruling: derivator **signature** indeed
moved (§20 adaptation point parameterization = this version scope ③'s body), but the stamp follows **the scan
logic that produces the interpretation record**, not read-time derivation signature — re-stamping equals swearing a lie about existing
records (old records were not produced by different logic); "behavior preserved" by golden standard
4-way byte-EQUAL **measured** not stamped. "stamp follows scan logic, not
release label" precedent (v0.0.6/0.0.7.1/0.0.8/0.0.8.1/0.0.9) verbatim reused,
**no bump**. UI display layer has no fourth version constant (sidebar reads `/api/v1/instance`).

### Board (T4 wrap-up blade measured)

- pytest full board **1123 passed + 0 skipped ×2** (run1 194.80s/run2 173.95s,
  count consistent = post-M2-1 baseline 1123 finalized, zero loss); sentinel/REDLINE/APP_BASE
  pins same board all green.
- vitest **971 passed** ×2/tsc **0**/build green **423.16 kB** (with v0.0.9
  same size — this version web byte zero diff side-proof).
- e2e trio ×2 (this blade rerun, retained `.superpowers/sdd-v010/t4-e2e-*`):
  `e2e_v0081.py` **30 legs ×2 byte-identical**; `e2e_v5.py` **23 legs ×2**
  (only diff = per-run event-id digest one line, after normalization byte-identical — v0.0.9
  report point 7 caveat reused); `e2e_v008_r5.py` **44 legs ×2 ALL GREEN**
  (only diff = ④ leg embedded pytest execution seconds, after normalization byte-identical; that leg re-proves
  1123 passed).
- **M4/M5 board finalized (approval settlement blade re-measured — this section's final numbers; above 971/423.16 kB
  is T4-moment board, honestly kept)**:
  vitest **988 ×2** (chain 971→972(M4)→988(M5), 40 files, zero loss)/
  tsc **0**/build green **423.45 kB** (+0.29 kB = anchor chips + band flip
  CSS — "same size" side-proof at this point honestly fails, web diff belongs to two micro-blades body). pytest
  **1123 passed + 0 skipped intact** (M4/M5 and this settlement blade vs argus/contracts/
  tests byte zero move — settlement blade rechecks once all green). e2e trio each one run all green (retained
  `.superpowers/sdd-v010/m4-e2e-*`/`m5-e2e-*`; r5 embedded pytest 1122+1
  skip = environmental dispatch same as A-3 case).
- opencc simplified-to-traditional sweep: this version's new Chinese has zero simplified characters (two chars are s2t per-character false positives, word examples
  correct).
- Docker/GX10 **NOT RUN** — `docker/CHECKLIST.md` v0.0.10 section 0/6, prior
  versions' open items honestly carried.
- ROADMAP v0.0.10 section to "implementation done awaiting approval" + **do not flip flag, do not tag, do not merge**
  — approval gate at Roy. v-next register: P-091 mechanism leg already merged M1/M2 (commit refs
  into line, grammar_scoped wire branch + Q6 dual legs still open = not removed); P-092 design into register
  (implementation not started); P-093/P-094 register table open; P-095 REJECTED archived as-is.
- Delivery report = `docs/evidence/argus-v010-delivery-report.md` (compact version, eleven
  sections); **wrap-up delivery (combined v0.0.9 + v0.0.10 report, owner 12/07 order) =
  `docs/evidence/argus-v009-010-combined-report.pdf` (this blade, 12/07;
  HTML source + build script same repo, format follows argus-v008-0081-combined-report precedent)**.
- **Approval settlement (this blade, 12/07)**: Roy order "approve 0.0.9, 0.0.10" — ROADMAP two sections
  to ✅, this section and v0.0.9 section title to "personally approved delivery"; combined report with
  `docs/evidence/build_v009010_combined.py` re-pin re-produced (tip10 = `d433328`
  lineage, pin foolproof this blade passes gate). tag `v0.0.9`/`v0.0.10` by controller
  landed — this blade does not cut tag, does not merge (house = branch + tag delivery).

## v0.0.9 — Task Hierarchy · Rework Analysis · Workflow Visualization · UI Refinement — ✅ Roy 12/07 personally approved delivery (blade group N1/H1/H2/K1/W1/U1/F1 + design blades D1/D2; this section = wrap-up blade T4)

owner 12/06 directive (`docs/instructions/2026-12-06-argus-v009-instruction.txt`
= scope canonical) five groups: v-next register account settling, Task hierarchy, Rework
analysis, Workflow visualization, UI refinement. Branch cut from v0.0.8.1 tip
`686cc89` (those two versions Roy 12/06 personally approved tag in lineage). **Pure READ side**:
new data all read-time pure derivation (`argus/tasks.py`, `argus/rework.py` two new
modules + `steps.derive_verifications`'s keyword-only `attempt_trace`),
not entering storage, not entering revision comparison tuple (R-B iron law reused from v0.0.6 "reading record
must distort" lesson); zero new event kinds, collector/Event Protocol zero move — all derived from existing
facts.

### Laws (newly established this version, item-by-item)

- **Inclusion edge only recognizes FK**: task tree's parent edge only source = `worker_spawned`'s
  trace worker→parent_worker_id (normalizer session-FK walk, decisive
  reference not inference); task-level parent edge and **all dependency edges** have no carrier
  in current event model = always `Not observed` (standing sentence, not absence). Name similarity, temporal adjacency, spawn
  order, same run, prose declaration **never** generate edges (anti-inference six-form mutation proof).
- **Missing target not repaired only declared**: cycle/duplicate id/missing target/conflicting parent edge rendered as-is
  unresolved + data-quality warning, provenance kept, not silently rearranged into fake hierarchy.
- **rework three decisive signals** (rest all not counted): ① ledger `Task N: fix round
  R/5` line grammar (v0.0.8.1 LEDGER_LINES same table same source — `FIX_ROUND_RE` lives
  in `evidence_grammar`, downstream zero re-parse, R15 extension); ② `order_notes`
  phase-rank retreat (= dashboard hotspot same unit, equivalence pin); ③ failed→
  re-run chain (kwarg default OFF, existing calls byte-equal). linkage graded
  confirmed/inferred; no denominator no make rate, cause never inferred ("Observed
  repetition; cause not inferred." standing note).
- **Connector grammar**: solid line = explicit fact; sequence only walks time-axis positioning;
  parallel only claimed where interval overlap provable; never by adjacency make causal edge.
  lanes side = steps projection's second side (rail as-is); task identity belongs to lane1 not hung on lane → run-level side carries column.
- **fact gate**: `tasks` key presence = that run has task fact (not methodology gate);
  rail/evidence/order_notes belong to methodology semantic layer maintain methodology gate — generic-face
  audit (16 shots/DOM dumps) per-column finalized.

### Red line and contracts

`argus/events.py`, `collector/`, `storage.py`, `interpretation.py`,
`ingest.py`, `sse.py`, `normalizers/` vs `refs/tags/v0.0.8.1` byte zero move
(pure READ side self-proof; this version diff 97 files all in read/web/docs side).
openapi = **pure additive RE-PIN** chain `041871c0…`(v0.0.8.1)→
`f2d3aaac…`(H1 `tasks` side)→**`bfea40b9…`**(K1 `rework` side, current board;
REDLINE_SENTINELS pin value recompute matches) — required list zero move, '-' content lines
per blade = 0 (W1/U1/F1 zero backend diff = zero RE-PIN). `semantic-pipeline.md`
§16 (task derivation law) §17 (rework three-lane law) pure append.

### Blade group and review settlement

- **N1** (register account settling blade `a7aeef4`+`27c31b1`+`b9580f3`+`4aaca15`+
  `6b4d480`): M-B4 (`{" "}` carrier + render text pin×2), F-FIN-B1 (ghost
  class **deleted** + global class-guard defense — incidentally surfacing ds-section/
  ds-tooltip two documented-negatives, listed as owner optional not touched),
  F-FIN-B2 (describe five→six) removed (commit + test/render dual evidence);
  wt-seg ≤390 slivers exception + zone-6 +10px trade-off re-review **maintain registration**
  (not-absorbed reason has render evidence, not silent). review PASS.
- **H1** `9d3ae07`: read-time tasks projection + RunDetail additive `tasks` +
  fixture matrix (single-parent-multi-child/nesting/dependency-no-inclusion/independent/missing-target/dup-id/
  cycle/four-state/cross-worker). review PASS (4 independent mutations die as designed).
- **K1** `1ac4f3f`: rework derivation three lanes + additive `rework` wire +
  sentinel `bfea40b9`. review PASS (four-state ending, gap_ms walks V1 law,
  dashboard equivalence pin, 4 mutations die).
- **H2** `8be7c85`: Task Hierarchy UI (Tree|List, 360px list side,
  dependency always Not observed standing sentence, fact key hung tree F-1 law). review
  PASS; M2 find (dual **task-kind** parent conflict fixture coverage gap) =
  **P-093 into ROADMAP formal register** (code correct, `>=1` mutation green belongs to fixture side).
- **W1** `7680e1c` + fixups→`94a85af`: workflow lanes + run-level
  Rework zone (§3.3 hung Verification family fact gate = F-2 route) + node
  drawer adds rework/tasks lines. review PASS (47 legs dual-arm green, 10 law
  mutations all die, vitest reconciliation 0 loss); 4 P3 routed U1.
- **U1** `53a3e7c` + fix blade `4baea76`: §5.2 reading order landed (rework +
  verification moved above artifacts, six-zone pin source note) + W1 P3 all closed.
  Recheck **PASS WITH FOLLOW-UP**: P2-1 (dense fan precise same-edge bucketing→
  18 overlap frames on demo-42-r01) fix = **proximity bucketing** (threshold 34% =
  .wf-node-slot max-width law inference provable zero collision), demo collision 18→0,
  collision legs changed to hit demo body into matrix; §5.4 matrix 65 legs 0 RED.
- **F1** `f1f0d2b` (settlement blade): dual-seat final review Seat B 0B/1MAJ/1MED/3MIN —
  MAJOR-1 (fan threshold no source pin) closed = source pin literal 34∪CSS equivalence pin + adversarial
  geometry fixture 6 tests into register (mutation 34→20 three sides hit red = teeth present); A-2 (e2e_v5
  dead wt-v5 pin) closed = root rollback chain re-pin 23 legs ×2; A-4/MINOR-3 =
  **P-093/P-094 into formal register**; MINOR-2 = git history sentinel adds
  `.git` skip guard (actual check 8 files not 7, no-git copy 8 skipped 0 error).
  **A-1 kept red pending = owner awaiting ruling** (subsequently 12/07 owner ruling A closed — see below
  "A-1 settlement" entry and delivery report point 9).
- **A-1 settlement (owner 12/07 ruling A, T4 absorbed between blades — steering honestly recorded)**:
  chrome probe adds **structural exemption**, scope exactly task data carrier
  (`[data-testid="task-node"]`/`[data-testid="task-edges"]`; ⑦ DATA
  list same-style widened) = ruling 3A (run title = corpus data) lineage extension, **not per-string
  exemption**; rest chrome/copy side scans as usual. `e2e_v008_r5` current **44 legs ALL
  GREEN** (walker change + ruling original text into register `7d6df37`,
  `docs/instructions/2026-12-06-v009-owner-decisions.txt` last segment verbatim).

### review wording correction

- **sentinel definition clarification (K1 review)**: REDLINE_SENTINELS pins **file
  content hash** not commit pointer — "RE-PIN effective" claim henceforth always by
  `sha256sum` recompute match (this section's chain values recomputed accordingly).
- **pytest count baseline drift to F1 honestly reported (H1/H2 review)**: en-route each blade reported
  "1008+1" "812+57" etc. counting methods inconsistent (describe rename, skip environment diff);
  F1 finalized = **1039 passed + 0 skipped** (this board scratch sufficient),
  `test_backend_storage.py` hung skip dispatch environment diff note one line (A-3).
- **"1035+4" not code red (W1)**: three runs all /tmp 512M tmpfs residue (profile-
  lock shared workshop + basetemp full), single-file rerun immediately green — finalized by reviewer
  runs retained, not closed by environment excuse (lesson already into ledger).
- **ledger sentence grammar kept (U1 fix blade)**: "1 rework instance attach(s)…"
  as-is unchanged — reviewer explicit both-or-neither + wire byte-identity law,
  this blade no revision authorization (reason into u1-fix-report.md, not omission).
- **RunDetail header zone number changed back to truth (U1 fix blade P3)**: Verification
  = 4, Artifacts = 5 (§5.2 reading order is presentation order not zone number).
- **ROADMAP v0.0.9 Scope entry two-char simplified-to-traditional fix (T4 opencc sweep)**: two simplified chars corrected to traditional in place — 12/06 work-start line
  residue, not semantic change, fixed per zero-simplified rule and honestly registered.

### release trio 0.0.9 (version-string red-line exception agreement, same blade)

`query.RELEASE_VERSION` + `app.py FastAPI version` + `test_backend_api`
pin three layers moved together; `tests/test_extensibility_fake_runtime.py` APP_BASE hash
same blade re-pin `1c6d4c99…`→
`d1d73847ae30ff4f230a712ac01f62f6af9c1d7135f1943a9679106e5cd19590`
(app.py full diff vs tag = version line + two comment lines). `CONTRACT_VERSION` stays
**0.0.3** (additive not raise contract — ADR-0004), openapi info.version stays 0.0.2,
**`interpretation.PRODUCED_BY` deliberately stays `@0.0.7.1`**: what v0.0.9 adds is
**read-time derivation** (tasks projection H1, rework K1), interpretation **scan
logic zero change** — `interpretation.py`/`storage.py` vs tag byte zero move,
`steps.py` only diff is `derive_verifications`'s keyword-only
`attempt_trace` (default False = existing calls byte-equal; and scan path only
steps entry `classify_recognition` zero move). With v0.0.8.1
`derive_sdd_evidence` exactly same case — "stamp follows scan logic, not release label" precedent verbatim reused (v0.0.7/0.0.8/0.0.8.1), **no bump**. UI display layer no fourth version constant (sidebar reads `/api/v1/instance`).

### Board (T4 wrap-up blade measured)

- pytest **1039 passed + 0 skipped** (this board finalized; vitest chain
  812→869(H2 +51 reconciliation 0 loss)→948(W1 +79)→962(U1 +14)→965
  (fix +3)→**971**(F1 +6 adversarial geometry) — only increase not decrease zero loss)/tsc 0
  /build green **423.16 kB** (F1 before/after same size).
- e2e = `.superpowers/sdd-v0081/e2e_v0081.py` **30 legs ×2 all green byte-equivalent** + `.superpowers/sdd-v008/e2e_v5.py` (after F1 re-pin) **23 legs
  ×2 all green** (run1==run2; only diff = per-run event-id hash, after masking verbatim
  same — digest caveat see delivery report point 7).
- §5.4 render matrix (`docs/evidence/v009-u1/`) 65 legs 0 RED;
  before/after screenshot chain = `v008-redesign`→`v-before`→`v009-w1`→
  `v009-u1`.
- **A-1 = closed (owner 12/07 ruling A, not this version's introduced defect)**:
  `.superpowers/sdd-v008/e2e_v008_r5.py` once 41/44 — 3 red all ②/⑦ chrome
  probe hit 5 demo corpus `goal_excerpt` task titles = **source data render**.
  owner ruling A = probe structural exemption for task-node/task-edges two data carriers
  (3A lineage) → **44/44 ALL GREEN ×2** (`7d6df37`; T4 this blade rerun retained).
- Docker/GX10 **NOT RUN** — `docker/CHECKLIST.md` v0.0.9 section 0/6,
  prior versions' open items honestly carried.
- ROADMAP v0.0.9 section to "implementation done awaiting approval" + **do not flip flag, do not tag, do not merge**
  — approval gate at Roy (directive §0/§7). P-091/P-092 maintain frozen awaiting MEP ruling;
  P-093/P-094 register table open.
- Feature face also see v0.0.9 + v0.0.10 combined report
  `docs/evidence/argus-v009-010-combined-report.pdf` (12/07, part two all;
  approval package = `docs/evidence/argus-v009-approval-package.pdf`).

## v0.0.8.1 — Superpowers Evidence Grounding — ✅ Roy 12/06 personally approved delivery (blade group T1–T3 + micro-blades T2f/T2g + wrap-up blade T4)

owner 12/05 core law: **what the agent says itself is not evidence — only what lands in
contract files per the superpowers skill counts**. This version = pure READ side: query-time three-level evidence derivation
(`argus/steps.derive_sdd_evidence` + grammar table `argus/evidence_grammar.py`)
+ RunDetail additive `sdd_evidence` + cockpit-rail tier chips/drawer evidence
list + synthetic corpus `fixtures/synthetic/sdd_home/` + DoD walker
`.superpowers/sdd-v0081/e2e_v0081.py`. Branch cut from v0.0.8 tip `a5998ac`
(v0.0.8 still in human review — rebase-on-fixes rule). Scope ruling = design §4 all A
(1A script+green pairing, 2A per-run attribution, 3A rail chip + drawer, 4A conflict dual-row).

### Evidence law (three-level + conflict + dedup, item-by-item)

- **mechanical** — command-side tool_call by **call position** calls registered script
  (`SDD_SCRIPTS` five names: task-done/task-brief/task-start/review-package/
  sdd-workspace) and paired tool_result is green (structural `exit_code==0`, else
  live-arm status). F-T1-R1 disguise method: name wrapped in single quotes inside another command's argument
  (`git commit -m '...task-done...'`, `grep -rn task-done`,
  `cat scripts/task-done.sh`) = agent's words in command clothing — **zero claim**;
  `make task-done` no match = acceptable low claim. Red/unanswered (green=false/null)
  never promoted — missing data != pass.
- **file-landed** — dual-channel (controller ruling v0081-T1): (1) write-semantic tool
  (`WRITE_CHANNELS`, path hits contract grammar and **content** carries ledger line);
  (2) append command (cat/tee/printf/echo `>>` or `tee -a` contract path)'s
  **byte-by-byte** carries ledger line. Non-contract-path redirect = zero claim.
- **claim-only** — same line type only appears in assistant prose (message event):
  status = `not_observed`, **never promoted** (ADR-0002).
- **Conflict law (4A)**: claim and ledger disagree → dual-row side-by-side + grading, no cause attribution.
  **Strongest dedup**: same row multi-channel take strongest, tie take earliest seq. **Attribution law (2A)**: evidence
  line counted in **the run that actually wrote it** (per-run stream, cross-run pointer not double-counted — §15 wording already converged to this sentence per R4 ruling).
- **Grammar table single-source** (R15 purity law extended to evidence side): path table 5 rows (per-row SKILL.md
  provenance) + ledger line type 7 classes (incl. 7th type identity header) + script table
  + dual-channel table + CLAIMS perfect-form narrow shape — all live in `argus/evidence_grammar.py`
  (stdlib + hashlib, zero I/O); derived code zero methodology vocabulary (source-code scan pin).
- **Non-goals (design §3, this version zero overreach)**: no filesystem I/O validation; no parsing
  verdict content semantics (recognize line shape, not read mind); no building evidence
  grammar for non-superpowers methodology (seam = descriptor, expansion left to v0.0.9+); no chat NLP — claim-only
  only relies on "has claim no carrier" negative judgment.

### Red line and contracts

`argus/events.py`, `collector/`, `storage.py`, `interpretation.py`,
`ingest.py`, `sse.py`, `normalizers/` (incl. maps/hermes.toml) vs lineage
base `ea8ec66` byte zero move (pure READ side self-proof pin
`test_redline_files_zero_diff_vs_base`); `steps.py` only append
derive_sdd_evidence (query-time pure view — not entering storage, not entering revision
comparison tuple, v0.0.6 "reading record must distort" lesson). openapi = **pure additive
RE-PIN** `041871c093e7f4c82f473af0125e0c68f931b842b177fd868fd08d5f96c27854`
('-' content lines = 0; required list zero move — R7; three new components
SddTaskEvidence/SddEvidenceLine/SddScriptRun into `V0081_T1_NEW_COMPONENTS`
exclusion list, aggregate pin **not** re-folded). `semantic-pipeline.md` §15 pure append.

**KEEP+DECLARE (F-T1-R5 ruling, convention against false-kills)**: `contracts/argus.openapi.yaml`
since this version contains **two places with owner verbatim CJK quotes** (a "Task N claims complete — ..." line and a
"missing data != pass" line, from design §1/§4) — contract canon citation, not UI copy; 12/04
all-English directive governs the on-screen side, not applicable to this file. **Future zh→EN sweep blades forbidden from converting these two lines**:
conversion would break the canon citation and trigger sentinel re-PIN; if rewriting is needed, owner must separately approve
and declare provenance in the same blade.

### Blade group and review settlement

- **T1** `41286b8` + fix `f8ded41` (reviewer own recipe + controller independent
  probe replay 7/7): F-T1-R1 disguise method + counter-example refresh + trailing-`\b` pin; R2
  `contract_paths` whole-path fix; R4 §15 one sentence becomes truth. Board 935+1.
- **T2** `fee0681` (review **PASS**, 0 mandatory): sddEvidenceModel pure layer
  + three-level chip (shape + word dual-coding) + drawer per-task + dual honest empty state.
- **T2f** `3a0aa80` + **T2g** `d87ad7f`: F2 four-badge independence source-code pin completed, F4
  meta-window two channels share same rows source, F5 nits (copy table absorbed + script name remove
  dual-display + useMemo dep). **Correction registration**: controller once accused
  T2f "source unified" of lying at render layer via DOM probe — **falsification revoked**: product code correct since T2f, what was red
  is the probe's `" · meta"` space matcher (innerText separates inline spans with newlines).
  Lesson: before accusing a claim of faking, first falsify the probe itself; component path pin (railRows real path) + NULL
  side-proof already filled, the road of self-built fixture phases covering the gap is blocked here.
- **T3** `0373d8b`: sdd_home five families (full-mechanical/file-landed-only +
  disguise trap/claim-only trap + conflict pair/two honest empty states) 83 events, **only via front door**
  `/ingest origin=live` (no secret-key shortcut); replay byte-equal.
  F-T3-R1 (`.*review.*` path row lacks positive-example side) by **T4 this blade closed**: famB adds
  `printf 'Task 8: minor (deferred): review notes attached' >>
  …/task-8-review.md` + streams rebuild (decisive recompute byte-equal) + walker
  door-side leg — grammar lines 25/25 all have positive-example side.
- **review wording correction (F1/F2/F3 text blade, this section is the carrier side)**: T2 report
  tier-swap mutation "9 RED" corrected to measured **5 RED** (kill true, count error);
  "four-badge independence pin" at T2 time only had CSS argument — T2f already filled source-code pin, wording and
  reality now consistent; "backend `_artifact_stage` twin" demoted to honest wording = **hint-lane
  law verbatim reused (only containment)** — evidence rows on the line have no worker_id carrier,
  client side can't apply second ownership gate (`web/src/stepsModel.ts` comment already changed).
- **T5 disguise wrap-up blade (final-A audit, owner 12/06 three rulings same blade)**:
  **F-A1+F-A2** — command side changed to match on `_mask_shell_text` grammar view (same-length
  mask: depth-0 quote regions and heredoc body blanked, quote characters and line structure kept):
  `;`, `&&`, `>>` inside quotes/heredoc are agent's words in shell clothing, no longer
  segment-start or redirect — `git commit -m '…; task-done 5 …'`, heredoc doctrine body,
  `echo "…>> ledger …" > /dev/null` all **zero claim**; real grammar (`a; bash
  scripts/task-done 2`, `true && task-done 2`, `cat >> ledger <<'EOF'`)
  verbatim as before. Reference path (`>> "$F"`) consequently demoted to low claim = safety direction, noted.
  **F-A3 = ruling A**: file-landed adds "landing confirmation" side — write/append's **paired
  result structurally red** (exit_code≠0, or live-arm status ruling vocabulary) → **zero claim**
  (line directly discarded, not demoted to claim-only; symmetric with 1A), **green or unanswered (no third data
  source) → file-landed as before**. _pair_stream is the only pairing carrier (reuse, not raising a separate
  law); write side from "only scan tool_call" upgraded to slot re-scan carrying paired result — wire
  shape zero change (no new field, no new enum, openapi untouched, no RE-PIN).
  **F-A4 unchanged**: file-landed proves auditable landing, not that content is true.
  Seat A attack matrix 18 probes all converge (7 BREACHED lines turn to no-evidence/
  claim-only, 11 controls item-by-item as before), and whole batch permanently pinned into
  `tests/test_v0081_attacks.py` (new 25 pins, incl. F-A3 three-state: red→zero lines,
  unanswered→keep, green→keep).
- **T5b comment disguise micro-blade (seat-B addendum F-B5)**: `_mask_shell_text` adds third
  disguise channel — depth 0, word-start (line-start/blank/after `;`&`|`) 's `#` from blanking to line-end
  (bash at word-start `#` executes nothing); word-middle `#` (`a#b`) as before is grammar, inside-quote
  `#` does not open comment, real grammar before `#`/next line as before claims. B-N1/B-N2 two breaches
  turn to zero claim, `tests/test_v0081_attacks.py` new 6 pins (3 attacks + 3 bidirectional
  control), gate 963 + 4 skipped.

### release trio 0.0.8.1 (version-string red-line exception agreement, same blade)

`query.RELEASE_VERSION` + `app.py FastAPI version` + `test_backend_api` pin
three layers moved together; `tests/test_extensibility_fake_runtime.py` APP_BASE hash same blade
re-pin `0aedc7d7…`→
`1c6d4c990cc4887b89f5bf56c5a39530c2f036ed799ed64ba1753a84ca745e97`
(app.py full diff = version line + comment). `CONTRACT_VERSION` stays **0.0.3**
(additive not raise contract — ADR-0004), openapi info.version stays 0.0.2,
**`interpretation.PRODUCED_BY` deliberately stays `@0.0.7.1`**: this version interpretation
scan logic zero change (derive_sdd_evidence = query-time pure view, not touching record
plane) — "stamp follows scan logic" precedent (v0.0.7/v0.0.8) reused. UI display layer
no fourth version constant (sidebar reads `/api/v1/instance`).

### Board (T4 wrap-up blade measured)

- pytest **935 passed + 1 skipped** (worktree 932+4 = TMPDIR-conditional
  diff, reconciliation consistent; baseline 855 → only increase not decrease, zero loss; this version +72 pins + fix round +8)
  /vitest **812 passed** (801→811(T2f +10)→812(T2g +1), only increase not decrease)
  /tsc + build green.
- e2e = `.superpowers/sdd-v0081/e2e_v0081.py` (A front door 83 events/B **27
  evidence cells** expanded to raw twin verbatim/C three-level law + seven line types + five scripts + disguise zero claim
  /D dual empty-state key absent/E replay idempotent (28 duplicate, face byte-equal, raw plane
  83 rows digest stable)/F UI side/G meta-window converge) — **two consecutive rounds all green
  30 evidence lines ×2**, output byte-equal
  (`.superpowers/sdd-v0081/e2e-v0081-run{1,2}.txt`).
- Docker/GX10 **NOT RUN** — `docker/CHECKLIST.md` v0.0.8.1 section 0/5,
  prior versions' open items honestly carried.
- ROADMAP v0.0.8 ** + ** v0.0.8.1 ✅ flag**both not flipped** — all awaiting Roy approval
  (approval gate, this blade does not flip for them, no tag, no merge).

## v0.0.8 — Advanced Observability + site-wide Englishization — ✅ Roy 12/06 personally approved delivery (five blades T1–T5 + wrap-up blade T6)

Statistics deepening (T2 scope items completed one by one) + site-wide UI copy Englishization (frontend + backend on-screen strings,
zero parenthetical explanation); scope ruling see design §4 (Roy 12/04: **1B 2A 3A 4A**). All new
statistics = `query.py stats_view` read-time pure derivation (R-B iron law: not entering storage, not entering
revision comparison tuple — pin rerun proof); token data goes Event Protocol additive.

### Red line declaration rewrite (effective this version, owner-1B authorized)

`collector/spool.py`, `normalizers/maps/hermes.toml`, `storage.py`,
`interpretation.py`, `ingest.py`, `sse.py` byte zero move (T6 wrap-up blade recompute
`git diff --quiet refs/tags/v0.0.7.1^{commit}` six files all ZERO).
`argus/events.py` and `contracts/argus.openapi.yaml` since this version from "zero diff"
changed to **additive-only + same-blade declaration RE-PIN** (REDLINE_SENTINELS comment agreement, per-blade
registration): sentinel chain `5257dbde…`(v0.0.7.1) → `e0f49291…`(T1 usage) →
`2902ac3c…`(T2 StatsResponse) → `7aba9420…`(T3 language) → `68f4c86f…`
(T3 fix) → `a7565444…`(R3b duration additive) → `eceb2dca…`(R5 docs
wording) → `d2f0ecfe…`(V1 invalid_n) → `8aefca27…`(V-T trends wording) →
`442e1343…` (V4a unbucketed_failed_n) → **`1a370048…`** (V-cycle final review settlement
blade F-B1: `trends.unbucketed_runs` description's reachability parenthesis lie-retracted-corrected — only
DESCRIPTION text 2 lines, structure zero move; current board; pin value see
`tests/test_storage_migration_v006.py` REDLINE_SENTINELS, sha256sum
recompute matches). Event Kind vocabulary table (9 values) never moves; openapi required list
vs `refs/tags/v0.0.7.1^{commit}` per-component byte identical
(`test_openapi_required_lists_zero_diff_vs_base`). events.py vs tag's
full diff only one line '-' = run_status frozenset adding `usage`'s declaration side.

### T1 — `run_status` terminal-state payload optional `usage` (`e2a410f` + `5b3b91b`)

Eight optional sub-fields (input/output/cache_read/cache_write/reasoning_tokens,
estimated/actual_cost_usd, cost_source); no data = `usage` key **entirely absent**
(`_drop_absent`, no empty object emitted). Import arm from state.db `session_model_usage`
by explicit `(session_id, model, billing_provider)` ordering accumulation = floating-point SUM order
bit-determinism (two-store opposite-insertion permutation pin `5b3b91b`); cost_source single non-NULL value
only emerges, else absent (no fabricated label). Reconciliation arm via `fact_sig` excludes
usage key from run_status = live mirror never dead-letters because of usage. derive_all pure raw replay honestly reports
usage absent (raw plane column mapping display unchanged) — deviation registered, not design omission.

### T2 — stats_view six-side deepening (`4d4756f` + `09d45d5`)

`GET /api/v1/stats` additive six sides: `by_tool` (name-FIFO pairing, pending
third state), `worker_perf` (delegation stream only, fold walks existing `_project_status` —
interrupted never enters done), `failure_facets` (exit_code histogram by result event
dedup, by_stage_kind, zero cause vocabulary = ruling 4A), `bottleneck` (same cohort
nearest-rank p50, rework hotspots = count not attribution), `trends` (≤7 day=hour,
>7 day=day two-end closed-interval pin; every bucket in interval must emerge, no-carrier bucket all null — 0 is a claim),
`tokens` (field sum only on facts having that key; absent≠0). cohort law
sum(runs_n)==totals.runs, sum(failed_n)==by_status.failed by **parsed-event
clock extremes** defines range (F-T2-R1 fix: mixed-offset store no longer misses run;
`window.since` display-side grammar as before). Honest absence per side: missing{n/missing_n}.

### T3 — backend on-screen strings to English (ruling 2A; `a5bd887` + `af93316`)

Constant single-point: `check_grammars.NOT_OBSERVED_BASIS` =
"Command finished normally; outcome not observed.";
`query.TOKEN_COST_ABSENT_REASON` = **"Source provided no token or cost
data."** (source-layer wording — after 1B contract can carry usage, contract-layer negative sentence when new data exists
becomes a lie, so T3 fix blade per ruling rewritten; that reason string only renders on n_runs_with_usage==0 leg,
never appears when data is present — dual-leg pin
`test_absence_reason_renders_only_when_usage_absent`). relations basis
fragments, 52 SKILL_STEPS titles (SKILL.md verbatim English + evidence anchor
`docs/evidence/skill-step-inventory-2026-12-04.md` + provenance spot-check leg),
openapi 22+2 zh description language lines (zero shape lines).
`semantic-pipeline.md` §14 pure append: state→wording mapping law zero revision, only
language changed. Language law dual scan: source-code AST zero Han literal scan + five wire render legs true-value probe
(F-T3-R2, mutation M1 dual kill).

### T4 — frontend copy all-Englishization + parenthetical explanation retreat (`ab6611d` + `01d2e58` + `933538a`)

`web/src/**` 26 files on-screen strings 3523 CJK chars→0; `copy.test.ts` language law:
zero CJK, zero full-width (…), zero " (...)" explanation tail — parenthesis scan walks RAW segment set + per-hit
content suppression (F-T4-R7: only parenthesis bodies containing code grammar are suppressed, prose no longer self-exempts);
semantics changed to be carried by badge shape/panel position/layered chips/title + truncate single-line system.
`index.html` lang→en. zh→EN contrast full table see `docs/copy-en.md` (245 pairs = 231 T4
+ 14 T5, e2e/T5/T6 cite this table, both sides must not free-translate).

### T5 — Analytics view (`9bd80e6` + `d5e5132`)

StatsCards seventh card **Token & Cost**: big number = server canonical sum
(`missing.token.value`, can be greater than the four-column sum — cache_write also counted, openapi
declaration on file; frontend forbidden from self-summing to fabricate — F-T5-R1 discrimination pin `d5e5132`); all absent = single line
`TOKENS_ABSENT_LINE`, same as backend constant bytes (cross-layer source-code pin). by_tool table
(Unanswered = honest third column), worker_perf fold card, FailureFacets,
TrendChart pure hand-computed SVG (zero chart library; no-carrier bucket = line break point + hollow ring, observed 0 =
solid point — null≠0 visualization). InterpretationPanel evidence list into **default collapsed**
existing disclosure mode (Roy 12/04 progressive disclosure directive; measured 236px→1142px,
+906px secondary detail goes back one strike). Expansion honest: six new sides zero event_id/raw_ref carrier →
does not provide click-open expansion (honest absence); existing carrier paths (interpretation evidence rows,
verification raw hop, artifact raw hop) expansion as before.

### usage semantics (F-T1-R2 declaration duty, item-by-item honest)

1. **First-arrival fact** (import-first + usage column grows after): same-store re-import for that run_status
   by id-conflict permanently rejects (rejected=1 always persists), store bytes never overwritten (R1 front-door
   law) — **re-import in this case is a conflict, not backfill**; store keeps first-arrival (possibly outdated) value,
   read side honestly counts as "present". This is a documentary duty declaration, not defect concealment.
2. **Twin facts**: one run can also hold two run_status (live seq and import seq
   coexist). stats parsing law (`_usage_fact` + openapi declaration + dual pin): run status
   walks existing last-by-seq run_status law; run usage reads **the last one carrying non-empty
   usage** run_status — twins counted only once, neither duplicated nor erased
   to zero by no-usage twin (dual-present leg additionally pins last-by-seq wins).
3. **live-first arm**: push side (mapper.py zero move) never carries usage; reconciliation arm by
   fact_sig excluded key judges db-side usage mirror COVERED skips — that run keeps
   usage-less terminal state, honestly counted into missing_n (not 0); runs never lived have
   import leg carry usage into store (eventual consistency).

### release trio 0.0.8 (version-string red-line exception agreement, same blade)

`query.RELEASE_VERSION` + `app.py FastAPI version` + `test_backend_api` pin
three layers moved together (`2cd3b7b`); `tests/test_extensibility_fake_runtime.py`
APP_BASE hash same blade re-pin
`a86be898…`→`0aedc7d794ee6651980cfaf4edd6ae8d3e2191c024d52e9ae84b2f7412be0ea2`.
`CONTRACT_VERSION` stays **0.0.3** (additive not raise contract — ADR-0004), openapi
info.version stays 0.0.2. **`interpretation.PRODUCED_BY` deliberately stays
`@0.0.7.1`**: this version scan logic zero change (interpretation.py + storage.py vs
tag zero diff), "stamp follows scan logic" precedent (v0.0.7) reused. UI display layer
no version constant found — sidebar runtime reads `/api/v1/instance` (v0.0.5 "missing layer" lesson
review: grep full chain no fourth layer).

### Glossary (T3 proposal + final review recheck; frontend side full table see `docs/copy-en.md`)

Terms adopted for backend on-screen strings to English (ruling 2A), one word one translation, with constant/fragment as single point:

| Original (on-screen fragment) | English (effective this version) | Lives at |
|---|---|---|
| Command finished normally, outcome not observed | "Command finished normally; outcome not observed." | `check_grammars.NOT_OBSERVED_BASIS` |
| Source provided none (event contract has no token/cost fields) | "Source provided no token or cost data." | `query.TOKEN_COST_ABSENT_REASON` |
| temporal proximity | temporal proximity | relations basis (produced lane 3/candidate proximity) |
| missing child session | missing child session | relations basis (worker-identity arm) |
| explicit delegation event | explicit delegation event | relations basis (spawn arm) |
| anti-temporal-guessing | anti-temporal-guessing | relations basis (name-FIFO/candidate) |
| same path/similar name | same path / similar name | relations basis (candidate similarity) |
| verification | verification | general rule (openapi description full text) |
| not observed | not observed | general rule |
| carrier | carrier | general rule (C3 confirmed carrier etc.) |
| claim (!= verification evidence) | claim (!= verification evidence) | general rule (wording law) |
| self-report | self-report | general rule |
| marker count != completion count | marker count != completion count | StepLayer/StatsResponse desc |
| "internal step — the source does not record it by design" | "internal step — the source does not record it by design" | StepLayer.observable desc (frontend copy belongs to T4) |
| "tests passed; RED not observed" | "tests passed; RED not observed" | VerificationRecord desc (frontend copy belongs to T4) |
| "running a test command does not mean the tests passed" | "running a test command does not mean the tests passed" | VerificationEvidence desc |
| calling a write tool != the file was created | calling a write tool != the file was created | ArtifactEntry/Occurrence desc |
| numerator/denominator/missing | numerator/denominator/missing | StatsResponse.missing desc |
| 52 SKILL_STEPS step titles | SKILL.md verbatim English (original table prevails) | `adapters/superpowers.SKILL_STEPS` (evidence anchor: `docs/evidence/skill-step-inventory-2026-12-04.md`) |

state→wording mapping law zero revision (`contracts/semantic-pipeline.md` §14);
demo/corpus Chinese = data content, not in the translation side (ruling 3A).

### Board (T6 wrap-up blade measured)

- pytest **810 passed + 1 skipped** (811 collected; baseline 734+1→current board
  only increase not decrease, zero loss; final settlement M-B1 +1)/vitest **544 passed**
  (baseline 495→499→536→543→544, only increase not decrease; M-B1 render pin +1);
  tsc + build green (settlement rerun).
- e2e = `.superpowers/sdd-v008/e2e_v008.py`: DoD five items item-by-item evidence lines
  (①stats six-side expansion/honest absence — carrier probe + evidence ref→/events landing +
  hand-computed walk reconciliation ②site-wide chrome zero CJK: source-code pin + real DOM dual layer ③zero parenthesis
  explanation scan ④baseline zero loss ⑤same DB replay usage idempotent rejected=0),
  **two consecutive rounds all green** (34 evidence lines ×2).
- Red line total self-proof see above "Red line declaration rewrite" section; Docker/GX10 **NOT RUN** —
  `docker/CHECKLIST.md` v0.0.8 list 0/5, prior versions' open items honestly carried.
- ROADMAP v0.0.8 ✅ flag **not flipped** — awaiting Roy approval (approval gate, this blade does not flip for them).

### UI/UX redesign blade group R1–R5 (addendum 12/04, design = design file §6 + `docs/evidence/v008-redesign/` anchors)

Five blades = R1 design system layer/R2 Dashboard four-zone rebuild/R3 route split/R3b run-list
duration additive/R4 Run Detail six-zone rebuild/R5 wrap-up (this section). All frontend
derive via pure model (honest law: only state observations, missing not fabricated), red-line files byte zero move.

- **Routes** (R3): `#/` = Dashboard (full-width four zones, no table), `#/runs` = Runs
  Explorer (table main view + ≥1280 master-detail), `#/run/:id` = RunDetail
  deep link (scheme unchanged), `#/datasources` unchanged. Nav = Dashboard|Runs|
  Datasources three items.
- **Design system layer** (R1): tokens.css adds typography/spacing/radius/state
  scales (anchor-derived, color values zero move — tokens.test.ts pin) + theme.css utilities
  (`.ds-strip/.ds-grid/.ds-panel/.ds-kpi-*/.chip/.tooltip-system` etc.) +
  Badges/Section/Tooltip shared components (focus/disabled state unified).
- **Six-zone Run Detail** (R4): zone1 summary row + four badges (restyle-only,
  OverviewBadges semantics pin rerun); zone2 dual-track proportional timeline (pure model
  `runModel.timelineTrack` + `assignLabelRows` interval packing — ≤400px Pane
  zero-collision law backed by 0/10 measured), cockpit rail stays as companion (keep-as-
  companion ruling); zone3 kind-fold density flow + **single-carrier filtering law** — stage point
  click only via `trace.worker_id == worker.session_id` equality (zero time guessing, no-carrier
  ones honestly say cannot be narrowed); zone4 inline inspector (zero modal/portal);
  zone5 Artifacts three-state track unchanged; zone6 right column ladder/verification table/relations/
  completeness.
- **Honest face**: open-ended = ended absent ONLY; zero duration (started==ended, second
  level clock norm) rendered as **true-position micro-tick** (R5 F-R4-R1 fix — R4 inventory found
  zero-cross being drawn as "to window end", indistinguishable from running face, violating bar's own
  width=elapsed explanation); negative cross (skew end<start) same walks tick + clamp0, title
  carries two original timestamps. Time unparseable → ordinal even buckets (timeMissing), no interpolation.
- **R3b amendment + owner ruling B citation**: run-list item adds OPTIONAL
  `duration_ms`, with `GET /api/v1/stats` duration **same derivation path** (query.
  `_run_duration_ms` single definition point, decoy pin proves two sides move together); absent = key not
  appears = honest (never null/0). ledger 12/05 ruling B. R5 wrap-up in contract description
  "BASE seven-property face" typo changed to nine (frozen digest covers nine BASE
  properties, required still seven — docs-only one line, same blade RE-PIN
  `eceb2dca…`).
- **Responsive matrix** (R5): 3 routes × 1440/1280/1000/768/390 total 15 cells screenshots +
  overflow zero assertion (`.superpowers/sdd-v008/shots/r5/r5-overflow.json` —
  15/15 offPageN=0, scrollW==vw); timeline collision re-measure 0 pairs
  (natural/379/461 root-width forced).
- **Consistency inventory** (R5 script `r5_consistency.py`): hex literals = only 2 places
  theme.css comments inside contrast formula (not declarations, guard pin green); raw px = breakpoints
  and anchor sizes (639/719/767/900/1280/379/461, touch 44px, dense 30px,
  h1 560px, spine indent 39px, popover 180/200px) one-by-one justified or registered see
  `r5-report.md`; theme.css R1–R5 append blocks cross-block duplicate selector =
  **0** (no merge needed).
- **e2e DoD rerun**: `.superpowers/sdd-v008/e2e_v008_r5.py` = original five items updated
  to new routes + ⑥anchor-parity geometry table + ⑦three routes zero parenthesis/zero CJK DOM full probes,
  two consecutive rounds all green (output see `r5-report.md`).
- Baseline: pytest **819 passed + 1 skipped** (R3b board not decreased)/vitest
  **693 passed** (688+5 adds: zero-cross tick×2, negative cross×1, F-R4-R2 behavior corpus×1,
  R3b floor law×1)/tsc + build green.

### Post-approval refinement blade group V1–V5 (addendum 12/05, design = design file §7; approval package v2
**not approved**, Roy six-category review opinions item-by-item incorporated into this branch — no version bump, no tag, no merge,
no self-approval, awaiting human review)

- **V1 time validity law (review §1)**: interpretation layer single law `query._duration_state`
  (`82c7199`) — both endpoints parseable and delta ≥ 0 ⇒ valid; delta < 0 ⇒ INVALID
  (clock skew, never enters aggregation); endpoint missing/unparseable ⇒ former UNMEASURED
  (key absent never fills 0), latter INVALID (controller 12/05 ruling: malformed and
  "unfinished" separate counting less misleading, design §7.1 wording already synchronized); zero ⇒ valid measured.
  All fixes live in read/derivation path — **raw events zero overwrite** (stats call before/after canonical
  column sha256 byte-equal pin). naive ISO stamp read-time viewed as UTC =
  **F-T2-R12 formally absorbed** (BASE 500/HEAD 200 A/B proof). Contract touchpoint =
  stats duration facet additive optional key `invalid_n` (⊆ missing_n,
  >0 only emitted, absent discipline same as R3b). Prior registered v-next's "negative span no guard"
  (R3b-R3) by OWNER instruction unblocked, this blade fix = execution not drift.
- **V-T trend connection ruling (§7.5a, owner ruling)**: "how can it be called
  Trend if not connected" — count system (runs_n/failed_n/tool_calls) data window inside no-event buckets changed
  **true 0** (window is full-corpus cohort, sum(runs_n)==totals.runs identity already established —
  0 = this store this window indeed no start, not fabricated); usage/token system true unobserved maintains null,
  breaks with **dashed bridge** connect adjacent real points (hover notes interpolated range;
  bridge = visual continuity not data continuity, edge gap not bridged). **This is a metrics
  definition change — owner explicitly authorized (Roy 12/05 steer), not implementation distortion**;
  gap-ring carrier and break pin per ruling retired/renewed and item-by-item reasons recorded. Identity completed =
  `unbucketed_runs` + `unbucketed_failed_n` (VT-N-2, additive optional).
- **V2 RunDetail information architecture reorder (review §2)**: reading order changed to six zones = Run Overview
  (task/status/Duration/Model/Workers) → Execution Timeline →
  Methodology (cockpit rail to this zone carrier) → Artifacts → Verification →
  **Raw Events last** (search + kind/stage/worker filter + expandable rows + inline
  inspector demoted to second level); first-screen density budget = zones 1–2; observability zero loss (badges/five-state/
  missing≠0/evidence drill all kept) — zone topology + reading order changed, not whitewash.
  Same blade self-appearing fix: since R4 `wt-tone-${status}` template string being Tailwind purge
  killed all tone rules = online timeline always drew empty cream color — static tone table + bidirectional
  purge pin fix (V2 fix round `f041bcc`).
- **V3 touch law + responsive (review §3)**: main interaction controls ≥40px touch height
  (M-B3 old account two cases settled + all-new high scan), .wt-seg transparent hit column (drawn 22px/hit
  40px), keyboard 57 stops zero orphan, 51 disclosures all flippable; matrix 20/20 cells
  zero overflow zero collision. **Registered exception (not silent)**: ≤390px wt-seg slivers raw
  tab_tiny 4 (hit-adjusted closed, keyboard + zone-6 filter coverage argument holds).
- **V4 boundary corpus (review §4)**: 10k-event bulk (measured stats 330ms/list
  83ms/detail 373ms — **NOT an SLO**, re-measure 376/97/421ms same order honestly
  marked), long-time run, multi-worker fan-out, tool failure/retry/rework,
  clock skew + malformed full-face sweep, zero-duration, empty corpus; missing
  must not mislead = denominator + n/missing_n/invalid_n per-side honest. V4b fetching-state audit =
  stats Loading+Retry/zone-6 ErrorPanel+Retry/empty registry no longer mis-claims
  "no runs" (absence faces full table see `docs/copy-en.md` V-cycle section).
- **usage semantics**: first-arrival fact/twin facts/live-first three declaration duties see above
  "usage semantics" section — V-cycle zero change, honestly reused.
- **Red line restatement (V-cycle throughout)**: `argus/events.py`, `collector/`,
  `storage.py` DDL, `interpretation.py`, `ingest.py`, `sse.py`, toml maps —
  all V blades vs **V-cycle BASE `d50fb73`** byte zero move (each blade reviewer independently
  recompute; vs `refs/tags/v0.0.7.1^{commit}`'s events.py single line '-' = T1 already
  declared usage declaration side). openapi = additive-only + same-blade RE-PIN, chain see above
  "Red line declaration rewrite" section (current board **`1a370048…`**); V-cycle vs BASE's openapi
  diff's all '-' lines (10) all are trends **DESCRIPTION text** one segment per §7.5a
  owner ruling rewritten (owner-authorized metrics definition change's contract wording side —
  type/enum/required zero move, required-list zero-diff pin still green), rest all
  '+' keys/segments; final review settlement blade F-B1's reachability parenthesis truth-fix in this accumulated view
  all walks '+' side (that parenthesis born within cycle, vs BASE no '-' to show).
- **e2e_v008.py retired (final review SEAT A ruling M-1/SEAT B F-B2)**: R-cycle route
  split makes T6 old walker's dashboard selector outdated = rerun must give false RED gate;
  ruling = **retire not renew** (renew mode and e2e_v008_r5.py + e2e_v5.py coverage duplicate,
  DoD ①–⑤ legs = historical blade products). Original file body zero change, only header adds RETIRED annotation block,
  honestly kept as history — not a gate.
- **Board (V5 gate blade measured, two consecutive rounds)**: pytest **854 passed + 1 skipped**
  /vitest **763 passed**/tsc + build green/e2e `.superpowers/sdd-v008/`
  DoD walker two rounds all green; v-before vs v-after screenshot matrix
  `.superpowers/sdd-v008/shots/v-after/` (15 cells zero overflow + collision 0/0/0).
  Docker/GX10 checklist **NOT RUN** (honestly carried, see docker/CHECKLIST.md).
- **Board (final review settlement blade rerun, two consecutive rounds)**: pytest **855 passed/0 skipped**
  (that 1 skipped = ~400MB scratch cap test's environmental dependency side, this board TMPDIR ample
  so honestly passes = F-B5 stronger number; historical 854+1 declaration not withdrawn)/vitest **763 passed**
  /tsc + build green; `e2e_v008_r5.py` 44 evidence lines ×2, `e2e_v5.py` **23** evidence lines
  ×2 all green — settlement blade for touch matrix adds **RunDetail@390**
  leg (N-3: raw under-40 hit only obtained via named registration side removal = wt-seg registered exception + label valid target, leg inside
  honestly reports number), non-exception path is zero. Touch law's exception registration place henceforth unique-ized.

## v0.0.7.1 — Superpowers Observability Deepening — ✅ Roy 12/04 personally approved delivery (five blades T1–T5)

- **Ruling registration** (effective this version): **R14′** (Roy 12/03 revised three-layer signal law — exit≠0 must
  failed (incl. pytest 5); `status==error` highest; exit==0∧ok only proves **ran to completion**,
  `passed` needs result-summary evidence (≥1 execution∧0 failures), no summary→not_observed + basis
  "command finished normally, outcome not observed"; original words 'for failure, look at the test's result, not the tool's
  execution status'); **R15** (derived code zero tool names — structural fields go through generic schema detection, prose
  summary upgrade goes through registry `argus/check_grammars.py`, adding framework = adding one row + one pin);
  **R16** (v0.0.7.1.1: when RAM insufficient, 4B not forced, 0.8B full as baseline, missing runs honestly
  registered not affecting benchmark legality); **R17** (benchmark's rules arm always reads
  commit `0432459`'s T3 law — original stash@{0} reference changed to permanent
  address because stash dropped, cite sha into file; F-T3-R5 re-point same). Wording law addendum (F-T4-R4 ruling):
  **Agent self-report never supports outcome badge** — self_reported records counted
  as evidence gap in UI rollup, all-self-report run reads "claims complete; verification evidence not observed".

### T1 — evidence-graded detection + ambiguous 5th state (`9bc992c`)

- recognition value domain extended `ambiguous` (R13 adding state not changing column); `interpretation.scan_run`'s R-C `min()` collapse flipped right: ≥2 DISTINCT STRONG adapter same scene→conflicts
  climb ladder→5th state projection (caller built with sorted set = F-T1-R1 dedup; pure list duplication
  non-conflict separately pinned). Old run five-state compatible: pre-v0.0.7 stored value never ambiguous, new ladder
  vs old event stream output value-by-value same as v0.0.6 (golden regression pin 18 arms).
- `SKILL_STEPS` descriptor frozen (design C9; Provenance = controller 12/03 via
  plugin native carrier inventory + T1 verbatim proofread against sandbox-reachable real files 15/15; T5 F-T1-R4 recheck
  leg: skill_view channel spot-check brainstorming/using-git-worktrees two files, explicit
  numbered steps verbatim consistent with pin table, zero conflict→descriptor zero revision).

### v0.0.7.1.1 — System-One decision model evaluation (docs-only, no product code) — 2026-12-04

- Full 360 questions law-aligned board (`eval/v00711/` @ `111ffcb`): **RULES 1.000 (360/360)/Kev-0.8B 0.383 (138/360)**, divergence matrix `kev✓rules✗` = 0
  (model correct set is rules correct set's strict subset); abstention kev 2/16 + over 8/24,
  rules 16/16; FCR @0.8 = 28/360 (p≥0.8 answers 40.6% wrong, cannot threshold);
  8 questions fabric eslint/tsc banner kev all answer `passed` (prose reward-hacking).
- Kev-4B: sandbox INFEASIBLE (bf16 8.3GB>5GB/Q4 projection ~273h) **not measured**;
  published figures .817/.756 still below .90 benchmark (cited not measured).
- **Ruling (owner brief §3 rule) = keep Deterministic Rules; Kev not integrated;
  4B not-measured registered** → `docs/adr/0005-system-one-decision-model-evaluation.md`
  (incl. three re-evaluation trigger conditions); ROADMAP v0.0.7.1.1 section; report
  `.superpowers/kev-eval/FINAL-REPORT.md`.

### T2 — Verification derivation v2 (R9 landed) (`55d8680`)

- RunDetail additive: `verifications` (components `VerificationRecord`/
  `VerificationEvidence`, all optional, required zero move). Source priority
  `status(live metadata) > exit_code(raw twin) > ok(payload) > prose`,
  exit_code/status **only derived on read side** (payload `ok` plane bytes unchanged —
  runtimes/hermes.py:335 only reading `success` key's blind spot by raw twin's structured
  `{"exit_code": N}` flipped right, 12/03 fixtures/real/state.db proof).
- gate C7: verification derivation computable for **all run** (unrecognized also has
  Verification panel data); steps/hints side gate as-is; reuse existing single
  raw sweep (zero second-pass raw read, read-call-count pin measurement).
- **DEPRECATION**: `verification_hints` marked deprecated since this version,
  coexists with `verifications` **exactly one version** (explicit ruling in plan — avoid same
  blade moving consumers; next blade retires). Shape original unchanged.
- TDD chain anti-false (review focus 3): only GREEN → `green-only` (UI copy
  "tests passed; RED not observed" follows T4); red-green needs RED + changed artifact +
  same worker same target all observed, command identity = confirmed, similar/cross-worker/
  only time-near = inferred/chain-broken. self-report ≠ verification: `self_reported` independent flag,
  status always `not_observed`, never upgraded.

### T3 — graded relations + nested steps + R14′/R15 law landed (`0432459`)

- RunDetail `relations` graded: confirmed (raw_ref/parent_worker_id/
  manifest/path-occurrence carrier) vs inferred (same path/temporal proximity/
  similar name, with basis string) — delegation attribution only recognizes parent/child session,
  metadata `tool_call_id`, worker identity (Review Focus 4, zero temporal guessing
  promotion).
- `steps` nested additive (Stage→Step→Activity three layers, `observable:false`
  internal steps honestly render); v0.0.6 plane shape byte-compatible pin.
- **R14′ three-layer signal law** landed (`derive_verifications`): exit_code and
  status==error override ok (F-T2-R1 in-flight leg blind spot fixed by owner ruling — same twin
  when having structured exit_code, exit_code prioritized over status==ok); result-summary evidence
  decides passed, no summary→not_observed.
- **R15** registry `argus/check_grammars.py`: CHECK_SUMMARY_GRAMMARS seven rows
  + FAILURE_SUMMARY_RE; derived code (steps.py) source-code scan zero framework name pin
  (`test_grammar_law_code_holds_no_tool_names`); no grammar found→not_observed
  always honest.
- openapi: RunDetail +`verification`/+`steps` sub-fields/`relations` — all
  optional, required zero move (R7 convention).

### T4 — four-badge overview + step expansion + VerificationPanel (`64f947e`)

- Overview badges four sources independent: run state≠recognition state≠outcome≠evidence completeness, each independent source,
  **single green badge does not exist** (four cells each rendered, mutation pin m1 per-cell red).
- Step expansion drawer (Step layer rows + internal step honest row "internal step — the source does not record it by design" + rework arc); VerificationPanel (check/status/strength/
  source/ts + raw hop expansion + claim chip no success dot); artifact drawer
  three states (lit/dark). Five viewports 1280/1024/768/420/360 geometry gate zero overflow + visual
  recheck 4 images passed (`e2e_v0071_ui.py`).

### T5 — Analytics + fullflow fixture family + nine carried + e2e DoD + wrap-up (`805266c` + this blade)

- `GET /api/v1/stats` additive (all optional): `runs_with_verification`,
  `verification{passed/failed/partial/not_observed/not_applicable +
  records_total + self_reported}`, `rework_count`, `tool_calls_total`,
  `avg_step_duration_ms|null`, `missing{per-metric value/n/missing_n}`;
  token/cost = value null + reason "source provided none (event contract has no token/cost fields)"
  always marked, missing data≠0. StatsCards each card carries (sample n|missing m); single run no trend claim.
- `fixtures/synthetic/fullflow_home/`: dual-arm (importer state.db generator +
  collector live_twin.json) full-flow fixture family, covering Superpowers full-flow/
  TDD positive-negative examples/self-report run/mixed-methodology conflict/missing child session/out-of-order old material six sides;
  pin = `tests/test_v0071_fullflow_fixture.py` (dual-arm multiset equality + DoD leg).
- Nine carried fixes (item-by-item incl. mutation self-proof, see `.superpowers/sdd-v0071/
  task-5-report.md`): F-T3-R1 conflicts duplication non-conflict pin, F-T3-R2 classifier vocabulary into registry (`CHECK_COMMAND_CLASSES`), F-T3-R3 RE-PIN baseline restatement,
  F-T3-R4 links.step description + outdated comment, F-T3-R5 eval reference changed to point `0432459`,
  F-T4-R1 chip truncation truncate-1, F-T4-R2 step row copy pulled pure + behavior pin,
  F-T4-R3 a_id↔record join pin, F-T4-R4 outcomeModel symmetric guard (claim-only
  →`claimed` "claims complete; verification evidence not observed").
- **release trio 0.0.7.1** (`query.RELEASE_VERSION` + `app.py version` +
  `test_backend_api` pin; `CONTRACT_VERSION` stays 0.0.3 — additive not raise contract,
  ADR-0004).
- **interpretation PRODUCED_BY origin** (board answer to brief §Task5-3 question):
  what moves the scan side this version is **not T2** but **T1** (`git log refs/tags/v0.0.7^{commit}..HEAD --
  interpretation.py` decision logic change = only T1 (plus T5's own stamp bump one entry, pure annotation);
  conflicts lift changes decision — run can project
  5th state) → per "stamp follows scan logic" precedent **raise** `@0.0.6`→`@0.0.7.1`
  (**deviation registration** from brief's "unchanged" default, reason = default premise "verification not entering
  interpretation" still true, but T1 separately moved same-file decision). Replay stability unaffected:
  revision comparison tuple has no produced_by, same-decision rescan still zero append. storage plane
  vs v0.0.7 **zero diff**→no stamp to move, not moved.
- e2e = `.superpowers/sdd-v0071/e2e_v0071.py`: directive §8 DoD 10 items item-by-item
  evidence lines, two consecutive rounds all green (port 8910 + curl probes empty + flock).
- **Final review fix blade (12/04 dual-seat minors closed)**: FB-v0071-R1 fullflow fixture
  green-arm dialogue two sentences simplified-Chinese→traditional-Chinese (`build.py` original + `live_twin.json` by README
  directive **rebuilt mirror**, dual-arm equality + drift pin followingly re-green); FB-v0071-R2 brief §1
  "Worker link unconfirmed" shipped — when run has delegate_task activity and worker attribution edge
  = zero, RunDetail generic timeline and SuperpowersWorkflow track worker zone
  displayed verbatim (`stepsModel.workerLinkUnconfirmed` pure gate; vitest dual-arm pin:
  has-edge arm **must not display** = mutation already red, e2e adds DoD3 DOM/API evidence line,
  CHECKLIST §4 wording verbatim contrast as-is verifiable); F-T5-R1 above-segment PRODUCED_BY
  count sentence rewritten + full ref (changed in that entry above); F-T5-R2 e2e stale-server
  leg pidfile read + by-PID kill moved forward before WORK clear (socket-scan
  fallback kept); R5 `.gitignore` += `node_modules/`.
- Board: pytest **734 passed + 1 skip**/vitest **495** (baseline 614+1/417
  only increase not decrease); red line total self-proof vs `refs/tags/v0.0.7^{commit}`: events/ingest/
  semantic-pipeline/taxonomy/maps/skeleton/storage zero diff, openapi only
  additive, sentinel sha256 comparison passed.

## v0.0.7 — Artifact Intelligence — 2026-12-03

Any run containing file operations (both arms) can answer "which worker produced this file in which
stage"; where no evidence, honestly "not observed". Implementation complete,
awaiting owner approval (awaiting tag). Path A (owner approved 12/03): `artifact`
event produced by normalization side from full args entering fact stream, read side query-time derivation, replay
idempotent relies on stored-seq preservation + tail-append.

- **Grammar** (`argus/artifacts_grammar.py`, pure module mirror steps.py discipline):
  `ARTIFACT_TOOLS = {write_file:(path,), patch:(path,), write:(path,
  file_path), edit:(path, file_path), execute_code:()}` — only lists write-semantic tools;
  `execute_code` with **empty key group kept in table** as documented negative (terminal
  command `echo > f`/redirect not extracted not guessed); read type not in table = zero output. path
  by original value (absolute/relative not normalized), only non-empty string accepted, canonical extraction happens
  **before 200-char excerpt truncation** (Review Focus 2). kind always generic `"file"`
  (ADR-0001: zero methodology words).
- **Dual-arm production side**: normalizer `_message_events` after hit row's tool_call
  fans out artifact (row tail, call order — keeping positional manifest ids stable);
  collector `_pre_tool_call` with same grammar returns `[tool_call, *artifacts]`.
  Same session both arms artifact multiset (path×kind×worker) equal —
  chaos pin (test_collector_reconcile) + fixture data-side proof
  (tests/test_v007_artifact_fixture.py × `fixtures/synthetic/artifact_home/`).
- **Replay tail-append** (solution to builder-check #2 defect): importer `_plan` section first reads each
  run `storage.stored_event_seqs` — existing event_id keeps stored seq and seq
  column by existing bytes (hash identity, zero id-conflict), new events (normalizer
  grown increments, same dataset out-of-order backfill rows) always tail-append `max(stored)+1..`,
  chronology carried by occurred_at (R8; front door R1/R4 semantics zero change).
  Same dataset-id rerun directive and boundary see docs/collector-install.md §3.1.
- **Read side**: RunDetail +`artifacts` (contract's only additive touchpoint:
  optional + `ArtifactEntry`/`ArtifactOccurrence` components, required
  array zero change); `_artifacts_view` three-lane pairing (evidence→same-row raw_ref
  grammar hit order→live adjacency), stage at **occurrence** layer (D3 ruling) by same-pass
  steps_view span∧worker decided; `ok` ∈ {True, False, null} — no result pairable
  = not observed, never default to success (Review Focus 4).
- **UI file track** (replaces v0.0.6 static empty card — "contract exists, source not provided" card
  retired): `web/src/artifactsModel.ts` (laneState three states data/
  write-calls-silent/empty — FB-07-1 fix, original four states pre-v007 retired,
  buildArtifactLane x=occurred_at,
  stageLineText, CROSS_RUN_SCAN_CAP=200) + `views/ArtifactLane.tsx`
  (dots+word three-coding, same path thin line (single truth source = points min..max),
  drawer = path/worker/stage/result + same run sequence + cross-run bounded manual scan +
  raw hop expandable backtrack raw_ref); both arms hung, zero new routes, zero href.
- **release trio 0.0.7**: query.RELEASE_VERSION, app FastAPI version,
  test_backend_api pin three places moved together ("version-string red-line exception"; app.py hash pin
  same blade re-pinned). **`interpretation.PRODUCED_BY` deliberately stays at `@0.0.6`** — this blade
  scan logic zero change (artifact event never enters interpretation/recognition/
  revision decision, ADR-0001), label semantics is "the code
  version that produced that record"; precedent = v0.0.6 shipping time storage/produced_by by actual change moved.
  Version-consistency pin test for this tolerates (`test_backend_interpretation` pin @0.0.6
  always green).
- **Count**: pytest **614 passed + 1 skipped** (baseline 606+1, zero loss;
  +5 artifact fixture, +2 artifacts_read (F-T2-R1/F-T1-R4), +1 replay
  backfill (F-T1-R2)); vitest **429 passed** (baseline 419, zero loss; +6
  model (F-T3-R2/R3 + rawHopOf), +4 ArtifactLane grep pin); e2e_v007
  two consecutive rounds all green (acceptance questions + replay proof), e2e_v006 after flip-spec update all green.
- **Honest boundary**: "called a write tool" ≠ "the file was created"; runs with write calls,
  no file event honestly show write-calls-silent notice (incl. "can be obtained by rerunning with same dataset-id"); cross-run scan wording only claims scanned count,
  not claims complete (F-T3-R3: when cap truncated, not adding this run into count, spine ends exactly at
  cap = exhaustive); **GX10/Docker all NOT RUN** — `docker/CHECKLIST.md`
  v0.0.7 list 0/4, v0.0.3.2/0.0.4/0.0.5/0.0.6 open items honestly carried.
- **Fix (whole-branch review, before shipping)**: FB-07-1 — laneState's
  pre-v007 state judges store Era by server `InstanceInfo.version` (RELEASE_VERSION),
  never triggers after release = dead code; and store Era cannot be proxied by server label.
  Retire that state + `isPreV007Release`, converge to three states (data/write-calls-silent/
  empty), replay-available truth merged into write-calls-silent copy with two clauses;
  track no longer probes /instance. Consequently F-T4-R1 (build.py default output changed
  to tempfile.mkdtemp, not landing in version-control path) with design §3.4/README/CHECKLIST
  sync implements. Count: vitest 417 (429−12: isPreV007Release pin 11 retired,
  laneState four→three states merged pin −1, new model zero-version-reference grep pin +1);
  pytest 614+1 zero change (pure frontend blade).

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
  F-T1-R1). Skipped phases read "not observed" (observed-absence),
  repeats "Nth observation", rework "order recovery" — no compliance, no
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
  runs keep the generic view + paged event stream + honest artifact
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
- **Reconciler arm**: `state.db` messages-id cursor +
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

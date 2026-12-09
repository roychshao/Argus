# Argus — read-only session replay for the Hermes dashboard

Argus is a Hermes dashboard plugin (v0.0.2 — contracts release; the shipped
runtime behaviour is still v0.0.1.1) that replays **past** sessions from
your Hermes home into a methodology-aware pipeline view. It never writes
anything: `state.db` is only ever opened via a sqlite `mode=ro` URI (and never
created), transcripts are read row-by-row from the db (never slurped), and
there are zero Hermes-core changes — everything lives under this plugin
directory.

v0.0.2 adds the **contract layer only**: `contracts/` (OpenAPI, storage
policy, integration contract, reliability spec) plus the materialized
canonical-event schema (`argus/events.py`) and structural seams
(`argus/interfaces.py`) — zero new runtime behaviour (ROADMAP v3: spec now,
code in v0.0.3).

That is the **current shipped shape (v0.0.1/v0.0.1.1)**. The product direction
is a standalone, local-first, agent-agnostic observability platform — see
[`docs/ROADMAP.md`](docs/ROADMAP.md) (v3) for the six-stage pipeline and the
version plan; the Hermes plugin remains a compatibility entry point.
For the component-level map (Collector System = Integration + Ingestion;
Datasource = "which Argus Instance to read from" — the two paths are
independent), see [`docs/architecture.md`](docs/architecture.md) and the
diagram [`docs/architecture.html`](docs/architecture.html).

## Standalone backend + dashboard (v0.0.3)

The v0.0.3 deliverable: a **standalone FastAPI backend** (ingest/query/SSE per
[`contracts/argus.openapi.yaml`](contracts/argus.openapi.yaml)) plus a
**React+TS+Tailwind dashboard** that talks to it through the same contract.
The Hermes plugin above keeps working unchanged — it is now the *compatibility
entry*; prefer this section for new deployments.

```sh
pip install -e .[dev]                        # packaging added in blade 8

# 1) import your Hermes history through the SAME door POST /ingest runs
#    (ruling R-G — one implementation, no bypass):
#    ONE-SHOT onboarding backfill only — scheduled/cron re-imports are
#    DEPRECATED as of v0.0.5 (the collector's reconciler arm replaced them;
#    keep this single command, drop your cron entry — docs/collector-install.md §3):
python3 -m argus.backend.importer ~/.hermes            # [--dataset-id X] [--store PATH]
# 2) build the dashboard once:
cd web && npm ci && npm run build && cd ..             # -> web/dist
# 3) serve everything (API + dashboard, same origin) with the zero-arg factory:
uvicorn argus.backend.app:build_app --factory --host 127.0.0.1 --port 8230
```

Env knobs the factory reads: `ARGUS_DB` (store path, default
`~/.argus/argus.db`, parents auto-created), `ARGUS_DATA` (directory holding
`declared.toml` — the declared channel, `contracts/semantic-pipeline.md`
§Declared), `ARGUS_WEB_DIST` (dashboard dir override for non-repo layouts,
e.g. docker). `web/dist` missing degrades to an honest JSON placeholder — the
API surface never depends on the build.

**Cross-origin datasource reads (v0.0.6.1).** Every instance answers
`GET`/`HEAD` from any origin with `Access-Control-Allow-Origin: *`
(GET/HEAD-only, no custom headers, no credentials) so the Datasource
quick-switcher works against LAN/remote instances, not just same-origin —
ROADMAP principle 5 makes cross-origin reads the architecture. The
`POST /ingest` write door is unchanged (server-side receipt was never
authenticated — curl and forms already reached it from anywhere): the
preflight path denies non-simple cross-origin POSTs (its JSON preflight
asks for POST and the method list refuses it), while simple text/plain
POSTs still arrive and only their response bodies become readable —
pre-existing exposure on the authentication line, which remains the open
v1.0.0 item — see the deployment trust boundary below.

### Hermes Collector Plugin — push integration (v0.0.5)

Real-time ingestion from inside the Hermes environment: an official
observer-hooks plugin maps every session/tool/subagent event to the
Event Protocol and pushes it through `POST /ingest` (origin `live`),
with an offline spool + retry honoring reliability-spec §5, plus a
reconciler arm that fills any gap the hooks may have missed (dual-arm
idempotent merge). Install steps, privacy tiers (`full` default,
`skeleton` opt-in — fingerprint channel survives by design), the
delivered-ledger trim policy and the GX10 checklist:
**[`docs/collector-install.md`](docs/collector-install.md)**. The plugin
lives at `collector/` in this repo; zero backend, contract, or dashboard
changes were needed to ship it.

### Workflow view — methodology-specific RunDetail (v0.0.6)

A `superpowers` run now opens as a **drawn workflow**, not a list: one
horizontal cockpit rail with the seven declared phases (bootstrap rides
as a dimmed pre-node — "Usually not recorded by the source"), each node
shape+word dual-coded (✓ done / ✕ failed / pulsing ring running / dashed −
unobserved / ? "Status unconfirmed"). Rework appears as a dotted recovery
arc "Sequence: finish→review — sequence recovery" — cause never claimed.
Click (or Enter /
arrow-key) a node to open the right-side drawer: the phase's instance
timeline (repeats tagged "Observation #N"; delegated instances carry a
worker chip that jumps you to that worker's rows in the event stream without
leaving the page), the phase's verification hints (`test-observed` /
`vcs-observed` with the tool events' verbatim `ok` outcome — never a
guessed pass/fail), and an evidence drill-down to the raw lines.
Phases with no observed instances read "Not observed" — observed-absence,
not a violation.

Anything the recognition ladder cannot identify keeps the **generic
view** — run overview, execution timeline, a paged event stream, artifacts'
honest empty-state — with a wording card stating WHICH kind of unknown
it is: `unrecognized` (run ended, no registered-methodology evidence),
`insufficient-evidence` (no run-end event seen yet — a live half-session
flips to the former as soon as its terminal event arrives), or `unknown`
(no events at all). The two views are structurally different DOM
(sp-rail vs events-page), e2e-asserted; added contract fields are all
optional, so an old server or an unrecognized methodology degrades to
the generic view, never a blank page.

### Artifact lane — file provenance on both arms (v0.0.7)

Any run that touched files answers 「這檔案是哪個 worker 在哪個 stage
產的」 (shipped since v0.0.8 as English chrome — "which worker produced
this file, at which stage") from a horizontal **Artifacts lane** (replacing
v0.0.6's static
empty-state card, on BOTH the rail and generic arms): one row per path,
dots positioned by real timestamps, same-path dots joined by a serial
line, shape+color+word triple-coded verdicts (Success / Failed / **Not observed** —
"calling a write tool" never reads as "the file was created"). A dot opens the
drawer: path (head…tail, full value in title + copy), the stage line
— since v0.0.8
`At {phase} · {span} · operated by root/delegated worker · Result: …`, the same-run
occurrence series (`Occurrence #N`), an OPTIONAL bounded cross-run scan
(`Scanned N runs` / `Scanned N runs — not exhaustive` — never a
completeness claim), and an expandable **raw hop**
back to the verbatim source row via `source.raw_ref`. The events come
from the write-semantic grammar table (`argus/artifacts_grammar.py`,
shared verbatim by both arms — terminal redirects and reads declare
NOTHING, 不抽不猜); re-importing the same home under the same
dataset-id is safe — existing events keep their bytes and seq, the
artifact increment tail-appends (`docs/collector-install.md` §3.1).
Runs with zero file evidence split THREE honest states — write tool calls
seen but no file events renders the write-calls-silent note
"Write tool calls observed in this run; no file events observed — possibly
produced by a pre-v0.0.7 import; rerun under the same dataset-id to recover
file evidence, see docs/collector-install.md; if unchanged after a rerun,
event-level records stay queryable."; a pure-empty store renders the existing "Not observed" wording. A server
release label is NOT consulted: it cannot proxy the store's era
(v0.0.7 whole-branch review FB-07-1 — the old pre-v007 arm was
permanently unreachable and is retired).

### Superpowers observability deepening (v0.0.7.1)

Five faces, one release (CHANGELOG v0.0.7.1): the detector projects the
FIFTH recognition state `ambiguous` (note "Conflicting evidence — no
single attribution")
when ≥2 distinct
STRONG adapters ride one run (old stored values never mutate — additive
state, R13); verification is a DERIVED view (`verifications` on
RunDetail, exit-code aware per ruling R14′ — exit≠0 ⇒ failed even under
an `ok=True` payload plane; a completed command with no result summary
reads "Command finished normally; outcome not observed.", never passed);
RED→GREEN chains are
only claimed when a failed run, a change artifact and an identical-command
GREEN are ALL observed — green-only reads "tests passed; RED not observed";
delegation attribution needs parent/child session, `tool_call_id` or
worker identity — time/proximity is `inferred` with its basis named. The
**Run Overview** — zone 1 of RunDetail; note the word's two faces in these
docs: "Overview" here is NEVER the Runs/stats landing page —
carries FOUR independent badges (run ≠ recognition ≠ outcome ≠
evidence completeness — no single green exists), the step drawer renders
the descriptor's Stage→Step→Activity layers (internal steps state
"internal step — the source does not record it by design"), and
self-reported claims NEVER light an
outcome badge (claim-only runs read "Claimed complete; verification
evidence not observed").
`/stats` ships the additive verification/rework/tool-call metrics with
per-metric sample-and-gap denominators; token/cost displayed the
honest-absence line (v0.0.8 amended: the contract now OPTIONALLY carries
`usage` — the "來源未提供 / source provided no token or cost data" line
rides the SOURCE layer now, and real totals appear once the source
supplies them; see the v0.0.8 section). Provenance family:
`fixtures/synthetic/fullflow_home/` (dual-arm); acceptance walker:
`.superpowers/sdd-v0071/e2e_v0071.py` (owner brief §8 DoD 1–10, evidence
line per clause, two consecutive green runs).

### Advanced observability + full-English UI (v0.0.8)

Two faces, one release (CHANGELOG v0.0.8, rulings 1B/2A/3A/4A):

- **All rendered UI copy is English** (frontend + backend on-the-wire
  strings): zero CJK and zero parenthetical-explanation microcopy in the
  chrome — meaning rides badge shape, panel position, tier chips,
  `title` attributes and the single-line-truncate system. Demo/corpus
  DATA stays verbatim (a translation of your sessions would be a
  fabrication). zh→EN vocabulary: `docs/copy-en.md` + CHANGELOG §v0.0.8
  terminology table.
- **Token & cost observability**: the terminal `run_status` payload gained
  an OPTIONAL `usage` object (import arm reads Hermes
  `session_model_usage`; replay-stable — same-DB re-import lands
  all-duplicate, byte-identical). The Stats page grew a seventh card,
  **Token & Cost**: input / output / cache read / reasoning columns,
  estimated vs actual cost, `n runs with usage | missing m`. Absent ≠ 0:
  a source that never reports usage shows the single line "Source provided
  no token or cost data." and is counted in `missing_n`; live-pushed runs
  keep their usage-less terminal fact (final consistency via the import
  arm) — the three usage semantics (first-arrival fact / twin run_status
  facts / conflict-not-backfill) are declared verbatim in the CHANGELOG.
- **Stats page, six new analytics faces** (all read-time derivation,
  honest absence per face): *Tool performance* (Calls/Ok/Failed/
  Unanswered/P50 per tool — pending is a third state, never a failure);
  *Worker performance* (status fold over delegated streams);
  *Failure facets* (exit-code histogram, stage-marker counts, failed
  verifications — counts only, no cause vocabulary per ruling 4A);
  *Bottleneck* (slowest step/tool by the same nearest-rank p50, rework
  hotspots as sequence-recovery counts); *Trends* (pure inline SVG,
  hourly ≤7 days / daily beyond; every bucket in range ships — a
  carrier-less bucket breaks the line with a hollow ring, an observed zero
  is a filled dot on the baseline); *Tokens* (server-canonical totals).
  These faces carry no event ids, so they offer no click-to-events
  expansion — honest absence; the carrier-backed drills (evidence rows,
  raw hops) expand exactly as before. `/stats` stays a heavy aggregate:
  ride the list-invalidate beat, never poll.
- **Interpretation evidence list** is collapsed behind a disclosure button
  by default (progressive-disclosure directive, Roy 12/04).
- **UI/UX redesign blades R1–R5** (same release; design §6): the app now
  opens on a **landing that is a route split** — `#/` is the full-width
  **Dashboard** (KPI band + the four analytics zones, no runs table),
  `#/runs` is the **Runs Explorer** (search/filter chips, guidance empty
  panel, ≥1280px master-detail, stacked below), `#/run/:id` stays the
  **RunDetail** deep link, rebuilt as six reading-order zones — see
  "Run Detail — six zones" below. All geometry
  derives from pure models (`web/src/runModel.ts`), responsive from
  container queries — zero JS width branching; the 3-route ×
  1440/1280/1000/768/390 matrix measured zero overflow. The old combined
  "Stats page" content lives on the Dashboard; `/stats` stays a
  heavy aggregate (ride the list-invalidate beat, never poll).
- Acceptance walker: `.superpowers/sdd-v008/e2e_v008.py` + the R5 rebuild
  `e2e_v008_r5.py` (DoD ①–⑤ on the new routes, ⑥ anchor-parity geometry
  table, ⑦ zero-parenthetical & zero-CJK DOM probe on all three routes;
  two consecutive green runs). Release label **0.0.8** (trio;
  `contract_version` stays 0.0.3 — additive, ADR-0004).

### Run Detail — six zones (v0.0.8 V-cycle)

RunDetail reads top to bottom in a fixed six-zone order. Each zone is a
header-labelled section; the first viewport carries zones 1 and 2.

1. **Run Overview** — task, status badges, Duration, Model, Workers.
   Context before detail: a run with no reported model or workers says
   "Not provided by the current source" per field, never a guess.
2. **Execution Timeline** — the two-track proportional bar. Click a stage
   segment to filter the event stream through the worker-id carrier ONLY;
   a stage without a worker id states "the stream cannot be narrowed".
   A PROVEN zero-duration stage renders an honest tick at its true
   position; open-ended belongs solely to a missing end. A negative-span
   stage is INVALID — it never draws a bar length.
3. **Methodology** — the methodology-specific layer: ladder, phases,
   evidence and fit, carried in this zone.
4. **Artifacts** — the actual outputs, prominent, on the untouched
   three-state lane. A failed artifact scan keeps a `Retry scan`
   affordance.
5. **Verification** — results and evidence, with the collapsed-by-default
   evidence disclosure.
6. **Raw Events — last.** Full data: search box, kind/stage/worker
   filters, expandable rows, and the inline inspector as a secondary
   tier beside the stream, never a modal.

Absence faces are stated, never blank. A load failure is an error panel
with `Retry`. A search that looks like a time says the event clock is
not a search field. An all-empty registry says no runs exist; a filtered
empty says no runs match, with `Clear filters`. The duration card shows
`invalid n` only when the server asserted invalid endpoints, and the
trends ledger shows `unbucketed n` only when runs fell outside every
bucket — a key the server never asserted adds nothing.

### SDD evidence grounding (v0.0.8.1)

For a `superpowers` run, every completion claim now answers to
**file + line + event, or honestly reads not observed**. The evidence law
(owner 12/05): what an agent SAYS is not evidence — what a superpowers
skill LANDS in a contract file is. A query-time derivation
(`argus/steps.derive_sdd_evidence`, grammar in the pure table
`argus/evidence_grammar.py` — paths, ledger-line shapes, the 5-script
registry, both write channels) grades each observation into one of three
strengths and ships them as the OPTIONAL `sdd_evidence` face of RunDetail:

- **mechanical** — a registered SDD script (`task-done`, `task-brief`,
  `task-start`, `review-package`, `sdd-workspace`) invoked at a command
  segment lead AND paired with a GREEN result. The script name merely
  QUOTED inside another command (`git commit -m '...task-done...'`,
  `grep -rn task-done`) declares NOTHING — words wearing a command
  costume never promote.
- **file-landed** — a write tool or an append command (`cat`/`tee`/
  `printf`/`echo >>`, `tee -a`) whose target matches a contract path and
  whose VERBATIM bytes carry a ledger line (`Task N: complete`,
  `fix round 1/5`, `Ruling:`, `Final review: self-review`, …). Both
  channels match on the shell SYNTAX view — a `>>` or separator living
  inside quotes / a heredoc body is words, not a redirect — and the
  landing attempt must not be answered RED: a paired result with
  `exit_code != 0` (else live-arm status verdict) declares NOTHING
  (lines dropped, never demoted); green-or-unanswered stands. It
  certifies auditable landing, never content truth.
- **claim-only** — the same shape found ONLY in assistant prose: rendered
  visibly, graded `not observed`, never promoted (ADR-0002).

On the rail, each node carries tier chips (solid anchor = mechanical,
hollow anchor = file-landed, warning triangle = claim/not-observed —
shape + word, never color alone); the drawer lists per-task evidence
lines VERBATIM, each expanding to the raw event that carried it. A
claim and the ledger disagreeing render DUAL — both ship, no cause
attribution. Absent evidence is an ABSENT key, never `[]`: a
non-superpowers run and a recognized-but-silent run each get their own
honest empty. Non-goals: no filesystem existence checking, no reading
verdict semantics, no chat NLP. Corpus:
`fixtures/synthetic/sdd_home/` (five families, front-door only);
acceptance walker: `.superpowers/sdd-v0081/e2e_v0081.py` (two
consecutive byte-identical green runs). Release label **0.0.8.1** (trio;
`contract_version` stays 0.0.3 — additive, ADR-0004).

### Task hierarchy, rework analysis & workflow lanes (v0.0.9)

Everything here is derived purely from facts already in the store:
three new read-time views, zero new events, zero storage or interpretation-plane
movement (CHANGELOG v0.0.9; the interpretation stamp deliberately stays
`@0.0.7.1` — no scan logic moved, the v0.0.8.1 precedent verbatim).

- **Task hierarchy** (`argus/tasks.py` → OPTIONAL `tasks` key on
  RunDetail, fact-gated): a run's plan tasks and delegated workers render
  as a tree — but a containment edge exists ONLY where the session FK
  (`worker_spawned` → parent worker) records one. Task-level parents and
  ALL dependency edges have no carrier in the event model and say
  "Not observed" as a standing line, never a drawn connector. Cycles,
  duplicate ids, conflicting or missing targets surface honestly with
  provenance; nothing is silently repaired. Tree/List toggle, 360px list
  face, keyboard navigable; per-task provenance expands to the events
  that carry it.
- **Rework analysis** (`argus/rework.py` → OPTIONAL `rework` key):
  observed repetition counted ONLY from three deterministic signals —
  the `Task N: fix round R/5` ledger grammar (same table as v0.0.8.1
  evidence law), `order_notes` phase-rank regression (equal to the
  dashboard's hotspot unit), and a verification failed→re-run chain
  (opt-in kwarg; every pre-existing call site stays byte-identical).
  Each instance expands to its attempt sequence — chronological,
  status/worker/tool/gap where the timestamps support it, each attempt
  linking into the Raw Events inspector. Counts, never rates (no honest
  denominator exists); the standing note says
  "Observed repetition; cause not inferred."
- **Workflow lanes** (`web/src/workflowView.ts`): the rail's second face
  — stage lanes with node chips placed by recorded sequence, worker
  lanes where intervals provably overlap, rework markers only on
  wire-carried facts. Solid connector = explicit fact; timeline position
  = sequence ONLY; a connector never implies causality. Dense same-slot
  nodes fan vertically by a proximity law pinned to the CSS slot cap;
  zero pairwise collisions measured on demo-42-r01 itself at all five
  widths.
- **v-next cleared** (blade N1): M-B4 colon-spacing, F-FIN-B1 ghost
  class (removed, plus a primitive-wide class guard), F-FIN-B2 stale
  test description — each closed with commit + test/rendered evidence;
  the wt-seg and zone-6 documented exceptions were re-reviewed and KEEP,
  not erased. Run Detail reads in instruction §5.2 order (rework +
  verification now above artifacts; zone numbering truthful).
- Rendered §5.4 matrix: `docs/evidence/v009-u1/` (65 legs, seven named
  faces × five widths, zero RED); acceptance walkers unchanged
  (`e2e_v0081.py` 30 legs ×2 + `e2e_v5.py` 23 legs ×2, byte-identical).
  Release label **0.0.9** (trio; `contract_version` stays 0.0.3 —
  additive, ADR-0004).

### Methodology Evidence Profiles — architecture convergence, Phase 1 (v0.0.10)

The methodology layer becomes data: one **Profile** per methodology
(a pure-Python module of six typed blocks — meta / identity / grammar /
workflow / conformance / gating — validated at register time, frozen after,
zero runtime schema validator) rides the registry as its **sixth slice**,
alongside fingerprints and workflows. The live table is
`argus.profiles.PROFILES` — both registration doors (direct and
runtime-slice) land in the SAME object, single source of truth (contract
§19/§20). The first full profile is **superpowers, ported**: all adapter
grammar rows moved into `argus/profiles/superpowers.py`, the read faces now
resolve methodology-keyed grammar rows at exactly ONE adaptation point
(`steps._evidence_view`), and the derivator takes an explicit `methodology=`
parameter whose default keeps every pre-existing call site byte-identical.
The port's behavior-preservation claim is measured, not asserted: the same
corpus replayed before vs after through 44 wire endpoints hashes
**4-way byte-EQUAL** (`docs/evidence/v010-m2/`, `e4b868bc…084e9`), with a
no-scrub attack showing the only raw diffs are the two declared volatile
fields. An owner mid-knife law was met too: profiles are **runtime-neutral
BY LAW** — a reflective matcher audit plus a dual-arm portability golden
prove zero runtime tokens in any matcher field. Zero-diff everywhere that
matters: OpenAPI, events, collector, storage, interpretation and
normalizers are byte-untouched vs the v0.0.9 line, contracts grew only by
appending §19/§20 — so **no RE-PIN**, and the interpretation stamp
deliberately stays `@0.0.7.1` (no scan logic moved; ruling in CHANGELOG).
Withdraw law, freeze law and the two-door single-table proof are each
mutation-tested; the M2 review's one MINOR (a vacuous freeze pin) was
closed with mutable-slot rows plus a negative control that turns RED when
freeze is removed. Release label **0.0.10** (trio; `contract_version`
stays 0.0.3).

### Sequences engine — E-1 grammar, ONE engine, the X7 fork point (v0.0.11 A4)

`argus/sequences.py` is the E-1 rev3 engine: grammar productions live
in `argus/e1_grammar.ebnf` with canonical rule examples in
`argus/grammar_examples.yaml` (single truth source — docs cite entry
names, never restate YAML; 12/12 registration self-check pinned in
`tests/test_v011_e1_grammar_selfcheck.py`). The legacy red→green chain
law is RETIRED, not forked (X1 no-second-engine law): it ships as the
ONE built-in declarative row `fix-chain-builtin` running on this
engine, and the historical chain wire field is a pure alias-map
projection of the engine output (rev3 §2.4 frozen table) —
byte-identical on both pin faces (golden 44/44 digest
`040c9591…` + the v0071 real-chain tables). Window machinery is
reused, never re-spelled (`argus/windows.py`). The engine's own
observation surface rides the SAME two-gate dark law as the deviation
face — flag-off == today's wire, byte for byte.

**X7 (owner-pending, LIMIT-4) — verbatim acceptance line**:「flaky
Out-of-Order 腿擱置於 X7 owner 裁決之後（A4f）；X7 unapproved 下本刀
兩臂皆不實裝」。Neither fork arm is implemented: the group-scope key
name appears nowhere under `argus/` (grep pin as a test), and the
flaky counterexample corpus ships as TEST DATA ONLY
(`tests/fixtures/sequences/a4_flaky_corpus.json`) — outside every
decision path.

### Skill contract wire — execution windows, deviations, Gate 2 lit (v0.0.11)

The positioning pivot release: Argus now observes **how skills execute**, not
just which methodology a run resembles. A per-load **skill-contract table**
(`skill_contracts` on the RunDetail wire) pairs each `skill_view` load with
its step vocabulary and — when an answering result exists — the full-text
`contract_sha256` fingerprint (Z-CAR B1 preserves the whole payload at the
collector write points; the 400-char excerpt era is over). Execution
**windows** bound each contract instance; the **deviations** engine emits
Missing / Skipped / Out of Order / Modified / Unverified rows with the
window-scoped evidence laws of the REV design (a window ending is not a
window completing; no coverage mapping, no Missing). Identity arms stay
graded: `declared_via` / `detected_via` never fabricate — an unanswered load
ships honestly without a fingerprint. UI: per-load rows render contract chips
with the exact 64-hex hash; unverifications surface as chips, never pixels of
inference. Everything shipped dark-first behind two gates; the final flip
(Blade-A) re-pinned the five golden-leg digests and the aggregate to the
owner-reviewed values, with the OpenAPI Appendix A schema (Blade-B) validating
every lit face. The one permanent `xfail` is the roadmap marker for the
coverage-mapping contract (form-2 completion stays dark by law until its
carrier exists).

### Demo dataset generator (v0.0.4 T4)

`python -m argus.demo seed [--store PATH] [--count N] [--seed S]`
(or `argus.demo seed <dir>` — `<dir>` is the store directory holding
`argus.db`) synthesizes a realistic Hermes home and imports it through
the SAME door the real importer uses (ruling R-G, no bypass): every demo
event's provenance unfolds to the generated `state.db` rows under
`<store-dir>/demo-homes/`, and the corpus covers every shape —
superpowers full brainstorm→plan→implement→verify→review, declared-only,
unrecognized, non-dev, failed, running (unterminated) and a transcript-
pruned run (honest `unknown` — never defaulted to done). Timestamps
spread over 30 days deterministically from `--seed` (default 42).
Dataset ids carry the anchored `demo:` grammar the `/stats`
`synthetic_datasets` probe matches — the dashboard's "Demo data —
synthetic, through the normal import pipeline" banner is driven by that
field ONLY.

```sh
python3 -m argus.demo seed ./argus-data --count 10   # seed a store
python3 -m argus.demo verify                          # seed temp store, print stats table
```

**The product never seeds itself** (Ruling F1, 12/02): no boot-time
import — seeding is a deliberate operator command. Re-running `seed`
with the same `(--seed, --count)` over the same store replays
all-duplicate through the import manifest (zero rewrite).

**Docker (PARTIAL):** [`docker/compose.yml`](docker/compose.yml) +
[`docker/Dockerfile`](docker/Dockerfile) are a multi-stage build (node 24
dashboard build → python 3.13-slim `pip install .`, port 8230, `/data`
volume). **No docker daemon exists in the build sandbox**, so every directive
was verified by manual review instead of `docker build` — the full
PASS/UNVERIFIED ledger is tracked at [`docker/CHECKLIST.md`](docker/CHECKLIST.md)
(moved out of the gitignored `.superpowers/sdd/docker-checklist.md` task-8
artifact, contents verbatim). Run `docker compose -f docker/compose.yml up
--build` on a host with a daemon to close its R-D1.

### 部署信任邊界 (deployment trust boundary)

- **Bind = the boundary.** Local serving binds loopback (`--host 127.0.0.1`
  above), and since v0.0.3.1 the compose file publishes
  `127.0.0.1:8230:8230` (audit S2). The uvicorn `0.0.0.0` INSIDE the
  container is not the trust boundary — the host-side port mapping is. A
  laptop on LAN/hotel wifi exposes nothing until you deliberately edit that
  line.
- **Display redaction is not transport security.** The dashboard masks
  common credential formats (Bearer/AKIA/ghp_/xox…/PEM headers/`password":`)
  at RENDER time only (RunDetail evidence payloads, with an honest
  per-run "Show unmasked raw text" toggle). The HTTP transport itself is plain,
  unauthenticated loopback — anyone on the machine who can reach the
  endpoint sees the raw store. That is the local-first trust model: the
  endpoint is reached only by parties you already trust. TLS/auth is the
  v1.0.0 authentication-boundary item (ROADMAP), not this version's claim.
- **SSE token honesty.** `GET /api/v1/stream` carries NO token and no
  credential of any kind. The UI "Live" state means exactly
  "subscription to this datasource's endpoint succeeded" — never
  "authenticated secure channel". Whoever can reach the endpoint can
  subscribe to the full event stream.

**Re-import policy** (canonical text: `argus/backend/ingest.py` +
`argus/backend/importer.py` §Re-import): re-importing the **same
`--dataset-id`** replays duplicate-clean — every event resolves to its
recorded id via the import manifest, zero rewrites, byte-identical canonical
store. An **out-of-order backfill** re-import renumbers seqs per run (ruling
R4 recomputes 0..n-1); events whose recomputed seq collides with stored rows
are refused **honestly** (`seq-conflict` rejections in the response) —
**stored facts are never mutated**, first arrival is the fact. Use a distinct
`--dataset-id` per snapshot if you want the shadow copy kept.

What you get in the **Argus** tab:

- A run picker (title + stages done/total) with a methodology badge —
  runs that match the `superpowers` skill shapes are tagged `superpowers`;
  everything else says `unrecognized` (plain run), never a fake pipeline.
- A pipeline column of stages (plan task / review / gate / worker), each with
  a status glyph (✅ 🟢 ❌ ◌), model, age, and kind tag. Mobile-first: readable
  at ~400px; tap a row to expand its inline detail drawer (goal, final
  summary, tool calls). Deep links: `?run=<session_id>` selects a run,
  `?drawer=<stage name>` opens one drawer on first load.
- Honest degradation: a corrupt/missing `state.db` or unreadable transcript
  never 500s — you get summary-only rows plus a warning line, or
  `unknown session` for an id that truly can't be resolved.

## v0.0.3.1 — audit fixes + UI information redesign (2026-12-01, 實作完成待批)

Contract/schema churn: ONE owner-approved additive amendment
(`RunSummary.runtime`); the other contract files: zero characters.
Baseline now **286 pytest + 80 vitest** (v0.0.3's 266+19 plus this
version's work). CHANGELOG:

- legacy o: offset cursors now index the keyed spine; with filters their
  page contents may differ from v0.0.3 (deprecated path, docstring'd)
- RunSummary gains optional runtime field (additive, Roy-approved 12/01)
  — list rows show a runtime chip FIRST (comma lists verbatim; absent
  field -> pre-amendment fallback, never a dash)
- keyset (k:) cursors no longer skip/duplicate rows under same
  `occurred_at` runs + mid-walk inserts (page windowing fixed on the
  keyed spine)
- 405 answers with a proper envelope, no longer internal-error; sanitized
  4xx/5xx messages never echo input fragments (sentinel-string tests)
- display-time credential redaction lands in the evidence drill-down
  (per-run unmasked-raw toggle is in-memory only, never persisted)
- three-page UI rebuild on design tokens: runs list, run detail (honest
  evidence channels, no scores), NEW Datasources page (status
  color+text dual-coded, 「本 instance datasets」, isolation note);
  nav label 「資料源」; time formatting follows the user's system locale
  (international users — Roy 12/01)
- **Docker 實機 NOT RUN** for this version (daemon-free sandbox): the S2
  loopback bind + checklist notes are config/review artifacts only — see
  `docker/CHECKLIST.md`

## v0.0.3.2 — concurrency fix + masking corpus + Warm Gruvbox (2026-12-01, 實作完成待批)

Contract churn: ZERO characters (`git diff 19b9a13..HEAD -- contracts/`
empty — verified at tag time). Baseline now **299 pytest + 256 vitest**
(286+80 before). CHANGELOG:

- **SQLite concurrency fix**: every `_con` read path serialised under the
  store lock + `busy_timeout` + rollback-before-retry on SQLITE_BUSY.
  Reproduced on BASE at 8x200 concurrent load (14.5% HTTP / 4.6% raw 500
  rate), measured 0%/0% after — plus a genuine two-process contention test
  (CLI importer vs live server). v0.0.4's 基礎修正 debt: CLEARED.
- **Masking regression corpus**: dual-direction (must-mask / must-not-
  over-mask) corpus over `redact.ts`, plus a display-path audit that greps
  every render sink; the audit allow-list now matches PER EXPRESSION, so a
  raw sink sharing a block with an allow-listed one goes RED (T6 hardening).
- **Warm Gruvbox design system**: full palette move (SOLE table in
  `web/src/tokens.css`, `docs/design-system.md`), dark-sidebar shell, five-
  column runs table with ≥1280px master-detail, detail/datasources pages
  re-skinned; v0.0.3.1 transitional aliases fully retired (config diet in
  T6: the seven dead entries are gone too). 768–1023px band flips to the
  collapsed topnav so the content column never drops under 640px.
- **Adapter 命名定案**: the methodology-interpretation component is the
  **Methodology Adapter** — the authoritative naming section lives in
  `docs/architecture.md` (12/01 Roy decision; interim "Interpreter" reverted).
- Responsive/e2e: instruction §7 flows 1–12 scripted end-to-end against the
  live app (`.superpowers/sdd-v0032/e2e_v0032.py`), five viewports
  (1280/1024/768/420/360) measured zero horizontal overflow.
- **Docker/GX10 實機 NOT RUN** (as instructed): `docker/CHECKLIST.md`
  carries the v0.0.3.2 follow-up verification list — produced, not executed.

## v0.0.4 — Extensibility hardening + stats surface (2026-12-02, 實作完成待批)

Contract churn: ONE additive amendment — `GET /api/v1/stats` +
`StatsResponse` schema (OWNER approved 12/01; `git diff 19b9a13..HEAD --
contracts/` is that only: required fields, existing schemas, the Event
Protocol and SSE events untouched; storage SQL DDL zero change). Baseline
now **339 passed + 1 environmental skip (340 collected)** + **270 vitest**
(299+256 before; the skip is the T2 disk-capacity corpus gate on a <400 MB
tmp box). **Docker/GX10 實機 NOT RUN** — see `docker/CHECKLIST.md` v0.0.4
list (produced, not executed). CHANGELOG:

- **RuntimeRegistry seam (T1)**: all runtime dispatch converges on one
  registry + one crossing point, import-direction linted (AST, positive
  control included). A throwaway fake second runtime walks the FULL
  pipeline while `storage.py`/`app.py` stay BASE-hash pinned — the
  "new runtime touches no core" claim is now machine-proven, not prose.
  CLI remains hermes-only (no `--runtime` flag);
  `docs/runtime-integration-guide.md` is the new-runtime runbook.
- **Bounded store locks (T2)**: `iter_raw` reads chunked under the lock —
  250k-row single-breath reader waits of 1.4–2.1 s (BASE) become max
  13.5 ms; order identity byte-proved.
- **`GET /api/v1/stats` (T3)**: honest aggregation (runs, four-bucket
  `by_status` with the sum==runs law, latest-chain interpretation, duration
  with asserted denominator, anchored `demo:` synthetic probe). Discovery
  is by feature-probe (404) — `capabilities.contract_version` stays the
  served-contract identity "0.0.3" (ADR-0004).
- **Demo generator + stats cards (T4)**: `python -m argus.demo seed` (and
  `verify`) synthesizes a real-format Hermes home and imports it through
  the SAME door — provenance unfolds per event to the generated files.
  The product NEVER auto-seeds (ruling F1); the four dashboard cards read
  ONLY the API (zero hardcoded counts), and the 「示範資料」 banner is
  driven solely by `synthetic_datasets`.
- **Release label (T5, review F4)**: the dashboard sidebar now renders the
  true product release **v0.0.4** (`InstanceInfo.version` / FastAPI
  `app.version`); the contract key deliberately does not move. One narrow
  CSS fix rode along: <768px stacked table cells may wrap (`flex-wrap`) —
  the 360px demo sweep exposed a 5px overflow otherwise.
- Regression: `.superpowers/sdd-v004/e2e_v004.py` — v0.0.3.2 flows 1–12
  kept verbatim + steps 13–16 (release label, stats truth table on the
  demo-seeded env, empty-db true-zeros control, five-viewport re-shots).
  16/16 PASS, zero pageerrors. Roy-facing shots in
  `.superpowers/sdd-v004/shots/` are demo-seeded per the 12/02 amendment
  plus one honest empty-db control.

## v0.0.4.1 — Typography: identifier truncation system (2026-12-02, 實作完成待批)

Roy ruling (12/02): identifiers never break mid-word — 「換行是內容的權利,
不是識別詞的預設」; overflow = truncate + ellipsis with the full value kept
reachable (`title`; run_id keeps its CopyButton). Web-only: zero backend/
contracts diff — pytest stays **339 passed + 1 environmental skip**; vitest
**283** (270 before). CHANGELOG:

- **T1 site-wide truncation system**: `.truncate-1`/`.clamp-2` utilities
  (recipe: `docs/design-system.md` §2) on chips, tables, legend, endpoints,
  session ids, titles — probe inventory 51 wrapped identifier rows → 0;
  bidirectional static-scan test pins break-* off identifier containers;
  `e2e_v0041_t1.py` 6 viewports × 4 flows PASS; before/after shots vision-checked.
- **T2 boundary fix (review F-1, Roy ruling)**: the truncate/wrap boundary is
  value-SHAPE-based (whitespace-free token ⇒ truncate; free text ⇒ wrap), not
  evidence-type — fingerprint evidence values now mirror the declared-value
  treatment (`.truncate-1` + `title`); wrapping survives ONLY in the expanded
  payload `pre` (content allowlist tightened; ellipsis DOM+pixel+vision proven).

## Layout

Mirrors what ships into `~/.hermes/plugins/argus/`:

```
argus/                     # pure-python replay core (no HTTP, no dashboard)
  probe.py                 #   read-only home survey (CLI: python3 -m argus.probe <home>)
  events.py                #   canonical event dataclasses + new_event_id() UUIDv7 (v0.0.2)
  interfaces.py            #   runtime_checkable Protocols for the seams (v0.0.2, zero logic)
  sources.py               #   facade re-exporting argus.runtimes.hermes; the state.db
                           #   readers (mode=ro; schema facts isolated in _mapping,
                           #   tagged '# VERIFIED@<probe>' since v0.0.1.1)
  runtimes/hermes.py       #   the Hermes reader body (moved from sources.py in v0.0.2)
  trace.py                 #   neutral Run/Stage/Worker/ToolCall dataclasses
  adapters/superpowers.py  #   methodology classifier / stage labeller
contracts/                 # v0.0.2 single source of truth (specs only, no code)
  argus.openapi.yaml       #   ingestion + backend/datasource HTTP API
  storage-policy.md        #   raw/canonical store rules, IDs, status projection
  integration-contract.md  #   integrator obligations, MUST list, known limitations
  reliability-spec.md      #   ID/idempotency/ordering/retry/buffer (the authority)
  examples/                #   canonical/raw example payloads (linted by test_contracts.py)
dashboard/                 # what the Hermes dashboard host loads
  manifest.json            #   tab + entry + css + api declaration
  dist/index.js            #   one IIFE, no build step; registers via
                           #   window.__HERMES_PLUGINS__; renders a one-line
                           #   notice (never crashes) if the dashboard SDK is old
  argus.css                #   mobile-first styles
  plugin_api.py            #   read-only FastAPI router (GET /runs, GET /runs/{id})
fixtures/                  # synthetic session fixtures + probe report (see fixtures/README.md)
tests/                     # pytest suite incl. headless chromium render checks
docs/evidence/             # acceptance screenshots (mvp.png) + plan PDFs
```

## Install

1. Copy (or clone) this directory to `~/.hermes/plugins/argus/`:
   ```sh
   cp -r argus ~/.hermes/plugins/argus   # adjust source path to your clone
   ```
   Final layout check: the host discovers the tab via
   `~/.hermes/plugins/argus/dashboard/manifest.json`, whose `api` field points
   at `dashboard/plugin_api.py` (the module must expose `router`), `entry` at
   `dashboard/dist/index.js`, `css` at `dashboard/argus.css`.
2. **Restart the Hermes dashboard.** API routes mount at startup only — a
   running dashboard will not pick up `plugin_api.py` until restart. An
   "Argus" tab then appears (position: end).
3. Uninstall = remove the directory. Nothing else was touched.

`HERMES_HOME` selects which home is replayed (default `~/.hermes`); tests point
it at fixture homes.

## Real-data reconciliation (v0.0.1.1) — DONE

v0.0.1 was built and accepted against **synthetic** fixtures (Roy was
phone-only). v0.0.1.1 replaced every schema guess with the **verified real
Hermes persistence format**, measured 2026-11-30 against hermes-agent main @
git.14c58b5 via `fixtures/real/probe-report.json` + `fixtures/real/state.db`
(git-ignored; see `fixtures/README.md` for the WAL-sidecar caveat — always
copy `state.db*`, never `state.db` alone). All transcripts live ONLY in
`state.db` (`sessions` + `messages` tables); the `sessions/*.jsonl` read path
is retired — post-flush homes may not even have those files.

Reconciliation checklist — every parked v0.0.1 item, closed:

- [x] **sources read the DB format** — `sources._mapping`'s `# UNVERIFIED`
      quarantine cleared (facts now `# VERIFIED@hermes main git.14c58b5`);
      `probe.py` keeps its own layout defaults on purpose (it is the
      discovery tool that feeds the reconciliation), and the
      `CHECKPOINT-RECONCILIATION` salvage mirror in `plugin_api.py` is
      reconciled to the same row shape + top-level rule.
- [x] **child linking** — delegate children resolve ONLY via the
      `parent_session_id` FK (+ goal-text evidence); the v0.0.1 pool-order
      guessing is deleted from the code.
- [x] **superpowers marker placement** — the real transcript carries
      `superpowers:<name>` in the skill_view call's **arguments** JSON;
      `ToolCall.args` (first 200 chars) exposes it to the adapter, and the
      title/model/summary scan stays as a secondary signal.
- [x] **drawer heading `Tools (N)`** — prints the worker's `tools_total`
      (real count), not the 500-capped list length: a 503-call worker reads
      `Tools (503)` + `+3 more` (regression-tested in
      `tests/test_e2e_real_format.py`).
- [x] **status vocabulary tags** — `completed`, `cli_close` and
      `agent_close` are now VERIFIED with probe citations; the never-observed
      failing strings moved to the list below.

Acceptance proof: `tests/test_e2e_real_format.py` (headless chromium at
420px) builds a real-FORMAT superpowers home end-to-end and asserts the DOM
shows the `superpowers` badge (not `unrecognized`) plus a `plan_task` row and
a `review` row; `docs/evidence/v011-pipeline.png` is that run's screenshot.

**Version-drift re-probe** (run after upgrading Hermes, before trusting
`_mapping`):

```sh
python3 -m argus.probe ~/.hermes --json > /tmp/probe.json
diff <(jq -S .state_db fixtures/real/probe-report.json) <(jq -S .state_db /tmp/probe.json)
```

…a diff means the persistence format moved — re-verify `sources._mapping`
against the new report before anything else.

Still open: install the plugin against your own history with
`hermes plugins install /path/to/argus`, restart the dashboard, and reload
the Argus tab.

**Deferred to v0.0.3:** the `failed` / `interrupted` / `timed_out` status
strings remain unobserved in real data (only `completed` +
`cli_close`/`agent_close` ever seen). v0.0.2 *defines* the closed vocabulary
(`argus/events.py::STATUSES` + the contracts' status-completeness clause,
reliability-spec §Assignment Matrix); validation against reality happens
when Live Ingestion arrives in v0.0.3.

## Still UNVERIFIED (post-v0.0.1.1) — closed in v0.0.2

v0.0.2 is contracts-only, so the three remaining park-outs below close by
**ownership assignment**, not by code (ROADMAP v3):

- **Pending row-level check** and the **500-char goal excerpt cap** —
  registered as Hermes Normalizer **known limitations** in
  [`contracts/integration-contract.md`](contracts/integration-contract.md)
  §4 (Known limitations), to be reconciled in v0.0.3 — not contract gaps.
  Code refs moved with the reader in slice 3: `argus/runtimes/hermes.py:343`
  (pending) and `argus/runtimes/hermes.py:470` (goal cap).
- **Concurrency** — ownership settled in the contracts: store/wiring
  boundaries per integration-contract §1, idempotency/buffer semantics per
  reliability-spec §2/§5; the process-global `WARNINGS` ledger is documented as
  the v0.0.2 reality in `argus/interfaces.py`. `plugin_api._CACHE`
  retirement lands in v0.0.3 with the standalone backend's per-request
  readers (the benign-race exposure today is dashboard-threadpool-only).

## Tests

```sh
python3 -m pytest -q          # from the repo root (pytest 9.x)
```

Suite as of v0.0.3: **266 passed** (the 142 v0.0.2 contract/interface pins
are all still here, untouched — plugin compatibility); plus `cd web &&
npm test` → 19 vitest cases for the dashboard (registry, evidence paging,
interpretation-state classifier). As of **v0.0.3.1**: **286 passed** +
**80 vitest**; as of **v0.0.3.2**: **299 passed** + **256 vitest**; as of
**v0.0.4**: **339 passed + 1 environmental skip** (340 collected) +
**270 vitest**; as of **v0.0.4.1**: pytest unchanged (zero backend diff) +
**283 vitest**; as of **v0.0.5**: **437 passed + 1 environmental skip**
(438 collected) + 289 vitest; as of **v0.0.6**: **545 passed + 1
environmental skip** + **332 vitest**; as of **v0.0.7**: **614 passed + 1
environmental skip** + **429 vitest**; as of **v0.0.7.1**: **734 passed +
1 environmental skip** + **489 vitest**; as of **v0.0.8**: **855 passed** +
**801 vitest**; as of **v0.0.8.1**: **935 passed + 1 environmental skip** +
**812 vitest**; as of **v0.0.9**: **1039 passed** (0 skips on a scratch-
sufficient host — see CHANGELOG v0.0.9) + **971 vitest** (see the
per-version CHANGELOG sections for what grew).

The suite covers the trace model, probe, sources, superpowers adapter, API
router (via TestClient), and live headless-chromium render checks
(`tests/test_frontend_render.py`, which boots `tests/dev_serve.py` — dev-only
harness, not shipped). Render checks write screenshots to pytest tmp dirs, so
reruns never dirty committed evidence.

## Acceptance evidence

`docs/evidence/mvp.png` — 420px pipeline with one drawer open, against the
v0.0.1 synthetic home (historical). `docs/evidence/v011-pipeline.png` — the
**v0.0.1.1** acceptance shot: the same 420px view against a REAL-FORMAT
superpowers home, captured by `tests/test_e2e_real_format.py` during its run
(`ARGUS_EVIDENCE_PATH=docs/evidence/v011-pipeline.png python3 -m pytest
tests/test_e2e_real_format.py::test_real_format_superpowers_home_renders_pipeline`).
Task 6's intermediate shots (`task6-*.png`) are historical; tests no longer
touch them.

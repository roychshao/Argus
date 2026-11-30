# Argus — read-only session replay for the Hermes dashboard

Argus is a Hermes dashboard plugin (v0.0.1.1) that replays **past** sessions from
your Hermes home into a methodology-aware pipeline view. It never writes
anything: `state.db` is only ever opened via a sqlite `mode=ro` URI (and never
created), transcripts are read row-by-row from the db (never slurped), and
there are zero Hermes-core changes — everything lives under this plugin
directory.

That is the **current shipped shape (v0.0.1/v0.0.1.1)**. The product direction
is a standalone, local-first, agent-agnostic observability platform — see
[`docs/ROADMAP.md`](docs/ROADMAP.md) (v3) for the six-stage pipeline and the
version plan; the Hermes plugin remains a compatibility entry point.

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

## Layout

Mirrors what ships into `~/.hermes/plugins/argus/`:

```
argus/                     # pure-python replay core (no HTTP, no dashboard)
  probe.py                 #   read-only home survey (CLI: python3 -m argus.probe <home>)
  sources.py               #   state.db readers (mode=ro; schema facts isolated
                           #   in _mapping, tagged '# VERIFIED@<probe>' since v0.0.1.1)
  trace.py                 #   neutral Run/Stage/Worker/ToolCall dataclasses
  adapters/superpowers.py  #   methodology classifier / stage labeller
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

## Still UNVERIFIED (post-v0.0.1.1)

Open per ROADMAP v3 (`docs/ROADMAP.md`, six-stage pipeline plan):

- `failed` / `interrupted` / `timed_out` status strings were never observed
  in real data (only `completed` + `cli_close`/`agent_close`). The status
  vocabulary gets *defined* in the v0.0.2 Canonical Event Schema and only
  *validated against reality* when Live Ingestion arrives in v0.0.3.
- The assistant-branch pending check only inspects the **current row's**
  calls (`sources.py:341`) — latent until real transcripts show mid-session
  dropped result rows. Resolve when Hermes-specific parsing moves into the
  Hermes Normalizer (v0.0.2 scope: architectural separation).
- The 500-char goal excerpt cap (`sources.py:468`) means a methodology
  marker past the 500th char of one delegate goal would evade detection
  there. Same home: v0.0.2 Normalizer/Adapter separation (or a documented
  schema-level truncation policy).
- Concurrency: `sources.WARNINGS` is a module global and `plugin_api._CACHE`
  is a plain dict — a benign race under the dashboard threadpool today (no
  server consumer). First real exposure is the v0.0.3 standalone backend
  with per-request readers; the contract (who owns warnings, cache
  invalidation) must be settled in the v0.0.2 Ingestion/Query API contract.

## Tests

```sh
python3 -m pytest -q          # from the repo root (pytest 9.x)
```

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

# Argus — read-only session replay for the Hermes dashboard

Argus is a Hermes dashboard plugin (v0.0.1) that replays **past** sessions from
your Hermes home into a methodology-aware pipeline view. It never writes
anything: `state.db` is only ever opened via a sqlite `mode=ro` URI (and never
created), transcripts are streamed line-by-line (never slurped), and there are
zero Hermes-core changes — everything lives under this plugin directory.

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
  sources.py               #   state.db + sessions/*.jsonl readers (mode=ro; schema
                           #   facts isolated in _mapping, tagged '# UNVERIFIED')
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

## When you have a computer (v0.0.1.1 checkpoint)

Everything in v0.0.1 was built and accepted against **synthetic** fixtures
(Roy was phone-only). Two commands to close the loop on real data:

1. Drop real fixtures and re-run the probe, then reconcile the schema facts
   tagged `# UNVERIFIED` in `argus/sources.py::_mapping` against the live
   report (this is the deferred Task 2/Step 5 checkpoint — see
   `fixtures/README.md` for the WAL-sidecar caveat: always copy `state.db*`,
   never `state.db` alone; everything under `fixtures/real/` stays git-ignored):
   ```sh
   mkdir -p fixtures/real
   cp ~/.hermes/state.db* ~/.hermes/sessions -t fixtures/real/
   python3 -m argus.probe fixtures/real --json > fixtures/real/probe-report.json
   ```
   …then note the outcome in the SDD ledger (`.superpowers/sdd/progress.md`)
   and fix `_mapping` where the report disagrees.

   Reconciliation checklist parked by design during v0.0.1 (each verified
   against real data before v0.0.2 starts):
   - all `# UNVERIFIED` entries in `sources.py::_mapping`, PLUS the same
     literals in `probe.py:53-54` (a discovery tool may legitimately keep its
     own defaults — decide there), and the salvage mirror tagged
     `CHECKPOINT-RECONCILIATION` in `plugin_api.py` (grep for it)
   - superpowers detection marker placement (does the real transcript carry
     `superpowers:<name>` in tool args/results, and should detection keep
     scanning title/model/summary?)
   - child-link edge cases: pool double-link / delegate-order mismatch
     (`sources.py` `_resolve_child`) on real multi-delegate sessions
   - drawer heading `Tools (N)` -> print `tools_total`, not capped length
   - cosmetic: warning wording `"no state.db under {home}"` must follow
     `_mapping["state_db_file"]`
2. Install the plugin for real:
   ```sh
   hermes plugins install /path/to/argus
   ```
   then restart the dashboard and open the Argus tab against your own history.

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
synthetic home (the single committed acceptance shot; re-shoot manually with
`tests/dev_serve.py` + chromium if the frontend changes). Task 6's intermediate
shots (`task6-*.png`) are historical; tests no longer touch them.

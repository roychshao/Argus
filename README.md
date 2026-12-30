# Argus

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.0.19-green.svg)](CHANGELOG.md)

![Argus run detail DAG (ivory-coffee) — a completed run's four phases joined by forward PASS edges](assets/run-detail-ivory.png)

*Run detail (ivory-coffee) — every declared phase is done (4/4 steps): Design → Implement → Verify → Complete, joined by forward PASS edges.*

![Argus file-viewing (ivory-coffee) — the Worker artifacts page: changed files grouped under their directory tree, a code file selected showing its unified diff](assets/file-viewing-ivory.png)

*File-viewing (ivory-coffee) — the Worker artifacts page groups changed files under their real directory tree; selecting a code file renders its unified diff.*

Local-first, agent-agnostic observability for AI agent runs: a standalone
ingest/query/SSE backend plus a datasource-driven dashboard. Argus replays
**how agents did their work** — runs, stages, workers, artifacts — through a
single canonical trace model, without binding to one agent runtime or one
development methodology.

Current release: **v0.0.19** — see [CHANGELOG.md](CHANGELOG.md) for the full
version history.

## Versions

Three version numbers live in this repo and mean different things:

- **Release** (badge above, `Current release`, [CHANGELOG.md](CHANGELOG.md)) —
  the product release, e.g. **v0.0.19**.
- **Python package** (`pyproject.toml` `version`) — the installable package
  version (currently `0.0.19`); it is kept aligned to the product release.
- **Collector plugin** (`collector/hermes/plugin.yaml` `version`) — the Hermes
  collector plugin version (currently `0.0.13.0`), bumped independently.

The product release is the one that matters day-to-day; the other two are
package/plugin metadata that move on their own cadence.

## Features

- **Canonical trace model** — Run → Stage → Worker → Event/Activity →
  Artifact, preserved across runtimes with full provenance
  (`source_runtime`, `native_id`, `raw_reference`).
- **Six-stage pipeline** — Integrations (thin capture) → Ingestion
  (receive / dedupe / raw preservation) → Processing & Semantic (runtime
  normalizers × methodology adapters) → Core (trace / storage / query) →
  Datasource-driven dashboard.
- **Contract-first** — one OpenAPI contract
  ([`contracts/argus.openapi.yaml`](contracts/argus.openapi.yaml)) governs
  the ingest/query/SSE API; backend and dashboard both speak it.
- **Raw/Canonical separation** — raw events are stored as received; parsers
  can be upgraded and history re-derived without data loss.
- **Historical import + live ingestion** — both paths converge on the same
  canonical model and query API.
- **Runtime collectors** — per-runtime observer plugins push live events
  into the same `/ingest` door. Hermes is implemented today
  (`collector/hermes/`); other runtimes land as sibling directories.
- **Artifact observation & file-viewing** — collectors can emit
  `artifact_observations` (file-level change records: added / modified /
  deleted / binary, with optional unified diff); the dashboard surfaces
  them per worker and per run, with a dedicated Artifacts page showing
  diffs, binary placeholders, and retraction hiding.
- **Token usage observability** — the Hermes collector captures per-LLM-call
  token usage from the `post_api_request` hook and accumulates it per run
  (run total), per stage (calculated from stage markers), and per worker
  (subagent). The run detail surfaces run-level tokens, a DAG node popup
  with per-stage detail (start/end/tokens/workers spawned), and a Workers
  section with per-worker facts. Usage is evidence-only — absent when not
  observed, never fabricated.
- **Local-first, read-only stance** — the dashboard never writes to agent
  runtimes; Argus keeps its own SQLite store.

## Architecture

```mermaid
graph TB
    subgraph "Agent Runtimes"
        A1[Hermes]
        A2[Other Runtimes]
    end
    
    subgraph "Collector Layer"
        C1[Hermes Collector]
        C2[Future Collectors]
    end
    
    subgraph "Argus Backend"
        API[FastAPI<br/>/ingest + /api/v1]
        DB[(SQLite)]
        MODEL[Canonical Trace<br/>Model]
    end
    
    subgraph "Dashboard"
        UI[React Dashboard<br/>Vite + Tailwind]
    end
    
    A1 -->|events| C1
    A2 -->|events| C2
    C1 -->|POST /ingest| API
    C2 -->|POST /ingest| API
    API --> MODEL
    MODEL --> DB
    DB -->|query| API
    API -->|SSE + REST| UI
```

**Data flow**: Agents emit events → Collectors normalize and POST to `/ingest`
→ Backend stores raw events + derives canonical trace → Dashboard queries via
REST/SSE and renders the run timeline.

## Repository layout

| Path | What it is |
|---|---|
| `argus/` | Python package: canonical model, backend (FastAPI + SQLite), demo |
| `web/` | Dashboard: React 19 + TypeScript + Vite + Tailwind |
| `collector/` | Runtime collectors — one standalone plugin per runtime (`collector/hermes/` today) |
| `skills/` | Client-facing skills: `argus-profile-forge` (forge + import a profile) and `argus-progress-mark` (advance the progress bar at phase boundaries) |
| `contracts/` | OpenAPI contract, storage policy, integration contract, examples |
| `tests/` | Backend contract/unit suite (pytest) |
| `docker/` | Single-service Dockerfile + compose (loopback-only by default) |
| `docs/` | Published profile schema + runtime integration guide |
| `fixtures/` | Synthetic + real-format corpora used by tests and demos |

## Run with Docker (backend + dashboard)

One command builds the dashboard and backend into a single image and serves
both — the quickest way to stand Argus up on a Docker-capable machine
(verified target: the GX10):

```sh
docker compose -f docker/compose.yml up --build
```

- Serves the API + built dashboard at **http://127.0.0.1:8230**.
  Loopback-only on purpose: the API is unauthenticated, so the host publish
  binds to 127.0.0.1. To expose it on a LAN, change the port mapping in
  `docker/compose.yml` deliberately.
- The SQLite store + declared profiles persist in `docker/argus-data/`
  (mounted at `/data` in the container).
- Stop: `Ctrl-C`, then `docker compose -f docker/compose.yml down`.

## Native install & run

Prerequisites: Python ≥ 3.13, Node.js ≥ 20 (dashboard only), SQLite
(Python stdlib — no external database).

```sh
# backend
pip install -e .[dev]

# dashboard — build the production bundle so the backend can serve web/dist
cd web && npm ci && npm run build && cd ..

# run the backend — serves /api and the built dashboard (web/dist)
uvicorn argus.backend.app:build_app --factory --port 8230
# store location: $ARGUS_DB (default ~/.argus/argus.db)

# (optional) dashboard dev server with HMR, proxies /api to :8230:
#   cd web && npm run dev
```

Seed a demo corpus through the same front door the collector uses (one
implementation, no bypass): `python -m argus.demo seed`. For a throwaway
smoke check: `python -m argus.demo verify`.

## Installing a runtime collector

Collectors live under `collector/<runtime>/`. Each is a self-contained,
stdlib-only Hermes native plugin (`plugin.yaml` + `__init__` exposing
`register(ctx)`) that maps that runtime's observer hooks to Argus events and
POSTs them to `/ingest` — it never imports the `argus` package, so the host
needs no Argus install. **Hermes** is the only runtime today; future runtimes
are new sibling directories under `collector/`.

> [!IMPORTANT]
> **A run must be declared before events flow.** The collector never fabricates
> a run: until a session runs `argus import-profile <profile.toml>`, every event
> that session emits is dropped (by design — the iron law). Enabling the plugin
> alone makes the dashboard look permanently empty. The import COMMAND is what
> declares the run: the collector sees it (grammar match) even when the profile
> file cannot be read at that moment — the run exists, its events flow, and the
> profile bind DEFERS, self-healing on a later tool call once the file is
> readable (no re-import needed).

### Hermes

```sh
# 1) install the hermes collector into your Hermes plugins directory
#    Linux / macOS:
cp -r collector/hermes ~/.hermes/plugins/argus-collector
#    Windows — Hermes home is %LOCALAPPDATA%\hermes, NOT ~\.hermes:
xcopy /E /I /Y collector\hermes "%LOCALAPPDATA%\hermes\plugins\argus-collector"

# 2) configure the collector (config file; persistent across restarts)
#    copy the example and edit:
cp collector/hermes/config.example.toml ~/.hermes/plugins/argus-collector/config.toml
#    edit ~/.hermes/plugins/argus-collector/config.toml:
#      base_url = "http://127.0.0.1:8230"  # your Argus backend
#      profile = "default"                  # Hermes profile name

# 3) enable the plugin — a copied-in plugin defaults to `not enabled`;
#    without this step it loads nothing and captures nothing, silently.
#    (enable hot-reloads a running gateway — no restart strictly required)
hermes plugins enable argus-collector

# 4) restart Hermes — observer hooks now push live events to /ingest
#    for any session that declared a run (see the IMPORTANT note above)
```

**Config precedence**: config file > environment variables (`ARGUS_COLLECTOR_BASE_URL`, `ARGUS_COLLECTOR_PROFILE`) > defaults. The config file — `config.toml` sitting in the plugin directory next to the collector code (resolved via the plugin's own location, so it works the same on Windows `%LOCALAPPDATA%\hermes` and Linux/macOS `~/.hermes`) — is persistent; environment variables are ephemeral (lost on terminal close or Hermes restart). Use the config file for production setups. On Windows, substitute `%LOCALAPPDATA%\hermes\plugins\argus-collector\` for `~/.hermes/plugins/argus-collector/` in the paths above.

Sanity-check the install:

```sh
hermes plugins list | grep argus    # must show `enabled`, NOT `not enabled`
hermes plugins validate ~/.hermes/plugins/argus-collector
hermes plugins doctor   ~/.hermes/plugins/argus-collector   # expects 8 hooks registered
```

### Why is my dashboard empty?

The collector never fabricates a run (the iron law above). Fastest answer
first — then check in order:

1. **Run the probe**: `python3 -m argus.probe` (from the repo). Its two
   `declaration:` lines say which Argus store it found, how many runs
   minted but never bound (the deferred state), the `~/.argus/profiles`
   file count, and the last deferred-bind path.
2. `hermes plugins list` shows `argus-collector` as `enabled` (not `not enabled`).
3. The backend is running on the collector's `base_url` (default `http://127.0.0.1:8230`).
4. **The session you expected declared a run**: `argus import-profile <profile.toml>`
   ran in it (the `argus-profile-forge` skill forges + imports one). Without this,
   every event that session emits is dropped. The command ITSELF declares the
   run — even an unreadable profile path still declares it (the bind defers
   and self-heals; see the IMPORTANT note above).
5. The command matches the collector grammar — `argus import-profile …`,
   `python -m argus.backend.profile_files …`, or their Windows `.exe` forms
   (`argus.exe`, `python.exe`). All are matched; quotes around the binary or
   the profile path (a Windows venv path, a path with spaces), and flags
   between the binary and the subcommand, are all fine too.
6. The gateway log has no `argus-collector: session … has NO declared run` line
   for your session — the collector logs that once per session (with the fix
   command) whenever it drops events for an undeclared session.
7. A run that exists but shows no profile: the gateway log has a
   ``argus-collector: session … ran `import-profile …` but the profile could not
   be read`` line — the bind DEFERRED (the path is unreadable/missing). Fix the
   path or make the file readable; the bind self-heals on the next tool call.
   Exception: a RELATIVE path resolves against the session cwd, not a `cd` in
   the command — if the Profile sits in another directory the self-heal never
   finds it; re-import with an ABSOLUTE path. The probe's `declaration:` lines
   report the same facts from the store.

## Client skills

Two client skills live under `skills/` — install **both** into the skill
directory your agent recognizes (the directory it loads skills from). A skill
that is not in that directory simply never triggers, so a missed copy is the
most common (and most silent) install mistake:

- [`argus-profile-forge`](skills/argus-profile-forge/) — forges a software
  task's workflow into an Argus **profile** (TOML) and imports it on the
  observer side. Used **once per run**.
- [`argus-progress-mark`](skills/argus-progress-mark/) — at each phase boundary
  of an Argus-bound run, emits `argus mark-gate <check-id>` to advance the
  progress bar. Used **once per phase**.

> [!NOTE]
> The **profile** here is an Argus *workflow* profile — a TOML file you forge and
> import. It is unrelated to the collector's `profile` config key (or the
> `ARGUS_COLLECTOR_PROFILE` env var), which just names a Hermes profile
> (see [Installing a runtime
> collector](#installing-a-runtime-collector)).

**Installing a skill = copying its folder into the directory your agent loads
skills from.** There is no universal fixed path — every agent/runtime decides
where its installed skills live (check your runtime's docs or config, or just
ask the agent). Copy both folders there:

```sh
cp -r skills/argus-profile-forge <your-agent-skills-dir>/argus-profile-forge
cp -r skills/argus-progress-mark <your-agent-skills-dir>/argus-progress-mark
```

> [!IMPORTANT]
> **If you are the AI agent performing this install:** the user has asked you
> to install the Argus client skills — do it now, in this session, not just by
> reading these steps. 1) Locate this repository's `skills/` folder (it holds
> `argus-profile-forge/` and `argus-progress-mark/`). 2) Copy **both** skill
> folders into the skill directory **you** load skills from — the location your
> runtime recognizes as installed skills. You know this location; if you are not
> sure, ask the user where your skills live. Copying them anywhere else does not
> count. 3) Verify both now appear in your skill list (a skill that is not in
> that directory never triggers). Then reply to the user: "Argus client skills
> installed." (The collector and backend are separate steps above.)

Then import a filled profile (the forge skill answers the four required
questions when you fill `profile-template.toml`):

```sh
.venv/bin/python -m argus.backend.profile_files <profile.toml>
# Windows interpreter: .venv\Scripts\python.exe -m argus.backend.profile_files <profile.toml>
# or, after `pip install -e .` (the argus command now exists):  argus import-profile <profile.toml>
```

The profile lands at `$ARGUS_DATA/profiles/<id>.toml` (stored byte-for-byte);
the existing `validate()` gate rejects out-of-domain values at load time.
Full details: [`skills/argus-profile-forge/IMPORT.md`](skills/argus-profile-forge/IMPORT.md)
and [`SKILL.md`](skills/argus-profile-forge/SKILL.md).

### Post-install checklist

- [ ] `argus-profile-forge` **and** `argus-progress-mark` both appear in your
      agent's skill list — a skill that isn't installed never triggers.
- [ ] Collector shows `enabled`: `hermes plugins list | grep argus` (must NOT
      say `not enabled`).
- [ ] `config.toml` sits in the plugin directory with a reachable `base_url`;
      sanity-check with `hermes plugins doctor` (expects 8 hooks).

## Testing

```sh
python -m pytest         # backend suite (contract + unit)
cd web && npm test       # dashboard unit suite (vitest)
cd web && npm run build  # tsc --noEmit + production build
```

## Documentation

- [`docs/schema/profile-spec-v1.json`](docs/schema/profile-spec-v1.json) — published profile schema (machine-generated)
- [`docs/runtime-integration-guide.md`](docs/runtime-integration-guide.md) — building a new runtime collector
- [`CHANGELOG.md`](CHANGELOG.md) — version history
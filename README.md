# Argus

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.0.16-green.svg)](CHANGELOG.md)

Local-first, agent-agnostic observability for AI agent runs: a standalone
ingest/query/SSE backend plus a datasource-driven dashboard. Argus replays
**how agents did their work** — runs, stages, workers, artifacts — through a
single canonical trace model, without binding to one agent runtime or one
development methodology.

Current release: **v0.0.16** — see [CHANGELOG.md](CHANGELOG.md).
Product plan and version history: [`docs/ROADMAP.md`](docs/ROADMAP.md), the
canonical source for scope and sequencing.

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
| `skills/` | Client-facing skills (`skills/argus-profile-forge/`: forge + import an Argus profile) |
| `contracts/` | OpenAPI contract, storage policy, integration contract, examples |
| `tests/` | Backend contract/unit suite (pytest) |
| `docker/` | Single-service Dockerfile + compose (loopback-only by default) |
| `docs/` | ROADMAP (canonical), architecture, ADRs, published profile schema |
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
# backend — serves /api and the built dashboard (web/dist) when present
pip install -e .[dev]
uvicorn argus.backend.app:build_app --factory --port 8230
# store location: $ARGUS_DB (default ~/.argus/argus.db)

# dashboard dev server (proxies /api to :8230)
cd web && npm ci && npm run dev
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

### Hermes

```sh
# 1) install the hermes collector into your Hermes plugins directory
cp -r collector/hermes ~/.hermes/plugins/argus-collector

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
```

**Config precedence**: config file > environment variables (`ARGUS_COLLECTOR_BASE_URL`, `ARGUS_COLLECTOR_PROFILE`) > defaults. The config file at `~/.hermes/plugins/argus-collector/config.toml` is persistent; environment variables are ephemeral (lost on terminal close or Hermes restart). Use the config file for production setups.

Sanity-check the install:

```sh
hermes plugins list | grep argus    # must show `enabled`, NOT `not enabled`
hermes plugins validate ~/.hermes/plugins/argus-collector
hermes plugins doctor   ~/.hermes/plugins/argus-collector   # expects 8 hooks registered
```

## Client skill: forge + import a profile

> [!NOTE]
> The **profile** here is an Argus *workflow* profile — a TOML file you forge and
> import. It is unrelated to the collector's `profile` config key (or the
> `ARGUS_COLLECTOR_PROFILE` env var), which just names a Hermes profile
> (see [Installing a runtime
> collector](#installing-a-runtime-collector)).

`skills/argus-profile-forge/` is the client-side skill. A client agent uses
it to forge a software task's workflow into an Argus **profile** (TOML) and
import it on the observer side. Install the skill into your agent's skill
directory, then import a filled profile:

```sh
# fill profile-template.toml (the skill answers the four required questions),
# then import it through the validating CLI:
.venv/bin/python -m argus.backend.profile_files <profile.toml>
# Windows interpreter: .venv\Scripts\python.exe -m argus.backend.profile_files <profile.toml>
# or, after `pip install -e .` (the argus command now exists):  argus import-profile <profile.toml>
```

The profile lands at `$ARGUS_DATA/profiles/<id>.toml` (stored byte-for-byte);
the existing `validate()` gate rejects out-of-domain values at load time.
Full details: [`skills/argus-profile-forge/IMPORT.md`](skills/argus-profile-forge/IMPORT.md)
and [`SKILL.md`](skills/argus-profile-forge/SKILL.md).

## Testing

```sh
python -m pytest         # backend suite (contract + unit)
cd web && npm test       # dashboard unit suite (vitest)
cd web && npm run build  # tsc --noEmit + production build
```

## Documentation

- [`docs/ROADMAP.md`](docs/ROADMAP.md) — canonical product roadmap
- [`docs/architecture.md`](docs/architecture.md) — component map and data flow
- [`docs/adr/`](docs/adr/) — architecture decision records
- [`docs/schema/profile-spec-v1.json`](docs/schema/profile-spec-v1.json) — published profile schema (machine-generated)
- [`CHANGELOG.md`](CHANGELOG.md) — version history
# Argus

Local-first, agent-agnostic observability for AI agent runs: a standalone
ingest/query/SSE backend plus a datasource-driven dashboard. Argus replays
**how agents did their work** — runs, stages, workers, artifacts — through a
single canonical trace model, without binding to one agent runtime or one
development methodology.

Current release line: **v0.0.10.x** — see [CHANGELOG.md](CHANGELOG.md).
Product plan and version history: [`docs/ROADMAP.md`](docs/ROADMAP.md),
the canonical source for scope and sequencing.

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
- **Deterministic methodology semantics** — adapters apply rule-registered
  interpretations (e.g. Superpowers SDD stages); no inference beyond
  recorded evidence.
- **Local-first, read-only stance** — the dashboard never writes to agent
  runtimes; Argus keeps its own SQLite store.
- **Hermes compatibility entry** — the tree doubles as a Hermes plugin
  (Collector System: live push plugin + state.db reconciler arm).

## Repository layout

| Path | What it is |
|---|---|
| `argus/` | Python package: canonical model, runtimes, adapters, backend (FastAPI + SQLite), demo |
| `web/` | Dashboard: React 19 + TypeScript + Vite + Tailwind |
| `collector/` | Hermes collector plugin (live push + reconciliation) |
| `contracts/` | OpenAPI contract, storage policy, integration contract, examples |
| `tests/` | Backend contract/unit suite (pytest) |
| `docker/` | Single-service Dockerfile + compose (loopback-only by default) |
| `docs/` | ROADMAP (canonical), architecture, ADRs, SDD plans + ledgers, evidence |
| `fixtures/` | Synthetic + real-format corpora used by tests and demos |

## Prerequisites

- Python ≥ 3.13
- Node.js ≥ 20 (dashboard only)
- SQLite (Python stdlib — no external database)

## Installation

```sh
# backend (from the repo root)
pip install -e .[dev]

# dashboard
cd web && npm ci
```

## Usage

```sh
# 1) Seed a synthetic demo corpus through the same front door the
#    collector uses (one implementation, no bypass):
python -m argus.demo seed

# 2) Start the backend — serves /api, and the built dashboard
#    (web/dist) when present:
uvicorn argus.backend.app:build_app --factory --port 8230
# store location: $ARGUS_DB (default ~/.argus/argus.db)

# 3) Dashboard dev server (proxies /api to :8230):
cd web && npm run dev
```

`python -m argus.demo verify` seeds a throwaway store and prints the stats
table — a quick end-to-end smoke check.

Single-service deployment (backend + built dashboard + SQLite volume):

```sh
docker compose -f docker/compose.yml up --build
# publishes 127.0.0.1:8230 — loopback only on purpose; the API is
# unauthenticated, so change the binding deliberately for LAN use.
```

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
- [`docs/superpowers/plans/`](docs/superpowers/plans/) — SDD plans and execution ledgers
- [`CHANGELOG.md`](CHANGELOG.md) — version history

## Hermes plugin entry

Copy (or symlink) this directory into `~/.hermes/plugins/` to run Argus as a
Hermes plugin. The standalone backend above remains the primary deployment
path; the plugin is the compatibility entry for Hermes homes.

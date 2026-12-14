# Argus Architecture Document

> Status markers: **Implemented** ✅ / **In Progress** 🔄 (=v0.0.3.2 in progress) / **Planned** ⏳
> This document is in sync with the code as of 2026-12-01 (during v0.0.3.2). Diagram: `docs/architecture.html` (SVG source in the same directory).

## 0. Three-Layer Responsibility Split (read this first)

```
Agent activity ──(the two members of the Collector System)──> Argus Backend ──(read path)──> Dashboard
              ├─ Integration / Adapters: interface with the agent framework, capture activity
              ├─ Event Protocol: unified event format and identification (cross-layer contract, not a component)
              └─ Delivery / Ingestion: HTTP POST /ingest or CLI sends it in
The Dashboard's Datasource = "which Argus Instance the panels read from" — completely unrelated to the Collector.
```

- **There is only ONE Event Protocol**: Integration output, `POST /ingest` validation, CLI import conversion — three contact points share the same contract in `contracts/` (the 9-kind, field-level details finalized in v0.0.2).
- **The Collector System is not a new layer**: it is the umbrella name for two already-implemented components: the existing Integration (agent-side capture/transform/send) + Ingestion (server-side receive/validate/store). This repo will not, and should not, add a third component named "Collector". (Terminology settled 2026-12-01, replacing the ROADMAP's old line "Integration ≠ Collector" — the old line's point still stands: the two have different responsibilities; their collective name is now Collector System.)
- **HTTP `/ingest` is the receiving endpoint provided by the Argus Server** (contract: `contracts/argus.openapi.yaml` → `POST /ingest`). The agent side does not hold the endpoint; two doors (HTTP real-time / CLI batch) enter the same validation-and-storage model (settled).
- **Datasource**: the Dashboard-side registry (localStorage registry + ping), deciding "which Argus Instance to read" and the real-time connection target. Multi-Datasource / multi-Instance aggregated browsing = **Planned (v0.0.5)**; what is Implemented today is "single-datasource registration + switching and ping" (v0.0.3).

## 1. Agent Side — Integration / Adapters

| Component | Status | Implementation location |
|---|---|---|
| Hermes Integration (reads session log, converts to Event Protocol, pushes) | ✅ Implemented | `argus/runtimes/hermes.py` (reader body) + `argus/plugin_api` (push side); `argus/sources.py` = compatibility facade, not an architecture layer |
| Claude Code / Codex Integration | ⏳ v0.0.4 | Plug-in-style extension architecture (see below) |
| Adapter extension architecture (one normalizer per runtime, zero core changes) | ✅ Interface frozen in the contract | `argus/interfaces.py` `CanonicalEventNormalizer` (module-level functions, not classes — that's the contract) |
| Collector Event Protocol (cross-layer format contract) | ✅ Implemented (settled in v0.0.2) | `contracts/event-protocol` (semantics) + `contracts/argus.openapi.yaml` `POST /ingest` fields |

## 2. Processing Pipeline

One-sentence principle: **Activity = what happened; Workflow = how activities compose a flow; Methodology = which development methodology the flow matches. Insufficient evidence must not over-infer.**

| # | Stage | Responsibility | Status | Location |
|---|---|---|---|---|
| ① | Ingest validation (Event Protocol) | schema validation, dedup idempotency, id strategy | ✅ | `argus/backend/ingest.py` |
| ② | Runtime Normalization | native events → unified format | ✅ Hermes done; 🔄 the translator is v0.0.4's home turf | `argus/backend/normalizers/` |
| ③ | Canonical event stream | pure facts, replayable | ✅ | `storage.canonical` |
| ④ | Activity Classification | identify a **single activity** (read/write/test/commit) | ✅ vocabulary table in the contract | normalizers + `contracts/activity-taxonomy.md` |
| ⑤ | Workflow Detection | identify **a workflow composed of multiple activities** (is it a development activity?) | ✅ | `interpretation.py` scan |
| ⑥ | Workflow Resolution | the honest exit when reliable recognition fails (miss → `unrecognized`, only fingerprints/declarations count) | ✅ ADR-0002 | `interpretation.py` |
| ⑦ | Methodology Interpretation (component name: **Methodology Adapter**, settled 12/01 and unified with the code) | activity ↔ methodology stage/transition/compliance evidence | ✅ superpowers; ⏳ others v0.0.5 | `adapters/superpowers.py` + ADR-0003 |

## 3. Storage and Query Layer

- **Storage**: single-file SQLite (WAL + global read-write lock — v0.0.3.2 T1 hardening) ✅ kept, not a change in this round's scope. Three stores: Raw (append-only), Canonical (facts), Interpretation (interpretations, supersedes chain) — ADR-0001.
- **Query / Projection layer**: **already exists** = `argus/backend/query.py` (module-level functions: run_exists/instance_info/_facts/cursor encode-decode..., all routes go through it, never touching SQL directly). Current state is sufficient; if a future "multi-use-case shared write transaction" appears, then extract a class-based Application Service — **this item is only a suggestion, not work for this generation**.

## 4. Read Plane (Dashboard Perspective)

```
Browser(Dashboard) ── REST/SSE ──> Argus Instance (backend)
      │                                ^
      └─ Datasource Registry ── "which instance to read" ─┘ (ping/capabilities validate the contract version)
```
Implemented: endpoint registration, ping, capability matching, single-instance browsing + switching. Planned (v0.0.5): cross-instance aggregated view (Multi-Datasource). This version does not assume it is implemented.

## 5. Mapping to ROADMAP Versions

v0.0.3.2 🔄 (UI/concurrency/masking, scope per Roy's directive) → v0.0.4 ⏳ shared Event Protocol validation for new Runtimes + Integration Adapter extension architecture landing (Claude Code/Codex) → v0.0.5 ⏳ Methodology Adapter strengthening + Multi-Datasource/Multi-Instance planning → v0.0.6+ ⏳ existing commitments such as Artifact Tracking unchanged.

## 6. Doc-vs-Reality Mismatch List (found in this round's inventory)

1. The old term "Integration ≠ Ingestion Collector" is easily misread as a third component named Collector existing — rewritten as "Collector System = the umbrella name for the two" (this file §0).
2. The `argus/sources.py` filename suggests a "source abstraction layer," but it is actually the compatibility facade after the v0.0.2 move (noted in the file header; README does not mention it).
3. The ROADMAP v0.0.4 section was originally named "Runtime Integrations"; the new term is "Adapter extension architecture" — synonymous, aligned in §5, commitment content unchanged.
4. The term Methodology Adapter: on 12/01 it was briefly named Interpreter; Roy ruled the same day to **unify back to Adapter** (consistent with the code's `MethodologyAdapter` protocol name) — this round is the final naming, no residual inconsistency.
5. The Dashboard's "Datasources" page name is easily understood in the UI as "agent datasources," but the semantics are actually "list of Argus instances" — the v0.0.5 planning document will clearly annotate this; this version's UI copy already includes one isolation-explanation line.

## 7. End-Game Deployment Topology (12/02 OWNER decision; Implemented/Planned as-is)
```
[inside each Agent Framework]  Collector Plugin (push, with offline buffer)   ⏳ Hermes version = v0.0.5; other runtimes await seam activation
        │ POST /ingest (the same Event Protocol — what is Implemented today is CLI pull-style import; push is a gap)
[container A] Argus Backend: Ingestion (stays in backend, single-writer model — not pulled out) + pipeline + storage + API/SSE   ✅ (compose current state: A+B served in one body)
[container B] Dashboard static container (nginx reverse-proxies /api or reuses the existing Datasource endpoint config)              ⏳ deployment layer, no contract conflict
```
- **Ruling record**: splitting Ingestion out of the backend = breaking the two halves of SQLite's single-writer and idempotency contract — **not done**; what gets split is the agent-side Collector (plugin-ized) and the panel (container-ized); both have zero conflict with the existing settled decisions (Integration lives on the agent side, Datasource = points at the Backend).

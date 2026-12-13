# ADR-0000 — Codifying Existing Architecture Decisions (Index)

Status: Accepted (ratified; see below for each item's original approval source)
Date: 2026-11-30 (created during architecture calibration)

## Context

Before v0.0.2, architecture decisions were scattered across kickoff notes, the ROADMAP
"Settled" section, and SDD ledgers, with no single-point retrieval. Section 6 of the
calibration report (artifacts area outside docs/evidence/, 2026-11-30) recommended
adding an ADR system; this file is a ratification index.

## Decision (Ratification List)

1. **Do not adopt the OTel resource/scope three-layer wrapping** — the single-tree model
   encodes directly with tree-reference fields; still draw on the append-only stream and
   the raw/canonical two-stage pipeline.
   Source: `docs/superpowers/specs/2026-11-30-argus-v002-kickoff.md` §1.
2. **API contract format = OpenAPI single file**, event schema embedded in
   `components/schemas` (Roy ruled; external $ref forbidden).
   Source: kickoff §2, `contracts/argus.openapi.yaml` header comment.
3. **Flat CanonicalEvent** (not three-layer wrapping); the three iron laws (closed status,
   absence creates no values, raw_ref required) are enforced by `argus/events.py::from_dict`.
   Source: kickoff §event format, ROADMAP "Settled (11/30 addendum)".
4. **Six-stage pipeline responsibility split** (Integrations/Ingestion/Processing/Core/
   Datasource/Dashboard) and Raw/Canonical separation.
   Source: ROADMAP v3 "Product Composition and Responsibility Division".

## Consequences

All future new decisions must open a new ADR; this file will not be expanded further;
modifying an existing decision uses a superseding ADR.

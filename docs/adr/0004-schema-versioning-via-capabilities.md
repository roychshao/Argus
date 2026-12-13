# ADR-0004 — Contract Versioning via Capabilities Negotiation, No `schema_version` Field

Status: Accepted (v0.0.2.1 knife 1 implemented — capabilities negotiation landed in
openapi, 2026-11-30)
Date: 2026-11-30

## Context

`CanonicalEvent` has no version field (the known-fields set:
`argus/events.py:195-196`); version information lives only in openapi
`info.version`. The loading side `from_dict(strict=False)` **silently drops unknown
fields** (`events.py:198-201`) — when old and new exchange data, information
evaporates without trace, failing the traceability requirement (calibration
directive §3.5).

## Decision

1. **No `schema_version` field is added**: the v0.0.2 contract is already
   Roy-approved (11/30); adding a required field to CanonicalEvent is an
   unnecessary rewrite.
2. The `capabilities` of `GET /api/v1/instance` gains a `contract_version` field
   (a refinement reusing the existing `api_version` concept); integrators and
   importers MUST read instance first and decide behavior by the declared version
   before delivering (the same liveness-check discipline as v0.0.2's
   `live_stream: const false`, openapi L590 precedent).
3. The `strict=False` path MUST report the dropped field names (return value or
   warnings list; interface details belong to the v0.0.2.1 knife) — degradation
   must be honest, never without trace.
4. When a breaking change to the event model is ever needed, handle it with a new
   ADR + a new versioned contract file (coexisting in `contracts/`), never
   rewriting the approved contract in place.

## Alternatives

- Carrying `schema_version` on every event — the most intuitive, but it rewrites
  the approved v0.0.2 schema and adds per-row bulk; negotiation covers a whole
  batch with one query. Vetoed (rewrite cost > benefit).
- Never versioning, blocking with strict mode — this pushes compatibility problems
  into a rain of 400 errors. Vetoed.

## Consequences

- Adding fields to the InstanceInfo schema is "add-only, never modify", backward
  compatible.
- The v0.0.3 import pipeline must ping instance before delivering (one extra
  call).

# ADR-0001 — Separation of the Interpretation Layer from the Fact Stream

Status: Accepted (Roy ruling 2026-11-30: Option A)
Date: 2026-11-30

## Context

The calibration report judged that "the fact layer vs the interpretation layer are not
separated", with three evidence points:

- superpowers phase names are embedded in the core model: `argus/trace.py:51`
  (`Stage.kind` Literal), `contracts/argus.openapi.yaml`
  `StageMarkerPayload.stage_kind` enum — violating "must not treat a specific
  methodology's Stage names as a general taxonomy".
- The current `StageMarkerPayload` description defines interpretation products as
  fact-stream events "injected by a methodology adapter" — contradicting
  `contracts/storage-policy.md` §3 "canonical = a derivative of raw, replay
  re-derives": replay would inject repeatedly and conflicts with append-only.
- `argus/interfaces.py::MethodologyAdapter.classify` — one function does
  detection + resolution + interpretation at once, and writes back
  `run.methodology` (`argus/adapters/superpowers.py:101-113`).

Task requirement (calibration directive §3.5): when a run is first judged
unrecognized and decisive evidence is obtained later, the system must preserve the
recognition history rather than overwrite it without trace.

## Decision

Add an **Interpretation Store** (a storage layer separate from the Canonical
Store), carrying versioned **interpretation records**:

| Field | Semantics |
|---|---|
| `run_id` | the run being interpreted |
| `methodology` | adapter id or `null` (→ projected as `unrecognized`) |
| `evidence[]` | `{type, ref, value}` — type ∈ `fingerprint | declared` (ADR-0002); ref points back to the canonical event or the declaration source |
| `supersedes` | previous-version interpretation record id — the recognition-history chain |
| `produced_by` | the component that produced this record (normalizer / adapter / user-declaration) |

Rules:

1. The CanonicalEvent fact stream has **zero interpretation content**; event fields
   and enums add no methodology-specific proper nouns.
2. Interpretation records are derivatives: recomputable from canonical (fetching
   full text via `raw_ref` when needed), sharing the Canonical Store's
   storage-policy §4 "recoverable, rebuildable" positioning.
3. A re-judgment = append a new record + a `supersedes` chain, **never overwrite in
   place**; replaying the whole event stream reproduces every judgment and its basis.
4. The Adapter's responsibility narrows to a pure function "canonical events →
   interpretation records"; it does not write the fact stream. The Methodology
   Adapter Interface signature revision belongs inside the v0.0.2.1 knife.

## Alternatives

- **B: mix judgments into the single append-only stream as events** (adding
  resolution/stage_marker event kinds) — saves one storage layer, but on replay the
  interpretation events are written repeatedly, facts and opinions share one stream,
  violating storage-policy §3's derived positioning. Roy vetoed.
- **Pure read-time recomputation, no persistence** (the current v0.0.1 shape) — no
  recognition history can be stored; directly fails the §3.5 requirement. Vetoed.

## Consequences

- The v0.0.3 Backend storage design gains one more store: the Interpretation Store
  (schema defined in v0.0.2.1).
- `stage_marker`'s fact-stream carrier role exits (detailed compatibility handling
  in ADR-0003).
- The Dashboard's "methodology badge + judgment basis" view reads interpretation
  records instead, expandable via evidence[] to the original events — the acceptance
  question "How was it identified?" now has data to answer with.

# ADR-0003 — Open Up the `methodology` Field, Retire `stage_marker`'s Fact-Stream Role, Position the Activity Taxonomy

Status: Accepted (v0.0.2.1 knife 1 implemented — openapi revision and two new
contracts/ files landed, 2026-11-30)
Date: 2026-11-30

## Context

- The openapi query surface locks `methodology` into the closed enum
  `[superpowers, unrecognized]` (`contracts/argus.openapi.yaml` L610, L652);
  `trace.py:66` likewise — making v0.0.5's own acceptance criterion "adding a
  methodology does not change Core" impossible.
- The core Stage vocabulary `plan_task/review/gate` (`trace.py:51`, openapi
  `StageMarkerPayload.stage_kind` L380, `RunDetail.stages[].kind` L664) is
  superpowers-specific terminology, and nobody in the whole repo assigns `gate`
  (the reader is always `kind="other"`, `argus/runtimes/hermes.py:375,482`).
- The Activity Taxonomy (standardized software-development activities) has zero
  carriage in the v0.0.2 contract: `tool_call`/`tool_result` carry only
  `name/args_excerpt/ok`.

## Decision

1. The `methodology` projected field becomes an **open string**: value domain =
   registered adapter ids ∪ `unrecognized`; the semantics of the two existing
   values are unchanged (backward compatible — only relaxed, never tightened).
2. The `stage_marker` **kind stays in the EventKind enum** (the append-only
   contract does not touch the field list; zero breakage to v0.0.2
   examples/tests), but its **fact-stream use retires**: this kind may only be used
   for phase boundaries explicitly emitted by a source/runtime; methodology-
   injected phase boundaries are carried by interpretation records instead
   (ADR-0001). The description is rewritten accordingly.
3. The core model adds no more methodology-specific phase names; the superpowers-
   vocabulary migration of `trace.py Stage.kind` is an implementation retrofit,
   scheduled for v0.0.3 (this ADR only sets the direction; the migration must carry
   compatibility notes).
4. **The Activity Taxonomy goes in a new contracts file**
   (`contracts/activity-taxonomy.md`, a v0.0.2.1 output): the storage location for
   the standard activity vocabulary + the tool_call→activity mapping; the mapping
   rules are per-adapter data and do not enter the core schema.
5. The Adapter registry adds a **presentation profile** declaration field: phase
   vocabulary, labels, view hints; `unrecognized` fixedly goes through the general
   Run/Event view. This ADR only defines the field's existence; the UI
   implementation fork is scheduled for v0.0.3/v0.0.5.

## Alternatives

- Changing the schema enum for every new methodology — violates
  Extensible/Methodology-Agnostic; vetoed.
- Deleting the `stage_marker` kind outright — breaks the append-only promise of the
  approved v0.0.2 contract (do not remove existing fields/values, calibration
  directive §6); vetoed.

## Consequences

- v0.0.2.1 must update the `tests/test_contracts.py` lint (methodology open values,
  stage_marker description); the rest of the 142-test baseline is untouched.
- The Dashboard can render from the profile field without reading runtime
  information beyond core.

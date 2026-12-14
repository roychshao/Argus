# Explicit Run Lifecycle + Worker Inner Profiles (v0.0.12)

**Date**: 2026-12-13 · **Branch**: `feat/run-profile-binding` · **Status**: implemented + approved (v0.0.12, merged 2026-12-13)
**Extends**: `2026-12-13-run-profile-binding-design.md` (v0.0.12 core — approved 12/13)

## One-liner

Runs stop being auto-derived from Hermes sessions. The main session's
`argus import-profile` **declares a new run** (bound to that profile); a subagent's
import **binds that worker to an inner profile** (never mints a run). The workflow DAG
gains a quiet bridge chip on phases a subagent executed, and clicking the node expands
the worker's inner workflow right there — no cross-referencing STAGES.

## Roy's rulings (2026-12-13, thread "Argus Development")

1. Fold into the still-untagged **v0.0.12** (branch not merged yet).
2. Retire auto session=run — "shouldn't things recorded under one run no longer need to span the whole session automatically?" → yes: a run exists only when explicitly declared.
3. "A child agent following the parent's run is correct" — workers ride the run they were spawned in.
4. Subagent inner profile: "sometimes this may be what the client wants, and sometimes not" → handled by **context**: a subagent's import binds the worker, never mints a run; the client expresses want/don't-want by whether the worker imports at all. No new flag, no CLI.
5. Diagram bridge — "adding a bridge on the diagram sounds nice" + "we can use expansion to view the subagent's workflow diagram, right" + "this is more intuitive than stage, because the user would otherwise have to find which stage this node belongs to" → chip on the node + expansion **at the node**; the DAG stays macro.

## Current state (what changes)

- Collector: `run_id = ROOT session id` (`derive_run_id` walks the parent-FK); `on_session_start` → `run_started`; every event rides the session-derived run.
- v0.0.12 core (landed): `profile_bound` event kind, `run_profile_bind` (first-wins), full-mask run list (bound runs only), per-run run_detail.
- The problem this solves: one session = one run = at most one binding → a second task inside the same session cannot be represented, and a worker's own workflow is invisible as a workflow.

## Design

### 1. Run declaration (main session)

- The mapper tracks a per-session **current run** (same in-memory lifetime as `_seq`).
- A `pre_tool_call` whose args match an `argus import-profile <file>` grammar **in a root (main) session**: mint a new run_id (UUIDv7 — `collector/u7.py` already standalone), emit `run_started` + `profile_bound(profile_id)` under the new run, set it as the session's current run.
- Every subsequent main-session event rides the current run (run_id + per-run seq).
- **Events before the first import: not recorded** (no declared run = no run; never fabricate). Behavior change vs today: they used to land in the hidden session run; now they are dropped at the door.
- `on_session_start` no longer emits `run_started` (nothing auto-starts). `derive_run_id` retires.
- `on_session_end`: emit `run_status` for the current run (honest mapping — never default done); no current run → emit nothing.
- Re-import by the main session (same or different profile) = **another new run** — each import is one task. The SKILL.md "reuse = re-import" law already forces the call; it now also means a new run.

### 2. Worker inner binding (subagent session)

- A matching import **in a subagent session** (session has a parent in `_parents`): emit `profile_bound` carrying the worker identity — the event envelope's existing `worker` field (= child session id, same as `worker_spawned`) — payload stays `{profile_id}`. **Never mints a run.**
- Ingest rule: `profile_bound` **with** a worker field → worker binding; **without** → run binding (the demo corpus path, unchanged).
- Subagent events (tool calls, messages) ride the run the worker was **spawned in** — spawn-time pin: at `subagent_start`, resolve the parent's current run and record child→run. A later main-session re-import does not drag an active worker into the new run.
- Sub-subagents: same rule, recursive (the lineage walk already covers depth).
- A worker's second import (same worker): first-wins — the event is recorded (immutable fact), the binding keeps the first. A worker never mints a run, ever.
- Import in a subagent session whose parent has **no current run** (or unresolvable pin): dropped — never fabricate.

### 3. Data faces

- New table `worker_profile_bind (worker_id TEXT PRIMARY KEY, profile_id TEXT NOT NULL)` — first-wins `INSERT OR IGNORE`; the no-UPDATE/no-DELETE red-line pin holds.
- Store faces: `record_worker_binding(worker_id, profile_id)`, `inner_profile_for(worker_id)`. `run_profile_bind` and its faces unchanged.
- Phase↔worker mapping (which workers' events project onto which declared phase): **query-time pure derivation** (the `steps.py` pattern — nothing stored, no revision chain).

### 4. Read plane

- `run_detail`: each worker entry gains `profile_id` (inner profile when bound) + the inner workflow plan — the existing profile projector renders the worker's events against the inner profile's phases (reuse, no second engine).
- RunSummary / run list / full-mask: unchanged (workers do not affect masking).
- `contracts/argus.openapi.yaml`: optional `profile_id` on the worker projection — additive; `contract_version` stays (the v0.0.4 additive precedent).
- The golden digest **moves** (read-plane wire output changes) → honest re-pin with the drift line recorded in the commit message + an evidence note. Roy's approval of this doc is the authorization (same law as the v0.0.12 full-mask re-pin).

### 5. UI — DAG bridge + expansion

- **Bridge chip**: a phase node executed by ≥1 subagent gets a small neutral "w" badge ("w×N" when several) in the node corner — quiet metadata, no loud border (the just-landed visual law holds: status rides dots+words; the chip is not a status).
- **Expansion**: clicking a chip-bearing node opens a panel (inline section under the DAG) showing: (1) who executed this phase — main agent / the worker list with statuses; (2) for each worker **with** an inner profile: its workflow diagram, compact, same projector rendering; (3) workers **without** an inner profile: a plain summary (status + event count) — no fake diagram, ever.
- Nodes with no subagent involvement: no chip, no expansion — the macro flow stays clean.
- STAGES section: unchanged (raw list). The expansion answers "which stage is this node / who did it" at the point of the question.

### 6. SKILL.md contract (client skill)

- Main agent: "at each task start, `argus import-profile <file>` = declaring a new run" — the import is the run's door. Reuse = re-import = new run.
- Workers: import an inner profile **only** when the client wants that worker's workflow recorded and visualized; a worker never mints a run.
- Edit is additive — the c1–c4 pin law (never delete a pinned string) holds.

## Edge rulings

| Case | Ruling |
|---|---|
| Main imports before any event | mint the run; prior events dropped (no run existed) |
| Main re-imports, same profile | new run (each import = one task) |
| Subagent imports, parent has a current run | bind the worker (first-wins); event recorded |
| Subagent imports, parent has no current run | dropped — never fabricate |
| Worker spawned while parent has no current run | spawn-time pin = none → worker's events dropped |
| Main imports a new run while a worker is active | worker keeps its spawn-time pin; the new run collects the main session's (and future spawns') events |
| Sub-subagent | same rules, recursive |
| Session ends with a current run open | `run_status` honest close (never default done) |
| Demo corpus | unchanged — direct ingest, run binding, no worker field |

## What we do NOT do (deferred)

- **Top-level nested runs** (a subagent's work as its own row in the run list) — the Run→Worker hierarchy carries it; revisit on real demand.
- **`argus run-start` without a profile** — meaningless under full-mask (an unbound run is invisible anyway); binding **is** the declaration.
- **Worker lanes / subagent topology inside the macro DAG** — the DAG stays macro; bridge + expansion is the only subagent surface in it.

## Verification plan

- Mapper tests: main-session import mints + pins; subagent import carries the worker envelope field; spawn-time pin; drop rules; honest session-end close; `derive_run_id` retired.
- Storage tests: `worker_profile_bind` first-wins; the no-UPDATE/no-DELETE pin holds.
- Ingest tests: `profile_bound` with worker → worker binding; without → run binding (demo path intact).
- Read-plane tests: run_detail workers carry `profile_id` + inner plan; phase↔worker derivation is pure (no storage).
- UI tests: chip presence rule (≥1 subagent); expansion content (inner diagram vs plain summary); no expansion without a worker.
- Honest golden re-pin (drift line in commit + evidence note); full suite green on committed-state; no Simplified Chinese in new text; `contract_version` unchanged.
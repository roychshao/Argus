# Design — Client-Emitted Progress Markers (B + X), two-skill split

**Date:** 2026-12-15
**Branch:** `feat/check-evidence-progress` (continues the check-evidence work)
**Status:** DRAFT — awaiting Roy approval

## Intent & why

The workflow DAG's progress bar should advance as a run actually progresses.
Today the only path to a lit node is the collector passively matching a
tool-call's args against a check's `match` tokens (Task 3). Roy observed this
is unreliable for phases like *implement* (many files change, files may already
exist — token matching collides with prose or misses real progress).

Roy's ruling (2026-12-15, message 1582382642144477205): the client agent does
**two things** — ① write the profile, ② **emit a marker**. This is an explicit,
narrow exception to the root law ("client agent only writes the profile"). The
client emits a *convention action* at each phase boundary; the collector turns
it into a `stage_marker`.

Roy's follow-up rulings:
- **M1 = B mechanism** (1582384973737107622 context): client runs a convention
  command `argus mark-phase <check-id>`; the **collector** handles it.
- **X** (1582384973737107622): `mark-phase`'s argument is the **check id**, so
  the emitted marker is byte-identical in shape to Task 3's check marker —
  the `done_when` evaluator needs **zero changes**.
- **Two skills** (1582381614678151200): profile-forging and progress-marking
  are different-frequency actions → two separate skills, like
  superpowers:brainstorming / :plan.

## Goals

- G1. A client agent, following the skill, advances the progress bar by emitting
  `argus mark-phase <check-id>` at phase boundaries; nodes light up.
- G2. The `verify` node (done_when = checks only) lights when its checks are
  marked — fixing the "verify never completes" symptom.
- G3. The skill splits into two single-responsibility skills.
- G4. Root law stays intact except the one Roy-ruled exception (client emits a
  convention marker; it does NOT emit arbitrary execution events).

## Non-goals

- No new wire kind (reuse `stage_marker{gate}`), no openapi change.
- No `done_when` evaluator / grammar change (X keeps check-id shape).
- No real `argus mark-phase` binary required — the collector matches the
  command *string*; the command may be a no-op or not exist.
- No change to the passive `match` matching (Task 3 stays; mark-phase is an
  additional, independent trigger).

## Constraints

- Iron law (amended by Roy): client writes profile + emits convention marker.
  Client must NOT emit other execution events.
- Node-agnostic: no hardcoded phase names.
- Collector STANDALONE: no `import argus`.
- Frozen wire: `stage_marker` kind reused, `stage_kind:"gate"`,
  `stage_name:<check id>`.

## Approach (chosen: X)

**The convention action.** At a phase boundary the client runs, via its
`terminal` tool:

```
argus mark-phase <check-id>
```

`<check-id>` is a check id the profile's `done_when` already references
(`check:<check-id>`). The command's success/failure is irrelevant — what matters
is the tool-call's command string.

**Collector side (the only code change).** In `mapper._post_tool_call`, add one
recognition branch alongside the existing Task-3 match loop:

- Detect a `terminal` (or generic) tool-call whose **args** contain the
  convention token `mark-phase` followed by a check id, AND `status == "ok"`.
- Emit `stage_marker{stage_kind:"gate", stage_name:<check-id>}` — the exact
  same event Task 3 emits. Because the shape is identical, the backend's
  `done_when` evaluator and the DAG projector need no change.
- Guard: only when the run is bound (`run_id is not None`); a marker for an
  undeclared run drops via `_event` (same as Task 3).

**Why the command string, not a real binary.** The collector observes
`post_tool_call` with the hook args (the full command string). Requiring a real
`argus mark-phase` executable would add a CLI + a process-boundary problem
(collector runs in the gateway process, the command runs in the client
process) for zero benefit. Matching the string is strictly simpler and is what
Roy's "collector 處理" implies.

**Skill split (two skills).**

1. `argus-profile-forge` (existing, keep): *how to write a Profile* — the
   four must-answer things, value domains, run/worker declaration law,
   importing. Frequency: once per run.
2. `argus-progress-mark` (new): *how to advance the progress bar* — at each
   phase boundary, emit `argus mark-phase <check-id>` for the check(s) that
   node's `done_when` rests on. Includes the positive/negative examples of a
   good check-id choice, and the rule "a node whose done_when leans on a check
   you never mark stays dark." Frequency: once per phase.

The existing "A check only fires with its anchor" section migrates into skill 2
(it is about marking/anchoring, the new skill's job). Skill 1 keeps a one-line
pointer to skill 2.

## The parts of the how Roy decided

- B over A: client emits a marker (root-law exception, Roy-ruled).
- M1 mechanism: convention command + collector handles it (not client→backend
  HTTP, not a new CLI binary).
- X over Y: mark-phase carries the check id → done_when unchanged.
- Two skills, split by frequency.

## What's left to the builder (me)

- Exact regex/token contract for recognizing `mark-phase <check-id>` in the
  hook args (must not collide with ordinary prose; word-boundary, like Task 3).
- Whether to validate `<check-id>` against the bound profile's checks at the
  collector (reject unknown ids) or let the backend ignore unknown markers.
  Leaning: validate against `_run_checks` when available, else emit anyway
  (backend drops unknowns) — keep collector dumb, avoid new failure modes.
- Test plan: unit tests for the new recognition branch (hit / miss / wrong
  status / unbound run), reusing Task 3's test scaffolding.
- The two skill files' final text.

## Rollout (after approval + implementation)

Per Roy (1582366886484639755): clear the Argus runs DB, update the sandbox
hermes's argus (collector plugin) + skills, then **stop and wait** for Roy to
say "start observation" before sending the prompt to the sandbox hermes.

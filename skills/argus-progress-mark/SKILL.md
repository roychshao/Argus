---
name: argus-progress-mark
description: Auto-triggers at each phase boundary of an Argus-bound run — advance the progress bar by emitting the mark-phase convention command for each check the finished node's done_when rests on.
---

# argus-progress-mark — Advancing the Progress Bar (client-agent side)

A Profile lights up one node at a time: a phase node turns from dark to done
only when the checks its `done_when` rests on are satisfied. Writing that Profile
is `argus-profile-forge`'s job — **once per run**. This skill is the other half,
a different-frequency action: **once per phase**, at each phase boundary, advance
the bar by emitting the mark-phase convention command.

## When this runs

At each **phase boundary** of a run whose Profile is imported — the moment the
phase you just finished is actually complete:

1. Read that node's `done_when`.
2. For **each** check it rests on, emit one `argus mark-phase <check-id>`
   tool call.
3. Move on — there is no approval step.

Node-agnostic: mark whatever checks the finished node rests on; never hardcode
phase names.

## The convention command

```text
argus mark-phase <check-id>
```

- Run it through your `terminal` tool at the boundary. The collector turns a
  tool call whose command string contains `mark-phase` followed by a check id —
  and that ended `ok` — into a stage marker, the exact event a satisfied check
  needs.
- The `argus` binary **need not exist**: the collector matches the command
  *string*. A no-op is fine; what the collector reads is the call, not the
  exit status.
- One command marks exactly one check. A boundary resting on several checks
  needs one command per check.
- This convention command is the client's only other sanctioned emission beyond
  writing and importing the Profile — never emit other execution events.

## The check id — real ids, not prose

`<check-id>` must be a check id the Profile **already references** as
`check:<check-id>` — the id of a declared `workflow.checks[]` row, kebab-case.
The collector does not validate it; the backend **drops unknown ids**, so a
fabricated id lights nothing.

Positive — a real, runner-style id that names a declared check. The Profile
declares the check, anchored on what truly appears when it runs:

```toml
[[workflow.checks]]
id = "suite-green"
match = ["pytest"]
statement = "The full test suite passes"

[[workflow.nodes]]
id = "verify"
done_when = ["check:suite-green"]
```

At the verify boundary run `argus mark-phase suite-green` — the marker names a
declared check, the node lights.

Negative — generic prose, or an id invented for the moment:

- `argus mark-phase tests-pass` — not a declared check id; the backend drops it,
  the node stays dark.
- `argus mark-phase work-is-done` — prose, not a runner outcome; nothing rests
  on it.
- `argus mark-phase phase-2-ok` — a hardcoded phase position, not a check; it
  breaks the node-agnostic contract and names no declared check.

## Never marked, never lit

The rule that decides your progress bar: **a node whose `done_when` leans on a
check you never mark stays dark.** No matter how much real work the run does —
the run can finish, every test can pass, and the node still renders `unobserved`.
Marking is what advances the bar.

## A check fires only with evidence — an anchor or a mark

`done_when` may rest on `check:<id>`, but a check is satisfied **only** by a gate
marker, and the collector mints that marker when a tool call ended `ok` and its
**args** carry the evidence — either one of the check's `match` tokens at a word
boundary (the passive path), or the `mark-phase <check-id>` convention command
above (the explicit path). Two consequences follow, and they decide whether your
workflow lights up:

- **No `match` → never fires passively.** An anchorless check has no passive
  trigger — absence is not a wildcard. It lights only if you mark it explicitly;
  a check you neither anchor nor mark leaves its node `unobserved` no matter how
  much real work the run does. The run can finish, every test can pass, and the
  node still renders dark.
- **`match` holds literal runner strings.** Write what truly appears in the
  command when the check runs (`unittest`, `pytest`, `npm test`, `go test`),
  never generic `test`/`run`/`check` — those collide with ordinary prose and are
  not evidence.

So: anchor every check a `done_when` references, and mark it at its boundary.
An anchor is not the only way to fire a check — if you cannot name a real
anchor, mark that check explicitly to advance the node. Do not rest a node's
done state on a check you will never mark: a check nobody anchors and nobody
marks will never light.

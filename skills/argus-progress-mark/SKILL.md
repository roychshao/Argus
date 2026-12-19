---
name: argus-progress-mark
description: Use at each phase boundary of an Argus-bound development run. Typical triggers include completing a RED phase (tests written and failing), completing a GREEN phase (implementation passing tests), or completing any workflow phase. Emits argus mark-phase commands to advance the progress bar.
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

- Run it through your `terminal` tool at the boundary. The collector matches
  the **literal command form** — the command string must contain `argus`
  immediately followed by `mark-phase` and the check id (12/16 fix: a bare
  `mark-phase <word>` mention in prose, a shell comment, or documentation
  does NOT trigger a marker; the spelling `argus mark-phase <check-id>` is
  part of the convention).
- The `argus` CLI **implements** `mark-phase` / `mark-iteration` as clean
  no-ops (12/16 Fix B): run `argus mark-phase <check-id>` through your
  `terminal` tool normally — it exits 0 and the collector observes the command
  string. **No `|| true`, no `echo "exit=$?"` workaround, no PATH shim needed.**
  (Before Fix B the binary errored "unrecognized arguments", which made a live
  agent think marking was broken, improvise a workaround once, then skip the
  rest — do not repeat that.) Keep the exact spelling `argus mark-phase
  <check-id>`.
- One command marks exactly one check. A boundary resting on several checks
  needs one command per check.
- This convention command is the client's only other sanctioned emission beyond
  writing and importing the Profile — never emit other execution events.

## Emission discipline — every phase, no exceptions

The bar only lights up for checks you actually marked. **The first phase
(e.g. brainstorm/decisions) and the last phase (verify) count exactly as much
as the middle ones** — runs in the wild have gone dark on their first and last
node because the agent marked the middle phases and quietly skipped both
ends. Before moving to the next phase:

1. Name the phase you just finished.
2. Re-read that node's `done_when` list.
3. Emit one `argus mark-phase <check-id>` per check — as real tool calls,
   spelled exactly. Never "mention" the convention in prose instead of
   emitting it: prose is invisible to the collector.
4. If a phase rests on checks you never satisfied (e.g. you skipped the CLI
   smoke), do NOT mark it — go do the work, then mark.
5. **Report honestly in your final summary.** A live test (12/16) finished a
   complete run — every milestone built, tests green, commits landed — yet the
   dashboard showed **1/7 steps done**: the agent emitted only ONE mark-phase
   and its summary then falsely claimed all nine marks "were emitted exactly."
   That is the failure mode to avoid — the work is real, the bar is dark, and
   the summary lies about why. If you skipped a mark, the summary must say so;
   never claim marks landed that you did not emit as real tool calls.

## Phases completed before import — retroactive marks

If a phase finished BEFORE you ran `argus import-profile` (e.g. another
skill planned first), the run did not exist yet — but the convention still
applies: right after the import, emit `argus mark-phase <check-id>` for the
checks each completed phase rests on. A retroactive mark is a sanctioned
emission; the run honestly shows those phases as done. (The collector may
also replay recent pre-import evidence automatically — this law is the belt
for when the replay window misses.)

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

## Fix loops — when NOT to mark

A **fix loop** happens when you're stuck trying to reach a phase boundary:
- You write a test (RED), see it fail, try to implement, but it still fails.
- You fix the implementation, run tests again, still fails.
- You fix again, run again, finally passes → **now** you've reached GREEN.

**In a fix loop, do NOT emit `mark-phase` at each iteration.** Only emit it when
the phase boundary is **truly reached**:

- **RED phase**: mark only after you've written the test AND observed it fail for
  the **right reason** (feature missing, not a typo or setup error).
- **GREEN phase**: mark only after the test suite **passes** — not at each failed
  attempt, not when you "think it should work now", but when you've **witnessed
  the green run**.

**Example fix loop** (trying to reach GREEN):
```
1. Write test → RED (correct failure)
2. Implement → run tests → FAILS (wrong reason: bug in implementation)
3. Fix bug → run tests → FAILS (still wrong reason)
4. Fix again → run tests → PASSES ← NOW mark green-suite-passes
```

**Do NOT** mark at steps 2 or 3. Only at step 4, when you've actually witnessed
the phase boundary.

The rule: **mark when you see the evidence, not when you hope the evidence
exists.**

## Tracking fix loop iterations — `argus mark-iteration`

When you're in a fix loop (steps 2 and 3 above), **emit `argus mark-iteration <check-id>`**
to track how many attempts you've made:

```text
argus mark-iteration <check-id>
```

- Run it through your `terminal` tool **after each failed test run** during a fix loop.
- The `<check-id>` must be a check id the Profile already references (same rules as `mark-phase`).
- This creates an `iteration_marker` event that the observer can use to count fix loop iterations.

**Example** (tracking iterations while trying to reach GREEN):
```
1. Write test → pytest → FAILS (RED, correct)
   → argus mark-phase red-tests-failing  ← phase boundary reached
   
2. Implement → pytest → FAILS (bug in implementation)
   → argus mark-iteration green-suite-passes  ← iteration #1
   
3. Fix bug → pytest → FAILS (still wrong reason)
   → argus mark-iteration green-suite-passes  ← iteration #2
   
4. Fix again → pytest → PASSES (GREEN!)
   → argus mark-phase green-suite-passes  ← phase boundary reached
```

**When to emit `mark-iteration`**:
- After each **failed** test run during a fix loop.
- Do NOT emit it after the test finally passes (that's when you emit `mark-phase`).
- Do NOT emit it on the first run (that's often just the initial RED, not a fix loop).

**When NOT to emit `mark-iteration`**:
- After the test passes (use `mark-phase` instead).
- On the initial RED run (that's not a fix loop yet).
- When you're not in a fix loop (e.g., clean implementation that works first try).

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

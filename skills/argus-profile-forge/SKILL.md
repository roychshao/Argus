---
name: argus-profile-forge
description: Use when starting ANY software development task. Typical triggers include user requests to develop a new module, implement a feature, or fix a bug. Checks if Argus is enabled (profiles directory exists) and if so, creates and imports a workflow Profile BEFORE writing any code.
---

# argus-profile-forge — Profile Forging (client-agent side)

You write Argus **Profiles**: a workflow captured as phase nodes and the edges
between them, declared in TOML, then imported on the observer side so Argus can
run it. Every field has a legal value set (a *value domain*) published as a JSON
Schema — read domains from the schema or the block below; never hand-copy them.

Progress-marking — emitting the `argus mark-phase` convention command at each
phase boundary — is covered by the **argus-progress-mark** skill; this skill
stops at writing and importing the Profile.

## When to invoke

- **User requests new module development.** The user asks to develop a new Python module, class, or component (e.g., "develop a calculator module", "create a REST API client"). Check if profiles directory exists → if yes, forge a Profile first.
- **User requests feature implementation.** The user asks to implement a specific feature or functionality (e.g., "implement user authentication", "add error handling"). Check if profiles directory exists → if yes, forge a Profile first.
- **User requests bug fix.** The user asks to fix a bug or resolve an issue (e.g., "fix the division by zero bug", "resolve the import error"). Check if profiles directory exists → if yes, forge a Profile first.
- **Proactive: before ANY code writing.** Even if the user doesn't explicitly mention Argus, if you're about to write production code for the first time in this session, check if profiles directory exists → if yes, forge a Profile first.

## When this runs

This skill **auto-triggers** during **software development**. Do not wait to be
asked:

### Auto-trigger check (do this FIRST, before any code)

**Immediately check**: Does the profiles directory exist?

```bash
# Argus is enabled when a profiles/ dir exists at the data home the backend
# resolves: $ARGUS_DATA/profiles, else the default ./argus-data/profiles.
ls -d "${ARGUS_DATA:-./argus-data}/profiles" 2>/dev/null
```

**If this succeeds** → Argus is enabled → **FORGE A PROFILE NOW**:

1. **Write a TOML Profile** that answers the five must-answer things below.
2. **Validate it** with `argus validate-profile <file>` — a DRY RUN that runs the
   same load+validate gate but stores nothing and mints NO run. Rejected? Fix per
   the stderr message + re-validate until it passes; this loop never pollutes the
   runs list (every `import-profile` is a fresh run).
3. **Import it** with `argus import-profile <file>` — only once it validates. The
   import stores the Profile + declares the run (see IMPORT.md).
4. **Then proceed** with the actual development work.

### When NOT to trigger

- If the profiles directory does NOT exist at the location above → skip
  (Argus is not enabled in this environment).
- If the task is NOT software development (e.g., pure research, documentation) →
  skip.

### Examples

**TRIGGER** (software development task):
- "develop a Python calculator module" → CHECK PROFILES DIR → if exists, forge profile
- "implement a REST API" → CHECK PROFILES DIR → if exists, forge profile
- "fix this bug" → CHECK PROFILES DIR → if exists, forge profile

**SKIP** (not software development):
- "write an article about TDD" → skip
- "explain this algorithm" → skip

**Proceed on your own** — there is no approval step and no "prompt once" gate.

## Why a Profile — the collector alone is not enough

The Hermes collector pushes raw events (session start, tool calls, messages) to
Argus. That makes a run *exist*, but it does **not** make a run a *development
run*. A Profile is what gives a run its workflow semantics — the phase nodes,
the ordering, the done signals. Without a Profile, Argus shows the run's raw
facts but cannot present it as a development workflow.

So do not assume "the collector will handle it". Forge a Profile — or reuse a
past one if it already matches the task in front of you — that is the step
which turns a pile of captured events into a run that reads as a development
workflow.

## Reuse still means re-import

Reusing a past profile still means running `argus import-profile <file>` — the
run binds only when the import tool call is seen. The collector emits the bind
event (`profile_bound`) from the observed `argus import-profile` tool call, so
a reused Profile that is never imported leaves the run unbound. Re-importing is
safe: the tool stores the file verbatim, so running it again on a Profile that
is already stored reproduces the same stored Profile.

## Run declaration law (main agent)

At each task start, `argus import-profile <file>` DECLARES A NEW RUN — the
import is the run's door. This is the main agent's contract:

- **One import = one new run.** Every `argus import-profile` call by the main
  agent mints a fresh run (UUIDv7 run_id) and binds that profile to it. The run
  exists only after the import tool call is seen; events before the first
  import are never stored.
- **Reuse = re-import = new run.** Reusing a past Profile does not join the old
  run — it re-imports, which declares a NEW run. Each import is one task; a
  session that imports twice has two runs, never one run with two bindings.
- **No import = no run.** A session that never calls `argus import-profile`
  produces no run and stores no events. The run is declared, not derived.

## Worker law (inner profile — optional, never mints)

A worker (subagent) NEVER mints a run. Its import binds an inner profile to the
worker — that is the whole of it:

- **Inner profile is optional.** Import an inner profile ONLY when the client
  wants that worker's own workflow recorded and visualized. Without it, the
  worker gets a plain summary, never a fake workflow.
- **First-wins binding.** A worker binds at most one inner profile. The first
  import stands; a second import by the same worker does not replace it (the
  event is recorded as an immutable fact, but the binding keeps the first).
- **Workers ride their spawn-time pin.** The worker's events ride the run its
  parent session was in at spawn time. A later main-session re-import does not
  drag an active worker into the new run.
- **Mark the parent's named check on completion.** When the parent's delegate
  prompt names one of the parent's own checks for the delegated work (e.g.
  "when feature B is complete, run `argus mark-phase <parent-check>`"), the
  worker marks that check when — and only when — the work is truly done. That
  marker carries the worker's identity, and it is how the run records that
  THIS worker executed that phase (the chip on the parent's workflow node).
  Your own inner checks advance your inner face; the parent's named check
  advances the parent's face. Never mark a check the parent did not name, and
  never mark one early — the mark is a claim the run shows.

So: main agent declares runs by importing; workers bind inner profiles by
importing but never open a run. The run's door is the main session's import —
and only that.

## The five must-answer things

Every other field may be absent. You must answer these five:

1. **Name** — `meta.id` (a kebab-case string) and, optionally, `meta.display_name`.
2. **Purpose** — `meta.purpose`: what this workflow solves.
3. **Phase split** — `workflow.nodes` (the phase nodes) and `workflow.edges`
   (the ordering between them).
4. **The done signal** — for each phase, record *what you will see when* it is
   done in that node's `purpose`. The machine-checked `done_when` is optional: add
   it only when you can point at a real artifact or check, otherwise omit the key.
5. **Artifacts** — `workflow.artifacts`: declare the concrete files each phase
   produces. **This is required for the workflow diagram to advance.** Without
   artifacts, `derive_phases()` returns None and the UI shows no phase progress.

## Structure laws — what `validate-profile` rejects

The template is always legal (task phases + sequential edges). These laws only
bite when you go beyond it — add a gate, a branch, a fork, or a `check:`/
`artifact:` ref. Each is raised by `argus validate-profile` (and again, at load,
by `import-profile`):

- **L2 — the forward graph is a DAG.** `sequential`/`branch`/`parallel` edges may
  never close a cycle; only `retry`/`rollback` edges may point backward.
- **L6 — a `kind = "gate"` node is strict.** All four must hold, else red:
  1. carry ≥1 `check_ref` that resolves to an existing `workflow.checks` row (RC3);
  2. have ≥1 out-edge (an in-but-no-out gate is red);
  3. every out-edge carries `on = "pass"` or `on = "fail"`, with ≥1 `pass` edge;
  4. pass edges are `sequential`|`branch`; fail edges are `retry`|`rollback`|`branch`.

  `on =` is legal ONLY on a gate's out-edges — a task node borrowing it is red (RC2).
- **L7 — one entry, no islands.** Exactly one node has no forward in-edge; every
  node is reachable from it; every node forward-reaches a terminal (a node with no
  forward out-edges).
- **L8 — every ref must resolve.** `check:`/`artifact:`/`quality:`/`node:` refs in
  `done_when`/`check_ref`/`condition_ref`/`enforced_by`/`completion.requires` must
  point at an EXISTING id-carrying row. The `path:`/`line:`/`script:`/`claim:`
  families are CUT — a ref of any of those kinds is always red.
- **L5 — a fork's branch out-edges each carry `condition_ref`.**

**Safe defaults that never trip these:** `kind = "task"` nodes + `sequential`
edges (the template shape); artifacts with `carries.kind = "event"` (open set —
never needs a resolvable ref). Add a gate only when you can satisfy L6 completely.

## Common mistakes — the exact errors a live run hit (12/16)

When `validate-profile`/`import-profile` rejects a profile the message names the
law. The most frequent forges, and their fixes:

- `gate 'X' must carry >=1 check_ref (RC3, §3 L6)` → the gate has no `check_ref`.
  Add `check_ref = ["check:<id>"]` AND a matching `[[workflow.checks]]` row with
  that `id` (L8 must resolve it too).
- `gate 'X' has no out-edges (in-but-no-out gate = red, §3 L6)` → the gate is a
  dead end. Give it ≥1 out-edge.
- `gate 'X' out-edge 'X'->'Y' must carry on=pass|fail (§3 L6)` → a gate out-edge
  is missing `on =`. Add `on = "pass"` (or `on = "fail"` on a retry/rollback/branch).
- `artifacts[0] carries 'path':'…' does not point at an existing id-carrying row`
  → `carries.kind = "path"` is a CUT family. Use `carries.kind = "event"`.
- `workflow L2: … a cycle was found` → a backward `sequential` edge. Use
  `retry`/`rollback` for backward edges, or redraw as a DAG.

## Why artifacts are required

The workflow diagram uses `derive_phases()` to calculate phase status. This
function checks for `workflow.artifacts` declarations — if none exist, it returns
`None` and the UI cannot show progress.

**Without artifacts:**
- Phase status stays `unobserved` forever
- Workflow diagram shows no advancement
- `mark_done()` never runs

**With artifacts:**
- Each artifact binds to a phase via `node = "<phase-id>"`
- The `carries` section tells the system what kind of evidence to look for
- Phase status advances when evidence is found

## Artifact structure (required fields)

Every artifact needs:

```toml
[[workflow.artifacts]]
id = "unique-artifact-id"           # kebab-case, unique
node = "phase-id"                    # which phase produces this
path = "relative/path/to/file.py"    # the file it produces
requiredness = "required"            # or "optional", "conditional"
purpose = "What this artifact is"    # description

[workflow.artifacts.carries]         # REQUIRED — this is what makes it work
kind = "event"                       # what kind of evidence
ref = "unique-artifact-id"           # usually same as id
```

**Critical:** The `[workflow.artifacts.carries]` section is **required**. Without
it, `argus import-profile` will reject the profile with:
```
missing required field(s) ['carries']
```

### Path form — the collector matches VERBATIM, never normalizes

A stored artifact declaration is the RAW path your file tool (`write_file`,
`patch`, …) passed in its arguments. The collector does NOT normalize it — no
working-directory prefix stripping, no case folding, no glob. A node lights
`observed` only when a declared path equals a stored path BYTE-FOR-BYTE.

So declare each artifact path in EXACTLY the form your file tools reference it,
and keep ONE form across the whole profile:

- **Relative (recommended, portable):** declare `decisions.md` AND write it with
  the same relative path — the collector stores the raw relative path and it
  matches. The profile stays machine-independent.
- **Absolute (matches too, but machine-specific):** declare the absolute path
  your tools write. Ties the profile to one checkout.
- **What NEVER works:** declaring relative while your tools write absolute (or
  vice versa). Byte-for-byte equality fails, every instance count stays 0, and
  the node stays dark no matter how much real work landed. A live test (12/16)
  hit exactly this and every artifact node read unobserved.

`done_when` `artifact:<id>` refs resolve through the SAME verbatim path equality
— an artifact ref whose declared path never matches a stored path is
unsatisfiable, so prefer `check:<id>` refs (gate markers) for done-when unless
your path forms are aligned.

## Example: TDD workflow with artifacts

```toml
[[workflow.checks]]
id = "red-tests-failing"
statement = "Tests exist and fail for the right reason"

[[workflow.checks]]
id = "green-suite-passes"
statement = "All tests pass"

# Artifacts — REQUIRED for workflow diagram
[[workflow.artifacts]]
id = "test-file"
node = "red"
path = "tests/test_module.py"
requiredness = "required"
purpose = "Test file pinning the requirements"
[workflow.artifacts.carries]
kind = "event"
ref = "test-file"

[[workflow.artifacts]]
id = "impl-file"
node = "green"
path = "module.py"
requiredness = "required"
purpose = "Implementation that makes tests pass"
[workflow.artifacts.carries]
kind = "event"
ref = "impl-file"

[[workflow.nodes]]
id = "red"
kind = "task"
label = "RED — write failing tests"
purpose = "Tests written, run fails"
done_when = ["check:red-tests-failing"]

[[workflow.nodes]]
id = "green"
kind = "task"
label = "GREEN — implement to pass"
purpose = "Implementation complete, tests pass"
done_when = ["check:green-suite-passes"]
```

## Check anchoring strategy — passive vs explicit

When you add a `workflow.checks` row, decide how it will fire:

### Passive matching (anchorless vs anchored)

- **Unanchored check** (no `match` field): never fires passively. It lights up
  only if you mark it explicitly with `argus mark-phase <check-id>`. Use this
  when the phase boundary has no unique command signature.

- **Anchored check** (with `match` field): fires passively when a tool call
  contains ALL the match tokens (at word boundaries) AND ends with ok status.
  Use this ONLY when the match tokens are **specific and unique** to the final
  boundary command.

### Good vs bad match patterns

**Bad — too broad:**
```toml
[[workflow.checks]]
id = "suite-green"
match = ["pytest"]  # ← FIRES on every pytest run!
```
This fires on every pytest invocation (red run, green run, incremental runs).
The check lights up too early.

**Good — specific and unique:**
```toml
[[workflow.checks]]
id = "full-suite-green"
match = ["pytest", "tests/", "-v"]  # ← Only the final full-suite run
```
This fires ONLY when all three tokens appear together — the final verification
run, not incremental development runs.

**Better — use explicit marking:**
```toml
[[workflow.checks]]
id = "suite-green"
# no match field — unanchored
statement = "The full test suite passes"
```
Then mark explicitly at the boundary: `argus mark-phase suite-green`.
This is the safest approach — no risk of premature firing.

### Decision tree

1. Can you name a command that appears ONLY at this boundary and nowhere else?
   - Yes → anchor with those specific tokens.
   - No → leave unanchored and mark explicitly.

2. Is the boundary command generic (e.g., `pytest`, `npm test`)?
   - Yes → leave unanchored (generic commands fire too often).
   - No → consider anchoring with unique tokens.

3. When in doubt → **leave unanchored and mark explicitly**. Explicit marking
   is the client's primary mechanism; passive matching is a convenience, not
   a requirement.

## Leaving a field unspecified

There is exactly one legal way to leave a field unspecified — **key absent**:

- If you cannot determine a value, **omit the whole key** (key absent).
- Never express the unknown as an **empty string**, **null**, or **empty list** —
  an absent key is accepted, an empty value is rejected at load.

## Pointing at grammar rows — only the resolving families

When a field must reference another row (`done_when`, `check_ref`,
`condition_ref`, `enforced_by`, `completion.requires`):

- Only these ref families RESOLVE (L8): `check:<id>`, `artifact:<id>`,
  `quality:<id>`, `node:<id>` — and the id must exist on a matching row.
- The `path:`/`line:`/`script:`/`claim:` families are CUT — a ref of any of those
  kinds is rejected at load even if the id "looks right". Never use them.
- If there is nothing real to reference, leave the field **unspecified** (omit the
  key) and let it grow from real events later. An invented reference is rejected;
  when you cannot determine one, omit the key — do not fabricate an id.

## Value domains (machine-generated — do not hand-edit)

The block below lists every field and its legal values. It is generated from the
published schema; do not edit it by hand.

<!-- VALUE-DOMAIN-BEGIN (machine-generated value-domain reference — do not hand-edit) -->
meta.applicability :: array maxItems=8 :: optional
meta.applicability[] :: string maxLength=120 :: optional
meta.description :: string maxLength=300 :: optional
meta.display_name :: string maxLength=80 :: optional
meta.groups[] :: string pattern=^[a-z][a-z0-9-]*$ :: optional
meta.id :: string pattern=^[a-z][a-z0-9-]{0,63}$ maxLength=64 :: required
meta.project :: string maxLength=120 :: optional
meta.provenance.approved_by[] :: string pattern=^\d{4}-\d{2}-\d{2}: .{1,180}$ :: optional
meta.provenance.generated_by :: string enum=hand-ported|model-generated|human-authored :: required
meta.provenance.model :: string maxLength=120 :: optional
meta.purpose :: string maxLength=300 :: optional
meta.reserved_groups[] :: string pattern=^[a-z][a-z0-9-]*$ :: optional
meta.stability :: string enum=candidate|development|stable :: required
meta.version :: integer minimum=1 :: required
meta.view_hints[].emphasize :: array maxItems=16 :: optional
meta.view_hints[].emphasize[] :: string pattern=^[a-z][a-z0-9-]{0,63}$ :: optional
meta.view_hints[].lane_by :: string enum=worker|role :: optional
meta.view_hints[].layout :: string enum=rail|dag|strip :: optional
meta.view_hints[].tone :: string enum=ok-first|risk-first :: optional
workflow.artifacts[].carries.kind :: string enum=path|line|script|check|claim|event :: required
workflow.artifacts[].carries.ref :: string pattern=^[a-z][a-z0-9-]{0,63}$ :: required
workflow.artifacts[].condition_ref :: string targets=check,quality,node :: conditional-on:requiredness=conditional
workflow.artifacts[].id :: string pattern=^[a-z][a-z0-9-]{0,63}$ maxLength=64 :: required
workflow.artifacts[].node :: string pattern=^[a-z][a-z0-9-]{0,63}$ :: optional
workflow.artifacts[].path :: string maxLength=255 :: optional
workflow.artifacts[].purpose :: string maxLength=200 :: optional
workflow.artifacts[].requiredness :: string enum=required|optional|conditional|unknown :: required
workflow.checks[].id :: string pattern=^[a-z][a-z0-9-]{0,63}$ maxLength=64 :: required
workflow.checks[].match :: array maxItems=20 :: optional
workflow.checks[].match[] :: string :: optional
workflow.checks[].statement :: string maxLength=300 :: required
workflow.completion.note :: string maxLength=200 :: optional
workflow.completion.requires[] :: string targets=artifact,check :: required
workflow.edges[].condition_ref :: string targets=check,quality,node :: conditional-on:kind=branch
workflow.edges[].default :: boolean :: optional
workflow.edges[].from :: string pattern=^[a-z][a-z0-9-]{0,63}$ :: required
workflow.edges[].kind :: string enum=sequential|parallel|branch|retry|rollback :: required
workflow.edges[].max_attempts :: integer minimum=2 :: optional
workflow.edges[].on :: string enum=pass|fail :: optional
workflow.edges[].to :: string pattern=^[a-z][a-z0-9-]{0,63}$ :: required
workflow.nodes[].check_ref[] :: string targets=check :: optional
workflow.nodes[].condition_ref :: string targets=check,quality,node :: conditional-on:requiredness=conditional
workflow.nodes[].done_when[] :: string targets=artifact,check :: optional
workflow.nodes[].id :: string pattern=^[a-z][a-z0-9-]{0,63}$ maxLength=64 :: required
workflow.nodes[].kind :: string enum=task|gate|fork|join :: optional
workflow.nodes[].label :: string maxLength=80 :: optional
workflow.nodes[].purpose :: string maxLength=300 :: optional
workflow.nodes[].requiredness :: string enum=required|optional|conditional|unknown :: optional
workflow.quality[].enforced_by :: string targets=check,claim :: optional
workflow.quality[].id :: string pattern=^[a-z][a-z0-9-]{0,63}$ maxLength=64 :: required
workflow.quality[].statement :: string maxLength=300 :: required
workflow.roles[].responsibility :: string maxLength=200 :: optional
workflow.roles[].role :: string pattern=^[a-z][a-z0-9-]{0,63}$ maxLength=64 :: required
workflow.roles[].tools :: array maxItems=20 :: required
workflow.roles[].tools[] :: string pattern=^[a-z][a-z0-9._-]{0,39}$ :: required
workflow.version :: integer minimum=1 :: required
<!-- VALUE-DOMAIN-END -->

## Skeleton

`profile-template.toml` is a minimal legal Profile (meta plus two task phases and
one sequential edge). Fill in the five must-answer things, then verify with
`argus validate-profile` (dry run — mints no run); `argus import-profile` only
once it passes. The full validate→fix→import loop is in IMPORT.md.

## Importing

`argus import-profile <file.toml>` is an offline tool (no HTTP endpoint). It stores
the Profile at `$ARGUS_DATA/profiles/<id>.toml` on the **observer side**. The
Profile lives there — it is never carried inside events or session payloads. Full
details and the validation loop are in IMPORT.md.

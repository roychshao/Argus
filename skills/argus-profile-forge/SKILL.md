---
name: argus-profile-forge
description: Auto-triggers during software-development tasks — forge the workflow into an Argus Profile (TOML) and import it on the observer side.
---

# argus-profile-forge — Profile Forging (client-agent side)

You write Argus **Profiles**: a workflow captured as phase nodes and the edges
between them, declared in TOML, then imported on the observer side so Argus can
run it. Every field has a legal value set (a *value domain*) published as a JSON
Schema — read domains from the schema or the block below; never hand-copy them.

Progress-marking — emitting the `argus mark-phase` convention command at each
phase boundary — is covered by the **argus-progress-mark** skill; this skill
stops at writing and importing the Profile.

## When this runs

This skill **auto-triggers** during **software development**. Do not wait to be
asked:

1. Check whether Argus is enabled (the observer side is running, or the profiles
   directory exists).
2. If it is, write a TOML Profile that answers the four must-answer things below.
3. Import it with `argus import-profile <file.toml>` (see IMPORT.md).

Proceed on your own — there is no approval step and no "prompt once" gate.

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

So: main agent declares runs by importing; workers bind inner profiles by
importing but never open a run. The run's door is the main session's import —
and only that.

## The four must-answer things

Every other field may be absent. You must answer these four:

1. **Name** — `meta.id` (a kebab-case string) and, optionally, `meta.display_name`.
2. **Purpose** — `meta.purpose`: what this workflow solves.
3. **Phase split** — `workflow.nodes` (the phase nodes) and `workflow.edges`
   (the ordering between them).
4. **The done signal** — for each phase, record *what you will see when* it is
   done in that node's `purpose`. The machine-checked `done_when` is optional: add
   it only when you can point at a real artifact or check, otherwise omit the key.

## Leaving a field unspecified

There is exactly one legal way to leave a field unspecified — **key absent**:

- If you cannot determine a value, **omit the whole key** (key absent).
- Never express the unknown as an **empty string**, **null**, or **empty list** —
  an absent key is accepted, an empty value is rejected at load.

## Pointing at grammar rows — never invent them

When a field must reference a check, claim, path, line, or script:

- Prefer an **existing grammar-row id**: `check:<id>`, `claim:<id>`, `path:<id>`,
  `line:<id>`, or `script:<id>`.
- If there is nothing real to reference, leave the field **unspecified** (omit the
  key) and let it grow from real events later.
- An invented reference is rejected at load. When you cannot determine one, omit
  the key — do not fabricate an id.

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
one sequential edge). Fill in the four must-answer things, then verify it with
`argus import-profile`.

## Importing

`argus import-profile <file.toml>` is an offline tool (no HTTP endpoint). It stores
the Profile at `$ARGUS_DATA/profiles/<id>.toml` on the **observer side**. The
Profile lives there — it is never carried inside events or session payloads. Full
details and the validation loop are in IMPORT.md.

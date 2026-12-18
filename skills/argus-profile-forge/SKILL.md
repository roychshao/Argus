---
name: argus-profile-forge
description: Use when starting ANY software development task. Checks if Argus profiles dir exists → if yes, writes a TOML Profile before coding.
---

# argus-profile-forge — Profile Forging (client-agent side)

You write **Profiles**: a workflow as phase nodes + edges in TOML, imported so
Argus can run it. The `argus-progress-mark` skill handles marking phases at
boundaries; this skill stops at writing + importing.

## When to invoke

Auto-trigger on **any software development task** (new module, feature, bug
fix, or first production code in a session). Check first:

```bash
ls -d "${ARGUS_DATA:-$HOME/.argus}/profiles" 2>/dev/null
```

If it succeeds → Argus is enabled → **forge a Profile before writing code**.
If the profiles dir doesn't exist or the task isn't software dev → skip.

## Workflow

1. **Write** a TOML Profile answering the five must-answer things below.
2. **Validate**: `argus validate-profile <file>` — dry run, stores nothing,
   mints no run. Fix per stderr, re-validate until it passes.
3. **Import**: `argus import-profile <file>` — only once validated. Pass an
   **ABSOLUTE path** (the file you wrote in step 1): the collector resolves a
   relative path against the session cwd, NOT a `cd` inside the command —
   `cd <subdir> && argus import-profile <relative.toml>` mints the run but the
   bind defers forever + the run never reaches the dashboard. Each import = one
   new run. Reuse = re-import = new run.
4. **Then** proceed with development.

No approval step. No "prompt once" gate.

## The five must-answer things

| # | Field | Where | Notes |
|---|-------|-------|-------|
| 1 | **Name** | `meta.id` | kebab-case string |
| 2 | **Purpose** | `meta.purpose` | what this workflow solves |
| 3 | **Phase split** | `workflow.nodes` + `workflow.edges` | phase nodes + ordering |
| 4 | **Done signal** | each node's `purpose` | what you see when done. `done_when` is optional |
| 5 | **Artifacts** | `workflow.artifacts` | concrete files per phase — **required** for diagram to advance |

## Artifact quick rules

- `[workflow.artifacts.carries]` is **required** — `kind = "event"`, `ref = "<id>"`.
- `path` must match **byte-for-byte** what your file tools write (no normalization).
- Use relative paths (portable). Never mix relative declaration + absolute writes.
- `carries.kind = "event"` is the only open set; `path`/`line`/`script`/`claim` are CUT.

## Leaving a field unspecified

Omit the whole key. Never empty string / null / empty list.

## Ref families that resolve (L8)

`check:<id>`, `artifact:<id>`, `quality:<id>`, `node:<id>` — id must exist.
`path:`/`line:`/`script:`/`claim:` are CUT — never use them.

## Skeleton

`profile-template.toml` — minimal legal Profile (meta + two task phases + one
sequential edge). Fill the five things, validate, import.

## Value domains

Generated from schema. Do not hand-edit.

| Field | Type | Constraint | Req |
|-------|------|------------|-----|
| `meta.id` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `meta.version` | integer | min 1 | ✓ |
| `meta.stability` | enum | candidate, development, stable | ✓ |
| `meta.display_name` | string | ≤80 chars | |
| `meta.purpose` | string | ≤300 chars | |
| `meta.description` | string | ≤300 chars | |
| `meta.project` | string | ≤120 chars | |
| `meta.groups[]` | string[] | `^[a-z][a-z0-9-]*$`, max 8 | |
| `meta.provenance.generated_by` | enum | hand-ported, model-generated, human-authored | ✓ |
| `meta.provenance.model` | string | ≤120 chars | |
| `meta.provenance.approved_by[]` | string[] | `YYYY-MM-DD: text`, | |
| `meta.view_hints[].layout` | enum | rail, dag, strip | |
| `meta.view_hints[].tone` | enum | ok-first, risk-first | |
| `meta.view_hints[].lane_by` | enum | worker, role | |
| `meta.view_hints[].emphasize[]` | string[] | `^[a-z][a-z0-9-]{0,63}$`, max 16 | |
| `workflow.version` | integer | min 1 | ✓ |
| `workflow.nodes[].id` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `workflow.nodes[].kind` | enum | task, gate, fork, join | |
| `workflow.nodes[].label` | string | ≤80 chars | |
| `workflow.nodes[].purpose` | string | ≤300 chars | |
| `workflow.nodes[].requiredness` | enum | required, optional, conditional, unknown | |
| `workflow.nodes[].done_when[]` | string[] | targets: artifact, check | |
| `workflow.nodes[].check_ref[]` | string[] | targets: check | |
| `workflow.edges[].from` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `workflow.edges[].to` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `workflow.edges[].kind` | enum | sequential, parallel, branch, retry, rollback | ✓ |
| `workflow.edges[].on` | enum | pass, fail (gate out-edges only) | |
| `workflow.edges[].default` | boolean | | |
| `workflow.edges[].max_attempts` | integer | min 2 | |
| `workflow.edges[].condition_ref` | string | targets: check, quality, node | |
| `workflow.checks[].id` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `workflow.checks[].statement` | string | ≤300 chars | ✓ |
| `workflow.checks[].match[]` | string[] | max 20 | |
| `workflow.artifacts[].id` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `workflow.artifacts[].node` | string | `^[a-z][a-z0-9-]{0,63}$` | |
| `workflow.artifacts[].path` | string | ≤255 chars | |
| `workflow.artifacts[].requiredness` | enum | required, optional, conditional, unknown | ✓ |
| `workflow.artifacts[].purpose` | string | ≤200 chars | |
| `workflow.artifacts[].carries.kind` | enum | path, line, script, check, claim, event | ✓ |
| `workflow.artifacts[].carries.ref` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `workflow.artifacts[].condition_ref` | string | targets: check, quality, node | |
| `workflow.quality[].id` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `workflow.quality[].statement` | string | ≤300 chars | ✓ |
| `workflow.quality[].enforced_by` | string | targets: check, claim | |
| `workflow.roles[].role` | string | `^[a-z][a-z0-9-]{0,63}$` | ✓ |
| `workflow.roles[].responsibility` | string | ≤200 chars | |
| `workflow.roles[].tools[]` | string[] | `^[a-z][a-z0-9._-]{0,39}$`, max 20 | ✓ |
| `workflow.completion.requires[]` | string[] | targets: artifact, check | ✓ |
| `workflow.completion.note` | string | ≤200 chars | |

## Reference

- **IMPORT.md** — import gate, storage, validation loop.
- **LAWS.md** — structure laws (L2, L5–L8), common mistakes, check anchoring.
- **RUN-LAWS.md** — run declaration law, worker law.

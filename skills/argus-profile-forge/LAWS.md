# LAWS.md — Structure Laws, Common Mistakes, Check Anchoring

## Structure laws (validate-profile rejects these)

The template is always legal (task phases + sequential edges). These laws only
bite when you add gates, branches, forks, or `check:`/`artifact:` refs.

### L2 — forward graph is a DAG

`sequential`/`branch`/`parallel` edges may never close a cycle; only
`retry`/`rollback` edges may point backward.

### L5 — fork's branch out-edges carry `condition_ref`

Each branch out-edge from a fork node must carry `condition_ref`.

### L6 — `kind = "gate"` node is strict

All four must hold, else red:

1. carry ≥1 `check_ref` that resolves to an existing `workflow.checks` row (RC3);
2. have ≥1 out-edge (an in-but-no-out gate is red);
3. every out-edge carries `on = "pass"` or `on = "fail"`, with ≥1 `pass` edge;
4. pass edges are `sequential`|`branch`; fail edges are `retry`|`rollback`|`branch`.

`on =` is legal ONLY on a gate's out-edges — a task node borrowing it is red (RC2).

### L7 — one entry, no islands

Exactly one node has no forward in-edge; every node is reachable from it; every
node forward-reaches a terminal (a node with no forward out-edges).

### L8 — every ref must resolve

`check:`/`artifact:`/`quality:`/`node:` refs in `done_when`/`check_ref`/
`condition_ref`/`enforced_by`/`completion.requires` must point at an EXISTING
id-carrying row. The `path:`/`line:`/`script:`/`claim:` families are CUT — a ref
of any of those kinds is always red.

## Safe defaults that never trip these

- `kind = "task"` nodes + `sequential` edges (the template shape)
- artifacts with `carries.kind = "event"` (open set — never needs a resolvable ref)
- Add a gate only when you can satisfy L6 completely

## Common mistakes (live run 12/16)

When `validate-profile`/`import-profile` rejects, the message names the law.
Most frequent forges and fixes:

| Error | Fix |
|-------|-----|
| `gate 'X' must carry >=1 check_ref (RC3, §3 L6)` | Add `check_ref = ["check:<id>"]` AND a matching `[[workflow.checks]]` row with that `id` |
| `gate 'X' has no out-edges (in-but-no-out gate = red, §3 L6)` | Give it ≥1 out-edge |
| `gate 'X' out-edge 'X'->'Y' must carry on=pass\|fail (§3 L6)` | Add `on = "pass"` (or `on = "fail"` on retry/rollback/branch) |
| `artifacts[0] carries 'path':'…' does not point at an existing id-carrying row` | `carries.kind = "path"` is CUT. Use `carries.kind = "event"` |
| `workflow L2: … a cycle was found` | Backward `sequential` edge. Use `retry`/`rollback` for backward edges, or redraw as DAG |

## Check anchoring strategy — passive vs explicit

When you add a `workflow.checks` row, decide how it will fire:

### Passive matching (anchorless vs anchored)

- **Unanchored check** (no `match` field): never fires passively. Lights up only
  if marked explicitly with `argus mark-phase <check-id>`. Use when the phase
  boundary has no unique command signature.

- **Anchored check** (with `match` field): fires passively when a tool call
  contains ALL the match tokens (at word boundaries) AND ends with ok status.
  Use ONLY when match tokens are **specific and unique** to the final boundary
  command.

### Good vs bad match patterns

**Bad — too broad:**
```toml
[[workflow.checks]]
id = "suite-green"
match = ["pytest"]  # ← FIRES on every pytest run!
```

**Good — specific and unique:**
```toml
[[workflow.checks]]
id = "full-suite-green"
match = ["pytest", "tests/", "-v"]  # ← Only the final full-suite run
```

**Better — use explicit marking:**
```toml
[[workflow.checks]]
id = "suite-green"
# no match field — unanchored
statement = "The full test suite passes"
```
Then mark explicitly: `argus mark-phase suite-green`.

### Decision tree

1. Can you name a command that appears ONLY at this boundary?
   - Yes → anchor with those specific tokens.
   - No → leave unanchored and mark explicitly.

2. Is the boundary command generic (e.g., `pytest`, `npm test`)?
   - Yes → leave unanchored (generic commands fire too often).
   - No → consider anchoring with unique tokens.

3. When in doubt → **leave unanchored and mark explicitly**. Explicit marking is
   the client's primary mechanism; passive matching is a convenience.

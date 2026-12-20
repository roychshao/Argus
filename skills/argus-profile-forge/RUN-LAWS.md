# RUN-LAWS.md — Run Declaration Law, Worker Law

## Run declaration law (main agent)

At each task start, `argus import-profile <file>` DECLARES A NEW RUN — the
import is the run's door. This is the main agent's contract:

- **One import = one new run.** Every `argus import-profile` call by the main
  agent mints a fresh run (UUIDv7 run_id) and binds that profile to it. The run
  exists only after the import tool call is seen; events before the first
  import are never stored.

- **Pre-import evidence may be replayed.** While a session has no declared
  run, the collector buffers its recent tool-call evidence IN MEMORY
  (bounded, per session). When an import DECLARES the run, the collector
  MAY replay that evidence into the new run (check markers + artifact
  declarations). Memory-only — the storage law is unchanged: no run,
  nothing stored.

- **Reuse = re-import = new run.** Reusing a past Profile does not join the old
  run — it re-imports, which declares a NEW run. Each import is one task; a
  session that imports twice has two runs, never one run with two bindings.

- **No import = no run.** A session that never calls `argus import-profile`
  produces no run and stores no events. The run is declared, not derived.

## Worker law (inner profile — optional, never mints)

A worker (subagent) NEVER mints a run. Its import binds an inner profile to the
worker — that is the whole of it:

- **Inner profile is optional — forge it for genuine sub-flows.** The main
  agent forges an inner profile (a standard Profile TOML, same schema) for a
  worker ONLY when that worker's task is a sequence of ordered steps (≥2
  stages — a genuine sub-flow). Single-action workers get none. The main
  agent writes it into `${ARGUS_DATA:-$HOME/.argus}/profiles/` (where
  `_declared_profiles()` resolves it), validates it with
  `argus validate-profile <f>`, and names its ABSOLUTE path in the worker's
  dispatch context; the worker runs `argus import-profile <absolute-path>`
  at work start. Without it, the worker gets a plain summary, never a fake
  workflow.

- **First-wins binding.** A worker binds at most one inner profile. The first
  import stands; a second import by the same worker does not replace it (the
  event is recorded as an immutable fact, but the binding keeps the first).

- **Workers ride their spawn-time pin.** The worker's events ride the run its
  parent session was in at spawn time. A later main-session re-import does not
  drag an active worker into the new run.

- **Mark the parent's named check on completion.** When the parent's delegate
  prompt names one of the parent's own checks for the delegated work (e.g.
  "when feature B is complete, run `argus mark-gate <parent-check>`"), the
  worker marks that check when — and only when — the work is truly done. That
  marker carries the worker's identity, and it is how the run records that
  THIS worker executed that phase (the chip on the parent's workflow node).
  Your own inner checks advance your inner face; the parent's named check
  advances the parent's face. Never mark a check the parent did not name, and
  never mark one early — the mark is a claim the run shows.

So: main agent declares runs by importing; workers bind inner profiles by
importing but never open a run. The run's door is the main session's import —
and only that.

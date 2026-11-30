# Argus v0.0.1 — Design (replay edition)

Date: 2026-11-30 · Status: APPROVED by Roy · Final version of the brainstorming
conversation in Discord, same day.

## Intent & why

Argus is a read-only Hermes plugin that visualizes *how a piece of software
work was done*, independent of the methodology used: multi-agent
`delegate_task` fan-out, kanban-dispatched profile workers, or a single agent
working solo all render into the same trace picture.

The bet being tested: hephaestus's governance-visualization angle survives not
as a protocol (archived 2026-11-22 — see vault `04-決策記錄.md`) but as a thin
**methodology adapter** on top of a neutral trace model. v0.0.1 proves or kills
that hypothesis. Success = Roy opens it on his phone and recognizes his own
superpowers runs in it.

## Goals

- Replay past sessions from `~/.hermes/state.db` + `sessions/*.jsonl`
  (read-only) into a neutral trace model: `run → stage → worker → artifact`.
- One adapter: **superpowers** — skill invocation reconstructs stages, each
  `delegate_task` child maps to a plan-task node, returned summaries fill
  result slots.
- One surface: **web dashboard tab** (mobile-browser-readable), single repo.
- Sessions with no recognizable methodology degrade to
  `unrecognized: plain run` — deliberately, to prove the semantics layer works.

## Non-goals (v0.0.2+)

Live event bridge / streaming, kanban event source, hephaestus adapter,
desktop-app pane, any control actions (steer/stop), marketplace packaging.

## Anti-goals

Becoming a second mission-control: a generic tool-call waterfall is NOT the
product. If a view could be served by an existing subagent viewer
(agent-station / olympus), it is out of scope for v0.0.1.

## Constraints

- Hermes source/state is **not reachable from the dev sandbox** (verified
  2026-11-30: no state.db, no transcripts, no hermes install).
  → Development runs against real-format fixtures: Roy copies 2–3 sessions
  containing `delegate_task` fan-out from host `~/.hermes/` into
  `/workspace/artifacts/argus/fixtures/`. Parser never guesses schema —
  fixture-driven tests are the lifeline.
- Install step happens on the host by Roy
  (`hermes plugins install <git-url>` or Settings → Install from Git);
  sandbox cannot write host `~/.hermes/plugins/`.
- Zero core modifications. Plugin API only; backend kept thin
  (stdlib + dashboard's own FastAPI), frontend single vanilla-JS file.

## Approaches considered

- **A. Live-first** (hooks + event bridge from day one) — heavier, would
  require host round-trips for every debug cycle. Rejected for v0.0.1.
- **B. Replay-first** (parse state.db/transcripts, static render) — chosen.
  Validates the semantics/adapter layer, which is the entire product risk.
  Live events become v0.0.2 verification on top of the same trace model.

## Decided how (Roy handed these to the builder; recorded as builder calls)

- Repo: `/workspace/artifacts/argus`, git-init locally, Roy pushes later.
- Name: **argus** (neutral watcher; hephaestus-view abandoned).
- Stack: Python backend (plugin_api.py, read-only sqlite), one dashboard tab,
  single-file JS/CSS, no build step.
- Superpowers detection signals (to be confirmed against fixtures): skill
  lifecycle in transcript + `delegate_task` tool calls/results in the session
  JSONL + child session parent-links in state.db.

## Open to the builder

Exact field mapping from state.db/JSONL to trace model — resolve by reading
the fixtures, and keep the mapping isolated in the adapter module so live
events (v0.0.2) can feed the same model without touching the views.

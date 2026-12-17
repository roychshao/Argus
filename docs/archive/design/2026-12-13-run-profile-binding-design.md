# Design: a run is a development run only when it carries a Profile — per-run binding + run-list filtering

**Date:** 2026-12-13
**Status:** implemented + approved (v0.0.12, merged 2026-12-13)
**Version target:** v0.0.12 (v0.0.11 is frozen; this lands above it)

## Intent and the why

Today a run exists the moment a session starts. The collector emits `run_started`
automatically (`mapper._on_session_start`), and a run is *derived from events* —
`SELECT run_id FROM canonical GROUP BY run_id` (`storage.run_ids`, L484). There is
**no runs table**. The run-detail page then shows the *same global* declared
Profile to every run: `query._declared_profile()` (L392) returns the first valid
on-disk profile, with the comment "no per-run identification exists".

Two consequences Roy flagged as wrong:

1. **Q1** — a run that never had a development Profile forged for it still shows
   up in the run list and still borrows some global Profile's workflow face.
   Roy: "do not create a run when there is no profile". A run with no Profile should not be
   presented as a development run at all.
2. **Q4** — the Profile a run shows must be the one *this* run actually uses, not
   whatever global profile happens to sort first. Roy wants a **per-run binding**
   that is **reusable** (one Profile can back many runs).

Note on Q1's literal wording: a run is an event-derivative and `run_started` fires
at session start, so "do not create the run" is not literally achievable in time
order. The achievable equivalent — and what this design builds — is: **a run
counts as a development run only when it is bound to a Profile; unbound runs are
filtered out of the run list.** The events stay; only the read-plane changes.

## Goals

- A run is "a development run" only when bound to a Profile. Unbound runs are
  filtered out of the run list (full-mask — fully hidden, not greyed).
- The binding is **per-run**: each run carries the id of the Profile it was
  forged/reused with.
- The binding is **reusable**: one Profile may back many runs; a run binds to at
  most one Profile.
- The run-detail page shows the run's **bound** Profile, never a global fallback.

## Non-goals

- Not changing how events are captured (the collector still emits `run_started`
  and friends automatically).
- Not deleting runs or events — storage keeps everything; only the default
  run-list view filters.
- Not bumping the backend API version string (`0.00.10.3` stays — a version bump
  shifts the golden digest, a red line).

## Anti-goals

- Do not fabricate a binding when none exists. Iron law: absence means the source
  never said. An unbound run stays unbound; it is filtered, never given a fake
  Profile.
- Do not make the filter hide raw data permanently — events remain queryable;
  only the default run-list projection filters.

## Constraints

- **The contract is the single source of truth**: `contracts/argus.openapi.yaml`.
  `argus/events.py` mirrors it field-for-field; `tests/test_events.py` and
  `tests/test_contracts.py` enforce the mirror (dataclass fields == schema
  properties, `KINDS` tuple == `EventKind.enum`, `PAYLOAD_BY_KIND` == root
  `x-argus-payload-by-kind`). Any schema change updates both sides and re-pins
  **honestly** (never bypass a pin — Roy: "even if it makes the pinned tests fail, change it correctly and honestly").
- **The golden digest** — CORRECTED 12/13 after builder check. The digest my
  first draft cited (`1f41b393…`) is **DEAD** (marked so in
  `test_v00103_k4_wire_additive.py:26` and `test_contracts.py:42`); the live pin
  is `caa7fdc3…` (`docs/evidence/v0104-profilespec/golden-run/GOLDEN.sha256`).
  More importantly, the "does not move" claim is **false**: `golden_wire.py`
  sweeps the READ plane (`/api/v1/runs`, `?status=done`, the keyset `listpage-*`
  walk, each run's detail + events) against the `sdd_home` fixture corpus (5
  runs, none bound). Under full-mask every unbound run drops out, so every list leg
  returns `items: []` → the wire bytes change → the aggregate digest moves. This
  is a read-plane consequence, not an event-plane one. **Unresolved — see the
  "Open decision for Roy" section below.**
- **SKILL.md is pinned** (`test_v00103_k6_schema.py` c1–c4): the VALUE-DOMAIN
  block is byte-exact; the keywords `Name`/`Purpose`/`Phase split`/
  `what you will see when`, `auto-triggers`/`development`/`Argus`/`import`, and
  `key absent`/`empty string`/`null`/`empty list` must all remain. (Q3 already
  added a "Why a Profile" section without touching these — done, 413/413 green.)
- **The collector runs client-side** (Hermes plugin); the backend runs
  server-side. Separate processes — the collector cannot write the backend's
  SQLite directly; it must send through `POST /ingest`.

## Approaches

**How does the collector tell the backend "this run is bound to Profile X"?**

- **A. New event kind `profile_bound` (chosen).** On detecting an
  `argus import-profile <file>` tool call, the collector reads the file's
  `meta.id` and emits a `profile_bound` event (trace.run_id from the session id
  the hook already carries; payload carries the profile id). The backend's
  `/ingest` writes it into a new `run_profile_bind` table.
  *Trades off:* touches the contract (new kind + payload component + re-pin), but
  the binding is a clean, explicit, first-class append-only event.
- **B. Backend parses the existing `tool_call` event.** The collector sends the
  raw tool_call event; the backend parses the command string to detect
  import-profile and extract the file. *Trades off:* no new kind, but the backend
  does the same fragile command parsing (`args_excerpt` is truncated) and the
  binding stays implicit. **Rejected.**

**How does the run list handle unbound runs?**

- **full-mask (chosen):** the run list shows only bound runs. Unbound runs are
  invisible in the default view.
- Greyed-out: unbound runs still listed but visually distinct. **Rejected** —
  Roy's "do not create a run" means "doesn't show".

## The decided how (Roy's calls, 12/13)

1. **Binding transport: new event kind `profile_bound`** → `/ingest` → new
   `run_profile_bind` table. (Roy: "option a")
2. **A run carries a profile id: add the field, contract may change.**
   `RunSummary` / `RunDetail` gain an optional `profile_id`. (Roy: "add; may move contract")
3. **Run list: full-mask** — filter out unbound runs. (Roy: "full-mask")
4. **Golden digest: honest re-pin with a recorded drift line (option a).** The
   full-mask cut moves the read-plane wire output; land it, let the digest move to its
   new value, record the drift line in the commit + evidence. Precedent:
   `test_contracts.py:43` "the wire changed (Roy authorized)". (Roy: "Q1 a")
5. **Demo: fix it — emit `profile_bound` so the showcase stays alive.** Amend
   `demo.py` so the demo corpus binds its runs; the dashboard is not shipped dark.
   (Roy: "Q4 demo fix")
6. **SKILL.md: make the import step unconditional — reuse = re-import.** The
   skill must state that even when reusing a past profile, the agent runs
   `argus import-profile` (so the run binds). Touches the pinned SKILL.md, but
   additively (Q3 already added a section without moving the pins). (Roy:
   "Q5 yes")

## What's left to the builder (settled in the plan, not by Roy)

- The exact `profile_bound` payload schema (the profile id, and whether anything
  else on the event trace is needed).
- The `run_profile_bind` table schema + read API (one Profile : many runs; a run
  binds at most one Profile).
- Which collector hook emits it — `pre_tool_call` (file already on disk, simpler)
  vs `post_tool_call` (after import succeeded). Decide in the plan.
- The read-plane filter mechanics in `list_runs_page` (join/anti-join on the bind
  table so unbound run_ids drop out).
- Replacing `_declared_profile()` in `run_detail` with the per-run bound Profile,
  plus a sane empty state for a direct `#/run/<id>` of a still-unbound run (the
  list hides it, but a hand-typed URL must not crash or show a fake Profile).
- Honest re-pin edits for `test_events.py` / `test_contracts.py` (additive: the
  required lists and existing vocabulary stay; only the new kind/field are added).

## Builder-check rulings (my calls, 12/13 — Roy may override)

The builder check raised 5 questions. Three are genuinely Roy's (below). Two a
sensible builder can settle, so I'm settling them here and marking them as my
call:

- **Binding-conflict law (run emits `profile_bound` for a second, *different*
  profile): FIRST-WINS.** The bind table uses `INSERT OR IGNORE` on a unique
  `run_id`. Rationale: (a) `tests/test_backend_storage.py:300` forbids `"UPDATE "`
  and `"DELETE FROM"` in the storage module, so last-wins would need `UPDATE` and
  trip a pinned red line; (b) the append-only culture treats first arrival as the
  fact; (c) the "agent revises the profile mid-run" case is rare — the forge loop
  forges once per run in practice. A second, different binding for the same run
  is therefore recorded but not applied. *(My call — first-wins.)*

- **Collector file-read visibility: CONFIRMED same-process.** The collector is a
  Hermes plugin running in the same process as the agent's tool hooks, so it sees
  the agent's filesystem; reading `<file>`'s `meta.id` at hook time is sound. The
  detection contract (which `tool_name` + which arg grammars to match — the CLI
  has several documented invocation forms) and the fallback law for
  "command matched but file unreadable/invalid" (skip → no binding → run stays
  hidden; never fabricate) are **left to the plan**, not guessed here. *(My call
  — file-read confirmed; detection contract deferred to the plan.)*

## Open decision for Roy (the golden-digest fork — the one that changes what he approved)

The design's premise "the golden digest does not move" is **false** (see the
corrected Constraint above). full-mask changes the read-plane wire output, so the
aggregate digest moves no matter what. Roy approved the approach behind the
premise that the digest stays frozen. Three honest ways out, each a different
knife-table entry:

- **(a) Honest re-pin with a recorded drift line.** The repo already has this
  precedent — `test_contracts.py:43` says "the wire changed (Roy authorized). A
  legitimate contract edit…" So: land the full-mask cut, let the digest move to its new
  value, and record the drift line in the commit + evidence. Simplest, matches
  precedent, but it moves a pin Roy was told is frozen.
- **(b) Amend the fixture to carry bindings.** Make the `sdd_home` corpus emit
  `profile_bound` so the runs stay visible. But this also moves the detail/list
  legs (the new `profile_id` key appears), and it fabricates bindings for
  synthetic runs — arguably against the absence law.
- **(c) Revise the design.** Drop full-mask (go back to greyed-out, or keep the global
  fallback), which avoids moving the digest at all — but then Q1's "no profile →
  not a development run" is no longer fully honored.

I recommend **(a)** — it's the honest, precedent-matching move; the digest is a
pin on a *demo corpus*, not on Roy's real data, and the cut is legitimate. But
this is Roy's call because he approved behind the frozen-digest premise.

## Risk note

This change touches the pinned contract. The change is **additive** (a new kind +
an optional field) and the version string is not bumped. The pin tests are
re-pinned honestly, not bypassed. The golden digest **does** move — a read-plane
consequence of full-mask (the fixture runs are all unbound, so the list legs empty
out); this is the one fork that needs Roy's ruling before the plan (see the
"Open decision for Roy" section). The event plane is unaffected (the empty-profiles
case never emits `profile_bound`).
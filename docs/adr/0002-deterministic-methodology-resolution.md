# ADR-0002 — Methodology Recognition Uses Only Decisive Evidence; No Hit = `unrecognized`

Status: Accepted (Roy ruling 2026-11-30: narrow the scope, a single
`unrecognized`)
Date: 2026-11-30

## Context

The calibration report rated Workflow Resolution "minimum viable", and assumed a
Confidence Model and Behavioral Inference would be needed. When ruling on the open
questions, Roy cut the scope in the opposite direction: "the scope should not be
this large" — since there are only N adapters, recognition should rest on decisive
evidence alone; the interactive recognition path of "agent asks the user" was also
evaluated.

## Decision

1. A run is marked with a methodology on **only two kinds of evidence**:
   - `fingerprint`: an adapter-defined decisive marker (e.g., superpowers'
     `superpowers:<name>` marker, `argus/adapters/superpowers.py:42`).
   - `declared`: a user declaration — declaring the methodology used at the
     integrator configuration layer, carried in with events by that runtime's
     normalizer (the declaration-channel spec belongs to the v0.0.2.1 knife).
2. All miss → the single value **`unrecognized`** (no separate `custom`; Roy
   ruled). Declaring a methodology name this installation has no adapter for still
   projects to `unrecognized`, but the declared value and its provenance are fully
   preserved in the interpretation record's `evidence[]` (ADR-0001) — data is not
   lost, not mislabeled.
3. **No confidence scores are implemented**: both the rule-scoring system and
   statistical models are excluded. Interpretation records carry only evidence
   types and provenance; "how much it resembles" is not a semantics Argus should
   invent.
4. **The "agent asks the user" approach is not adopted**: it violates the read-only
   observation boundary (ROADMAP principle 6), works only for live (historical
   replay cannot go back and ask), and Argus is agent-agnostic, holding no runtime's
   conversation loop. The need is met without interaction via the `declared`
   channel.
5. "Loading/declaring a skill" is separated from "following that methodology":
   fingerprint/declared evidence supports **Workflow Resolution (identity
   recognition)** and constitutes no compliance judgment; compliance belongs to
   Methodology Interpretation's stage/transition mapping, specified in a separate
   file (v0.0.2.1 knife).
6. **Judgment must not rely on truncated text alone**: fingerprint matching must be
   able to obtain the full text (looking the raw store back up via
   `source.raw_ref`). The current goal 500-character truncation
   (`argus/runtimes/hermes.py:470`) is a known misjudgment source (marker landing
   after 500 chars → mislabeled unrecognized); the implementation fix is listed for
   v0.0.3 (an existing debt of integration-contract §4; this ADR promotes it to a
   contract rule).

## Alternatives

- Rule-scored confidence (the original report's option a) — Roy: still inventing a
  semantics layer without evidentiary support; deferred until there is empirical
  demand for behavioral recognition, then reopen the ADR.
- Statistical/model inference — a black box violates the Evidence-Based principle;
  vetoed outright.
- Splitting `custom` from `unrecognized` — one more word but no new information
  (the declared value is already in evidence); Roy ruled a single value.

## Consequences

- The v0.0.2.1 Detection/Resolution contract thins: no signals weight table, no
  state machine, only evidence types and matching discipline.
- The basis for the frontend's per-methodology dedicated presentation = the
  interpretation record's `methodology` value (profile field see ADR-0003);
  `unrecognized` always goes through the general Run/Event view (principle 9
  unchanged).
- The judgment boundary of "is it software development" (Workflow Detection)
  remains open — this ADR only defines "which methodology"; non-development runs
  per Roy's directive: displayed as usual + annotated "no development activity
  observed"; the annotation mechanism belongs to the v0.0.2.1 contract scope.

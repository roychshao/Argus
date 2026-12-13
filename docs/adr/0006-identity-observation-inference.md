# ADR-0006 — Three-Plane Method: Codified Identity / Observation / Inference Boundaries

Status: **Accepted** (approved by owner Roy's six rulings of 2026-12-06, verbatim
file: `docs/instructions/2026-12-06-v009-owner-decisions.txt`; the per-item ruling
status of open questions Q1–Q6 is at the end of this file — this file remains the
design basis for future versions and occupies no committed version's scope)
Date: 2026-12-06 (Accepted 2026-12-06)
Depends: ADR-0001 (interpretation layer vs fact stream separation), ADR-0002
(recognition uses only decisive evidence), ADR-0003 (methodology open string +
presentation-profile field debt), ADR-0005 (keep Deterministic Rules)
Source: `.superpowers/research-methodology-profiles/report-draft.md` (the owner has
adopted its backbone; this ADR codifies its §§3, 4, 8);
`contracts/semantic-pipeline.md` §10/§15/§16/§17/§18; `docs/architecture.md` §2
pipeline table; the owner six-rulings verbatim file:
`docs/instructions/2026-12-06-v009-owner-decisions.txt` (the legal basis for
Accepted).

## Context

Argus's law has in fact already grown three planes, but the boundaries were never
codified:

1. **Identity plane** (ADR-0002): the assignment of the `methodology` field comes
   only from the two decisive evidence kinds `fingerprint ∪ declared`; all miss →
   the single value `unrecognized`; no confidence is implemented.
2. **Observation plane** (§Derivation / §Evidence-Grounding / §Task-Hierarchy /
   §Rework): steps, verification_hints, sdd_evidence, tasks, rework, recognition
   are all read-time derived fields — orthogonal to `methodology`, not entered
   into storage, not part of the revision comparison tuple.
3. **Inference plane**: confidence, behavior classification, "does it look like
   TDD" — empirically vetoed by ADR-0002 ruling 3 and ADR-0005 (rules 360/360, kev
   matrix `✓✗`=0: within the rule corpus the model adds nothing).

The tension is pried open by "**methodologies with no dedicated
skill/plugin/artifact**": their runtimes emit no fingerprint and integrators
usually do not declare either, so they **can never enter the identity plane** (this
is the correct judgment); but if the observation face is also bound to identity
(the §15 current gate "scan only when methodology resolves to a registered name"),
they are effectively locked out entirely — while §11/§15/§16 prove the observation
face should always have been an independent gate. There is also one debt: the
"presentation-profile field" declared by ADR-0003 ruling 5 has zero implementation
to date, and adding one methodology actually requires touching data scattered
across five places (see `docs/architecture/methodology-migration.md`).

## Decision

This ADR takes the "Three-Plane Method" as the codified boundary (already adopted
by the owner's six rulings; the common superior of contract and code):

1. **Identity plane** — the single answer to "what methodology is a run":
   - The carrier of the `methodology` field's assignment is **only**
     `fingerprint ∪ declared` (ADR-0002 unchanged); the `evidence[].type` value
     domain **keeps two types**.
   - **A grammar hit never constitutes identity evidence; behavioral similarity
     never constitutes identity evidence.** If either wants to be "conveniently"
     wired into the identity field, it violates this law (red line; the R-9 pin see
     research report §7.2).
   - If it cannot be resolved, honestly stay `unrecognized` — no guessing, no
     mislabeling, no data loss.
2. **Observation plane** — the presentation of "what was observed in the fact
   stream":
   - A verbatim hit of registered grammar × event bytes goes on screen, **decoupled
     from identity-resolution state** (`observation_gate: grammar_scoped`, clause in
     `contracts/semantic-pipeline.md` §18).
   - Existing superpowers-family fields adopt `identity_scoped` — the status quo is
     frozen; this law is purely additive.
   - Carriage remains the read-time derived-field family: not entered into storage,
     not part of the revision comparison tuple, replay-deterministic, absence = the
     field is entirely absent (iron law 2).
3. **Inference plane** — permanently closed:
   - Any "multi-signal weighting → looks like TDD / looks like SDD" mechanism must
     not restart before the ADR-0005 trigger conditions hold.
   - The revision chain is **the history of interpretation** (which version
     re-judged on what evidence), **never fed back into identity judgment** — it is
     the record face, not an evidence source.
4. **The ruling line in one sentence** (research report §8, adopted verbatim):
   *recognition does not infer, presentation does not issue identity. Whether a
   line of data may go on screen depends on whether it is a verbatim hit of
   "registered grammar × observed bytes"; whether a line of data may change
   `methodology` depends on whether it is fingerprint/declared. The two questions
   are always answered with different fields, different gates.*
5. The **Methodology Evidence Profile** is the single registration unit for all
   descriptive data of one methodology (pure data + pure matcher; it makes no
   judgments, judges read it) — spec in
   `docs/architecture/methodology-evidence-profile.md`, current-state inventory and
   migration path in `docs/architecture/methodology-migration.md`.

## Alternatives (vetoed options + reasons)

- **Promoting grammar to a third identity evidence** (grammar-resolved
  recognition) — vetoed, three reasons:
  1. **Semantic error**: "having a spec file" ≠ "using SDD". Observing
     `.kiro/specs/`-style file-landed files, the fact stream cannot distinguish
     "deliberate SDD" from "happens to have files"; reading it as identity is
     exactly the step ADR-0002 ruling 5 forbids (the same line as "loading/
     declaring a skill" ≠ "following that methodology").
  2. **Cascading destruction**: the `ambiguous` judgment must be rewritten (grammar overlap
     is far more common than marker overlap); the declared channel's "declaration
     is identity" dual-channel symmetry breaks.
  3. **Law degradation**: once the identity field carries such information,
     principle 9 (no mislabeling) and iron law 2 (absence creates no values) start
     to leak. In the decoupled scheme this ambiguity need not be resolved — the
     observation field only states "files exist", and the reader knows for
     themselves what it means.
- **Rule-scored confidence / statistical models** — vetoed twice by ADR-0002
  ruling 3 and ADR-0005; not restarted.
- **The Observation plane keeps the identity gate and refuses to let go** (the
  status-quo extension) — external methodology grammar is registered in vain, all
  folded into the single path "must declare first to have observation"; it re-welds
  shut the "two gates were always separate" proven by §11/§15/§16. Vetoed (Q2
  already approved by owner ruling 2: grammar_scoped is not restricted by
  identity-confirmation state).
- **The observed side holds its own manifest** (A2A Agent Card-style
  self-assertion) — assertions constitute no judgment (ADR-0002 ruling 5, §15
  owner law); the profile must be **observer-side registry data** (same positioning
  as the `EVIDENCE_METHODOLOGIES` seam). Vetoed: held by the agent side.
- **One big adapter class taking over all judgments** — violates the auditability
  of pure data + decisive law (the proven discipline of R15 placement law); the
  profile is data, judges read it, nothing moves into it.

## Consequences

- This knife is docs-only: touches no .py/.ts/.tsx/.json/.yaml, occupies no v0.0.9
  scope; §18 is a **pure append** to contracts/semantic-pipeline.md (§§1–17
  byte-level untouched, anchor tests as proof).
- The Three-Plane Method is adopted (ruling 3: unified registration unit);
  ADR-0003 ruling 5's presentation-profile field is implemented by consolidation
  into the profile `meta` block (the Q3 main question is ruled; the
  acceptance-registration form of "frontend hard-code removal" is a residual open
  item, see `docs/architecture/methodology-migration.md` §6 Q3); vocabulary
  scattered across five places is consolidated in phases per
  `docs/architecture/methodology-migration.md`, any phase can stop independently,
  stopping breaks no contract (fields all optional, profile absent = old behavior).
- The honest form of "a methodology with no dedicated skill/plugin" is fixed:
  identity stays `unrecognized` (correct), the observation face goes on screen per
  registered grammar, as-is — **this is honesty, not contradiction**.
- The Inference plane is reconfirmed permanently absent until the ADR-0005 trigger
  conditions hold; grammar_scoped observation is precisely the continuing action of
  "writing the law exhaustively", same direction as trigger condition 3 (data
  growing beyond the law's coverage).

## Open questions → owner rulings (Roy, 2026-12-06, verbatim file: `docs/instructions/2026-12-06-v009-owner-decisions.txt`)

The owner's six rulings verbatim (quoted word for word):

> 1. "Identity: accept only Deterministic Fingerprint or Explicit Declaration."
> 2. "Observation: allow "grammar_scoped", not restricted by whether Identity is confirmed."
> 3. "Profile: adopt the unified registration unit; blocks modular, optional, independently versioned."
> 4. "Grammar Conflict: multiple profiles may render in parallel; keep provenance; no automatic arbitration."
> 5. "UI: clearly separate Methodology Identity from Observed Engineering Evidence; never present partial evidence as methodology-conformance success."
> 6. "External Profile: prioritize researching SDD methodologies with actually obtainable data; evaluate Spec Kit and OpenSpec; do not fabricate evidence."

**Question→ruling mapping table** (Q&A cross-reference for audit traceability; note
the Q numbers and ruling numbers do not map monotonically):

| Open question | Ruling | Ruling conclusion |
|---|---|---|
| Q1 (contract) | Ruling 1 | Ruled — the identity carrier is only fingerprint ∪ declaration; grammar does not enter the identity plane (the two-type law freeze holds) |
| Q2 (gate) | Ruling 2 | Ruled — `grammar_scoped` approved, and explicitly not restricted by identity-confirmation state (§18 clause adopted) |
| Q3 (debt) | Ruling 3 | Main question ruled — unified registration unit adopted, blocks modular, optionally absent, each independently versioned (the profile `meta` block is the legitimate form of the presentation-profile field); **residual still open**: the registration form of "frontend hard-code removal registered as a P3 acceptance item" — ruling 3 only fixed the profile shape, did not name the acceptance-item registration carrier |
| Q5 (conflict law) | Ruling 4 | Ruled — multi-profile parallel rendering + keep provenance + zero automatic arbitration (no observation-face `ambiguous` aggregate state introduced) |
| Q4 (wording) | Ruling 5 | Ruled (principle level) — identity and observation evidence clearly separated into fields, partial evidence must never be presented as methodology-conformance success; concrete strings belong to presentation-layer convention, finalized in the P3 implementation knife under ruling 5's constraint |
| Q6 (first launch) | Ruling 6 | Ruled (method level) — the first launch switches to data-driven: evaluate Spec Kit and OpenSpec by "actually obtainable data", do not fabricate evidence; the first-draft evaluation is in `docs/architecture/methodology-evidence-profile.md` §8, **the final decision on the P2 first launch still awaits the owner's endorsement of that evaluation** |

Per-item original questions (original text kept for traceability):

1. **Q1 (contract)**: is the `evidence[].type` two-type law explicitly frozen as
   exclusive to the identity plane (refusing grammar as a third type)? — the
   research report strongly recommends "yes" (§8 rule 1). **→ Ruled: yes (ruling 1)**
2. **Q2 (gate)**: is the §18 amendment `observation_gate=grammar_scoped` approved
   into law? (If not approved, Path B folds entirely into Path A: external
   methodologies must declare first to have observation fields.) **→ Ruled:
   approved (ruling 2); widening the code gate is a future code knife, see
   `docs/architecture/methodology-migration.md` §7 conflict list (a)**
3. **Q3 (debt)**: ADR-0003's presentation-profile field still has zero
   implementation — should the profile `meta` block be its only legitimate form,
   and register "frontend hard-code removal" as a P3 acceptance item? **→ Main
   question ruled (ruling 3); the acceptance-item registration form remains open
   (migration §6 Q3 residual)**
4. **Q4 (wording)**: with the dual state `unrecognized` ∧ observation field
   present on the same screen, how should the UI main copy be written so it does
   not imply "identity failure = data failure"? (Under the §10 "UI wording is not
   contract" clause this is a presentation-layer decision, but worth establishing a
   convention first.) **→ Principle ruled (ruling 5); strings belong to the P3
   presentation layer**
5. **Q5 (conflict law)**: when two grammar-only profiles hit the same bytes,
   should the observation face have an `ambiguous`-like aggregate state, or always
   rely solely on provenance side-by-side? **→ Ruled: provenance side-by-side, zero
   arbitration (ruling 4)**
6. **Q6 (first launch)**: who is P2's first external profile — Kiro-style SDD
   (research-report demo), GitHub Spec Kit (`.specify/` grammar), or one that
   actually appears in the owner's own workflow? **→ Method ruled (ruling 6); the
   decision awaits evaluation endorsement (profile file §8)**

## Links

- Research report (the source material of this ADR):
  `.superpowers/research-methodology-profiles/report-draft.md` (workspace file, not
  in git)
- Contract append: `contracts/semantic-pipeline.md` §18 (the clause content is
  already approved by ruling 2; formalizing the file-header "PROPOSED / pending Q2"
  annotation belongs to a later contract knife; this docs knife, per zero-diff
  discipline, did not touch it)
- Spec: `docs/architecture/methodology-evidence-profile.md`; inventory:
  `docs/architecture/methodology-migration.md`
- Predecessors: ADR-0002 (decisive evidence), ADR-0003 rulings 1+5, ADR-0005
  (the Inference-plane empirical boundary)
- The owner six-rulings verbatim file (the basis for Accepted):
  `docs/instructions/2026-12-06-v009-owner-decisions.txt`
- Ruling vs current-architecture conflict list:
  `docs/architecture/methodology-migration.md` §7; Spec Kit / OpenSpec
  data-availability evaluation:
  `docs/architecture/methodology-evidence-profile.md` §8

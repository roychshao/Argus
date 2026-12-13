# Argus — Architecture Decision Records (ADR)

One decision per file. Format: Context (problem and constraints) → Decision (what
was decided) → Alternatives (vetoed options + reasons) → Consequences (follow-on
impacts and compatibility).
Status: `Accepted` (Roy approved) / `Proposed` (pending approval).

| # | Decision | Status |
|---|---|---|
| [0000](0000-codify-historical-decisions.md) | Codifying existing scattered decisions (index) | Accepted (ratified) |
| [0001](0001-interpretation-layer-separation.md) | Interpretation layer vs fact stream separation | Accepted (Roy ruling 2026-11-30, A) |
| [0002](0002-deterministic-methodology-resolution.md) | Methodology recognition uses only decisive evidence; no hit = unrecognized | Accepted (Roy 2026-11-30) |
| [0003](0003-open-methodology-field-and-taxonomy-placement.md) | methodology field opening + stage_marker retirement + Activity Taxonomy placement | Proposed (implemented inside the v0.0.2.1 knife) |
| [0004](0004-schema-versioning-via-capabilities.md) | Contract versioning via capabilities negotiation, no schema_version field | Proposed (implemented inside the v0.0.2.1 knife) |
| [0005](0005-system-one-decision-model-evaluation.md) | System-One decision-model evaluation: keep Deterministic Rules, do not integrate Kev for now | Rejected-for-now (Kev integration) / decision = keep rules, pending Roy's approval |
| [0006](0006-identity-observation-inference.md) | Three-plane method: codified Identity / Observation / Inference boundaries | Proposed (pending Roy's ruling, open questions Q1–Q6) |

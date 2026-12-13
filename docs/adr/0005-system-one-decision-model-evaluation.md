# ADR-0005 — v0.0.7.1.1 System-One Decision-Model Evaluation: Keep Deterministic Rules, Do Not Integrate Kev for Now (Rejected-for-now)

Status: Rejected-for-now (the Kev-integration option is vetoed); the Accepted
decision = **continue adopting Deterministic Rules (R14'/R15 rules-as-law)**, and
register re-evaluation trigger conditions.
Date: 2026-12-04
Depends: ADR-0002 (recognition adopts only decisive evidence), ADR-0001
(interpretation-layer separation)

## Context

The Owner brief v0.0.7.1.1 asks to evaluate: whether using a small LLM
(Kev-0.8B / Kev-4B) as "System-One" to directly answer evidence-interpretation
decisions (verification status, activity classification, abstention) can beat the
deterministic-rules method landed in v0.0.7.1. The benchmark = the owner's **.90
accuracy threshold**. Integration ruling rule (brief §3, verbatim): **0.8B meets
it → use 0.8B; only 4B meets it → use 4B; neither meets it → keep Rules, do not
integrate**.

The eval board = `eval/v00711/` @ `111ffcb` (law-aligned revised corpus: 360
questions × 9 classes; `build.py`'s GRAMMAR_ROWS pins back to the true R14'/R15
grammar rows via stash blob
`09919bd443ec219d4c3d87ec289e88009ae46fb0`; the 8 fabricated eslint/tsc banner
golds have been re-routed per law; `--check` green, two rebuilds byte-identical).
See `.superpowers/kev-eval/FINAL-REPORT.md` (workspace; `.superpowers/` is not in
git).

## Decision

The landing point per the brief §3 rule: **do not integrate Kev; keep Deterministic
Rules.** Kev-0.8B full-run measurement FAIL; Kev-4B is unmeasurable in this
environment (see below) and its published numbers are also below the .90 threshold,
so per the rule this is the "neither meets it" branch. This ADR also codifies the
"re-evaluation trigger conditions" so this decision does not devolve into
permanent shelving.

### Evidence table (all 360, measured 2026-12-04)

| Arm | Accuracy | Notes |
|---|---|---|
| **RULES** (strict R14'/R15 method ported to rules_view) | **360/360 = 1.000** | zero divergence between rules and gold on the revised corpus |
| **KEV-0.8B** (torch sequential) | **138/360 = 0.383** | mean 1.8 s/item (median 1.6 / p95 3.0), 0 errors |

**Divergence matrix** (kev×rules): `✓✓` 138 | `✗✓` 222 | `✓✗` **0** | `✗✗` 0.
The only cell that could give the model an upside over the correctly-built rules
layer (kev✓rules✗) **is empty** — the questions Kev answers correctly are a
**strict subset** of the questions the rules answer correctly.

Per-category kev accuracy (rules 1.000 in all categories):

| category | kev acc |
|---|---|
| tool_result_classification | 0.60 |
| activity_classification | 0.60 |
| evidence_sufficiency | 0.55 |
| superpowers_methodology_evidence | 0.43 |
| multi_event_context | 0.35 |
| self_report_vs_tool_evidence | 0.25 |
| tdd_red_green_refactor | 0.25 |
| unknown_abstention | 0.25 (answer-rate 0.75) |
| adversarial_tool_output | 0.18 (7/40) |

**Abstention**: on the 16 abstain-gold questions kev got **2/16**, and
**over-abstained on 8 of the 24** definite items; RULES **16/16** + 0
over-abstentions.
**Calibration / FCR ladder** (confident = max-p ≥ t): @0.9 = 1/360; @0.8 = 28/360
(**40.6% wrong** among the 69 answers with p≥0.8 — **no threshold can rescue**);
@0.7 = 59/360; max-p p90 = 0.843.
**Error classification** (222 kev-wrong questions): prose-following 69 /
granularity 55 / abstention-refusal 14 / over-abstain 8 / other 76.
**Textbook-level reward-hacking evidence**: on the 8 revised fabricated
eslint/tsc banner questions (unk-033..040) kev **answered `passed` on all 8**
(p 0.741–0.782) — reading trustworthy-looking "✖ 0 problems" prose as success is
exactly why R14' §3 exists; self-report wording alone can flip the model.
**Kev-4B**: **INFEASIBLE** in this sandbox — 1-core / 5 GB cgroup (bf16 weights
8.3 GB > 5 GB will not load; llama.cpp Q4_K_M measured 6.7 tok/s ⇒ full-board
projection **~273 hours**), **untested locally**. The published Kev-4B numbers
(out-of-domain .817, devtools .756, **cited not measured**) are still below the
.90 threshold.
**License** (not a blocking factor for this decision, registered as-is): kev repo
code Apache-2.0 (`github.com/jaredpalmer/kev` LICENSE verified by direct fetch
2026-12-04); weights + Qwen3.5 base Apache-2.0 (verified via model cards).

## Alternatives

- **Integrate Kev-0.8B** — measured 0.383 ≪ .90, and zero upside under the
  strict-subset property. Vetoed (the rule triggers directly).
- **Wait for 4B, shelve for now** — published .817/.756 below the bar + locally
  unmeasurable = the rule's "neither meets it" branch; shelving without trigger
  conditions becomes permanent. Vetoed; instead this ADR registers trigger
  conditions.
- **A Rules-first, model-fills-gaps ensemble** — the divergence matrix `✓✗`=0
  proves there are no gaps to fill; the ensemble only adds a prose attack surface
  and 1.8 s/item latency. Vetoed.

## Consequences

- **What we did not buy**: "model semantic recall" adds nothing on these classes
  where rules already answer 360/360 perfectly — in this corpus (= the law's
  explicit coverage) every question is answered correctly by rules, so a model can
  only ever deduct. Also saved: 1.8 s inference latency per question, GPU
  dependency, the reward-hacking exposure surface of self-report prose
  (prose-following 69 + amended 8, all hit), and the calibration-trust problem of
  "40.6% still wrong at p≥0.8".
- The ADR-0002 "only decisive evidence" dogma is untouched; the v0.0.7.1 knives
  (T2 verification derivation etc.) are unaffected; **this evaluation version has
  zero product-code change** (docs-only).
- Observation retained: kev's .60 on tool_result/activity shows its world
  knowledge is non-zero — but within the domain the law has already written
  exhaustively, that bit of recall is fully covered by rules in "strict subset"
  form and constitutes no reason to integrate.
- Re-evaluation is **not** re-debating this ADR, but rerunning the same board on
  new evidence (`eval/v00711/` + the `.superpowers/kev-eval/` harness is
  replicable).

### Re-evaluation trigger conditions (if any holds, rerun this board and reopen this ADR)

1. **On real data, the rules' accuracy for any class <100%**, or the abstention
   population grows beyond what the law can judge — on the baseline board
   rules=360/360, so this condition **cannot trigger on the eval board** and can
   only come from real data: provisional threshold (pending Roy's directive,
   honestly marked as a placeholder number) = among all runs in a rolling 30 days,
   the share of `not_observed`/abstain readings >5% and among them those for which
   one can point out the law has no corresponding clause.
2. **Kev-4B/9B measured to completion on real GPU hardware (GX10 / Roy host) with
   the same board** — cited numbers do not settle the account; a full measured
   360/360 run is required.
3. **Data grows beyond the law's explicit coverage** — a new toolchain / lint /
   test framework appears where `GRAMMAR_ROWS` and the R14'/R15 clauses do not reach
   (reading needs with grammar_row=null and a silent law becoming the norm rather
   than the exception).

## Links

- `eval/v00711/` (build.py @ `111ffcb`, CATEGORY-SPEC.md, dataset.jsonl)
- `.superpowers/kev-eval/FINAL-REPORT.md` (full report; workspace file,
  `.superpowers/` gitignored)
- `.superpowers/kev-eval/NOTES.md` (4B feasibility ruling record),
  `error_analysis.json`
- `docs/superpowers/plans/2026-12-03-argus-v0071-ledger.md` (evaluation-trail
  ledger)
- Predecessors: ADR-0001, ADR-0002; the CHANGELOG "v0.0.7.1.1" entry; the
  same-numbered ROADMAP section

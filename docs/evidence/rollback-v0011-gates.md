# v0.0.11 Skill Observability rollback — gate log

- Date: 2026-12-10 (CST). Branch `v0.0.10`.
- Baseline (owner instruction): commit `fb9732b` = v0.0.10.x.
- Pre-state: HEAD `ba2fbe1`, clean tree, 67 commits / 272 files since baseline.

## Method (non-destructive, reviewable)
1. Ancestry check: `git merge-base --is-ancestor fb9732b HEAD` → true.
2. Scope audit: all 67 commits + per-file diff sweep of the 60 non-evidence
   files are v0.0.11 Skill Observability work; ZERO independent changes
   (per instruction: nothing to escalate for confirmation).
3. `git read-tree -mu fb9732b` → index+worktree == baseline tree.
   Verified pre-commit: `git diff fb9732b` = 0 bytes.
4. Rollback commit `f7b0341` (tree byte-identical to `fb9732b`;
   diff vs `ba2fbe1` = +138/-40,291, exact mirror of the v0.0.11 delta).
5. No reset / no rebase / no history rewrite / no tag (per instruction).

## Gates (committed-state rerun law)
| gate | result |
|---|---|
| pytest full board @ HEAD=f7b0341 | 1236 passed, 0 failed (2:08) |
| vitest (web) @ HEAD=f7b0341 | 1003 passed |
| golden legs | included in board, green (pre-flip digest pins restored) |
| redline sentinel (commit-comparison) | green at committed state; the single pre-commit RED (HEAD still v0.0.11 tip) is the expected artifact documented by the 12/09 law |

## Artifacts
- Report: `artifacts/argus-delivery/rollback-v0011-skill-observability-report.md` (+ PDF)
- Phase 2+ research deliveries: `artifacts/argus-delivery/` (db-scan 1..5,
  decision-branch-inventory.md, system1-decision-engine-architecture.md,
  gb-v1-benchmark-design.md, kev-gb/)

This commit is docs/evidence only: zero bytes under `argus/`, `web/`,
`tests/`, `contracts/`, `collector/`.

Co-authored-by: Hermes Agent <noreply@nousresearch.com>

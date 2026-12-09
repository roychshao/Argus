# docs/evidence/v011-bladeA — Blade-A FINAL EXECUTION-PACKAGE (prepared ONLY, NOTHING applied)

Scratch re-derivation + full validation of the illumination (gate-2 flip)
blade AT THE MOVED TIP `f461bf8` (Blade-B executed @ 9299108, L2 landed @
c6e76a8). Mainline untouched: `argus/skill_def.py:112` == `False`,
`contracts/argus.openapi.yaml` == bafec670… (zero openapi bytes in this
blade), `argus/deviations.py` == 522b190d… (c6e76a8 state), no tag. Every
run below lives in a scratch worktree @ f461bf8 (validation commit
25fa691 + revert 1948080 INSIDE scratch only); the worktree was removed
after capture. **scratch != execution authorization.**

| file | content |
|---|---|
| `flip-diff-at-tip.txt` | the REAL re-derived Blade-A diff @ f461bf8 (7 files, +81/-15): flag line + 9 re-key legs + NEW ledger pair (`docs/evidence/v011-repin/golden/manifest.json` sha == 7a6934da0edf01fe… + `GOLDEN.sha256` == dc2e08dd…). Code hunks BYTE-IDENTICAL to `v011-repin/atomic/diff-flip-blade.txt` — sole delta = the zcar section's pre-image blob hash (a82fb6a→21fffe4, the L2 R6-amendment, OUTSIDE every flip hunk) |
| `red-names.txt` | FLIP-RED INVENTORY re-capture: flag-only board = exactly **9 red** (former 25 minus the 16 appendix-driven legs cleared by Blade-B) == roster #17–#25, zero new red; all 9 dispositioned in the plan §1.3/§2[D] |
| `board-flip-only-red-inventory.txt` | full pytest log, flag flipped WITHOUT re-keys: 9F+1553P+3S+1X — includes the L2 six legs GREEN under flip (step-back dormancy, second independent proof) |
| `board-precommit-flip-applied.txt` | scratch board BEFORE the validation commit: 1562P+3S+1X, 0F; nameset == tip nameset (1566, diff empty) |
| `board-postcommit-flip-applied.txt` | **committed-state protocol** board (scratch commit 25fa691): 1562P+3S+1X, 0F — R6 sentinel green with ZERO new amendment (flip touches no red-line path) |
| `board-rollback-revert.txt` | ROLLBACK RUN: `git revert` of the flip commit → 1562P+3S+1X, 0F; golden aggregate back `040c9591…` with 44 dumps `diff -rq` EMPTY vs tip face; flag False, ledger files gone, openapi/deviations.py never moved |
| `successor-table.txt` | 44-leg ledger successor table: 5 NEW digests (trap 578d9d33… / famA bf163778… / famB 84577cb0… / famC 59bdf4f6… / famE 70129682… — all BYTE-HITS on the owner-reviewed values, live harness ×2), 39 KEEP rows (incl. famD 7dbbe58f… zero-diff), AGGREGATE row 040c9591… → dc2e08dd… HIT |
| `names-tip.txt` | baseline nameset @ f461bf8 (1566 ids) — flip changes ZERO ids (re-keys are byte-stable names) |

Key verdicts (plan §2): [A] five pins byte-hit at the moved tip —
aggregate preview value HIT a fourth independent time, NO pin adjustment
needed; [B] L2 dormancy PROVEN under flip (changed-file set == exactly
skill_contracts insertion: strip-the-key byte-equality on all 5 changed
dumps; zero null `contract_sha` on the lit face; 6 RunDetail dumps 0
schema violations against the applied Appendix A); [C] dual-state boards
green; [D] red set 25→9 exactly as Blade-B predicted; [F] single-revert
rollback complete byte-wise.

STOP conditions (plan §6): none hit.

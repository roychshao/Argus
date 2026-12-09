# docs/evidence/v011-repin/atomic — RE-PIN atomic-application knife (PROPOSAL ONLY)

Scratch mechanical verification for the ATOMIC-APPLICATION blade (plan
`docs/superpowers/plans/2026-12-09-repin-atomic-application.md`). Mainline
pins UNTOUCHED: `argus/skill_def.py:112` still `False`, zero digest applied,
zero OpenAPI applied, no tag, no gate-2 illumination — every run below lives
in a scratch worktree @ 22cf642 with UNCOMMITTED flips, reverted and removed
after capture. NOTHING APPLIED; everything here is EVIDENCE FOR OWNER REVIEW.

| file | content |
|---|---|
| `scratch-verification.txt` | the full run log: cross-capture ledger re-verify, harness BEFORE @ tip, assumption-check variants A/B/C, golden AFTER x2 (aggregate `dc2e08dd…`, ledger byte-== leg-captures), rollback proof, atomicity greps, hygiene |
| `diff-flip-blade.txt` | the REAL scratch diff of the illumination (flip) blade — 5 files: `argus/skill_def.py` flag line + 4 flag-pin asserts + 5 test re-key legs (#18 #20 #21 #22-both-faces #24 #25) |
| `diff-appendix-application-blade.txt` | the REAL scratch diff of the OpenAPI 附錄 A application — `contracts/argus.openapi.yaml` (+98/-0, incl. the §2 required-list amendment) + sentinel re-pin + component-roster join + the 2 appendix-surface legs re-keyed |
| `ledger-after-application.json` | 44-leg digest ledger in the applied state — sha256 == `7a6934da0edf01fe…`, byte-identical to all five leg captures' after-ledgers |
| `GOLDEN-after-application.sha256` | the new aggregate line: `dc2e08dd4b916ba9b9048fc2e8a00bd52565ee719406153e699323dd1ba7d027` (`040c9591…` -> this, only once all five legs + flag land) |
| `skillid-required-asdrafted-failure.txt` | THE MATERIAL FINDING, verbatim: 附錄 A applied EXACTLY as drafted leaves 7 legs red — `'skill_id' is a required property` vs the shipped never-fabricate row-shaping law (`argus/skill_def.py:123-143`, `:221-224`; markers-only corpora e.g. `tests/test_v0071_relations.py:117-121`). Requires an owner ruling either way; no suppression option is legal |

| file | bytes | sha256 (16) |
|---|---|---|
| `scratch-verification.txt` | 10809 | `a84638140ee0c4a9` |
| `diff-flip-blade.txt` | 8348 | `3de94a07b99fbe56` |
| `diff-appendix-application-blade.txt` | 10668 | `75f2f49d30da9b5b` |
| `ledger-after-application.json` | 3916 | `7a6934da0edf01fe` — its OWN hash equals the five leg captures' after-ledger hash: the applied ledger is that byte-identical file |
| `GOLDEN-after-application.sha256` | 65 | `814aa1fe0c26e77b` (content = the aggregate `dc2e08dd4b916ba9…`) |
| `skillid-required-asdrafted-failure.txt` | 19676 | `8a6dcb042548364e` |

Do not trust prose, trust the hashes.

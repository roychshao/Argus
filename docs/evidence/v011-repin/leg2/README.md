# docs/evidence/v011-repin/leg2 — RE-PIN leg-2 submission package (PROPOSAL ONLY)

Leg 2 = `run-v0081-famA` (canonical roster order — leg-1 plan §1; the
superpowers family-A run face: 3 skill_view loads, seq1 writing-plans /
seq2 subagent-driven-development / seq3 test-driven-development).
Mainline pins UNTOUCHED: NO digest applied, NO flip committed. Capture
base 61d2e80 (== tip bf84f30 on all code paths), scratch worktree, gate-2
flipped in-file UNCOMMITTED for observation, then REVERTED (scratch tree
zero-diff vs base at capture end). Fresh re-run — leg-1's capture reused
ONLY as cross-check target (see determinism-verification §6); ALL bytes
here were produced in this knife.

| file | content |
|---|---|
| `leg2-before.wire.json` | the pinned famA leg bytes (digest `d8e3bcf7…`, == rev2 ledger) |
| `leg2-after.wire.json` | same leg under the flip (digest `bf163778…` — fresh-run confirmation of leg-1 §4 preview) — the bytes the owner approves |
| `leg2-second-path.wire.json` | independent no-HTTP direct-door dump, byte-identical to after |
| `leg2-wire-diff.txt` | exact wire delta (pure insertion +387 B), 3-row table, per-field provenance cites, **contract_sha = honest ABSENCE + dispatch-premise flag**, raw-hop probe pointer |
| `rawhop-probe.txt` | design-time throwaway PROBE (not leg bytes): raw:// one-hop chain closes in production — wire `contract_sha256` == independently computed sha256 of real fixture SKILL.md files, 3/3 |
| `manifest-before-44legs.json` | 44-leg digest ledger BEFORE (fresh; values 44/44 == rev2 leg_manifest) |
| `manifest-after-44legs.json` | 44-leg digest ledger AFTER (byte-identical to leg-1's — independent reproduction) |
| `full-dump-diff.txt` | before-vs-after verdict + status table over the OTHER 43 legs (38 unmoved + 4 other moving leg identities; famD re-verified zero diff) |
| `determinism-verification.txt` | harness x2 both states, dual-path fresh-x2 byte-equality, rollback proof RUN, board @ flip nameset 1560 (25F red-naset == leg-1's, zero new family), xfail unmoved+strict, X7-A zero-diff |

| file | bytes | sha256 (16) |
|---|---|---|
| `determinism-verification.txt` | 4271 | `97e56ada1f8abfa4…` |
| `full-dump-diff.txt` | 3331 | `a6bf7119a74f99a0…` |
| `leg2-after.wire.json` | 13155 | `bf163778c9cfd7d0…` |
| `leg2-before.wire.json` | 12768 | `d8e3bcf78d199939…` |
| `leg2-second-path.wire.json` | 13155 | `bf163778c9cfd7d0…` |
| `leg2-wire-diff.txt` | 5436 | `71b47f774631ed90…` |
| `manifest-after-44legs.json` | 3916 | `7a6934da0edf01fe…` |
| `manifest-before-44legs.json` | 3916 | `43fa3fd305affb26…` |
| `rawhop-probe.txt` | 1311 | `69da9f5eee4774cd…` |

INDEX + verdicts: `docs/superpowers/plans/2026-12-09-repin-leg2.md`.

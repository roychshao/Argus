# docs/evidence/v011-repin/leg1 — RE-PIN leg-1 submission package (PROPOSAL ONLY)

Leg 1 = `run-golden-trap` (canonical roster order — see plan
`docs/superpowers/plans/2026-12-09-repin-leg1.md` §1). Mainline pins UNTOUCHED:
NO digest applied, NO flip committed. Capture base 61d2e80, scratch worktree,
gate-2 flipped in-file UNCOMMITTED for observation only.

| file | content |
|---|---|
| `leg1-before.wire.json` | the pinned leg bytes (digest 806559ad…) |
| `leg1-after.wire.json` | same leg under the flip (digest 578d9d33…) — the bytes the owner approves |
| `leg1-second-path.wire.json` | independent no-HTTP dump, byte-identical to after |
| `leg1-wire-diff.txt` | exact wire delta + field-by-field provenance cites |
| `manifest-before-44legs.json` | 44-leg digest ledger BEFORE (== rev2 leg_manifest, verified) |
| `manifest-after-44legs.json` | 44-leg digest ledger AFTER (5 moved, 39 byte-identical) |
| `full-dump-diff.txt` | before-vs-after full-dump verdict + per-leg table + famD proof |
| `flip-red-inventory.txt` | board @ flip: 25 red legs, family-mapped (legs 2-5 preview) |
| `determinism-verification.txt` | harness x2 both states, dual-path byte-equality, rollback proof, x7-A zero-diff, xfail unmoved |

| file | bytes | sha256 (16) |
|---|---|---|
| `determinism-verification.txt` | 2334 | `170cbe7a60986ea6…` |
| `flip-red-inventory.txt` | 6263 | `91ba481709d233d0…` |
| `full-dump-diff.txt` | 2416 | `0724b5d44321c9d1…` |
| `leg1-after.wire.json` | 906 | `578d9d33ebbf535e…` |
| `leg1-before.wire.json` | 780 | `806559adbba6f182…` |
| `leg1-second-path.wire.json` | 906 | `578d9d33ebbf535e…` |
| `leg1-wire-diff.txt` | 2448 | `86055d9a76417a1a…` |
| `manifest-after-44legs.json` | 3916 | `7a6934da0edf01fe…` |
| `manifest-before-44legs.json` | 3916 | `43fa3fd305affb26…` |

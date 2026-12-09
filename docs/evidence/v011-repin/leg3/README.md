# docs/evidence/v011-repin/leg3 — RE-PIN leg-3 submission package (PROPOSAL ONLY)

Leg 3 = `run-v0081-famB` (canonical roster order — leg-1 §1; the superpowers
family-B run face: the carriers-WITHOUT-promotion corpus — costume commands,
red run, the unanswered call, both append channels, path attrition, the
review-path positive face, documented negatives (fixtures README :18, builder
`build.py:174` `family_b()`) — carrying exactly ONE skill_view load: seq 1
`superpowers:executing-plans` -> wire skill_id `executing-plans`).
Mainline pins UNTOUCHED: NO digest applied, NO flip committed. Capture base
= CURRENT tip 70bdf2a (code-identical to 61d2e80: 22 changed files, 0 outside
docs/), scratch worktree, gate-2 flipped in-file UNCOMMITTED for observation,
then REVERTED (scratch tree zero-diff vs base at capture end). Fresh re-run —
leg-1/leg-2 captures reused ONLY as cross-check targets (determinism §6); ALL
bytes here were produced in this knife.

| file | content |
|---|---|
| `leg3-before.wire.json` | the pinned famB leg bytes (digest `f52f480a…`, == rev2 ledger) |
| `leg3-after.wire.json` | same leg under the flip (digest `84577cb0…` — fresh-run confirmation of leg-1 §4 AND leg-2 §4 previews) — the bytes the owner approves |
| `leg3-second-path.wire.json` | independent no-HTTP direct-door dump, byte-identical to after |
| `leg3-wire-diff.txt` | exact wire diff (pure insertion +137 B), the 1 row's EVERY field with cites, **contract_sha = honest ABSENCE + famB-specific pairing proof** (0 skill_view tool_results in the stream; name-FIFO never pops), AT-6 law grounding |
| `manifest-before-44legs.json` | 44-leg digest ledger BEFORE (fresh; 44/44 == rev2; byte-identical to leg-1/leg-2 saved before-ledgers) |
| `manifest-after-44legs.json` | 44-leg digest ledger AFTER (byte-identical to BOTH saved after-ledgers — third independent reproduction) |
| `full-dump-diff.txt` | before-vs-after verdict + status table over the OTHER 43 legs (39 unmoved + 4 other moving roster legs, famD re-verified zero diff) + cross-capture stability statement |
| `determinism-verification.txt` | harness x2 both states, dual-path fresh-x2 byte-equality, rollback proof RUN, board @ flip nameset 1560 (25F red-SET == leg-1 inventory 25/25, zero drift), xfail unmoved+strict, X7-A zero-diff |

| file | bytes | sha256 (16) |
|---|---|---|
| `determinism-verification.txt` | 4646 | `ccc15a7ff686bd60` |
| `full-dump-diff.txt` | 3505 | `88cc74af5365170d` |
| `leg3-after.wire.json` | 11707 | `84577cb0be9ccd65` |
| `leg3-before.wire.json` | 11570 | `f52f480a6117830a` |
| `leg3-second-path.wire.json` | 11707 | `84577cb0be9ccd65` |
| `leg3-wire-diff.txt` | 5107 | `ff1f0aa79b238f71` |
| `manifest-after-44legs.json` | 3916 | `7a6934da0edf01fe` |
| `manifest-before-44legs.json` | 3916 | `43fa3fd305affb26` |

INDEX + verdicts: `docs/superpowers/plans/2026-12-09-repin-leg3.md`.

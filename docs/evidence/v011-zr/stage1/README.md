# docs/evidence/v011-zr/stage1 — Z-R STAGE 1: gate-1 illumination (v0.0.11)

Knife: Z-R STAGE 1 (flag flip per the A3 flip protocol; owner ruling
12/09 — two-phase illumination, gate 1 ONLY, gate 2 factory-shut).
Base: ad87e29 (Z-CAR B1 settled; F-A1-R1 ordering constraint released).
Branch: v0.0.11-zr1 (no tag, no merge). Author: Roy, trailer
`Co-authored-by: Hermes Agent <noreply@nousresearch.com>`.

The movement in one line: `argus/deviations.py::DEVIATIONS_WIRE`
False -> True (module constant; zero code-logic edits). Everything that
still needs gate 2 — the carrier probe `carrier_available()` (untouched)
or the A1 flag `SKILL_CONTRACTS_WIRE` (still False) — stays absent.

## Files in this directory

| File | Content |
|---|---|
| `live_wire_verification.txt` | live-pipeline old-vs-new wire assertions (real doors), golden-boundary summary, pure-insertion + rollback statements |
| `new_run.pre-flip-dark.wire.json` | NEW live run (real skill_view pair + skipped step) — run_detail wire, pre-flip tree, shipped default (dark) |
| `new_run.pre-flip-flagON-inprocess.wire.json` | same run, gate 1 forced True IN-PROCESS on the pre-flip tree (lit face before the flip existed) |
| `new_run.post-flip-lit-shipped.wire.json` | same scenario, post-flip tree, shipped default — `deviations` face present per schema; `skill_contracts`/`sequences` absent |
| `new_run.post-flip-forced-dark.wire.json` | post-flip tree with the flag forced back False (rollback twin) |
| `old_excerptera.pre-flip.wire.json` / `.pre-flip-flagON.wire.json` / `.post-flip.wire.json` | OLD excerpt-era (pre-B1 writer-shape, deterministic ids) run — ALL THREE byte-equal: the flip does not stir old-run faces in any flag state |
| `rollback_proof.txt` | tested revert: the one-line flip-back executed on a live tree, prior state restored byte-for-byte |
| `flip_protocol_conformance.md` | conformance table (10 protocol rows) + the stage-1-lit vs stage-2-waiting face table |
| `zero_diff_audit.txt` | touched-files audit vs ad87e29 (red lines all zero) |
| `golden_digest.txt` | golden harness GOLDEN-SHA256 before/after + diff -r verdict + new-key grep 0 |
| `board_run_tail.txt` / `nameset_comm.txt` | gates evidence |
| `opencc_scan.txt` | added-line traditional scan |
| `capture2.py` | the capture script itself (reproducible: one process, both faces, deterministic old-run ids) |

## Gates (all on the FINAL tree, disk-TMPDIR)

| Gate | Claim | Result |
|---|---|---|
| G-board | 1546 passed + 3 skipped + 1 xfailed baseline (measured on a clean @ad87e29 snapshot worktree, 215.87s) zero-loss + 5 NEW flip legs | 1551 passed + 3 skipped + 1 xfailed; collect 1550 -> 1555, nameset comm: lost 0 / new exactly 5 (test_v011_zr_flip) |
| G-golden | 44/44, `040c9591…` byte-equal BEFORE == AFTER, diff -r empty, new keys 0 hits | PASS (golden never had skill_view per the Z-CAR audit — no drift, no STOP) |
| G-sym | 14 original | 14 passed |
| e2e trio (FULL RUN — behavior-visible knife) | backend_e2e + e2e_real_format + backend_api | 78 passed + 1 skipped (pre-existing) |
| replay ×3 | TC-7 / AT-8 shuffle-replay legs | green (inside the board) |
| web vitest | unchanged legs (gate-1 faces are backend read-only; no web diff) | NOT re-run — `git diff` shows ZERO web paths (gate table row above) |
| opencc | added lines: zero simplified-side chars | PASS (added CJK = 不/驚/動 — traditional/shared, the pre-existing `golden 不驚動 How` citation) |
| R6 audit | events/contracts/storage/ingest/sse/windows/sequences/skill_def/skill_parser/collector/web/dashboard zero diff | PASS (`zero_diff_audit.txt`) |
| LIMIT-4 | RE-PIN / X7 / coverage arms zero-touch | PASS (contracts 0 diff; `_ledger_completion_cover` still literal False + marker; b_scope scan green — legs untouched) |

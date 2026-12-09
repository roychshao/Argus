# Z-R STAGE 1 — flip-protocol conformance table (gate 1 only)

Protocol of record: `argus/deviations.py` module docstring (FLIP
PROTOCOL + FLIP LEDGER), `.superpowers/sdd-v011/a3-report.md` §Flip
protocol, `.superpowers/sdd-v011/zcar-impl-report.md` §4 (Z-R readiness:
post-B1 live pin == sha256(verbatim source) => gate 2's contract-grade
claim is name-reality aligned; F-A1-R1 ordering constraint RELEASED).

| # | Protocol requirement | Stage-1 movement | Where proved |
|---|--------------------|------------------|--------------|
| 1 | Gate 1 (`DEVIATIONS_WIRE`) flipping is legal ONLY inside knife Z-R | this knife IS Z-R stage 1 (owner ruling 12/09) — the shipped default moves False -> True in `argus/deviations.py` | one-line diff in commit; `test_gate1_ships_lit_single_surface_gate2_factory` (single-assignment scan over `argus/**.py`) |
| 2 | Single-surface, reversible, no code-logic edits | ZERO logic edits: only the module constant + truthfulness comments/docstring (deviations.py FLIP LEDGER, query.py mount comments). No new helpers, no env/config knobs (zcar-review "無 env/config 捷徑、無 flip helper 新增" law kept) | `git diff ad87e29 --name-only`; `live_wire_verification.txt` [3] |
| 3 | Gate 2 (`carrier_available()`) stays factory-shut — the probe source is untouched and cannot be forced open | `argus/windows.py`/`argus/deviations.py` probe functions carry ZERO diff (only the constant + docstring/comments moved); the ast pin checks the probe gained no knob | `test_gate1_ships_lit_single_surface_gate2_factory`; `zero_diff_audit.txt` |
| 4 | Flag flip ALONE must never light non-contract-grade carriers (no retro faces) | excerpt-era runs stay byte-identical: probe passes on their own-era sha but the folded face parses ZERO class-(i) rows -> inert windows -> iron-law-2 absence (data-honest, not a shortcut) | `test_fidelity_boundary_*` legs; `live_wire_verification.txt` [2] |
| 5 | Carrier-less runs keep the key ABSENT under the lit flag (never null/empty) | unchanged — mount condition `deviations_wire_open` untouched | `test_flag_on_without_carrier_still_absent` (pre-existing, untouched, green) |
| 6 | Golden famA/famC payloads byte-identical; GOLDEN.sha256 re-PIN is NOT invoked at stage 1 (no contracts touched — LIMIT-4 honored) | 44/44 responses, aggregate `040c9591ea148d9d…9b7df` BEFORE == AFTER, `diff -r` empty, new-key grep 0 hits | golden harness runs, `live_wire_verification.txt` [2] |
| 7 | In-process monkeypatch of gate 1 remains a TEST-ONLY seam (it never ships) | kept: the re-keyed dark arms of the A3/A4/Z-CAR suites set the flag explicitly instead of riding the default — names preserved byte-stable for the nameset law, each flip-era assertion cites the owner ruling | `test_v011_deviations.py`, `test_v011_e1_sequences.py`, `test_v011_zcar_carrier.py::test_at7_*` re-keys |
| 8 | Rollback = owner one-liner, no surgery, prior state byte-identical | `DEVIATIONS_WIRE = False` re-run on a live tree: new-run key absent again, old-run wire byte-equal to the pre-flip dump, golden digest unchanged | `rollback_proof.txt` + `test_rollback_revert_is_pure_removal` |
| 9 | Stage 2 (owner verdict pending): A1 `SKILL_CONTRACTS_WIRE` face (`skill_contracts` key) + famA/famC re-pin table | NOT touched — ships False; `skill_contracts` stays absent on every run of every face, including fully-lit live runs | `test_gate1_*` flag pin, `test_live_skill_run_lights_deviations_face`, AT-7 re-key |
| 10 | Zero contracts/OpenAPI/web-key edits; X7 / coverage (LIMIT-1) / RE-PIN legs zero-touch | `contracts/` zero diff; openapi appendix-A still staged-not-applied; `_ledger_completion_cover` stays literal `return False` + UNDECIDED marker; b_scope scan still 0 | `zero_diff_audit.txt`; `test_limit1_*` and `test_x7_*` legs green untouched |

## Face table — what lights at stage 1 vs waits at stage 2

| Wire face (RunDetail key) | Gate(s) | Stage 1 (this knife) | Stage 2 (owner verdict pending) |
|---------------------------|---------|----------------------|--------------------------------|
| `deviations` | gate1 flag ∧ gate2 carrier probe | LIT — ships on any run with a contract-grade skill carrier (new live runs); absent-by-law on carrier-less and assertion-less (incl. all excerpt-era) runs | — |
| `sequences` | same two-gate law (rides `deviations_wire_open`) | LIT (same gates) — appears only where the A4 engine has observations (registered-row corpora); generic corpora stay honest-absent | — |
| `skill_contracts` | `SKILL_CONTRACTS_WIRE` (A1 flag) | ABSENT — flag factory-shut, zero movement | waiting here |
| web UI mounts (DeviationCards et al.) | data-conditional (A5 presentation plane) | no web movement in this knife (keys ride the same optional shapes; vitest legs unchanged) | — |
| famA/famC golden re-pin table | LIMIT-4 / TBD-3 | NOT invoked (golden never moves: corpus carries no skill_view) | re-pin table lands `repin/` when a face changes a golden payload — none did |

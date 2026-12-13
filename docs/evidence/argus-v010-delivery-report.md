# Argus v0.0.10 Delivery Report (closing blade T4 — 2026-12-07)

MEP Phase 1 (Strategy+Specification+Registry) = blade group **M1** (profile
mechanism) → **M2** (full superpowers port + golden standard) all complete +
this closing blade. No flag flip, no tag, no merge — the approval gate is
with Roy. **This report = compact version**: on the owner's 12/07 order the
closing delivery = v0.0.9 + v0.0.10 **combined report** in one file (next
blade, format following the `argus-v008-0081-combined-report` precedent);
this file only carries the T4 account.

## 1. Version and commit information

- Branch `v0.0.10`, cut from the v0.0.9 branch tip `aca2438` (v0.0.9 tag not
  cut — pending approval).
- This version: 12 commits + this blade's closing commit (blade log =
  `docs/superpowers/plans/2026-12-07-argus-v0010-ledger.md`):
  - M1: `67313f7` →merged `b1bccd4` (review out `ec389f6`/settled `8b51f41`)
  - M2: `da80ee5`+`864839b` (owner mid-course law)+`3173e1d` (gate evidence)
    →merged `bc628de` (ledger `562f27b`)
  - M2-1 closed in place: `3e3a6e1`
- release trio: `query.RELEASE_VERSION`/`app.py FastAPI version`/
  `test_backend_api` pin = **0.0.10**; APP_BASE re-pin
  `d1d73847…`→`e70d78ea51d782244134aba802f52ed5aeb7c17b3b15d81c9779612c7b06375a`.

## 2. Implementation scope (mapping to the owner's five items)

| Scope | Landing point | Blade |
|---|---|---|
| 1 profile mechanism (pure Python + typed slots, zero schema validators) | `argus/profiles/__init__.py` (six dataclass-of-data blocks + validate + freeze) + registry 6th slice | M1 |
| 2 superpowers = first full Profile + **byte-level golden standard** | `argus/profiles/superpowers.py` (554 lines) + `argus/adapters/superpowers.py` retreats to data-only, judgment kept (455→~190) | M2 |
| 3 grammar↔methodology first-class citizens (derivator parameterization = §1.1 bidirectional-trap forced fix) | `steps._evidence_view` single adaptation point + `derive_sdd_evidence(methodology=)` + `evidence_plane_open` gate | M2 |
| 4 P-092 sequences = explicit declaration mutation point (design enrolled) | ROADMAP v0.0.10 section 4 + v-next P-092 progress line | enrolled |
| 5 fingerprint registration authority single-pointed | profile `identity` section authority + `RuntimeSpec.fingerprints` bridge (same object) | M1/M2 |

## 3. Changed files/modules and reasons

Added: `argus/profiles/` (`__init__.py`+`superpowers.py`),
`tests/test_import_direction.py`, `tests/test_v010_m1_profiles.py` (419),
`tests/test_v010_m2_port.py` (710), `docs/evidence/v010-m2/` (golden
standard + REPORT).
Modified: `runtimes_registry.py` (6th slice + §20 three laws + tail
assembly), `steps.py` (adaptation point + derivator parameterization),
`evidence_grammar.py` (rows parameterization + compatibility declaration),
`adapters/superpowers.py` (retreats to re-export + rewriter), `query.py`
(wire gate now reads the profile table), contracts §19/§20 pure append,
`test_v0071_detection.py`/`test_v009_h1_tasks.py` pin updates.
Reason = methodology-layer enrollment made dataful (migration §6-§8), zero
function-plane changes.

## 4. Data sources

All are **re-carrierings of existing facts**: profile rows semantics = the
original evidence_grammar/adapter constants migrated item by item (golden
standard proof); no new events, no new collector plane, no new raw/canonical
fields. Golden standard corpus = v0.0.9 fixture family, 44-endpoint replay.

## 5. Unsupported cases (truthful list)

- `grammar_scoped` §7(a) wire branch: **deliberately not wired** in this
  version (§20 self-declaration left for a P-091 follow-up blade, needs
  self-carried wire additions + RE-PIN) — current-board unrecognized run
  behavior is exactly the same as v0.0.9.
- Real external Profiles (Spec Kit/OpenSpec, Q6): owner "do not do" item —
  dual-axis registration validation not started.
- P-092 `sequences` slot: design enrolled, implementation not started
  (trigger condition not met).
- Profile-less methodology has no evidence plane (**forbidden**: global
  grammar inheritance = law, not a defect).

## 6. API/event contract changes

**Zero**. openapi/events/collector/storage/interpretation/ingest/sse/
normalizers byte-zero movement against `aca2438` (T4 per-file recheck);
contracts pure append §19/§20→**RE-PIN exempt**, sentinel untouched.
`CONTRACT_VERSION` stays at 0.0.3. **PRODUCED_BY ruling = deliberately kept
at @0.0.7.1, no bump** — this version did not touch scan logic
(interpretation.py 0-line diff; steps.py diff is all on the query-time view
plane, derivator signature = adaptation-point parameterization, default
byte-equal), full text in the CHANGELOG v0.0.10 release-trio section +
query.py provenance block.

## 7. Backend/frontend tests, type checks, build results (measured ×2 on this blade)

- pytest full board: run1 **1123 passed, 0 skipped** (194.80s)/run2 **1123
  passed, 0 skipped** (173.95s) — counts fully consistent with the baseline
  (1123 after M2-1), zero loss.
- vitest **971 passed** (39 files; web zero diff against v0.0.9); tsc **0
  errors**; build green **423.16 kB** (same size as v0.0.9 = side evidence
  of web zero diff).
- e2e trio ×2 (re-run on this blade, files kept at
  `.superpowers/sdd-v010/t4-e2e-*`): e2e_v0081 30 legs ×2 **byte-identical**;
  e2e_v5 23 legs ×2 (only difference = one event-id digest line per run,
  byte-identical after normalization, following the v0.0.9 report point 7
  caveat); e2e_v008_r5 44 legs ×2 **ALL GREEN** (only difference = the
  embedded pytest execution seconds in leg 4, byte-identical after
  normalization).
- sentinel/REDLINE/APP_BASE pins: all green (included in the pytest board).
- opencc simplified-to-traditional sweep: zero simplified characters in the
  Chinese newly added in this version.

## 8. Responsive/keyboard verification and screenshot paths

This version has zero UI changes (web zero diff); the v0.0.9 §5.4 rendering
matrix, 65 legs, is this version's plane rendering evidence. The combined
report (next blade) carries the two-version screenshot chain.

## 9. Known defects and deferred work

- **M2-1 = closed** (`3e3a6e1`: empty-pin freeze pin→mutable inner-slot line
  + negative control, mutation measured RED→re-green). Beyond this, M1/M2
  recheck has no open MINOR.
- adapters re-export eight-edge retreat = migration §8.5 renaming blade
  (NOTE-1 enrolled).
- P-093/P-094 register still open (not in this version's scope); P-095
  already REJECTED and archived.
- e2e r5's wall-clock/uuid7 environmental lines = normalization comparison
  (same as the M2 precedent).

## 10. Docker/GX10 verification status

**NOT RUN** (by directive) — `docker/CHECKLIST.md` v0.0.10 section 0/6,
earlier versions' open items remain booked truthfully.

## 11. Updated ROADMAP/CHANGELOG cross-reference

- ROADMAP: v0.0.10 section turned to [implementation complete, pending
  approval] + progress line (board/red lines/open items); v-next: P-091
  progress line (mechanism merged into M1/M2 commit refs, both legs open =
  not delisted), P-092 progress line (design enrolled, implementation not
  started); P-093/P-094 stay open, P-095 REJECTED as-is.
- CHANGELOG: new v0.0.10 section added (law/red lines and contracts/blade
  groups and review settlement/wording corrections/release trio/board).
- README: new "Methodology Evidence Profiles — architecture convergence,
  Phase 1 (v0.0.10)" section.
- Blade account: this blade's closing line (append).
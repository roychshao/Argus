# v0.0.10 M8 — global test-runner recognition expansion (KNIFE M8 report)

Baseline tip: `7f6e73e` (heads/v0.0.10, ledger “M7 merged (1136); M7
review + M8 open in parallel”). Branch: `v0.0.10-m8`. No tag, no merge,
no flag flip.

The abstraction journal — why the POLICY TABLE (not per-runner classes;
ADR-0005/0002 rules-first + R15(2/3) + §9 plane-attribution law), the full
runner → cite → verified → shipped/REJECTED ledger, and the
costume-gate mechanism — is **JOURNAL.md** in this directory. This
report carries the gates.

## 1. What shipped

* `argus/check_grammars.py` — the ONE global recognition home, widened:
  * `TEST_OBSERVED_PATTERN`: design §5.3 core kept byte-identical at
    the head; 11 cite-verified alternation arms appended (rspec,
    phpunit, dotnet test, mvn/mvnw test, gradle/gradlew test, ctest,
    prove, mix test, `-m unittest`, nose2, mocha). The gtest bare-
    binary face (`./foo_test`, official advanced.md table) rides the
    CLASSIFIER increment only (`CHECK_COMMAND_CLASSES["test"]`:
    `go test` + `\b\w+_test\b`), never the hints plane.
  * `CHECK_SUMMARY_GRAMMARS`: 7 starter rows → **19 rows**; 12 new
    test-class rows (rspec, phpunit, dotnet, maven-surefire, gradle,
    gtest, ctest, prove, mix, unittest, nose2, mocha). Starter row
    patterns UNTOUCHED (byte-frozen); every row — old and new — now
    carries the new required `cite` field (URL + accessed date for
    M8 rows; labeled ruling-provenance for the starters). The
    profile’s `grammar.checks` face is the live registry with cite
    passthrough (strict-equality pin re-homed to full-row equality —
    zero private vocabulary AND zero private provenance).
  * `CORPUS_SEAM` (`\x00`) + `_runner_row` two-plane idiom: token in
    the (masked) COMMAND half, cited summary in the RESULT half.
* `argus/steps.py` — one plumbing point in `_grammar_promotes`:
  rows now search the v0.0.8.1 `_mask_shell_text` syntax view of the
  command half (same gate as the write channels, F-A1/A2/B5); the
  failure guard keeps the raw corpus byte-identically. Zero runner
  vocabulary in the derivation (scan widened to the M8 name list).
* Tests: `tests/test_v010_m8_runners.py` NEW (57 pins: 12×(positive
  cite / false-green / comment-costume / echo-costume) + 5 law/meta
  pins + the CASES.json mirror leg), re-homed pins with M8
  provenance in `test_v0071_verification.py` (table-shape 19 tools +
  cite key; parametrized pin reuses the M8 FAMILIES as the single
  case source), `test_v010_m7_debt.py` (prefix form of the single-
  home leg), `test_steps_pure.py` (§5.3 verbatim → frozen-PREFIX
  amendment), `test_v010_m2_port.py` (full-row cite passthrough),
  `test_v009_h1_tasks.py` (redline roster: DECLARED AMENDMENT v0.0.10
  M8, 4 extra removed lines, all enumerated).
* Docs: `docs/architecture/methodology-evidence-profile.md` §9 gains
  the M8 INVENTORY block (19 rows, cite law, three-piece pin homes);
  `methodology-migration.md` ③ table count 8→19.

## 2. Wire golden (v0.0.10-m7/m2 manifest pattern)

Harness `docs/evidence/v010-m2/golden_wire.py`, corpus unchanged
(44 responses).

* BEFORE (tree @ `7f6e73e`) run1 == run2 —
  `GOLDEN-SHA256 1bfc11afc2e2d65e067d052e72642ce277ff639d3d4c2a5d2a96865c31f231d2`
  (== the committed v0.0.10-M7 digest; the base IS M7 tip).
* AFTER (this branch, committed tree) run1 == run2 == the SAME SHA.
* **DELTA: EMPTY** — 0/44 responses differ (`golden-diff.txt`).
  Recognition is read-path and the corpora contain no
  foreign-runner events — the knife’s precondition verified live
  (the only near-colliding words are `provenance/approved/proves`,
  word-boundary-safe, pinned). NO wire enum touched → **no RE-PIN**.

## 3. Gates (all at this branch tip)

| gate | result |
|---|---|
| pytest full | baseline @7f6e73e: 1133p+3s (= 1136 zero-loss reference) → run2 **1201 passed, 3 skipped**; run3 identical counts, zero loss (`pytest-run2.txt`, `pytest-run3.txt`). +68 ids = 57 M8 legs + 11 parametrized new-row ids − 0 removed |
| vitest | **992 passed** (baseline 992 — web ZERO diff, unchanged) |
| tsc | 0 errors |
| vite build | OK, 421.53 kB — byte-identical size to the M7 tip build (web zero-diff as expected; tone/roster NOT touched: runner widening is the methodology-axis… language-axis read path only) |
| e2e trio ×1 (final tree) | `e2e_v0081` 30 legs ALL GREEN, `e2e_v5` 23 legs ALL GREEN, `e2e_v008_r5` 44 legs ALL GREEN (`trio/`) |
| wire golden | byte-equal ×2 both sides (§2) |
| sentinels/anchors | openapi ZERO diff (`git diff 7f6e73e -- contracts/` empty; sha256 `bfea40b99ea4e57d…` unchanged); §2 marker/grammar string sentinel pins green untouched; redline pin passes WITH the declared M8 amendment (4 enumerated removed lines, `test_v009_h1_tasks.py`) |
| contracts | ZERO diff (no §21 append: the pattern strings are not contract text; the §5.3 design doc keeps its verbatim regex in the historical spec — the live pin now binds it as the frozen PREFIX, provenance-commented in-file) |
| opencc | added CJK: 126 chars, all Traditional (per-char s2t scan = NONE), JOURNAL/§9 included |
| fixture corpus | `docs/evidence/v010-m8/CASES.json` — per-family unit-level event dicts (positive + false-green + costume×2), mirrored by pin `test_family_cases_dump_is_current` |

## 4. Files touched

`argus/check_grammars.py`, `argus/steps.py`,
`argus/profiles/superpowers.py` (cite passthrough),
`tests/test_v010_m8_runners.py` (NEW), `tests/test_v0071_verification.py`,
`tests/test_v010_m7_debt.py`, `tests/test_v010_m2_port.py`,
`tests/test_steps_pure.py`, `tests/test_v009_h1_tasks.py`,
`docs/architecture/methodology-evidence-profile.md`,
`docs/architecture/methodology-migration.md`,
`docs/evidence/v010-m8/**`.
`web/`, `contracts/`, `collector/`, `argus/events.py`, storage DDL,
ingest, normalizers, sse: ZERO diff.

## 5. Register / follow-ups (honest, no silent closures)

* Runner-vocabulary depth for THIS knife is done: 12/12 target families
  shipped; nothing was dropped for cite-failure (REJECTED list empty —
  the gaps are documented in JOURNAL §2, not rows).
* Future knives may add the sbt/GoogleTest-name-free-binary/`make test`
  faces the moment a citable format exists — one row + one pin each,
  the parametrized pin reddens until the FAMILIES entry lands.
* `pytest|vitest|jest` starter rows keep the legacy flat idiom;
  migrating them to the two-plane `_runner_row` form is a P2-class
  change (it would STRENGTHEN their costume resistance but touch
  byte-frozen patterns → golden + amendment needed; deliberately not
  smuggled into this knife).

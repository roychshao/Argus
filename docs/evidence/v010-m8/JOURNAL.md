# v0.0.10 M8 — JOURNAL (abstraction + cite-quality ledger)

Branch tip base: `7f6e73e` (v0.0.10 ledger “M7 merged (1136); M7 review +
M8 open in parallel”). This knife EXPANDS the single global
test-runner recognition table `argus/check_grammars.py` — it does not
move it, wrap it, or subclass it.

## 1. Why a policy TABLE (registry rows), not a class hierarchy per runner

The knife brief asks for the named pattern behind the shape of this
change, and cites **ADR-0005 (System One decision-model)** for it. The
ruling chain, verbatim anchors:

* **ADR-0002 + ADR-0005 (rules-first)** — the evaluation closed with
  "accept deterministic evidence only" intact and the ensemble rejected
  ("Rules-first, model-fills-gaps ensemble — vetoed", docs/adr/0005 §Decision
  Analysis; the corpus showed rules 360/360 — "every question the rules got
  right, a model can only help deduct points"). A test-runner recognition decision is EXACTLY that
  deterministic-rule domain: it must stay auditable string data, never
  polymorphic code.
* **R15(2) (code carries zero tool names)** —
  `tests/test_v0071_verification.py::test_grammar_law_code_holds_no_
  tool_names` scans the tier-3 derivation source for framework
  literals. A `class RspecGrammar(TestGrammar)` hierarchy would put
  every runner name INTO code (subclass names, dispatch branches),
  reddening the law this repo has enforced since v0.0.7.1 — the table
  is the only placement that keeps derivation + vocabulary separated.
* **§9 plane-attribution law (owner ruling 12/07)** — the runner vocabulary is a
  language-axis GLOBAL policy: "the same pytest fact must be synonymous under all methodologies".
  Classes invite per-methodology override/subclass points; the table
  has none — profiles may only REFERENCE the rows (pin:
  `test_profile_checks_face_is_the_live_registry` here +
  `test_recognition_stays_global_not_profile_scoped`, M7).
* **R15(3) (adding a framework = one row + one pin)** — 12 families
  shipped as 12 dict rows + one parametrized leg each; net per-family
  code change in the derivation module: ZERO lines. A class hierarchy
  would grow the inheritance tree per family and recompile dispatch.
* The M8 amendment to the entry shape stays inside the same law:
  provenance is ALSO data — a new `cite` string field on each row
  (the profile reference now passes it through, `test_v010_m2_port.py`
  strict-equality pin). The costume gate is one shared mechanism
  (`_mask_shell_text`, v0.0.8.1 family) applied to the corpus the
  whole table searches — not per-runner code.

Rejected alternative recorded honestly: a per-runner
`recognize(command, twin) -> bool` callable stored in the row. It would
keep vocabulary in data but let behavior escape the R15 source-scan
(and re-open the exit-code-parsing ban of design §5.3 "no parsing"). The
pure-regex row kept.

## 2. Cite-quality ledger (runner → source → verified → shipped/REJECTED)

All sources were fetched live 2026-12-07; “verified YES” = the exact
success-summary string quoted below was SEEN in the cited official
page. Row ids = `CHECK_SUMMARY_GRAMMARS[tool]`.

| runner | source (URL, accessed 2026-12-07) | verified | row |
|---|---|---|---|
| rspec | rspec.info/features/7-0/rspec-rails/Getting-started/ + rspec.info/documentation/3.12/rspec-core/ | YES — “29 examples, 0 failures, 2 pending”, “1 example, 0 failures” | shipped `rspec` |
| phpunit | docs.phpunit.de/en/13.4/textui.html (+ phpunit.de/getting-started.html) | YES — “OK (2 tests, 2 assertions)”; exit-0-without-tests LAW quoted on the same page | shipped `phpunit` |
| dotnet | learn.microsoft.com/dotnet/core/tutorials/testing-with-cli + …/microsoft-testing-platform-architecture + …/tools/dotnet-test-vstest | YES — “Passed! - Failed: 0, Passed: 2, Skipped: 0, Total: 2” (xUnit/NUnit/MSTest share the VSTest summary line) | shipped `dotnet` |
| maven-surefire | maven.apache.org/guides/getting-started/ | YES — “Tests run: 1, Failures: 0, Errors: 0, Skipped: 0” under surefire:3.3.0:test | shipped `maven-surefire` |
| gradle | docs.gradle.org/current/userguide/command_line_interface.html + userguide_single.html | YES — executed `> Task :app:test` vs `UP-TO-DATE` suffix forms; BUILD SUCCESSFUL face | shipped `gradle` |
| gtest | google.github.io/googletest/primer.html + github.com/google/googletest/blob/main/docs/advanced.md | YES — “[==========] … ran.” + “[  PASSED  ] N tests.”; invocation table `./foo_test` (rides the classifier increment) | shipped `gtest` |
| ctest | cmake.org/cmake/help/book/mastering-cmake (Testing With CMake and CTest) + cmake.org/cmake/help/v4.3/manual/ctest.1.html | YES — “100% tests passed, 0 tests failed out of 21”; no-tests exit-0 LAW cited from ctest(1) `--no-tests` | shipped `ctest` |
| prove | perldoc.perl.org Test2::Manual::Testing::Introduction + Test::Harness::Beyond | YES — “All tests successful. Files=1, Tests=1, … Result: PASS” AND the official false-green “Files=0, Tests=0 … Result: NOTESTS” | shipped `prove` |
| mix (ExUnit) | elixir.hexdocs.pm/main/introduction-to-mix.html (+ phoenix.hexdocs.pm/1.7.2/testing.html) | YES — “1 doctest, 1 test, 0 failures”, “3 tests, 0 failures” | shipped `mix` |
| unittest | docs.python.org/3/library/unittest.html | YES — “Ran 3 tests in 0.001s” + “OK”; zero face REPRODUCED LOCALLY (CPython 3.13: “Ran 0 tests… NO TESTS RAN”, exit 5) | shipped `unittest` |
| nose2 | docs.nose2.io/en/latest/index.html (+ github.com/nose-devs/nose2 README) | YES — “Ran 1 test in 0.000s” + “OK” (unittest summary face) | shipped `nose2` |
| mocha | mochajs.org/getting-started/ + mochajs.org/api/reporters_base.js.html | YES — “1 passing (9ms)”; epilogue `stats.passes || 0` proves the “0 passing” false-green face | shipped `mocha` |

REJECTED (cite-failures) — **none of the target families was dropped**;
every target got a shipped row. Honest GAPS recorded instead of
fabricated rows:

* **pytest `unittest` alias forms beyond `-m unittest`** (e.g. a bare
  `unittest.py` entry script) — no citable uniform command face; the
  runner NAME must appear, so such invocations degrade to
  `not_observed` (honest).
* **`make test` wrappers**: `make` is CLASSIFIED as build (pre-existing
  vocabulary since v0.0.7.1); the runner behind it still needs its own
  token+summary in the corpus — no `make`-specific row was invented.
* **gtest binaries whose names match neither `*_test` nor contain
  “gtest”** — the C++ row cites the official `./foo_test` naming; an
  arbitrarily named binary stays `not_observed` (the `ctest` row
  covers the CMake-managed flow).
* **Gradle on the green path prints no test COUNT** — the row anchors
  the executed-task line instead (UP-TO-DATE/NO-SOURCE/FROM-CACHE
  excluded = the false-green anchor); this is weaker than a count and
  is labeled as such in the row comment.
* **sbt / PHPUnit PEQ … / RSpec spring variants** — not in this
  knife’s target set; not touched.

## 3. Costume-gate mechanism (three-piece law, one shared machine)

`steps._grammar_promotes` (single point) now searches rows against:

    MASK(command) + CORPUS_SEAM + twin_text + CORPUS_SEAM + deeper strings

* MASK = `evidence_grammar._mask_shell_text` — the SAME v0.0.8.1
  syntax view the write/append channels use (quotes/heredoc/comment
  blanked). The failure guard KEEPS the pre-M8 raw corpus, so
  contradiction visibility stays byte-identical (guard prose in
  costume still blocks; under-declaring stays safe).
* CORPUS_SEAM (`\x00`) scopes the 12 new rows: runner token must live
  in the COMMAND half, the cited summary in the RESULT half — the
  echo-channel pin (`echo "rspec: 10 examples, 0 failures"`) proves a
  fully-quoted occurrence declares nothing.
* The starter 7 rows keep their legacy single-text patterns — only
  the command half they see gained the mask; every ordinary command
  is mask-identity, and the wire golden (below) proves zero drift.

## 4. Wire golden + verification-breadth law-coupling proof

Harness `docs/evidence/v010-m2/golden_wire.py`, corpus unchanged
(44 responses):

* BEFORE (tree @ `7f6e73e`, /workspace/.m8-base) ×2:
  `GOLDEN-SHA256 1bfc11afc2e2d65e067d052e72642ce277ff639d3d4c2a5d2a96865c31f231d2`
  — identical to the committed v0.0.10-M7 digest (the base is M7 tip).
* AFTER (this branch) ×2: the SAME digest.
* DELTA EMPTY (per-key diff: `golden-diff.txt`, 0 of 44 differ). The
  corpora carry no foreign-runner events — exactly the knife’s stated
  precondition; `grep` of fixtures confirms the only near-colliding
  words are `provenance/approved/proves`/`proven` (word-boundary
  safe, pinned in
  `test_test_observed_pattern_extends_design_core`).
* No wire enum touched (recognition is read-path; the openapi hints
  description already declares the value space open) → **no RE-PIN**;
  `contracts/` zero diff; openapi sha unchanged
  `bfea40b99ea4e57d8f5cb1df9742d2ddcacff69228f4a0ec216bf4f9a181ec3b`.
* The design-§5.3 verbatim pin was AMENDED to bind the core as the
  frozen PREFIX (§9 mandates this table "continuously extend" — a closed-world
  verbatim pin would have made the knife’s own mandate impossible;
  provenance comment in `tests/test_steps_pure.py`).

## 5. Ledger of every corpus the gates ran on

see `gates-verdicts.txt` (this directory) — pytest runs, vitest, tsc,
build, e2e trio ×1, goldens ×4.

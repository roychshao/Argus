"""v0.0.10 M8 — the cite-verified global runner expansion (knife M8).

Laws pinned here, one family per section (owner law 330a3e0 + ruling
12/07 「支援更多語言/框架，越多越好」 under the §9 平面歸屬法: the runner
vocabulary is a language-axis GLOBAL policy table — argus/check_grammars
.py — profiles only reference it):

  (a) POSITIVE cite — the shipped clean-summary text is quoted VERBATIM
      from the row's cited official source (URL + accessed date in the
      row's cite field; docs/evidence/v010-m8/JOURNAL.md carries the
      runner -> source -> verified -> shipped/REJECTED table);
  (b) FALSE-GREEN negative — where a runner signals 0 tests with exit
      code 0 + prose (the documented phpunit/dotnet/ctest/maven/mocha/
      prove/unittest/rspec/gtest/mix faces), the summary shape must
      count-anchor it out (mirror of the pytest exit-5 law);
  (c) COSTUMED near-miss — a comment channel and an echo channel each:
      the success line typed as agent words (after a word-start `#`, or
      quoted inside `echo "..."`) must NOT promote — proved through the
      SAME _mask_shell_text gate the v0.0.8.1 F-A1/A2/B5 family applies
      to the write channels (steps._grammar_promotes masks the command
      half of the corpus; the M8 rows scope the runner token to that
      half via CORPUS_SEAM).
"""
import json

import pytest

from argus import steps
from argus import check_grammars as cg
from argus.check_grammars import NOT_OBSERVED_BASIS, TEST_OBSERVED_PATTERN

from test_v0071_verification import Scene  # house import pattern

# §5.3 design core — byte-frozen at the HEAD of the hints pattern
# (tests/test_steps_pure.py::test_verification_patterns_are_design_
#  verbatim M8 amendment; the addition is THIS knife's mandate).
DESIGN_53_CORE = r"pytest|npm (run )?test|cargo test|vitest|jest"

# ------------------------------------------------------------- families ---
# tool -> (command, clean summary VERBATIM from the cite,
#          false-green zero-test face, costume command A (comment
#          channel), costume twin B text (echo channel))
#
# Every CLEAN string below is quoted from the row's cited official page
# (cite URLs in argus/check_grammars.py, accessed 2026-12-07); the
# costume-A commands embed the success line after a word-start `#`
# (F-B5 channel) — bash runs nothing there; the costume-B twin carries
# exactly the echoed string from the `echo "<runner>: <line>"` command
# (quotes are words, not syntax — F-A1/A2).
FAMILIES = {
    "rspec": (
        "bundle exec rspec spec",
        "Finished in 0.04321 seconds (files took 0.10831 seconds to load)"
        "\n10 examples, 0 failures\n",
        "No examples found.\n\nFinished in 0.0005 seconds\n"
        "0 examples, 0 failures",
        'rspec spec --no-color  # yesterday: 10 examples, 0 failures',
        'rspec: 10 examples, 0 failures',
    ),
    "phpunit": (
        "./vendor/bin/phpunit tests",
        "PHPUnit 13.4.0 by Sebastian Bergmann and contributors.\n\n"
        "Runtime: PHP 8.5.3\nConfiguration: /path/to/project/phpunit.xml\n"
        "\n.. 2 / 2 (100%)\n\nTime: 00:00.077, Memory: 10.00 MB\n\n"
        "OK (2 tests, 2 assertions)\n",
        "PHPUnit 13.4.0 by Sebastian Bergmann and contributors.\n\n"
        "No tests executed!",
        'phpunit tests  # note: OK (2 tests, 2 assertions) last week',
        'phpunit: OK (2 tests, 2 assertions)',
    ),
    "dotnet": (
        "dotnet test",
        "Test run for /repo/tests/bin/Debug/net9.0/Tests.dll\n"
        "Microsoft (R) Test Execution Command Line Tool Version 17.11\n"
        "Copyright (c) Microsoft Corporation.  All rights reserved.\n\n"
        "Starting test execution, please wait...\n"
        "A total of 1 test files matched the specified pattern.\n\n"
        "Passed!\n\n- Failed: 0, Passed: 2, Skipped: 0, Total: 2, "
        "Duration: 2 ms - NewTypesTests.dll (net5.0)",
        "Passed!\n\n- Failed: 0, Passed: 0, Skipped: 0, Total: 0, "
        "Duration: 0 ms - Lib.dll (net9.0)",
        'dotnet test --no-build  # yesterday: Failed: 0, Passed: 12',
        'dotnet test: Passed! - Failed: 0, Passed: 12, Skipped: 0, '
        'Total: 12',
    ),
    "maven-surefire": (
        "mvn test",
        "[INFO] --- surefire:3.3.0:test (default-test) @ my-app ---\n"
        "[INFO] -------------------------------------------------------\n"
        "[INFO]  T E S T S\n"
        "[INFO] -------------------------------------------------------\n"
        "[INFO] Running com.mycompany.app.AppTest\n"
        "[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time "
        "elapsed: 0.148 s -- in com.mycompany.app.AppTest\n"
        "[INFO]\n[INFO] Results:\n[INFO]\n"
        "[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0\n"
        "[INFO] BUILD SUCCESS",
        "[INFO] --- surefire:3.3.0:test (default-test) @ my-app ---\n"
        "[INFO] No tests to run.\n[INFO] Results:\n[INFO] Tests run: 0, "
        "Failures: 0, Errors: 0, Skipped: 0\n[INFO] BUILD SUCCESS",
        'mvn -q test  # ran clean before: Tests run: 4, Failures: 0, '
        'Errors: 0',
        'mvn test: Tests run: 4, Failures: 0, Errors: 0, Skipped: 0',
    ),
    "gradle": (
        "./gradlew test",
        "> Task :compileJava\n> Task :testClasses\n> Task :test\n"
        "> Task :check\n> Task :build\n\nBUILD SUCCESSFUL in 5s\n"
        "5 actionable tasks: 5 executed",
        "> Task :test UP-TO-DATE\n\nBUILD SUCCESSFUL in 0s\n"
        "1 actionable task: 1 up-to-date",
        './gradlew test --offline  # last green: > Task :test, '
        'BUILD SUCCESSFUL',
        'gradle: > Task :test\nexecuted',
    ),
    "gtest": (
        "./foo_test",
        "[==========] Running 8 tests from 2 test suites.\n"
        "[----------] Global test environment set-up.\n"
        "[----------] 8 tests from FooTest\n"
        "[ RUN      ] FooTest.Bar\n[       OK ] FooTest.Bar (0 ms)\n"
        "[----------] 8 tests from FooTest (1 ms total)\n\n"
        "[----------] Global test environment tear-down\n"
        "[==========] 8 tests from 2 test suites ran. (2 ms total)\n"
        "[  PASSED  ] 8 tests.",
        "[==========] Running 0 tests from 0 test suites.\n"
        "[==========] 0 tests from 0 test suites ran. (0 ms total)\n"
        "[  PASSED  ] 0 tests.",
        './foo_test --gtest_filter=FooTest.*  # friday ran '
        '[  PASSED  ] 9 tests.',
        'foo_test: [==========] 9 tests from 1 test suite ran. '
        '(3 ms total)\n[  PASSED  ] 9 tests.',
    ),
    "ctest": (
        "ctest --test-dir build",
        "Test project /repo/build\n    Start 1: HelloTest.BasicAssertions\n"
        "1/1 Test #1: HelloTest.BasicAssertions ...   Passed    0.00 sec\n"
        "\n100% tests passed, 0 tests failed out of 1\n\n"
        "Total Test time (real) =   0.01 sec",
        "Test project /repo/build\nNo tests were found!!!",
        'ctest  # ctest yesterday: 100% tests passed, 0 tests failed '
        'out of 21',
        'ctest: 100% tests passed, 0 tests failed out of 21',
    ),
    "prove": (
        "prove -Ilib t",
        "example.t .. ok\nAll tests successful.\nFiles=1, Tests=1,  "
        "0 wallclock secs ( 0.01 usr  0.00 sys +  0.05 cusr  0.00 csys =  "
        "0.06 CPU)\nResult: PASS\n",
        "Files=0, Tests=0,  0 wallclock secs ( 0.00 usr +  0.00 sys =  "
        "0.00 CPU)\nResult: NOTESTS",
        'prove -r t  # all green before: All tests successful. Files=2, '
        'Tests=6, Result: PASS',
        'prove: All tests successful. Files=2, Tests=6, Result: PASS',
    ),
    "mix": (
        "mix test",
        "Running ExUnit with seed: 540224, max_cases: 16\n\n...."
        "\nFinished in 0.04 seconds\n4 tests, 0 failures",
        "Running ExUnit with seed: 1, max_cases: 16\n\n\nFinished in "
        "0.02 seconds\n0 failures",
        'mix test  # note: yesterday ran 9 tests, 0 failures',
        'mix test: 9 tests, 0 failures',
    ),
    "unittest": (
        "python -m unittest discover",
        "test_isupper (__main__.TestStringMethods.test_isupper) ... ok\n"
        "test_split (__main__.TestStringMethods.test_split) ... ok\n"
        "test_upper (__main__.TestStringMethods.test_upper) ... ok\n"
        "----------------------------------------------------------------------"
        "\nRan 3 tests in 0.001s\nOK",
        "----------------------------------------------------------------------"
        "\nRan 0 tests in 0.000s\n\nNO TESTS RAN",
        'python -m unittest  # friday: Ran 5 tests in 0.01s then OK',
        'python -m unittest: Ran 5 tests in 0.01s\nOK',
    ),
    "nose2": (
        "nose2 -v",
        "test_upper (test_simple.TestStrings) ... ok\n"
        "----------------------------------------------------------------------"
        "\nRan 1 test in 0.000s\nOK",
        "----------------------------------------------------------------------"
        "\nRan 0 tests in 0.000s\n\nNO TESTS RAN",
        'nose2  # friday: Ran 1 test in 0.000s then OK',
        'nose2: Ran 1 test in 0.000s\nOK',
    ),
    "mocha": (
        "npx mocha",
        "\n\n  Array\n    #indexOf()\n      \u2713 should return -1 when "
        "the value is not present\n\n\n  1 passing (9ms)\n",
        "\n\n  0 passing (1ms)\n",
        'npx mocha --reporter spec  # ran clean: 5 passing (20ms)',
        'mocha: 5 passing (20ms)',
    ),
}


def _derive(cmd, out, ec=0):
    s = Scene()
    s.started()
    s.call(1, cmd)
    s.result(2, ok=True, ec=ec, out=out)
    # a gradle invocation rides the pre-existing BUILD classifier too
    # (CHECK_COMMAND_CLASSES["build"] has carried `\bgradlew?\b` since
    # v0.0.7.1) — the M8 pins scope to the TEST-class record, which is
    # every row's upgrade plane.
    recs = [r for r in s.derive() if r["check"] == "test"]
    r, = recs
    return r


@pytest.mark.parametrize("tool", sorted(FAMILIES))
def test_family_positive_cite_promotes(tool):
    """(a) the cited clean face upgrades: status passed, summary seen."""
    cmd, good, _zero, _cost_a, _cost_b = FAMILIES[tool]
    r = _derive(cmd, good)
    assert r["status"] == "passed", (tool, r["status"])


@pytest.mark.parametrize("tool", sorted(FAMILIES))
def test_family_false_green_zero_tests_refuses(tool):
    """(b) 0 tests with exit code 0 + prose NEVER upgrades (mirror of the
    pytest exit-5 law; the documented runners all own such a face — see
    the cite texts). Honest not_observed + basis instead."""
    cmd, _good, zero, _cost_a, _cost_b = FAMILIES[tool]
    r = _derive(cmd, zero)
    assert r["status"] == "not_observed", (tool, r["status"])
    assert r["basis"] == NOT_OBSERVED_BASIS


@pytest.mark.parametrize("tool", sorted(FAMILIES))
def test_family_costume_comment_channel_refuses(tool):
    """(c1) the COMMENT channel: the success line typed after a
    word-start `#` declares nothing (F-B5) — bash runs nothing there.
    The occurrence still rides the classifier (raw command plane, the
    hints layer untouched) and lands honest not_observed."""
    cmd, _good, _zero, cost_cmd, _cost_text = FAMILIES[tool]
    r = _derive(cost_cmd, "loading fixtures...\n")
    assert r["check"] == "test", (tool, "costume must stay VISIBLE: "
                                        "classified, never promoted")
    assert r["status"] == "not_observed", (tool, r["status"])
    assert r["basis"] == NOT_OBSERVED_BASIS


@pytest.mark.parametrize("tool", sorted(FAMILIES))
def test_family_costume_echo_channel_refuses(tool):
    """(c2) the ECHO channel: `echo "<runner>: <success line>"` — the
    runner name lives ONLY inside a quoted region (blanked by the mask)
    and the summary is echo prose in the twin. Command-half scoping
    (CORPUS_SEAM) makes the row refuse; an unmasked flat corpus would
    have matched token+summary both inside the echoed bytes."""
    cmd, _good, _zero, _cost_cmd, echoed = FAMILIES[tool]
    r = _derive(f'echo "{echoed}"', echoed)
    assert r["status"] == "not_observed", (tool, r["status"])
    assert r["basis"] == NOT_OBSERVED_BASIS


# ------------------------------------------------------------ the gate ---

def test_promotion_corpus_runs_the_same_mask_gate():
    """The knife's (c) meta-proof: _grammar_promotes searches the SAME
    _mask_shell_text view the v0.0.8.1 write channels search — a
    mutation that drops the mask reddens this pin (quoted-channel
    token would start promoting)."""
    # quoted-only invocation: masked view loses the token, so NO
    # promotion even when the twin carries the genuine face:
    assert not steps._grammar_promotes(
        "test", 'echo "bundle exec rspec spec"',
        "\n10 examples, 0 failures\n", None)
    # the identical bytes as unquoted SEGMENT SYNTAX DO promote:
    assert steps._grammar_promotes(
        "test", "true && bundle exec rspec spec",
        "\n10 examples, 0 failures\n", None)


def test_corpus_seam_is_the_registry_constant():
    assert cg.CORPUS_SEAM == "\x00"
    # a runner name that exists ONLY in the result half (prose/echo in
    # the twin, nothing in the command) cannot scope-match the two-plane
    # rows: the seam makes the command half a closed set — ALL 12 M8
    # rows (gtest included) carry a command arm.
    assert not steps._grammar_promotes(
        "test", "make", "[==========] 4 tests from 1 test suite ran."
        " (0 ms total)\n[  PASSED  ] 4 tests.\n", None)
    assert not steps._grammar_promotes("test", "make",
                                       "10 examples, 0 failures", None)
    # with the arm visible in the command half, the SAME twin promotes:
    assert steps._grammar_promotes(
        "test", "./foo_test", "[==========] 4 tests from 1 test suite "
        "ran. (0 ms total)\n[  PASSED  ] 4 tests.\n", None)


def test_test_observed_pattern_extends_design_core():
    """§9 law + M8 mandate: the design §5.3 core stays byte-intact at
    the HEAD; the addition is additive alternation ONLY (the widening
    this knife is FOR, never a rewrite)."""
    assert TEST_OBSERVED_PATTERN.startswith(DESIGN_53_CORE)
    tail = TEST_OBSERVED_PATTERN[len(DESIGN_53_CORE):]
    assert all(part in tail for part in
               ("rspec", "phpunit", "dotnet test", "mvnw?", "gradlew?",
                "ctest", "prove", "mix test", "-m unittest", "nose2",
                "mocha"))
    # the core's own negatives stay negative (no accidental substring
    # widening from the appended arms):
    import re
    t = re.compile(TEST_OBSERVED_PATTERN).search
    assert not t("latest suggestions") and not t("conttest")
    assert not t("approved") and not t("provenance") and not t("proves")
    # the classifier-only gtest binary arm stays OFF the hints plane:
    assert not t("./foo_test")
    assert steps.CHECK_PATTERNS["test"].search("./foo_test")


def test_m8_rows_carry_url_cites():
    """The cite law (M8 docstring contract): every added row carries an
    official URL + accessed date; the seven R15(2) starter rows keep
    their ruling-provenance cite (honest, labeled)."""
    starter = {"pytest", "vitest", "jest", "cargo", "go", "eslint", "tsc"}
    for row in cg.CHECK_SUMMARY_GRAMMARS:
        assert isinstance(row["cite"], str) and row["cite"]
        if row["tool"] in starter:
            assert "R15" in row["cite"], row["tool"]
        else:
            assert "https://" in row["cite"], row["tool"]
            assert "accessed 2026-12-07" in row["cite"], row["tool"]


def test_registry_inventory_width_m8():
    """The §9 inventory line this knife moves: 7 starter + 12 M8 rows."""
    tools = sorted(r["tool"] for r in cg.CHECK_SUMMARY_GRAMMARS)
    assert len(tools) == 19
    assert {"rspec", "phpunit", "dotnet", "maven-surefire", "gradle",
            "gtest", "ctest", "prove", "mix", "unittest", "nose2",
            "mocha"} <= set(tools)
    assert all(r["check"] == "test" for r in
               cg.CHECK_SUMMARY_GRAMMARS if r["tool"] in FAMILIES)


def test_mixed_failure_summary_never_promotes_m8_rows():
    """R14' zero-conflict law applies to the NEW rows too: exit 0 with
    NONZERO failure evidence beside the green face -> refuse."""
    # rspec contradictory face (1 failure line riding an examples count)
    r = _derive("rspec spec", "10 examples, 1 failure\n"
                "rspec spec/foo_spec.rb:5 # flaked", ec=0)
    assert r["status"] == "not_observed"


def test_profile_checks_face_is_the_live_registry():
    """> §9 reference-only law, M8 width: the superpowers profile's
    grammar.checks is EXACTLY the 19 global rows (same objects' values),
    cites included — no private vocabulary, no private provenance."""
    from argus import profiles as P
    prof = P.get("superpowers")
    assert len(prof.grammar.checks) == len(cg.CHECK_SUMMARY_GRAMMARS)
    for prow, grow in zip(prof.grammar.checks, cg.CHECK_SUMMARY_GRAMMARS):
        for key in ("check", "tool", "pattern", "requires_zero_failure",
                    "cite"):
            assert prow[key] == grow[key], (prow["tool"], key)


# ------------------------------------------------------------- evidence ---

def test_family_cases_dump_is_current():
    """docs/evidence/v010-m8/CASES.json mirrors THIS table (the
    controller/reviewer reads it; a stale dump reddens here)."""
    from pathlib import Path
    p = (Path(__file__).resolve().parents[1] / "docs" / "evidence" /
         "v010-m8" / "CASES.json")
    dumped = {t: {"command": c, "clean": g, "zero": z,
                  "costume_command": ca, "costume_text": cb}
              for t, (c, g, z, ca, cb) in FAMILIES.items()}
    assert json.loads(p.read_text())["families"] == dumped


# ---------------------------------------------------------------- M8 review F-M8-1 ---
@pytest.mark.parametrize("cmd,out", [
    # word-first failure summaries riding an exit-0 green face: the
    # guard scans the WHOLE corpus (order-free), the row patterns'
    # forward-only lookaheads alone would false-green here.
    ("dotnet test", "Failed! - Failed: 1, Passed: 0, Skipped: 0\n"
                    "Passed! - Failed: 0, Passed: 6, Total: 6"),
    ("mvn test", "Failures: 1, Errors: 0\n"
                 "Tests run: 4, Failures: 0, Errors: 0, Skipped: 0"),
    ("ctest", "100% tests passed, 0 tests failed out of 2\n"
              "The following tests FAILED:\n\t1 - flaky (Failed)"),
    ("npx mocha", "1 failing\n  2 passing (12ms)"),
])
def test_failure_first_word_colon_face_never_promotes(cmd, out):
    """F-M8-1 (review 12/07): colon-form word-first failure vocabulary
    (\'Failed: 1\', \'Failures: 1\') is failure evidence regardless of
    where it rides; JSON null/zero faces stay unaffected (the [1-9]
    lead-digit discipline + no bare-word match)."""
    r = _derive(cmd, out, ec=0)
    assert r["status"] == "not_observed", (cmd, out, r)


@pytest.mark.parametrize("out", [
    '{"error": null, "errors": 0, "failures": 0}',        # json pass face
    "Passed! - Failed: 0, Passed: 6, Skipped: 0, Total: 6",  # dotnet green
])
def test_failure_first_guard_keeps_green_faces(out):
    """Both-face discipline for the widened guard: legitimate green
    corpora (zero counters, JSON nulls) still promote — pytest row of
    the same corpus proves the upgrade plane runs (this pins the
    NEGATIVE of the previous test against over-guarding)."""
    assert not cg.FAILURE_SUMMARY_RE.search(out)

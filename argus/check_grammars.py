"""argus/check_grammars.py — REGISTERED CHECK-SUMMARY GRAMMAR TABLE (pure
data, v0.0.7.1 Task 3, ruling R15; controller steer 12/03 supersedes the
summary detail of R14).

THE LAW THIS TABLE SERVES (R14' three-tier, owner brief §3 sentence
「執行 test 命令不代表測試通過」 — running a test command does not mean
the tests passed): an executed command (structured exit_code == 0, or the
live hook status "ok") establishes only that EXECUTION COMPLETED. Status
`passed` ADDITIONALLY requires a result-summary observation of the check
itself, and the knowledge of what such a summary looks like per framework
lives ONLY here — the derivation code (argus/steps.py) iterates these rows
and contains ZERO tool names (R15(2): tool-agnostic by construction).

EXTENSIBILITY CONTRACT (R15(3)): adding a framework = ONE registry row
below + ONE pin test
(tests/test_v0071_verification.py::test_check_grammar_rows_each_pinned —
one parametrized case per row). M8 (v0.0.10) adds the CITATION LAW to
the contract: a row without a cite-verified output format (URL +
accessed date in its cite field, official docs/repo) does not ship —
honest gaps beat fabricated grammars. A run whose tool no grammar knows
degrades to status `not_observed` with the basis string
「命令正常結束，結果未觀察到」 — never a silent promotion to passed
(措辭法: 缺資料 != 通過).

Structured carriers are NOT this table's business: the dict keys
exit_code / success / status found ANYWHERE in the result's raw twin JSON
are read by the derivation's SCHEMA PROBE (R15(1)) — no regex, no tool
name. This module only carries the prose-summary upgrade rows.

Entry shape (frozen by test_check_grammar_table_shape_and_starter_rows):
  {check: test|build|lint,          # the class the row may upgrade
   tool: <framework name>,          # documentation + pin identity ONLY —
                                    # the derivation never branches on it
   pattern: <regex source str>,     # matched against the OBSERVATION
                                    # CORPUS of one occurrence: the call's
                                    # structured command + "\n" + the
                                    # result's FULL raw-twin text (the
                                    # same single sweep; JSON-in-JSON
                                    # escaping tolerated via (?s) + \\\\*
                                    # quote-tolerant fragments)
                                    # M8: from this knife the command half
                                    # of the corpus is the _mask_shell_text
                                    # SYNTAX view (v0.0.8.1 costume law,
                                    # F-A1/F-A2/F-B5) and the planes are
                                    # joined by the NUL CORPUS_SEAM below;
                                    # a runner token required in the
                                    # command half is therefore invisible
                                    # inside quotes/heredoc/comment prose
   requires_zero_failure: bool}     # when True the row counts only if
                                    # FAILURE_SUMMARY_RE finds no NONZERO
                                    # failure evidence in the same corpus
                                    # (the failure scan keeps the PRE-M8
                                    # raw corpus — the guard is
                                    # deliberately unmasked)
   cite: <str>}                     # M8 citation law (owner brief 12/07):
                                    # every row carries the source that
                                    # proves its output format — official
                                    # docs/repo URL + accessed date for
                                    # M8-added runners; a format that
                                    # cannot be cited does not ship
                                    # (honest gaps beat fabricated
                                    # grammars). Starter rows keep their
                                    # ruling-provenance cite.
"""
import re

__all__ = ["CHECK_SUMMARY_GRAMMARS", "FAILURE_SUMMARY_RE",
           "NOT_OBSERVED_BASIS", "GIT_COMMIT_PROBE",
           "CHECK_COMMAND_CLASSES", "TEST_OBSERVED_PATTERN",
           "CORPUS_SEAM"]

#: The honest basis string shipped on a `not_observed` record whose
#: occurrence completed but produced no grammar-readable summary
#: (R14' tier 3; owner brief §3 措辭).
NOT_OBSERVED_BASIS = ("Command finished normally; "
                      "outcome not observed.")

#: Generic NONZERO failure evidence (count-anchored so a structural
#: `"error": null` field never fires it; `0 failed` never fires it —
#: the [1-9] lead digit is the discipline). Tool-agnostic by vocabulary.
FAILURE_SUMMARY_RE = re.compile(
    r"\b[1-9]\d*\s+(?:failed|failures?|errors?|problems?|failing)\b"
    r"|\b(?i:failed|failures?|errors?)\"?\s*[:=]\s*[1-9]\d*\b"
    r"|---\s*FAIL\b|\bFAILED\b|error TS\d+")

#: The step-layer "git-commit" evidence class probe (C9 evidence-class
#  vocabulary): a commit observed in the fact stream = a tool_call whose
#  STRUCTURED command names `git commit`. Lives here (data) so the
#  derivation module stays free of tool names.
GIT_COMMIT_PROBE = re.compile(r"\bgit commit\b")

# ------------------------------------------------ GLOBAL TEST-RECOGNITION ---
# v0.0.10 M7 (DEBT.md pool 4, owner ruling 12/07 「測試執行辨認表留全域、
# 不進 profile」): ALL test-execution recognition vocabulary — which
# commands run tests (hints plane), which runner names classify a command
# as a test (classifier plane), which summaries prove a pass (upgrade
# plane) — lives in THIS module and only here: the runner vocabulary is
# a language-axis GLOBAL policy, methodologies MUST NOT bind it, profiles
# may ONLY reference these rows. Before M7 the same knowledge sat split
# across steps.py:58 (the hints-plane pattern) and this file's tables —
# a pure RELOCATION, every pattern string below is byte-identical to its
# pre-M7 home and the design-§5.3 verbatim pins are re-homed here with
# provenance (tests/test_v010_m7_debt.py + the re-homed legs of
# tests/test_steps_pure.py::test_verification_patterns_are_design_verbatim).

#: The hints-plane TEST-OBSERVED recognition (design §5.3 verbatim CORE,
#: re-homed VERBATIM out of argus/steps.py at M7 — the second half of the
#: R15 placement law: the derivation carries zero vocabulary, data
#: decides). v0.0.10 M8 (this knife, owner intent 12/07 「支援更多語言/
#: 框架，越多越好」 + §9 平面歸屬法): the §5.3 core stays byte-intact at
#: the HEAD of the pattern and M8 APPENDS the cite-verified runner
#: vocabulary below — the append is the mandated expansion of the GLOBAL
#: recognition table (methodologies must not carry it; profiles
#: reference only). The gtest bare-binary form (`./foo_test`,
#: docs/adr cite in the row) joins on the CLASSIFIER plane only
#: (CHECK_COMMAND_CLASSES increment): a *_test token in prose would
#: over-declare hints; the upgrade needs the runner's own banner anyway.
TEST_OBSERVED_PATTERN = (
    # --- design §5.3 core, byte-frozen (test_verification_patterns_are_
    #     design_verbatim asserts the prefix) ---
    r"pytest|npm (run )?test|cargo test|vitest|jest"
    # --- M8 appended runners (each cite: the row below it) ---
    r"|\brspec\b"                       # rspec
    r"|\bphpunit\b"                     # phpunit
    r"|dotnet test"                     # dotnet (VSTest + MTP)
    r"|mvnw?\b[^\n]*\btest\b"            # Maven Surefire (mvn/mvnw)
    r"|gradlew?\b[^\n]*\btest\b"         # Gradle Test task
    r"|\bctest\b"                       # CTest
    r"|\bprove\b"                       # Perl prove (Test::Harness)
    r"|\bmix test\b"                    # Elixir ExUnit via mix
    r"|-m unittest\b"                   # Python unittest (discover)
    r"|\bnose2\b"                       # nose2
    r"|\bmocha\b")                      # mocha (node)

#: Command-classifier vocabulary (F-T3-R2 carry, ledger v0.0.7.1 T5): the
#: "which check class is this command?" regexes steps.CHECK_PATTERNS
#: compiles. Same R15 placement law as the summary rows above — tool
#: vocabulary lives in THIS module (data), the derivation in steps.py
#: compiles and iterates with ZERO framework names on its lines (pinned
#: by tests/test_v0071_verification.py::test_grammar_law_code_holds_no_tool_names,
#: whose source scan covers the CHECK_PATTERNS construction block since
#: this move). "test" carries only the INCREMENT over the hints-plane
#: pattern above (M7: the two planes' vocabulary now share ONE home —
#: steps.CHECK_PATTERNS composes TEST_OBSERVED_PATTERN + this increment,
#  the registered go grammar row stays REACHABLE).
CHECK_COMMAND_CLASSES = {
    # M8: the `_test` bare-binary arm cites the GoogleTest advanced.md
    # invocation table ("`./foo_test` Has no flag, and thus runs all its
    # tests") — a classifier-plane-only token (see TEST_OBSERVED_PATTERN
    # note: prose over-declaration stays off the hints plane).
    "test": r"go test|\b\w+_test\b",
    "build": (r"npm (run )?build|pnpm build|yarn build|cargo build|\bmake\b"
              r"|\bgradlew?\b|\bmsbuild\b|swift build|\btsc\b"),
    "lint": (r"\beslint\b|\bstylelint\b|\bruff\b|\bpylint\b|\bflake8\b"
             r"|\bprettier\b|npm (run )?lint|cargo clippy|golangci-lint"),
    "review": r"gh pr review|code[ _-]review|requesting-code-review",
}

#: The starter rows (R15(2) mandated inventory: pytest/vitest/jest/cargo/
#: go/eslint/tsc — 7 rows, patterns byte-frozen since v0.0.7.1; M8 added
#: 12 cite-verified runner rows below for a REGISTRY TOTAL OF 19, the
#: inventory count docs/architecture/methodology-evidence-profile.md §9
#: tracks). The silence tools (eslint, tsc) succeed by printing
#: nothing — their rows demand the tool token in the command half of the
#: corpus and an EMPTY output string field in the twin half, with the
#: zero-failure guard deciding the rest.
#: Shared fragment: an EMPTY output-string field in any serialization
#: plane of the twin (plain `"output": ""` or the JSON-in-JSON
#: `\"output\": \"\"` escape ladder) — the silence tools' success face.
_EMPTY_FIELD = (r'(?:\\)*"(?:output|text_excerpt)(?:\\)*"'
                r'\s*:\s*(?:\\)*"(?:\\)*"')

#: v0.0.10 M8 — the NUL seam the derivation (steps._grammar_promotes)
#: joins the observation planes WITH: MASKED COMMAND + CORPUS_SEAM +
#: TWIN TEXT + CORPUS_SEAM + deeper-plane strings. NUL cannot appear
#: inside the JSON-serialized twin planes (it serializes as an escape),
#: so a row pattern's `[^\x00]*` segment is an exact COMMAND-HALF scope:
#: "the runner name must appear in the shell SYNTAX of the command, not
#: in the result prose". The starter rows above predate the seam and
#: match the corpus as one flat text (byte-identical legacy semantics —
#: `.*` spans the seam; only the command half gained the mask).
CORPUS_SEAM = "\x00"

#: Builder of the M8 TWO-PLANE row idiom (see the M8 section comment):
#: `(?s)\A[^\x00]*<command>[^\x00]*\x00[\s\S]*?<summary>` — command half
#: anchored (the derivation masks it), summary found anywhere in the
#: RESULT planes after the seam.
def _runner_row(command, summary):
    return (r"(?s)\A[^\x00]*" + command + r"[^\x00]*\x00[\s\S]*?"
            + summary)

#: The Python unittest summary shape (docs.python.org/3/library/
#: unittest.html: 'Ran 3 tests in 0.000s' then a line-final 'OK'), shared
#: by the unittest and nose2 rows (nose2 rides the unittest runner's
#: exact output face — cite in the nose2 row). The '\nOK' seam-LINE
#: anchor (a line that STARTS exactly 'OK') makes failure faces
#: ('FAILED (failures=N)') and the zero-test face ('NO TESTS RAN')
#: unable to satisfy it, without mid-pattern global flags.
_UNITTEST_SUMMARY = r"Ran\s+[1-9]\d*\s+tests?\b[\s\S]*?\nOK\b"

CHECK_SUMMARY_GRAMMARS = [
    {"check": "test", "tool": "pytest",
     "pattern": r"(?s)\bpytest\b.*\b[1-9]\d* passed\b",
     "requires_zero_failure": True,
     "cite": "v0.0.7.1 R15(2) starter row — summary shape per owner "
             "brief §1 corpus; URL-cite law (M8) postdates this row"},
    {"check": "test", "tool": "vitest",
     "pattern": r"(?s)\bvitest\b.*\b[1-9]\d* passed\b",
     "requires_zero_failure": True,
     "cite": "v0.0.7.1 R15(2) starter row — summary shape per owner "
             "brief §1 corpus; URL-cite law (M8) postdates this row"},
    {"check": "test", "tool": "jest",
     "pattern": r"(?s)\bjest\b.*\b[1-9]\d* passed\b",
     "requires_zero_failure": True,
     "cite": "v0.0.7.1 R15(2) starter row — summary shape per owner "
             "brief §1 corpus; URL-cite law (M8) postdates this row"},
    {"check": "test", "tool": "cargo",
     "pattern": r"(?s)\bcargo test\b.*test result:\s*ok\.\s[1-9]\d* passed",
     "requires_zero_failure": True,
     "cite": "v0.0.7.1 R15(2) starter row — summary shape per owner "
             "brief §1 corpus; URL-cite law (M8) postdates this row"},
    {"check": "test", "tool": "go",
     # `ok  <pkg> <dur>` — tab-separated; the corpus carries both the
     # escaped and the unescaped planes, so tolerate either seam.
     "pattern": "(?s)\\bgo test\\b.*\\bok[\\s\\\\t]+[\\w./-]+",
     "requires_zero_failure": True,
     "cite": "v0.0.7.1 R15(2) starter row — summary shape per owner "
             "brief §1 corpus; URL-cite law (M8) postdates this row"},
    {"check": "lint", "tool": "eslint",
     # eslint's clean run prints nothing: an EMPTY output field in the
     # twin (either serialization plane, quote-escaping tolerant) + no
     # problem/error counts anywhere in the corpus.
     "pattern": ("(?s)\\beslint\\b.*" + _EMPTY_FIELD),
     "requires_zero_failure": True,
     "cite": "v0.0.7.1 R15(2) starter row — silence-tool shape per owner "
             "brief §1 corpus; URL-cite law (M8) postdates this row"},
    {"check": "build", "tool": "tsc",
     # tsc's clean run prints nothing (failures print `error TS####`,
     # already a FAILURE_SUMMARY_RE token).
     "pattern": ("(?s)\\btsc\\b.*" + _EMPTY_FIELD),
     "requires_zero_failure": True,
     "cite": "v0.0.7.1 R15(2) starter row — silence-tool shape per owner "
             "brief §1 corpus; URL-cite law (M8) postdates this row"},
    # ------------------------------------------------------------ M8 ---
    # v0.0.10 M8 (knife brief 12/07): the cite-verified runner expansion.
    # Every row below follows the M8 TWO-PLANE idiom built by _runner_row:
    # the runner NAME must live in the COMMAND half of the corpus (the
    # _mask_shell_text syntax view — a name that only ever appears inside
    # quotes/heredoc/comment prose declares nothing, the v0.0.8.1 F-A1/
    # A2/B5 costume law applied to the recognition breadth this knife
    # widens) and the cited SUMMARY must live in the RESULT half. The
    # zero-test exclusion is built into every summary: a leading count
    # demands [1-9] (mirror of the pytest exit-5 law — where the runner
    # signals "0 tests" with exit code 0 + prose, the prose simply does
    # not satisfy the pattern; the false-green pins in
    # tests/test_v010_m8_runners.py prove each exclusion).
    {"check": "test", "tool": "rspec",
     "pattern": _runner_row(r"\brspec\b",
                            r"\b[1-9]\d* examples?, 0 failures\b"),
     "requires_zero_failure": True,
     "cite": "https://rspec.info/features/7-0/rspec-rails/Getting-started/ "
             "(output 'ending with: 29 examples, 0 failures, 2 pending'; "
             "singular '1 example, 0 failures' form cited at https://"
             "rspec.info/documentation/3.12/rspec-core/ README) "
             "[accessed 2026-12-07]; false-green form '0 examples, "
             "0 failures' = same shape, count-anchored out"},
    {"check": "test", "tool": "phpunit",
     "pattern": _runner_row(r"\bphpunit\b",
                            r"OK \([1-9]\d* tests?, \d+ assertions?\)"),
     "requires_zero_failure": True,
     "cite": "https://docs.phpunit.de/en/13.4/textui.html ('OK (2 tests, "
             "2 assertions)'; the same page states the exit-code law: 'a "
             "run in which no test matched the selection, in which every "
             "test was skipped, or which was stopped before its first "
             "test can exit with 0' — hence the [1-9]-tests anchor; "
             "cross-cite https://phpunit.de/getting-started.html) "
             "[accessed 2026-12-07]"},
    {"check": "test", "tool": "dotnet",
     "pattern": _runner_row(r"dotnet test",
                            r"Passed![-\s]*Failed:\s*0,\s*Passed:\s*"
                            r"[1-9]\d*(?![\s\S]*Failed:\s*[1-9])"),
     "requires_zero_failure": True,
     "cite": "https://learn.microsoft.com/en-us/dotnet/core/tutorials/"
             "testing-with-cli ('Passed! - Failed: 0, Passed: 2, Skipped: "
             "0, Total: 2' — the VSTest/xUnit/NUnit/MSTest shared summary "
             "line; cross-cite https://learn.microsoft.com/en-us/dotnet/"
             "core/testing/microsoft-testing-platform-architecture, same "
             "shape in MTP) [accessed 2026-12-07]; exit-0 semantics per "
             "https://learn.microsoft.com/en-us/dotnet/core/tools/"
             "dotnet-test-vstest ('all executed tests passed' — zero "
             "executed included, hence Passed:[1-9] + the Failed:[1-9] "
             "lookahead) [accessed 2026-12-07]"},
    {"check": "test", "tool": "maven-surefire",
     # `mvnw?` — the wrapper spelling included (docs cite the plain
     # `mvn` form; mvnw is the same plugin face per the Maven Wrapper).
     "pattern": _runner_row(r"\bmvnw?\b",
                            r"Tests run:\s*[1-9]\d*,\s*Failures:\s*0,"
                            r"\s*Errors:\s*0(?![\s\S]*(?:Failures:"
                            r"\s*[1-9]|Errors:\s*[1-9]))"),
     "requires_zero_failure": True,
     "cite": "https://maven.apache.org/guides/getting-started/ ('Tests "
             "run: 1, Failures: 0, Errors: 0, Skipped: 0' under surefire"
             ":3.3.0:test) [accessed 2026-12-07]; false-green form 'mvn "
             "test -> No tests to run. / Tests run: 0, ... / BUILD "
             "SUCCESS' exit 0 — count-anchored out (community-"
             "documented zero case, e.g. https://stackoverflow.com/"
             "questions/6178583) [accessed 2026-12-07]"},
    {"check": "test", "tool": "gradle",
     # An EXECUTED `> Task :…:test` line (no UP-TO-DATE / NO-SOURCE /
     # FROM-CACHE suffix on that same line) is Gradle's own declaration
     # that the test task ran; exit 0 (tier-3 precondition) then means
     # BUILD SUCCESSFUL — Gradle prints no count on the green path.
     "pattern": _runner_row(
         r"\bgradlew?\b",
         r"> Task :(?:[\w.-]+:)*test\b(?![^\n]*(?:UP-TO-DATE"
         r"|NO-SOURCE|FROM-CACHE))[^\n]*\n"),
     "requires_zero_failure": True,
     "cite": "https://docs.gradle.org/current/userguide/"
             "command_line_interface.html ('> Task :…' execution lines "
             "and 'BUILD SUCCESSFUL in 0s'; cross-cite https://docs."
             "gradle.org/current/userguide/userguide_single.html showing "
             "'> Task :app:testClasses UP-TO-DATE' vs '> Task :app:test' "
             "— the suffix distinction this row pins) [accessed "
             "2026-12-07]"},
    {"check": "test", "tool": "gtest",
     # Two-plane idiom like the rest; the command arm cites the official
     # invocation table (GTEST binary names/flags or the advanced.md
     # `./foo_test` form), the summary is the self-identifying
     # [====…]/[  PASSED  ] banner pair.
     "pattern": _runner_row(
         r"(?:gtest|\b\w+_test\b|ctest)",
         r"\[\s*=+\s*\][\s\S]*?\[\s*PASSED\s*\]\s*[1-9]\d*\s+tests?\."),
     "requires_zero_failure": True,
     "cite": "https://google.github.io/googletest/primer.html ("
             "'[==========] … ran.' + '[  PASSED  ] …' summary; "
             "cross-cite https://github.com/google/googletest/blob/main/"
             "docs/advanced.md Colored Terminal Output: '[==========] 30 "
             "tests from 14 test suites ran. [ PASSED ] 28 tests.') "
             "[accessed 2026-12-07]; zero form '[  PASSED  ] 0 tests.' "
             "count-anchored out; invocation table ('./foo_test') cites "
             "the classifier increment [accessed 2026-12-07]"},
    {"check": "test", "tool": "ctest",
     "pattern": _runner_row(r"\bctest\b",
                            r"tests passed,\s*0 tests failed out of\s*"
                            r"[1-9]\d*"),
     "requires_zero_failure": True,
     "cite": "https://cmake.org/cmake/help/book/mastering-cmake/chapter/"
             "Testing%20With%20CMake%20and%20CTest.html ('100% tests "
             "passed, 0 tests failed out of 21') [accessed 2026-12-07]; "
             "false-green law cite: https://cmake.org/cmake/help/v4.3/"
             "manual/ctest.1.html --no-tests — 'If no tests were found, "
             "the default behavior of CTest is to always log an error "
             "message but to return an error code in script mode only' "
             "→ plain exit 0, so the 'out of [1-9]' anchor carries the "
             "exclusion [accessed 2026-12-07]"},
    {"check": "test", "tool": "prove",
     "pattern": _runner_row(
         r"\bprove\b",
         r"All tests successful\.[\s\S]*Files=[1-9]\d*,\s*Tests="
         r"[1-9]\d*[\s\S]*Result:\s*PASS\b(?!S)"),
     "requires_zero_failure": True,
     "cite": "https://perldoc.perl.org/Test2::Manual::Testing::"
             "Introduction ('All tests successful. Files=1, Tests=1, … "
             "Result: PASS'; Debian mirror https://manpages.debian.org/"
             "testing/perl-doc/Test2::Manual::Testing::Introduction."
             "3perl.en.html) [accessed 2026-12-07]; false-green cite: "
             "https://perldoc.perl.org/5.40.5/Test::Harness::Beyond "
             "('Files=0, Tests=0, … Result: NOTESTS') [accessed "
             "2026-12-07]"},
    {"check": "test", "tool": "mix",
     "pattern": _runner_row(r"\bmix test\b",
                            r"\b[1-9]\d*\s+tests?,\s*0 failures?\b"),
     "requires_zero_failure": True,
     "cite": "https://elixir.hexdocs.pm/main/introduction-to-mix.html "
             "('1 doctest, 1 test, 0 failures') [accessed 2026-12-07]; "
             "cross-cite https://phoenix.hexdocs.pm/1.7.2/testing.html "
             "('3 tests, 0 failures') [accessed 2026-12-07]; zero-"
             "failures-only form ('0 failures' with no test count) "
             "count-anchored out"},
    {"check": "test", "tool": "unittest",
     "pattern": _runner_row(r"-m unittest\b",
                            _UNITTEST_SUMMARY),
     "requires_zero_failure": True,
     "cite": "https://docs.python.org/3/library/unittest.html ('Ran 3 "
             "tests in 0.000s' + 'OK'; Test Discovery CLI section cites "
             "'python -m unittest discover') [accessed 2026-12-07]; "
             "false-green verified by LOCAL REPRO (CPython 3.13, empty "
             "dir): 'Ran 0 tests in 0.000s / NO TESTS RAN', exit 5 — "
             "both the count anchor and the ^OK$ line exclusion hold"},
    {"check": "test", "tool": "nose2",
     "pattern": _runner_row(r"\bnose2\b", _UNITTEST_SUMMARY),
     "requires_zero_failure": True,
     "cite": "https://docs.nose2.io/en/latest/index.html ('Ran 1 test in "
             "0.000s' + 'OK' — nose2 rides the unittest summary shape "
             "and fails with 'FAILED (failures=N)') [accessed 2026-12-07]"},
    {"check": "test", "tool": "mocha",
     "pattern": _runner_row(
         r"\bmocha\b",
         r"\b[1-9]\d*\s+passing\b(?![\s\S]*\b[1-9]\d*\s+failing\b)"),
     "requires_zero_failure": True,
     "cite": "https://mochajs.org/getting-started/ ('1 passing (9ms)') "
             "[accessed 2026-12-07]; epilogue shape cites https://mocha"
             ".js.org/api/reporters_base.js.html (' %d passing (%s)', "
             "prints '0 passing' when stats.passes is 0 — false-green "
             "form count-anchored out; a failing count rides the "
             "'failing' lookahead + the runner's nonzero exit) "
             "[accessed 2026-12-07]"},
]

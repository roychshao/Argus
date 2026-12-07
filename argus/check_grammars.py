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
one parametrized case per row). A run whose tool no grammar knows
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
   requires_zero_failure: bool}     # when True the row counts only if
                                    # FAILURE_SUMMARY_RE finds no NONZERO
                                    # failure evidence in the same corpus
"""
import re

__all__ = ["CHECK_SUMMARY_GRAMMARS", "FAILURE_SUMMARY_RE",
           "NOT_OBSERVED_BASIS", "GIT_COMMIT_PROBE",
           "CHECK_COMMAND_CLASSES", "TEST_OBSERVED_PATTERN"]

#: The honest basis string shipped on a `not_observed` record whose
#: occurrence completed but produced no grammar-readable summary
#: (R14' tier 3; owner brief §3 措辭).
NOT_OBSERVED_BASIS = ("Command finished normally; "
                      "outcome not observed.")

#: Generic NONZERO failure evidence (count-anchored so a structural
#: `"error": null` field never fires it; `0 failed` never fires it —
#: the [1-9] lead digit is the discipline). Tool-agnostic by vocabulary.
FAILURE_SUMMARY_RE = re.compile(
    r"\b[1-9]\d*\s+(?:failed|failures?|errors?|problems?)\b"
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

#: The hints-plane TEST-OBSERVED recognition (design §5.3 verbatim):
#: a command whose text matches this is "a test run observed". Moved
#: VERBATIM out of argus/steps.py at M7 (the second half of the R15
#: placement law — the derivation carries zero vocabulary, data decides).
TEST_OBSERVED_PATTERN = r"pytest|npm (run )?test|cargo test|vitest|jest"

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
    "test": r"go test",
    "build": (r"npm (run )?build|pnpm build|yarn build|cargo build|\bmake\b"
              r"|\bgradlew?\b|\bmsbuild\b|swift build|\btsc\b"),
    "lint": (r"\beslint\b|\bstylelint\b|\bruff\b|\bpylint\b|\bflake8\b"
             r"|\bprettier\b|npm (run )?lint|cargo clippy|golangci-lint"),
    "review": r"gh pr review|code[ _-]review|requesting-code-review",
}

#: The starter rows (R15(2) mandated inventory: pytest/vitest/jest/cargo/
#: go/eslint/tsc). The silence tools (eslint, tsc) succeed by printing
#: nothing — their rows demand the tool token in the command half of the
#: corpus and an EMPTY output string field in the twin half, with the
#: zero-failure guard deciding the rest.
#: Shared fragment: an EMPTY output-string field in any serialization
#: plane of the twin (plain `"output": ""` or the JSON-in-JSON
#: `\"output\": \"\"` escape ladder) — the silence tools' success face.
_EMPTY_FIELD = (r'(?:\\)*"(?:output|text_excerpt)(?:\\)*"'
                r'\s*:\s*(?:\\)*"(?:\\)*"')

CHECK_SUMMARY_GRAMMARS = [
    {"check": "test", "tool": "pytest",
     "pattern": r"(?s)\bpytest\b.*\b[1-9]\d* passed\b",
     "requires_zero_failure": True},
    {"check": "test", "tool": "vitest",
     "pattern": r"(?s)\bvitest\b.*\b[1-9]\d* passed\b",
     "requires_zero_failure": True},
    {"check": "test", "tool": "jest",
     "pattern": r"(?s)\bjest\b.*\b[1-9]\d* passed\b",
     "requires_zero_failure": True},
    {"check": "test", "tool": "cargo",
     "pattern": r"(?s)\bcargo test\b.*test result:\s*ok\.\s[1-9]\d* passed",
     "requires_zero_failure": True},
    {"check": "test", "tool": "go",
     # `ok  <pkg> <dur>` — tab-separated; the corpus carries both the
     # escaped and the unescaped planes, so tolerate either seam.
     "pattern": "(?s)\\bgo test\\b.*\\bok[\\s\\\\t]+[\\w./-]+",
     "requires_zero_failure": True},
    {"check": "lint", "tool": "eslint",
     # eslint's clean run prints nothing: an EMPTY output field in the
     # twin (either serialization plane, quote-escaping tolerant) + no
     # problem/error counts anywhere in the corpus.
     "pattern": ("(?s)\\beslint\\b.*" + _EMPTY_FIELD),
     "requires_zero_failure": True},
    {"check": "build", "tool": "tsc",
     # tsc's clean run prints nothing (failures print `error TS####`,
     # already a FAILURE_SUMMARY_RE token).
     "pattern": ("(?s)\\btsc\\b.*" + _EMPTY_FIELD),
     "requires_zero_failure": True},
]

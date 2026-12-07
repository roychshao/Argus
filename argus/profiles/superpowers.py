"""argus/profiles/superpowers.py — the SUPERPOWERS Methodology Evidence
Profile (v0.0.10 M2 port; the first full Profile — Path C reference,
methodology-migration.md §4.1).

Six blocks, every row EXTRACTED — not duplicated — from the five
scattered sources (migration §1), per owner ruling 12/07 (「把 superpowers
做出來再跟原版對照」; acceptance = wire byte-golden, docs/evidence/
v010-m2/). Provenance per block (source file:line at pre-port tip
8b51f41; the M-3 regex strings are moved VERBATIM — contract §2 sentinel
included):

* identity      <- argus/adapters/superpowers.py:42 (_MARKER_RE;
                   VERIFIED@hermes git.14c58b5) + :178 (SP-STRONG-02 =
                   the declared-corroboration path -> declared_ok)
* grammar       <- argus/evidence_grammar.py:102 (SDD_PLAN_ROOT), :114
                   (SDD_CONTRACT_FILES), :145 (LEDGER_LINES), :329
                   (SDD_SCRIPTS), :470 (CLAIMS); check rows <-
                   argus/check_grammars.py:98 (CHECK_SUMMARY_GRAMMARS,
                   R15(2)). The rows below are DERIVED from those tables
                   at import (re-reading `.pattern` of the compiled
                   rows): zero dual source by construction. Channel
                   grammar (WRITE_CHANNELS/APPEND_CHANNELS :364/:390)
                   and the shared matcher/_mask_shell_text (:211) stay
                   in the module (migration §1(2): cross-profile
                   mechanism).
* workflow      <- argus/adapters/superpowers.py:127 (WORKFLOW), :149
                   (PHASE_ORDER), :235 (EVIDENCE_CLASSES), :255
                   (SKILL_STEPS), :450 (STAGE_DIRECT_SKILLS — stage-
                   direct skills carry NO entry in skill_steps: absence
                   is the honest shape, never an invented step)
* conformance   <- argus/adapters/superpowers.py:170 (RULES incl. each
                   rule's counterexample_fixture) + the pin-test roster
                   of the grammar families; provenance string from
                   :223 (SKILL_STEPS_PROVENANCE)
* gating        <- argus/backend/query.py:1145 + evidence_grammar.py:109
                   (EVIDENCE_METHODOLOGIES = the identity-membership
                   seam) -> identity_scoped verbatim (§15 law; §18 keeps
                   it unchanged for superpowers)

`argus/adapters/superpowers.py` RETIRES to a compatibility shim: it
re-exports every name below (import identity across the registry
crossing and the adapter's own tests is the M-1/M-3 pin law) and keeps
its pure detection/rewrite FUNCTIONS, which are identity-plane CODE,
not profile data (spec §3: profiles carry no judgment).

This module registers NOTHING by itself (pure data leaf — §19); the
built-in merge rides the registry's built-in seam (runtimes_registry,
module tail) because normalizers/ is the permanent pure-read-plane
red line (profile spec §7.4). It imports stdlib plus the two pure
grammar leaves (the §20 extraction edge).
"""
import re

from argus import check_grammars as _cg
from argus import evidence_grammar as _eg

from . import (ConformanceBlock, GatingBlock, GrammarBlock, IdentityBlock,
               MetaBlock, Profile, WorkflowBlock)

__all__ = ["PROFILE", "WORKFLOW", "PHASE_ORDER", "SKILL_STEPS",
           "SKILL_STEPS_PROVENANCE", "EVIDENCE_CLASSES",
           "STAGE_DIRECT_SKILLS", "RULES", "CONFIDENCE_BY_TIER",
           "AMBIGUOUS_RULE_IDS", "MARKER_PATTERN", "_MARKER_RE"]

# ------------------------------------------------------------ identity ----
# The marker regex moved VERBATIM from argus/adapters/superpowers.py:42
# (contracts/semantic-pipeline.md §2 sentinel string; VERIFIED@hermes
# main git.14c58b5 probe of 2026-11-30). The compiled object below is
# the ONE object the registry fingerprint aggregate binds
# (interpretation.FINGERPRINTS["superpowers"] is _MARKER_RE — M-3 pin
# kept green through the shim re-export): profile identity.fingerprints
# is the authority, RuntimeSpec.fingerprints bridges to it (owner
# ruling 12/07, single-adaptation-point law M-6).
MARKER_PATTERN = 'superpowers:[A-Za-z0-9][A-Za-z0-9._-]*'

_MARKER_RE = re.compile(MARKER_PATTERN)

# ------------------------------------------------------------ workflow ----
# Moved verbatim from argus/adapters/superpowers.py (banner comments
# travel with each table; the adapter's §5.1/v0.0.7.1 provenance law
# — tests pin the full tables and the object identity across the
# registry crossing — stays green through the shim).

#: skill -> phase for the 15 superpowers skills (product-content
#: inventory, design §5.1; enumeration order transports the rail
#: grammar: bootstrap rides the fixed FIRST row, the six workflow
#: phases follow in PHASE_ORDER, meta is not a workflow phase).
WORKFLOW = {'using-superpowers': 'bootstrap',
 'brainstorming': 'design',
 'writing-plans': 'plan',
 'using-git-worktrees': 'setup',
 'executing-plans': 'implement',
 'subagent-driven-development': 'implement',
 'dispatching-parallel-agents': 'implement',
 'test-driven-development': 'implement',
 'systematic-debugging': 'implement',
 'requesting-code-review': 'review',
 'receiving-code-review': 'review',
 'finishing-a-development-branch': 'finish',
 'verification-before-completion': 'finish',
 'writing-skills': 'meta',
 'diagnosing-superpowers': 'meta'}

# ---- moved verbatim from argus/adapters/superpowers.py ----

#: The workflow phases proper (design §5.1 minus bootstrap/meta): fixed
#: sequence for the phase rail; bootstrap/meta are reserved group
#: labels and never participate in the rework (order_notes) comparison.
PHASE_ORDER = ('design', 'plan', 'setup', 'implement', 'review', 'finish')

# ---- moved verbatim from argus/adapters/superpowers.py ----

#: The frozen evidence-class vocabulary a step may cite — OBSERVABILITY
#: CATEGORIES of the canonical event surface, never per-run claims.
EVIDENCE_CLASSES = ('skill-marker',
 'declared',
 'tool-call',
 'tool-result',
 'test-run',
 'git-commit',
 'artifact',
 'message',
 'delegation',
 'status')

# ---- moved verbatim from argus/adapters/superpowers.py ----

#: PROVENANCE (SKILL_STEPS, verbatim from adapters :223):
SKILL_STEPS_PROVENANCE = ('controller 12/03 plugin-native inventory (design C9); T1 12/03 verbatim file-check '
 'of 15/15 SKILL.md through the Hermes skill carrier; v0.0.8 T3: 12/04 extractor '
 're-pull via the authorized skill_view channel — 52/52 verbatim MATCH, zero drift; '
 "titles now carry the files' English wording (evidence: "
 'docs/evidence/skill-step-inventory-2026-12-04.md)')

# ---- moved verbatim from argus/adapters/superpowers.py ----

#: skill -> its explicit numbered steps, transcribed from the skill's
#: own SKILL.md (title = the file's VERBATIM English step name, v0.0.8
#: T3 ruling 2A). 43 numbered rows + honest stage-direct absences.
SKILL_STEPS = {'brainstorming': [{'step_id': 'brainstorming:1',
                    'title': 'Lay out the approaches in a message of their own, and '
                             'have your human partner pick one (see Lay out the '
                             'approaches).',
                    'evidence': ['message'],
                    'observable': True},
                   {'step_id': 'brainstorming:2',
                    'title': 'Write the design doc, short or full (see Size the Work).',
                    'evidence': ['artifact'],
                    'observable': True},
                   {'step_id': 'brainstorming:3',
                    'title': 'Get their approval of that doc.',
                    'evidence': ['message'],
                    'observable': True},
                   {'step_id': 'brainstorming:4',
                    'title': 'Invoke the superpowers:writing-plans skill.',
                    'evidence': ['skill-marker', 'tool-call'],
                    'observable': True}],
 'using-git-worktrees': [{'step_id': 'using-git-worktrees:1',
                          'title': 'Step 0: Detect Existing Isolation',
                          'evidence': ['tool-call', 'tool-result'],
                          'observable': True},
                         {'step_id': 'using-git-worktrees:2',
                          'title': 'Step 1: Create Isolated Workspace',
                          'evidence': ['tool-call', 'tool-result', 'artifact'],
                          'observable': True},
                         {'step_id': 'using-git-worktrees:3',
                          'title': 'Step 2: Project Setup',
                          'evidence': ['tool-call', 'tool-result'],
                          'observable': True},
                         {'step_id': 'using-git-worktrees:4',
                          'title': 'Step 3: Verify Clean Baseline',
                          'evidence': ['tool-call', 'tool-result', 'test-run'],
                          'observable': True}],
 'executing-plans': [{'step_id': 'executing-plans:1',
                      'title': '1. Take the task',
                      'evidence': ['tool-call'],
                      'observable': True},
                     {'step_id': 'executing-plans:2',
                      'title': '2. Work the steps',
                      'evidence': ['tool-call',
                                   'tool-result',
                                   'test-run',
                                   'git-commit'],
                      'observable': True},
                     {'step_id': 'executing-plans:3',
                      'title': '3. The completion contract',
                      'evidence': ['tool-call', 'tool-result'],
                      'observable': True},
                     {'step_id': 'executing-plans:4',
                      'title': '4. Complete the task',
                      'evidence': ['tool-call',
                                   'tool-result',
                                   'artifact',
                                   'git-commit'],
                      'observable': True}],
 'subagent-driven-development': [{'step_id': 'subagent-driven-development:1',
                                  'title': '1. Dispatch the implementer',
                                  'evidence': ['tool-call', 'delegation'],
                                  'observable': True},
                                 {'step_id': 'subagent-driven-development:2',
                                  'title': '2. Handle the report',
                                  'evidence': ['message', 'artifact'],
                                  'observable': True},
                                 {'step_id': 'subagent-driven-development:3',
                                  'title': '3. Review the task',
                                  'evidence': ['delegation', 'tool-call'],
                                  'observable': True},
                                 {'step_id': 'subagent-driven-development:4',
                                  'title': '4. The fix loop',
                                  'evidence': ['delegation', 'tool-call', 'git-commit'],
                                  'observable': True},
                                 {'step_id': 'subagent-driven-development:5',
                                  'title': '5. Complete the task',
                                  'evidence': ['artifact'],
                                  'observable': True}],
 'dispatching-parallel-agents': [{'step_id': 'dispatching-parallel-agents:1',
                                  'title': '1. Identify Independent Domains',
                                  'evidence': ['tool-call', 'test-run'],
                                  'observable': True},
                                 {'step_id': 'dispatching-parallel-agents:2',
                                  'title': '2. Create Focused Agent Tasks',
                                  'evidence': ['tool-call', 'message'],
                                  'observable': True},
                                 {'step_id': 'dispatching-parallel-agents:3',
                                  'title': '3. Dispatch in Parallel',
                                  'evidence': ['delegation'],
                                  'observable': True},
                                 {'step_id': 'dispatching-parallel-agents:4',
                                  'title': '4. Review and Integrate',
                                  'evidence': ['tool-call',
                                               'tool-result',
                                               'test-run',
                                               'git-commit'],
                                  'observable': True}],
 'systematic-debugging': [{'step_id': 'systematic-debugging:1',
                           'title': 'Phase 1: Root Cause Investigation',
                           'evidence': ['tool-call', 'tool-result', 'test-run'],
                           'observable': True},
                          {'step_id': 'systematic-debugging:2',
                           'title': 'Phase 2: Pattern Analysis',
                           'evidence': ['tool-call'],
                           'observable': True},
                          {'step_id': 'systematic-debugging:3',
                           'title': 'Phase 3: Hypothesis and Testing',
                           'evidence': ['tool-call', 'test-run'],
                           'observable': True},
                          {'step_id': 'systematic-debugging:4',
                           'title': 'Phase 4: Implementation',
                           'evidence': ['tool-call',
                                        'tool-result',
                                        'test-run',
                                        'git-commit'],
                           'observable': True}],
 'requesting-code-review': [{'step_id': 'requesting-code-review:1',
                             'title': '1. Get git SHAs:',
                             'evidence': ['tool-call', 'tool-result'],
                             'observable': True},
                            {'step_id': 'requesting-code-review:2',
                             'title': '2. Dispatch code reviewer subagent:',
                             'evidence': ['delegation'],
                             'observable': True},
                            {'step_id': 'requesting-code-review:3',
                             'title': '3. Act on feedback:',
                             'evidence': ['git-commit', 'message'],
                             'observable': True}],
 'receiving-code-review': [{'step_id': 'receiving-code-review:1',
                            'title': 'READ: Complete feedback without reacting',
                            'evidence': [],
                            'observable': False},
                           {'step_id': 'receiving-code-review:2',
                            'title': 'UNDERSTAND: Restate requirement in own words (or '
                                     'ask)',
                            'evidence': [],
                            'observable': False},
                           {'step_id': 'receiving-code-review:3',
                            'title': 'VERIFY: Check against codebase reality',
                            'evidence': ['tool-call'],
                            'observable': True},
                           {'step_id': 'receiving-code-review:4',
                            'title': 'EVALUATE: Technically sound for THIS codebase?',
                            'evidence': [],
                            'observable': False},
                           {'step_id': 'receiving-code-review:5',
                            'title': 'RESPOND: Technical acknowledgment or reasoned '
                                     'pushback',
                            'evidence': ['message'],
                            'observable': True},
                           {'step_id': 'receiving-code-review:6',
                            'title': 'IMPLEMENT: One item at a time, test each',
                            'evidence': ['tool-call', 'tool-result', 'git-commit'],
                            'observable': True}],
 'finishing-a-development-branch': [{'step_id': 'finishing-a-development-branch:1',
                                     'title': 'Step 1: Verify Tests',
                                     'evidence': ['tool-call',
                                                  'tool-result',
                                                  'test-run'],
                                     'observable': True},
                                    {'step_id': 'finishing-a-development-branch:2',
                                     'title': 'Step 2: Detect Environment',
                                     'evidence': ['tool-call', 'tool-result'],
                                     'observable': True},
                                    {'step_id': 'finishing-a-development-branch:3',
                                     'title': 'Step 3: Determine Base Branch',
                                     'evidence': ['tool-call', 'message'],
                                     'observable': True},
                                    {'step_id': 'finishing-a-development-branch:4',
                                     'title': 'Step 4: Present Options',
                                     'evidence': ['message'],
                                     'observable': True},
                                    {'step_id': 'finishing-a-development-branch:5',
                                     'title': 'Step 5: Execute Choice',
                                     'evidence': ['tool-call', 'git-commit'],
                                     'observable': True},
                                    {'step_id': 'finishing-a-development-branch:6',
                                     'title': 'Step 6: Cleanup Workspace',
                                     'evidence': ['tool-call', 'tool-result'],
                                     'observable': True}],
 'verification-before-completion': [{'step_id': 'verification-before-completion:1',
                                     'title': '1. IDENTIFY: What command proves this '
                                              'claim?',
                                     'evidence': [],
                                     'observable': False},
                                    {'step_id': 'verification-before-completion:2',
                                     'title': '2. RUN: Execute the FULL command '
                                              '(fresh, complete)',
                                     'evidence': ['tool-call', 'tool-result'],
                                     'observable': True},
                                    {'step_id': 'verification-before-completion:3',
                                     'title': '3. READ: Full output, check exit code, '
                                              'count failures',
                                     'evidence': ['tool-result'],
                                     'observable': True},
                                    {'step_id': 'verification-before-completion:4',
                                     'title': '4. VERIFY: Does output confirm the '
                                              'claim?',
                                     'evidence': [],
                                     'observable': False},
                                    {'step_id': 'verification-before-completion:5',
                                     'title': '5. ONLY THEN: Make the claim',
                                     'evidence': ['message'],
                                     'observable': True}],
 'diagnosing-superpowers': [{'step_id': 'diagnosing-superpowers:1',
                             'title': 'Problem intake.',
                             'evidence': ['message'],
                             'observable': True},
                            {'step_id': 'diagnosing-superpowers:2',
                             'title': 'Locate.',
                             'evidence': ['tool-call', 'artifact'],
                             'observable': True},
                            {'step_id': 'diagnosing-superpowers:3',
                             'title': 'Triage.',
                             'evidence': ['delegation', 'tool-call'],
                             'observable': True},
                            {'step_id': 'diagnosing-superpowers:4',
                             'title': 'Report.',
                             'evidence': ['artifact', 'message'],
                             'observable': True},
                            {'step_id': 'diagnosing-superpowers:5',
                             'title': 'GitHub issues — when report §7 says possible or '
                                      'likely, or your partner asks.',
                             'evidence': ['tool-call', 'message'],
                             'observable': True},
                            {'step_id': 'diagnosing-superpowers:6',
                             'title': 'Export — only when your partner asks for a '
                                      'bundle; never build one unprompted.',
                             'evidence': ['artifact', 'delegation'],
                             'observable': True},
                            {'step_id': 'diagnosing-superpowers:7',
                             'title': 'Similar sessions — when asked.',
                             'evidence': ['tool-call', 'delegation'],
                             'observable': True}]}

# ---- moved verbatim from argus/adapters/superpowers.py ----

#: The four skills whose real SKILL.md carries NO explicit numbered
#: step list — they render stage-direct, honestly (design C9). They
#: simply have NO entry in SKILL_STEPS above: absence is the shape.
STAGE_DIRECT_SKILLS = ('using-superpowers', 'writing-plans', 'test-driven-development', 'writing-skills')

# ---- moved verbatim from argus/adapters/superpowers.py ----

# ---------------------------------------------------------- conformance ---
# The RULES inventory (detection-rule data, v0.0.7.1 T1 evidence
# classification; CONFIDENCE_BY_TIER = R12 law, AMBIGUOUS_RULE_IDS =
# brief §2 / design C4) moved verbatim from argus/adapters/superpowers.py.
CONFIDENCE_BY_TIER = {'strong': 'high', 'medium': 'medium', 'weak': 'low'}

# ---- moved verbatim from argus/adapters/superpowers.py ----

RULES = [{'id': 'SP-STRONG-01',
  'tier': 'strong',
  'confidence': 'high',
  'pattern': 'superpowers:[A-Za-z0-9][A-Za-z0-9._-]*',
  'basis': "skill marker in an event's RAW full text — the registered fingerprint "
           "channel (this adapter's _MARKER_RE object)",
  'counterexample_fixture': 'test_weak_prose_mention_never_recognized'},
 {'id': 'SP-STRONG-02',
  'tier': 'strong',
  'confidence': 'high',
  'predicate': 'declared_name_matches_registered_adapter',
  'basis': 'a declared methodology name that IS a registered fingerprint id — '
           'declaration corroborated by registration',
  'counterexample_fixture': 'test_unregister_reverts_honestly'},
 {'id': 'SP-MEDIUM-01',
  'tier': 'medium',
  'confidence': 'medium',
  'predicate': 'consistent_fingerprint_sequence',
  'basis': 'multiple consistent methodology fingerprints in a context-plausible '
           'WORKFLOW order — auxiliary evidence ONLY; never decides recognized on its '
           'own',
  'counterexample_fixture': 'test_medium_or_weak_mix_never_reports_conflict'},
 {'id': 'SP-WEAK-01',
  'tier': 'weak',
  'confidence': 'low',
  'predicate': 'prose_mention_of_skill_or_flow',
  'basis': 'textual mentions of plan/review/test or skill NAMES in prose, filenames, '
           'or workflow similarity — MUST NOT establish Superpowers alone',
  'counterexample_fixture': 'test_weak_prose_mention_never_recognized'},
 {'id': 'SP-WEAK-02',
  'tier': 'weak',
  'confidence': 'low',
  'predicate': 'generic_tool_usage_pattern',
  'basis': 'generic tool use (git, pytest, file edits) shared by every methodology — '
           'no attribution power',
  'counterexample_fixture': 'test_generic_tool_use_never_recognized'}]

# ---- moved verbatim from argus/adapters/superpowers.py ----

AMBIGUOUS_RULE_IDS = ('SP-STRONG-01', 'SP-STRONG-02')

# ---- moved verbatim from argus/adapters/superpowers.py ----

# ------------------------------------------------------------- grammar ----
# EVERY row below is an EXTRACTION expression over the serving grammar
# module — `.pattern` of the compiled rows, values verbatim by
# construction (M-5: the port diff moves knowledge, never edits it).
# Provenance cites the source table; the cite rides each row.

_CONTRACT_PATH_ROWS = tuple(
    {"pattern": re.escape(_eg.SDD_PLAN_ROOT) + r"[^/]+/(?:" + r["file"] + ")",
     "cite": r["cite"] + " [contract root " + _eg.SDD_PLAN_ROOT +
             " — evidence_grammar.py:102]"}
    for r in _eg.SDD_CONTRACT_FILES)

_LINE_ROWS = tuple(
    {"kind": r["kind"], "pattern": r["pattern"].pattern, "cite": r["cite"]}
    for r in _eg.LEDGER_LINES)

_SCRIPT_ROWS = tuple(
    ({"name": r["name"], "invoke_pattern": r["pattern"].pattern,
      "task_arg": r["task_arg"].pattern, "cite": r["cite"]}
     if r["task_arg"] is not None else
     {"name": r["name"], "invoke_pattern": r["pattern"].pattern,
      "cite": r["cite"]})
    for r in _eg.SDD_SCRIPTS)

_CLAIM_ROWS = tuple(
    {"kind": r["kind"], "pattern": r["pattern"].pattern, "cite": r["cite"]}
    for r in _eg.CLAIMS)

#: framework check-summary upgrade rows — global, framework-neutral
#: SERVICE table (migration §1(3): the serving consumer
#: steps.derive_verifications keeps reading check_grammars directly;
#: these rows complete the profile's REGISTRATION BOOK).
_CHECK_ROWS = tuple(
    {"check": r["check"], "tool": r["tool"], "pattern": r["pattern"],
     "requires_zero_failure": r["requires_zero_failure"],
     # M8 cite law: the ROW is the single source of its citation — the
     # profile references it, carrying no private provenance text.
     "cite": r["cite"]}
    for r in _cg.CHECK_SUMMARY_GRAMMARS)

# ---------------------------------------------------- conformance rows ----
# TCK-style coverage matrix: EVERY grammar row names the shipped pin
# test that proves its shape; the detection rules name their near-
# counterexample fixtures (adapters RULES.counterexample_fixture).
# Existence of every test_id is verified at pytest collection by
# tests/test_v010_m2_port.py::test_conformance_test_ids_exist (§20).

_PIN_TESTS = {
    "contract_paths": "tests/test_v0081_evidence.py::"
                      "test_contract_path_union_is_the_design_verbatim",
    "lines": "tests/test_v0081_evidence.py::test_ledger_line_each_kind_positive",
    "scripts": "tests/test_v0081_evidence.py::test_script_command_grammar",
    "claims": "tests/test_v0081_evidence.py::test_claim_only_prose_never_promotes",
    "checks": "tests/test_v0071_verification.py::"
              "test_check_grammar_rows_each_pinned",
}

_PINS = tuple({"grammar_row": f"{slot}[{i}]", "test_id": _PIN_TESTS[slot]}
              for slot, rows in (("contract_paths", _CONTRACT_PATH_ROWS),
                                 ("lines", _LINE_ROWS),
                                 ("scripts", _SCRIPT_ROWS),
                                 ("claims", _CLAIM_ROWS),
                                 ("checks", _CHECK_ROWS))
              for i, _ in enumerate(rows))

#: where each counterexample fixture actually lives (the RULES table
#: names bare test functions — the profile rows carry resolvable ids;
#: SP-STRONG-02's revert proof lives in the extensibility suite).
_CEX_FILES = {"SP-STRONG-02": "tests/test_extensibility_fake_methodology.py"}

_COUNTEREXAMPLES = tuple(
    {"rule": r["id"],
     "test_id": _CEX_FILES.get(r["id"], "tests/test_v0071_detection.py")
                + "::" + r["counterexample_fixture"]}
    for r in RULES)

# ------------------------------------------------------- the PROFILE ----
PROFILE = Profile(
    meta=MetaBlock(version=1, id="superpowers", stability="stable",
                   display_name="Superpowers"),
    identity=IdentityBlock(
        version=1,
        fingerprints=({"pattern": MARKER_PATTERN,
                       "cite": "contracts/semantic-pipeline.md §Evidence"
                               " (identity-plane sentinel, verbatim); "
                               "VERIFIED@hermes git.14c58b5; moved from "
                               "argus/adapters/superpowers.py:42"},),
        declared_ok=True),                       # SP-STRONG-02 path
    grammar=GrammarBlock(
        version=1,
        contract_paths=_CONTRACT_PATH_ROWS,
        lines=_LINE_ROWS,
        scripts=_SCRIPT_ROWS,
        claims=_CLAIM_ROWS,
        checks=_CHECK_ROWS),
    workflow=WorkflowBlock(
        version=1,
        # {phase: description} derived PURELY from the skill->phase
        # table (no invented prose): every phase names the skills that
        # ride it, bootstrap/meta included as reserved groups.
        phases={phase: "skills: " + ", ".join(
                    sorted(s for s, p in WORKFLOW.items() if p == phase))
                for phase in sorted(set(WORKFLOW.values()))},
        phase_order=PHASE_ORDER,
        skill_steps=SKILL_STEPS,
        evidence_classes=EVIDENCE_CLASSES),
    conformance=ConformanceBlock(
        version=1,
        pins=_PINS,
        counterexamples=_COUNTEREXAMPLES,
        provenance=(SKILL_STEPS_PROVENANCE +
                    "; grammar rows extracted from "
                    "argus/evidence_grammar.py / argus/check_grammars.py "
                    "at import (zero dual source); ledger fix-round "
                    "CAPTURE regex (_eg.FIX_ROUND_RE, :190) stays a row "
                    "of that table's plane — rework reads it there "
                    "(R15 extended), not a profile lines row (capture "
                    "groups != ledger-line shapes)")),
    gating=GatingBlock(
        version=1,
        observation_gate="identity_scoped"),     # §15/§18: superpowers
        # rides identity; the grammar_scoped branch is P-091 (later knife)
)

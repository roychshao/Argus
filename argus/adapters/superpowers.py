"""Superpowers adapter: neutral Run -> superpowers-shaped Run (pure, Task 4).

Detection (plan Task 4): ``methodology="superpowers"`` iff a transcript turn
shows a skill load of a ``superpowers:`` sibling — marker text
``skill_view("superpowers:`` or ``superpowers:<name>`` appearing in tool
args/results.  Since v0.0.1.1 every ``ToolCall`` also carries ``args`` (the
JSON-arguments excerpt, where the verified real format keeps the
``skill_view`` marker), so markers inside call arguments are detectable too.
The marker surfaces in the trace model in these places, all scanned here:

  * ``ToolCall.name`` — the tool name (``skill_view`` alone is NOT a
    marker — no colon, no match);
  * ``ToolCall.args`` — the arguments excerpt, where the verified real
    format keeps the marker (``{"name": "superpowers:<x>"}``);
  * a child's goal (first user message) — delegate prompts reference the skill,
    e.g. ``... use superpowers:requesting-code-review``;
  * a delegate result summary string.

Rewrites: ``kind="other"`` DELEGATE stages (``Stage.name == ""`` as set by
sources; the main-agent stage ``name="main"`` is never touched) become
``kind="review"`` when the child goal/first-user-message contains ``review`` /
``VERDICT`` (word-start match, so "preview" doesn't count), else
``kind="plan_task"``.  ``Stage.name`` = goal's first 60 chars.  A non-matching
run passes through as the SAME object, untouched.

This is the layer hephaestus later joins as a sibling adapter (see
argus/adapters/__init__.py).  No I/O lives in this module.
"""

import dataclasses
import re

# Interface constant (v0.0.2 Task 4, argus.interfaces.MethodologyAdapter);
# the classify/detect logic below is untouched by the seam declaration.
methodology_id = "superpowers"

# `superpowers:<name>` — also covers the `skill_view("superpowers:` form,
# which contains the same substring.  VERIFIED@hermes main git.14c58b5
# (2026-11-30 probe): the marker rides in skill_view/delegate arguments.
# This regex is the adapter's single source of truth — tests pin it and
# guard against duplicate marker literals elsewhere in the codebase.
_MARKER_RE = re.compile(r"superpowers:[A-Za-z0-9][A-Za-z0-9._-]*")

# Review discriminators on the child goal.  Word-start so plan-task goals like
# "add a preview widget" are not mislabeled; VERDICT is superpowers' review
# contract keyword.
_REVIEW_RE = re.compile(r"\breview|\bverdict", re.IGNORECASE)

_NAME_LIMIT = 60  # plan: Stage.name = goal's first 60 chars


def _run_strings(run):
    """Every free-text slot of one Run where a marker could survive sources."""
    if run.title:
        yield run.title
    for stage in run.stages:
        worker = stage.worker
        if worker is None:
            continue
        for text in (worker.goal, worker.summary, worker.model):
            if text:
                yield text
        for call in worker.tools:
            if call.name:
                yield call.name
            # v0.0.1.1: with the real format the marker text lives in the
            # call's JSON arguments (skill_view {"name": "superpowers:..."})
            # — ToolCall.args makes it visible without I/O in this layer.
            if getattr(call, "args", None):
                yield call.args


def detect_superpowers(run, children=None):
    """True iff any transcript turn in this run graph shows a superpowers skill load."""
    if any(_MARKER_RE.search(s) for s in _run_strings(run)):
        return True
    for child in (children or {}).values():
        if detect_superpowers(child, None):  # children carry no grandchildren here
            return True
    return False


def _goal_text(stage, child):
    """Child goal / first user message, best-effort; None when unlinked."""
    if stage.worker and stage.worker.goal:
        return stage.worker.goal
    if child is not None and child.title:
        return child.title
    return None


def _reclassify_delegate(stage, children):
    child = None
    if stage.worker and stage.worker.session_id:
        child = children.get(stage.worker.session_id)
    goal = _goal_text(stage, child)
    kind = "review" if goal and _REVIEW_RE.search(goal) else "plan_task"
    return dataclasses.replace(stage, kind=kind, name=goal[:_NAME_LIMIT] if goal else "")


def classify(run, children=None):
    """Return ``run`` labeled/rewritten per superpowers semantics, or the
    identical object when the run doesn't match.  Pure: mutates nothing."""
    children = children or {}
    if not detect_superpowers(run, children):
        return run
    stages = [
        _reclassify_delegate(stage, children)
        if stage.kind == "other" and stage.name == ""
        else stage
        for stage in run.stages
    ]
    return dataclasses.replace(run, methodology="superpowers", stages=stages)


# ------------------------------------------------- workflow descriptor (v0.0.6)
# THE product-content inventory (design §5.1): skill -> phase for the 15
# superpowers skills as they exist today.  Single source of truth in the same
# discipline as _MARKER_RE — tests/test_superpowers_adapter.py pins the full
# table, and no other module may hold a copy (argus/steps.py stays
# methodology-neutral per ADR-0003; it consumes this dict as plain data).
#
# Enumeration order transports the rail grammar: bootstrap rides the fixed
# FIRST row (its marker is harness-injected and usually never lands in a
# tool-call event — §5.2 註), the six workflow phases follow in PHASE_ORDER,
# and meta is the single group that is NOT a workflow phase (§5.1 表).
WORKFLOW = {
    "using-superpowers": "bootstrap",
    "brainstorming": "design",
    "writing-plans": "plan",
    "using-git-worktrees": "setup",
    "executing-plans": "implement",
    "subagent-driven-development": "implement",
    "dispatching-parallel-agents": "implement",
    "test-driven-development": "implement",
    "systematic-debugging": "implement",
    "requesting-code-review": "review",
    "receiving-code-review": "review",
    "finishing-a-development-branch": "finish",
    "verification-before-completion": "finish",
    "writing-skills": "meta",
    "diagnosing-superpowers": "meta",
}

#: The workflow phases proper (design §5.1 minus bootstrap/meta): fixed
#: sequence for the phase rail.  ``bootstrap`` rides its own fixed first row
#: and ``meta`` is surfaced separately — neither is a workflow phase, so
#: neither participates in the rework (order_notes) comparison.
PHASE_ORDER = ("design", "plan", "setup", "implement", "review", "finish")


# ------------------------------------------------- evidence-tier RULES (v0.0.7.1 T1)
#
# Owner brief §2: detection is EVIDENCE CLASSIFICATION, not semantic
# guessing. This table is the registered rule inventory — DATA, never
# control flow: nothing in argus/ (outside this adapter file) reads it;
# the live pipeline's detection inputs remain exactly the two channels it
# describes (the registry's fingerprint aggregate + the declared tables).
# tests/test_v0071_detection.py pins the shape, the tier set, and the
# inertness claim (source scan).
#
# `counterexample_fixture` names the test in tests/test_v0071_detection.py
# that proves the rule does NOT fire on the near-negative input.
#
# Confidence law (R12): every hit reports as high|medium|low + the rule-ID
# list — never a percentage or a probability string. Tier→confidence is
# the fixed mapping below.
CONFIDENCE_BY_TIER = {"strong": "high", "medium": "medium", "weak": "low"}

RULES = [
    {"id": "SP-STRONG-01", "tier": "strong", "confidence": "high",
     "pattern": r"superpowers:[A-Za-z0-9][A-Za-z0-9._-]*",
     "basis": "skill marker in an event's RAW full text — the registered "
              "fingerprint channel (this adapter's _MARKER_RE object)",
     "counterexample_fixture": "test_weak_prose_mention_never_recognized"},
    {"id": "SP-STRONG-02", "tier": "strong", "confidence": "high",
     "predicate": "declared_name_matches_registered_adapter",
     "basis": "a declared methodology name that IS a registered "
              "fingerprint id — declaration corroborated by registration",
     "counterexample_fixture": "test_unregister_reverts_honestly"},
    {"id": "SP-MEDIUM-01", "tier": "medium", "confidence": "medium",
     "predicate": "consistent_fingerprint_sequence",
     "basis": "multiple consistent methodology fingerprints in a "
              "context-plausible WORKFLOW order — auxiliary evidence "
              "ONLY; never decides recognized on its own",
     "counterexample_fixture": "test_medium_or_weak_mix_never_reports_conflict"},
    {"id": "SP-WEAK-01", "tier": "weak", "confidence": "low",
     "predicate": "prose_mention_of_skill_or_flow",
     "basis": "textual mentions of plan/review/test or skill NAMES in "
              "prose, filenames, or workflow similarity — MUST NOT "
              "establish Superpowers alone",
     "counterexample_fixture": "test_weak_prose_mention_never_recognized"},
    {"id": "SP-WEAK-02", "tier": "weak", "confidence": "low",
     "predicate": "generic_tool_usage_pattern",
     "basis": "generic tool use (git, pytest, file edits) shared by "
              "every methodology — no attribution power",
     "counterexample_fixture": "test_generic_tool_use_never_recognized"},
]

#: The ambiguous-state law (brief §2 / design C4): a conflict is >=2
#: DISTINCT registered adapters carrying STRONG-tier evidence at once.
#: Weak/medium mixes never report a conflict — they ride the existing
#: ladder unchanged.
AMBIGUOUS_RULE_IDS = ("SP-STRONG-01", "SP-STRONG-02")


# ------------------------------------------------- SKILL_STEPS descriptor (v0.0.7.1 T1)
#
# PROVENANCE: controller 12/03 plugin-native inventory (design C9);
# T1 12/03 verbatim file-check — all 15 skills read verbatim from
# ~/.hermes/plugins/superpowers/skills/<skill>/SKILL.md through the
# Hermes skill carrier (terminal cannot reach that path; skill_view
# is the checking channel, 15/15 files reachable — zero UNVERIFIED).
# v0.0.8 T3 (ruling 2A): 12/04 extractor re-pull via the same
# authorized channel — 52/52 MATCH, zero drift since 12/03; titles
# are now the files' VERBATIM English step names (evidence:
# docs/evidence/skill-step-inventory-2026-12-04.md). Conclusion
# stands: the explicit numbered-step table below covers 11 skills;
# using-superpowers / writing-plans / test-driven-development /
# writing-skills carry no numbered step list (rule prose / template
# / checkbox list / named cycle graph) — honestly stage-direct,
# never invented.
SKILL_STEPS_PROVENANCE = (
    "controller 12/03 plugin-native inventory (design C9); "
    "T1 12/03 verbatim file-check of 15/15 SKILL.md through the "
    "Hermes skill carrier; v0.0.8 T3: 12/04 extractor re-pull via "
    "the authorized skill_view channel — 52/52 verbatim MATCH, "
    "zero drift; titles now carry the files' English wording "
    "(evidence: docs/evidence/skill-step-inventory-2026-12-04.md)")

#: The frozen evidence-class vocabulary a step may cite. Classes are
#: OBSERVABILITY CATEGORIES of the canonical event surface, not per-run
#: claims: a step's class list says what KIND of event could evidence the
#: step, never that it was observed in this run.
EVIDENCE_CLASSES = (
    "skill-marker",   # a superpowers:<name> marker hit (fingerprint channel)
    "declared",       # declared-table corroboration (config evidence)
    "tool-call",      # canonical tool_call event
    "tool-result",    # canonical tool_result event (ok plane)
    "test-run",       # a test command observed running
    "git-commit",     # a commit observed in the fact stream
    "artifact",       # a file write / path occurrence (artifact lane)
    "message",        # a user/assistant message on the transcript
    "delegation",     # a child session spawn (delegate/worker)
    "status",         # run_status / worker_status events
)

#: skill -> its explicit numbered steps, transcribed from the skill's own
#: SKILL.md ordered-step list (title = the file's VERBATIM English
#: step name — v0.0.8 T3, ruling 2A).
#: `observable`: False where the step is by definition internal (nothing
#: on any event surface can evidence it) — evidence MUST then be [].
#: Order = the file's own numbering; steps.py/query never read this table
#: for control flow — Task 3 renders it.
SKILL_STEPS = {
    "brainstorming": [  # "Before you start implementing, you must, in order: 1..4"
        {"step_id": "brainstorming:1",
         "title": "Lay out the approaches in a message of their own, and have your human partner pick one (see Lay out the approaches).",
         "evidence": ["message"], "observable": True},
        {"step_id": "brainstorming:2",
         "title": "Write the design doc, short or full (see Size the Work).",
         "evidence": ["artifact"], "observable": True},
        {"step_id": "brainstorming:3",
         "title": "Get their approval of that doc.",
         "evidence": ["message"], "observable": True},
        {"step_id": "brainstorming:4",
         "title": "Invoke the superpowers:writing-plans skill.",
         "evidence": ["skill-marker", "tool-call"], "observable": True},
    ],
    "using-git-worktrees": [  # "## Step 0..3" (Step 0 first in file order)
        {"step_id": "using-git-worktrees:1",
         "title": "Step 0: Detect Existing Isolation",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "using-git-worktrees:2",
         "title": "Step 1: Create Isolated Workspace",
         "evidence": ["tool-call", "tool-result", "artifact"],
         "observable": True},
        {"step_id": "using-git-worktrees:3",
         "title": "Step 2: Project Setup",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "using-git-worktrees:4",
         "title": "Step 3: Verify Clean Baseline",
         "evidence": ["tool-call", "tool-result", "test-run"],
         "observable": True},
    ],
    "executing-plans": [  # "## The Task Loop ### 1..4"
        {"step_id": "executing-plans:1",
         "title": "1. Take the task",
         "evidence": ["tool-call"], "observable": True},
        {"step_id": "executing-plans:2",
         "title": "2. Work the steps",
         "evidence": ["tool-call", "tool-result", "test-run",
                      "git-commit"], "observable": True},
        {"step_id": "executing-plans:3",
         "title": "3. The completion contract",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "executing-plans:4",
         "title": "4. Complete the task",
         "evidence": ["tool-call", "tool-result", "artifact",
                      "git-commit"], "observable": True},
    ],
    "subagent-driven-development": [  # "## The Task Loop ### 1..5"
        {"step_id": "subagent-driven-development:1",
         "title": "1. Dispatch the implementer",
         "evidence": ["tool-call", "delegation"], "observable": True},
        {"step_id": "subagent-driven-development:2",
         "title": "2. Handle the report",
         "evidence": ["message", "artifact"], "observable": True},
        {"step_id": "subagent-driven-development:3",
         "title": "3. Review the task",
         "evidence": ["delegation", "tool-call"], "observable": True},
        {"step_id": "subagent-driven-development:4",
         "title": "4. The fix loop",
         "evidence": ["delegation", "tool-call", "git-commit"],
         "observable": True},
        {"step_id": "subagent-driven-development:5",
         "title": "5. Complete the task",
         "evidence": ["artifact"], "observable": True},
    ],
    "dispatching-parallel-agents": [  # "## The Pattern ### 1..4"
        {"step_id": "dispatching-parallel-agents:1",
         "title": "1. Identify Independent Domains",
         "evidence": ["tool-call", "test-run"], "observable": True},
        {"step_id": "dispatching-parallel-agents:2",
         "title": "2. Create Focused Agent Tasks",
         "evidence": ["tool-call", "message"], "observable": True},
        {"step_id": "dispatching-parallel-agents:3",
         "title": "3. Dispatch in Parallel",
         "evidence": ["delegation"], "observable": True},
        {"step_id": "dispatching-parallel-agents:4",
         "title": "4. Review and Integrate",
         "evidence": ["tool-call", "tool-result", "test-run",
                      "git-commit"], "observable": True},
    ],
    "systematic-debugging": [  # "## The Four Phases ### Phase 1..4"
        {"step_id": "systematic-debugging:1",
         "title": "Phase 1: Root Cause Investigation",
         "evidence": ["tool-call", "tool-result", "test-run"],
         "observable": True},
        {"step_id": "systematic-debugging:2",
         "title": "Phase 2: Pattern Analysis",
         "evidence": ["tool-call"], "observable": True},
        {"step_id": "systematic-debugging:3",
         "title": "Phase 3: Hypothesis and Testing",
         "evidence": ["tool-call", "test-run"], "observable": True},
        {"step_id": "systematic-debugging:4",
         "title": "Phase 4: Implementation",
         "evidence": ["tool-call", "tool-result", "test-run",
                      "git-commit"], "observable": True},
    ],
    "requesting-code-review": [  # "## How to Request 1..3"
        {"step_id": "requesting-code-review:1",
         "title": "1. Get git SHAs:",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "requesting-code-review:2",
         "title": "2. Dispatch code reviewer subagent:",
         "evidence": ["delegation"], "observable": True},
        {"step_id": "requesting-code-review:3",
         "title": "3. Act on feedback:",
         "evidence": ["git-commit", "message"], "observable": True},
    ],
    "receiving-code-review": [  # "## The Response Pattern 1..6"
        {"step_id": "receiving-code-review:1",
         "title": "READ: Complete feedback without reacting",
         "evidence": [], "observable": False},
        {"step_id": "receiving-code-review:2",
         "title": "UNDERSTAND: Restate requirement in own words (or ask)",
         "evidence": [], "observable": False},
        {"step_id": "receiving-code-review:3",
         "title": "VERIFY: Check against codebase reality",
         "evidence": ["tool-call"], "observable": True},
        {"step_id": "receiving-code-review:4",
         "title": "EVALUATE: Technically sound for THIS codebase?",
         "evidence": [], "observable": False},
        {"step_id": "receiving-code-review:5",
         "title": "RESPOND: Technical acknowledgment or reasoned pushback",
         "evidence": ["message"], "observable": True},
        {"step_id": "receiving-code-review:6",
         "title": "IMPLEMENT: One item at a time, test each",
         "evidence": ["tool-call", "tool-result", "git-commit"],
         "observable": True},
    ],
    "finishing-a-development-branch": [  # "## Step 1..6"
        {"step_id": "finishing-a-development-branch:1",
         "title": "Step 1: Verify Tests",
         "evidence": ["tool-call", "tool-result", "test-run"],
         "observable": True},
        {"step_id": "finishing-a-development-branch:2",
         "title": "Step 2: Detect Environment",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "finishing-a-development-branch:3",
         "title": "Step 3: Determine Base Branch",
         "evidence": ["tool-call", "message"], "observable": True},
        {"step_id": "finishing-a-development-branch:4",
         "title": "Step 4: Present Options",
         "evidence": ["message"], "observable": True},
        {"step_id": "finishing-a-development-branch:5",
         "title": "Step 5: Execute Choice",
         "evidence": ["tool-call", "git-commit"], "observable": True},
        {"step_id": "finishing-a-development-branch:6",
         "title": "Step 6: Cleanup Workspace",
         "evidence": ["tool-call", "tool-result"], "observable": True},
    ],
    "verification-before-completion": [  # "## The Gate Function 1..5"
        {"step_id": "verification-before-completion:1",
         "title": "1. IDENTIFY: What command proves this claim?",
         "evidence": [], "observable": False},
        {"step_id": "verification-before-completion:2",
         "title": "2. RUN: Execute the FULL command (fresh, complete)",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "verification-before-completion:3",
         "title": "3. READ: Full output, check exit code, count failures",
         "evidence": ["tool-result"], "observable": True},
        {"step_id": "verification-before-completion:4",
         "title": "4. VERIFY: Does output confirm the claim?",
         "evidence": [], "observable": False},
        {"step_id": "verification-before-completion:5",
         "title": "5. ONLY THEN: Make the claim",
         "evidence": ["message"], "observable": True},
    ],
    "diagnosing-superpowers": [  # "## Workflow 1..7（5-7 為條件步驟）"
        {"step_id": "diagnosing-superpowers:1",
         "title": "Problem intake.",
         "evidence": ["message"], "observable": True},
        {"step_id": "diagnosing-superpowers:2",
         "title": "Locate.",
         "evidence": ["tool-call", "artifact"], "observable": True},
        {"step_id": "diagnosing-superpowers:3",
         "title": "Triage.",
         "evidence": ["delegation", "tool-call"], "observable": True},
        {"step_id": "diagnosing-superpowers:4",
         "title": "Report.",
         "evidence": ["artifact", "message"], "observable": True},
        {"step_id": "diagnosing-superpowers:5",
         "title": "GitHub issues — when report §7 says possible or likely, or your partner asks.",
         "evidence": ["tool-call", "message"], "observable": True},
        {"step_id": "diagnosing-superpowers:6",
         "title": "Export — only when your partner asks for a bundle; never build one unprompted.",
         "evidence": ["artifact", "delegation"], "observable": True},
        {"step_id": "diagnosing-superpowers:7",
         "title": "Similar sessions — when asked.",
         "evidence": ["tool-call", "delegation"], "observable": True},
    ],
}

#: The four skills whose real SKILL.md carries NO explicit numbered step
#: list (prose rules / templates / checklists / a named cycle diagram).
#: They render stage-direct, honestly — design C9: 無顯式編號步驟者如實
#: stage-direct，不杜撰.
STAGE_DIRECT_SKILLS = (
    "using-superpowers",      # rule prose + tables, no numbered steps
    "writing-plans",          # section grammar + plan TEMPLATE steps
    "test-driven-development",  # named RED/GREEN/REFACTOR cycle, not numbered
    "writing-skills",         # checklist (checkboxes), not numbered steps
)

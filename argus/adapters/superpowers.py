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

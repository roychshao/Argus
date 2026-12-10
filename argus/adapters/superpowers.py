"""Superpowers adapter: neutral Run -> superpowers-shaped Run (pure, Task 4).

v0.0.10 M2 (profile port): the DESCRIPTIVE DATA of this adapter — the
marker regex, the workflow descriptor, the evidence-tier RULES, the
SKILL_STEPS table, the evidence classes and the stage-direct roster —
moved VERBATIM into the unified registration unit
``argus/profiles/superpowers.py`` (the Methodology Evidence Profile;
docs/architecture/methodology-migration.md §1, owner ruling 2026-12-07).
What REMAINS here is the module's identity-plane CODE: the pure,
deterministic run -> methodology-shaped-run REWRITER (detect/classify —
a Translator per migration §7(d), not profile data, and profiles carry
no judgment, spec §3).

This file is a COMPATIBILITY SHIM for the data: every name below is the
SAME object the profile owns (import identity across the registry
crossing and the verbatim table pins, M-1/M-3, is exactly what a plain
re-export preserves). The shim is load-bearing for import identity:
- argus/backend/runtimes_registry.py:82 crosses ``SKILL_STEPS``/
  ``WORKFLOW``/``_MARKER_RE`` through THIS module (the single-crossing
  law; moving the crossing to the profile file would make
  test_v0071_detection's inertness scan and the registry docstring lie);
- interpretation/tests pin ``sp._MARKER_RE`` by OBJECT identity
  (test_backend_interpretation.py:339, test_extensibility_fake_runtime.py:187);
- the adapter suites import the tables from this path
  (test_superpowers_adapter, test_v0071_detection, test_v0071_relations,
  test_steps_pure, test_v008_wire_language).
Retiring those imports (the §8.5 rename knife) is what removes this
shim; here every importable name is a one-line re-export.

Detection (plan Task 4): ``methodology="superpowers"`` iff a transcript
turn shows a skill load of a ``superpowers:`` sibling — marker text
``skill_view("superpowers:`` or ``superpowers:<name>`` appearing in tool
args/results.  Since v0.0.1.1 every ``ToolCall`` also carries ``args``
(the JSON-arguments excerpt, where the verified real format keeps the
``skill_view`` marker), so markers inside call arguments are detectable
too.  The marker surfaces in the trace model in these places, all
scanned here:

  * ``ToolCall.name`` — the tool name (``skill_view`` alone is NOT a
    marker — no colon, no match);
  * ``ToolCall.args`` — the arguments excerpt, where the verified real
    format keeps the marker (``{"name": "superpowers:<x>"}``);
  * a child's goal (first user message) — delegate prompts reference the
    skill, e.g. ``... use superpowers:requesting-code-review``;
  * a delegate result summary string.

Rewrites: ``kind="other"`` DELEGATE stages (``Stage.name == ""`` as set
by sources; the main-agent stage ``name="main"`` is never touched)
become ``kind="review"`` when the child goal/first-user-message contains
``review`` / ``VERDICT`` (word-start match, so "preview" doesn't count),
else ``kind="plan_task"``.  ``Stage.name`` = goal's first 60 chars.  A
non-matching run passes through as the SAME object, untouched.

This is the layer hephaestus later joins as a sibling adapter (see
argus/adapters/__init__.py).  No I/O lives in this module.
"""

import dataclasses
import re

# ------------------------------------------- compatibility shim (M2 port) --
# Pure re-exports: identical objects, zero restated data (§19/§20 single
# source; profile owns every value).
from ..profiles.superpowers import (          # noqa: F401
    AMBIGUOUS_RULE_IDS,
    CONFIDENCE_BY_TIER,
    EVIDENCE_CLASSES,
    PHASE_ORDER,
    RULES,
    SKILL_STEPS,
    SKILL_STEPS_PROVENANCE,
    STAGE_DIRECT_SKILLS,
    WORKFLOW,
    _MARKER_RE,
)

# Interface constant (v0.0.2 Task 4, argus.interfaces.MethodologyAdapter);
# the classify/detect logic below is untouched by the seam declaration.
methodology_id = "superpowers"

# `superpowers:<name>` — also covers the `skill_view("superpowers:"` form,
# which contains the same substring.  VERIFIED@hermes main git.14c58b5
# (2026-11-30 probe): the marker rides in skill_view/delegate arguments.
# Since v0.0.10 M2 the ONE source of this regex is the profile's identity
# block (argus/profiles/superpowers.py); the re-export above binds THIS
# module's _MARKER_RE to that same compiled object — tests pin it and
# guard against duplicate marker literals elsewhere in the codebase.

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
    if goal is None:
        # v0.0.10.2 honesty fix H2: an unlinked delegate KEEPS its factory
        # kind="other"/name="" — intent is not fabricated as plan_task for
        # missing goal text (the task plane stays plan_task-only law).
        return stage
    kind = "review" if _REVIEW_RE.search(goal) else "plan_task"
    return dataclasses.replace(stage, kind=kind, name=goal[:_NAME_LIMIT])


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



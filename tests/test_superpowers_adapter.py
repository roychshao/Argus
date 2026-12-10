"""Task 4 (migrated v0.0.1.1): superpowers adapter tests.

The canonical fixture lives in
fixtures/synthetic/superpowers_run/sessions.json (single source of truth) in
the VERIFIED real format (state.db sessions+messages) and is built into a
home via the shared conftest.make_real_format_home, so classify() always
consumes Run objects produced by sources.get_run_detail — never a
hand-rolled blob (controller ruling).

With the real format the skill marker appears in tool-call `arguments`
(skill_view {"name": "superpowers:<x>"}); ToolCall.args carries the excerpt
and detect_superpowers() scans it.
"""

import json
from pathlib import Path

from argus.adapters.superpowers import classify
from argus.sources import get_run_detail

FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "fixtures" / "synthetic" / "superpowers_run" / "sessions.json"
)


def _sessions():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _superpowers_home(home_builder, tmp_path):
    return home_builder.make(tmp_path / "spr", sessions=_sessions())


def _run_and_children(home):
    run = get_run_detail(home, "sp-parent")
    children = {
        s["id"]: get_run_detail(home, s["id"])
        for s in _sessions()
        if s.get("parent") == "sp-parent"
    }
    return run, children


# ------------------------------------------------------- detect + reclassify


def test_detect_and_reclassify(tmp_path, home_builder):
    home = _superpowers_home(home_builder, tmp_path)
    run, children = _run_and_children(home)
    assert run.methodology == "unrecognized"  # sources never labels it itself

    out = classify(run, children)

    assert out.methodology == "superpowers"
    # main stage passes through untouched (never rewritten by the adapter)
    assert out.stages[0].name == "main"
    assert out.stages[0].kind == "other"
    assert out.stages[0].worker.session_id == run.session_id

    delegates = out.stages[1:]
    assert len(delegates) == 3
    assert sorted(s.kind for s in delegates) == ["plan_task", "plan_task", "review"]

    by_goal = {s.name[:7]: s for s in delegates}
    assert by_goal["Task 2:"].kind == "plan_task"
    assert by_goal["Task 3:"].kind == "plan_task"
    review_stage = next(s for s in delegates if s.kind == "review")
    assert review_stage.name.startswith("You are a reviewer")
    # Stage.name = goal's first 60 chars, everywhere
    assert all(len(s.name) <= 60 for s in delegates)

    # purity: the input Run is never mutated
    assert run.methodology == "unrecognized"
    assert all(s.name in ("", "main") for s in run.stages)
    assert out is not run


def test_plain_run_passthrough(tmp_path, home_builder):
    from conftest import family_sessions
    home = home_builder.make(tmp_path / "fam", sessions=family_sessions())
    run = get_run_detail(home, "x")
    children = {"child_x1": get_run_detail(home, "child_x1")}

    out = classify(run, children)

    assert out.methodology == "unrecognized"
    assert out is run  # untouched: same object, no synthesized labels
    delegate = out.stages[1]
    assert delegate.kind == "other"
    assert delegate.name == ""


# --------------------------------------------------- review from child goal


def test_review_stage_from_child_goal(tmp_path, home_builder):
    # kind comes from the CHILD GOAL (delegate arguments.tasks[].goal, which
    # equals the child's first user message), not the delegate summary text;
    # name is the goal truncated to 60 chars.  Detection rides on the
    # skill_view call's arguments excerpt (ToolCall.args).
    goal = (
        "Rebuild the pipeline presentation layer so that rows stay readable "
        "on a review branch and the VERDICT lands in the run summary"
    )
    assert "review" in goal[60:]  # keyword lands past the truncation point
    sessions = [
        {
            "id": "sp2",
            "started_at": "2026-01-11T09:00:00",
            "end_reason": "cli_close",
            "messages": [
                home_builder.user("Follow the plan with subagents"),
                {"assistant": None, "calls": [
                    home_builder.call(
                        "skill_view",
                        arguments={"name": "superpowers:subagent-driven-development"},
                        result={"success": True}),
                    home_builder.delegate_call(
                        [goal],
                        [{"status": "completed", "summary": "child finished cleanly"}]),
                ]},
                home_builder.assistant("done"),
            ],
        },
        {
            "id": "sp2-c1",
            "parent": "sp2",
            "started_at": "2026-01-11T09:00:06",
            "end_reason": "agent_close",
            "messages": [
                home_builder.user(goal),
                home_builder.assistant("shipped"),
            ],
        },
    ]
    home = home_builder.make(tmp_path / "rg", sessions=sessions)
    run = get_run_detail(home, "sp2")
    children = {"sp2-c1": get_run_detail(home, "sp2-c1")}

    out = classify(run, children)

    assert out.methodology == "superpowers"
    stage = out.stages[1]
    assert stage.kind == "review"
    assert stage.name == goal[:60]
    assert len(stage.name) == 60


def test_unlinked_delegate_stays_unlabeled(tmp_path, home_builder):
    # v0.0.10.2 honesty fix H2 RE-KEY (plan 2026-12-10-v00102-honesty.md;
    # was test_unlinked_delegate_defaults_to_plan_task): a delegate whose
    # child vanished must NOT have an intent fabricated for it — it is
    # rewritten-free: kind stays the factory "other", name empty, no crash.
    # (Renamed leg: nameset diff is this line only, disclosed here.)
    sessions = [
        {
            "id": "sp3",
            "started_at": "2026-01-12T09:00:00",
            "end_reason": "cli_close",
            "messages": [
                home_builder.user("Run the plan"),
                {"assistant": None, "calls": [
                    home_builder.call(
                        "skill_view",
                        arguments={"name": "superpowers:executing-plans"},
                        result={"success": True}),
                    home_builder.call("delegate_task", arguments={"tasks": [{}]}),
                ]},
            ],
        },
    ]
    home = home_builder.make(tmp_path / "ul", sessions=sessions)
    run = get_run_detail(home, "sp3")

    out = classify(run, {})

    assert out.methodology == "superpowers"
    assert out.stages[1].kind == "other"   # honesty law: no goal, no claim
    assert out.stages[1].name == ""

# ------------------------------------------- real-format marker placement (Task 2)


def test_marker_only_in_skill_view_args_is_detected(tmp_path, home_builder):
    # v0.0.1.1 Task 2 A: the verified real skill_view shape carries the marker
    # ONLY inside function.arguments ({"name": "superpowers:brainstorming"}).
    # Title/goal/summary are marker-free on purpose: detection must ride the
    # ToolCall.args path, not the old text slots.
    sessions = [
        {
            "id": "args-only",
            "started_at": "2026-01-13T09:00:00",
            "end_reason": "cli_close",
            "messages": [
                home_builder.user("Follow the plan with subagents"),
                {"assistant": None, "calls": [
                    home_builder.call(
                        "skill_view",
                        arguments={"name": "superpowers:brainstorming"},
                        result={"success": True, "content": "SKILL.md body"}),
                ]},
                home_builder.assistant("wrapped up"),
            ],
        },
    ]
    home = home_builder.make(tmp_path / "ao", sessions=sessions)
    run = get_run_detail(home, "args-only")

    # preconditions: marker absent from every legacy slot, present in args
    assert run.title is not None and "superpowers:" not in run.title
    main = run.stages[0].worker
    assert "superpowers:" not in (main.goal or "")
    assert "superpowers:" not in (main.summary or "")
    skill_call = next(c for c in main.tools if c.name == "skill_view")
    assert '\"superpowers:brainstorming\"' in skill_call.args

    out = classify(run, {})
    assert out.methodology == "superpowers"


def test_marker_beyond_args_excerpt_detected_via_delegate_stage_goal(tmp_path, home_builder):
    # v0.0.1.1 Task 2 A (reviewer gap): a multi-task delegate whose arguments
    # string exceeds ToolCall.args' 200-char excerpt puts the later task's
    # superpowers marker OUTSIDE the excerpt.  sources parses tasks[].goal
    # from the FULL arguments string (no 200-char cap; the stage goal is
    # excerpted at 500), so detection must still fire via stage goals.
    filler = "Implement step one of the ledger migration and report deltas. " * 4
    marker_goal = (
        "Audit the whole change set and post a VERDICT, following "
        "superpowers:requesting-code-review for the checklist"
    )
    home = home_builder.make(tmp_path / "mg", sessions=[{
        "id": "mg1",
        "started_at": "2026-01-14T09:00:00",
        "end_reason": "cli_close",
        "messages": [
            home_builder.user("Execute the plan"),
            {"assistant": None, "calls": [
                home_builder.delegate_call(
                    [filler, marker_goal],
                    [{"summary": "step one landed"}, {"summary": "audited"}]),
            ]},
            home_builder.assistant("all tasks merged"),
        ],
    }])
    run = get_run_detail(home, "mg1")
    delegate = next(c for c in run.stages[0].worker.tools
                    if c.name == "delegate_task")
    # the gap itself, pinned: marker past the 200-char args excerpt
    assert len(delegate.args) == 200
    assert "superpowers:" not in delegate.args
    assert any("superpowers:" in (s.worker.goal or "") for s in run.stages[1:])

    out = classify(run, {})
    assert out.methodology == "superpowers"


def test_marker_regex_is_single_source_of_truth():
    # Task 2 A: the marker pattern lives ONLY in the adapter's _MARKER_RE;
    # no other argus/dashboard module may compile its own superpowers: regex.
    import subprocess
    from pathlib import Path
    import argus.adapters.superpowers as sp

    assert sp._MARKER_RE.pattern == r"superpowers:[A-Za-z0-9][A-Za-z0-9._-]*"
    repo = Path(sp.__file__).resolve().parents[2]
    hits = subprocess.run(
        ["grep", "-rn", "--include=*.py", "superpowers:", "argus", "dashboard"],
        cwd=repo, capture_output=True, text=True).stdout.splitlines()
    foreign = [h for h in hits if not h.startswith("argus/adapters/superpowers.py:")]
    assert not [h for h in foreign if "re.compile" in h], foreign


# ---------------------------------------------------- workflow descriptor pin

def test_workflow_descriptor_is_pinned():
    # v0.0.6 §5.1: the 15-skill phase table is the adapter's single source of
    # truth (same discipline as _MARKER_RE); this pin guards against drift in
    # either direction — the derivation layer holds no copy of this data.
    from argus.adapters.superpowers import WORKFLOW, PHASE_ORDER

    assert WORKFLOW == {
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
    assert len(WORKFLOW) == 15
    assert PHASE_ORDER == ("design", "plan", "setup", "implement",
                           "review", "finish")
    # table enumeration order transports the rail grammar to the pure layer:
    # bootstrap fixed first, the workflow phases in PHASE_ORDER, meta single
    # last (derive_steps reads first-appearance order; zero copies anywhere).
    seen = list(dict.fromkeys(WORKFLOW.values()))
    assert seen == ["bootstrap", *PHASE_ORDER, "meta"]
    # every descriptor skill is a marker the regex can match
    from argus.adapters.superpowers import _MARKER_RE
    assert all(_MARKER_RE.fullmatch(f"superpowers:{s}") for s in WORKFLOW)


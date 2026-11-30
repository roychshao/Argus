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


def test_unlinked_delegate_defaults_to_plan_task(tmp_path, home_builder):
    # A delegate whose child vanished (no FK session at all) must still be
    # rewritten (brief: kind='other' delegate -> review else plan_task)
    # without crashing, with an empty name (no goal available).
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
    assert out.stages[1].kind == "plan_task"
    assert out.stages[1].name == ""

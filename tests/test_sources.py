"""v0.0.1.1 Task 3 successor: sources reader tests — REAL verified format.

Every fact exercised here is pinned to the verified Hermes persistence format
(sessions + messages tables in state.db; hermes main @ git.14c58b5,
2026-11-30 probe).  Homes are built by tests/conftest.make_real_format_home;
the jsonl path and iter_jsonl are RETIRED (deleted from argus.sources).
"""

import json
from datetime import datetime, timezone

import pytest

from argus import sources
from argus.sources import UnknownSession, get_run_detail, list_runs
from argus.trace import Run


def _iso(value):
    ts = value if isinstance(value, (int, float)) else \
        datetime.fromisoformat(value).replace(tzinfo=timezone.utc).timestamp()
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


def _family():
    from conftest import family_sessions
    return family_sessions()


# ---------------------------------------------------------------- module surface

def test_iter_jsonl_and_jsonl_path_retired():
    # probe confirmed sessions/*.jsonl may not exist post-flush: the read path
    # is deleted, not dual-pathed (plan: Global Constraints / YAGNI).
    assert not hasattr(sources, "iter_jsonl")
    assert not hasattr(sources, "_transcript_path")
    assert not hasattr(sources, "_analyze_transcript")


# ------------------------------------------------------------------ list_runs

def test_list_runs_newest_first_top_level_only(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "fam", sessions=_family())
    runs = list_runs(home)
    assert [r.session_id for r in runs] == ["y", "x"]  # y started later; child excluded
    for r in runs:
        assert isinstance(r, Run)
        assert r.methodology == "unrecognized"
        assert r.title  # sessions.title NULL -> first-user-message fallback
    by = {r.session_id: r for r in runs}
    assert by["y"].started == _iso("2026-01-02T09:00:00")  # started_at REAL -> ISO
    assert by["x"].started == _iso("2026-01-01T10:00:00")


def test_list_runs_title_from_sessions_title_column(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "t", sessions=[{
        "id": "named", "started_at": 1.0, "title": "curated title",
        "end_reason": "cli_close",
        "messages": [home_builder.user("the prompt")],
    }])
    run = list_runs(home)[0]
    assert run.title == "curated title"


def test_list_runs_caps_at_max_list_runs(tmp_path, home_builder):
    sessions = [{"id": f"s{i:03d}", "started_at": float(i),
                 "end_reason": "cli_close",
                 "messages": [home_builder.user(f"task {i}")]}
                for i in range(101)]
    home = home_builder.make(tmp_path / "big", sessions=sessions)
    runs = list_runs(home)
    assert len(runs) == sources._mapping["max_list_runs"] == 100
    assert runs[0].session_id == "s100"  # started_at DESC


def test_list_runs_excludes_archived_hidden_but_detail_resolves(tmp_path, home_builder):
    def sess(i, **kw):
        base = {"id": f"g{i}", "started_at": float(i), "end_reason": "cli_close",
                "messages": [home_builder.user(f"job {i}")]}
        base.update(kw)
        return base
    home = home_builder.make(tmp_path / "ah", sessions=[
        sess(1), sess(2, archived=1), sess(3, hidden=1),
    ])
    ids = [r.session_id for r in list_runs(home)]
    assert ids == ["g1"]  # archived=1 / hidden=1 absent from listings
    for sid in ("g2", "g3"):  # still resolvable by direct detail id
        assert get_run_detail(home, sid).session_id == sid


def test_children_never_appear_as_top_level_runs(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "kid", sessions=[
        {"id": "p", "started_at": 2.0, "end_reason": "cli_close",
         "messages": [home_builder.user("parent")]},
        {"id": "c", "parent": "p", "started_at": 3.0, "end_reason": "agent_close",
         "messages": [home_builder.user("child goal")]},
    ])
    assert [r.session_id for r in list_runs(home)] == ["p"]


# ------------------------------------------------- main status (end_reason + rows)

def test_main_status_honest_from_end_reason_and_rows(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "st", sessions=[
        {"id": "closed", "started_at": 4.0, "end_reason": "cli_close",
         "messages": [home_builder.user("go"),
                      home_builder.assistant("all done")]},
        {"id": "live", "started_at": 5.0,  # no end_reason -> still open
         "messages": [home_builder.user("go")]},
        {"id": "pruned", "started_at": 6.0, "end_reason": "cli_close",
         "messages": []},  # db row exists, retention pruned every message
        {"id": "dangling", "started_at": 7.0, "end_reason": "cli_close",
         "messages": [home_builder.user("go"),
                      home_builder.assistant(calls=[home_builder.call("terminal")])]},
    ])
    by = {r.session_id: r for r in list_runs(home)}
    assert by["closed"].summary_row()["status"] == "done"
    assert by["live"].summary_row()["status"] == "running"
    assert by["pruned"].summary_row()["status"] == "unknown"  # Review Focus 5
    assert by["dangling"].summary_row()["status"] == "unknown"
    # ended with an unresolved tool call: no completion evidence -> honest
    # unknown, never a vacuous done
    for r in by.values():  # list rows carry ONLY the main stage (Task-3 ruling)
        assert len(r.stages) == 1
        assert r.stages[0].worker.session_id == r.session_id
        assert r.stages[0].name == "main"


def test_main_status_failed_from_end_reason_marker(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "fl", sessions=[{
        "id": "crashed", "started_at": 1.0, "end_reason": "interrupted",
        "messages": [home_builder.user("go"), home_builder.assistant("half")],
    }])
    assert list_runs(home)[0].summary_row()["status"] == "failed"


def test_pruned_row_title_none_but_started_honest(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "mt", sessions=[{
        "id": "gone", "started_at": "2026-01-04T00:00:00", "messages": [],
    }])
    runs = list_runs(home)
    assert len(runs) == 1
    assert runs[0].title is None
    assert runs[0].summary_row()["status"] == "unknown"
    assert runs[0].started == _iso("2026-01-04T00:00:00")  # started_at still honest


# ---------------------------------------------------------------- db graceful

def test_list_runs_corrupt_db_returns_empty_and_never_writes(tmp_path):
    db = tmp_path / "state.db"
    db.write_bytes(b"this is definitely not sqlite")
    (tmp_path / "sessions").mkdir()
    before = {p.name: p.stat().st_mtime_ns for p in tmp_path.iterdir()}
    assert list_runs(tmp_path) == []
    after = {p.name: p.stat().st_mtime_ns for p in tmp_path.iterdir()}
    assert after == before  # read-only contract


def test_list_runs_never_creates_state_db(tmp_path):
    (tmp_path / "sessions").mkdir()
    assert list_runs(tmp_path) == []
    assert not (tmp_path / "state.db").exists()


def test_list_runs_empty_home_returns_empty(tmp_path, home_builder):  # Review Focus 5
    home = home_builder.make(tmp_path / "empty", sessions=[])
    assert list_runs(home) == []


# ------------------------------------------------------- assistant tool_calls rows

def test_multiple_calls_in_one_row_become_one_toolcall_each(tmp_path, home_builder):
    # Review Focus 1: one assistant row carries MULTIPLE calls in tool_calls JSON.
    home = home_builder.make(tmp_path / "mc", sessions=[{
        "id": "m", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [home_builder.user("go"), {"assistant": None, "calls": [
            home_builder.call("read_file", arguments={"path": "a.py"},
                              result={"ok": True}, id="call_a"),
            home_builder.call("terminal", arguments={"command": "ls -la"},
                              result={"ok": True}, id="call_b")]}],
    }])
    run = get_run_detail(home, "m")
    tools = run.stages[0].worker.tools
    assert [t.name for t in tools] == ["read_file", "terminal"]
    assert all(t.ok for t in tools)
    assert tools[0].args == '{"path": "a.py"}'  # args = the JSON-string arguments
    assert run.stages[0].worker.tools_total == 2


def test_failed_tool_result_marks_not_ok(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "fok", sessions=[{
        "id": "f", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [home_builder.user("go"), {"assistant": None, "calls": [
            home_builder.call("skill_view", arguments={"name": "nope"},
                              result={"success": False, "error": "not found"})]}],
    }])
    tool = get_run_detail(home, "f").stages[0].worker.tools[0]
    assert tool.ok is False


def test_args_excerpt_truncated_to_200_chars(tmp_path, home_builder):
    big = json.dumps({"command": "x" * 500})
    home = home_builder.make(tmp_path / "ex", sessions=[{
        "id": "e", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [home_builder.user("go"), {"assistant": None, "calls": [
            home_builder.call("terminal", arguments=big, result={"ok": True})]}],
    }])
    tool = get_run_detail(home, "e").stages[0].worker.tools[0]
    assert tool.args == big[:200]
    assert len(tool.args) == 200


def test_malformed_tool_calls_json_skips_row_with_warning(tmp_path, home_builder):
    # Review Focus 1: malformed tool_calls -> skip the row, +warning, never crash.
    sources.WARNINGS.clear()
    home = home_builder.make(tmp_path / "mf", sessions=[{
        "id": "mf", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [
            home_builder.user("go"),
            home_builder.assistant("note", tool_calls_raw="{not json at all"),
            {"assistant": None, "calls": [
                home_builder.call("read_file", result={"ok": True})]},
        ],
    }])
    run = get_run_detail(home, "mf")  # must not raise
    assert [t.name for t in run.stages[0].worker.tools] == ["read_file"]
    assert run.stages[0].worker.tools_total == 1
    assert sum("malformed tool_calls" in w for w in sources.WARNINGS) == 1


def test_tools_capped_at_500_with_honest_tools_total(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "cap", sessions=[{
        "id": "busy", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [home_builder.user("go"), {"assistant": None, "calls": [
            home_builder.call(f"term{i}", arguments={"i": i}, result={"ok": True})
            for i in range(600)]}],
    }])
    w = get_run_detail(home, "busy").stages[0].worker
    assert len(w.tools) == sources._mapping["max_tools_per_worker"] == 500
    assert w.tools_total == 600  # real count BEFORE the cap ("+N more" seam)


# ------------------------------------------------------------- delegate stages

def test_detail_adds_delegate_stages_linked_via_fk_only(tmp_path, home_builder):
    # Review Focus 3: the verified result JSON carries NO child session id —
    # linking is FK + goal evidence only.  Pool-order guessing is gone.
    home = home_builder.make(tmp_path / "fam", sessions=_family())
    run = get_run_detail(home, "x")
    assert run.stages[0].worker.session_id == "x"
    delegates = [s for s in run.stages if s.worker and s.worker.session_id == "child_x1"]
    assert len(delegates) == 1
    st = delegates[0]
    assert st.kind == "other" and st.name == ""
    assert st.worker.status == "done"
    assert st.worker.summary == "notes collected"
    assert st.worker.goal == "collect probe notes"  # from call arguments.tasks[0].goal
    assert [t.name for t in run.stages[0].worker.tools] == ["read_file", "delegate_task"]


def test_two_tasks_in_one_delegate_call_become_two_stages(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "two", sessions=[
        {"id": "p2", "started_at": 2.0, "end_reason": "cli_close",
         "messages": [{"assistant": None, "calls": [home_builder.delegate_call(
             ["Implement feature A", "Review feature A"],
             [{"status": "completed", "summary": "A done"},
              {"status": "completed", "summary": "VERDICT: ok"}])]},
            home_builder.assistant("wrapped up")]},
        {"id": "cB", "parent": "p2", "started_at": 2.5, "end_reason": "agent_close",
         "messages": [home_builder.user("Review feature A")]},
        {"id": "cA", "parent": "p2", "started_at": 2.4, "end_reason": "agent_close",
         "messages": [home_builder.user("Implement feature A")]},
    ])
    run = get_run_detail(home, "p2")
    kids = run.stages[1:]
    assert len(kids) == 2
    by_goal = {s.worker.goal: s for s in kids}
    # FK+goal match links each task to the RIGHT child (child creation order
    # cB,cA is deliberately reversed vs task order — pool-order guessing would
    # swap them)
    assert by_goal["Implement feature A"].worker.session_id == "cA"
    assert by_goal["Review feature A"].worker.session_id == "cB"
    assert all(s.worker.status == "done" for s in kids)


def test_delegate_result_missing_results_is_unknown_with_warning(tmp_path, home_builder):
    # Review Focus 2: malformed / `results`-less delegate JSON -> unknown
    # (+warning), NEVER done, even though the child closed cleanly.
    sources.WARNINGS.clear()
    home = home_builder.make(tmp_path / "mr", sessions=[
        {"id": "p3", "started_at": 2.0, "end_reason": "cli_close",
         "messages": [{"assistant": None, "calls": [
             home_builder.call("delegate_task",
                               arguments={"tasks": [{"goal": "solo task"}]},
                               result={"note": "no results key here"})]}]},
        {"id": "c3", "parent": "p3", "started_at": 2.1, "end_reason": "agent_close",
         "messages": [home_builder.user("solo task"),
                      home_builder.assistant("child looks fine")]},
    ])
    run = get_run_detail(home, "p3")
    stage = run.stages[1]
    assert stage.worker.status == "unknown"
    assert stage.status == "unknown"
    assert stage.worker.session_id == "c3"  # FK link survives; status stays honest
    assert any("results" in w for w in sources.WARNINGS)


def test_malformed_delegate_result_json_never_crashes(tmp_path, home_builder):
    sources.WARNINGS.clear()
    home = home_builder.make(tmp_path / "mrd", sessions=[
        {"id": "pm", "started_at": 2.0, "end_reason": "cli_close",
         "messages": [{"assistant": None, "calls": [
             home_builder.call("delegate_task",
                               arguments={"tasks": [{"goal": "task m"}]},
                               result="{definitely not json")]},
            home_builder.assistant("kept going")]},
        {"id": "cm", "parent": "pm", "started_at": 2.5, "end_reason": "agent_close",
         "messages": [home_builder.user("task m")]},
    ])
    stage = get_run_detail(home, "pm").stages[1]
    assert stage.worker.status == "unknown"
    assert any("delegate" in w.lower() for w in sources.WARNINGS)


def test_child_linked_but_messages_pruned_is_unknown(tmp_path, home_builder):
    # Review Focus 5: child row exists via FK, messages pruned -> unknown worker
    # even when the delegate result says completed.
    home = home_builder.make(tmp_path / "cp", sessions=[
        {"id": "p4", "started_at": 2.0, "end_reason": "cli_close",
         "messages": [{"assistant": None, "calls": [home_builder.delegate_call(
             ["pruned task"],
             [{"status": "completed", "summary": "claims done"}])]}]},
        {"id": "c4", "parent": "p4", "started_at": 2.1, "end_reason": "agent_close",
         "messages": []},
    ])
    stage = get_run_detail(home, "p4").stages[1]
    assert stage.worker.session_id == "c4"
    assert stage.worker.status == "unknown"


def test_child_status_cascade_entry_then_end_reason_then_markers(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "cas", sessions=[
        # 1: entry says interrupted -> failed (child end_reason must not win)
        {"id": "p1", "started_at": 2.0, "end_reason": "cli_close",
         "messages": [{"assistant": None, "calls": [home_builder.delegate_call(
             ["task 1"], [{"status": "interrupted"}])]}]},
        {"id": "c1", "parent": "p1", "started_at": 2.5, "end_reason": "agent_close",
         "messages": [home_builder.user("task 1"),
                      home_builder.assistant("child text")], "model": "sub-m"},
        # 2: no status in entry; child closed agent_close -> done (end_reason step)
        {"id": "p2b", "started_at": 4.0, "end_reason": "cli_close",
         "messages": [{"assistant": None, "calls": [home_builder.delegate_call(
             ["task 2"], [{"api_calls": 3}])]}]},
        {"id": "c2", "parent": "p2b", "started_at": 4.5, "end_reason": "agent_close",
         "messages": [home_builder.user("task 2"),
                      home_builder.assistant("clean finish")]},
        # 3: no result row at all; child still open -> running
        {"id": "p3b", "started_at": 6.0, "end_reason": "cli_close",
         "messages": [{"assistant": None, "calls": [home_builder.call(
             "delegate_task", arguments={"tasks": [{"goal": "task 3"}]})]}]},
        {"id": "c3", "parent": "p3b", "started_at": 6.5,
         "messages": [home_builder.user("task 3")]},
    ])
    s1 = get_run_detail(home, "p1").stages[1]
    assert s1.worker.status == "failed"
    assert s1.worker.model == "sub-m"  # model from the child's sessions.model
    assert s1.worker.summary == "child text"  # fallback: child's last assistant turn
    s2 = get_run_detail(home, "p2b").stages[1]
    assert s2.worker.status == "done"
    s3 = get_run_detail(home, "p3b").stages[1]
    assert s3.worker.status == "running"
    assert s3.worker.session_id == "c3"  # FK child, no result row needed


def test_done_needs_summary_or_child_evidence(tmp_path, home_builder):
    # completed status WITHOUT a summary: done still requires SOME completion
    # evidence — the child's clean close supplies it here.
    home = home_builder.make(tmp_path / "ns", sessions=[
        {"id": "p5", "started_at": 1.0, "end_reason": "cli_close",
         "messages": [{"assistant": None, "calls": [home_builder.delegate_call(
             ["goal here"], [{"status": "completed"}])]}]},
        {"id": "c5", "parent": "p5", "started_at": 1.5, "end_reason": "agent_close",
         "messages": [home_builder.user("goal here"),
                      home_builder.assistant("child summary lives here")]},
    ])
    stage = get_run_detail(home, "p5").stages[1]
    assert stage.worker.status == "done"
    assert stage.worker.summary == "child summary lives here"


def test_fk_orphan_child_gets_own_stage_when_parent_pruned(tmp_path, home_builder):
    # FK-only linking: parent rows pruned (no delegate calls visible), yet the
    # child session exists with parent_session_id set -> honest stage per child.
    home = home_builder.make(tmp_path / "orph", sessions=[
        {"id": "p6", "started_at": 1.0, "end_reason": "cli_close", "messages": []},
        {"id": "c6", "parent": "p6", "started_at": 1.5, "end_reason": "agent_close",
         "messages": [home_builder.user("orphaned subtask"),
                      home_builder.assistant("worked")]},
    ])
    run = get_run_detail(home, "p6")
    assert len(run.stages) == 2
    st = run.stages[1]
    assert st.worker.session_id == "c6"
    assert st.worker.goal == "orphaned subtask"
    assert st.worker.status == "done"


def test_delegate_call_with_no_child_and_no_result_is_unknown_none(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "ul", sessions=[{
        "id": "p7", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [{"assistant": None, "calls": [
            home_builder.call("delegate_task",
                              arguments={"tasks": [{"goal": "x"}]})]}],
    }])
    stage = get_run_detail(home, "p7").stages[1]
    assert stage.worker.session_id is None
    assert stage.worker.status == "unknown"


# ----------------------------------------------------------- detail graceful

def test_get_run_detail_unknown_session_raises(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "fam", sessions=_family())
    with pytest.raises(UnknownSession):
        get_run_detail(home, "nope")


def test_get_run_detail_corrupt_db_raises_unknown_not_sqlite(tmp_path):
    db = tmp_path / "state.db"
    db.write_bytes(b"not a database")
    (tmp_path / "sessions").mkdir()
    with pytest.raises(UnknownSession):
        get_run_detail(tmp_path, "whatever")


# ------------------------------------------------------------ _mapping health

def test_mapping_has_no_unverified_column_facts():
    # v0.0.1.1 mission: every LAYOUT fact (files/tables/columns/roles) is
    # VERIFIED against the real db.  Genuinely-unproven vocabulary (failing
    # status/end_reason wording) may keep its UNVERIFIED tag — it is not a
    # layout key and belongs on the README checklist.
    layout_keys = [k for k in sources._mapping
                   if k.endswith(("_column", "_file", "_table"))
                   or k in ("child_source_value", "role_user", "role_assistant",
                            "role_tool", "transcripts_dir")]
    assert layout_keys, "mapping lost its layout keys"
    import re
    src = open(sources.__file__, encoding="utf-8").read()
    offenders = []
    for key in layout_keys:
        for line in src.splitlines():
            if re.match(rf'\s*"{re.escape(key)}":', line) and "UNVERIFIED" in line:
                offenders.append(line.strip())
    assert offenders == [], offenders

# ------------------------------------------- Task-1 polish (v0.0.1.1 Task 2)


def test_malformed_tool_result_json_keeps_row_and_warns_honestly(tmp_path, home_builder):
    # Polish C: a tool result row whose content isn't JSON only defeats the
    # success:false marker heuristic — the CALL IS KEPT (ok=True, the result
    # row exists).  The warning must say so; "row skipped" was false.
    home = home_builder.make(tmp_path / "mr", sessions=[{
        "id": "mres", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [
            home_builder.user("go"),
            home_builder.assistant(calls=[
                home_builder.call("read_file", arguments={"path": "a"},
                                  result="<<corrupted binary, not JSON>>"),
            ], ts=2.0),
            home_builder.assistant("done", ts=3.0),
        ],
    }])
    run = get_run_detail(home, "mres")
    worker = run.stages[0].worker
    assert [c.name for c in worker.tools] == ["read_file"]  # row kept
    # v0.0.10.2 Knife-3 RE-KEY (OWNER「H4做」12/10): corrupted content used
    # to borrow ok=True ("no failure marker found == success"). The honest
    # tristate reads NOTHING from unreadable prose: ok is ABSENT (None on
    # the model, key dropped on the wire). Row-kept + warning law unchanged.
    assert worker.tools[0].ok is None
    warns = [w for w in sources.WARNINGS if "tool result" in w]
    assert len(warns) == 1
    assert "row kept" in warns[0] and "row skipped" not in warns[0]


def test_resolved_trailing_tool_row_not_pending_done(tmp_path, home_builder):
    # Polish D (behaviour change): a closed session whose LAST row is a tool
    # result for a call a prior assistant turn LAUNCHED is resolved, not a
    # dangling tail -> positive completion evidence (clean end_reason over a
    # non-empty transcript) -> done, not unknown.
    home = home_builder.make(tmp_path / "tt", sessions=[{
        "id": "tail", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [
            home_builder.user("go"),
            home_builder.assistant(calls=[
                home_builder.call("read_file", arguments={"path": "a"},
                                  id="call_tail1"),
            ], ts=2.0),
            {"role": "tool", "content": "{}", "tool_name": "read_file",
             "tool_call_id": "call_tail1"},  # real order: result after call
        ],
    }])
    run = list_runs(home)[0]
    assert run.stages[0].worker.tools[0].ok is True  # resolved call
    assert run.summary_row()["status"] == "done"


def test_partially_resolved_trailing_tool_row_stays_unknown(tmp_path, home_builder):
    # Fix round 1 (polish D hole): an assistant row launches TWO calls; the
    # transcript ends after only ONE result row under cli_close.  The trailing
    # tool row resolves its own call, but the sibling call has NO result row --
    # an unresolved tool call at close -> unknown, never a fabricated done
    # (_session_status contract: no completion evidence).
    home = home_builder.make(tmp_path / "pt", sessions=[{
        "id": "part", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [
            home_builder.user("go"),
            home_builder.assistant(calls=[
                home_builder.call("read_file", arguments={"path": "a"},
                                  id="call_part1"),
                home_builder.call("read_file", arguments={"path": "b"},
                                  id="call_part2"),
            ], ts=2.0),
            {"role": "tool", "content": "{}", "tool_name": "read_file",
             "tool_call_id": "call_part1"},  # only call_part1 resolved
        ],
    }])
    run = list_runs(home)[0]
    worker = run.stages[0].worker
    assert [c.ok for c in worker.tools] == [True, False]  # part2 unresolved
    assert run.summary_row()["status"] == "unknown"


def test_orphan_trailing_tool_row_stays_unknown(tmp_path, home_builder):
    # Polish D counter-case (unchanged): a tool row whose call was never
    # launched by an assistant turn stays the conservative pending tail.
    home = home_builder.make(tmp_path / "ot", sessions=[{
        "id": "orph", "started_at": 1.0, "end_reason": "cli_close",
        "messages": [
            home_builder.user("go"),
            home_builder.assistant("thinking", ts=2.0),
            {"role": "tool", "content": "{}", "tool_name": "read_file",
             "tool_call_id": "call_never_launched"},
        ],
    }])
    assert list_runs(home)[0].summary_row()["status"] == "unknown"


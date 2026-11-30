"""Tests for the neutral trace model (argus.trace)."""


from argus.trace import Run, Stage, ToolCall, Worker


def _stage(name: str, status: str) -> Stage:
    return Stage(
        name=name,
        kind="other",
        status=status,
        started=None,
        ended=None,
        worker=None,
    )


def _run(*statuses: str) -> Run:
    return Run(
        session_id="s1",
        title="t",
        started="2026-11-30T00:00:00",
        methodology="superpowers",
        stages=[_stage(f"stage{i}", st) for i, st in enumerate(statuses)],
    )


def test_summary_row_status_precedence():
    # failed wins over running and done
    assert _run("done", "failed", "running").summary_row()["status"] == "failed"
    # all done -> done
    assert _run("done", "done").summary_row()["status"] == "done"
    # no failed/running, not all done -> unknown
    assert _run("done", "unknown").summary_row()["status"] == "unknown"
    # running beats the all-done check but loses to failed
    assert _run("done", "running").summary_row()["status"] == "running"
    assert _run("running", "failed").summary_row()["status"] == "failed"


def test_round_trip():
    import json

    run = _run("done")
    run.stages[0] = Stage(
        name="review",
        kind="review",
        status="done",
        started="2026-11-30T00:00:00",
        ended="2026-11-30T00:05:00",
        worker=Worker(
            session_id="child1",
            model="m",
            goal="g",
            summary="s",
            tools=[ToolCall(name="terminal", ok=True, ts=None)],
            status="done",
        ),
    )

    payload = run.to_dict()
    text = json.dumps(payload)  # must not raise
    assert json.loads(text) == payload
    assert payload["stages"][0]["worker"]["tools"][0]["name"] == "terminal"
    assert ToolCall(name="x", ok=False, ts="t").to_dict() == {
        "name": "x",
        "ok": False,
        "ts": "t",
        "args": None,
    }
    assert ToolCall(name="x", ok=True, args='{"a": 1}').to_dict()["args"] == '{"a": 1}'

    row = run.summary_row()
    assert set(row) == {
        "session_id",
        "title",
        "started",
        "methodology",
        "stages_done",
        "stages_total",
        "status",
    }
    assert row["stages_done"] == 1
    assert row["stages_total"] == 1

    # partial construction per the plan's Task-3 usage pattern must work
    partial = Stage(kind="other", worker=Worker(session_id="c"))
    assert partial.name == ""
    assert partial.status == "unknown"
    assert partial.worker.tools == []


def test_summary_row_empty_stages_is_unknown_not_vacuous_done():
    # Final-review wave 5: all() over [] is vacuously True - a stage-less Run
    # must say "unknown", never "done" (same honesty ruling as sources).
    run = Run(session_id="e", methodology="superpowers", stages=[])
    row = run.summary_row()
    assert row["status"] == "unknown"
    assert row["stages_total"] == 0


def test_worker_tools_total_defaults_to_len_tools():
    # Final-review wave 3: unset (-1) resolves to len(tools); a supplied
    # pre-cap total passes through untouched.
    assert Worker(tools=[ToolCall(name="a", ok=True)]).tools_total == 1
    assert Worker().tools_total == 0
    assert Worker(tools=[], tools_total=503).tools_total == 503

"""Task 3: sources reader tests (list_runs / get_run_detail / iter_jsonl).

Schema facts here are SYNTHETIC-home facts (controller ruling: real host data
unavailable); see tests/conftest.py docstring and argus/sources.py::_mapping.
"""

import builtins
import json
import sqlite3

import pytest

from argus import sources
from argus.sources import UnknownSession, get_run_detail, iter_jsonl, list_runs
from argus.trace import Run

# ---------------------------------------------------------------- iter_jsonl


def test_iter_jsonl_skips_bad_lines_and_counts(tmp_path, home_builder):
    home = tmp_path / "h"
    home_builder.make(home, sessions=[{"id": "a", "created_at": "2026-01-01T00:00:00",
                                       "lines": []}])
    f = home / "sessions" / "20260101_a.jsonl"
    with f.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps({"role": "user", "content": "go"}) + "\n")
        fh.write("not json at all\n")
        fh.write(json.dumps([1, 2, 3]) + "\n")  # valid json, wrong shape (not a dict)
        fh.write(json.dumps({"role": "gpt"}) + "\n")

    stream = iter_jsonl(f)
    objs = list(stream)
    assert [o["role"] for o in objs] == ["user", "gpt"]
    assert stream.bad_lines == 2  # the corrupt line and the non-dict line


def test_iter_jsonl_caps_at_max_lines(tmp_path, home_builder, monkeypatch):
    assert sources.MAX_LINES == 200_000  # brief-pinned guard
    home = tmp_path / "h"
    home_builder.make(home, sessions=[{"id": "a", "created_at": "2026-01-01T00:00:00",
                                       "lines": []}])
    f = home / "sessions" / "20260101_a.jsonl"
    with f.open("w", encoding="utf-8") as fh:
        for i in range(50):
            fh.write(json.dumps({"role": "gpt", "content": f"turn {i}"}) + "\n")
    monkeypatch.setattr(sources, "MAX_LINES", 10)
    objs = list(iter_jsonl(f))
    assert len(objs) == 10  # capped, and only 10 lines were ever parsed


def test_iter_jsonl_never_reads_whole_file(tmp_path, home_builder, monkeypatch):
    home = tmp_path / "h"
    home_builder.make(home, sessions=[{"id": "a", "created_at": "2026-01-01T00:00:00",
                                       "lines": [home_builder.gpt_turn(content="x")]}])
    f = home / "sessions" / "20260101_a.jsonl"
    real_open = builtins.open
    counter = {"whole": 0}

    class _Guard:
        def __init__(self, fh):
            self._fh = fh

        def read(self, *a):
            counter["whole"] += 1
            return self._fh.read(*a)

        def readlines(self, *a):
            counter["whole"] += 1
            return self._fh.readlines(*a)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return self._fh.__exit__(*a)

        def __iter__(self):
            return iter(self._fh)

        def __getattr__(self, name):
            return getattr(self._fh, name)

    def fake_open(path, *a, **k):
        return _Guard(real_open(path, *a, **k))

    monkeypatch.setattr(builtins, "open", fake_open)
    list(iter_jsonl(f))
    assert counter["whole"] == 0


# ------------------------------------------------------------------ list_runs

def _many_sessions(n):
    out = []
    for i in range(n):
        out.append({
            "id": f"s{i:03d}",
            "created_at": f"2026-01-{(i % 28) + 1:02d}T00:00:00",
            "lines": [
                {"role": "user", "content": f"task {i}"},
                {"role": "gpt", "content": "done", "ts": f"2026-01-01T00:00:0{i % 10}"},
            ],
        })
    return out


def test_list_runs_streams_and_caps(tmp_path, home_builder, monkeypatch):
    home = home_builder.make(tmp_path / "big", sessions=_many_sessions(101))
    real_open = builtins.open
    counter = {"whole": 0}

    class _Guard:
        def __init__(self, fh):
            self._fh = fh

        def read(self, *a):
            counter["whole"] += 1
            return self._fh.read(*a)

        def readlines(self, *a):
            counter["whole"] += 1
            return self._fh.readlines(*a)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return self._fh.__exit__(*a)

        def __iter__(self):
            return iter(self._fh)

        def __getattr__(self, name):
            return getattr(self._fh, name)

    monkeypatch.setattr(builtins, "open", lambda p, *a, **k: _Guard(real_open(p, *a, **k)))
    runs = list_runs(home)
    assert len(runs) == 100  # cap, per brief
    assert counter["whole"] == 0  # no whole-file reads anywhere
    assert {r.session_id for r in runs}  # 100 of 101; exact order asserted elsewhere


def test_list_runs_newest_first_and_top_level_only(tmp_path, home_builder):
    home = home_builder.make_family(tmp_path / "fam")
    runs = list_runs(home)
    assert [r.session_id for r in runs] == ["y", "x"]  # y created later; child excluded
    for r in runs:
        assert isinstance(r, Run)
        assert r.methodology == "unrecognized"
        assert r.title  # derived from first user turn
        assert r.started == {"y": "2026-01-02T09:00:00", "x": "2026-01-01T10:00:00"}[r.session_id]


def test_list_runs_real_completion_not_vacuous_done(tmp_path, home_builder):
    # Controller ruling: empty/vacuous 'done' is fabrication; status must come
    # from the transcript's own completion state when derivable.
    sessions = [
        {"id": "finished", "created_at": "2026-01-03T00:00:00",
         "lines": [home_builder.gpt_turn(content="all done", ts="t")]},
        {"id": "running", "created_at": "2026-01-03T01:00:00",
         "lines": [home_builder.gpt_turn(calls=[home_builder.tool_call("terminal")])]},
        {"id": "empty", "created_at": "2026-01-03T02:00:00", "lines": []},
        {"id": "flagged", "created_at": "2026-01-03T03:00:00",
         "lines": [home_builder.gpt_turn(content="x", completed=True)]},
    ]
    home = home_builder.make(tmp_path / "st", sessions=sessions)
    by_id = {r.session_id: r for r in list_runs(home)}
    assert by_id["finished"].summary_row()["status"] == "done"
    assert by_id["running"].summary_row()["status"] == "running"
    assert by_id["empty"].summary_row()["status"] == "unknown"
    assert by_id["flagged"].summary_row()["status"] == "done"
    # Worker entries only for the main agent: one stage per row, no child stages.
    for r in by_id.values():
        assert len(r.stages) <= 1
        if r.stages:
            assert r.stages[0].worker.session_id == r.session_id
        assert r.summary_row()["stages_total"] <= 1


def test_worker_tools_total_is_real_count_before_the_cap(tmp_path, home_builder, monkeypatch):
    # Final-review wave 3: tools_total counts EVERY call before
    # max_tools_per_worker so the frontend "+N more" stays honest on huge
    # transcripts (cap shrunk to 2 here; the 500 behaviour is identical).
    monkeypatch.setitem(sources._mapping, "max_tools_per_worker", 2)
    calls = [home_builder.tool_call(f"term{i}", result={"ok": True}) for i in range(3)]
    home = home_builder.make(tmp_path / "caps", sessions=[
        {"id": "big", "created_at": "2026-01-06T00:00:00",
         "lines": [home_builder.user_turn("many tools"),
                   home_builder.gpt_turn(calls=calls, completed=True)]},
    ])
    run = get_run_detail(home, "big")
    w = run.stages[0].worker
    assert len(w.tools) == 2
    assert w.tools_total == 3
    assert run.to_dict()["stages"][0]["worker"]["tools_total"] == 3


def test_list_runs_missing_transcript_honest_unknown(tmp_path, home_builder):
    home = home_builder.make(tmp_path / "mt", sessions=[
        {"id": "gone", "created_at": "2026-01-04T00:00:00", "lines": []},
    ])
    (home / "sessions" / "20260104_gone.jsonl").unlink()  # db row, no transcript
    runs = list_runs(home)
    assert len(runs) == 1
    assert runs[0].title is None
    assert runs[0].summary_row()["status"] == "unknown"
    assert runs[0].started == "2026-01-04T00:00:00"  # created_at is still honest


def test_list_runs_corrupt_db_returns_empty_and_never_writes(tmp_path):
    db = tmp_path / "state.db"
    db.write_bytes(b"this is definitely not sqlite")
    (tmp_path / "sessions").mkdir()
    before = {p.name: p.stat().st_mtime_ns for p in tmp_path.iterdir()}
    assert list_runs(tmp_path) == []  # graceful, like probe_home
    after = {p.name: p.stat().st_mtime_ns for p in tmp_path.iterdir()}
    assert after == before  # read-only contract


def test_list_runs_never_creates_state_db(tmp_path):
    (tmp_path / "sessions").mkdir()
    assert list_runs(tmp_path) == []
    assert not (tmp_path / "state.db").exists()


# ----------------------------------------------------------- get_run_detail

def test_detail_adds_delegate_stages_for_children(tmp_path, home_builder):
    home = home_builder.make_family(tmp_path / "fam")
    run = get_run_detail(home, "x")
    assert run.stages[0].worker.session_id == "x"  # main agent
    delegates = [s for s in run.stages if s.worker and s.worker.session_id == "child_x1"]
    assert len(delegates) == 1
    st = delegates[0]
    assert st.kind == "other"
    assert st.worker.status == "done"
    assert st.worker.summary == "notes collected"
    assert st.worker.goal == "collect probe notes"  # from child's first user turn
    assert [t.name for t in run.stages[0].worker.tools] == ["read_file", "delegate_task"]


def test_detail_child_worker_status(tmp_path, home_builder):
    # Review-Focus line 5: interrupted/timed_out results must NOT render done.
    sessions = [{
        "id": "p", "created_at": "2026-01-05T00:00:00",
        "lines": [
            home_builder.gpt_turn(calls=[
                home_builder.delegate(result={"session_id": "c1", "status": "interrupted"}),
                home_builder.delegate(result={"session_id": "c2", "status": "timed_out",
                                              "summary": "partial work"}),
                home_builder.delegate(result="the child was interrupted before finishing"),
            ], ts="t"),
            home_builder.gpt_turn(content="wrapped up", ts="t2"),
        ],
    }]
    home = home_builder.make(tmp_path / "ds", sessions=sessions)
    run = get_run_detail(home, "p")
    kids = {s.worker.session_id: s for s in run.stages if s.kind == "other"
            and s.worker and s.worker.session_id != "p"}
    assert len(kids) == 3
    for k in kids.values():
        assert k.worker.status != "done"
        assert k.status != "done"
    assert kids["c1"].worker.status == kids["c2"].worker.status == "failed"


def test_child_session_missing_unknown(tmp_path, home_builder):
    # Review-Focus line 3: referenced-but-absent child transcript -> unknown, no raise.
    sessions = [{
        "id": "p2", "created_at": "2026-01-06T00:00:00",
        "lines": [
            home_builder.gpt_turn(calls=[
                home_builder.delegate(result={"session_id": "vanished",
                                              "summary": "no completion evidence"}),
            ], ts="t"),
            home_builder.gpt_turn(content="end", ts="t2"),
        ],
    }]
    home = home_builder.make(tmp_path / "cm", sessions=sessions)
    run = get_run_detail(home, "p2")  # must not raise
    child = [s for s in run.stages if s.worker and s.worker.session_id == "vanished"]
    assert len(child) == 1
    assert child[0].worker.status == "unknown"


def test_detail_unlinkable_delegate_has_none_session_id(tmp_path, home_builder):
    # "child id if linkable, else None": no result id AND no db parent link.
    sessions = [{
        "id": "p3", "created_at": "2026-01-07T00:00:00",
        "lines": [home_builder.gpt_turn(calls=[home_builder.delegate(result=None)], ts="t")],
    }]
    home = home_builder.make(tmp_path / "ul", sessions=sessions)
    run = get_run_detail(home, "p3")
    child = run.stages[-1]
    assert child.kind == "other"
    assert child.worker.session_id is None
    assert child.worker.status == "unknown"  # pending call, no evidence


def test_detail_tools_capped_at_500(tmp_path, home_builder):
    calls = [home_builder.tool_call("terminal", args={"i": i}, result={"ok": True})
             for i in range(600)]
    sessions = [{"id": "busy", "created_at": "2026-01-08T00:00:00",
                 "lines": [home_builder.gpt_turn(calls=calls, ts="t")]}]
    home = home_builder.make(tmp_path / "cap", sessions=sessions)
    run = get_run_detail(home, "busy")
    assert len(run.stages[0].worker.tools) == 500


def test_detail_child_link_falls_back_to_db_parent_id(tmp_path, home_builder):
    # result without session_id, but db says child_b is p4's child -> linkable.
    sessions = [
        {"id": "p4", "created_at": "2026-01-09T00:00:00", "lines": [
            home_builder.gpt_turn(calls=[home_builder.delegate(result=None)], ts="t")]},
        {"id": "child_b", "parent_id": "p4", "created_at": "2026-01-09T00:00:01",
         "lines": [home_builder.user_turn("subtask goal"),
                   home_builder.gpt_turn(content="sub done", ts="t2")]},
    ]
    home = home_builder.make(tmp_path / "fb", sessions=sessions)
    run = get_run_detail(home, "p4")
    child = run.stages[-1]
    assert child.worker.session_id == "child_b"
    assert child.worker.status == "done"  # derived from child's own transcript
    assert child.worker.goal == "subtask goal"


def test_get_run_detail_unknown_session_raises(tmp_path, home_builder):
    home = home_builder.make_family(tmp_path / "fam")
    with pytest.raises(UnknownSession):
        get_run_detail(home, "nope")


def test_get_run_detail_corrupt_db_raises_unknown_not_sqlite(tmp_path):
    db = tmp_path / "state.db"
    db.write_bytes(b"not a database")
    (tmp_path / "sessions").mkdir()
    with pytest.raises(UnknownSession):
        get_run_detail(tmp_path, "whatever")

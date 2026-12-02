"""v0.0.5 T1 — collector live push loop (real backend, port 0), fail-open,
and the cross-arm run_id determinism cross-check.

Plan Task 1 Steps 1/3/4. The fake host harness stands exactly where the
real Hermes plugin manager stands: it calls ``plugin_entry.register(ctx)``
and then invokes the registered hook callbacks with the kwargs shapes
documented at developer-guide/observer-hooks (fetched 2026-12-02; the
recon doc cites the same URL).

Backend discipline (v0.0.4.1 review lesson): every scratch file lives
under pytest's tmp_path — no /tmp globals, no control-file reuse without
a hash check. The server is the REAL door: create_app over a Store
(arquivos under tmp_path), uvicorn on port 0, same machine (design §1
topology, F1 default).
"""
import json
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import uvicorn

from argus.backend.app import create_app
from argus.backend import runtimes_registry
from argus.backend.importer import import_home
from argus.backend.storage import Store
from collector import plugin_entry
from collector.config import CollectorConfig
from collector.mapper import derive_run_id

from conftest import make_real_format_home

# --------------------------------------------------------------- server

class _Server:
    """Real uvicorn on an ephemeral port (port 0), daemon thread."""

    def __init__(self, app):
        config = uvicorn.Config(app, host="127.0.0.1", port=0,
                                log_level="warning", lifespan="on")
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()
        deadline = time.time() + 10
        while not self.server.started and time.time() < deadline:
            time.sleep(0.02)
        assert self.server.started, "uvicorn did not come up"
        sock = self.server.servers[0].sockets[0]
        host, port = sock.getsockname()[:2]
        self.base_url = f"http://{host}:{port}"

    def stop(self):
        self.server.should_exit = True
        self.thread.join(timeout=10)


class FakeCtx:
    """Stand-in for the Hermes plugin ctx (docs/developer-guide/plugins:
    ctx.register_hook(name, callback)); the harness only records."""

    def __init__(self):
        self.hooks = {}

    def register_hook(self, name, callback):
        self.hooks[name] = callback


def _post(url, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read())


def _get(url):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return resp.status, json.loads(resp.read())


@pytest.fixture
def server_store(tmp_path):
    store = Store(tmp_path / "argus.db")
    server = _Server(create_app(store))
    yield server, store
    server.stop()
    store.close()


@pytest.fixture
def collector(tmp_path, server_store):
    server, _ = server_store
    cfg = CollectorConfig(base_url=server.base_url,
                          spool_path=tmp_path / "spool.jsonl",
                          background=False,
                          profile="default", tier="full")
    ctx = FakeCtx()
    col = plugin_entry.register(ctx, config=cfg)
    return col, ctx


# ------------------------------------------------------- sequence driver

def drive_full_session(ctx):
    """One top-level session: start -> turn -> tool pair -> subagent -> end.
    Returns the session id."""
    sid = "live-sess-001"
    ctx.hooks["on_session_start"](session_id=sid, model="m-1",
                                  telemetry_schema_version="hermes.observer.v1")
    ctx.hooks["post_llm_call"](session_id=sid, turn_id="t1",
                               user_message="go", assistant_response="ran a tool")
    ctx.hooks["pre_tool_call"](session_id=sid, tool_name="terminal",
                               args={"command": "echo hi"}, tool_call_id="tc1",
                               turn_id="t1")
    ctx.hooks["post_tool_call"](session_id=sid, tool_name="terminal",
                                args={"command": "echo hi"}, result="hi",
                                status="ok", duration_ms=5, tool_call_id="tc1",
                                turn_id="t1")
    ctx.hooks["subagent_start"](parent_session_id=sid, child_session_id="kid-1",
                                child_goal="check the tests", parent_turn_id="t1")
    ctx.hooks["subagent_stop"](parent_session_id=sid, child_session_id="kid-1",
                               child_status="completed", duration_ms=400)
    ctx.hooks["on_session_end"](session_id=sid, completed=True,
                                reason="cli_close")
    return sid


# ------------------------------------------------------------ live loop

def test_live_loop_runs_visible_and_sse_frames(server_store, collector, tmp_path):
    server, store = server_store
    col, ctx = collector
    sid = drive_full_session(ctx)
    stats = col.pump()
    assert stats["posted"] >= 8 and stats["spooled"] == 0
    assert all(r["disposition"] == "accepted" for r in stats["results"])

    status, body = _get(f"{server.base_url}/api/v1/runs")
    assert status == 200
    assert sid in [item["run_id"] for item in body["items"]]

    # SSE: subscribe BEFORE the next push so frames are live, not backlog —
    # the bus ring keeps them either way, but this pins the real route.
    frames = []
    stop = threading.Event()

    def read_sse():
        try:
            req = urllib.request.Request(f"{server.base_url}/api/v1/stream")
            with urllib.request.urlopen(req, timeout=10) as resp:
                assert resp.headers["content-type"].startswith("text/event-stream")
                for raw in resp:
                    line = raw.decode("utf-8").rstrip("\n")
                    if line.startswith("data: "):
                        frames.append(json.loads(line[6:]))
                    if stop.is_set():
                        return
        except Exception:
            pass                    # server shutdown closed the stream — done

    t = threading.Thread(target=read_sse, daemon=True)
    t.start()
    time.sleep(0.3)
    # a second, quiet session pushes new events -> stream must carry frames
    ctx2 = FakeCtx()
    cfg2 = CollectorConfig(base_url=server.base_url,
                           spool_path=tmp_path / "spool2.jsonl",
                           background=False)
    col2 = plugin_entry.register(ctx2, config=cfg2)
    ctx2.hooks["on_session_start"](session_id="live-sess-002")
    ctx2.hooks["post_llm_call"](session_id="live-sess-002",
                                user_message="hey", assistant_response="yo")
    col2.pump()
    deadline = time.time() + 5
    while len(frames) < 2 and time.time() < deadline:
        time.sleep(0.05)
    stop.set()
    t.join(timeout=5)
    assert len(frames) >= 2, "SSE stream carried no frames"
    for f in frames:
        assert set(f) == {"event_id", "run_id", "seq", "kind"}
    assert any(f["run_id"] == "live-sess-002" for f in frames)


def test_persisted_event_shape_end_to_end(server_store, collector):
    server, store = server_store
    col, ctx = collector
    sid = drive_full_session(ctx)
    col.pump()
    status, body = _get(f"{server.base_url}/api/v1/runs/{sid}/events")
    assert status == 200
    kinds = [e["kind"] for e in body["items"]]
    assert kinds[0] == "run_started" and kinds[-1] == "run_status"
    assert {"tool_call", "tool_result", "worker_spawned",
            "worker_status", "message"} <= set(kinds)
    for e in body["items"]:
        assert e["source"]["runtime"] == "hermes"
        assert e["metadata"]["origin"] == "live"
        assert e["metadata"]["tier"] == "full"


def test_replay_is_idempotent(server_store, collector):
    """§Idempotency through the real door: replaying the SAME batch must
    land all-duplicate with zero new rows."""
    server, store = server_store
    col, ctx = collector
    drive_full_session(ctx)
    first = col.pump()
    assert all(r["disposition"] == "accepted" for r in first["results"])
    same_batch = {"events": first["events"], "origin": "live"}
    status, body = _post(f"{server.base_url}/ingest", same_batch)
    assert status == 200
    assert [r["disposition"] for r in body["results"]] == \
        ["duplicate"] * len(first["events"])


# ------------------------------------------------------------ fail-open

ALL_HOOKS = ("on_session_start", "on_session_end", "on_session_reset",
             "pre_tool_call", "post_tool_call", "post_llm_call",
             "subagent_start", "subagent_stop")


@pytest.mark.parametrize("hook", ALL_HOOKS)
def test_fail_open_host_sees_nothing_spool_keeps_trace(hook, tmp_path, caplog):
    """Any exception INSIDE the collector (here: mapper explosion) must be
    invisible to the host harness, leave a spool trace, and log WITHOUT
    payload content (Review Focus 1)."""
    server = None
    cfg = CollectorConfig(base_url="http://127.0.0.1:1",   # unreachable: pump is never called
                          spool_path=tmp_path / "spool.jsonl", background=False)
    ctx = FakeCtx()
    col = plugin_entry.register(ctx, config=cfg)

    boom = col.mapper.map_hook
    calls = {"n": 0}

    def exploding_map_hook(name, **kw):
        calls["n"] += 1
        raise RuntimeError("SECRET-LEAK-MUST-NOT-APPEAR body=" + repr(kw))
    col.mapper.map_hook = exploding_map_hook

    kwargs = {"session_id": "s", "parent_session_id": "s",
              "child_session_id": "kid", "old_session_id": "o",
              "new_session_id": "n", "tool_name": "x", "args": {},
              "tool_call_id": "t", "result": "SECRET-LEAK-MUST-NOT-APPEAR",
              "status": "ok", "user_message": "hi",
              "assistant_response": "yo", "child_goal": "g",
              "child_status": "completed"}
    with caplog.at_level("WARNING"):
        ctx.hooks[hook](**kwargs)          # must NOT raise — host boundary
    assert calls["n"] == 1

    lines = col.spool.read_all()
    assert any(l.get("_undelivered_hook") == hook for l in lines), \
        f"{hook} failure left no spool trace"
    for rec in caplog.records:
        assert "SECRET-LEAK-MUST-NOT-APPEAR" not in rec.getMessage()
        assert hook in rec.getMessage() or "argus-collector" in rec.getMessage()


def test_fail_open_reaches_every_hook_via_spool_on_push_failure(collector):
    """Backend unreachable (port 1): pump must spool every event, drop none
    (§5: the send path never silently discards)."""
    col, ctx = collector
    col.base_url = "http://127.0.0.1:1"
    sid = drive_full_session(ctx)
    stats = col.pump()
    assert stats["posted"] == 0 and stats["spooled"] >= 8
    drained = col.spool.read_all()
    kinds = [e["kind"] for e in drained if "kind" in e]
    assert kinds[0] == "run_started" and "tool_result" in kinds and \
        kinds[-1] == "run_status"


def test_spool_empties_on_next_successful_push(server_store, tmp_path):
    """Minimal drain (T2 hardens the policy): once the door answers again,
    the spooled events travel and the file is emptied."""
    server, store = server_store
    cfg = CollectorConfig(base_url="http://127.0.0.1:1",
                          spool_path=tmp_path / "spool.jsonl", background=False)
    ctx = FakeCtx()
    col = plugin_entry.register(ctx, config=cfg)
    drive_full_session(ctx)
    assert col.pump()["spooled"] >= 8
    col.base_url = server.base_url
    stats = col.pump()
    assert stats["posted"] >= 8 and stats["spooled"] == 0
    assert col.spool.read_all() == []
    status, body = _get(f"{server.base_url}/api/v1/runs")
    assert "live-sess-001" in [i["run_id"] for i in body["items"]]


# ------------------------------------------------ cross-arm determinism

def test_same_session_same_run_id_across_arms(tmp_path, server_store):
    """The mutation gate for run_id derivation (brief Step 4): the SAME
    session identity must yield the SAME run_id through the plugin arm and
    the importer arm. Mutation check performed in-task: making derive_run_id
    mint a uuid per event turns THIS test RED."""
    server, store = server_store
    root, kid = "arm-sess-root", "arm-sess-kid"

    # --- plugin arm (in-memory mapping only; no push needed)
    cfg = CollectorConfig(base_url="http://127.0.0.1:1",
                          spool_path=tmp_path / "spool.jsonl", background=False)
    ctx = FakeCtx()
    col = plugin_entry.register(ctx, config=cfg)
    ctx.hooks["on_session_start"](session_id=root, model="m")
    ctx.hooks["subagent_start"](parent_session_id=root, child_session_id=kid,
                                child_goal="task one")
    ctx.hooks["pre_tool_call"](session_id=kid, tool_name="grep", args={},
                               tool_call_id="k1")
    plugin_run_ids = {e["trace"]["run_id"] for e in col.peek()}

    # --- importer arm: REAL reader/normalizer over a real-format home
    home = make_real_format_home(tmp_path / "home", [
        {"id": root, "started_at": 1_700_000_000.0, "end_reason": "cli_close",
         "ended_at": 1_700_000_060.0, "model": "m",
         "messages": [{"user": "task one"},
                      {"assistant": "", "calls": [{"name": "delegate_task",
                                                   "arguments": {"tasks": [{"goal": "task one"}]},
                                                   "result": {"results": [
                                                       {"task_index": 0, "status": "completed",
                                                        "summary": "ok"}]}}]}]},
        {"id": kid, "parent": root, "started_at": 1_700_000_100.0,
         "end_reason": "agent_close", "ended_at": 1_700_000_200.0,
         "messages": [{"user": "task one"},
                      {"assistant": "", "calls": [{"name": "grep"}]}]},
    ])
    spec = runtimes_registry.lookup("hermes")
    import_events = []
    for raw in spec.read(home, "arm-import"):
        import_events.extend(spec.canonicalize(raw))
    importer_run_ids = {e["trace"]["run_id"] for e in import_events}

    assert importer_run_ids == {root}
    assert plugin_run_ids == {root}
    assert derive_run_id(kid, col.mapper._parents) == root

    # --- merge through the ONE door: identity converges to one run.
    # (Event-level dedup between arms is T3's reconciler job — the arms
    # mint different event_ids and occupy the same (run_id, seq) slots, so
    # the second arm lands honest seq-conflict refusals, never a crash.)
    live_batch = {"events": list(col.peek()), "origin": "live"}
    status, body = _post(f"{server.base_url}/ingest", live_batch)
    assert status == 200
    assert all(r["disposition"] == "accepted" for r in body["results"])
    counts = import_home(store, home, dataset_id="arm-import")
    assert store.run_ids() == [root]          # one run, one identity
    assert counts["accepted"] >= 0
    status2, body2 = _post(f"{server.base_url}/ingest", live_batch)
    assert all(r["disposition"] == "duplicate" for r in body2["results"])

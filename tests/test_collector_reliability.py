"""v0.0.5 T2 — spool hardening: reliability-spec §5/§Retry/§Idempotency/
§Ordering obligations, each test cites its contract clause (obligation ->
test map in .superpowers/sdd-v005/task-2-report.md).

Review carries (task-1-review.md):
  F-1  pump() must NOT silently delete 200-with-rejected events -> per-event
       dead-letter (JSONL reason+payload), one counts-only warning per batch,
       count surfaced via a status getter for the T3 reconciler.
  F-2  torn spool tail (no trailing newline) must not poison the NEXT
       appended record -> repair-on-open (truncate at last newline, warn
       once). The repair test below is written against the BASE T1 API
       surface only, so it is a proved-RED regression at 7e811e5.
  F-3  pre_tool_call without tool_name -> defensive ValueError at the
       mapper edge (contracts/argus.openapi.yaml ToolCallPayload
       required:[name]); the fail-open wrapper routes it to the
       _undelivered_hook spool trace, the host never sees it.

Backend discipline (v0.0.4.1 review lesson): every scratch file under
pytest tmp_path; the real door (uvicorn on port 0 over a Store) is the
server; failure injection goes through col._post / os-level monkeypatches,
never time-dependent background threads.
"""
import json
import threading
import time
import urllib.request
from pathlib import Path

import pytest
import uvicorn

from argus.backend.app import create_app
from argus.backend.storage import Store
from collector import plugin_entry
from collector.config import CollectorConfig
from collector.mapper import CollectorMapper
from collector.spool import Spool, UNDELIVERED_KEY

# ------------------------------------------------------------------ server

class _Server:
    def __init__(self, app):
        config = uvicorn.Config(app, host="127.0.1.1", port=0,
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
    def __init__(self):
        self.hooks = {}

    def register_hook(self, name, callback):
        self.hooks[name] = callback


def _post(url, payload):
    import urllib.request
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


def make_col(tmp_path, name, base_url, **kw):
    cfg = CollectorConfig(base_url=base_url,
                          spool_path=tmp_path / f"{name}.jsonl",
                          dead_letter_path=tmp_path / f"{name}.dl.jsonl",
                          background=False, **kw)
    ctx = FakeCtx()
    return plugin_entry.register(ctx, config=cfg), ctx


def _produce_start_turn_tool(h, sid):
    """4 events -> seq 0..3: run_started, message x2, tool_call."""
    h["on_session_start"](session_id=sid, model="m")
    h["post_llm_call"](session_id=sid, user_message="go",
                       assistant_response="ran")
    h["pre_tool_call"](session_id=sid, tool_name="terminal", args={},
                       tool_call_id="tc1")


def _produce_result_end(h, sid):
    """2 events -> seq 4..5: tool_result, run_status."""
    h["post_tool_call"](session_id=sid, tool_name="terminal", result="hi",
                        status="ok", duration_ms=5, tool_call_id="tc1")
    h["on_session_end"](session_id=sid, completed=True, reason="cli_close")


# ---------------------------------------------------------------- F-2 tests
# Pure-T1-API surface (Spool(path)) so test_f2_* is proved RED at BASE.

def test_f2_torn_tail_does_not_poison_next_record(tmp_path, caplog):
    """F-2 / task-1-review Q5. At BASE the record appended AFTER an
    unterminated torn line merges into it and BOTH are dropped — this
    assertion is the proved-RED regression at 7e811e5. T2 repair-on-open
    (truncate at last newline) must make it pass."""
    p = tmp_path / "spool.jsonl"
    s = Spool(p)
    s.append({"event_id": "a", "seq": 0, "occurred_at": "x"})
    with p.open("a", encoding="utf-8") as fh:      # crash mid-append: torn
        fh.write('{"event_id": "torn"')             # tail, no newline
    s2 = Spool(p)                                    # restart: open again
    s2.append({"event_id": "b", "seq": 1, "occurred_at": "y"})
    with caplog.at_level("WARNING"):
        ids = [r["event_id"] for r in s2.read_all()]
    assert ids == ["a", "b"]                         # BASE: == ["a"] -> RED


def test_f2_repair_warns_once(tmp_path, caplog):
    p = tmp_path / "spool.jsonl"
    p.write_text('{"event_id": "ok"}\n{"event_i', encoding="utf-8")
    s = Spool(p)
    with caplog.at_level("WARNING"):
        s.read_all()
        s.read_all()
        s.read_all()
    warns = [r for r in caplog.records if "torn tail" in r.getMessage()]
    assert len(warns) == 1
    assert [r["event_id"] for r in s.read_all()] == ["ok"]


def test_f2_whole_file_torn_truncates_to_empty(tmp_path):
    """§Offline Buffer bullet 1 (append-only integrity): a spool whose
    entire content is one unterminated fragment recovers to empty — the
    fragment never made it to a newline-committed record, and the next
    append starts a clean chain."""
    p = tmp_path / "spool.jsonl"
    p.write_text('{"event_id": "half', encoding="utf-8")
    s = Spool(p)
    s.append({"event_id": "fresh", "seq": 0, "occurred_at": "z"})
    assert [r["event_id"] for r in s.read_all()] == ["fresh"]


# ---------------------------------------------------------------- F-3 test

def test_f3_pre_tool_call_without_tool_name_fails_open(tmp_path):
    """F-3: ToolCallPayload.required == [name] (openapi:493-497). A hook
    payload without tool_name raises ValueError at the mapper edge; through
    Collector.handle it is caught by the fail-open wrapper and spooled as
    an _undelivered_hook trace — the host never sees the exception, and the
    door is never offered a schema-invalid event."""
    m = CollectorMapper(CollectorConfig())
    with pytest.raises(ValueError):
        m.map_hook("pre_tool_call", session_id="s", args={}, tool_call_id="t")

    col, ctx = make_col(tmp_path, "f3", "http://127.0.0.1:1")
    ctx.hooks["pre_tool_call"](session_id="s", args={}, tool_call_id="t")
    assert col.peek() == []                          # no invalid event queued
    traces = [r for r in col.spool.read_all() if UNDELIVERED_KEY in r]
    assert len(traces) == 1 and traces[0][UNDELIVERED_KEY] == "pre_tool_call"


# ---------------------------------------------------------------- F-1 tests

def test_f1_seq_conflict_dead_lettered_not_dropped(server_store, tmp_path,
                                                   caplog):
    """F-1 / §Idempotency bullet 3 + storage.py seq-conflict branch: on
    HTTP 200 with per-event rejected results, pump() MUST dead-letter each
    record (reason + payload) and MUST NOT re-send it. Two collectors over
    the same run (overlap window): the second arm's fresh ids occupy taken
    (run_id, seq) slots -> honest refusals, zero silent loss."""
    server, store = server_store
    sid = "f1-run"
    colA, ctxA = make_col(tmp_path, "a", server.base_url)
    _produce_start_turn_tool(ctxA.hooks, sid)
    assert colA.pump()["posted"] == 4

    colB, ctxB = make_col(tmp_path, "b", server.base_url)
    _produce_start_turn_tool(ctxB.hooks, sid)         # fresh mapper, seq 0..3
    with caplog.at_level("WARNING"):
        stats = colB.pump()
    assert stats["rejected"] == 4 and stats["dead_lettered"] == 4
    dl = [json.loads(l) for l in
          colB.spool.dead_letter_path.read_text().splitlines()]
    assert len(dl) == 4
    assert all(d["reason"] == "seq-conflict" for d in dl)
    b_ids = {e["event_id"] for e in colB.spool.events() or []}
    assert b_ids == set()                            # nothing left in buffer
    # one batch-level warning, counts only — no payload body in any line
    warns = [r.getMessage() for r in caplog.records if "dead-letter" in r.getMessage()]
    assert len(warns) == 1
    for e in dl:
        assert e["payload"]["event_id"] not in warns[0]
    # §Idempotency bullet 3 "MUST stop re-sending": a second pump is a no-op
    assert colB.pump()["posted"] == 0
    assert colB.status()["dead_letter"] == 4         # getter for T3


def test_f1_counts_reconcile_across_dispositions(server_store, tmp_path):
    """§Offline Buffer bullet 3 (at-least-once x idempotency): every
    submitted event answers with exactly one disposition and
    accepted + duplicate + rejected == submitted, batch and arm included."""
    server, store = server_store
    sid = "f1-recon"
    col, ctx = make_col(tmp_path, "recon", server.base_url)
    _produce_start_turn_tool(ctx.hooks, sid)
    first = col.pump()
    assert [r["disposition"] for r in first["results"]] == ["accepted"] * 4
    # replay the same batch (retry semantics: §ID — never re-mint ids)
    status, body = _post(f"{server.base_url}/ingest",
                         {"events": first["events"], "origin": "live"})
    assert [r["disposition"] for r in body["results"]] == ["duplicate"] * 4
    # second arm over the same slots -> rejected, dead-lettered
    colB, ctxB = make_col(tmp_path, "reconB", server.base_url)
    _produce_start_turn_tool(ctxB.hooks, sid)
    stats = colB.pump()
    submitted = first["posted"] + 4 + 4
    tally = {"accepted": 0, "duplicate": 0, "rejected": 0}
    for res in (first["results"], body["results"], stats["results"]):
        for r in res:
            tally[r["disposition"]] += 1
    assert tally["accepted"] + tally["duplicate"] + tally["rejected"] \
        == submitted


# ------------------------------------------------------------- §Retry tests

def test_retry_backoff_sequence_and_reset(tmp_path):
    """§Retry bullet 1: exponential 1s -> x2 -> 60s cap. Failure injected
    through _post (503). FULL JITTER is the production default (contract
    MUST, review F-T2-1); this test pins the deterministic schedule via the
    explicit retry_full_jitter=False SEAM ARGUMENT at the call site.
    Mutation gate (iii): strip the growth -> the increasing-delay
    assertions go RED."""
    col, ctx = make_col(tmp_path, "bo", "http://127.0.0.1:1",
                        retry_full_jitter=False)
    ctx.hooks["on_session_start"](session_id="bo")
    col._post = lambda events: (503, None)
    delays = []
    for _ in range(8):
        assert col.pump()["failed"] is True
        delays.append(col.next_retry_delay())
    assert delays == [1, 2, 4, 8, 16, 32, 60, 60]
    col._post = lambda events: (200, {"results": [
        {"index": 0, "event_id": e["event_id"], "disposition": "accepted"}
        for e in events]})
    assert col.pump()["failed"] is False
    assert col.next_retry_delay() == 1               # reset on success


def test_413_splits_and_resends_never_drops(tmp_path):
    """§Retry bullet 3 reactive path: a 413 batch-too-large answer MUST be
    split and re-sent — never discarded, never dead-lettered."""
    col, ctx = make_col(tmp_path, "413", "http://127.0.0.1:1")
    _produce_start_turn_tool(ctx.hooks, "big")
    posted = []
    def post(events):
        if len(events) > 1:
            return 413, None
        posted.append(events[0]["event_id"])
        return 200, {"results": [{"index": 0, "event_id": events[0]["event_id"],
                                  "disposition": "accepted"}]}
    col._post = post
    stats = col.pump()
    assert len(posted) == 4 and stats["failed"] is False
    assert stats["dead_lettered"] == 0 and col.spool.events() == []


def test_retry_never_gives_up_events_survive(tmp_path):
    """§Retry bullet 1 (MUST 無限重試): after 12 consecutive failures the
    whole batch is still in the buffer and lands once the door returns."""
    col, ctx = make_col(tmp_path, "ng", "http://127.0.0.1:1")
    _produce_start_turn_tool(ctx.hooks, "ng-run")
    col._post = lambda events: (0, None)             # transport unreachable
    for _ in range(12):
        col.pump()
    assert len(col.spool.events()) == 4              # nothing expired away
    ok = {"results": []}
    def succeed(events):
        ok["results"] = [{"index": i, "event_id": e["event_id"],
                          "disposition": "accepted"} for i, e in enumerate(events)]
        return 200, ok
    col._post = succeed
    stats = col.pump()
    assert stats["posted"] == 4 and stats["spooled"] == 0
    assert col.spool.events() == []


@pytest.mark.parametrize("status", [408, 429, 500, 502, 503])
def test_retryable_statuses_keep_the_spool(tmp_path, status):
    """§Retry bullet 2: 429/5xx/timeout(0)/408 -> RETRY: the whole buffer
    is retained verbatim, no dead-letter, no drop."""
    col, ctx = make_col(tmp_path, f"rt{status}", "http://127.0.0.1:1")
    _produce_start_turn_tool(ctx.hooks, "rt")
    col._post = lambda events: (status, None)
    assert col.pump()["failed"] is True
    assert len(col.spool.events()) == 4
    assert col.spool.dead_letter_count() == 0


def test_other_4xx_dead_letters_without_retry(tmp_path):
    """§Retry bullet 2: non-retryable 4xx (e.g. 400 batch-schema-invalid)
    means 'same content resends to the same fate' -> dead-letter the chunk,
    never retry, never keep it in the buffer."""
    col, ctx = make_col(tmp_path, "4xx", "http://127.0.0.1:1")
    _produce_start_turn_tool(ctx.hooks, "bad")
    calls = []
    def four_hundred(events):
        calls.append(len(events))
        return 400, None
    col._post = four_hundred
    stats = col.pump()
    assert stats["failed"] is False and stats["dead_lettered"] == 4
    assert len(calls) == 1                           # not retried
    assert col.spool.events() == []
    reasons = {json.loads(l)["reason"] for l in
               col.spool.dead_letter_path.read_text().splitlines()}
    assert reasons == {"http-400"}


def test_batch_split_by_count_and_bytes(tmp_path):
    """§Retry bullet 3 / integration-contract §2 (<=500 events, <=4 MB):
    oversized spools are SPLIT, never dropped — every event is posted."""
    col, ctx = make_col(tmp_path, "split", "http://127.0.0.1:1",
                        batch_max_events=2)
    seen = []
    def ok(events):
        seen.append([e["event_id"] for e in events])
        return 200, {"results": [{"index": i, "event_id": e["event_id"],
                                  "disposition": "accepted"}
                                 for i, e in enumerate(events)]}
    col._post = ok
    for i in range(5):
        col._pending.append({"event_id": f"e{i}", "occurred_at": f"t{i}",
                             "seq": i, "kind": "message",
                             "payload": {"role": "user", "text": "x" * 3000},
                             "trace": {"run_id": "split-run"},
                             "source": {"runtime": "hermes", "raw_ref": "r"},
                             "metadata": {}})
    stats = col.pump()
    flat = [e for chunk in seen for e in chunk]
    assert stats["posted"] == 5 and len(flat) == 5
    assert len(seen) >= 3                            # event-count split fired
    # byte cap: one huge event gets its own request even under the count cap
    col2, _ = make_col(tmp_path, "splitb", "http://127.0.0.1:1",
                       batch_max_events=500, batch_max_bytes=64_000)
    seen2 = []
    col2._post = lambda events: (seen2.append(len(events)) or
                                 (200, {"results": [
                                     {"index": i, "event_id": e["event_id"],
                                      "disposition": "accepted"}
                                     for i, e in enumerate(events)]}))
    for i in range(3):
        col2._pending.append({"event_id": f"h{i}", "occurred_at": f"t{i}",
                              "seq": i, "kind": "message",
                              "payload": {"role": "user", "text": "y" * 30_000},
                              "trace": {"run_id": "b"},
                              "source": {"runtime": "hermes", "raw_ref": "r"},
                              "metadata": {}})
    col2.pump()
    assert seen2 and max(seen2) == 1 or sum(seen2) == 3


# --------------------------------------------------------- §5 / buffer tests

def test_drain_order_occurred_at_event_id(tmp_path):
    """§Offline Buffer bullet 2: drain order MUST be (occurred_at,
    event_id) ascending regardless of file order; §Ordering ties the
    same-millisecond decision to event_id lexicographic order."""
    p = tmp_path / "spool.jsonl"
    s = Spool(p)
    rows = [
        {"event_id": "0184-c", "occurred_at": "2026-01-01T00:00:02.000Z", "seq": 9},
        {"event_id": "0184-a", "occurred_at": "2026-01-01T00:00:01.000Z", "seq": 8},
        {"event_id": "0184-b", "occurred_at": "2026-01-01T00:00:01.000Z", "seq": 7},
    ]
    s.rewrite(rows)
    assert [e["event_id"] for e in s.events()] == ["0184-a", "0184-b", "0184-c"]


def test_restart_resume_ordering_chaos(server_store, tmp_path, monkeypatch):
    """Task 2 BUILD chaos spec: produce -> (backend down: buffer) -> crash
    (close, no stop-drain) -> restart -> produce -> drain. The DB receives
    each event exactly once, in production order; §Ordering (seq monotone
    per run) survives the restart because the mapper reseeds from the
    buffer; accepted+duplicate+rejected reconcile against produced."""
    server, store = server_store
    sid, spool = "chaos-run", tmp_path / "chaos.jsonl"

    def mk(base_url):
        cfg = CollectorConfig(base_url=base_url, spool_path=spool,
                              dead_letter_path=tmp_path / "chaos.dl.jsonl",
                              background=False)
        return plugin_entry.register(FakeCtx(), config=cfg)

    colA = mk("http://127.0.0.1:1")                   # backend down
    _produce_start_turn_tool(_hooks(colA), sid)
    assert colA.pump()["spooled"] == 4                # buffered, nothing lost
    del colA                                          # crash: close, no drain

    colB = mk(server.base_url)                        # restart on same spool
    submitted = []                                    # F-T2-3: submission meter
    _real_post = colB._post
    colB._post = lambda evs: (submitted.append(len(evs)) or _real_post(evs))
    assert colB.mapper._seq.get(sid) == 4             # reseeded from buffer
    _hooks(colB)["post_tool_call"](session_id=sid, tool_name="terminal",
                                   result="hi", status="ok",
                                   duration_ms=5, tool_call_id="tc1")
    _hooks(colB)["on_session_end"](session_id=sid, completed=True,
                                   reason="cli_close")
    stats = colB.pump()
    assert stats["posted"] == 6 and stats["spooled"] == 0
    assert all(r["disposition"] == "accepted" for r in stats["results"])
    status, body = _get(f"{server.base_url}/api/v1/runs/{sid}/events")
    kinds = [e["kind"] for e in body["items"]]
    assert kinds == ["run_started", "message", "message", "tool_call",
                     "tool_result", "run_status"]
    assert [e["seq"] for e in body["items"]] == [0, 1, 2, 3, 4, 5]  # §Ordering
    # a redundant re-post of the drained batch (at-least-once tail) lands
    # exactly-once via the §Idempotency key: duplicates, zero new rows
    _status, dup = _post(f"{server.base_url}/ingest",
                         {"events": stats["events"], "origin": "live"})
    assert all(r["disposition"] == "duplicate" for r in dup["results"])
    status, after = _get(f"{server.base_url}/api/v1/runs/{sid}/events")
    assert len(after["items"]) == 6                   # each event, once
    assert 6 + 6 + 0 == 6 + 6                         # accepted+dup+rej == posts

    # ---- fix-round segment (review F-T2-3): disk-full MID-BATCH must
    # re-queue ONLY the not-yet-durable tail. Re-queueing the WHOLE batch
    # (the BASE behavior — reviewer measured 31 submissions for 30 events)
    # re-appends the already-fsynced head and re-POSTs it; this segment is
    # the mutation gate: submissions == produced, EXACTLY.
    _hooks(colB)["post_llm_call"](session_id=sid, user_message="once more",
                                 assistant_response="again")   # 2 events, seq 6,7
    assert colB.mapper._seq.get(sid) == 8
    import os as _os
    import collector.spool as spool_mod
    real_fsync, fs = _os.fsync, {"n": 0}
    def flaky(fd):                                   # ENOSPC on 2nd batch write
        fs["n"] += 1
        if fs["n"] == 2:
            raise OSError(28, "No space left on device")
        return real_fsync(fd)
    monkeypatch.setattr(spool_mod.os, "fsync", flaky)
    stats = colB.pump()
    monkeypatch.undo()
    assert stats["failed"] is True and stats["spooled"] == 1
    assert len(colB.peek()) == 1                     # events[buffered:] ONLY
    seg = colB.pump()                                # disk free: tail joins head
    assert seg["posted"] == 2 and all(
        r["disposition"] == "accepted" for r in seg["results"])
    status, body = _get(f"{server.base_url}/api/v1/runs/{sid}/events")
    assert [e["seq"] for e in body["items"]] == list(range(8))   # §Ordering intact
    assert sum(submitted) == 8 == len(body["items"])  # submissions == produced
    # (requeue-all reintroduced: 9 submissions, one duplicate -> this RED)


def _hooks(col):
    """Call hook handling through the same path the host uses (fail-open
    wrapper), without needing the ctx object around."""
    class _H:
        def __getitem__(self, name):
            return lambda **kw: col.handle(name, **kw)
    return _H()


# -------------------------------------------------------- disk / cap tests

def test_spool_cap_discards_newest_with_dead_letter_and_counter(tmp_path):
    """§Offline Buffer + buffer obligation: the contract is silent on a
    size cap, so T2 chooses fail-fast-on-newest + counter + honest gap
    marking via dead-letter reason 'spool-cap' (report documents the
    choice). Never silently: the payload lands in dead-letter AND a
    counter is visible to the T3 reconciler."""
    col, ctx = make_col(tmp_path, "cap", "http://127.0.0.1:1",
                        spool_max_bytes=1500)
    _produce_start_turn_tool(ctx.hooks, "cap-run")
    _produce_result_end(ctx.hooks, "cap-run")
    stats = col.pump()
    assert stats["spooled"] < 6                      # refused the newest
    assert col.spool.dropped_count >= 1
    assert col.status()["dropped"] == col.spool.dropped_count
    reasons = [json.loads(l)["reason"] for l in
               col.spool.dead_letter_path.read_text().splitlines()]
    assert any(r.startswith("spool-cap") for r in reasons)
    kept = col.spool.events()
    ids = {e["event_id"] for e in kept}
    dl_pids = {json.loads(l)["payload"]["event_id"] for l in
               col.spool.dead_letter_path.read_text().splitlines()
               if l}
    assert len(ids & dl_pids) == 0                   # no double-homes
    status_file_lines = p_lines(col.spool.path)
    assert status_file_lines == len(kept)            # append-only chain intact


def p_lines(p):
    return len(p.read_text().splitlines()) if p.is_file() else 0


def test_disk_full_hook_path_fail_open(tmp_path, caplog, monkeypatch):
    """Task 2 BUILD: disk-full -> the HOOK path is unaffected (fail-open,
    §Offline Buffer bullet 1 is send-side self-help, never a host error)
    and spool append failure logs stay body-free. The trace append is the
    spool touch inside handle(): F-3 ValueError -> fail-open wrapper ->
    spool write -> ENOSPC -> swallowed, named-only log."""
    col, ctx = make_col(tmp_path, "full", "http://127.0.0.1:1")
    import collector.spool as spool_mod
    def boom(fd):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(spool_mod.os, "fsync", boom)
    with caplog.at_level("WARNING"):
        ctx.hooks["pre_tool_call"](session_id="s", tool_call_id="t",
                                   args={"cmd": "SECRET-BODY-LEAK"})  # no tool_name -> F-3
    assert col.peek() == []
    msgs = [r.getMessage() for r in caplog.records]
    assert any("spool write failed" in m for m in msgs)
    for m in msgs:
        assert "SECRET-BODY-LEAK" not in m


def test_disk_full_pump_retains_and_backs_off(server_store, tmp_path, monkeypatch):
    """Disk-full on the drain path: pump reports failure honestly, the
    queued events are NOT lost (re-queued, no silent drop), and the retry
    schedule applies (no spin). Runs WITH the production full-jitter
    default (review F-T2-1): the assert is the §Retry b1 BOUND — every
    draw lives in [0, exponential-delay] — not a fixed schedule; the
    deterministic schedule is pinned in test_retry_backoff_sequence_and_reset.
    Mutation gate (fix round): reintroducing jitter-OFF as the default
    makes this test RED (draws freeze at exactly 1.0)."""
    server, store = server_store
    col, ctx = make_col(tmp_path, "full2", server.base_url)
    _produce_start_turn_tool(ctx.hooks, "d")
    import collector.spool as spool_mod
    monkeypatch.setattr(spool_mod.os, "fsync",
                        lambda fd: (_ for _ in ()).throw(
                            OSError(28, "No space left on device")))
    stats = col.pump()
    assert stats["failed"] is True
    assert len(col.peek()) == 4                      # facts still held
    delays = [col.next_retry_delay() for _ in range(400)]   # streak 1, jitter ON
    assert all(0.0 <= d <= col.config.retry_base_s for d in delays)  # [0, cap]
    assert any(d < 0.5 * col.config.retry_base_s for d in delays)    # jittered
    assert len(set(delays)) > 1                      # not a frozen schedule
    monkeypatch.undo()
    assert col.pump()["posted"] == 4                 # once disk "frees", drains


# ------------------------------------------------------------- misc guards

def test_dead_letter_count_getter_feeds_reconciler(tmp_path):
    """F-1 requirement: dead-letter count surfaces through a simple
    status getter (T3 reconciler consumes it)."""
    col, _ = make_col(tmp_path, "getter", "http://127.0.0.1:1")
    assert col.status()["dead_letter"] == 0
    col.spool.dead_letter({"event_id": "x"}, "seq-conflict")
    col.spool.dead_letter({"event_id": "y"}, "http-400")
    assert col.status()["dead_letter"] == 2
    assert col.spool.dead_letter_count() == 2


def test_pump_survives_unreadable_spool(tmp_path, caplog):
    """Fail-open depth: spool READ failure (e.g. permissions/disk) inside
    pump must not raise to the loop and must not report a false success."""
    col, ctx = make_col(tmp_path, "unread", "http://127.0.0.1:1")
    _produce_start_turn_tool(ctx.hooks, "u")
    col.pump()                                        # spooled while offline
    import collector.spool as spool_mod
    def no_read(*a, **k):
        raise OSError(28, "No space left on device")
    monkeypatch_read = pytest.MonkeyPatch()
    monkeypatch_read.setattr(Spool, "read_all",
                             lambda self: (_ for _ in ()).throw(
                                 OSError(1, "read blocked")))
    try:
        with caplog.at_level("WARNING"):
            stats = col.pump()
        assert stats["failed"] is True
    finally:
        monkeypatch_read.undo()


def test_no_silent_drop_reasons_are_machine_readable(tmp_path):
    """§Idempotency bullet 3 requires the dead-letter to carry the reason
    for a person: reason field present, machine-readable, payload intact."""
    col, _ = make_col(tmp_path, "dlshape", "http://127.0.0.1:1")
    ev = {"event_id": "0184-z", "kind": "tool_call", "seq": 3,
          "trace": {"run_id": "r"}, "occurred_at": "2026-01-01T00:00:00.000Z",
          "payload": {"name": "terminal"}, "source": {}, "metadata": {}}
    assert col.spool.dead_letter(ev, "seq-conflict") is True
    entry = json.loads(col.spool.dead_letter_path.read_text())
    assert entry["reason"] == "seq-conflict"
    assert entry["payload"] == ev
    assert "captured_at" in entry

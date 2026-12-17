"""Task 6 (live arm): the /ingest optional key + the mapper's declaration
buffer — pinned per the signed Step-1 list.

Ingest door (argus/backend/ingest.py):
- valid declarations stored (event exists in batch) -> artifact_decl row
  via Task 2's add_artifact_decl, run_id FROM the event (never the wire);
- an event_id ALREADY STORED (earlier batch) is accepted — the claim
  still names a real event;
- unknown event_id -> 400 invalid-request for the WHOLE batch, zero
  writes (door strictness law);
- malformed declaration shapes -> 400 whole batch (non-list, non-dict
  item, empty/non-str event_id or path);
- canonical events byte-identical with/without the key (the
  byte-identity pin — the key rides request-side ONLY; no canonical
  payload change, no new event kind).

Mapper (collector/hermes/mapper.py):
- a write_file hook with content-first FULL args yields the declaration
  with the MINTED tool_call event_id (Review Focus 1: the 200-char
  excerpt never carries the path; only FULL args do);
- a terminal hook yields none (in-table documented negative, never extract, never guess);
- drain empties; a DROPPED tool_call (no declared run) buffers NOTHING
  (a declaration must name an event that exists — door strictness).

Collector body (collector/hermes/entry.py): the key rides the POST body
when non-empty and is ABSENT when nothing declares (additive optional
key — absence law on the request side).

The SYNC pin (vendored ARTIFACT_TOOLS == argus.artifacts_grammar.
ARTIFACT_TOOLS — drift guard) lives in test_collector_rebuild.py, the
plugin-test convention's home.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from argus.backend.ingest import ingest_events
from argus.backend.storage import Store
from argus.events import new_event_id
from collector.hermes.config import CollectorConfig
from collector.hermes.entry import Collector
from collector.hermes.mapper import CollectorMapper


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def _tool_call_event(run_id, seq=0, name="write_file"):
    """A valid tool_call wire event: the door's iron laws + the
    raw://live/<uuid7> dataset rule (mirrors test_backend_ingest's
    _pb_event shape)."""
    eid = new_event_id()
    return {"event_id": eid,
            "occurred_at": "2026-12-13T00:00:00+00:00",
            "source": {"runtime": "hermes", "native_id": eid[:8],
                       "native_type": "pre_tool_call",
                       "raw_ref": f"raw://live/{eid}"},
            "trace": {"run_id": run_id}, "seq": seq,
            "kind": "tool_call",
            "payload": {"name": name}}


def _declared(tmp_path, sid="s", pid="prof-1"):
    """A mapper with a run DECLARED on `sid` (via a root import) — events
    on `sid` are recorded instead of dropped. The import hook is a
    terminal call, which declares NOTHING (documented negative)."""
    p = tmp_path / f"{pid}.toml"
    p.write_text(f'[meta]\nid = "{pid}"\nname = "P"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id=sid, model="gpt")
    m.map_hook("pre_tool_call", session_id=sid, tool_name="terminal",
                args=f"argus import-profile {p}")
    assert m.declarations_drain() == []  # the import declared nothing
    return m


# ============================================== door: the valid key path


def test_valid_declaration_event_in_batch_is_stored(store):
    # Step-1 pin: a declaration whose event_id exists IN THE BATCH is
    # stored via Task 2's add_artifact_decl; run_id comes FROM the event.
    ev = _tool_call_event("run-6")
    status, body = ingest_events(store, {
        "events": [ev], "origin": "live",
        "artifact_declarations": [
            {"event_id": ev["event_id"], "path": "docs/plan.md"}]})
    assert status == 200, body
    assert body["results"][0]["disposition"] == "accepted"
    assert store.artifact_decls_for_run("run-6") == [
        {"event_id": ev["event_id"], "run_id": "run-6",
         "path": "docs/plan.md"}]


def test_one_event_may_declare_different_paths(store):
    # Task 2's PRIMARY KEY is (event_id, path): distinct paths are
    # distinct rows; only the pair dedups.
    ev = _tool_call_event("run-6")
    status, body = ingest_events(store, {
        "events": [ev], "origin": "live",
        "artifact_declarations": [
            {"event_id": ev["event_id"], "path": "docs/a.md"},
            {"event_id": ev["event_id"], "path": "docs/b.md"}]})
    assert status == 200, body
    assert sorted(d["path"] for d in
                  store.artifact_decls_for_run("run-6")) == \
        ["docs/a.md", "docs/b.md"]


def test_declaration_for_already_stored_event_is_accepted(store):
    # door strictness: the event_id may ALREADY be STORED (an earlier
    # batch) — the claim still names a real event; run_id resolves from
    # storage, never the wire.
    ev = _tool_call_event("run-6")
    s1, b1 = ingest_events(store, {"events": [ev], "origin": "live"})
    assert s1 == 200, b1
    ev2 = _tool_call_event("run-6", seq=1)
    s2, b2 = ingest_events(store, {
        "events": [ev2], "origin": "live",
        "artifact_declarations": [
            {"event_id": ev["event_id"], "path": "docs/old.md"}]})
    assert s2 == 200, b2
    assert store.artifact_decls_for_run("run-6") == [
        {"event_id": ev["event_id"], "run_id": "run-6",
         "path": "docs/old.md"}]


def test_empty_declaration_list_is_a_noop(store):
    # an EMPTY list declares nothing — 200, zero rows (the key is
    # optional; absence and emptiness are both honest no-ops).
    ev = _tool_call_event("run-6")
    status, body = ingest_events(store, {
        "events": [ev], "origin": "live", "artifact_declarations": []})
    assert status == 200, body
    assert store.artifact_decls_for_run("run-6") == []


# ==================================== door: strictness (400 whole batch)


def test_unknown_event_id_is_400_whole_batch_zero_writes(store):
    # THE door-strictness pin: an event_id that exists NEITHER in the
    # batch NOR in storage refuses the WHOLE batch — 400
    # invalid-request, zero writes (the batch's valid event does NOT
    # land either).
    ev = _tool_call_event("run-6")
    status, body = ingest_events(store, {
        "events": [ev], "origin": "live",
        "artifact_declarations": [
            {"event_id": new_event_id(), "path": "docs/plan.md"}]})
    assert status == 400
    assert body["error"]["code"] == "invalid-request"
    assert store.get_canonical(ev["event_id"]) is None
    assert store.artifact_decls_for_run("run-6") == []


@pytest.mark.parametrize("decls", [
    "not-a-list",                                # non-list key value
    [{"event_id": "x", "path": ""}],             # empty path
    [{"event_id": "", "path": "a.md"}],          # empty event_id
    [{"event_id": "x"}],                         # missing path
    [{"path": "a.md"}],                          # missing event_id
    [{"event_id": 42, "path": "a.md"}],          # non-str event_id
    [{"event_id": "x", "path": None}],           # non-str path
    ["not-a-dict"],                              # non-dict item
])
def test_malformed_declarations_are_400_whole_batch(store, decls):
    ev = _tool_call_event("run-6")
    status, body = ingest_events(store, {
        "events": [ev], "origin": "live",
        "artifact_declarations": decls})
    assert status == 400
    assert body["error"]["code"] == "invalid-request"
    assert store.get_canonical(ev["event_id"]) is None  # zero writes


# ======================================== door: the byte-identity pin


def test_canonical_events_byte_identical_with_and_without_key(tmp_path):
    # THE byte-identity pin: the same canonical events stored WITH and
    # WITHOUT the optional key land BYTE-IDENTICAL — the key rides
    # request-side only; no canonical payload change, no new event kind,
    # the response results are unchanged.
    ev = _tool_call_event("run-6")
    a = Store(tmp_path / "a.db")
    b = Store(tmp_path / "b.db")
    try:
        s1, r1 = ingest_events(a, {"events": [ev], "origin": "live"})
        s2, r2 = ingest_events(b, {"events": [ev], "origin": "live",
                                   "artifact_declarations": [
                                       {"event_id": ev["event_id"],
                                        "path": "docs/plan.md"}]})
        assert (s1, s2) == (200, 200)
        assert r1 == r2  # results identical — no declaration echo
        assert a.get_canonical(ev["event_id"]) == \
            b.get_canonical(ev["event_id"])
        ja = a._read("SELECT event FROM canonical WHERE event_id = ?",
                     (ev["event_id"],))[0][0]
        jb = b._read("SELECT event FROM canonical WHERE event_id = ?",
                     (ev["event_id"],))[0][0]
        assert ja == jb  # the stored JSON bytes are identical
    finally:
        a.close()
        b.close()


# ==================================================== mapper: the buffer


def test_write_file_content_first_full_args_yield_declaration(tmp_path):
    # Review Focus 1 at hook time: the MEASURED real shape is
    # content-first — the 200-char excerpt never carries the path; only
    # FULL args do. The declaration carries the MINTED tool_call
    # event_id and the VERBATIM path.
    m = _declared(tmp_path)
    evs = m.map_hook("pre_tool_call", session_id="s",
                     tool_name="write_file",
                     args={"content": "x" * 400, "path": "docs/plan.md"})
    tc = next(e for e in evs if e["kind"] == "tool_call")
    # the excerpt genuinely cannot carry the path (content-first)
    excerpt = tc["payload"].get("args_excerpt")
    assert excerpt is None or "docs/plan.md" not in excerpt
    assert m.declarations_drain() == [
        {"event_id": tc["event_id"], "path": "docs/plan.md"}]


def test_terminal_hook_declares_nothing(tmp_path):
    # In-table documented negative: hermes writes via shell — files from
    # redirect strings are NEVER guessed (never extract, never guess).
    m = _declared(tmp_path)
    evs = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args={"command": "echo hi > /tmp/f"})
    assert [e["kind"] for e in evs] == ["tool_call"]
    assert m.declarations_drain() == []


def test_drain_empties_the_buffer(tmp_path):
    m = _declared(tmp_path)
    m.map_hook("pre_tool_call", session_id="s", tool_name="write_file",
               args={"path": "a.md", "content": "hi"})
    first = m.declarations_drain()
    assert len(first) == 1
    assert m.declarations_drain() == []  # drain empties


def test_dropped_tool_call_buffers_nothing(tmp_path):
    # A tool_call with NO declared run DROPS (iron law) — there is no
    # event_id to attach, so NOTHING is buffered (a declaration must
    # name an event that exists; the door's strictness law would 400
    # the whole batch otherwise).
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    evs = m.map_hook("pre_tool_call", session_id="s",
                     tool_name="write_file",
                     args={"path": "a.md", "content": "hi"})
    assert evs == []  # dropped — no declared run
    assert m.declarations_drain() == []


# ================================================= collector: the body


class _FakeResp:
    def __init__(self, status, body):
        self.status = status
        self._body = json.dumps(body).encode()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_pump_body_carries_declarations_when_non_empty(tmp_path,
                                                       monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout):
        captured["body"] = json.loads(req.data)
        return _FakeResp(200, {"results": []})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    c = Collector(CollectorConfig(background=False, base_url="http://x"))
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-1"\n')
    c.handle("on_session_start", session_id="s", model="gpt")
    c.handle("pre_tool_call", session_id="s", tool_name="terminal",
             args=f"argus import-profile {p}")  # declares the run; declares
    #                                                        NOTHING itself
    c.handle("pre_tool_call", session_id="s", tool_name="write_file",
             args={"content": "x" * 400, "path": "docs/plan.md"})
    tc = [e for e in c.peek()
          if e["kind"] == "tool_call" and e["payload"]["name"] ==
          "write_file"][0]
    stats = c.pump()
    assert stats["posted"] >= 1 and not stats["failed"]
    body = captured["body"]
    assert body["origin"] == "live"
    # the key rides the body with EXACTLY the write_file declaration
    assert body["artifact_declarations"] == [
        {"event_id": tc["event_id"], "path": "docs/plan.md"}]
    ids = {e["event_id"] for e in body["events"]}
    assert all(d["event_id"] in ids for d in body["artifact_declarations"])


def test_pump_body_omits_key_when_nothing_declares(tmp_path, monkeypatch):
    # absence law on the request side: nothing declared -> the key is
    # ABSENT from the body (the body shape stays {events, origin}).
    captured = {}

    def fake_urlopen(req, timeout):
        captured["body"] = json.loads(req.data)
        return _FakeResp(200, {"results": []})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    c = Collector(CollectorConfig(background=False, base_url="http://x"))
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-1"\n')
    c.handle("on_session_start", session_id="s", model="gpt")
    c.handle("pre_tool_call", session_id="s", tool_name="terminal",
             args=f"argus import-profile {p}")  # terminal: declares nothing
    stats = c.pump()
    assert stats["posted"] == 3
    assert "artifact_declarations" not in captured["body"]


# ============================== HTTP wire face (R10: the event-loss close)


def test_http_post_with_key_is_200_and_stores(tmp_path):
    # R10 pin: POST /ingest WITH artifact_declarations must answer 200
    # (NOT 400 "unknown top-level key" — the app.py route gate now
    # declares the key), the event lands, and the declarations are
    # stored via Task 2's add_artifact_decl. This closes the
    # collector-400-drops-chunk event-loss concern AT the wire level.
    from fastapi.testclient import TestClient

    from argus.backend.app import create_app
    from argus.backend.sse import EventBus

    s = Store(tmp_path / "argus.db")
    try:
        ev = _tool_call_event("run-6")
        with TestClient(create_app(s, EventBus())) as client:
            resp = client.post("/ingest", json={
                "events": [ev], "origin": "live",
                "artifact_declarations": [
                    {"event_id": ev["event_id"], "path": "docs/plan.md"}]})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["results"][0]["disposition"] == "accepted"
        assert s.get_canonical(ev["event_id"]) is not None
        assert s.artifact_decls_for_run("run-6") == [
            {"event_id": ev["event_id"], "run_id": "run-6",
             "path": "docs/plan.md"}]
    finally:
        s.close()


def test_http_post_byte_identical_with_and_without_key(tmp_path):
    # The byte-identity pin AT the wire level: the same event posted
    # WITH and WITHOUT the key (two stores) answers 200 on both, the
    # results are identical, and the stored canonical rows are
    # byte-identical — the key rides request-side only.
    from fastapi.testclient import TestClient

    from argus.backend.app import create_app
    from argus.backend.sse import EventBus

    a = Store(tmp_path / "a.db")
    b = Store(tmp_path / "b.db")
    try:
        ev = _tool_call_event("run-6")
        with TestClient(create_app(a, EventBus())) as client:
            r1 = client.post("/ingest", json={
                "events": [ev], "origin": "live",
                "artifact_declarations": [
                    {"event_id": ev["event_id"], "path": "docs/plan.md"}]})
        with TestClient(create_app(b, EventBus())) as client:
            r2 = client.post("/ingest", json={"events": [ev],
                                              "origin": "live"})
        assert r1.status_code == 200 and r2.status_code == 200
        assert r1.json() == r2.json()  # results identical
        ja = a._read("SELECT event FROM canonical WHERE event_id = ?",
                     (ev["event_id"],))[0][0]
        jb = b._read("SELECT event FROM canonical WHERE event_id = ?",
                     (ev["event_id"],))[0][0]
        assert ja == jb  # the stored canonical JSON bytes are identical
        # the key path stored the declaration; the plain path none
        assert len(a.artifact_decls_for_run("run-6")) == 1
        assert b.artifact_decls_for_run("run-6") == []
    finally:
        a.close()
        b.close()


def test_http_post_truly_unknown_key_still_400(tmp_path):
    # The gate keeps its strictness (R10): a key OUTSIDE the declared
    # set {events, origin, artifact_declarations} is still refused 400
    # (offending names logged server-side only — the S1 note).
    from fastapi.testclient import TestClient

    from argus.backend.app import create_app
    from argus.backend.sse import EventBus

    s = Store(tmp_path / "argus.db")
    try:
        ev = _tool_call_event("run-6")
        with TestClient(create_app(s, EventBus())) as client:
            resp = client.post("/ingest", json={
                "events": [ev], "origin": "live", "bogus_key": 1})
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "invalid-request"
        assert s.get_canonical(ev["event_id"]) is None  # zero writes
    finally:
        s.close()

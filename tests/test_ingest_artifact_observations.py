"""v0.0.19 Task 3 (wire door): the /ingest additive optional key
``artifact_observations`` — pinned AT the HTTP wire level (TestClient
round-trips; function-level alone is NOT the brief's bar).

The three enforcement points, ONE commit:
- openapi IngestRequest += ``artifact_observations`` (the contract
  sha256 re-pins live in tests/test_contracts.py + the v006 red-line
  sentinel, re-pinned in the same commit per the re-pin law);
- app.py route allow-list += "artifact_observations" (the gate keeps
  its strictness for truly unknown keys);
- ingest.py FAIL-CLOSED item validation + routing to Task 4's
  Store.add_artifact_obs / Store.add_artifact_content.

Pins (the brief's TDD list):
- test_ingest_observations_stored_canonical_untouched: POST events +
  observations -> 200; obs rows in the NEW tables (flags read back as
  0/1 ints — the honest stored form, stored AS-IS, no coercion,
  reviewer M3); artifact_decl rows UNCHANGED; canonical rows
  byte-identical to a store that never saw the key (re-read via the
  store).
- test_ingest_observation_bad_item_422: a bad item (missing event_id)
  -> refusal + ErrorEnvelope, nothing stored. STATUS NOTE: the
  brief/plan name 422, but the repo's standing wire law has NO 422
  face — app.py re-maps FastAPI's default 422 to 400 invalid-request
  ("contract has no 422: 400", app.py module docstring), the openapi
  /ingest declares only 200/400/413/500, and the brief's own binding
  clause is "same discipline as decls" (the declarations door answers
  400 invalid-request — whole batch, zero writes). Implemented +
  asserted at 400; the deviation is documented in the task report.
- test_ingest_declarations_only_still_works: the regression — the old
  body shape (events + origin + artifact_declarations, no obs key) ->
  200, decls land, the obs tables stay empty.

Plus: the fail-closed matrix (bad shapes), the door-strictness pin
(unknown event_id -> whole batch refused), the empty-list no-op, and
the already-stored-event path (run_id FROM storage, never the wire).
"""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from argus.backend.app import create_app
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.events import new_event_id


def _tool_call_event(run_id, seq=0):
    """A valid tool_call wire event (mirrors test_ingest_artifact_decls'
    helper — the door's iron laws + the raw://live/<uuid7> dataset rule)."""
    eid = new_event_id()
    return {"event_id": eid,
            "occurred_at": "2026-12-13T00:00:00+00:00",
            "source": {"runtime": "hermes", "native_id": eid[:8],
                       "native_type": "pre_tool_call",
                       "raw_ref": f"raw://live/{eid}"},
            "trace": {"run_id": run_id}, "seq": seq,
            "kind": "tool_call",
            "payload": {"name": "write_file"}}


def _obs(eid, path, pre_existed=False, exists=True, is_text=True,
         truncated=False, original=None, final=None):
    """A valid observation item; ``original``/``final`` ride ONLY when
    passed (the absence law — never a placeholder, never a None)."""
    o = {"event_id": eid, "path": path, "pre_existed": pre_existed,
         "exists": exists, "is_text": is_text, "truncated": truncated}
    if original is not None:
        o["original"] = original
    if final is not None:
        o["final"] = final
    return o


@pytest.fixture
def client_and_store(tmp_path):
    """(TestClient, Store) pair over ONE db — the round-trip face and
    the row assertions see the same store."""
    s = Store(tmp_path / "argus.db")
    try:
        with TestClient(create_app(s, EventBus())) as client:
            yield client, s
    finally:
        s.close()


# ============================================== the happy path (wire)


def test_ingest_observations_stored_canonical_untouched(tmp_path):
    # THE happy-path pin at the wire level: POST events + observations
    # -> 200; the obs rows land in the NEW tables (artifact_obs via
    # Task 4's add_artifact_obs; the content sides via
    # add_artifact_content); the artifact_decl rows are UNCHANGED
    # (none — the decls handling is untouched); and the canonical rows
    # are BYTE-IDENTICAL to a store that never saw the key (re-read
    # via the store).
    a = Store(tmp_path / "a.db")
    b = Store(tmp_path / "b.db")
    try:
        ev = _tool_call_event("run-19")
        ride = [
            _obs(ev["event_id"], "docs/plan.md",
                 original="before", final="after"),
            _obs(ev["event_id"], "src/app.py", pre_existed=True),
        ]
        with TestClient(create_app(a, EventBus())) as client:
            r1 = client.post("/ingest", json={
                "events": [ev], "origin": "live",
                "artifact_observations": ride})
        with TestClient(create_app(b, EventBus())) as client:
            r2 = client.post("/ingest", json={"events": [ev],
                                              "origin": "live"})
        assert r1.status_code == 200, r1.text
        assert r2.status_code == 200, r2.text
        assert r1.json() == r2.json()  # results identical — no obs echo
        # obs rows in the new tables — the four flags read back as
        # 0/1 ints: the honest stored form (stored AS-IS, no coercion,
        # reviewer M3). Sorted by path: the SELECT carries no ORDER BY.
        rows = sorted(a.artifact_obs_for_run("run-19"),
                      key=lambda r: r["path"])
        assert rows == [
            {"event_id": ev["event_id"], "run_id": "run-19",
             "path": "docs/plan.md", "pre_existed": 0, "exists": 1,
             "is_text": 1, "truncated": 0},
            {"event_id": ev["event_id"], "run_id": "run-19",
             "path": "src/app.py", "pre_existed": 1, "exists": 1,
             "is_text": 1, "truncated": 0}]
        # the content sides of the FIRST item; the second item captured
        # NO content — honest absence, never a fabricated row
        assert a.artifact_content_for(ev["event_id"], "docs/plan.md") == {
            "original": "before", "final": "after"}
        assert a.artifact_content_for(ev["event_id"], "src/app.py") == {}
        # b (never saw the key): the obs tables stay empty
        assert b.artifact_obs_for_run("run-19") == []
        # decl rows UNCHANGED on BOTH — none sent, the decls handling
        # is untouched by this key
        assert a.artifact_decls_for_run("run-19") == []
        assert b.artifact_decls_for_run("run-19") == []
        # canonical rows byte-identical (re-read via the store)
        assert a.get_canonical(ev["event_id"]) is not None
        ja = a._read("SELECT event FROM canonical WHERE event_id = ?",
                     (ev["event_id"],))[0][0]
        jb = b._read("SELECT event FROM canonical WHERE event_id = ?",
                     (ev["event_id"],))[0][0]
        assert ja == jb  # the stored canonical JSON bytes are identical
    finally:
        a.close()
        b.close()


# ============================ fail-closed: a bad item (the 422/400 pin)


def test_ingest_observation_bad_item_422(client_and_store):
    # The fail-closed pin at the wire level: an observation item
    # MISSING event_id refuses the WHOLE batch with the ErrorEnvelope —
    # nothing stored (zero writes; the batch's valid event does NOT
    # land either — the decls discipline).
    # STATUS NOTE: the brief/plan name 422; the repo's standing wire
    # law has NO 422 face (app.py: "contract has no 422: 400" —
    # FastAPI's default 422 is re-mapped to 400 invalid-request; the
    # openapi /ingest declares only 200/400/413/500), and the brief's
    # own binding clause is "same discipline as decls" — the
    # declarations door answers 400 invalid-request. Asserted at 400;
    # the deviation is documented in the task report.
    client, store = client_and_store
    ev = _tool_call_event("run-19")
    bad = {"path": "docs/plan.md", "pre_existed": False,
           "exists": True, "is_text": True, "truncated": False}
    resp = client.post("/ingest", json={
        "events": [ev], "origin": "live",
        "artifact_observations": [bad]})
    assert resp.status_code == 400, resp.text
    body = resp.json()
    assert body["error"]["code"] == "invalid-request"
    # nothing stored — zero writes on the refusal
    assert store.get_canonical(ev["event_id"]) is None
    assert store.artifact_obs_for_run("run-19") == []
    assert store.artifact_content_for(ev["event_id"], "docs/plan.md") == {}


@pytest.mark.parametrize("obs", [
    "not-a-list",                                   # non-list key value
    ["not-a-dict"],                                 # non-dict item
    [{"path": "a.md", "pre_existed": False, "exists": True,
      "is_text": True, "truncated": False}],        # missing event_id
    [{"event_id": "", "path": "a.md", "pre_existed": False,
      "exists": True, "is_text": True,
      "truncated": False}],                         # empty event_id
    [{"event_id": 42, "path": "a.md", "pre_existed": False,
      "exists": True, "is_text": True,
      "truncated": False}],                         # non-str event_id
    [{"event_id": "x", "exists": True, "is_text": True,
      "truncated": False}],                         # missing path
    [{"event_id": "x", "path": "", "pre_existed": False,
      "exists": True, "is_text": True,
      "truncated": False}],                         # empty path
    [{"event_id": "x", "path": "a.md", "exists": True,
      "is_text": True, "truncated": False}],        # missing pre_existed
    [{"event_id": "x", "path": "a.md", "pre_existed": "yes",
      "exists": True, "is_text": True,
      "truncated": False}],                         # non-bool flag
    [{"event_id": "x", "path": "a.md", "pre_existed": 1,
      "exists": True, "is_text": True,
      "truncated": False}],                         # int flag (not bool)
    [{"event_id": "x", "path": "a.md", "pre_existed": False,
      "exists": True, "is_text": True, "truncated": False,
      "original": 5}],                              # non-str original
])
def test_malformed_observations_are_400_whole_batch(client_and_store,
                                                    obs):
    # The fail-closed matrix: every bad shape refuses the WHOLE batch
    # (400 invalid-request, zero writes) — the same discipline as the
    # malformed-declarations matrix in test_ingest_artifact_decls.
    client, store = client_and_store
    ev = _tool_call_event("run-19")
    resp = client.post("/ingest", json={
        "events": [ev], "origin": "live",
        "artifact_observations": obs})
    assert resp.status_code == 400, resp.text
    assert resp.json()["error"]["code"] == "invalid-request"
    assert store.get_canonical(ev["event_id"]) is None  # zero writes
    assert store.artifact_obs_for_run("run-19") == []


def test_observation_unknown_event_id_400_whole_batch(client_and_store):
    # DOOR STRICTNESS (same law as the declarations): an event_id that
    # exists NEITHER in the batch NOR in storage refuses the WHOLE
    # batch — 400 invalid-request, zero writes (the batch's valid
    # event does NOT land either).
    client, store = client_and_store
    ev = _tool_call_event("run-19")
    resp = client.post("/ingest", json={
        "events": [ev], "origin": "live",
        "artifact_observations": [
            _obs(new_event_id(), "docs/plan.md")]})
    assert resp.status_code == 400, resp.text
    assert resp.json()["error"]["code"] == "invalid-request"
    assert store.get_canonical(ev["event_id"]) is None
    assert store.artifact_obs_for_run("run-19") == []


def test_empty_observations_list_is_a_noop(client_and_store):
    # an EMPTY list observes nothing — 200, zero rows (the key is
    # optional; absence and emptiness are both honest no-ops, the
    # declarations law).
    client, store = client_and_store
    ev = _tool_call_event("run-19")
    resp = client.post("/ingest", json={
        "events": [ev], "origin": "live", "artifact_observations": []})
    assert resp.status_code == 200, resp.text
    assert store.get_canonical(ev["event_id"]) is not None
    assert store.artifact_obs_for_run("run-19") == []


def test_observation_for_already_stored_event_resolves_run_id(
        client_and_store):
    # Door strictness, the stored side: an event_id ALREADY STORED (an
    # earlier batch) is accepted — the observation still names a real
    # event; run_id resolves FROM STORAGE, never the wire (the decls
    # law, same discipline).
    client, store = client_and_store
    ev1 = _tool_call_event("run-19", seq=0)
    r1 = client.post("/ingest", json={"events": [ev1],
                                      "origin": "live"})
    assert r1.status_code == 200, r1.text
    ev2 = _tool_call_event("run-19", seq=1)
    r2 = client.post("/ingest", json={
        "events": [ev2], "origin": "live",
        "artifact_observations": [
            _obs(ev1["event_id"], "docs/old.md", original="was")]})
    assert r2.status_code == 200, r2.text
    rows = store.artifact_obs_for_run("run-19")
    assert rows == [{"event_id": ev1["event_id"], "run_id": "run-19",
                     "path": "docs/old.md", "pre_existed": 0,
                     "exists": 1, "is_text": 1, "truncated": 0}]
    assert store.artifact_content_for(ev1["event_id"],
                                      "docs/old.md") == {"original": "was"}


# ================================== the regression: decls-only body


def test_ingest_declarations_only_still_works(client_and_store):
    # THE regression pin: the OLD body shape (events + origin +
    # artifact_declarations, NO obs key) still answers 200 and the
    # declarations still land — the existing decls handling is
    # UNCHANGED by this task.
    client, store = client_and_store
    ev = _tool_call_event("run-6")
    resp = client.post("/ingest", json={
        "events": [ev], "origin": "live",
        "artifact_declarations": [
            {"event_id": ev["event_id"], "path": "docs/plan.md"}]})
    assert resp.status_code == 200, resp.text
    assert resp.json()["results"][0]["disposition"] == "accepted"
    assert store.artifact_decls_for_run("run-6") == [
        {"event_id": ev["event_id"], "run_id": "run-6",
         "path": "docs/plan.md"}]
    # the obs tables stay empty (the key never rode)
    assert store.artifact_obs_for_run("run-6") == []

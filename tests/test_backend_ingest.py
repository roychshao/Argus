"""Task 3 (run-carries-a-profile): the ingest door records the binding
when a ``profile_bound`` event lands — and ONLY when it lands.

The door (``ingest_events``) is the one write path (R-G). Task 2 made the
binding storage caller-side-honored: the invariant "a binding exists only
for runs that have canonical events" is enforced HERE, by recording the
binding inside the ``if disposition == "accepted":`` branch — so a
rejected or duplicate event NEVER writes a binding row:

- an ACCEPTED ``profile_bound`` records ``payload.profile_id`` for
  ``trace.run_id`` via ``Store.record_profile_binding``;
- FIRST-WINS through the door: a second, DIFFERENT ``profile_bound`` for
  the same run is accepted as an event but the binding keeps the first
  (Task 2's INSERT OR IGNORE is the mechanism);
- a REJECTED ``profile_bound`` (seq-conflict: the run/seq slot is taken by
  different content) writes NO binding — the run may have canonical
  events but stays unbound;
- a DUPLICATE re-put of the same ``profile_bound`` leaves the binding
  unchanged (idempotent replay, nothing re-recorded).

Iron law: absence means the source never said — an unbound run reads
``profile_bound_for(...) is None``, never a fabricated value.
"""
import pytest

from argus.backend.ingest import ingest_events
from argus.backend.storage import Store
from argus.events import new_event_id


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def _pb_event(run_id, profile_id, seq=0):
    """A valid profile_bound wire event: raw://live/<uuid7> raw_ref,
    trace.run_id, payload.profile_id (Task 1's contract)."""
    eid = new_event_id()
    return {"event_id": eid,
            "occurred_at": "2026-12-13T00:00:00+00:00",
            "source": {"runtime": "hermes", "native_id": eid[:8],
                       "native_type": "session",
                       "raw_ref": f"raw://live/{eid}"},
            "trace": {"run_id": run_id}, "seq": seq,
            "kind": "profile_bound",
            "payload": {"profile_id": profile_id}}


def _ingest(store, events, origin="live"):
    status, body = ingest_events(store, {"events": events, "origin": origin})
    assert status == 200, body
    return body


def test_accepted_profile_bound_records_binding_first_wins(store):
    # (a) the brief's Step 1: an accepted profile_bound event through the
    # door records the binding — profile_bound_for(run_id) == profile_id.
    body = _ingest(store, [_pb_event("run-x", "profile-one")])
    assert body["results"][0]["disposition"] == "accepted"
    assert store.profile_bound_for("run-x") == "profile-one"

    # (b) FIRST-WINS through the door: a second, DIFFERENT profile_bound
    # for the same run (fresh event, new seq) is accepted as an event but
    # the binding keeps the FIRST (Task 2's INSERT OR IGNORE).
    body = _ingest(store, [_pb_event("run-x", "profile-two", seq=1)])
    assert body["results"][0]["disposition"] == "accepted"
    assert store.profile_bound_for("run-x") == "profile-one"


def test_worker_profile_bound_binds_worker_not_run(store):
    # Task 4: a profile_bound WITH trace.worker_id binds that WORKER to the
    # inner profile (record_worker_binding) — and writes NO run binding.
    ev = _pb_event("run-w", "inner-prof")
    ev["trace"]["worker_id"] = "w1"
    body = _ingest(store, [ev])
    assert body["results"][0]["disposition"] == "accepted"
    assert store.inner_profile_for("w1") == "inner-prof"
    assert store.profile_bound_for("run-w") is None  # no run binding


def test_profile_bound_missing_profile_id_records_no_binding(store):
    # C1 fix (controller ruling, round 1): a contract-violating
    # profile_bound whose payload is MISSING profile_id (openapi
    # ProfileBoundPayload: required) still commits as an ACCEPTED event —
    # the door's pre-existing all-kinds leniency, not Task 3's to change —
    # but the binding write must NOT KeyError: a presence guard records NO
    # binding. Iron law: absence means the source never said → no binding,
    # never fabricate; no 500, no partial-write error response.
    ev = _pb_event("run-m", "would-be-profile")
    ev["payload"] = {}  # drop the required fact — the source never said
    body = _ingest(store, [ev])
    assert body["results"][0]["disposition"] == "accepted"
    assert store.profile_bound_for("run-m") is None


def test_rejected_profile_bound_writes_no_binding(store):
    # CARRIED invariant (Task 2 review): the binding write lives in the
    # `disposition == "accepted"` branch — a REJECTED profile_bound (its
    # (run_id, seq) slot taken by different content -> seq-conflict)
    # writes NO binding row, even though the run has canonical events.
    blocker = _pb_event("run-r", "profile-blocker")
    blocker["kind"] = "message"
    blocker["payload"] = {"role": "user", "text": "occupies the slot"}
    body = _ingest(store, [blocker])
    assert body["results"][0]["disposition"] == "accepted"

    clash = _pb_event("run-r", "profile-late", seq=0)  # same slot, new id
    body = _ingest(store, [clash])
    assert body["results"][0]["disposition"] == "rejected"
    assert body["results"][0]["reason"] == "seq-conflict"
    # iron law: the run never bound — absence, never a fabricated value
    assert store.profile_bound_for("run-r") is None


def test_duplicate_profile_bound_leaves_binding_unchanged(store):
    # A DUPLICATE re-put of the same profile_bound event answers
    # duplicate and leaves the recorded binding untouched (idempotent
    # replay through the one door).
    ev = _pb_event("run-d", "profile-first")
    body = _ingest(store, [ev])
    assert body["results"][0]["disposition"] == "accepted"
    assert store.profile_bound_for("run-d") == "profile-first"

    body = _ingest(store, [ev])  # byte-identical re-put
    assert body["results"][0]["disposition"] == "duplicate"
    assert store.profile_bound_for("run-d") == "profile-first"

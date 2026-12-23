"""v0.0.19 Task 9 (e2e): the door-to-face proof — the blade's capstone.

Seed a FRESH store through the /ingest door (TestClient HTTP — a door,
never hand-written SQL) with a MAIN agent + TWO workers, observations
covering added / modified / deleted / binary plus a NET-ABSENT
retraction, and one declaration. Then assert the derived faces over
HTTP AND the storage rows over sqlite against HAND-WRITTEN gold.

GOLD LAW (binding, standing): every expected count / change-type /
path / content value in the assertions below is written BY HAND from
the fixtures — NEVER produced by running the derivation code. The
derivation (argus.backend.artifacts.derive_artifacts) is the thing
UNDER TEST here; it is never the source of the expected values. A
gold that echoes a rule output would prove nothing.

The faces under test (one law, one face):
- run-level  GET /api/v1/runs/{run_id}/artifacts           -> main agent
- worker     GET /api/v1/runs/{run_id}/workers/{wid}/artifacts -> that worker
- entry count GET /api/v1/runs/{run_id} -> detail["artifact_count"]
  (PRESENT IFF > 0 — the run-level "Artifacts" affordance gate).

The evidence law: a MAIN agent's canonical events carry NO
trace.worker_id; a worker's carry trace.worker_id == worker_id. The two
faces are disjoint by construction — a worker's files never surface on
the run face and vice versa.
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

RUN = "run-e2e-19"


def _event(seq, worker_id=None):
    """A valid tool_call wire event. worker_id None == the MAIN agent
    (the trace carries NO worker_id — the evidence law); a non-empty
    worker_id == a worker event (trace.worker_id == worker_id)."""
    eid = new_event_id()
    trace = {"run_id": RUN}
    if worker_id is not None:
        trace["worker_id"] = worker_id
    return {
        "event_id": eid,
        "occurred_at": "2026-12-23T00:00:00+00:00",
        "source": {"runtime": "hermes", "native_id": eid[:8],
                   "native_type": "pre_tool_call",
                   "raw_ref": f"raw://live/{eid}"},
        "trace": trace,
        "seq": seq,
        "kind": "tool_call",
        "payload": {"name": "write_file"},
    }


def _obs(eid, path, pre_existed=False, exists=True, is_text=True,
         truncated=False, original=None, final=None):
    """A valid observation item. original/final ride ONLY when passed
    (the absence law — never a placeholder, never a None)."""
    o = {"event_id": eid, "path": path, "pre_existed": pre_existed,
         "exists": exists, "is_text": is_text, "truncated": truncated}
    if original is not None:
        o["original"] = original
    if final is not None:
        o["final"] = final
    return o


# --- the hand-written fixtures (GOLD: written by hand, never derived) ---
# main agent (NO worker_id)
M_ADDED = _event(1)                       # main/new.txt   -> added
M_MODIFIED = _event(2)                    # main/edit.txt  -> modified
# worker w1
W1_ADDED = _event(3, worker_id="w1")      # w1/created.txt -> added
W1_DELETED = _event(4, worker_id="w1")    # w1/gone.txt    -> deleted
# worker w2
W2_BINARY = _event(5, worker_id="w2")     # w2/blob.bin    -> added, binary (no content)
W2_RETRACT = _event(6, worker_id="w2")    # w2/vanish.txt  -> NET-ABSENT (hidden)

EVENTS = [M_ADDED, M_MODIFIED, W1_ADDED, W1_DELETED, W2_BINARY, W2_RETRACT]

OBSERVATIONS = [
    _obs(M_ADDED["event_id"], "main/new.txt", final="hello\n"),
    _obs(M_MODIFIED["event_id"], "main/edit.txt", pre_existed=True,
         original="old\n", final="new\n"),
    _obs(W1_ADDED["event_id"], "w1/created.txt", final="w1\n"),
    _obs(W1_DELETED["event_id"], "w1/gone.txt", pre_existed=True,
         exists=False, original="bye\n"),
    _obs(W2_BINARY["event_id"], "w2/blob.bin", is_text=False),
    _obs(W2_RETRACT["event_id"], "w2/vanish.txt", pre_existed=False,
         exists=False),
]

DECLARATIONS = [{"event_id": M_ADDED["event_id"], "path": "main/new.txt"}]

# hand-written ground truth (the expected faces, counted by hand):
RUN_FACE_PATHS = {"main/new.txt", "main/edit.txt"}          # main agent ONLY
W1_FACE_PATHS = {"w1/created.txt", "w1/gone.txt"}
W2_FACE_PATHS = {"w2/blob.bin"}                              # retraction hidden
RUN_ARTIFACT_COUNT = 2                                       # main agent's files


@pytest.fixture
def seeded(tmp_path):
    """A FRESH store seeded via /ingest (a door, never hand-written
    SQL). Yields (client, store)."""
    store = Store(tmp_path / "argus.db")
    try:
        with TestClient(create_app(store, EventBus())) as client:
            r = client.post("/ingest", json={
                "events": EVENTS, "origin": "live",
                "artifact_observations": OBSERVATIONS,
                "artifact_declarations": DECLARATIONS})
            assert r.status_code == 200, r.text
            yield client, store
    finally:
        store.close()


# ============================================== the run-level face (main ONLY)


def test_run_level_face_is_the_main_agents_files_only(seeded):
    # The run-level boundary: the run face is the MAIN agent's files
    # (canonical events WITHOUT trace.worker_id) — NEVER a worker's.
    client, _ = seeded
    face = client.get(f"/api/v1/runs/{RUN}/artifacts").json()
    paths = {f["path"] for f in face["files"]}
    assert paths == RUN_FACE_PATHS
    # the workers' files never leak onto the run face
    assert not paths & {"w1/created.txt", "w1/gone.txt", "w2/blob.bin",
                        "w2/vanish.txt"}


def test_run_level_face_change_types_match_hand_count(seeded):
    # main/new.txt: !pre_existed && exists -> added
    # main/edit.txt: pre_existed && exists -> modified
    client, _ = seeded
    face = client.get(f"/api/v1/runs/{RUN}/artifacts").json()
    by_path = {f["path"]: f["change_type"] for f in face["files"]}
    assert by_path == {"main/new.txt": "added",
                       "main/edit.txt": "modified"}


# ============================================== the worker faces


def test_worker_face_w1_added_and_deleted(seeded):
    # w1/created.txt: added ; w1/gone.txt: deleted (pre_existed && !exists)
    client, _ = seeded
    face = client.get(f"/api/v1/runs/{RUN}/workers/w1/artifacts").json()
    by_path = {f["path"]: f["change_type"] for f in face["files"]}
    assert by_path == {"w1/created.txt": "added",
                       "w1/gone.txt": "deleted"}


def test_worker_face_w2_binary_has_no_content_and_retraction_is_hidden(seeded):
    # w2/blob.bin: added but is_text=False -> NO content/diff (the
    # absence law — a binary capture carries no content; the content
    # key is ABSENT, never a None placeholder).
    # w2/vanish.txt: !pre_existed && !exists -> NET-ABSENT -> hidden
    # (R8: written-then-deleted never appears; the raw events stay raw).
    client, _ = seeded
    face = client.get(f"/api/v1/runs/{RUN}/workers/w2/artifacts").json()
    paths = {f["path"] for f in face["files"]}
    assert paths == W2_FACE_PATHS          # the retraction is hidden
    blob = next(f for f in face["files"] if f["path"] == "w2/blob.bin")
    assert blob["change_type"] == "added"
    assert "content" not in blob           # binary -> content key ABSENT (the absence law)
    assert "diff" not in blob              # binary -> no diff either (the absence law gates both)


# ============================================== content / diff (the added case)


def test_added_file_carries_its_content(seeded):
    # main/new.txt (added, is_text): content = the final side ("hello\n").
    client, _ = seeded
    face = client.get(f"/api/v1/runs/{RUN}/artifacts").json()
    new = next(f for f in face["files"] if f["path"] == "main/new.txt")
    assert new["content"] == "hello\n"


# ============================================== the entry count (run detail)


def test_run_detail_entry_count_is_present_and_hand_count(seeded):
    # The run-level entry count: GET /api/v1/runs/{run_id} ->
    # detail["artifact_count"] == the main agent's file count (2),
    # PRESENT IFF > 0 (the absence law — never 0, never null).
    client, _ = seeded
    detail = client.get(f"/api/v1/runs/{RUN}").json()
    assert detail["artifact_count"] == RUN_ARTIFACT_COUNT


# ============================================== the DB cross-check (ground truth)


def test_storage_rows_cross_check_the_http_face(seeded):
    # The sqlite ground truth: the six hand-written observations landed
    # as rows (the door stored them); the paths agree with the fixtures.
    _, store = seeded
    rows = store.artifact_obs_for_run(RUN)
    assert len(rows) == 6
    assert {r["path"] for r in rows} == {
        "main/new.txt", "main/edit.txt", "w1/created.txt",
        "w1/gone.txt", "w2/blob.bin", "w2/vanish.txt"}
    # the retraction row stored its net-absent flags honestly (0/1 ints)
    retract = next(r for r in rows if r["path"] == "w2/vanish.txt")
    assert retract["pre_existed"] == 0 and retract["exists"] == 0
    # the binary row stored is_text=0
    blob = next(r for r in rows if r["path"] == "w2/blob.bin")
    assert blob["is_text"] == 0

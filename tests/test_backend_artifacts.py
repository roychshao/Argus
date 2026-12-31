"""v0.0.19 Task 5 — the derivation faces: query-time net-state
derivation (worker + run-level) + the entry additive counts.

The faces are DERIVED AT QUERY TIME over Task 4's side tables
(artifact_obs + artifact_content) — nothing interpretive is stored,
no diff is stored, the raw planes stay raw (the derivation law).

Pins (the brief's TDD list):
- the full change-type matrix (design §9): added (empty -> content),
  modified (first-seen original -> last final, CUMULATIVE), deleted
  (content -> empty, content = the PRE-DELETION version), and
  net-absent-HIDDEN (the retraction row {pre_existed: false, exists:
  false} — written-then-deleted never appears; R8 last-obs-wins).
- main-vs-worker attribution (the EVIDENCE LAW): an observation whose
  canonical event carries NO trace.worker_id lands on the RUN face
  ONLY; a worker face filters to events WITH trace.worker_id == the
  worker. Attribution is NEVER inferred from goal prose / spawn order
  / temporal proximity / a shared run id.
- cumulative-diff correctness: a hand-written fixture (a 3-line file
  with a 1-line change) pins the EXACT hunk rows — old_start/
  old_lines/new_start/new_lines + every row's kind/old_ln/new_ln/text.
- content presence/absence rules: content present iff is_text AND NOT
  truncated (final for added/modified; pre-deletion for deleted);
  binary/truncated carry NO content and NO diff (honest absence).
- M3: the stored 0/1 int flags are COERCED to real bools at the
  derivation layer (is True / is False identity — never 1/0).
- M1: artifact_obs_for_run has NO ORDER BY — the files ride ordered by
  first-observation seq, sorted EXPLICITLY (an adversarial seed order
  proves the sort, not the row order).
- entry counts (the absence law): RunDetail.artifact_count + the
  phase_workers rows' artifact_count are OPTIONAL, present IFF > 0 —
  never 0, never null.
- the 404s: unknown run on BOTH routes -> 404 run-not-found (the
  standing run-route discipline); a known run with no observations for
  the worker answers an honest empty files list (never a dead entry).

Fixtures are hand-written (the gold is never a rule output). Zero CJK
in any tracked file (the repo law).
"""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from argus.backend.app import create_app
from argus.backend.artifacts import derive_artifacts
from argus.backend.ingest import ingest_events
from argus.backend.query import run_detail
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.events import new_event_id


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    """declared TOML lookups never escape into the repo working dir."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def client_and_store(tmp_path):
    """(TestClient, Store) over ONE db — the wire face and the row
    assertions see the same store."""
    s = Store(tmp_path / "http.db")
    try:
        with TestClient(create_app(s, EventBus())) as client:
            yield client, s
    finally:
        s.close()


# ------------------------------------------------------------------ helpers

def _ev(run, seq, worker_id=None, kind="tool_call", payload=None):
    """A valid canonical event (hand-written fixture). ``worker_id``
    None == the root/main stream — the evidence law's main-agent
    carrier (a fact the source stated, never an inference)."""
    eid = new_event_id()
    trace = {"run_id": run}
    if worker_id is not None:
        trace["worker_id"] = worker_id
    if payload is None:
        payload = {"name": "write_file", "args_excerpt": "notes.md"}
    return {
        "event_id": eid,
        "occurred_at": "2026-12-13T00:00:00+00:00",
        "source": {"runtime": "art-test", "native_id": eid[:8],
                   "native_type": kind, "raw_ref": f"raw://live/{eid}"},
        "trace": trace, "seq": seq, "kind": kind, "payload": payload,
    }


def _seed(store, run_id, ev, path, pre, exists, *, is_text=1,
          truncated=0, original=None, final=None):
    """Seed ONE observation the honest stored way: the canonical event
    + the obs row (flags as 0/1 ints — the stored form, reviewer M3)
    + the captured content sides (a side rides ONLY when captured —
    the absence law). The derivation reads it back through the store;
    no ORDER BY is relied on (M1)."""
    store.put_canonical(ev)
    store.add_artifact_obs({"event_id": ev["event_id"], "run_id": run_id,
                            "path": path, "pre_existed": pre,
                            "exists": exists, "is_text": is_text,
                            "truncated": truncated})
    if original is not None:
        store.add_artifact_content(ev["event_id"], path, "original",
                                   original)
    if final is not None:
        store.add_artifact_content(ev["event_id"], path, "final", final)


def _obs_item(eid, path, pre_existed=False, exists=True, is_text=True,
              truncated=False, original=None, final=None):
    """A valid observation item for the /ingest door (flags are BOOLS
    on the wire — the door's fail-closed validation)."""
    o = {"event_id": eid, "path": path, "pre_existed": pre_existed,
         "exists": exists, "is_text": is_text, "truncated": truncated}
    if original is not None:
        o["original"] = original
    if final is not None:
        o["final"] = final
    return o


def _tool_call_event(run_id, seq=0, worker_id=None):
    """A valid tool_call wire event (mirrors test_ingest_artifact_
    observations' helper — the door's iron laws + the raw://live/
    <uuid7> dataset rule)."""
    eid = new_event_id()
    trace = {"run_id": run_id}
    if worker_id is not None:
        trace["worker_id"] = worker_id
    return {"event_id": eid,
            "occurred_at": "2026-12-13T00:00:00+00:00",
            "source": {"runtime": "hermes", "native_id": eid[:8],
                       "native_type": "pre_tool_call",
                       "raw_ref": f"raw://live/{eid}"},
            "trace": trace, "seq": seq, "kind": "tool_call",
            "payload": {"name": "write_file"}}


def _ingest(store, events):
    """Ingest through the real door (the same discipline as the
    chip-face tests — status 200 or the test is wrong)."""
    status, body = ingest_events(store, {"events": events,
                                         "origin": "live"})
    assert status == 200, body
    return body


# ============================================ the net-state matrix (R8)


def test_matrix_added_empty_to_content(store):
    """!pre_existed && exists -> ADDED: the diff is empty -> content
    (every line an add), the content is the final."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "docs/new.md", 0, 1, final="one\ntwo\n")
    files = derive_artifacts(store, "r1", None)["files"]
    assert len(files) == 1
    f = files[0]
    assert f["path"] == "docs/new.md"
    assert f["change_type"] == "added"
    assert f["content"] == "one\ntwo\n"
    assert f["added"] == 2
    assert f["removed"] == 0
    assert f["diff"] == [{
        "old_start": 0, "old_lines": 0, "new_start": 1, "new_lines": 2,
        "rows": [
            {"kind": "add", "old_ln": None, "new_ln": 1, "text": "one"},
            {"kind": "add", "old_ln": None, "new_ln": 2, "text": "two"},
        ]}]


def test_matrix_modified_cumulative(store):
    """pre_existed && exists -> MODIFIED: the CUMULATIVE diff (the
    GitHub-PR style) — first-seen original -> last final. TWO writes
    in one run: BOTH writes' changes are visible (the wrong impl that
    diffs only the last pair would show ' c'/'
    '+C' only)."""
    ev1 = _ev("r1", 1)
    ev2 = _ev("r1", 2)
    _seed(store, "r1", ev1, "src/app.py", 1, 1,
          original="a\nb\nc\n", final="a\nB\nc\n")
    _seed(store, "r1", ev2, "src/app.py", 1, 1,
          original="a\nB\nc\n", final="a\nB\nC\n")
    files = derive_artifacts(store, "r1", None)["files"]
    assert len(files) == 1
    f = files[0]
    assert f["change_type"] == "modified"
    assert f["content"] == "a\nB\nC\n"
    assert f["added"] == 2
    assert f["removed"] == 2
    # difflib emits a replace block's dels before its adds
    assert f["diff"] == [{
        "old_start": 1, "old_lines": 3, "new_start": 1, "new_lines": 3,
        "rows": [
            {"kind": "ctx", "old_ln": 1, "new_ln": 1, "text": "a"},
            {"kind": "del", "old_ln": 2, "new_ln": None, "text": "b"},
            {"kind": "del", "old_ln": 3, "new_ln": None, "text": "c"},
            {"kind": "add", "old_ln": None, "new_ln": 2, "text": "B"},
            {"kind": "add", "old_ln": None, "new_ln": 3, "text": "C"},
        ]}]


def test_matrix_deleted_content_to_empty(store):
    """pre_existed && !exists -> DELETED: the diff is content -> empty
    and the content is the PRE-DELETION version (the deletion
    observation carries the last-known content as its original side)."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "tmp/old.txt", 1, 0, original="gone\nlines\n")
    files = derive_artifacts(store, "r1", None)["files"]
    assert len(files) == 1
    f = files[0]
    assert f["change_type"] == "deleted"
    assert f["content"] == "gone\nlines\n"
    assert f["added"] == 0
    assert f["removed"] == 2
    assert f["diff"] == [{
        "old_start": 1, "old_lines": 2, "new_start": 0, "new_lines": 0,
        "rows": [
            {"kind": "del", "old_ln": 1, "new_ln": None, "text": "gone"},
            {"kind": "del", "old_ln": 2, "new_ln": None, "text": "lines"},
        ]}]


def test_matrix_net_absent_is_hidden(store):
    """!pre_existed && !exists (the retraction row — written-then-
    deleted within the run) -> NET-ABSENT: the path NEVER appears in
    the face (design §9 matrix, §10.6). The raw events remain the
    fact stream — the face is not."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "scratch/draft.md", 0, 0)
    files = derive_artifacts(store, "r1", None)["files"]
    assert files == []


def test_net_absent_written_then_deleted_via_two_obs(store):
    """The retraction carrier in sequence: an add observation THEN a
    retraction observation for the same path — last-obs-wins (R8) ->
    net-absent -> hidden."""
    ev1 = _ev("r1", 1)
    ev2 = _ev("r1", 2)
    _seed(store, "r1", ev1, "scratch/draft.md", 0, 1, final="draft\n")
    _seed(store, "r1", ev2, "scratch/draft.md", 0, 0)
    files = derive_artifacts(store, "r1", None)["files"]
    assert files == []


def test_last_obs_wins_modified_then_deleted(store):
    """R8 last-obs-wins: a modify observation then a delete observation
    -> the face is DELETED, the content is the PRE-DELETION version
    (the delete obs's original side), and the diff is pre-deletion ->
    empty — NOT the first-seen original -> empty."""
    ev1 = _ev("r1", 1)
    ev2 = _ev("r1", 2)
    _seed(store, "r1", ev1, "notes.md", 1, 1,
          original="v0\n", final="v1\n")
    _seed(store, "r1", ev2, "notes.md", 1, 0, original="v1\n")
    files = derive_artifacts(store, "r1", None)["files"]
    assert len(files) == 1
    f = files[0]
    assert f["change_type"] == "deleted"
    assert f["content"] == "v1\n"          # pre-deletion, NOT v0
    assert f["removed"] == 1
    assert f["diff"] == [{
        "old_start": 1, "old_lines": 1, "new_start": 0, "new_lines": 0,
        "rows": [
            {"kind": "del", "old_ln": 1, "new_ln": None, "text": "v1"},
        ]}]


def test_modified_after_run_creation_diffs_from_empty(store):
    """A file CREATED during the run then modified: the net type is
    MODIFIED (last-obs-wins: the last obs says pre_existed true), but
    the file did NOT exist at the run's FIRST observation — the
    cumulative diff starts from empty (the design matrix's added
    representation), never from an intermediate state."""
    ev1 = _ev("r1", 1)
    ev2 = _ev("r1", 2)
    _seed(store, "r1", ev1, "src/new.py", 0, 1, final="v1\n")
    _seed(store, "r1", ev2, "src/new.py", 1, 1,
          original="v1\n", final="v1\nv2\n")
    files = derive_artifacts(store, "r1", None)["files"]
    assert len(files) == 1
    f = files[0]
    assert f["change_type"] == "modified"
    assert f["content"] == "v1\nv2\n"
    assert [r["kind"] for r in f["diff"][0]["rows"]] == ["add", "add"]
    assert f["added"] == 2
    assert f["removed"] == 0


# ================================ the EVIDENCE LAW: main-vs-worker


def test_attribution_run_face_only_for_main_agent_events(store):
    """An observation whose canonical event carries NO trace.worker_id
    lands on the RUN face ONLY (worker_id None) — never on any worker
    face (the evidence law: attribution is the explicit trace fact)."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "docs/plan.md", 0, 1, final="plan\n")
    assert len(derive_artifacts(store, "r1", None)["files"]) == 1
    # every worker face stays empty for a main-agent-only run
    assert derive_artifacts(store, "r1", "w1")["files"] == []
    assert derive_artifacts(store, "r1", "w2")["files"] == []


def test_attribution_worker_face_filters_to_stated_worker(store):
    """A worker face filters to events WITH trace.worker_id == the
    worker: w1's observation rides w1's face ONLY — the run face
    (main) and other workers (w2) stay empty. Never inferred from
    goal prose / spawn order / temporal proximity / shared run id."""
    ev_w1 = _ev("r1", 1, worker_id="w1")
    _seed(store, "r1", ev_w1, "src/feature.py", 0, 1,
          final="def f():\n    pass\n")
    assert len(derive_artifacts(store, "r1", "w1")["files"]) == 1
    # the run face (main agent) does NOT carry a worker's files
    assert derive_artifacts(store, "r1", None)["files"] == []
    # another worker's face stays empty
    assert derive_artifacts(store, "r1", "w2")["files"] == []


def test_attribution_mixed_stream_splits_by_trace(store):
    """A mixed run: main-agent events AND worker events — each face
    carries ONLY its own stream's files (the split is the trace fact,
    nothing else)."""
    ev_main = _ev("r1", 1)
    ev_w1 = _ev("r1", 2, worker_id="w1")
    _seed(store, "r1", ev_main, "README.md", 1, 1,
          original="old\n", final="new\n")
    _seed(store, "r1", ev_w1, "src/x.py", 0, 1, final="x\n")
    run_files = derive_artifacts(store, "r1", None)["files"]
    assert [f["path"] for f in run_files] == ["README.md"]
    w1_files = derive_artifacts(store, "r1", "w1")["files"]
    assert [f["path"] for f in w1_files] == ["src/x.py"]


# ================================ the cumulative-diff exact fixture


def test_cumulative_diff_exact_hunk_rows_three_line_file(store):
    """THE hand-written fixture (the brief's example): a 3-line file
    with a 1-line change -> the EXACT hunk rows (old_start/old_lines/
    new_start/new_lines + every row's kind/old_ln/new_ln/text) and the
    derived stats."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "config.txt", 1, 1,
          original="alpha\nbeta\ngamma\n", final="alpha\nBETA\ngamma\n")
    files = derive_artifacts(store, "r1", None)["files"]
    f = files[0]
    assert f["change_type"] == "modified"
    assert f["added"] == 1
    assert f["removed"] == 1
    assert f["content"] == "alpha\nBETA\ngamma\n"
    assert f["diff"] == [{
        "old_start": 1, "old_lines": 3, "new_start": 1, "new_lines": 3,
        "rows": [
            {"kind": "ctx", "old_ln": 1, "new_ln": 1, "text": "alpha"},
            {"kind": "del", "old_ln": 2, "new_ln": None, "text": "beta"},
            {"kind": "add", "old_ln": None, "new_ln": 2, "text": "BETA"},
            {"kind": "ctx", "old_ln": 3, "new_ln": 3, "text": "gamma"},
        ]}]


# ================================ content presence/absence rules


def test_binary_file_no_content_no_diff(store):
    """is_text false (a binary capture): NO content, NO diff — the
    face carries the row with the honest flags (the frontend renders
    the binary note from them). Stats are the shape's int floor (0)."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "img/logo.png", 0, 1, is_text=0,
          final="\x89PNG\r\n\x1a\n")
    files = derive_artifacts(store, "r1", None)["files"]
    assert len(files) == 1
    f = files[0]
    assert f["change_type"] == "added"
    assert f["is_text"] is False
    assert "content" not in f
    assert "diff" not in f
    assert f["added"] == 0
    assert f["removed"] == 0


def test_truncated_file_no_content_no_diff(store):
    """truncated true (over the 256KB cap): NO content, NO diff —
    honest absence (the capture never held the whole file)."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "big/log.txt", 1, 1, truncated=1,
          final="head of a huge file\n")
    files = derive_artifacts(store, "r1", None)["files"]
    f = files[0]
    assert f["truncated"] is True
    assert "content" not in f
    assert "diff" not in f


def test_modified_prestate_never_captured_no_diff(store):
    """A pre-existing file whose pre-state was NEVER captured (binary
    or over-cap at the first observation): the old side is UNKNOWN —
    the diff stays ABSENT (never fabricate an empty pre-state for a
    file that existed); the final content still rides (the net flags
    say text + untruncated)."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "big/data.txt", 1, 1, final="fresh text\n")
    files = derive_artifacts(store, "r1", None)["files"]
    f = files[0]
    assert f["change_type"] == "modified"
    assert "diff" not in f
    assert f["content"] == "fresh text\n"


def test_flags_are_real_bools_not_stored_ints(store):
    """M3: the stored 0/1 int flags are COERCED to real bools at the
    derivation layer — the wire carries JSON bools, never 1/0."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "a.txt", 1, 1, is_text=1, truncated=0,
          original="x\n", final="y\n")
    ev2 = _ev("r1", 2)
    _seed(store, "r1", ev2, "b.txt", 0, 1, is_text=0, final="z\n")
    files = {f["path"]: f for f in
             derive_artifacts(store, "r1", None)["files"]}
    a = files["a.txt"]
    assert a["is_text"] is True
    assert a["truncated"] is False
    b = files["b.txt"]
    assert b["is_text"] is False
    assert b["truncated"] is False
    # JSON-round-trip proof: the route face serializes true/false
    import json
    rt = json.loads(json.dumps(files["a.txt"]))
    assert rt["is_text"] is True


# ================================ M1: explicit seq ordering


def test_files_ordered_by_first_observed_seq_not_row_order(store):
    """M1 carry: artifact_obs_for_run has NO ORDER BY — the derivation
    MUST sort by first-observation seq EXPLICITLY. Seed the rows in an
    order REVERSED from the seq order: the face must still come out
    seq-ordered (a row-order reliance would return z.txt first)."""
    ev_late = _ev("r1", 5)
    ev_early = _ev("r1", 2)
    _seed(store, "r1", ev_late, "z.txt", 0, 1, final="late\n")
    _seed(store, "r1", ev_early, "a.txt", 0, 1, final="early\n")
    files = derive_artifacts(store, "r1", None)["files"]
    assert [f["path"] for f in files] == ["a.txt", "z.txt"]


def test_last_obs_wins_regardless_of_row_order(store):
    """R8 + M1 together: the LAST observation (by event seq) wins —
    and the observation order is the seq order, never the (unordered)
    row order. Seed the LATER observation FIRST."""
    ev1 = _ev("r1", 1)
    ev2 = _ev("r1", 2)
    _seed(store, "r1", ev2, "notes.md", 1, 1,
          original="v1\n", final="v2\n")   # seq 2 seeded FIRST
    _seed(store, "r1", ev1, "notes.md", 1, 1,
          original="v0\n", final="v1\n")   # seq 1 seeded SECOND
    files = derive_artifacts(store, "r1", None)["files"]
    assert len(files) == 1
    f = files[0]
    # last obs (seq 2) wins the net state: content = v2; the
    # CUMULATIVE diff spans first-seen original (v0 — the pre-run
    # state at the run's FIRST observation) -> last final (v2). A
    # row-order reliance (or a last-pair-only diff) would show v1.
    assert f["content"] == "v2\n"
    assert [r["text"] for r in f["diff"][0]["rows"]] == ["v0", "v2"]


# ============================================ the HTTP routes (404s)


def test_run_artifacts_route_derives_files(client_and_store):
    """The run-level route: POST /ingest (events + observations, the
    MAIN agent — no trace.worker_id) -> GET /api/v1/runs/{run_id}/
    artifacts -> 200 with the derived files."""
    client, store = client_and_store
    ev = _tool_call_event("run-19")
    resp = client.post("/ingest", json={
        "events": [ev], "origin": "live",
        "artifact_observations": [
            _obs_item(ev["event_id"], "docs/plan.md", pre_existed=True,
                      original="before", final="after\n")]})
    assert resp.status_code == 200, resp.text
    r = client.get("/api/v1/runs/run-19/artifacts")
    assert r.status_code == 200, r.text
    body = r.json()
    assert list(body) == ["files"]
    assert len(body["files"]) == 1
    f = body["files"][0]
    assert f["path"] == "docs/plan.md"
    assert f["change_type"] == "modified"
    assert f["content"] == "after\n"
    assert f["is_text"] is True
    assert f["truncated"] is False


def test_worker_artifacts_route_and_run_face_split(client_and_store):
    """The worker route + the run face split (the evidence law at the
    wire): an observation on a WORKER event rides the worker's face
    ONLY — the run-level face stays honestly empty."""
    client, store = client_and_store
    ev = _tool_call_event("run-19", worker_id="w1")
    resp = client.post("/ingest", json={
        "events": [ev], "origin": "live",
        "artifact_observations": [
            _obs_item(ev["event_id"], "src/feature.py",
                      final="def f():\n    pass\n")]})
    assert resp.status_code == 200, resp.text
    rw = client.get("/api/v1/runs/run-19/workers/w1/artifacts")
    assert rw.status_code == 200, rw.text
    assert len(rw.json()["files"]) == 1
    assert rw.json()["files"][0]["path"] == "src/feature.py"
    # the run face (main agent) does NOT carry a worker's files — the
    # flat `files` stays honestly empty; the worker's slice rides the
    # ADDITIVE `stages` carrier instead (one group per emitting worker,
    # labelled with the stages that worker stated — here w1 stated
    # nothing, so the label rides nothing: an empty stage_names).
    rr = client.get("/api/v1/runs/run-19/artifacts")
    assert rr.status_code == 200, rr.text
    assert rr.json()["files"] == []
    stages = rr.json().get("stages")
    assert stages is not None, "the worker's files must ride `stages`"
    assert len(stages) == 1
    assert stages[0]["worker_id"] == "w1"
    assert stages[0]["stage_names"] == []
    assert [f["path"] for f in stages[0]["files"]] == ["src/feature.py"]


def test_run_face_without_worker_files_carries_no_stages(client_and_store):
    """The absence law at the wire: a run whose ONLY observations are
    the main agent's carries NO `stages` key — the flat `files` face is
    the whole story (never an empty carrier, never a group of one)."""
    client, store = client_and_store
    ev = _tool_call_event("run-21")  # no worker_id -> the main agent
    resp = client.post("/ingest", json={
        "events": [ev], "origin": "live",
        "artifact_observations": [
            _obs_item(ev["event_id"], "docs/plan.md", final="x\n")]})
    assert resp.status_code == 200, resp.text
    rr = client.get("/api/v1/runs/run-21/artifacts")
    assert rr.status_code == 200, rr.text
    body = rr.json()
    assert "stages" not in body
    assert [f["path"] for f in body["files"]] == ["docs/plan.md"]


def test_artifacts_routes_unknown_run_404(client_and_store):
    """The standing run-route discipline: unknown run on BOTH routes
    -> 404 with the ErrorEnvelope run-not-found (never a bare 404,
    never an empty 200 face for a run that does not exist)."""
    client, store = client_and_store
    r1 = client.get("/api/v1/runs/no-such-run/artifacts")
    assert r1.status_code == 404
    assert r1.json()["error"]["code"] == "run-not-found"
    assert r1.json()["error"]["message"] == "no-such-run"
    r2 = client.get("/api/v1/runs/no-such-run/workers/w1/artifacts")
    assert r2.status_code == 404
    assert r2.json()["error"]["code"] == "run-not-found"
    assert r2.json()["error"]["message"] == "no-such-run"


def test_worker_without_observations_empty_files(client_and_store):
    """A known run, a worker that stated nothing: the worker route
    answers an honest EMPTY files list (never a 404 — the run exists;
    the worker's face is honestly empty; the UI never links there
    because the entry count is absent — the absence law)."""
    client, store = client_and_store
    ev = _tool_call_event("run-19", worker_id="w1")
    resp = client.post("/ingest", json={"events": [ev],
                                        "origin": "live"})
    assert resp.status_code == 200, resp.text
    r = client.get("/api/v1/runs/run-19/workers/w1/artifacts")
    assert r.status_code == 200, r.text
    assert r.json() == {"files": []}


# ================================= entry counts (the absence law)


def test_run_detail_artifact_count_present_iff_positive(store):
    """RunDetail.artifact_count: the MAIN agent's derived file count —
    present IFF > 0 (never 0, never null). A run with main-agent
    observations carries the count; a run with NO observations does
    NOT (the key stays absent — the absence law)."""
    # the positive face: two main-agent files
    ev1 = _ev("r1", 1)
    ev2 = _ev("r1", 2)
    _seed(store, "r1", ev1, "README.md", 0, 1, final="# hi\n")
    _seed(store, "r1", ev2, "src/x.py", 0, 1, final="x\n")
    d = run_detail(store, "r1")
    assert d["artifact_count"] == 2
    # the absence face: a run that observed nothing
    _ingest(store, [_ev("r2", 0, kind="run_started",
                        payload={"title": "r2"})])
    d2 = run_detail(store, "r2")
    assert "artifact_count" not in d2


def test_run_detail_artifact_count_absent_for_net_absent_only(store):
    """The absence law at its edge: a run whose ONLY observations are
    net-absent (written-then-deleted) derives ZERO files — the count
    key stays ABSENT (never a fabricated 0)."""
    ev = _ev("r1", 1)
    _seed(store, "r1", ev, "scratch/draft.md", 0, 0)
    d = run_detail(store, "r1")
    assert "artifact_count" not in d


def test_run_detail_artifact_count_is_main_only(store):
    """The count rides the MAIN face ONLY (the evidence law at the
    entry level): a run whose observations ALL carry trace.worker_id
    has an empty main face — NO run-level artifact_count (the worker
    entries carry their own counts on the phase_workers rows)."""
    ev = _ev("r1", 1, worker_id="w1")
    _seed(store, "r1", ev, "src/x.py", 0, 1, final="x\n")
    d = run_detail(store, "r1")
    assert "artifact_count" not in d


WORKFLOW_TOML = """
[meta]
version = 2
id = "art-prof"
stability = "stable"
display_name = "Artifacts"

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"

[[workflow.nodes]]
id = "delegate"
label = "Delegate"
done_when = ["check:worker-done"]

[[workflow.nodes]]
id = "verify"
label = "Verify"
done_when = ["check:all-green"]

[[workflow.edges]]
from = "design"
to = "delegate"
kind = "sequential"

[[workflow.edges]]
from = "delegate"
to = "verify"
kind = "sequential"

[[workflow.checks]]
id = "worker-done"
statement = "the delegated work is complete"

[[workflow.checks]]
id = "all-green"
statement = "the full suite passes"
"""


def _declare(text, name):
    d = Path(os.environ["ARGUS_DATA"]) / "profiles"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")


def test_phase_workers_rows_carry_artifact_count_iff_positive(store):
    """The phase_workers rows' artifact_count (the absence law at the
    row level): a worker WITH derived files carries the count on its
    row; a worker WITHOUT stays WITHOUT the key (never 0, never null —
    the frontend renders the "Artifacts ->" affordance ONLY on a
    present, positive count)."""
    _declare(WORKFLOW_TOML, "art.toml")
    events = [
        _ev("r-art", 0, kind="run_started",
            payload={"title": "r-art"}),
        _ev("r-art", 1, worker_id="w1"),          # the obs rides here
        _ev("r-art", 2, kind="stage_marker",
            payload={"stage_name": "worker-done", "stage_kind": "gate"},
            worker_id="w1"),
        _ev("r-art", 3, kind="stage_marker",
            payload={"stage_name": "all-green", "stage_kind": "gate"},
            worker_id="w2"),
        _ev("r-art", 4, kind="run_status", payload={"status": "done"}),
        _ev("r-art", 7, kind="profile_bound",
            payload={"profile_id": "art-prof"}),
    ]
    _ingest(store, events)
    w1_tool = events[1]
    store.add_artifact_obs({"event_id": w1_tool["event_id"],
                            "run_id": "r-art", "path": "src/feature.py",
                            "pre_existed": 0, "exists": 1, "is_text": 1,
                            "truncated": 0})
    store.add_artifact_content(w1_tool["event_id"], "src/feature.py",
                               "final", "def f():\n    pass\n")
    d = run_detail(store, "r-art")
    assert d["phase_workers"] == [
        {"phase": "delegate", "worker_id": "w1", "artifact_count": 1},
        {"phase": "verify", "worker_id": "w2"}]
    # the run-level count: the obs is on a WORKER event — the main
    # face is empty — NO run-level artifact_count (the evidence law)
    assert "artifact_count" not in d

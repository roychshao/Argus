"""v0.0.4 T1 — THE extensibility proof: a second runtime, zero core diff.

tests/fixtures/fakeruntime/ is a complete third-party integration (reader +
normalizer + activity map + fingerprint). This file registers it through the
PUBLIC RuntimeRegistry API only, then walks the whole pipeline — ingest
door -> canonical -> activity classify -> interpretation (fingerprint
resolves `fakeruntime`) -> the API faces. The plan's Definition of Done
(design spec §1, ruling): while every test here is GREEN,
``argus/backend/storage.py`` and ``argus/backend/app.py`` must be
byte-identical to BASE 473cc66 — asserted by file hash in
test_zero_core_diff_promise, so "adding a runtime touches no core" is CI-
proven, not documented-and-hoped.

Registration hygiene: every registration is torn down (the registry and
FINGERPRINTS are process-global; test_backend_interpretation.py pins the
exact built-in fingerprint set, and pytest does not isolate module state).
"""
import hashlib
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from argus import events
from argus.backend import app as app_module
from argus.backend import runtimes_registry as registry
from argus.backend import storage as storage_module
from argus.backend.app import create_app
from argus.backend.importer import derive_all, import_home
from argus.backend.ingest import ingest_events
from argus.backend.interpretation import FINGERPRINTS
from argus.backend.sse import EventBus
from argus.backend.storage import Store

from fixtures.fakeruntime import runtime as fake

# BASE 473cc66 (git show <base>:<path> | sha256sum) — the two files the
# extension claim must never touch. If T3+ legitimately edits app.py (the
# /stats endpoint), THAT task updates this pin in its own commit, saying so
# in its report — a silent edit here is exactly what this test exists to
# catch (the plan's mutation knife: fake runtime touching storage.py -> RED).
# UPDATE v0.0.7 T1 (as the pin comment instructs): STORAGE re-pinned
# for the ONE additive read-only query stored_event_seqs(store,
# run_id) — the replay tail-append helper (design 2026-12-03 §Goal-2;
# plan Task 1). ZERO DDL, zero write paths, event-output rows and the
# door untouched; the tail-append policy itself lives in importer.py
# (outside the pinned core face). Pinned by
# tests/test_importer_replay_tail.py. Any further drift is the lie.
# UPDATE v0.0.6.1 micro-fix (this task, as the pin comment instructs):
# APP_BASE re-pinned for the COMMENT-ONLY CORS security-note rewrite (review
# R2 ruling — write door unchanged, preflight-gated POST bodies denied,
# simple-POST responses readable; no code line touched: git diff shows zero
# non-comment changes). Route roster, middleware arguments and all behaviour
# untouched; tests/test_cors_datasource_reads.py stays GREEN unchanged, which
# is the proof. STORAGE stays at the v0.0.6-T2 value ON PURPOSE. Legitimate-
# core-edit exception per docs/ROADMAP.md「版本字串紅線例外」re-pin convention
# (same citation as the v0.0.6.1 fix blade below).
# UPDATE v0.0.6.1 fix (this task, as the pin comment instructs): APP_BASE
# re-pinned to the blob mounting the narrow CORSMiddleware (GET/HEAD reads
# only, no credentials — cross-origin datasource switching, ROADMAP
# principle 5). Route roster and all same-origin behaviour untouched; the
# read-window widening is pinned (and POST denial proven) in
# tests/test_cors_datasource_reads.py. Legitimate-core-edit exception per
# docs/ROADMAP.md「版本字串紅線例外」re-pin convention. STORAGE stays at
# the v0.0.6-T2 value ON PURPOSE: this fix touches storage.py in zero
# lines; any drift there is the extension lie this hash exists to catch.
# UPDATE v0.0.6 T5 (CF3 release-label close, as the pin comment instructs):
# APP_BASE re-pinned for the one-line FastAPI version bump 0.0.5->0.0.6
# (same convention as v0.0.4 T5 / v0.0.5 closeout — the release label rides
# app.version + query.RELEASE_VERSION + the instance-info test pin; routes/
# behaviour untouched). STORAGE stays at the v0.0.6-T2 value on purpose.
# UPDATE v0.0.6 T2 (as the pin comment instructs): STORAGE re-pinned to
# the additive interpretation-column blob (recognition: CREATE tail +
# idempotent PRAGMA-then-ALTER + row/col plumbing — fact-stream tables
# ZERO diff, pinned in tests/test_storage_migration_v006.py). APP stays
# at the BASE value ON PURPOSE: v0.0.6 T2 touches app.py in zero lines;
# any drift there is the extension lie this hash exists to catch.
# UPDATE v0.0.9 T4 (this blade, as the pin comment instructs): APP_BASE
# re-pinned for the one-line FastAPI version bump 0.0.8.1->0.0.9 — release
# label trio (query.RELEASE_VERSION + app.version + test_backend_api pin),
# docs/ROADMAP.md「版本字串紅線例外」convention, same as the v0.0.8.1 T4
# closeout below it. Route roster, middleware, and all behaviour untouched
# (git diff of this blade's app.py vs refs/tags/v0.0.8.1^{commit} = the
# version line + its two comment lines, nothing else); STORAGE stays
# byte-zero vs the v0.0.8.1 tag ON PURPOSE — v0.0.9 is a pure READ-side
# release (query-time tasks/rework projections; interpretation.py's
# PRODUCED_BY deliberately stays @0.0.7.1, ruling in the CHANGELOG and
# the query.py provenance block).
# UPDATE v0.0.8.1 T4 (this blade, as the pin comment instructs): APP_BASE
# re-pinned for the one-line FastAPI version bump 0.0.8->0.0.8.1 — release
# label trio (query.RELEASE_VERSION + app.version + test_backend_api pin),
# docs/ROADMAP.md「版本字串紅線例外」convention, same as the v0.0.8 T6
# closeout below it. Route roster, middleware, and all behaviour untouched
# (this blade's whole diff of app.py vs ac143a1 = the version line + its
# comment); STORAGE stays byte-zero vs the v0.0.8.1 lineage base ON PURPOSE
# — v0.0.8.1 is a pure READ-side release.
# UPDATE v0.0.8 T6 (this blade, as the pin comment instructs): APP_BASE
# re-pinned for the one-line FastAPI version bump 0.0.7.1->0.0.8 — release
# label trio (query.RELEASE_VERSION + app.version + test_backend_api pin),
# docs/ROADMAP.md「版本字串紅線例外」convention, same as the v0.0.7.1 T5
# closeout above it. Route roster, middleware, and all behaviour untouched
# (git diff of this blade vs d5e5132 = the version line + its comment);
# STORAGE stays byte-zero vs refs/tags/v0.0.7.1^{commit} ON PURPOSE.
# UPDATE v0.0.7.1 T5 (this blade, as the pin comment instructs): APP_BASE
# re-pinned for the one-line FastAPI version bump 0.0.7->0.0.7.1 — release
# label trio (query.RELEASE_VERSION + app.version + test_backend_api pin),
# docs/ROADMAP.md「版本字串紅線例外」convention, same as the v0.0.7 T4
# closeout above it. Route roster, middleware, and all behaviour untouched;
# STORAGE stays at the v0.0.7-T1 value ON PURPOSE: this blade touches
# storage.py in zero lines (git diff vs refs/tags/v0.0.7^{commit} = empty,
# cited in the CHANGELOG); any drift there is the lie this hash catches.
# UPDATE v0.0.7 T4 (as the pin comment instructs): APP_BASE re-pinned for
# the one-line FastAPI version bump 0.0.6->0.0.7 — release label trio,
# same convention. Earlier notes kept below for history.
# UPDATE v0.0.5 closeout (as the pin comment instructs): APP_BASE re-pinned
# for the one-line openapi info.version 0.0.4->0.0.5 (R-T4-1 three-for-three;
# routes/behaviour untouched). Earlier note kept below for history.
# UPDATE v0.0.4 T5 (this task, as the pin comment instructs): APP_BASE
# re-pinned to the blob carrying the release-label edit (app.version /
# docstring "v0.0.4 standalone" — review F4 close); route roster and all
# behaviour are untouched by it. STORAGE stays at the BASE value on
# purpose: v0.0.4 touches the storage engine in zero lines; any drift
# there is the extension lie this hash exists to catch.
STORAGE_BASE_SHA256 = (
    "aa00a7e6f8397cf2b4d379414da56aef32435ff525d8415a653146a2493d6723")
APP_BASE_SHA256 = (
    # UPDATE v0.0.10.2 honesty knife (this blade, as the pin comment
    # instructs): APP_BASE re-pinned 91c8ba48 -> 5028bcf4 for the one-line
    # FastAPI version bump 0.0.10.1->0.0.10.2 (+ its comment) — release
    # label trio (query.RELEASE_VERSION + app.version + test_backend_api
    # pin), patch-insert precedent v0.0.10.1. Route roster, middleware,
    # behaviour in app.py: untouched (whole diff = the label lines).
    # STORAGE stays byte-zero vs the v0.0.9 lineage ON PURPOSE — honesty
    # blade is pure read-side (H1 runtimes/, H2 adapters/, U1 dashboard/;
    # zero bytes under collector/ events/ storage/ ingest/ normalizers/
    # per plan 2026-12-10-v00102-honesty.md: H3/H4 deferred to Knife-2
    # DECLARED-AMENDMENT route).
    "5028bcf42a79411e465d16e28b02280d3f03c9d2914a5fe2da596303069a86e8")


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def fakeruntime():
    """Register through the public API; restore the process on exit."""
    fake.register()
    try:
        yield fake
    finally:
        fake.unregister()


def _imported(store, dataset_id="dfake"):
    res = import_home(store, None, dataset_id=dataset_id,
                      runtime=fake.RUNTIME_ID)
    assert res["rejected"] == 0, res
    return res


# ------------------------------------------------------------- registration

def test_registration_is_the_public_path_and_reversible():
    assert "fakeruntime" not in registry.spec_ids()
    fake.register()
    try:
        assert registry.spec_ids() == ["fakeruntime", "hermes"]
        spec = registry.lookup("fakeruntime")
        assert spec.canonicalize is fake.canonicalize
        assert registry.tool_map_for("fakeruntime")[1] == "fakeruntime-v1"
        # the fingerprint slice lands in the interpretation table — the
        # LIVE object, no import of anything new (FINGERPRINTS identity)
        assert FINGERPRINTS is registry.fingerprints()
        assert FINGERPRINTS["fakeruntime"] is fake.FINGERPRINT
    finally:
        assert fake.unregister() is not None
    assert registry.spec_ids() == ["hermes"]
    assert set(FINGERPRINTS) == {"superpowers"}   # built-ins restored


def test_fingerprint_namespace_collision_is_refused_honestly(fakeruntime):
    # shadowing another owner's adapter id with a different pattern is a
    # silent attribution bug — the registry refuses it, and refuses BEFORE
    # mutating anything.
    hostile = registry.RuntimeSpec(
        runtime_id="ghost", canonicalize=fake.canonicalize,
        fingerprints={"superpowers": re.compile(r"superpowers:evil")})
    with pytest.raises(ValueError, match="already registered"):
        registry.register(hostile)
    assert "ghost" not in registry.spec_ids()
    assert registry.lookup("fakeruntime") is not None       # untouched
    import argus.adapters.superpowers as sp
    assert FINGERPRINTS["superpowers"] is sp._MARKER_RE     # un-shadowed


# -------------------------------------------------------- end-to-end pipeline

def test_fake_runtime_walks_the_whole_pipeline(store, fakeruntime):
    res = _imported(store)
    # 9 canonical events: alpha = start + 2x(call/result pairs) + close,
    # beta = start + msg + close; raw twins all accepted (ruling R-G door).
    assert res["accepted"] == 9, res
    alpha = store.canonical_by_run("fake-run-alpha")
    beta = store.canonical_by_run("fake-run-beta")
    assert [e["kind"] for e in alpha] == [
        "run_started", "tool_call", "tool_result", "tool_call",
        "tool_result", "run_status"]
    assert [e["kind"] for e in beta] == ["run_started", "message",
                                         "run_status"]
    assert {e["source"]["runtime"] for e in alpha + beta} == {"fakeruntime"}
    assert all(e["seq"] == i for i, e in enumerate(alpha))   # R4 0..n-1

    # classify: activity_index rows via the FAKE's map — listed tool gets
    # READ, unlisted tool the honest UNKNOWN (§Mapping), beta gets nothing.
    acts = {a["activity"]: a["category"]
            for a in store.activities_for_run("fake-run-alpha")}
    assert acts == {"fake_read": "READ", "fake_mystery": "UNKNOWN"}
    assert store.activities_for_run("fake-run-beta") == []

    # interpretation: the fingerprint resolves THROUGH the registered slice.
    # §Full-Text: the marker lives in the RAW twin, never a canonical
    # excerpt — this is the second runtime proving that hop too.
    rec_a = store.latest_interpretation("fake-run-alpha")
    assert rec_a["methodology"] == "fakeruntime"
    assert rec_a["dev_activity"] is True           # R-D: a non-UNKNOWN row
    fp = [e for e in rec_a["evidence"] if e["type"] == "fingerprint"]
    assert len(fp) == 1 and fp[0]["value"] == fake.MARKER
    assert fp[0]["ref"] == alpha[0]["event_id"]   # R-A: the canonical twin id
    rec_b = store.latest_interpretation("fake-run-beta")
    assert rec_b["methodology"] is None            # honest unrecognized
    assert rec_b["dev_activity"] is None           # never asserted


def test_fake_replay_equation_holds_without_core_knowledge(store, fakeruntime):
    _imported(store)
    import json
    stored = sorted((e["trace"]["run_id"], e["seq"])
                    for e in store.canonical_by_run("fake-run-alpha")
                    + store.canonical_by_run("fake-run-beta"))
    replayed = sorted((e["trace"]["run_id"], e["seq"])
                      for e in derive_all(store, dataset_id="dfake"))
    assert replayed == stored
    # content equality too (RF3), same normalization the hermes lineage test uses
    norm = lambda evs: sorted(json.dumps(e, sort_keys=True) for e in evs)
    assert (norm(list(derive_all(store, dataset_id="dfake")))
            == norm(store.canonical_by_run("fake-run-alpha")
                    + store.canonical_by_run("fake-run-beta")))


# --------------------------------------------------------------- API faces

def test_api_lists_details_events_and_interpretation(store, fakeruntime):
    _imported(store)
    client = TestClient(create_app(store, EventBus()))

    runs = client.get("/api/v1/runs", params={"runtime": "fakeruntime"}).json()
    ids = {r["run_id"] for r in runs["items"]}
    assert ids == {"fake-run-alpha", "fake-run-beta"}
    row_a = next(r for r in runs["items"] if r["run_id"] == "fake-run-alpha")
    assert row_a["runtime"] == "fakeruntime"        # amendment 12-01 field
    assert row_a["methodology"] == "fakeruntime"    # badge from interpretation
    assert row_a["status"] == "done"
    assert row_a["dev_activity"] is True
    row_b = next(r for r in runs["items"] if r["run_id"] == "fake-run-beta")
    assert row_b["methodology"] == "unrecognized"
    assert row_b["status"] == "running"
    assert row_b.get("dev_activity") is None   # record exists, judgment silent

    detail = client.get("/api/v1/runs/fake-run-alpha").json()
    assert detail["stages"][0]["worker"]["tools_total"] == 2
    tools = {t["name"]: t["ok"] for t in detail["stages"][0]["worker"]["tools"]}
    assert tools == {"fake_read": True, "fake_mystery": False}

    events_page = client.get("/api/v1/runs/fake-run-alpha/events").json()
    assert [e["kind"] for e in events_page["items"]] == [
        "run_started", "tool_call", "tool_result", "tool_call",
        "tool_result", "run_status"]

    interp = client.get("/api/v1/runs/fake-run-alpha/interpretation").json()
    assert interp["current"]["methodology"] == "fakeruntime"
    assert interp["current"]["evidence"][0]["type"] == "fingerprint"

    instance = client.get("/api/v1/instance").json()
    assert "dfake" in instance["dataset_ids"]

    # FUTURE (v0.0.4 T3) stats will read exactly this projection shape:
    # totals/status/methodology fields per run are all present and typed.
    for r in runs["items"]:
        assert {"run_id", "title", "started", "methodology", "stages_done",
                "stages_total", "status", "runtime"} <= set(r)


def test_zero_core_diff_promise():
    """The DoD assertion: this file adds a runtime without touching the
    storage engine or the HTTP assembly — hashes at BASE 473cc66, or the
    extensibility claim is false."""
    for module, want in ((storage_module, STORAGE_BASE_SHA256),
                         (app_module, APP_BASE_SHA256)):
        blob = Path(module.__file__)
        got = hashlib.sha256(blob.read_bytes()).hexdigest()
        assert got == want, (
            f"{blob} drifted from BASE 473cc66 ({got[:12]} != {want[:12]}) — "
            "a runtime integration must need ZERO core edits; if this edit "
            "is legitimate (e.g. T3's /stats in app.py), update the pin IN "
            "THAT task's commit and say so in its report")


# --------------------------------------------------- honest-degradation faces

def test_import_door_refuses_unregistered_runtimes_loudly(store):
    with pytest.raises(ValueError, match="not registered"):
        import_home(store, None, dataset_id="dghost", runtime="ghost")


def test_ingest_and_query_of_unregistered_runtime_degrade_quietly(store):
    """facts are facts: the door never rejects a canonical event because a
    runtime id is unknown — the runtime-free planes (raw, canonical, API)
    carry it; only the ENHANCEMENTS (activity map, fingerprint) abstain."""
    eid = events.new_event_id()
    ev = events.CanonicalEvent(
        event_id=eid, occurred_at="2026-11-20T00:00:00+00:00",
        source=events.EventSource(runtime="ghost", native_id="1",
                                 native_type="m", raw_ref=f"raw://live/{eid}"),
        trace=events.EventTrace(run_id="ghost-run"), seq=0,
        kind="tool_call",
        payload={"name": "read_file", "args_excerpt": "{}"}).to_dict()
    status, body = ingest_events(store, {"events": [ev], "origin": "live"})
    assert status == 200 and body["results"][0]["disposition"] == "accepted"
    assert store.activities_for_run("ghost-run") == []   # no map, no guess
    # the door already scanned (R-J): the record exists and is honest
    assert store.latest_interpretation("ghost-run")["methodology"] is None
    client = TestClient(create_app(store, EventBus()))
    row = client.get("/api/v1/runs").json()["items"][0]
    assert row["run_id"] == "ghost-run"
    assert row["methodology"] == "unrecognized"


def test_hermes_deregistration_degrades_honestly(store):
    """MUTATION PROOF (brief main-order 6i): delete the ONLY registration
    and the system must keep its facts and admit its ignorance — no crash,
    no fabricated attribution; runs stay listable and readable, only the
    interpretation enhancements go dark."""
    spec = registry.unregister("hermes")
    try:
        assert registry.spec_ids() == []
        assert set(FINGERPRINTS) == set()
        eid = events.new_event_id()
        ev = events.CanonicalEvent(
            event_id=eid, occurred_at="2026-11-20T00:00:00+00:00",
            source=events.EventSource(runtime="hermes", native_id="9",
                                      native_type="message",
                                      raw_ref=f"raw://live/{eid}"),
            trace=events.EventTrace(run_id="hermes-after"), seq=0,
            kind="tool_call",
            payload={"name": "read_file", "args_excerpt": "{}"}).to_dict()
        status, body = ingest_events(store, {"events": [ev], "origin": "live"})
        assert status == 200
        assert body["results"][0]["disposition"] == "accepted"
        assert store.activities_for_run("hermes-after") == []  # map gone too
        rec = store.latest_interpretation("hermes-after")
        assert rec is not None          # door scanned: judgment happened
        assert rec["methodology"] is None
        assert rec["dev_activity"] is None
        client = TestClient(create_app(store, EventBus()))
        assert client.get("/api/v1/runs").status_code == 200
        assert client.get("/api/v1/runs").json()["items"][0]["run_id"] \
            == "hermes-after"
        assert client.get("/api/v1/runs/hermes-after").status_code == 200
        with pytest.raises(ValueError, match="not registered"):
            import_home(store, None, runtime="hermes")   # loud refusal (§top)
    finally:
        registry.register(spec)
    assert registry.spec_ids() == ["hermes"]
    assert set(FINGERPRINTS) == {"superpowers"}

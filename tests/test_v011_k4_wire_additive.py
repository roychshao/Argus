"""v0.0.11 knife K4 — the E3 wire-additive keys `steps.graph` +
`profile_meta`: ADDITIVE and DARK (docs/architecture/profile-specification
-v1.md §6-E3 / §9-K4; Roy 12/12 pre-authorization §10-B「簽可即 RE-PIN」).

The knife laws this file enforces:

  * E3 WIRE-ADDITIVE — TWO new OPTIONAL read keys on the observation
    face: `steps.graph` projects the profile's DECLARED workflow graph
    (the K2 WorkflowBlock v2 slots: nodes/edges) onto the wire;
    `profile_meta` is the MINIMAL UI-projection set (K5) — the profile
    id + declared display prose ONLY;
  * DARK (paramount) — with NO v2 profile declaring a workflow graph,
    BOTH keys are ABSENT and the wire bytes are UNCHANGED: the golden
    digest pin (``1f41b393…``) stays byte-equal (the subprocess harness
    leg below), and in-process the built-in v1 profiles (superpowers /
    hermes-kanban declare NO graph slots), unrecognized runs and
    on-disk-but-unloaded profile files all keep the gate CLOSED;
  * NO GATE LOGIC (Roy 12/12) — `profile_meta` carries NO
    stability / fingerprint / recognition / promotion data; the identity
    plane is phased out (K1 cut); ``MetaBlock.stability`` + STABILITIES
    stay in the leaf and the wire gates on NOTHING;
  * §12 TUPLE LAW — the wire is JSON/list, never Python tuples: the
    frozen profile rows (tuple of MappingProxyType, §19 freeze law)
    project to plain lists/dicts at the ONE conversion site;
  * SINGLE SOURCE — the projection RE-STATES the registered rows
    verbatim (declaration fidelity: it never re-judges); no second
    value-domain table exists — validate()/FIELD_DOMAINS
    (argus/profiles/domains.py) stay the one home.

RE-PIN (the H4 precedent, 雙側等值證明 — schema-side valid additive
extension + runtime-side dark/unchanged):
  * the openapi full-file pin re-pins INSIDE
    tests/test_storage_migration_v006.py (its own commit, per the
    update-owner protocol in that file's header);
  * the frozen-aggregate exclusion roster grows by the NEW components
    (additive defs — absent at BASE 7a91152, so the aggregate digest is
    NOT re-pinned: every pre-existing component stays byte-identical);
  * the property-roster pins APPEND (the steps object's property set +
    the RunDetail property union in tests/test_contracts.py);
  * the runtime side stays dark — the golden digest leg below.
  ``test_rep_in_double_side_equivalence`` computes BOTH sides
  (BASE/current minus roster) exactly like the H4 knife: 逐位相同 =
  羅之外零漂.

Registration hygiene mirrors the M1/M2/K2/K3 suites: every registration
is torn down (clean_table + carrier unregister).
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from argus import profiles as P
from argus.backend import runtimes_registry as registry
from argus.backend.app import create_app
from argus.backend.query import _declared_graph, _profile_meta
from argus.backend.storage import Store
from argus.backend.sse import EventBus
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]

#: the committed wire-golden pin the dark leg must reproduce byte-for-byte
#: (§9-K3/K4 dark law; docs/evidence/v0104-profilespec/golden-run).
GOLDEN_PIN = (ROOT / "docs" / "evidence" / "v0104-profilespec" / "golden-run"
              / "GOLDEN.sha256")
GOLDEN_HARNESS = ROOT / "docs" / "evidence" / "v010-m2" / "golden_wire.py"

#: BASE + aggregate lineage (mirrors tests/test_contracts.py — the
#: double-side leg recomputes BOTH sides like the H4 knife).
BASE = "7a91152"
FROZEN_AGGREGATE_SHA256 = (
    "ddf7264b76f01ca882cf9e04a23b42ae951484aacbbf5eb0d48508edd3364c37")

DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml")
                     .read_text(encoding="utf-8"))
Schemas = DOC["components"]["schemas"]


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def validate(name, payload):
    import jsonschema
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


@pytest.fixture
def clean_table():
    before = dict(P.PROFILES)
    yield
    P.PROFILES.clear()
    P.PROFILES.update(before)


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    """declared.toml lookups never escape into the repo working dir."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def client(store):
    with TestClient(create_app(store, EventBus())) as c:
        yield c


def mk_event(run="r1", seq=0, kind="message", payload=None, eid=None,
             ts=None, runtime="k4-carrier"):
    eid = eid or new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-01-01T00:00:00+00:00",
        "source": {"runtime": runtime, "native_id": f"n-{eid[:8]}",
                   "native_type": "message",
                   "raw_ref": f"raw://live/{eid}"},
        "trace": {"run_id": run}, "seq": seq, "kind": kind, "payload": payload,
    }


def post_ok(client, *events, run_runtime=None):
    body = {"events": [e for e in events], "origin": "live"}
    res = client.post("/ingest", json=body)
    assert res.status_code == 200, res.text
    return res.json()


# ------------------------------------------------------- the v2 test profile --

#: A roster-conforming v2 profile with the DECLARED workflow graph (the
#: K2 slots): nodes carry label/purpose/requiredness prose+enum rows,
#: edges are plain sequential. Passes validate()/L1-L10 at the door.
NODES = ({"id": "design", "label": "Design",
          "purpose": "拿出可被否決的形態"},
         {"id": "implement", "requiredness": "optional"},
         {"id": "finish"})
EDGES = ({"from": "design", "to": "implement", "kind": "sequential"},
         {"from": "implement", "to": "finish", "kind": "sequential"})


def _v2_profile(pid="k4-probe", **meta_kw):
    meta_kw.setdefault("stability", "stable")
    meta_kw.setdefault("display_name", "K4 Probe")
    meta_kw.setdefault("description", "K4 觀測面投影探針 — 最小 v2 profile。")
    return P.Profile(
        meta=P.MetaBlock(version=2, id=pid, **meta_kw),
        workflow=P.WorkflowBlock(version=2, nodes=NODES, edges=EDGES))


def _carrier(pid, prof, runtime_id):
    """The runtime carrier: fingerprint (methodology resolution) + the v1
    workflow descriptor (the steps gate) + the profile slice (the K4
    gate) — all three land through the SAME register() door."""
    return registry.RuntimeSpec(
        runtime_id=runtime_id,
        canonicalize=lambda raw: [],
        read=None,
        row_order=lambda raw: (0, 0.0, ""),
        warn=lambda m: None,
        fingerprints={pid: re.compile(pid + r":[a-z]+")},
        workflows={pid: {"plan": "design", "build": "implement"}},
        profiles={pid: prof},
        reader_hint="test_v011_k4 (synthetic, evidence-only)")


def _run_with(client, run_id, marker_skill):
    """Ingest one minimal run whose raw twin carries the fingerprint
    marker (methodology resolves at the ingest scan)."""
    evs = [
        mk_event(run=run_id, seq=0, kind="run_started",
                 payload={"title": f"{run_id} rail"}, ts="2026-12-12T00:00:00+00:00"),
        mk_event(run=run_id, seq=1, kind="tool_call",
                 payload={"name": "skill_view",
                          "args_excerpt": json.dumps(
                              {"skill": f"{marker_skill}"})},
                 ts="2026-12-12T00:00:01+00:00"),
        mk_event(run=run_id, seq=2, kind="run_status",
                 payload={"status": "done"}, ts="2026-12-12T00:00:02+00:00"),
    ]
    res = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert res.status_code == 200, res.text
    return res.json()


# ============================== 1. positive — v2 profile on the wire ==


def test_v2_profile_opens_both_keys_on_the_wire(client, clean_table):
    """(a) WITH a v2 profile present: `steps.graph` + `profile_meta`
    appear on the wire with the right shape — and the whole detail
    validates against the amended schema."""
    prof = _v2_profile()
    registry.register(_carrier("k4-probe", prof, "k4-carrier"))
    try:
        _run_with(client, "k4run", "k4-probe:plan")
        detail = client.get("/api/v1/runs/k4run").json()
        validate("RunDetail", detail)
        assert detail["methodology"] == "k4-probe"
        # steps.graph — the DECLARED graph projected onto the face
        assert "steps" in detail and "graph" in detail["steps"]
        graph = detail["steps"]["graph"]
        assert [n["id"] for n in graph["nodes"]] == ["design", "implement",
                                                     "finish"]
        assert graph["edges"] == [
            {"from": "design", "to": "implement", "kind": "sequential"},
            {"from": "implement", "to": "finish", "kind": "sequential"}]
        # projection fidelity: the declared prose/enum rows ride VERBATIM
        assert graph["nodes"][0]["label"] == "Design"
        assert graph["nodes"][0]["purpose"] == "拿出可被否決的形態"
        assert graph["nodes"][1]["requiredness"] == "optional"
        # profile_meta — the minimal UI-projection set
        assert detail["profile_meta"] == {
            "id": "k4-probe", "display_name": "K4 Probe",
            "description": "K4 觀測面投影探針 — 最小 v2 profile。"}
    finally:
        registry.unregister("k4-carrier")


def test_graph_projection_is_json_native_no_tuples(client, clean_table):
    """§12 tuple law: the frozen rows (tuple of MappingProxyType) never
    ride the wire as Python tuples — the projection emits JSON lists/
    dicts only (json.dumps round-trips the WHOLE detail)."""
    prof = _v2_profile()
    registry.register(_carrier("k4-probe", prof, "k4-carrier"))
    try:
        _run_with(client, "k4run", "k4-probe:plan")
        detail = client.get("/api/v1/runs/k4run").json()
        graph = detail["steps"]["graph"]

        def walk(node):
            assert not isinstance(node, tuple), "tuple on the wire (§12)"
            if isinstance(node, dict):
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        walk(graph)
        walk(detail["profile_meta"])
        json.dumps(detail)                    # no TypeError: JSON-native
    finally:
        registry.unregister("k4-carrier")


def test_nodes_only_profile_omits_the_edges_key(clean_table):
    """The absence law on the graph face: a profile declaring nodes but
    NO edges projects `nodes` only — `edges` stays ABSENT (never an
    empty list; edges imply nodes by L1, so nodes is the required face).
    ONE node: L7 demands exactly one entry (no forward in-edges), and
    with no edges declared EVERY node would be an entry."""
    prof = P.Profile(
        meta=P.MetaBlock(version=2, id="k4-nodes-only"),
        workflow=P.WorkflowBlock(version=2,
                                 nodes=({"id": "design",
                                         "label": "Design"},)))
    P.register(prof)
    try:
        graph = _declared_graph(prof)
        assert graph is not None
        assert graph["nodes"] == [{"id": "design", "label": "Design"}]
        assert "edges" not in graph
    finally:
        P.unregister("k4-nodes-only")


# ============================== 2. DARK — no v2 profile, bytes unchanged ==


def test_dark_builtin_v1_profile_never_opens_the_gate(client):
    """(b) DARK, in-process: the built-in superpowers profile is v1 (NO
    graph slots) — the steps face rides (descriptor gate open) but
    carries NO `graph` key, and RunDetail carries NO `profile_meta`.
    The built-ins register at import; nothing here may change that."""
    evs = [
        mk_event(run="spw", seq=0, kind="run_started",
                 payload={"title": "sp"}, ts="2026-05-01T00:00:00+00:00",
                 runtime="hermes"),
        mk_event(run="spw", seq=1, kind="tool_call", runtime="hermes",
                 payload={"name": "skill_view",
                          "args_excerpt": '{"skill": "superpowers:'
                                          'brainstorming"}'},
                 ts="2026-05-01T00:00:01+00:00"),
        mk_event(run="spw", seq=2, kind="run_status", runtime="hermes",
                 payload={"status": "done"},
                 ts="2026-05-01T00:00:02+00:00"),
    ]
    res = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert res.status_code == 200, res.text
    detail = client.get("/api/v1/runs/spw").json()
    assert detail["methodology"] == "superpowers"
    assert "steps" in detail                  # descriptor gate: open (v1)
    assert "graph" not in detail["steps"]     # K4 gate: CLOSED (v1, no
    assert "profile_meta" not in detail       # declared graph slots)
    validate("RunDetail", detail)


def test_dark_unrecognized_run_never_opens_the_gate(client):
    """DARK: a run with no fingerprint hit (methodology unrecognized)
    resolves to NO profile — both keys stay absent (the lookup key is
    the run's own methodology, never a global table probe)."""
    evs = [mk_event(run="plain", seq=0, kind="run_started",
                    payload={"title": "plain"},
                    ts="2026-05-01T00:00:00+00:00", runtime="hermes")]
    res = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert res.status_code == 200, res.text
    detail = client.get("/api/v1/runs/plain").json()
    assert detail["methodology"] == "unrecognized"
    assert "profile_meta" not in detail
    assert "steps" not in detail              # pre-existing gate unchanged


def test_dark_profile_file_on_disk_never_opens_the_gate(client, tmp_path,
                                                        monkeypatch):
    """DARK, the K3 discipline carried: the read plane NEVER loads
    profile FILES — a v2 profile .toml sitting in $ARGUS_DATA/profiles
    (unloaded, unregistered) changes NOTHING on the wire. The K4 gate
    reads the LIVE registration table only."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data2"))
    profiles_dir = tmp_path / "data2" / "profiles"
    profiles_dir.mkdir(parents=True)
    (profiles_dir / "k4-probe.toml").write_text(
        "[meta]\nversion = 2\nid = \"k4-probe\"\nstability = \"stable\"\n"
        "[workflow]\nversion = 2\n", encoding="utf-8")
    evs = [mk_event(run="plain2", seq=0, kind="run_started",
                    payload={"title": "p2"},
                    ts="2026-05-01T00:00:00+00:00", runtime="hermes")]
    res = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert res.status_code == 200, res.text
    detail = client.get("/api/v1/runs/plain2").json()
    assert "profile_meta" not in detail
    assert P.get("k4-probe") is None          # file present != registered


def test_dark_proof_golden_digest_byte_equal(tmp_path):
    """(b) DARK, the byte leg: with NO v2 profile loaded (the profiles
    dir EMPTY — §5 precedent), the wire golden digest is byte-equal to
    the committed pin. K4 adds two read keys behind a registration-table
    gate the built-in v1 profiles never open, so the golden
    (1f41b393…) is UNCHANGED — proven by re-running the golden harness
    in a fresh process (isolation: the harness mutates the global
    runtime registry)."""
    if not (GOLDEN_HARNESS.is_file() and GOLDEN_PIN.is_file()):
        pytest.skip("golden harness/pin not present in this tree")
    data = tmp_path / "argus-data"
    (data / "profiles").mkdir(parents=True)     # empty dir = empty set (§5)
    out = tmp_path / "golden-out"
    env = {**os.environ, "ARGUS_DATA": str(data)}
    proc = subprocess.run(
        [sys.executable, str(GOLDEN_HARNESS), "--root", str(ROOT),
         "--out", str(out)],
        env=env, capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, f"golden harness failed: {proc.stderr}"
    got = (out / "GOLDEN.sha256").read_text().strip()
    pin = GOLDEN_PIN.read_text().strip()
    assert got == pin, (
        f"wire golden drifted while no v2 profile is loaded: {got} != {pin}"
        " — K4 must be DARK (no v2 profile == current wire bytes)")


# ====================== 3. the constraint legs (Roy 12/12, no gate logic) ==


def test_no_lifecycle_or_identity_data_on_the_new_faces():
    """profile_meta is a pure DISPLAY projection: NO stability /
    fingerprint / recognition / promotion key ever rides it — even for a
    candidate-stability profile (the two-state law, K3: lifecycle stays
    in the leaf, the wire gates on nothing)."""
    cand = _v2_profile(pid="k4-cand", stability="candidate",
                       display_name=None, description=None)
    meta = _profile_meta(cand)
    assert meta == {"id": "k4-cand"}          # absent slots stay ABSENT
    for forbidden in ("stability", "fingerprints", "recognition",
                      "promotion", "candidate", "labels", "view_hints",
                      "provenance", "purpose", "applicability", "groups"):
        assert forbidden not in meta
    graph = _declared_graph(cand)
    for row in graph["nodes"] + graph["edges"]:
        assert "stability" not in row


def test_projection_carries_no_second_value_domain_table():
    """SINGLE SOURCE: the projection re-states registered rows — it
    builds NO value-domain table of its own (validate()/FIELD_DOMAINS
    in argus/profiles/domains.py stay the one home; the schema side
    restates open strings + a description pointer, never a second
    closed enum table)."""
    src = (ROOT / "argus" / "backend" / "query.py").read_text(
        encoding="utf-8")
    for token in ("FIELD_DOMAINS", "NODE_KINDS", "EDGE_KINDS",
                  "ON_VALUES", "REQUIREDNESS"):
        assert token not in src, token


# ============================== 4. RE-PIN (H4 precedent) ==


def test_schema_side_additive_rep_in():
    """(c) RE-PIN, schema side: the openapi amendment is a VALID
    ADDITIVE extension — every required list byte-identical, both new
    keys OPTIONAL, the new components strict (additionalProperties
    false), and nothing pre-existing moves."""
    rd = Schemas["RunDetail"]
    # (i) required list BYTE-IDENTICAL vs BASE (test_contracts pins the
    # same list — nothing newly required)
    assert rd["required"] == ["run_id", "title", "started", "methodology",
                              "stages"]
    assert rd["additionalProperties"] is False
    # (ii) profile_meta: OPTIONAL RunDetail key
    assert "profile_meta" in rd["properties"]
    assert "profile_meta" not in rd["required"]
    # (iii) steps.graph: OPTIONAL key inside the steps object; the steps
    # required list stays the frozen two (property-roster pin appended
    # in test_contracts.py per §6-E3)
    steps = rd["properties"]["steps"]
    assert set(steps["required"]) == {"phases", "order_notes"}
    assert "graph" in steps["properties"]
    assert steps["properties"]["graph"]["type"] == "object"
    assert steps["properties"]["graph"]["additionalProperties"] is False
    # (iv) the new components exist and are strict
    for name in ("ProfileMeta", "WorkflowGraph", "WorkflowGraphNode",
                 "WorkflowGraphEdge"):
        assert name in Schemas, name
        assert Schemas[name]["additionalProperties"] is False, name
    # (v) the new components' required lists are their OWN minimal
    # declaration faces (nodes; from/to/kind) — no pre-existing list moves
    assert Schemas["ProfileMeta"]["required"] == ["id"]
    assert Schemas["WorkflowGraph"]["required"] == ["nodes"]
    assert Schemas["WorkflowGraphNode"]["required"] == ["id"]
    assert Schemas["WorkflowGraphEdge"]["required"] == ["from", "to",
                                                        "kind"]
    # (vi) the schema-side value domains stay OPEN strings with a
    # pointer to the single source (no hand-copied enum tables)
    for face, field in ((Schemas["WorkflowGraphNode"], "kind"),
                        (Schemas["WorkflowGraphEdge"], "kind"),
                        (Schemas["WorkflowGraphEdge"], "on")):
        assert face["properties"][field]["type"] == "string"
        assert "enum" not in face["properties"][field]


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="git-history sentinel needs a .git checkout")
def test_rep_in_double_side_equivalence():
    """(c) RE-PIN, the H4 precedent PROPER: 雙側等值證明 — the frozen
    aggregate computed from the BASE tree (minus the roster) and from
    the current tree (minus the FULL roster incl. the K4 new components)
    are 逐位相同 = 羅之外零漂. The K4 openapi edit is additive-only:
    new components (roster'd, absent at BASE) + OPTIONAL keys on the
    already-excluded RunDetail — so the aggregate digest is NOT re-pinned."""
    raw = subprocess.run(
        ["git", "show", f"{BASE}:contracts/argus.openapi.yaml"],
        capture_output=True, text=True, cwd=ROOT, check=True).stdout
    base_schemas = yaml.safe_load(raw)["components"]["schemas"]
    roster = {
        "RunDetail", "InterpretationRecord",                       # AMENDED
        "ArtifactEntry", "ArtifactOccurrence",                     # v0.0.7
        "VerificationRecord", "VerificationEvidence",              # v0.0.7.1
        "RelationEdge", "StepLayer",                               # T3
        "StatsResponse",                                          # T5
        "RunStatusPayload",                                       # v0.0.8
        "RunSummary",                                             # R3b
        "SddTaskEvidence", "SddEvidenceLine", "SddScriptRun",     # v0.0.8.1
        "TaskNode", "TaskContainmentEdge", "TaskEvidenceOccurrence",
        "ReworkInstance", "ReworkAttempt", "ReworkSummary",       # v0.0.9
        "ToolResultPayload",                                      # H4
        # v0.0.11 K4 (THIS blade): the additive defs — absent at BASE,
        # roster'd exactly like every previous new-component set:
        "ProfileMeta", "WorkflowGraph", "WorkflowGraphNode",
        "WorkflowGraphEdge",
    }
    base_agg = hashlib.sha256(_canon(
        {n: s for n, s in base_schemas.items() if n not in roster}
    ).encode()).hexdigest()
    cur_agg = hashlib.sha256(_canon(
        {n: s for n, s in Schemas.items() if n not in roster}
    ).encode()).hexdigest()
    assert base_agg == cur_agg == FROZEN_AGGREGATE_SHA256, (
        "double-side equivalence broken: BASE-minus-roster != "
        "current-minus-roster != the frozen aggregate pin — the K4 "
        "openapi edit must be additive-only (new components + OPTIONAL "
        "keys on the excluded RunDetail)")


def test_runtime_side_dark_new_keys_absent_from_every_builtin_run():
    """(c) RE-PIN, runtime side: over the WHOLE live profile table (the
    built-in v1 pair), NO profile declares a graph — the dark half of
    the equivalence at the unit level (the byte half is the golden
    harness leg above)."""
    for pid in ("superpowers", "hermes-kanban"):
        prof = P.get(pid)
        assert prof is not None               # built-ins registered
        assert _declared_graph(prof) is None  # v1: no declared graph
    # the display-only minimal face: superpowers DECLARES display_name
    # (the v1 slot) — it rides; stability/fingerprints/recognition never
    # do (the two-state law lives in the leaf, not on the wire).
    assert _profile_meta(P.get("superpowers")) == {
        "id": "superpowers", "display_name": "Superpowers"}
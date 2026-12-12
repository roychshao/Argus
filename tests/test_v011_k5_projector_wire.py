"""v0.0.11 knife K5 — the §4c wire field `steps.reserved_groups`
(ADDITIVE + DARK) + the §4a view_hints ACTIVATION at the register door
(docs/architecture/profile-specification-v1.md §4a/§4c / §9-K5; Roy
12/12 pre-authorization §10-B「簽可即 RE-PIN」).

The knife laws this file enforces:

  * §4c WIRE-ADDITIVE — ONE new OPTIONAL read key on the steps face:
    `steps.reserved_groups` projects the profile's DECLARED reserved
    descriptor group labels (the frontend literal groups moved to the
    profile side; the backend steps.py reserved names stay the runtime
    mirror — zero-diff redline);
  * DARK (paramount) — with NO profile declaring reserved_groups, the
    key is ABSENT and the wire bytes are UNCHANGED: the golden digest
    pin (``1f41b393…``) stays byte-equal (the subprocess harness leg
    below); in-process the built-in v1 profiles (superpowers /
    hermes-kanban declare NO reserved_groups), unrecognized runs and
    on-disk-but-unloaded profile files all keep the per-key gate
    CLOSED;
  * §4a ACTIVATION — MetaBlock.view_hints is no longer a zero-consumer
    dead field: the CLOSED vocabulary (lane_by/layout/tone/emphasize,
    roster :469) is enforced at the door from the SINGLE source
    (validate()/FIELD_DOMAINS — argus/profiles/domains.py); table rows
    are the declared form, the loose scalar row is the RETIRED v1
    placeholder (tolerated in v1 files per the pure-extension law, RED
    in v2 files); emphasize entries are node pointers under the L1 law;
  * NO GATE LOGIC (Roy 12/12) — neither new face carries stability /
    fingerprint / recognition / promotion data; profile_meta (K4) stays
    the minimal id+display-prose set;
  * §12 TUPLE LAW — the wire is JSON/list, never Python tuples: the
    frozen profile slots project to plain lists at the ONE conversion
    site (_json_native).

RE-PIN (the H4 precedent, 雙側等值證明 — schema-side valid additive
extension + runtime-side dark/unchanged):
  * the openapi full-file pin re-pins INSIDE
    tests/test_storage_migration_v006.py (its own commit, per the
    update-owner protocol in that file's header);
  * NO new component: `reserved_groups` is an inline string array on
    the already-excluded RunDetail's steps object — the aggregate
    roster does NOT grow and FROZEN_AGGREGATE_SHA256 is NOT re-pinned;
  * the property-roster pin APPENDS (the steps object's property set in
    tests/test_contracts.py);
  * the runtime side stays dark — the golden digest leg below.
  ``test_rep_in_double_side_equivalence`` computes BOTH sides
  (BASE/current minus roster) exactly like the H4 knife: 逐位相同 =
  羅之外零漂.

Registration hygiene mirrors the M1/M2/K2/K3/K4 suites: every
registration is torn down (clean_table + carrier unregister).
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
from argus.backend.query import _reserved_groups
from argus.backend.storage import Store
from argus.backend.sse import EventBus
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]

#: the committed wire-golden pin the dark leg must reproduce byte-for-byte
#: (§9-K3/K4/K5 dark law; docs/evidence/v0104-profilespec/golden-run).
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
             ts=None, runtime="k5-carrier"):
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


# ------------------------------------------------------- the v2 test profile --

#: A roster-conforming v2 profile declaring BOTH K5 faces: the workflow
#: graph (K4 face, rides) + reserved_groups/view_hints (the §4c/§4a
#: declaration faces). Passes validate()/L1-L10 at the door.
NODES = ({"id": "design", "label": "Design"},
         {"id": "implement"},
         {"id": "finish"})
EDGES = ({"from": "design", "to": "implement", "kind": "sequential"},
         {"from": "implement", "to": "finish", "kind": "sequential"})


def _v2_profile(pid="k5-probe", **meta_kw):
    meta_kw.setdefault("stability", "stable")
    meta_kw.setdefault("display_name", "K5 Probe")
    meta_kw.setdefault("description", "K5 投影器觀測面探針 — 最小 v2 profile。")
    meta_kw.setdefault("reserved_groups", ("bootstrap", "meta"))
    meta_kw.setdefault("view_hints", (
        {"lane_by": "worker", "layout": "dag", "tone": "ok-first",
         "emphasize": ["design", "finish"]},))
    return P.Profile(
        meta=P.MetaBlock(version=2, id=pid, **meta_kw),
        workflow=P.WorkflowBlock(version=2, nodes=NODES, edges=EDGES))


def _carrier(pid, prof, runtime_id):
    """The runtime carrier: fingerprint (methodology resolution) + the v1
    workflow descriptor (the steps gate) + the profile slice (the K4/K5
    gates) — all three land through the SAME register() door."""
    return registry.RuntimeSpec(
        runtime_id=runtime_id,
        canonicalize=lambda raw: [],
        read=None,
        row_order=lambda raw: (0, 0.0, ""),
        warn=lambda m: None,
        fingerprints={pid: re.compile(pid + r":[a-z]+")},
        workflows={pid: {"plan": "design", "build": "implement"}},
        profiles={pid: prof},
        reader_hint="test_v011_k5 (synthetic, evidence-only)")


def _run_with(client, run_id, marker_skill):
    """Ingest one minimal run whose raw twin carries the fingerprint
    marker (methodology resolves at the ingest scan)."""
    evs = [
        mk_event(run=run_id, seq=0, kind="run_started",
                 payload={"title": f"{run_id} rail"},
                 ts="2026-12-12T00:00:00+00:00"),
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


# ============================== 1. positive — declared == on the wire ==


def test_declared_reserved_groups_open_the_key_on_the_wire(client,
                                                           clean_table):
    """(a) WITH a profile declaring meta.reserved_groups: the key rides
    INSIDE steps (the rail's data home) with the declared group names —
    and the whole detail validates against the amended schema."""
    prof = _v2_profile()
    registry.register(_carrier("k5-probe", prof, "k5-carrier"))
    try:
        _run_with(client, "k5run", "k5-probe:design")
        detail = client.get("/api/v1/runs/k5run").json()
        validate("RunDetail", detail)
        assert detail["methodology"] == "k5-probe"
        assert "steps" in detail
        # §12 tuple law + verbatim restatement (declaration fidelity)
        assert detail["steps"]["reserved_groups"] == ["bootstrap", "meta"]
        # the K4 faces keep riding (graph + minimal profile_meta)
        assert "graph" in detail["steps"]
        assert detail["profile_meta"]["id"] == "k5-probe"
    finally:
        registry.unregister("k5-carrier")


def test_reserved_groups_projection_is_json_native(client, clean_table):
    """§12 tuple law: the frozen slot (tuple) never rides the wire as a
    Python tuple — _json_native emits a plain list (json round-trips)."""
    prof = _v2_profile()
    registry.register(_carrier("k5-probe", prof, "k5-carrier"))
    try:
        _run_with(client, "k5run", "k5-probe:design")
        detail = client.get("/api/v1/runs/k5run").json()
        rg = detail["steps"]["reserved_groups"]
        assert isinstance(rg, list) and not isinstance(rg, tuple)
        json.dumps(detail)                    # no TypeError: JSON-native
    finally:
        registry.unregister("k5-carrier")


def test_reserved_groups_dropped_without_a_steps_face(client, clean_table):
    """The K4 carrier law carried: no descriptor -> no steps -> no
    carrier. A run whose methodology resolves to a profile declaring
    reserved_groups, but WITHOUT a descriptor workflow (the steps gate
    CLOSED), projects NO steps face — and the composed K5 gate drops
    the key (never invented on a face that does not exist)."""
    prof = _v2_profile(pid="k5-nosteps")
    carrier = registry.RuntimeSpec(
        runtime_id="k5-nosteps-carrier",
        canonicalize=lambda raw: [],
        read=None,
        row_order=lambda raw: (0, 0.0, ""),
        warn=lambda m: None,
        fingerprints={"k5-nosteps": re.compile(r"k5-nosteps:[a-z]+")},
        # NO workflows entry -> the steps gate stays CLOSED
        profiles={"k5-nosteps": prof},
        reader_hint="test_v011_k5 (synthetic, evidence-only)")
    registry.register(carrier)
    try:
        _run_with(client, "k5nosteps", "k5-nosteps:design")
        detail = client.get("/api/v1/runs/k5nosteps").json()
        assert detail["methodology"] == "k5-nosteps"
        assert "steps" not in detail            # descriptor gate: closed
        assert "reserved_groups" not in detail.get("steps", {})
    finally:
        registry.unregister("k5-nosteps-carrier")


# ============================== 2. DARK — no declaration, bytes unchanged ==


def test_dark_builtin_v1_profile_never_opens_the_key(client):
    """(b) DARK, in-process: the built-in superpowers profile is v1 (NO
    reserved_groups slot) — the steps face rides (descriptor gate open)
    but carries NO `reserved_groups` key. The built-ins register at
    import; nothing here may change that."""
    evs = [
        mk_event(run="spw5", seq=0, kind="run_started",
                 payload={"title": "sp"}, ts="2026-05-01T00:00:00+00:00",
                 runtime="hermes"),
        mk_event(run="spw5", seq=1, kind="tool_call", runtime="hermes",
                 payload={"name": "skill_view",
                          "args_excerpt": '{"skill": "superpowers:'
                                          'brainstorming"}'},
                 ts="2026-05-01T00:00:01+00:00"),
        mk_event(run="spw5", seq=2, kind="run_status", runtime="hermes",
                 payload={"status": "done"},
                 ts="2026-05-01T00:00:02+00:00"),
    ]
    res = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert res.status_code == 200, res.text
    detail = client.get("/api/v1/runs/spw5").json()
    assert detail["methodology"] == "superpowers"
    assert "steps" in detail                  # descriptor gate: open (v1)
    assert "reserved_groups" not in detail["steps"]   # K5 key: CLOSED
    validate("RunDetail", detail)


def test_dark_unrecognized_run_never_opens_the_key(client):
    """DARK: a run with no fingerprint hit (methodology unrecognized)
    resolves to NO profile — the key stays absent."""
    evs = [mk_event(run="plain5", seq=0, kind="run_started",
                    payload={"title": "plain"},
                    ts="2026-05-01T00:00:00+00:00", runtime="hermes")]
    res = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert res.status_code == 200, res.text
    detail = client.get("/api/v1/runs/plain5").json()
    assert detail["methodology"] == "unrecognized"
    assert "steps" not in detail              # pre-existing gate unchanged


def test_dark_profile_file_on_disk_never_opens_the_key(client, tmp_path,
                                                       monkeypatch):
    """DARK, the K3/K4 discipline carried: the read plane NEVER loads
    profile FILES — a .toml declaring reserved_groups sitting in
    $ARGUS_DATA/profiles (unloaded, unregistered) changes NOTHING on
    the wire. The gate reads the LIVE registration table only."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data2"))
    profiles_dir = tmp_path / "data2" / "profiles"
    profiles_dir.mkdir(parents=True)
    (profiles_dir / "k5-probe.toml").write_text(
        "[meta]\nversion = 2\nid = \"k5-probe\"\nstability = \"stable\"\n"
        "reserved_groups = [\"bootstrap\", \"meta\"]\n"
        "[workflow]\nversion = 2\n", encoding="utf-8")
    evs = [mk_event(run="plain6", seq=0, kind="run_started",
                    payload={"title": "p6"},
                    ts="2026-05-01T00:00:00+00:00", runtime="hermes")]
    res = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert res.status_code == 200, res.text
    detail = client.get("/api/v1/runs/plain6").json()
    assert "steps" not in detail
    assert P.get("k5-probe") is None          # file present != registered


def test_dark_proof_golden_digest_byte_equal(tmp_path):
    """(b) DARK, the byte leg: with NO v2 profile loaded (the profiles
    dir EMPTY — §5 precedent), the wire golden digest is byte-equal to
    the committed pin. K5 adds one read key behind a declaration gate
    the built-in v1 profiles never open, so the golden (1f41b393…) is
    UNCHANGED — proven by re-running the golden harness in a fresh
    process (isolation: the harness mutates the global runtime
    registry)."""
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
        " — K5 must be DARK (no declaration == current wire bytes)")


# ====================== 3. §4a ACTIVATION — the door closes the vocabulary ==


def test_view_hints_declared_table_form_passes_the_door(clean_table):
    """The activated declared form: table rows with closed keys, every
    value inside the CLOSED vocabulary (domains.py single source),
    emphasize entries are declared node ids (L1)."""
    prof = _v2_profile(pid="k5-hints-ok")
    P.validate(prof)                          # raises on any defect
    assert prof.meta.view_hints[0]["layout"] == "dag"


def test_view_hints_off_vocabulary_values_are_red(clean_table):
    """The activation closed the vocabulary: lane_by/layout/tone values
    outside domains.py are RED at the door (single source — the
    frontend never re-types them)."""
    for field, bad in (("lane_by", "manager"), ("layout", "grid"),
                       ("tone", "speed-first")):
        prof = _v2_profile(pid="k5-hints-bad",
                           view_hints=({field: bad},))
        with pytest.raises(ValueError, match=field):
            P.validate(prof)


def test_view_hints_unknown_keys_are_red(clean_table):
    """Closed keys: a row slot outside the roster is RED (L9
    declaration-binary face — no weight/probability/confidence key can
    ever land)."""
    prof = _v2_profile(pid="k5-hints-unknown",
                       view_hints=({"zoom": 3},))
    with pytest.raises(ValueError, match="unknown slot"):
        P.validate(prof)


def test_view_hints_emphasize_cap_is_red(clean_table):
    """roster :469: emphasize 各≤16 項 — the 17th entry is RED."""
    prof = _v2_profile(
        pid="k5-hints-cap",
        view_hints=({"emphasize": tuple(f"n{i}" for i in range(17))},))
    with pytest.raises(ValueError, match="16"):
        P.validate(prof)


def test_view_hints_emphasize_dangling_pointer_is_red(clean_table):
    """L1.name law (K5 activation): an emphasize entry that is not a
    declared node id is RED (the pointer must resolve)."""
    prof = _v2_profile(pid="k5-hints-dangle",
                       view_hints=({"emphasize": ["no-such-node"]},))
    with pytest.raises(ValueError, match="emphasize"):
        P.validate(prof)


def test_view_hints_loose_scalar_row_v2_is_red_v1_tolerated(clean_table):
    """The pure-extension law: the loose scalar row is the RETIRED v1
    placeholder — tolerated in a v1 file (the M1 fixture shape stays
    green), RED in a v2 file (the activated form is the table)."""
    v1 = P.Profile(meta=P.MetaBlock(version=1, id="k5-v1-loose",
                                    stability="stable",
                                    view_hints=("rail",)))
    P.validate(v1)                            # tolerated: v1 placeholder
    v2 = _v2_profile(pid="k5-v2-loose", view_hints=("dag",))
    with pytest.raises(ValueError, match="tables with closed keys"):
        P.validate(v2)


def test_reserved_groups_name_domain_is_red(clean_table):
    """The reserved_groups name domain (domains.py single source): a
    label outside the group-name lexeme is RED at the door."""
    for bad in (("Bootstrap",), ("boo king",), ("",), ("9lives",)):
        prof = _v2_profile(pid="k5-rg-bad", reserved_groups=bad)
        with pytest.raises(ValueError, match="reserved_groups"):
            P.validate(prof)


# ====================== 4. the constraint legs (Roy 12/12, no gate logic) ==


def test_no_lifecycle_or_identity_data_on_the_new_faces():
    """reserved_groups is a pure declaration face: the projected value
    is the declared group-name list ONLY — NO stability / fingerprint /
    recognition / promotion data ever rides it (the identity plane is
    phased out — K1 cut; profile_meta stays the K4 minimal set)."""
    cand = _v2_profile(pid="k5-cand", stability="candidate",
                       display_name=None, description=None)
    rg = _reserved_groups(cand)
    assert rg == ["bootstrap", "meta"]        # names only, JSON-native
    for forbidden in ("stability", "fingerprints", "recognition",
                      "promotion", "candidate", "labels"):
        assert forbidden not in rg
    assert all(isinstance(x, str) for x in rg)


def test_projection_carries_no_second_value_domain_table():
    """SINGLE SOURCE: the K5 projection re-states the declared slot —
    it builds NO value-domain/vocabulary table of its own (the §4a
    closed vocabulary lives in validate()/FIELD_DOMAINS, argus/
    profiles/domains.py; the wire restates open strings + description
    pointers, never a second table)."""
    src = (ROOT / "argus" / "backend" / "query.py").read_text(
        encoding="utf-8")
    for token in ("FIELD_DOMAINS", "NODE_KINDS", "EDGE_KINDS",
                  "ON_VALUES", "REQUIREDNESS",
                  # K5 §4a vocabulary tokens — none may be re-typed here
                  "ok-first", "risk-first", "lane_by", "LANE_BY_VALUES",
                  "LAYOUT_VALUES", "TONE_VALUES", "EMPHASIZE_MAX"):
        assert token not in src, token


# ============================== 5. RE-PIN (H4 precedent) ==


def test_schema_side_additive_rep_in():
    """(c) RE-PIN, schema side: the openapi amendment is a VALID
    ADDITIVE extension — every required list byte-identical, the new
    key OPTIONAL, inline (NO new component: the aggregate roster does
    not grow), and nothing pre-existing moves."""
    rd = Schemas["RunDetail"]
    # (i) required list BYTE-IDENTICAL vs BASE (nothing newly required)
    assert rd["required"] == ["run_id", "title", "started", "methodology",
                              "stages"]
    assert rd["additionalProperties"] is False
    # (ii) steps.reserved_groups: OPTIONAL key inside the steps object;
    # the steps required list stays the frozen two (property-roster pin
    # appended in test_contracts.py per §4c)
    steps = rd["properties"]["steps"]
    assert set(steps["required"]) == {"phases", "order_notes"}
    assert "reserved_groups" in steps["properties"]
    rg = steps["properties"]["reserved_groups"]
    assert rg["type"] == "array"
    assert rg["items"] == {"type": "string"}
    assert "enum" not in rg["items"]          # open strings: single source
    # (iii) NO new component: the K5 edit adds no schema def (the
    # aggregate roster is untouched by this knife)
    assert "ReservedGroups" not in Schemas


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="git-history sentinel needs a .git checkout")
def test_rep_in_double_side_equivalence():
    """(c) RE-PIN, the H4 precedent PROPER: 雙側等值證明 — the frozen
    aggregate computed from the BASE tree (minus the roster) and from
    the current tree (minus the roster) are 逐位相同 = 羅之外零漂. The
    K5 openapi edit is additive-only: an OPTIONAL inline key on the
    already-excluded RunDetail — NO new component, so the roster does
    NOT grow and the aggregate digest is NOT re-pinned."""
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
        # v0.0.11 K4: the additive defs — absent at BASE, roster'd:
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
        "current-minus-roster != the frozen aggregate pin — the K5 "
        "openapi edit must be additive-only (OPTIONAL inline key on the "
        "excluded RunDetail; NO new component)")


def test_runtime_side_dark_new_key_absent_from_every_builtin_run():
    """(c) RE-PIN, runtime side: over the WHOLE live profile table (the
    built-in v1 pair), NO profile declares reserved_groups — the dark
    half of the equivalence at the unit level (the byte half is the
    golden harness leg above)."""
    for pid in ("superpowers", "hermes-kanban"):
        prof = P.get(pid)
        assert prof is not None               # built-ins registered
        assert _reserved_groups(prof) is None  # v1: nothing declared

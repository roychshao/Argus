"""Contract tests for the Argus HTTP surface (v0.0.2 slice 2, Task 3).

Three families, per the plan brief:
  (a) single-file lints — OpenAPI 3.1.*, zero external $refs (Review Focus 4),
      snake_case required-field discipline, and the storage-policy §1
      raw_ref grammar over every canonical event example (carried fix from
      Task 2 review);
  (b) ingest examples — contracts/examples/ingest-*.json validated against
      IngestRequest/IngestResponse, including the oversized negative batch
      (Review Focus 5: missing-id / over-cap / duplicate-id inputs);
  (c) paths — every response code points at a defined component, every
      4xx/5xx response is exactly ErrorEnvelope (turning the so-far
      unreferenced schema into a live reference), pinned path roster.

Run-summary/detail shapes are cross-checked against argus/trace.py live
code, not against hardcoded dicts, so schema<->code drift fails here too.

Dev-only deps (PyYAML + jsonschema) — tests/ only, never argus/**.
"""
import hashlib
import json
import re
from pathlib import Path

import jsonschema
import pytest
import yaml
from argus.backend.ingest import ingest_events
from argus.backend.query import run_detail
from argus.backend.storage import Store
from argus.events import new_event_id
from argus.trace import Run, Stage, ToolCall, Worker

ROOT = Path(__file__).resolve().parents[1]
OPENAPI_PATH = ROOT / "contracts" / "argus.openapi.yaml"
EXAMPLES_DIR = ROOT / "contracts" / "examples"
CONTRACT_MD = ROOT / "contracts" / "integration-contract.md"

DOC = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
Schemas = DOC["components"]["schemas"]
Paths = DOC.get("paths") or {}
UUID7_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


def load_example(fname: str) -> dict:
    return json.loads((EXAMPLES_DIR / fname).read_text(encoding="utf-8"))


def validator(name: str) -> jsonschema.Draft202012Validator:
    schema = {"$ref": f"#/components/schemas/{name}", "components": DOC["components"]}
    return jsonschema.Draft202012Validator(schema)


def error_text(error: jsonschema.ValidationError) -> str:
    return f"{error.json_path}: {error.message} [validator={error.validator}]"


def walk(node, key="$"):
    """Yield (jsonpath, dict) for every mapping in a parsed doc."""
    if isinstance(node, dict):
        yield key, node
        for k, v in node.items():
            yield from walk(v, f"{key}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{key}/{i}")


# ------------------------------------------------------------------ (a) lints

def test_openapi_version_is_31x():
    assert str(DOC["openapi"]).startswith("3.1."), DOC["openapi"]


def test_no_external_refs():
    """Roy single-file ruling: every $ref is a '#/...' fragment (Review Focus 4)."""
    for _, node in walk(DOC):
        for k, v in node.items():
            if k == "$ref":
                assert isinstance(v, str) and v.startswith("#/"), f"external $ref: {v!r}"
    raw = OPENAPI_PATH.read_text(encoding="utf-8")
    for ref in re.findall(r"\$ref:\s*['\"]?([^'\"\s#]+)", raw):
        pytest.fail(f"raw-text $ref without '#/' fragment root: {ref!r}")


def test_all_required_field_names_snake_case():
    for _, node in walk({"schemas": Schemas, "paths": Paths}):
        if "required" in node and isinstance(node["required"], list):
            for name in node["required"]:
                assert re.match(r"^[a-z][a-z0-9_]*$", name), f"non-snake_case required field: {name!r}"


# -- storage-policy §1 grammar (carried fix from Task 2 review) --------------

def iter_example_events(fname):
    payload = load_example(fname)
    if isinstance(payload, dict) and "events" in payload:
        return payload["origin"], payload["events"]
    return "live", [payload]  # bare CanonicalEvent example == live traffic


CANON_EVENT_EXAMPLES = sorted(
    p.name for p in EXAMPLES_DIR.glob("valid-*.json")
) + sorted(
    p.name for p in EXAMPLES_DIR.glob("ingest-request-*.json")
)


@pytest.mark.parametrize("fname", CANON_EVENT_EXAMPLES)
def test_example_raw_ref_grammar(fname):
    """source.raw_ref == 'raw://' + dataset_id + '/' + event_id (storage-policy §1).

    dataset_id is the constant 'live' for origin=live and an importer-minted
    UUIDv7 for origin=historical_import (§2).
    """
    origin, events = iter_example_events(fname)
    for ev in events:
        if "source" not in ev or "event_id" not in ev:
            continue  # deliberately-invalid negative examples are not pinned here
        raw_ref = ev["source"]["raw_ref"]
        assert raw_ref.startswith("raw://"), f"{fname}: {raw_ref!r}"
        dataset_id, sep, last = raw_ref[len("raw://"):].rpartition("/")
        assert sep, f"{fname}: raw_ref {raw_ref!r} is not raw://<dataset_id>/<event_id>"
        assert last == ev["event_id"], (
            f"{fname}: raw_ref last segment {last!r} != event_id {ev['event_id']!r} "
            "(canonical/raw must pair by the SAME uuid — storage-policy §1)"
        )
        if origin == "live":
            assert dataset_id == "live", f"{fname}: live raw_ref must use dataset_id 'live', got {dataset_id!r}"
        else:
            assert UUID7_RE.match(dataset_id), (
                f"{fname}: historical_import dataset_id must be an importer-minted UUIDv7, got {dataset_id!r}"
            )


# ------------------------------------------------------------------ (b) paths

PINNED_OPS = {
    "/ingest": "post",
    "/api/v1/instance": "get",
    "/api/v1/runs": "get",
    "/api/v1/runs/{run_id}": "get",
    "/api/v1/runs/{run_id}/events": "get",
    "/api/v1/stream": "get",
    "/api/v1/runs/{run_id}/interpretation": "get",
    # v0.0.4 T3 ADDITIVE amendment (OWNER approved 2026-12-01 — the stats
    # card and its carrier endpoint): the roster grows by exactly this one
    # path, same tolerance as the T6a precedent added interpretation. Every
    # OTHER path/method stays frozen; this diff must stay one line.
    "/api/v1/stats": "get",
}
HTTP_METHODS = {"get", "put", "post", "delete", "patch", "head", "options", "trace"}


def test_path_roster_is_pinned():
    assert set(Paths) == set(PINNED_OPS), "Task 5/6 reference this roster — no additions"
    for path, method in PINNED_OPS.items():
        assert method in Paths[path], f"{method.upper()} {path} missing"
        extras = set(Paths[path]) - HTTP_METHODS - {method}
        assert not extras, f"{path} has unpinned extra methods: {extras}"


def test_sse_defined_with_caps_negotiation():
    """v0.0.2.1 (ADR-0004): SSE is defined; capabilities negotiate, not pin.

    Carried fix from test_no_sse_path_this_version, whose v0.0.2 world had
    no /api/v1/stream and a const-false live_stream reserved flag."""
    assert "/api/v1/stream" in Paths
    caps = Schemas["InstanceInfo"]["properties"]["capabilities"]["properties"]
    live = caps["live_stream"]
    assert live["type"] == "boolean"
    assert "const" not in live, "live_stream must report actual capability, not a pinned const"
    assert "contract_version" in caps


def responses_of(path, method):
    return Paths[path][method]["responses"]


def schema_of(resp: dict) -> dict:
    return resp["content"]["application/json"]["schema"]


def ref_name(schema: dict) -> str:
    assert "$ref" in schema, f"response schema must be a plain $ref, got {list(schema)}"
    m = re.fullmatch(r"#/components/schemas/(\w+)", schema["$ref"])
    assert m, f"bad ref {schema['$ref']!r}"
    assert m.group(1) in Schemas, f"ref to undefined component {m.group(1)}"
    return m.group(1)


def test_every_response_ref_is_defined_and_errors_are_envelopes():
    for path, item in Paths.items():
        for method, op in item.items():
            for code, resp in op["responses"].items():
                assert "content" in resp, f"{path}:{code}"
                if "application/json" not in resp["content"]:
                    # SSE carries text/event-stream frames (StreamEvent schema), not JSON
                    # (Task 1 review M1 carried): only 2xx may carry the stream —
                    # an error response must stay an application/json ErrorEnvelope.
                    assert code[0] == "2", f"{path}:{code}: non-2xx must be JSON ErrorEnvelope"
                    assert set(resp["content"]) == {"text/event-stream"}, f"{path}:{code}"
                    ref_name(resp["content"]["text/event-stream"]["schema"])
                    continue
                name = ref_name(schema_of(resp))
                if code[0] in "45":
                    assert name == "ErrorEnvelope", f"{path} {method} {code} must be ErrorEnvelope, got {name}"


EXPECTED_OK_REFS = {
    ("/ingest", "post"): "IngestResponse",
    ("/api/v1/instance", "get"): "InstanceInfo",
    ("/api/v1/runs", "get"): "RunListPage",
    ("/api/v1/runs/{run_id}", "get"): "RunDetail",
    ("/api/v1/runs/{run_id}/events", "get"): "EventPage",
    ("/api/v1/stats", "get"): "StatsResponse",   # v0.0.4 additive amendment
}


def test_ok_refs_point_at_plan_pin_schemas():
    for (path, method), want in EXPECTED_OK_REFS.items():
        assert ref_name(schema_of(responses_of(path, method)["200"])) == want


def test_error_envelope_reference_is_real():
    """Task 1 left ErrorEnvelope unreferenced; paths must make the ref real."""
    refs = json.dumps(Paths)
    assert "ErrorEnvelope" in refs
    assert any(code in ("404",) for path_item in Paths.values()
               for op in path_item.values() for code in op["responses"])


def test_unknown_run_gets_404():
    assert "404" in responses_of("/api/v1/runs/{run_id}", "get")
    assert "404" in responses_of("/api/v1/runs/{run_id}/events", "get")


def test_ingest_batch_caps_encoded():
    events = Schemas["IngestRequest"]["properties"]["events"]
    assert events["maxItems"] == 500
    codes = responses_of("/ingest", "post")
    assert "413" in codes
    assert ref_name(schema_of(codes["413"])) == "ErrorEnvelope"
    assert "batch-too-large" in json.dumps(codes["413"])
    assert "4 MB" in json.dumps(codes["413"]) + json.dumps(Schemas["IngestRequest"])


def test_ingest_event_id_absence_documented():
    """Pin: event_id may be absent on /ingest -> ingestion mints UUIDv7.
    CanonicalEvent stays required (component roster frozen), so the rule must
    be carried in descriptions on both the schema and the operation."""
    blob = json.dumps(Schemas["IngestRequest"]) + json.dumps(Paths["/ingest"])
    assert "absent" in blob.lower()
    assert "UUIDv7" in blob


def test_id_conflict_in_results_semantics():
    """Per-event duplicate/rejected lives in the 200 IngestResponse, not in HTTP codes."""
    assert "409" not in responses_of("/ingest", "post")
    assert "id-conflict" in str(Schemas["IngestResponse"])


def test_runs_query_params_pinned():
    params = {p["name"]: p for p in Paths["/api/v1/runs"]["get"]["parameters"]}
    assert set(params) == {"runtime", "methodology", "status", "limit", "cursor"}
    assert all(p["required"] is False for p in params.values())
    limit = params["limit"]["schema"]
    assert limit["default"] == 25 and limit["maximum"] == 100


def test_events_query_params_pinned():
    params = {p["name"]: p for p in Paths["/api/v1/runs/{run_id}/events"]["get"]["parameters"]}
    assert set(params) == {"run_id", "after_seq", "limit"}
    assert params["run_id"]["in"] == "path"
    assert params["after_seq"]["schema"]["minimum"] == 0


# ---------------------------------------------------- (b') query schemas vs trace.py

def test_query_component_roster_exists():
    for name in ("RunSummary", "RunListPage", "RunDetail", "EventPage", "InstanceInfo"):
        assert name in Schemas, f"missing component {name}"


def test_run_summary_matches_summary_row_shape():
    row = Run("s").summary_row()
    props = set(Schemas["RunSummary"]["properties"])
    # DOCUMENTED ADDITIVE DIFFERENCES (contract amendments): backend-only
    # RunSummary.runtime (2026-12-01, Roy) and — v0.0.8 R3b (owner ruling
    # B, ledger 12/05) — backend-only RunSummary.duration_ms (the ONE
    # run-duration law, query._run_duration_ms; trace.py summary_row, the
    # frozen plugin path, carries NEITHER). ANY other drift fails this
    # exact-equality assert.
    assert props == ((set(row) - {"session_id"})
                     | {"run_id", "dev_activity", "runtime", "duration_ms"})
    # dev_activity, runtime and duration_ms are the optional additions —
    # everything else stays required (NONE of the three is in required —
    # wire-compat additive)
    assert set(Schemas["RunSummary"]["required"]) == props - {
        "dev_activity", "runtime", "duration_ms"}
    status = Schemas["RunSummary"]["properties"]["status"]
    assert status["enum"] == ["done", "failed", "running", "unknown"]  # trace.py 4-value, not EventStatus


def test_run_detail_matches_run_to_dict_shape():
    props = Schemas["RunDetail"]["properties"]
    # ONE documented ADDITIVE difference (AMENDMENT 2026-12-02, v0.0.6,
    # OWNER-approved; semantic-pipeline §10-§11): the three optional READ
    # keys recognition/steps/verification_hints join the trace.py mirror.
    # v0.0.7 T2 (AMENDMENT 2026-12-03, R7 OWNER-approved, design §3.3):
    # the optional READ key `artifacts` joins them.
    # v0.0.7.1 T2 (AMENDMENT 2026-12-03b, OWNER-approved, design C1/C7,
    # ruling R9): the optional READ key `verifications` joins them.
    # v0.0.7.1 T3 (AMENDMENT 2026-12-03c, OWNER-approved, design C3/R11,
    # rulings R14'/R15): the optional READ key `relations` joins them.
    # ANY other drift still fails this exact-equality assert.
    # v0.0.8.1 T1 (AMENDMENT 2026-12-05, OWNER-approved additive; design
    # 2026-12-05-argus-v0081 §2.3): the optional READ key `sdd_evidence`
    # joins them — required list STILL unchanged (R7).
    # v0.0.9 H1 (AMENDMENT 2026-12-06, OWNER-approved additive per the
    # 12/06 instruction §2 + design §0): the optional READ key `tasks`
    # joins them (read-time task-hierarchy projection, semantic-pipeline
    # §16) — required list STILL unchanged (R7).
    # v0.0.9 K1 (AMENDMENT 2026-12-06, OWNER-approved additive per the
    # 12/06 instruction §3 + design §0 Rework row): the optional READ
    # key `rework` joins them (read-time rework attempt-sequence
    # projection, semantic-pipeline §17) — required list STILL
    # unchanged (R7).
    # v0.0.11 K4 (AMENDMENT 2026-12-12, OWNER-pre-authorized additive
    # per the Profile-Spec §10-B「簽可即 RE-PIN」+ design §6-E3): the
    # optional READ key `profile_meta` joins them (the minimal
    # UI-projection set — DARK: absent unless the run's profile
    # DECLARES the v2 workflow graph) — required list STILL unchanged
    # (R7).
    assert set(props) == ((set(Run("s").to_dict()) - {"session_id"})
                          | {"run_id", "dev_activity", "recognition",
                             "steps", "verification_hints", "artifacts",
                             "verifications", "relations", "sdd_evidence",
                             "tasks", "rework", "profile_meta"})
    stage = props["stages"]["items"]
    assert set(stage["properties"]) == set(Stage().to_dict())
    worker = stage["properties"]["worker"]
    worker_props = (worker.get("items") or worker)["properties"]
    assert set(worker_props) == set(Worker().to_dict())
    tool = worker_props["tools"]["items"]
    assert set(tool["properties"]) == set(ToolCall(name="x", ok=True).to_dict())


def test_list_page_shapes():
    page = Schemas["RunListPage"]
    assert set(page["required"]) == {"items", "next_cursor"}
    assert page["properties"]["items"]["items"]["$ref"] == "#/components/schemas/RunSummary"
    assert "null" in str(page["properties"]["next_cursor"]["type"])
    ev = Schemas["EventPage"]
    assert set(ev["required"]) == {"items", "next_after_seq"}
    assert ev["properties"]["items"]["items"]["$ref"] == "#/components/schemas/CanonicalEvent"


def test_instance_info_shape():
    info = Schemas["InstanceInfo"]
    assert set(info["required"]) == {"name", "version", "api_version", "dataset_ids", "capabilities"}
    assert info["properties"]["dataset_ids"]["items"]["type"] == "string"
    caps = info["properties"]["capabilities"]
    assert set(caps["required"]) == {"live_stream"}
    assert caps["properties"]["live_stream"]["type"] == "boolean"


# ------------------------------------------------- v0.0.2.1 semantic-pipeline face

def test_methodology_projection_is_open_string():
    """ADR-0003 §1: relaxation only — the closed [superpowers, unrecognized]
    enum is removed from both projections; value space = adapter ids ∪ unrecognized
    (contracts/semantic-pipeline.md §Resolution)."""
    for name in ("RunSummary", "RunDetail"):
        m = Schemas[name]["properties"]["methodology"]
        assert m["type"] == "string", name
        assert "enum" not in m, f"{name}.methodology must not re-close the enum"


def test_interpretation_endpoint_pins_current_history_wrapper():
    resp = responses_of("/api/v1/runs/{run_id}/interpretation", "get")
    assert "404" in resp
    assert ref_name(schema_of(resp["200"])) == "InterpretationResponse"
    wrapper = Schemas["InterpretationResponse"]
    assert set(wrapper["required"]) == {"current", "history"}
    record_ref = "#/components/schemas/InterpretationRecord"
    assert wrapper["properties"]["history"]["items"]["$ref"] == record_ref
    assert {"$ref": record_ref} in wrapper["properties"]["current"]["oneOf"]
    assert {"type": "null"} in wrapper["properties"]["current"]["oneOf"]


def test_interpretation_record_field_table_matches_semantic_pipeline():
    """semantic-pipeline.md §Record is the field table — the schema mirrors it exactly."""
    rec = Schemas["InterpretationRecord"]
    # §Record table + AMENDMENT 2026-12-02 (§10 Recognition): recognition
    # joins as the ONE optional key -- required stays the 8-field roster.
    assert set(rec["properties"]) == {
        "interpretation_id", "run_id", "methodology", "dev_activity",
        "evidence", "supersedes", "produced_by", "created_at",
        "recognition",
    }
    assert set(rec["required"]) == set(rec["properties"]) - {"recognition"}
    ev = rec["properties"]["evidence"]["items"]
    assert ev["properties"]["type"]["enum"] == ["fingerprint", "declared"]  # ADR-0002, no third kind


# ------------------------------------------------------------- (c) ingest examples

VALID_REQUEST_EXAMPLES = [
    "ingest-request-live.json",
    "ingest-request-historical.json",
    "ingest-request-conflicting.json",
]
VALID_RESPONSE_EXAMPLES = [
    "ingest-response-accepted.json",
    "ingest-response-id-conflict.json",
]


@pytest.mark.parametrize("fname", VALID_REQUEST_EXAMPLES)
def test_request_examples_validate(fname):
    errors = list(validator("IngestRequest").iter_errors(load_example(fname)))
    assert not errors, "; ".join(map(error_text, errors))


@pytest.mark.parametrize("fname", VALID_RESPONSE_EXAMPLES)
def test_response_examples_validate(fname):
    errors = list(validator("IngestResponse").iter_errors(load_example(fname)))
    assert not errors, "; ".join(map(error_text, errors))


def test_oversized_request_example_is_rejected():
    """Review Focus 5 negative: a 501-event batch must fail the maxItems cap."""
    batch = load_example("ingest-request-oversized.json")
    assert len(batch["events"]) == 501
    errors = list(validator("IngestRequest").iter_errors(batch))
    assert errors, "501-event batch unexpectedly validated clean"
    assert any("maxItems" in error_text(e) for e in errors)


def test_origin_layering_in_examples():
    assert load_example("ingest-request-live.json")["origin"] == "live"
    assert load_example("ingest-request-historical.json")["origin"] == "historical_import"


def test_id_conflict_example_pins_disposition_and_reason():
    resps = {r["event_id"]: r for r in load_example("ingest-response-id-conflict.json")["results"]}
    rejected = [r for r in resps.values() if r["disposition"] == "rejected"]
    assert rejected and all(r.get("reason") == "id-conflict" for r in rejected)


# --------------------------------------------------------- integration-contract.md

def test_integration_contract_exists_with_pinned_sections():
    assert CONTRACT_MD.exists(), "contracts/integration-contract.md missing"
    text = CONTRACT_MD.read_text(encoding="utf-8")
    for token in (
        "POST /ingest",
        "historical_import",
        "idempotency",
        "reliability-spec",
        "Datasource Registry",
        "batch-too-large",
        "pending",
        "500",
        "MUST",
    ):
        assert token in text, f"integration-contract.md missing required mention: {token!r}"


# ============================================================================
# v0.0.6 Task 3 — contract amendment 2026-12-02 (ledger-R5, OWNER-approved
# additive). Two faces pinned here:
#   (i)  the UNTOUCHED surface (Event Protocol + ingest + everything except
#        RunDetail/InterpretationRecord) is hash-pinned against BASE
#        7a91152 — canonical-JSON sha256;
#   (ii) the two amended schemas accept the REAL Task-2 wire outputs
#        (built in-process through the genuine ingest -> query path),
#   (iii) reject: any undeclared extra key (additionalProperties:false is
#        still ON), garbage steps content, and any drift in the required
#        lists (byte-identical vs BASE);
#   (iv) the T2 jsonschema accommodation (F-T2-R1) is GONE — source scan
#        for its two helper names anywhere in argus/ or tests/ (assembled
#        tokens below, so this banner cannot self-match).
# Dev-only deps; product code untouched by this section (conftest isolation
# applies via the module-level fixture below).
# ----------------------------------------------------------------------------

BASE = "7a91152"  # v0.0.6 T1+T2 merged; amendment text pins its hashes

AMENDED = {"RunDetail", "InterpretationRecord"}
#: v0.0.7 T2 (R7, OWNER-approved): the artifacts read-model ships TWO NEW
#: named components. They are additive — they never existed at BASE — so
#: they join the AMENDED exclusion from the frozen aggregate digest
#: WITHOUT re-pinning it: the digest still proves every PRE-EXISTING
#: component byte-identical vs BASE 7a91152 (AC-4: contracts/ diff is
#: exactly the artifacts touch — RunDetail property + these two defs).
V007_NEW_COMPONENTS = {"ArtifactEntry", "ArtifactOccurrence"}
#: v0.0.7.1 T2 (design C1/C7, ruling R9, OWNER-approved additive): the
#: Verification derivation v2 names TWO MORE new components — same
#: R7-disCIPLINE as above: additive, never existed at BASE, so they join
#: the AMENDED exclusion from the frozen aggregate digest WITHOUT
#: re-pinning it (pre-existing components stay byte-identical vs BASE).
V0071_NEW_COMPONENTS = {"VerificationRecord", "VerificationEvidence"}
#: v0.0.7.1 T3 (design C3/R11 + C9, rulings R14'/R15, OWNER-approved
#: additive): the relations/step-layer projection names TWO MORE new
#: components — same R7 discipline, same zero-re-pin aggregate.
V0071_T3_NEW_COMPONENTS = {"RelationEdge", "StepLayer"}
#: v0.0.7.1 T5 (plan §5, brief §5, OWNER-directed analytics base): the
#: StatsResponse additive amendment — SIX new OPTIONAL keys
#: (runs_with_verification / verification / rework_count /
#: tool_calls_total / avg_step_duration_ms / missing) + the AMENDED
#: description. StatsResponse EXISTED at BASE, so unlike the NEW
#: components above it needs an EXPLICIT exclusion — the exact
#: ledger-R7/R13 discipline: required list byte-identical (pinned at
#: test_stats_response_amendment_is_additive_only), base five properties
#: unchanged in shape, every addition optional. The frozen aggregate
#: still proves EVERY OTHER pre-existing component byte-identical vs
#: BASE; the StatsResponse BASE face itself is pinned by digest below.
V0071_T5_EDITED = {"StatsResponse"}
#: StatsResponse component canonical-JSON sha256 AT BASE 7a91152 (the
#: face excluded from the aggregate above — this pin proves what it was
#: before the additive touch).
BASE_STATS_RESPONSE_SHA256 = (
    "b3f8d600b503add24ab737a982ad238e38cca80e0020b24ceb00af12b96d185e")
#: canonical-JSON sha256 of the BASE-era FIVE properties alone
#: (totals/by_methodology/duration/window/synthetic_datasets) — the
#: additive law proof: those five objects are byte-frozen; only NEW
#: optional keys may join (pinned in
#: test_stats_response_amendment_is_additive_only).
BASE_STATS_FIVE_PROPS_SHA256 = (
    "c4fe5115334a3bd39724138bf868cac551dd58c20f1a60ba11e7cb252f7d69b3")
#: v0.0.8 T1 (design §4 ruling 1B — the Event Protocol moves from "zero
#: diff" to "additive-only + declared RE-PIN", see
#: tests/test_storage_migration_v006.py RE-PIN note): RunStatusPayload is
#: the first EDIT of a frozen PAYLOAD component — one OPTIONAL `usage`
#: object (eight optional sub-fields, additionalProperties false) +
#: description words. Required STAYS ["status"] (never moves), the BASE
#: two-property face is byte-frozen by the digest pin below, and the
#: events.py mirror + zero-'-'-diff proofs live in
#: tests/test_v008_usage.py. Same discipline as StatsResponse above:
#: explicit exclusion, standalone additive guard, aggregate untouched in
#: meaning (every OTHER pre-existing component still zero-diff vs BASE).
V008_T1_EDITED = {"RunStatusPayload"}
#: canonical-JSON sha256 of the RunStatusPayload PROPERTIES AT BASE
#: 7a91152 (status + end_reason only) — the additive law proof: the BASE
#: face is byte-frozen, only the optional `usage` may join it.
BASE_RUN_STATUS_PROPS_SHA256 = (
    "1436cb72ce3ebaf57981777e0cd94ed8795449518bc51dac833ac0fee107504e")
#: the full RunStatusPayload component AT BASE 7a91152 (pre-amendment
#: face — lineage: what the excluded component was before v0.0.8 T1).
BASE_RUN_STATUS_PAYLOAD_SHA256 = (
    "7fc84803014aebc581f0f3cde0a30220a9939392cc332cb45c3ff3966f4098d9")
#: v0.0.8 R3b (owner ruling B, ledger entry 12/05 — the run-list Duration
#: amendment): RunSummary is the second EDIT of a frozen face — one
#: OPTIONAL `duration_ms` integer (the ONE run-duration law shared with
#: stats_view via query._run_duration_ms; tests/test_v008_r3b_duration.py
#: proves list-vs-stats agreement AND that both faces move together under
#: a helper decoy — the anti-second-definition law). Required STAYS the
#: BASE seven (never moves), the BASE nine-property face (seven required +
#: dev_activity + runtime) is byte-frozen by the digest pins below, and
#: absence == unmeasured is pinned wire-side by test_absent_is_key_absent.
#: Same discipline as RunStatusPayload above: explicit exclusion,
#: standalone additive guard, aggregate untouched in MEANING (every OTHER
#: pre-existing component still zero-diff vs BASE — the re-pinned value is
#: recomputed FROM BASE itself minus the extended roster).
V008_R3B_EDITED = {"RunSummary"}
#: v0.0.8.1 T1 (design 2026-12-05-argus-v0081 §2.3, controller ruling
#: v0081-T1, OWNER-approved additive): the SDD evidence read-model names
#: THREE new components — same R7 discipline as the rosters above:
#: additive, never existed at BASE, join the exclusion WITHOUT
#: re-pinning the aggregate digest (the digest still proves every
#: PRE-EXISTING component zero-diff vs BASE 7a91152). The RunDetail
#: required list is untouched; the Event Protocol is untouched (pure
#: read plane — this version adds NO event kind anywhere).
V0081_T1_NEW_COMPONENTS = {"SddTaskEvidence", "SddEvidenceLine",
                           "SddScriptRun"}
#: v0.0.9 H1 (instruction 2026-12-06 §2, design 2026-12-06-argus-v009 §0,
#: OWNER-approved additive per the release instruction): the read-time
#: task-hierarchy projection names THREE new components — same R7
#: discipline: additive, never existed at BASE, join the exclusion WITHOUT
#: re-pinning the aggregate digest (the digest still proves every
#: PRE-EXISTING component zero-diff vs BASE 7a91152). RunDetail's required
#: list is untouched; the Event Protocol is untouched (pure read plane over
#: trace fields the facts already carry — semantic-pipeline §16 red line).
V009_H1_NEW_COMPONENTS = {"TaskNode", "TaskContainmentEdge",
                          "TaskEvidenceOccurrence"}
#: v0.0.9 K1 (instruction 2026-12-06 §3, design 2026-12-06-argus-v009 §0
#: Rework row, OWNER-approved additive per the release instruction): the
#: read-time rework attempt-sequence projection names THREE new
#: components — same R7 discipline: additive, never existed at BASE,
#: join the exclusion WITHOUT re-pinning the aggregate digest (the
#: digest still proves every PRE-EXISTING component zero-diff vs BASE
#: 7a91152). RunDetail's required list is untouched; the Event Protocol
#: is untouched (pure read plane over the steps/sdd/verification views
#: the fact stream already derives — semantic-pipeline §17 red line).
V009_K1_NEW_COMPONENTS = {"ReworkInstance", "ReworkAttempt", "ReworkSummary"}
#: v0.0.11 K4 (Profile-Spec §6-E3 / §9-K4, OWNER-pre-authorized additive
#: per §10-B「簽可即 RE-PIN」): the E3 wire-additive keys name FOUR new
#: components — same R7 discipline as the rosters above: additive, never
#: existed at BASE, join the exclusion WITHOUT re-pinning the aggregate
#: digest (the digest still proves every PRE-EXISTING component
#: byte-identical vs BASE 7a91152). The two new RUN-side keys
#: (RunDetail.profile_meta + the steps object's graph) ride the
#: already-excluded RunDetail — inline/or $ref, the aggregate sees
#: neither; the DARK/runtime half (golden digest 1f41b393… unchanged)
#: is pinned by tests/test_v011_k4_wire_additive.py.
V011_K4_NEW_COMPONENTS = {"ProfileMeta", "WorkflowGraph",
                          "WorkflowGraphNode", "WorkflowGraphEdge"}
#: v0.0.10.2 Knife-3 (OWNER「H4做」12/10): ToolResultPayload required-
#: relaxation edit — an approved amendment, same register discipline as
#: V008_T1_EDITED et al.: the component leaves the FROZEN set with proof
#: (its two flags below); the frozen AGGREGATE digest stays UNTOUCHED —
#: every OTHER pre-existing component must still be byte-identical vs
#: BASE (the R7 no-re-pin law).
V0102_H4_EDITED = {"ToolResultPayload"}
#: canonical-JSON sha256 of the RunSummary PROPERTIES AT BASE 7a91152
#: (the pre-amendment face — dev_activity and runtime included): the
#: additive law proof — only the OPTIONAL duration_ms may join it.
BASE_RUN_SUMMARY_PROPS_SHA256 = (
    "5cca59b2ed7c0f19fbbf099581f83d53c25d5308f399eb8d77e47084fd864bcd")
#: the full RunSummary component AT BASE 7a91152 (pre-amendment face —
#: lineage: what the excluded component was before v0.0.8 R3b).
BASE_RUN_SUMMARY_SHA256 = (
    "f2d7bbf171a996853ba8e7f72c4510167f11bb2b0b94e9bd590b9714071090e5")
EDITABLE_EXCUSE = ("ledger-R5 amendment 2026-12-02: only these two schemas "
                   "may carry additive READ keys")


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


#: sha256 over canonical-JSON of EVERY component except the two amended
#: ones (aggregate — a single byte of drift anywhere on the Event
#: Protocol/ingest/other-read surface changes this digest).
#: RE-PIN v0.0.7.1 T5 (this blade, per the update-owner protocol above):
#: StatsResponse joins the EXCLUDED roster (first EDIT of a pre-existing
#: component since the digest was minted — the additive analytics touch,
#: guarded standalone by test_stats_response_amendment_is_additive_only
#: on top of the c4fe5115 base-five digest). The re-pinned value is
#: recomputed FROM BASE 7a91152 ITSELF (components minus the full
#: exclusion roster) — so the digest keeps its "untouched BASE surface"
#: MEANING: any drift outside the exclusions still reddens. Pre-pin
#: value 47e9179f… (= the same BASE set WITHOUT the StatsResponse
#: exclusion) is preserved as the lineage marker below.
#: RE-PIN v0.0.8 T1 (this blade, per the update-owner protocol above):
#: RunStatusPayload joins the EXCLUDED roster — the first EDIT of a frozen
#: PAYLOAD component (owner ruling 1B: the Event Protocol moves to
#: additive-only + declared RE-PIN). The OPTIONAL `usage` object is the
#: only touch; required stays ["status"] and the BASE two-property face
#: is byte-frozen by BASE_RUN_STATUS_PROPS_SHA256 above, guarded
#: standalone by test_run_status_payload_amendment_is_additive_only plus
#: the RUN-face zero-diff proofs in tests/test_v008_usage.py. Re-pinned
#: value recomputed FROM BASE 7a91152 ITSELF (components minus the FULL
#: exclusion roster) — the "untouched BASE surface" MEANING is preserved:
#: any drift outside the exclusions still reddens. Pre-pin value cd7ac4f3…
#: (= the same BASE set WITHOUT the RunStatusPayload exclusion) is
#: preserved as the lineage marker below.
#: RE-PIN v0.0.8 R3b (this blade, per the update-owner protocol above):
#: RunSummary joins the EXCLUDED roster — the second EDIT of a frozen
#: READ component (owner ruling B, ledger 12/05: the run-list Duration
#: additive amendment). The OPTIONAL `duration_ms` integer is the ONLY
#: touch; required stays the BASE seven and the BASE nine-property face
#: is byte-frozen by BASE_RUN_SUMMARY_PROPS_SHA256 above, guarded
#: standalone by test_run_summary_amendment_is_additive_only; the ONE
#: derivation law (shared with stats) is pinned by
#: tests/test_v008_r3b_duration.py. Re-pinned value recomputed FROM BASE
#: 7a91152 ITSELF (components minus the FULL exclusion roster) — the
#: "untouched BASE surface" MEANING is preserved: any drift outside the
#: exclusions still reddens. Pre-pin value d83d8eff… (= the same BASE set
#: WITHOUT the RunSummary exclusion) is preserved as the marker below.
FROZEN_AGGREGATE_SHA256_BASE = (
    # RE-PIN v0.0.10.2 Knife-3 (OWNER「H4做」12/10): BASE minus the FULL
    # roster INCLUDING V0102_H4_EDITED — both sides computed as ddf7264b…
    # (proved equal at the knife: ToolResultPayload is the ONLY change in
    # the span; any further drift outside the roster still reddens).
    "ddf7264b76f01ca882cf9e04a23b42ae951484aacbbf5eb0d48508edd3364c37")
#: lineage marker: the pin this knife replaced (v0.0.8-R3b roster, i.e.
#: BASE minus roster WITHOUT the H4 exclusion).
FROZEN_AGGREGATE_SHA256_BASE_PRE_H4 = (
    "a7bf5b2e232ac438e1e330fc8e4477b820b7056893bc3caa66ae8bcedf19c703")
#: lineage marker: the v0.0.8-T1 pin (BASE minus roster WITHOUT the
#: v0.0.8-R3b RunSummary exclusion).
FROZEN_AGGREGATE_SHA256_BASE_V008_T1 = (
    "d83d8eff079f359837b40749004f98eb3b4e29266fdfb3c728eae279c1a70542")
#: lineage marker: the v0.0.7.1-T5 pin (BASE minus roster WITHOUT the
#: v0.0.8-T1 RunStatusPayload exclusion).
FROZEN_AGGREGATE_SHA256_BASE_V0071_T5 = (
    "cd7ac4f3b0a3a2ea8275e4b25781af56105031b63395fa2546b00e7428257ba6")
#: lineage marker: the v0.0.6-T3 original pin (BASE minus AMENDED only).
FROZEN_AGGREGATE_SHA256_BASE_V006 = (
    "47e9179fb1c408514773a46b7212b62d266bd3c088d0c5272eea6878f82960de")
#: per-component pins for the load-bearing trio pair (protocol + ingest
#: request/response), broken out so a failure names the culprit component.
FROZEN_COMPONENT_SHA256_BASE = {
    "CanonicalEvent": "08c5ecf7f8d0f515085cc027ee570ab9a6c2628e28437ec9ee04c580b1d669f0",
    "EventSource": "6934101973930276f033b97b7c35cce99948d344debef20cbaea5b44b0f485a7",
    "EventKind": "5e997a50f2772b3c1d6d54c3a7a4f88dd43b4737db784641198d7e40f79c2af8",
    "IngestRequest": "48dcf732b0f4ecfa625dfecdd1b8a41e28d6e12580a38b11e3a3b71b9a4bbdf1",
    "IngestResponse": "ea16889dbf6b53c09e2932e7b1e4efd42f042efa39057d75acbd440414978ba1",
}
#: required lists, verbatim from BASE (order included — "byte-identical").
BASE_RUN_DETAIL_REQUIRED = ["run_id", "title", "started", "methodology",
                            "stages"]
BASE_RECORD_REQUIRED = ["interpretation_id", "run_id", "methodology",
                        "dev_activity", "evidence", "supersedes",
                        "produced_by", "created_at"]
#: the FULL frozen steps shape (ledger-R5 freeze — check against the
#: schema, not a wire sample, so the shape itself is contractual here).
FROZEN_STEPS_SHAPE = {
    "phases": [{
        "phase": "design",
        "status": "done",
        "span": {"start": "2026-05-01T00:00:01+00:00",
                 "end": "2026-05-01T00:00:01+00:00"},
        "instances": [{
            "marker": "superpowers:brainstorming",
            "skill": "brainstorming",
            "event_id": "01960000-0000-7000-8000-000000000001",
            "seq": 1,
            "ts": "2026-05-01T00:00:01+00:00",
            "worker_id": "t3rail",
            "ordinal": 1,
        }],
    }],
    "order_notes": [{"from_phase": "finish", "to_phase": "implement"}],
}


def test_event_protocol_and_ingest_components_hash_pinned_to_base():
    frozen = {n: s for n, s in Schemas.items()
              if n not in AMENDED and n not in V007_NEW_COMPONENTS
              and n not in V0071_NEW_COMPONENTS
              and n not in V0071_T3_NEW_COMPONENTS
              and n not in V0071_T5_EDITED
              and n not in V008_T1_EDITED
              and n not in V008_R3B_EDITED
              and n not in V0081_T1_NEW_COMPONENTS
              and n not in V009_H1_NEW_COMPONENTS
              and n not in V009_K1_NEW_COMPONENTS
              and n not in V0102_H4_EDITED
              and n not in V011_K4_NEW_COMPONENTS}
    assert not set(frozen) ^ (set(Schemas) - AMENDED - V007_NEW_COMPONENTS
                              - V0071_NEW_COMPONENTS
                              - V0071_T3_NEW_COMPONENTS
                              - V0071_T5_EDITED
                              - V008_T1_EDITED
                              - V008_R3B_EDITED
                              - V0081_T1_NEW_COMPONENTS
                              - V009_H1_NEW_COMPONENTS
                              - V009_K1_NEW_COMPONENTS
                              - V0102_H4_EDITED
                              - V011_K4_NEW_COMPONENTS)  # roster sanity
    agg = hashlib.sha256(_canon(frozen).encode()).hexdigest()
    assert agg == FROZEN_AGGREGATE_SHA256_BASE, (
        "AMENDED-schema-EXCLUSIVE touch detected on the frozen surface — "
        f"{EDITABLE_EXCUSE}; every OTHER component is zero-diff vs BASE "
        f"{BASE}")
    for name, want in FROZEN_COMPONENT_SHA256_BASE.items():
        got = hashlib.sha256(_canon(Schemas[name]).encode()).hexdigest()
        assert got == want, f"{name} drifted vs BASE {BASE}"


def test_stats_response_amendment_is_additive_only():
    """v0.0.7.1 T5 StatsResponse exclusion proof (R7 discipline): the
    aggregate above freezes every OTHER component vs BASE and StatsResponse
    joins the excluded set for THIS blade's additive touch — this test is
    the ADDITIONAL proof that the touch is purely additive:
      (i)   required list BYTE-IDENTICAL vs BASE (no key newly required),
      (ii)  the BASE-era FIVE properties byte-frozen (digest pin),
      (iii) every NEW key is OPTIONAL (present in properties, absent from
            required) and additionalProperties:false STAYS on.
    A mutation that flips any base property or adds a required key reddens
    here (the aggregate can't see StatsResponse anymore — this is its
    guard)."""
    base_required = ["totals", "by_methodology", "duration", "window",
                     "synthetic_datasets"]
    sch = Schemas["StatsResponse"]
    assert sch["required"] == base_required          # (i) byte-identical
    assert sch["additionalProperties"] is False       # (iii) strictness on
    five = {k: sch["properties"][k] for k in base_required}
    # v0.0.8 V1 declared additive touch (duration-validity law, design
    # §7.1, owner review 12/05 §1): the duration facet gains ONE optional
    # key invalid_n. Same exclusion discipline as R3b's nine-minus-key:
    # the BASE five-property face is the five with that declared addition
    # stripped — everything else stays byte-frozen by the digest.
    dur = sch["properties"]["duration"]
    assert "invalid_n" not in dur.get("required", []), EDITABLE_EXCUSE
    five["duration"] = {**dur, "properties": {
        p: v for p, v in dur["properties"].items() if p != "invalid_n"}}
    assert hashlib.sha256(_canon(five).encode()).hexdigest() \
        == BASE_STATS_FIVE_PROPS_SHA256              # (ii) base five frozen
    # (iii') the V1 addition is an optional non-negative integer — a
    # negative or null-typed face would contradict the validity law.
    v1 = dur["properties"]["invalid_n"]
    assert v1["type"] == "integer" and v1["minimum"] == 0
    for key in ("runs_with_verification", "verification", "rework_count",
                "tool_calls_total", "avg_step_duration_ms", "missing"):
        assert key in sch["properties"], key
        assert key not in sch["required"], EDITABLE_EXCUSE
    # v0.0.8 T2 (stats deepening, same R7 discipline): SIX more optional
    # faces join the same StatsResponse exclusion — required untouched,
    # base five byte-frozen above, additionalProperties false stays on.
    for key in ("by_tool", "worker_perf", "failure_facets", "bottleneck",
                "trends", "tokens"):
        assert key in sch["properties"], key
        assert key not in sch["required"], EDITABLE_EXCUSE


def test_run_status_payload_amendment_is_additive_only():
    """v0.0.8 T1 RunStatusPayload exclusion proof (R7 discipline, owner
    ruling 1B) — the standalone guard for the first EDIT of a frozen
    PAYLOAD component:
      (i)   required list BYTE-IDENTICAL vs BASE (["status"] — nothing
            newly required),
      (ii)  the BASE-era TWO properties (status/end_reason) byte-frozen
            (digest pin — the pre-amendment face),
      (iii) `usage` is OPTIONAL (present in properties, absent from any
            required list — its own included) and BOTH objects keep
            additionalProperties:false;
      (iv)  the eight sub-fields: five integers with minimum 0, two
            numbers with minimum 0, one string — every sub-field
            optional (an all-NULL aggregate is ABSENT, never zero-filled).
    A mutation that flips a BASE property, adds a required key, or opens
    either additionalProperties reddens here (the aggregate can't see
    RunStatusPayload anymore — this is its guard)."""
    rs = Schemas["RunStatusPayload"]
    assert rs["required"] == ["status"]              # (i) byte-identical
    assert rs["additionalProperties"] is False        # (iii) strictness on
    two = {k: v for k, v in rs["properties"].items() if k != "usage"}
    assert hashlib.sha256(_canon(two).encode()).hexdigest() \
        == BASE_RUN_STATUS_PROPS_SHA256               # (ii) BASE face frozen
    usage = rs["properties"]["usage"]
    assert "usage" not in rs["required"]              # (iii)
    assert usage["type"] == "object"
    assert usage["additionalProperties"] is False     # (iii)
    assert not usage.get("required")                  # (iii) no sub-required
    toks = ("input_tokens", "output_tokens", "cache_read_tokens",
            "cache_write_tokens", "reasoning_tokens")
    for f in toks:                                    # (iv)
        assert usage["properties"][f] == {"type": "integer", "minimum": 0}
    for f in ("estimated_cost_usd", "actual_cost_usd"):
        assert usage["properties"][f] == {"type": "number", "minimum": 0}
    assert usage["properties"]["cost_source"] == {"type": "string"}
    assert set(usage["properties"]) == set(toks) | {
        "estimated_cost_usd", "actual_cost_usd", "cost_source"}


def test_run_summary_amendment_is_additive_only():
    """v0.0.8 R3b RunSummary exclusion proof (R7 discipline, owner ruling
    B ledger 12/05) — the standalone guard for the run-list Duration
    additive touch:
      (i)   required list BYTE-IDENTICAL vs BASE (the seven, order
            included — nothing newly required),
      (ii)  the BASE-era NINE properties (seven + dev_activity + runtime)
            byte-frozen (digest pin — the pre-amendment face),
      (iii) `duration_ms` is OPTIONAL (present in properties, absent from
            required), an integer with minimum 0 (whole ms — never a
            null-typed union: absence is the ABSENT face, the backend
            omits the key, pinned wire-side in
            tests/test_v008_r3b_duration.py::test_absent_is_key_absent),
      (iv)  additionalProperties:false STAYS on (the wire-contract sync
            law: a server shipping an undeclared face reddens schema-side).
    A mutation that flips a BASE property, adds a required key, nulls the
    type or opens additionalProperties reddens here (the aggregate can't
    see RunSummary anymore — this is its guard)."""
    rs = Schemas["RunSummary"]
    assert rs["required"] == ["run_id", "title", "started", "methodology",
                              "stages_done", "stages_total", "status"]  # (i)
    assert rs["additionalProperties"] is False                           # (iv)
    nine = {k: v for k, v in rs["properties"].items() if k != "duration_ms"}
    assert hashlib.sha256(_canon(nine).encode()).hexdigest() \
        == BASE_RUN_SUMMARY_PROPS_SHA256            # (ii) BASE face frozen
    # (BASE_RUN_SUMMARY_SHA256 is the full-component LINEAGE marker of the
    # pre-amendment face — the description prose moved with the amendment
    # note, so the byte-frozen claim lives on the PROPERTIES digest.)
    dur = rs["properties"]["duration_ms"]
    assert "duration_ms" not in rs["required"]                           # (iii)
    assert dur["type"] == "integer"
    assert dur["minimum"] == 0
    assert "null" not in str(dur["type"])     # absent != null — type law


def test_amendment_required_lists_byte_identical_vs_base():
    assert Schemas["RunDetail"]["required"] == BASE_RUN_DETAIL_REQUIRED
    assert Schemas["InterpretationRecord"]["required"] == BASE_RECORD_REQUIRED


def test_amendment_adds_optional_keys_only():
    for name in AMENDED:
        sch = Schemas[name]
        assert sch["additionalProperties"] is False, (
            f"{name}: additionalProperties:false must STAY on")
        assert "recognition" in sch["properties"], f"{name}: recognition key"
        assert "recognition" not in sch["required"], EDITABLE_EXCUSE
    rd = Schemas["RunDetail"]
    for key in ("steps", "verification_hints", "artifacts", "verifications"):
        assert key in rd["properties"], f"RunDetail missing {key}"
        assert key not in rd["required"], EDITABLE_EXCUSE
    rec = rd["properties"]["recognition"]
    assert rec["type"] == ["string", "null"]      # null = legacy surfacing
    assert rec["enum"] == ["recognized", "insufficient-evidence",
                           "unrecognized", "unknown",
                           # v0.0.7.1 T1 additive append (design C4/R13):
                           # fifth value; the four v0.0.6 values and their
                           # order are unchanged.
                           "ambiguous", None]
    ir = Schemas["InterpretationRecord"]["properties"]["recognition"]
    assert ir["type"] == ["string", "null"]
    assert ir["enum"] == rec["enum"]


def test_steps_object_shape_frozen_verbatim():
    steps = Schemas["RunDetail"]["properties"]["steps"]
    assert steps["type"] == "object" and steps["additionalProperties"] is False
    # v0.0.11 K4 AMENDED (Profile-Spec §6-E3, property-roster pin 追加):
    # the OPTIONAL `graph` key joins the steps face (the profile's
    # DECLARED workflow graph — nodes/edges projected from the K2 v2
    # slots; DARK: absent unless a v2 profile declares one). required
    # STAYS the frozen two (R7 — graph is OPTIONAL, additive-only).
    # v0.0.11 K5 AMENDED (§4c, property-roster pin 追加): the OPTIONAL
    # `reserved_groups` key joins the steps face (the profile's DECLARED
    # reserved descriptor group labels — the frontend literal groups
    # moved to the profile side; DARK per key: absent unless declared).
    # required STILL the frozen two (R7 — additive-only).
    assert set(steps["properties"]) == {"phases", "order_notes", "graph",
                                        "reserved_groups"}
    assert set(steps["required"]) == {"phases", "order_notes"}
    ph = steps["properties"]["phases"]["items"]
    # v0.0.7.1 T3 AMENDED: `steps` joins the phase row as an OPTIONAL
    # fifth key — required STAYS the frozen four (additive-only; the
    # v0.0.6 four-key payloads validate unchanged, see
    # test_frozen_steps_shape_example_validates).
    assert set(ph["properties"]) == {"phase", "status", "span", "instances",
                                     "steps"}
    assert set(ph["required"]) == {"phase", "status", "span", "instances"}
    sl_ref = ph["properties"]["steps"]
    assert sl_ref["type"] == "array"
    assert sl_ref["items"] == {"$ref": "#/components/schemas/StepLayer"}
    sl = Schemas["StepLayer"]
    assert sl["additionalProperties"] is False
    # v0.0.7.1 T4 AMENDED (brief §1 internal-step honesty law): OPTIONAL
    # fifth key `observable` — false == descriptor-internal row; required
    # STAYS the frozen four (R7: consumers tolerate absence == observable).
    assert set(sl["properties"]) == {"step_id", "title", "status",
                                     "evidence", "observable"}
    assert set(sl["required"]) == {"step_id", "title", "status", "evidence"}
    assert sl["properties"]["observable"]["type"] == "boolean"
    assert sl["properties"]["status"]["enum"] == [
        "done", "failed", "running", "unknown", "unobserved"]  # §5.2 law
    assert ph["properties"]["status"]["enum"] == [
        "done", "failed", "running", "unknown", "unobserved"]  # §5.2 F-T1-R1
    span = ph["properties"]["span"]
    assert span["type"] == ["object", "null"]
    assert set(span["properties"]) == {"start", "end"}
    assert span["properties"]["start"]["type"] == ["string", "null"]
    inst = ph["properties"]["instances"]["items"]
    assert set(inst["properties"]) == {"marker", "skill", "event_id", "seq",
                                       "ts", "worker_id", "ordinal"}
    assert set(inst["required"]) == set(inst["properties"])
    notes = steps["properties"]["order_notes"]["items"]
    assert set(notes["properties"]) == {"from_phase", "to_phase"}
    hints = Schemas["RunDetail"]["properties"]["verification_hints"]
    assert hints["type"] == "array"
    item = hints["items"]
    assert set(item["properties"]) == {"hint", "event_id", "ts", "ok"}
    assert set(item["required"]) == {"hint", "event_id", "ts", "ok"}
    assert item["additionalProperties"] is False
    assert item["properties"]["ok"]["type"] == ["boolean", "null"]


def test_frozen_steps_shape_example_validates():
    payload = {"run_id": "t3rail", "title": None, "started": None,
               "methodology": "superpowers", "stages": [],
               "steps": FROZEN_STEPS_SHAPE}
    errors = list(validator("RunDetail").iter_errors(payload))
    assert not errors, "; ".join(map(error_text, errors))


# ---- (ii) real Task-2 wire outputs, built in-process -----------------------

def _t3_mk_event(run, seq, kind, payload, ts, worker=None):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {"event_id": eid, "occurred_at": ts,
            "source": {"runtime": "hermes", "native_id": f"n-{eid[:8]}",
                       "native_type": "message",
                       "raw_ref": f"raw://live/{eid}"},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def _t3_batch(*events):
    return {"events": list(events), "origin": "live"}


@pytest.fixture(autouse=True)
def _t3_isolated_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def t3_wire(tmp_path):
    """A REAL superpowers rail through the genuine doors: ingest_events ->
    Store -> run_detail/latest_interpretation (Task 2 code, no fixtures
    from test_backend_api to keep this file standalone). SYNTHETIC."""
    ts = "2026-05-01T00:00:%02d+00:00"

    def sk(seq, skill):
        return _t3_mk_event("t3rail", seq, "tool_call", {
            "name": "skill_view",
            "args_excerpt": '{"skill": "superpowers:%s"}' % skill}, ts % seq)

    store = Store(tmp_path / "argus.db")
    ingest_events(store, _t3_batch(
        _t3_mk_event("t3rail", 0, "run_started",
                     {"title": "rail", "model": "m"}, ts % 0),
        sk(1, "brainstorming"),
        sk(2, "executing-plans"),
        _t3_mk_event("t3rail", 3, "tool_call", {
            "name": "terminal", "args_excerpt": '{"command": "pytest -q"}'},
            ts % 3),
        _t3_mk_event("t3rail", 4, "tool_result", {
            "name": "terminal", "ok": True, "text_excerpt": "1 passed"},
            ts % 4),
        sk(5, "verification-before-completion"),
        _t3_mk_event("t3rail", 6, "run_status", {"status": "done"}, ts % 6),
    ))
    detail = run_detail(store, "t3rail")
    record = store.latest_interpretation("t3rail")
    store.close()
    return detail, record


def test_real_wire_run_detail_validates_strict(t3_wire):
    detail, _ = t3_wire
    assert detail["recognition"] == "recognized"
    assert "steps" in detail and "verification_hints" in detail  # gate open
    errors = list(validator("RunDetail").iter_errors(detail))
    assert not errors, "; ".join(map(error_text, errors))


def test_real_wire_record_validates_strict_both_generation_paths(t3_wire):
    _, record = t3_wire
    assert record["recognition"] == "recognized"
    errors = list(validator("InterpretationRecord").iter_errors(record))
    assert not errors, "; ".join(map(error_text, errors))
    # old-generation record (pre-ALTER): the key is simply ABSENT — still
    # legal (additive-only; absence == not asserted).
    legacy = {k: v for k, v in record.items() if k != "recognition"}
    errors = list(validator("InterpretationRecord").iter_errors(legacy))
    assert not errors, "; ".join(map(error_text, errors))
    # null surfacing of a legacy-NULL column is ALSO legal (§Recognition).
    assert validator("InterpretationRecord").is_valid(record | {"recognition": None})


def test_run_detail_rejects_undeclared_extra_key(t3_wire):
    detail, _ = t3_wire
    assert validator("RunDetail").is_valid(detail)
    assert not validator("RunDetail").is_valid(detail | {"garbage": 1})


def test_run_detail_rejects_garbage_steps_content(t3_wire):
    """R1 escape-hatch pin: steps content must ACTUALLY be schema-checked.
    Re-adding the T2 strip shim makes this RED (a stripped payload can no
    longer be rejected on the status enum)."""
    detail, _ = t3_wire
    bad = json.loads(json.dumps(detail))
    assert bad["steps"]["phases"], "fixture must carry a real phase row"
    bad["steps"]["phases"][0]["status"] = "banana"
    errors = list(validator("RunDetail").iter_errors(bad))
    assert errors, "garbage steps status validated clean — schema blind"
    assert any(e.validator == "enum" and "banana" in str(e.message)
               or "banana" in error_text(e) for e in errors), \
        "; ".join(map(error_text, errors))


# ---- CF1 (F-T3-R3, carried mandatory) — behavioural nested-strictness -----
#
# The structural pins above read the YAML dicts; this knife PROVES the
# validator path the wire tests actually use REJECTS undeclared keys at
# every nested level of the additive surface. Four injection sites, one
# per nested object the amendment froze (ledger-R5): steps.phases items,
# steps.phases[].instances items, steps.order_notes items and
# verification_hints items. Mutation check (review's acceptance rule):
# opening ONE `additionalProperties: false` in the nested chain (in a
# scratch copy of the contract) turns exactly that site's assert RED.

def _t3_reject(detail, path_desc, mutate):
    """Run `mutate` on a deep copy of the REAL wire payload and demand a
    schema error attributable to the injected key, via the same
    validator("RunDetail") path as test_real_wire_*."""
    bad = json.loads(json.dumps(detail))
    mutate(bad)
    errors = list(validator("RunDetail").iter_errors(bad))
    assert errors, (
        f"F-T3-R3: undeclared key accepted at {path_desc} — nested "
        "additionalProperties:false is NOT biting on the real validator "
        "path (structural YAML pins alone are not proof)")
    assert any("ghost_key" in error_text(e)
               or "Additional properties" in error_text(e) for e in errors), \
        "; ".join(map(error_text, errors))


def _first(bad, *keys):
    """Walk to a real nested item or fail loudly (fixture-shape guard)."""
    node = bad
    for k in keys:
        try:
            node = node[k]
        except (IndexError, KeyError):
            raise AssertionError(
                "fixture must carry a real item at "
                + "/".join(map(str, keys)) + f" (stopped at {k!r})") from None
    assert node, "fixture must carry a real item at " + "/".join(map(str, keys))
    return node


def _phase_with_instances(bad):
    """First phases item that actually carries an instance (declaration
    order may put zero-instance/unobserved phases first — the site to
    inject is any item that EXISTS; pick one with instances for the
    nested-instances knife)."""
    for ph in bad["steps"]["phases"]:
        if ph["instances"]:
            return ph
    raise AssertionError("fixture must carry a phase with >=1 instance")


def test_nested_strictness_phases_item_rejects_undeclared_key(t3_wire):
    detail, _ = t3_wire
    _t3_reject(detail, "steps.phases[i]",
               lambda bad: _first(bad, "steps", "phases", 0)
               .__setitem__("ghost_key", 1))


def test_nested_strictness_instances_item_rejects_undeclared_key(t3_wire):
    detail, _ = t3_wire
    def mutate(bad):
        ph = _phase_with_instances(bad)
        ph["instances"][0]["ghost_key"] = 1
    _t3_reject(detail, "steps.phases[i].instances[j]", mutate)


def test_nested_strictness_order_notes_item_rejects_undeclared_key(t3_wire):
    detail, _ = t3_wire
    # The t3 fixture run has no rework (markers strictly forward) so
    # order_notes is [] on the wire — inject a shape-complete item WITH
    # the ghost key: same REJECT demand, still the real validator path.
    def mutate(bad):
        notes = bad["steps"]["order_notes"]
        item = notes[0] if notes else {"from_phase": "finish",
                                       "to_phase": "implement"}
        item["ghost_key"] = 1
        if not notes:
            notes.append(item)
    _t3_reject(detail, "steps.order_notes[i]", mutate)


def test_nested_strictness_verification_hints_item_rejects_undeclared_key(t3_wire):
    detail, _ = t3_wire
    # The fixture run carries a real pytest -q command -> ≥1 hint; guard
    # the shape loudly so an emptied fixture can't silently skip the site.
    assert detail["verification_hints"], \
        "t3_wire fixture must carry a real hint for this site"
    _t3_reject(detail, "verification_hints[i]",
               lambda bad: bad["verification_hints"][0]
               .__setitem__("ghost_key", 1))


def test_t2_jsonschema_accommodation_is_gone():
    """F-T2-R1 (binding entry condition): the T2 jsonschema accommodation
    is DELETED in this commit — strict validation rides the real schema.
    Source scan over every tracked .py in argus/ and tests/ (tokens
    assembled below so this pin's own source never self-matches)."""
    tokens = ("_strip_" + "additive", "validate_" + "v006")
    hits = []
    for root in (ROOT / "argus", ROOT / "tests"):
        for py in sorted(root.rglob("*.py")):
            text = py.read_text(encoding="utf-8")
            for token in tokens:
                if token in text:
                    hits.append(f"{py.relative_to(ROOT)}: {token}")
    assert not hits, f"T2 accommodation still wired in: {hits}"


def test_semantic_pipeline_amendment_sections_landed():
    text = (ROOT / "contracts" / "semantic-pipeline.md").read_text(
        encoding="utf-8")
    for token in ("§Recognition", "§Derivation", "§Revision",
                  "amendment", "2026-12-02", "OWNER-approved",
                  "insufficient-evidence", "unobserved",
                  "verification_hints", "order_notes"):
        assert token in text, f"semantic-pipeline.md missing {token!r}"
    # original §§1-9 stay verbatim (additive-only): the v0.0.2.1 header line
    assert "## 1. §Record" in text and "## 8. §Store" in text
    # UI wording is presentation, NOT contract (Roy 修正 2 registered)
    assert "非契約" in text or "not contractual" in text.lower()


# ============================================================================
# v0.0.7 Task 2 — contract amendment 2026-12-03 (R7, OWNER-approved additive;
# design §3.3): RunDetail +`artifacts` (OPTIONAL READ key, required list
# untouched — it appears ONLY when the run carries artifact events, an empty
# list never ships) and two NEW named components ArtifactEntry /
# ArtifactOccurrence. Same three faces as the v0.0.6 block:
#   (i)  the frozen aggregate digest is NOT re-pinned: the new components
#        join the exclusion as additive defs absent at BASE, so the digest
#        still proves the whole pre-existing surface byte-identical;
#   (ii) the REAL Task-2 wire output (built in-process through
#        ingest_events -> Store -> run_detail, artifact-carrying) validates
#        strict, and the artifact-free form stays valid (absence tolerated);
#   (iii) reject: ghost keys at both nested levels, garbage enum-ish values.
# ----------------------------------------------------------------------------

T7_TS = "2026-05-01T00:00:%02d+00:00"


def _t7_mk_event(run, seq, kind, payload, worker=None):
    return _t3_mk_event(run, seq, kind, payload, T7_TS % seq, worker=worker)


@pytest.fixture
def t7_wire(tmp_path):
    """One run WITH artifacts through the genuine doors (live-arm refs;
    artifact payload carries NO summary key — the stored shape per ledger
    F-T1-R3, absent-as-null on the read face). SYNTHETIC."""
    store = Store(tmp_path / "argus.db")
    ingest_events(store, _t3_batch(
        _t7_mk_event("t7rail", 0, "run_started", {"title": "rail",
                                                  "model": "m"}),
        _t7_mk_event("t7rail", 1, "tool_call",
                     {"name": "write_file",
                      "args_excerpt": '{"path": "/out.md", "content": "hi"}'}),
        _t7_mk_event("t7rail", 2, "artifact",
                     {"path": "/out.md", "artifact_kind": "file"}),
        _t7_mk_event("t7rail", 3, "tool_result",
                     {"name": "write_file", "ok": True,
                      "text_excerpt": "ok"}),
        _t7_mk_event("t7rail", 4, "tool_call",
                     {"name": "patch", "args_excerpt": '{"path": "/out.md"}'},
                     worker="t7w"),
        _t7_mk_event("t7rail", 5, "artifact",
                     {"path": "/out.md", "artifact_kind": "file"},
                     worker="t7w"),
        # deliberately NO result for the worker's patch — ok must ship
        # null (未觀察到), never a success default (Review Focus 4).
        _t7_mk_event("t7rail", 6, "run_status", {"status": "done"}),
    ))
    detail = run_detail(store, "t7rail")
    store.close()
    return detail


def test_real_wire_run_detail_with_artifacts_validates_strict(t7_wire):
    detail = t7_wire
    assert [e["path"] for e in detail["artifacts"]] == ["/out.md"]
    errors = list(validator("RunDetail").iter_errors(detail))
    assert not errors, "; ".join(map(error_text, errors))


def test_artifact_free_run_still_validates(t3_wire):
    """The other form of the strict sample (plan T2 Step 3): NO artifacts
    key at all stays legal — additive-optional tolerance both ways."""
    detail, _ = t3_wire
    assert "artifacts" not in detail
    errors = list(validator("RunDetail").iter_errors(detail))
    assert not errors, "; ".join(map(error_text, errors))


def test_v007_amendment_required_lists_untouched_and_components_registered():
    assert "artifacts" not in Schemas["RunDetail"]["required"]
    for name in V007_NEW_COMPONENTS:
        assert name in Schemas, f"{name}: the approved components exist"
        assert Schemas[name]["additionalProperties"] is False


def test_artifacts_shape_frozen_verbatim():
    art = Schemas["RunDetail"]["properties"]["artifacts"]
    assert art["type"] == "array"
    assert art["items"] == {"$ref": "#/components/schemas/ArtifactEntry"}
    entry = Schemas["ArtifactEntry"]
    assert entry["type"] == "object" and entry["additionalProperties"] is False
    assert set(entry["properties"]) == {"path", "kind", "occurrences"}
    assert set(entry["required"]) == {"path", "kind", "occurrences"}
    occ = entry["properties"]["occurrences"]
    assert occ["type"] == "array" and occ["minItems"] == 1
    assert occ["items"] == {"$ref": "#/components/schemas/ArtifactOccurrence"}
    item = Schemas["ArtifactOccurrence"]
    assert item["type"] == "object" and item["additionalProperties"] is False
    fields = {"event_id", "seq", "occurred_at", "worker_id", "ok",
              "call_name", "stage"}
    assert set(item["properties"]) == fields
    assert set(item["required"]) == fields            # null-valued, never absent
    props = item["properties"]
    assert props["ok"]["type"] == ["boolean", "null"]
    assert props["call_name"]["type"] == ["string", "null"]
    assert props["stage"]["type"] == ["string", "null"]
    assert props["occurred_at"]["type"] == ["string", "null"]
    assert props["worker_id"]["type"] == "string"
    assert props["seq"]["type"] == "integer" and props["seq"]["minimum"] == 0
    assert "pattern" in props["event_id"]             # UUIDv7 like every ref


def test_artifacts_reject_undeclared_extra_keys(t7_wire):
    detail = t7_wire
    assert validator("RunDetail").is_valid(detail)

    def mutate_entry(bad):
        bad["artifacts"][0]["ghost_key"] = 1
    _t3_reject(detail, "artifacts[i]", mutate_entry)

    def mutate_occ(bad):
        bad["artifacts"][0]["occurrences"][0]["ghost_key"] = 1
    _t3_reject(detail, "artifacts[i].occurrences[j]", mutate_occ)


def test_artifact_ok_null_surfaces_and_garbage_rejected(t7_wire):
    detail = t7_wire
    occs = detail["artifacts"][0]["occurrences"]
    assert [o["ok"] for o in occs] == [True, None]    # RF4: unanswered == null
    assert occs[1]["worker_id"] == "t7w"
    assert occs[1]["call_name"] == "patch"
    bad = json.loads(json.dumps(detail))
    bad["artifacts"][0]["occurrences"][0]["ok"] = "banana"
    errors = list(validator("RunDetail").iter_errors(bad))
    assert errors and any("banana" in error_text(e) for e in errors), \
        "; ".join(map(error_text, errors))


# ============================================================================
# v0.0.7.1 Task 3 — contract amendment 2026-12-03c (OWNER-approved additive;
# design C3/R11 + C9, rulings R14'/R15): RunDetail +`relations` (component
# RelationEdge) and the OPTIONAL nested `steps` key inside steps.phases rows
# (component StepLayer) — stage rows byte-identical otherwise; Verification-
# Evidence.source enum appends `summary`; VerificationRecord gains the
# optional `basis` key; required lists STILL untouched everywhere. Same
# roster discipline: new components join the exclusion, the frozen aggregate
# digest is NOT re-pinned.
# ----------------------------------------------------------------------------


def test_v0071_t3_components_registered_and_edge_shape_frozen():
    rd = Schemas["RunDetail"]
    assert "relations" in rd["properties"]
    assert "relations" not in rd["required"], EDITABLE_EXCUSE
    rel = rd["properties"]["relations"]
    assert rel["type"] == "array"
    assert rel["items"] == {"$ref": "#/components/schemas/RelationEdge"}
    for name in V0071_T3_NEW_COMPONENTS:
        assert name in Schemas, name
        assert Schemas[name]["additionalProperties"] is False
    edge = Schemas["RelationEdge"]
    fields = {"kind", "a_type", "a_id", "b_type", "b_id", "strength",
              "basis"}
    assert set(edge["properties"]) == fields
    assert set(edge["required"]) == fields           # null-valued never —
    #  every edge carries its grading in words (R11)
    props = edge["properties"]
    assert props["kind"]["enum"] == ["delegation", "produced",
                                     "verified-by", "candidate"]
    assert props["strength"]["enum"] == ["confirmed", "inferred"]
    assert props["basis"]["minLength"] == 1
    assert props["a_type"]["type"] == props["b_type"]["type"] == "string"


def test_verifications_law_amendment_additive_pins():
    """R14'/R15 surface: enum APPEND at the tail (zero reorder — old wire
    values byte-stable), optional `basis`, RunDetail required untouched."""
    src = Schemas["VerificationEvidence"]["properties"]["source"]
    assert src["enum"] == ["ok", "exit_code", "status", "prose", "summary"]
    rec = Schemas["VerificationRecord"]
    assert "basis" in rec["properties"]
    assert "basis" not in rec["required"], EDITABLE_EXCUSE
    assert rec["properties"]["basis"]["type"] == ["string", "null"]
    assert Schemas["RunDetail"]["required"] == BASE_RUN_DETAIL_REQUIRED


def test_nested_strictness_step_layer_item_rejects_undeclared_key(t3_wire):
    """CF1 discipline extended (F-T3-R3 acceptance rule): a ghost key at
    the NEW nested level is rejected on the real validator path."""
    detail, _ = t3_wire
    def mutate(bad):
        for ph in bad["steps"]["phases"]:
            if ph.get("steps"):
                ph["steps"][0]["ghost_key"] = 1
                return
        raise AssertionError("t3_wire must carry >=1 step-layer row "
                             "(superpowers markers ride the rail)")
    _t3_reject(detail, "steps.phases[i].steps[j]", mutate)


def test_nested_strictness_relations_item_rejects_undeclared_key(t7_wire):
    detail = t7_wire
    assert detail.get("relations"), \
        "t7_wire carries artifacts -> >=1 produced edge must ship"
    _t3_reject(detail, "relations[i]",
               lambda bad: bad["relations"][0].__setitem__("ghost_key", 1))


def test_t3_step_layer_surfaces_and_legacy_shape_still_valid(t3_wire):
    detail, _ = t3_wire
    rows = [st for ph in detail["steps"]["phases"] for st in ph["steps"]]
    assert rows, "the rail's skills carry descriptor steps — rendered"
    for st in rows:
        # v0.0.7.1 T4: `observable` ships on EVERY row (the descriptor's
        # own fact); false rows are structurally unobservable evidence-
        # wise — status unobserved, evidence [] (never a fake judgement).
        assert set(st) == {"step_id", "title", "status", "evidence",
                           "observable"}
        assert st["observable"] in (True, False)
        assert st["status"] in ("done", "failed", "running", "unknown",
                                "unobserved")
        assert isinstance(st["evidence"], list)
        if not st["observable"]:
            assert st["status"] == "unobserved" and st["evidence"] == []
    # v0.0.6 four-key phase payloads validate UNCHANGED (additive proof):
    legacy = json.loads(json.dumps(detail))
    for ph in legacy["steps"]["phases"]:
        ph.pop("steps", None)
    errors = list(validator("RunDetail").iter_errors(legacy))
    assert not errors, "; ".join(map(error_text, errors))

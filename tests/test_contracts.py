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
import json
import re
from pathlib import Path

import jsonschema
import pytest
import yaml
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
    # ONE documented ADDITIVE difference (contract amendment 2026-12-01,
    # Roy): backend-only RunSummary.runtime — trace.py summary_row (plugin
    # path, frozen) never carries it. ANY other drift fails this exact-
    # equality assert.
    assert props == ((set(row) - {"session_id"})
                     | {"run_id", "dev_activity", "runtime"})
    # dev_activity and runtime are the two optional additions — everything
    # else stays required (runtime is NOT in required, wire-compat additive)
    assert set(Schemas["RunSummary"]["required"]) == props - {"dev_activity",
                                                              "runtime"}
    status = Schemas["RunSummary"]["properties"]["status"]
    assert status["enum"] == ["done", "failed", "running", "unknown"]  # trace.py 4-value, not EventStatus


def test_run_detail_matches_run_to_dict_shape():
    props = Schemas["RunDetail"]["properties"]
    assert set(props) == (set(Run("s").to_dict()) - {"session_id"}) | {"run_id", "dev_activity"}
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
    assert set(rec["properties"]) == {
        "interpretation_id", "run_id", "methodology", "dev_activity",
        "evidence", "supersedes", "produced_by", "created_at",
    }
    assert set(rec["required"]) == set(rec["properties"])  # stored record: all fields present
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

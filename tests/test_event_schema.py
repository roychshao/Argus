"""Contract tests for the Argus canonical event schema (v0.0.2 slice 1a).

Validates `contracts/examples/*.json` against `contracts/argus.openapi.yaml`
components/schemas. Payloads are dual-checked: once as part of CanonicalEvent
(payload: object) and once against the kind-specific schema resolved through
the root-level `x-argus-payload-by-kind` mapping (the mapping is executed
here, per the kickoff decision that OpenAPI alone cannot express it).

Dev-only deps (PyYAML + jsonschema) — tests/ only, never argus/**.
"""
import json
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
OPENAPI_PATH = ROOT / "contracts" / "argus.openapi.yaml"
EXAMPLES_DIR = ROOT / "contracts" / "examples"

DOC = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
Schemas = DOC["components"]["schemas"]
BY_KIND = DOC["x-argus-payload-by-kind"]


def schema_for(name: str) -> dict:
    """Internal-$ref wrapper so '#/components/schemas/X' resolves (single file, no external refs)."""
    assert name in Schemas, f"component '{name}' missing from contracts/argus.openapi.yaml"
    return {"$ref": f"#/components/schemas/{name}", "components": DOC["components"]}


def validator(name: str) -> jsonschema.Draft202012Validator:
    # OpenAPI 3.1 schemas are a JSON Schema 2020-12 dialect profile.
    return jsonschema.Draft202012Validator(schema_for(name))


def load_example(fname: str) -> dict:
    return json.loads((EXAMPLES_DIR / fname).read_text(encoding="utf-8"))


def error_text(error: jsonschema.ValidationError) -> str:
    return f"{error.json_path}: {error.message} [validator={error.validator}]"


def check_event(event: dict) -> list:
    """Dual validation: CanonicalEvent + payload-by-kind lookup. Returns all errors."""
    errors = list(validator("CanonicalEvent").iter_errors(event))
    kind = event.get("kind") if isinstance(event, dict) else None
    assert kind in BY_KIND, f"kind {kind!r} not covered by x-argus-payload-by-kind"
    errors += list(validator(BY_KIND[kind]).iter_errors((event.get("payload") or {})))
    return errors


def check_example(payload: dict) -> list:
    """Dispatch: batch examples (IngestRequest shape, has 'events') vs single CanonicalEvent."""
    if isinstance(payload, dict) and "events" in payload:
        errors = list(validator("IngestRequest").iter_errors(payload))
        for ev in payload["events"]:
            errors += check_event(ev)
        return errors
    return check_event(payload)


VALID_EXAMPLES = sorted(p.name for p in EXAMPLES_DIR.glob("valid-*.json"))
INVALID_EXAMPLES = sorted(p.name for p in EXAMPLES_DIR.glob("invalid-*.json"))

# Each invalid example must fail AND surface the named iron-law keyword.
EXPECTED_FAILURE_KEYWORD = {
    "invalid-no-raw-ref.json": "raw_ref",        # iron law 3: raw_ref mandatory
    "invalid-status-vocab.json": "status",        # iron law 1: closed status enum
    "invalid-bad-uuid7.json": "pattern",          # event_id must be UUIDv7
    "invalid-batch-no-origin.json": "origin",     # IngestRequest.origin required
}


def test_examples_dir_populated():
    assert VALID_EXAMPLES, "no contracts/examples/valid-*.json found"
    assert set(EXPECTED_FAILURE_KEYWORD) <= set(INVALID_EXAMPLES)


@pytest.mark.parametrize("fname", VALID_EXAMPLES)
def test_valid_examples_pass_dual_validation(fname):
    errors = check_example(load_example(fname))
    assert not errors, f"{fname} failed: " + "; ".join(map(error_text, errors))


def test_batch_examples_are_ingest_requests():
    """valid-live-batch.json must validate against IngestRequest itself (brief Step 1)."""
    batch = load_example("valid-live-batch.json")
    errors = list(validator("IngestRequest").iter_errors(batch))
    assert not errors, "; ".join(map(error_text, errors))
    assert "events" in batch
    assert batch["origin"] == "live"


def test_batch_schemas_match_plan_pins():
    """F1-F3 guards: origin enum, per-event results, wrapped ErrorEnvelope."""
    assert Schemas["IngestRequest"]["required"] == ["events", "origin"]
    assert Schemas["IngestRequest"]["properties"]["origin"]["enum"] == [
        "live", "historical_import",
    ]
    assert "replay" not in Schemas["IngestRequest"]["properties"]
    assert Schemas["IngestResponse"]["required"] == ["results"]
    result = Schemas["IngestResponse"]["properties"]["results"]["items"]
    assert result["required"] == ["index", "event_id", "disposition"]
    assert result["properties"]["disposition"]["enum"] == [
        "accepted", "duplicate", "rejected",
    ]
    assert "id-conflict" in str(Schemas["IngestResponse"])
    assert Schemas["ErrorEnvelope"]["required"] == ["error"]
    inner = Schemas["ErrorEnvelope"]["properties"]["error"]
    assert inner["required"] == ["code", "message"]
    assert "details" in inner["properties"]


def test_all_nine_kinds_have_valid_examples():
    kinds = set()
    for fname in VALID_EXAMPLES:
        payload = load_example(fname)
        evs = payload["events"] if "events" in payload else [payload]
        kinds |= {e["kind"] for e in evs}
    assert kinds == set(Schemas["EventKind"]["enum"])


def test_payload_mapping_is_nine_for_one():
    enum_kinds = set(Schemas["EventKind"]["enum"])
    assert set(BY_KIND) == enum_kinds, "x-argus-payload-by-kind must cover EventKind exactly"
    for schema_name in BY_KIND.values():
        assert schema_name in Schemas, f"mapping points at missing component {schema_name}"


@pytest.mark.parametrize("fname", sorted(EXPECTED_FAILURE_KEYWORD))
def test_invalid_examples_fail_with_expected_keyword(fname):
    keyword = EXPECTED_FAILURE_KEYWORD[fname]
    errors = check_example(load_example(fname))
    assert errors, f"{fname} unexpectedly validated clean — must fail"
    joined = "; ".join(error_text(e) for e in errors)
    assert keyword in joined, f"{fname} failed but no error mentions '{keyword}': {joined}"


def test_event_status_enum_is_six_values_unknown_last_free():
    assert Schemas["EventStatus"]["enum"] == [
        "done", "failed", "running", "interrupted", "timed_out", "unknown",
    ]
    assert "unknown" in str(Schemas["EventStatus"].get("description", ""))

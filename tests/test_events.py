"""Tests for the Python materialization of canonical events (v0.0.2 slice 1b).

Guards the three iron laws as CODE (argus/events.py.from_dict), the dataclass
<-> OpenAPI field consistency, UUIDv7 id generation, and the "absent optional
fields stay absent" serialization rule.

Dev-only deps (PyYAML) — tests/ only, never argus/** (stdlib-only constraint).
"""
import json
import re
from dataclasses import fields
from pathlib import Path

import pytest
import yaml

from argus import events
from argus.events import (
    KINDS,
    PAYLOAD_BY_KIND,
    STATUSES,
    CanonicalEvent,
    EventSource,
    EventTrace,
    RawEvent,
    new_event_id,
)

ROOT = Path(__file__).resolve().parents[1]
OPENAPI_PATH = ROOT / "contracts" / "argus.openapi.yaml"
DOC = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
Schemas = DOC["components"]["schemas"]
BY_KIND = DOC["x-argus-payload-by-kind"]


def names(dc) -> set:
    return {f.name for f in fields(dc)}


def base_event() -> dict:
    """A known-valid CanonicalEvent straight from the contract examples."""
    return json.loads(
        (ROOT / "contracts" / "examples" / "valid-one-event.json").read_text(
            encoding="utf-8"
        )
    )


# ---------------------------------------------------------------- consistency

def test_canonical_event_fields_match_schema():
    """Step 1(a): dataclass field names == components/schemas.CanonicalEvent.properties keys."""
    assert names(CanonicalEvent) == set(Schemas["CanonicalEvent"]["properties"])


def test_source_trace_raw_fields_match_schema():
    assert names(EventSource) == set(Schemas["EventSource"]["properties"])
    assert names(EventTrace) == set(Schemas["EventTrace"]["properties"])
    assert names(RawEvent) == set(Schemas["RawEvent"]["properties"])


def test_kind_and_status_tuples_match_schema():
    assert list(KINDS) == Schemas["EventKind"]["enum"]
    assert list(STATUSES) == Schemas["EventStatus"]["enum"]


def test_payload_by_kind_matches_root_mapping():
    assert PAYLOAD_BY_KIND == dict(BY_KIND)


def test_profile_bound_kind_mirrors_contract():
    """v0.0.12 (run-carries-a-profile): the append-only `profile_bound`
    kind exists on BOTH sides — events.py mirror + OpenAPI — carrying
    the one-field ProfileBoundPayload (profile_id, required)."""
    # events.py side
    assert "profile_bound" in KINDS
    assert PAYLOAD_BY_KIND["profile_bound"] == "ProfileBoundPayload"
    assert events._PAYLOAD_FIELDS["profile_bound"] == frozenset({"profile_id"})
    # OpenAPI side: enum length 11 (12/16 blade closeout: iteration_marker
    # appended last, append-only), kinds present, mapping covers them
    enum = Schemas["EventKind"]["enum"]
    assert len(enum) == 11
    assert "profile_bound" in enum
    assert BY_KIND["profile_bound"] == "ProfileBoundPayload"
    # the payload component mirrors the field set field-for-field
    comp = Schemas["ProfileBoundPayload"]
    assert set(comp["properties"]) == {"profile_id"}
    assert comp["properties"]["profile_id"]["type"] == "string"
    assert comp["required"] == ["profile_id"]
    assert comp["additionalProperties"] is False
    # 12/16 blade closeout: iteration_marker mirrors on both sides too
    # (append-only kind, one-field IterationMarkerPayload(check_id))
    assert "iteration_marker" in KINDS
    assert PAYLOAD_BY_KIND["iteration_marker"] == "IterationMarkerPayload"
    assert events._PAYLOAD_FIELDS["iteration_marker"] == frozenset({"check_id"})
    assert "iteration_marker" in enum
    assert BY_KIND["iteration_marker"] == "IterationMarkerPayload"
    comp_iter = Schemas["IterationMarkerPayload"]
    assert set(comp_iter["properties"]) == {"check_id"}
    assert comp_iter["properties"]["check_id"]["type"] == "string"
    assert comp_iter["required"] == ["check_id"]
    assert comp_iter["additionalProperties"] is False


def test_event_id_pattern_is_the_schema_pattern():
    """The regex the tests use is the SAME string pinned in the schema."""
    pattern = Schemas["CanonicalEvent"]["properties"]["event_id"]["pattern"]
    assert re.compile(pattern).match(new_event_id())


# ------------------------------------------------------------------ iron laws

def test_from_dict_accepts_valid_example():
    ev = CanonicalEvent.from_dict(base_event())
    assert ev.kind == "tool_call"
    assert ev.source.raw_ref.startswith("raw://")
    assert ev.trace.run_id == "run-2026-11-30-0001"
    assert ev.seq == 7


def test_from_dict_rejects_missing_raw_ref():
    """Iron law 3: raw_ref mandatory — provenance is non-negotiable."""
    d = base_event()
    del d["source"]["raw_ref"]
    with pytest.raises(ValueError, match="raw_ref"):
        CanonicalEvent.from_dict(d)


def test_from_dict_rejects_status_outside_vocabulary():
    """Iron law 1: closed status vocabulary — 'finished' is not in STATUSES."""
    d = base_event()
    d["kind"] = "run_status"
    d["payload"] = {"status": "finished"}
    with pytest.raises(ValueError, match="status"):
        CanonicalEvent.from_dict(d)


def test_from_dict_keeps_absent_status_absent_never_done():
    """Iron law 1 (code form): no evidence -> the field stays absent; nothing is filled in."""
    d = base_event()
    d["kind"] = "run_status"
    d["payload"] = {"end_reason": "cli_close"}  # status deliberately absent
    ev = CanonicalEvent.from_dict(d)
    assert "status" not in ev.payload
    assert "status" not in ev.to_dict()["payload"]


def test_from_dict_rejects_undefined_payload_field():
    """additionalProperties:false — no invented fields inside a payload."""
    d = base_event()
    d["payload"]["surprise"] = "nope"
    with pytest.raises(ValueError, match="surprise"):
        CanonicalEvent.from_dict(d)


def test_from_dict_rejects_unknown_kind():
    d = base_event()
    d["kind"] = "not_a_kind"
    with pytest.raises(ValueError, match="kind"):
        CanonicalEvent.from_dict(d)


def test_from_dict_rejects_undefined_top_level_field():
    d = base_event()
    d["extra"] = 1
    with pytest.raises(ValueError, match="extra"):
        CanonicalEvent.from_dict(d)


# --------------------------------------------------------------- new_event_id

def test_new_event_id_matches_uuid7_pattern():
    pattern = Schemas["CanonicalEvent"]["properties"]["event_id"]["pattern"]
    for _ in range(50):
        assert re.match(pattern, new_event_id())


def test_new_event_id_lexicographically_monotonic():
    ids = [new_event_id() for _ in range(1000)]
    assert ids == sorted(ids)
    assert len(set(ids)) == len(ids)


# ------------------------------------------------------------- to_dict rules

def test_to_dict_omits_absent_optionals():
    """Step 1(d): optional field default None -> the key is ABSENT in output, no invented null."""
    ev = CanonicalEvent(
        event_id=new_event_id(),
        occurred_at="2026-11-30T02:15:04.123Z",
        source=EventSource("hermes", "n1", "tool_use", "raw://live/n1"),
        trace=EventTrace(run_id="r1"),  # stage_id/worker_id/parent_worker_id absent
        seq=0,
        kind="run_started",
        payload={"title": "t"},
        # metadata omitted
    )
    d = ev.to_dict()
    assert "metadata" not in d
    assert set(d["trace"]) == {"run_id"}
    assert "stage_id" not in d["trace"]


def test_trace_explicit_null_normalizes_to_absent():
    """EventTrace child fields are nullable: the schema accepts 'absent or
    null' as equivalent (no invented defaults).  to_dict() therefore
    normalizes an explicit null (as carried in valid-one-event.json) to
    absence — still schema-valid, never a fabricated value."""
    d = base_event()
    ev = CanonicalEvent.from_dict(d)
    out = ev.to_dict()
    assert "worker_id" not in out["trace"]
    assert "stage_id" in out["trace"]  # a real value obviously survives


def test_round_trip_dict_is_stable():
    ev = CanonicalEvent.from_dict(base_event())
    again = CanonicalEvent.from_dict(ev.to_dict())
    assert again.to_dict() == ev.to_dict()


# ------------------------------------------------------------------- RawEvent

def test_raw_event_to_dict_full():
    raw = RawEvent(
        raw_id="raw://live/" + new_event_id(),
        received_at="2026-11-30T02:15:04.123Z",
        dataset_id="live",
        runtime="hermes",
        native_id="evt-8842",
        payload={"whatever": "as-is"},
    )
    d = raw.to_dict()
    assert set(d) == set(Schemas["RawEvent"]["properties"])
    assert d["payload"] == {"whatever": "as-is"}

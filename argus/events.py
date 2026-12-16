"""Canonical event materialization (v0.0.2 slice 1b): dataclasses mirroring
`contracts/argus.openapi.yaml` field-for-field.

Single source of truth is the OpenAPI contract; `tests/test_events.py`
enforces the mirror (dataclass fields == schema properties, tuples ==
enums, PAYLOAD_BY_KIND == root x-argus-payload-by-kind). If a field is
renamed on either side, the consistency test fails.

Stdlib-only (product-code constraint — no yaml/jsonschema imports here).

Iron laws encoded in `CanonicalEvent.from_dict` (kickoff 2026-11-30):
1. Closed status vocabulary: a status outside STATUSES raises; a MISSING
   status stays missing — never silently filled with `done` (the
   sources.py discipline made code).
2. No invented values: optional fields default to None and are OMITTED
   from serialization, never emitted as fabricated nulls. For EventTrace
   child fields the schema accepts "absent or null" as equivalent, so
   to_dict() normalizes both to absence.
3. `source.raw_ref` is mandatory — every canonical event must point back
   at its raw twin (contracts/storage-policy.md).

The payload of a CanonicalEvent is kept as a plain dict (the schema types
it as `object`, validated per-kind through PAYLOAD_BY_KIND); from_dict
checks its field set against _PAYLOAD_FIELDS, which mirrors the payload
components verbatim.
"""

import os
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any

# Event kinds — order == components/schemas.EventKind.enum (10 values;
# v0.0.12 appended "profile_bound" — append-only, the nine untouched).
# appended "iteration_marker" for fix-loop tracking (unreleased blade;
# the version label is assigned at release).
KINDS: tuple = (
    "run_started",
    "run_status",
    "stage_marker",
    "worker_spawned",
    "worker_status",
    "tool_call",
    "tool_result",
    "artifact",
    "message",
    "profile_bound",
    "iteration_marker",
)

# Closed status vocabulary — order == components/schemas.EventStatus.enum.
# No evidence always means `unknown`; `done` is never a default.
STATUSES: tuple = (
    "done",
    "failed",
    "running",
    "interrupted",
    "timed_out",
    "unknown",
)

# kind -> payload component name — == root x-argus-payload-by-kind.
PAYLOAD_BY_KIND: dict = {
    "run_started": "RunStartedPayload",
    "run_status": "RunStatusPayload",
    "stage_marker": "StageMarkerPayload",
    "worker_spawned": "WorkerSpawnedPayload",
    "worker_status": "WorkerStatusPayload",
    "tool_call": "ToolCallPayload",
    "tool_result": "ToolResultPayload",
    "artifact": "ArtifactPayload",
    "message": "MessagePayload",
    "profile_bound": "ProfileBoundPayload",
    "iteration_marker": "IterationMarkerPayload",
}

# Field sets mirrored from the payload components (additionalProperties is
# false everywhere: an unlisted field is a violation, not a hint).
# v0.0.8 T1 (owner ruling 1B, additive): run_status gains the OPTIONAL
# `usage` key — vocabulary (9 kinds) and every required list untouched.
# v0.0.12 (run-carries-a-profile, additive): the `profile_bound` kind +
# its one-field ProfileBoundPayload — existing vocabulary and required
# lists untouched; a run with no binding evidence never emits the kind.
_PAYLOAD_FIELDS: dict = {
    "run_started": frozenset({"title", "model", "runtime_version"}),
    "run_status": frozenset({"status", "end_reason", "usage"}),
    "stage_marker": frozenset({"stage_name", "stage_kind"}),
    "worker_spawned": frozenset({"goal_excerpt", "model"}),
    "worker_status": frozenset({"status"}),
    "tool_call": frozenset({"name", "args_excerpt"}),
    "tool_result": frozenset({"name", "ok", "text_excerpt"}),
    "artifact": frozenset({"path", "artifact_kind", "summary"}),
    "message": frozenset({"role", "text"}),
    "profile_bound": frozenset({"profile_id"}),
    "iteration_marker": frozenset({"check_id"}),
}

# components/schemas.StageMarkerPayload.properties.stage_kind.enum
_STAGE_KINDS = frozenset({"plan_task", "review", "gate", "other"})

# components/schemas.RunStatusPayload.properties.usage (v0.0.8 T1, owner
# ruling 1B): OPTIONAL per-run token/cost rollup. Closed sub-field set
# (additionalProperties false), every sub-field optional, numeric floors
# at 0 — the honesty law is that ABSENCE means the source never said,
# so a producer that saw nothing omits the KEY, never an empty object.
_USAGE_INT_FIELDS = ("input_tokens", "output_tokens", "cache_read_tokens",
                     "cache_write_tokens", "reasoning_tokens")
_USAGE_NUMBER_FIELDS = ("estimated_cost_usd", "actual_cost_usd")
_USAGE_STRING_FIELDS = ("cost_source",)
_USAGE_FIELDS = frozenset(set(_USAGE_INT_FIELDS) | set(_USAGE_NUMBER_FIELDS)
                          | set(_USAGE_STRING_FIELDS))

# Statuses whose payload carries an EventStatus field (RunStatusPayload /
# WorkerStatusPayload). Absent status stays absent (iron law 1).
_STATUS_PAYLOAD_KINDS = ("run_status", "worker_status")


# ------------------------------------------------------------- UUIDv7 ids

_U7_LOCK = threading.Lock()
_U7_LAST_MS = -1
_U7_SEQ = 0


def new_event_id() -> str:
    """stdlib UUIDv7 (RFC 9562 layout: 48-bit unix_ts_ms | 4-bit ver=7 |
    12-bit rand_a | 2-bit var=10 | 62-bit rand_b), uuid6-style assembly.

    rand_a carries a per-process sub-sequence, so ids are lexicographically
    monotonic even when several are minted inside the same millisecond.
    """
    global _U7_LAST_MS, _U7_SEQ
    with _U7_LOCK:
        ms = time.time_ns() // 1_000_000
        if ms <= _U7_LAST_MS:  # same ms (or clock went backwards): bump
            _U7_SEQ += 1
            if _U7_SEQ > 0xFFF:  # sub-sequence exhausted inside one ms
                _U7_LAST_MS += 1
                _U7_SEQ = 0
            ms = _U7_LAST_MS
        else:
            _U7_LAST_MS = ms
            _U7_SEQ = 0
        rand_a = _U7_SEQ
    rand_b = int.from_bytes(os.urandom(8), "big") >> 2  # 62 random bits
    value = (ms << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=value))


# ------------------------------------------------------------- serialization

def _drop_absent(d: dict) -> dict:
    """Iron law 2 on the wire: None means 'the source never said' -> omit."""
    return {k: v for k, v in d.items() if v is not None}


# ---------------------------------------------------------------- dataclasses

@dataclass
class EventSource:
    """Provenance four-piece set (components/schemas.EventSource)."""

    runtime: str
    native_id: str
    native_type: str
    raw_ref: str  # must start with 'raw://' — iron law 3, checked by from_dict

    def to_dict(self) -> dict:
        return _drop_absent(asdict(self))


@dataclass
class EventTrace:
    """Run -> stage -> worker position (components/schemas.EventTrace).
    Child fields are nullable: absent and null are equivalent (schema text)."""

    run_id: str
    stage_id: str | None = None
    worker_id: str | None = None
    parent_worker_id: str | None = None

    def to_dict(self) -> dict:
        return _drop_absent(asdict(self))


@dataclass
class CanonicalEvent:
    """One append-only canonical event == components/schemas.CanonicalEvent."""

    event_id: str
    occurred_at: str
    source: EventSource
    trace: EventTrace
    seq: int
    kind: str
    payload: dict = field(default_factory=dict)
    metadata: dict | None = None  # source-native mirror ONLY, no new semantics

    def to_dict(self) -> dict:
        return _drop_absent({
            "event_id": self.event_id,
            "occurred_at": self.occurred_at,
            "source": self.source.to_dict(),
            "trace": self.trace.to_dict(),
            "seq": self.seq,
            "kind": self.kind,
            "payload": dict(self.payload),
            "metadata": dict(self.metadata) if self.metadata is not None else None,
        })

    @classmethod
    def from_dict(cls, d: dict, strict: bool = True) -> "CanonicalEvent":
        """Materialize a dict, enforcing the iron laws. Violations raise
        ValueError. strict=False only relaxes the *unknown field* rules
        (extras are dropped); raw_ref, kind and status vocabulary are
        enforced in every mode."""
        if not isinstance(d, dict):
            raise ValueError(f"CanonicalEvent.from_dict expects a dict, got {type(d).__name__}")
        known = ("event_id", "occurred_at", "source", "trace", "seq",
                 "kind", "payload", "metadata")
        extra = set(d) - set(known)
        if extra:
            if strict:
                raise ValueError(f"undefined CanonicalEvent field(s): {sorted(extra)}")
            d = {k: v for k, v in d.items() if k in known}
        for req in ("event_id", "occurred_at", "source", "trace", "seq",
                    "kind", "payload"):
            if req not in d:
                raise ValueError(f"missing required field '{req}'")

        kind = d["kind"]
        if kind not in KINDS:
            raise ValueError(f"unknown kind {kind!r}; KINDS = {list(KINDS)}")
        if not isinstance(d["seq"], int) or isinstance(d["seq"], bool) or d["seq"] < 0:
            raise ValueError(f"seq must be an integer >= 0, got {d['seq']!r}")

        source = _source_from_dict(d["source"], strict)
        trace = _trace_from_dict(d["trace"], strict)
        payload = _payload_from_dict(kind, d["payload"], strict)

        metadata = d.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            raise ValueError("metadata must be an object when present")

        return cls(
            event_id=d["event_id"],
            occurred_at=d["occurred_at"],
            source=source,
            trace=trace,
            seq=d["seq"],
            kind=kind,
            payload=payload,
            metadata=metadata,
        )


@dataclass
class RawEvent:
    """Raw Event Store record == components/schemas.RawEvent.
    `payload` is the source's bytes as received — never rewritten
    (contracts/storage-policy.md)."""

    raw_id: str  # 'raw://' + dataset_id + '/' + event_id
    received_at: str
    dataset_id: str
    runtime: str
    native_id: str
    payload: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return _drop_absent(asdict(self))


# ----------------------------------------------------------- from_dict parts

_SOURCE_REQUIRED = ("runtime", "native_id", "native_type", "raw_ref")
_TRACE_FIELDS = ("run_id", "stage_id", "worker_id", "parent_worker_id")


def _check_obj(value: Any, required: tuple, allowed: tuple, what: str, strict: bool) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{what} must be an object, got {type(value).__name__}")
    missing = [k for k in required if k not in value or value[k] is None]
    if missing:
        raise ValueError(f"{what} missing required field(s): {missing}")
    unknown = set(value) - set(allowed)
    if unknown:
        if strict:
            raise ValueError(f"{what} has undefined field(s): {sorted(unknown)}")
        value = {k: v for k, v in value.items() if k in allowed}
    return value


def _source_from_dict(value: Any, strict: bool) -> EventSource:
    src = _check_obj(value, _SOURCE_REQUIRED, _SOURCE_REQUIRED, "source", strict)
    raw_ref = src["raw_ref"]
    if not isinstance(raw_ref, str) or not raw_ref.startswith("raw://"):
        raise ValueError(f"source.raw_ref must match '^raw://' (iron law 3), got {raw_ref!r}")
    return EventSource(runtime=src["runtime"], native_id=src["native_id"],
                       native_type=src["native_type"], raw_ref=raw_ref)


def _trace_from_dict(value: Any, strict: bool) -> EventTrace:
    tr = _check_obj(value, ("run_id",), _TRACE_FIELDS, "trace", strict)
    return EventTrace(run_id=tr["run_id"], stage_id=tr.get("stage_id"),
                      worker_id=tr.get("worker_id"),
                      parent_worker_id=tr.get("parent_worker_id"))


def _usage_from_dict(value: Any, strict: bool) -> dict:
    """Validate the optional run_status `usage` object (v0.0.8 T1). Type
    errors and negative counts raise in EVERY mode — a corrupt fact is a
    violation, not an unknown field; only an unlisted KEY relaxes under
    strict=False, mirroring the module's documented strictness rule."""
    if not isinstance(value, dict):
        raise ValueError(
            f"payload.usage must be an object when present, got "
            f"{type(value).__name__}")
    unknown = set(value) - _USAGE_FIELDS
    if unknown:
        if strict:
            raise ValueError(
                f"payload.usage has undefined field(s): {sorted(unknown)} "
                "(RunStatusPayload.usage, additionalProperties false)")
        value = {k: v for k, v in value.items() if k in _USAGE_FIELDS}
    for f in _USAGE_INT_FIELDS:
        if f in value:
            v = value[f]
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                raise ValueError(
                    f"payload.usage.{f} must be an integer >= 0, got {v!r}")
    for f in _USAGE_NUMBER_FIELDS:
        if f in value:
            v = value[f]
            if (isinstance(v, bool) or not isinstance(v, (int, float))
                    or v < 0):
                raise ValueError(
                    f"payload.usage.{f} must be a number >= 0, got {v!r}")
    for f in _USAGE_STRING_FIELDS:
        if f in value and not isinstance(value[f], str):
            raise ValueError(
                f"payload.usage.{f} must be a string, got {value[f]!r}")
    return dict(value)


def _payload_from_dict(kind: str, value: Any, strict: bool) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"payload must be an object, got {type(value).__name__}")
    allowed = _PAYLOAD_FIELDS[kind]
    unknown = set(value) - allowed
    if unknown:
        if strict:
            raise ValueError(
                f"payload for kind '{kind}' has undefined field(s): {sorted(unknown)} "
                f"(component {PAYLOAD_BY_KIND[kind]}, additionalProperties false)")
        value = {k: v for k, v in value.items() if k in allowed}
    if kind in _STATUS_PAYLOAD_KINDS and "status" in value:
        # Absent status stays absent — never filled with `done` (iron law 1).
        if value["status"] not in STATUSES:
            raise ValueError(
                f"payload.status {value['status']!r} outside closed vocabulary {list(STATUSES)}")
    if kind == "stage_marker" and "stage_kind" in value:
        if value["stage_kind"] not in _STAGE_KINDS:
            raise ValueError(
                f"payload.stage_kind {value['stage_kind']!r} not in {sorted(_STAGE_KINDS)}")
    if kind == "run_status" and "usage" in value:
        # v0.0.8 T1 additive OPTIONAL token rollup (owner ruling 1B).
        value = {**value, "usage": _usage_from_dict(value["usage"], strict)}
    return dict(value)

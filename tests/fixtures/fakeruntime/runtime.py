"""The four-piece fake runtime (v0.0.4 T1 proof fixture — test tree only,
never shipped, never registered at import — tests/test_extensibility_fake_
runtime.py registers it explicitly through the PUBLIC registry API).

Synthetic corpus: two runs, seven rows — enough shape coverage to make the
pipeline ask every stage of a second runtime a question:

  fake-run-alpha  fingerprint-bearing dev run: run_started (whose RAW twin
                  carries the MARKER — §Full-Text: the scan reads raw, not
                  the canonical excerpt), a tool_call/tool_result pair for
                  a LISTED tool (READ), a pair for an UNLISTED tool (the
                  UNKNOWN path of §Mapping), run_status done.
  fake-run-beta   no fingerprint, no tools, run_status running — the honest
                  `unrecognized` methodology + dev_activity-absent shapes.

Honest gaps (the guide's §Gaps list, demonstrated here): the fake has no
worker plane (no worker_spawned/worker_status -> one root stage only), no
artifact (iron law 2: no stable carrier in the synthetic format), and no
cross-row status computation — context_from_raws is {} and every fact sits
inline per row, so the replay equation derive_all(raw)==canonical holds
trivially. The canonicalizer never truncates (corpus strings are short);
caps are the runtime's duty, not the pipeline's.
"""
import re
from pathlib import Path

from argus import events
from argus.backend import runtimes_registry

RUNTIME_ID = "fakeruntime"

#: the fingerprint marker text embedded in alpha's raw rows (§Evidence);
#: a runtime declares its methodology markers with a regex, same contract
#: the superpowers adapter's _MARKER_RE obeys.
MARKER = "fakeruntime:marker"
FINGERPRINT = re.compile(r"fakeruntime:[a-z]+")

#: ledger mirroring the hermes reader's WARNINGS (reliability-spec:
#: refusals are logged, never swallowed) — a third party's warn() may be
#: any sink; the pipeline only calls it.
WARNINGS: list[str] = []

MAPS_DIR = Path(__file__).parent / "maps"
MAPPING_VERSION = "fakeruntime-v1"

_TS0 = "2026-11-20T00:00:0%d+00:00"


# --------------------------------------------------------------- the reader
def read(home, dataset_id):
    """Stream synthetic raw dicts — the fake's whole 'state' is this list.
    Contract of a reader (§Reader in the guide): yield RawEvent-shaped
    dicts with a PROVISIONAL raw_id (the importer replaces it with the
    manifest id, ruling R1), verbatim payload, runtime == RUNTIME_ID.
    ``home`` is an opaque locator; the fake ignores it (hermes reads a
    state.db path from it)."""
    rows = [
        {"row": "start", "task": "fake-run-alpha", "title": "alpha task",
         "text": f"booted under {MARKER} — full raw text stays here"},
        {"row": "call", "task": "fake-run-alpha", "tool": "fake_read",
         "ok": True},
        {"row": "call", "task": "fake-run-alpha", "tool": "fake_mystery",
         "ok": False},
        {"row": "close", "task": "fake-run-alpha", "status": "done"},
        {"row": "start", "task": "fake-run-beta", "title": "beta task",
         "text": "no markers here"},
        {"row": "msg", "task": "fake-run-beta", "role": "assistant",
         "text": "beta thinking out loud"},
        {"row": "close", "task": "fake-run-beta", "status": "running"},
    ]
    for i, payload in enumerate(rows):
        yield {
            "raw_id": f"raw://{dataset_id}/{events.new_event_id()}",
            "received_at": _TS0 % (i % 10),
            "dataset_id": dataset_id,
            "runtime": RUNTIME_ID,
            "native_id": str(100 + i),
            "payload": payload,
        }


# ------------------------------------------------------------- the normalizer
def canonicalize(raw):
    """One synthetic row -> 1..2 CanonicalEvent dicts MINUS event_id/seq
    (rulings R1/R4 — the importer's job, exactly like every runtime)."""
    payload = raw["payload"]
    kind = payload["row"]
    base = {"occurred_at": raw["received_at"],
            "source": events.EventSource(
                runtime=RUNTIME_ID, native_id=raw["native_id"],
                native_type=kind, raw_ref=raw["raw_id"]).to_dict(),
            "trace": events.EventTrace(
                run_id=payload["task"]).to_dict()}
    if kind == "start":
        return [{**base, "kind": "run_started",
                 "payload": {"title": payload["title"], "model": "fake-1",
                             "runtime_version": "0.1"}}]
    if kind == "msg":
        return [{**base, "kind": "message",
                 "payload": {"role": payload["role"],
                             "text": payload["text"]}}]
    if kind == "close":
        return [{**base, "kind": "run_status",
                 "payload": {"status": payload["status"]}}]
    # kind == "call": ONE row, TWO events — the pair the activity index and
    # the query-side FIFO pairing (query._tool_rows) consume.
    call = {**base, "kind": "tool_call",
            "payload": {"name": payload["tool"], "args_excerpt": "{}"}}
    result = {**base, "kind": "tool_result",
              "payload": {"name": payload["tool"], "ok": bool(payload["ok"]),
                          "text_excerpt": "result excerpt"}}
    return [call, result]


# ---------------------------------------------------- importer helper fns
def native_type_of(payload):
    """Manifest key type part (ruling R1): '<row type>:<native_id>'."""
    return str(payload.get("row", "row"))


def context_from_raws(raws):
    """The fake's facts are inline — no cross-row context exists (replay
    still exact: derive_all(raw) == canonical with an empty context)."""
    return {}


def row_order(raw):
    """R4 tiebreak shape (int, float, str) — the guide requires this exact
    comparability so mixed-runtime seq assignment never TypeError-s."""
    try:
        mid = float(raw["native_id"])
    except (TypeError, ValueError):
        mid = 0.0
    return (0, mid, "")


def warn(message):
    WARNINGS.append(message)


# ------------------------------------------------------------- registration
def make_spec():
    return runtimes_registry.RuntimeSpec(
        runtime_id=RUNTIME_ID,
        canonicalize=canonicalize,
        read=read,
        native_type_of=native_type_of,
        context_from_raws=context_from_raws,
        row_order=row_order,
        warn=warn,
        maps_dir=MAPS_DIR,
        mapping_version=MAPPING_VERSION,
        fingerprints={"fakeruntime": FINGERPRINT},
        reader_hint="tests/fixtures/fakeruntime (synthetic, test-only)",
    )


def register():
    """A third party integrates with exactly this call — the same public
    API argus/backend/normalizers/hermes.py uses at its module tail."""
    runtimes_registry.register(make_spec())


def unregister():
    """Test hygiene: leave the process registry as it was (FINGERPRINTS
    identity is global state; tests/test_backend_interpretation.py pins
    its exact built-in content)."""
    return runtimes_registry.unregister(RUNTIME_ID)

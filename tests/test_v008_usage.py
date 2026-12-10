"""v0.0.8 T1 — optional `usage` on run_status payloads (owner ruling 1B).

Additive Event Protocol touch: the run_status terminal payload gains an
OPTIONAL `usage` object aggregated at read time from the Hermes state.db
`session_model_usage` table (per-model rows, SUM over an explicit
(model, billing_provider) order so float accumulation is bit-deterministic
across replays — Review Focus 1). The Event Kind vocabulary (9), every
required list, and the live push arm (collector/mapper.py:179 — untouched)
stay as they were: push-side events carry NO usage; the import/reconcile
arms backfill it (final consistency).

Nail map (brief Step 1):
  (a) validator: accepts a legal usage, rejects negatives / wrong types /
      unknown keys (closed field set — additionalProperties false);
  (b) double-import of the SAME usage-bearing home lands all-duplicate,
      zero id-conflict, and two fresh stores from the same db are
      bit-identical (SUM order determinism);
  (c) degradation paths: table absent / table empty / all-NULL column ->
      the key is ABSENT (absent != 0, never an empty object); a source
      without state.db (derive_all replay, context-less canonicalize)
      must never invent a SUM;
  (d) openapi RUN face purely additive: the required lists diff ZERO
      lines against refs/tags/v0.0.7.1^{commit}.
Plus the cross-arm nail the brief's Review Focus demands: fact_sig bridges
a live run_status (no usage) and the db canonicalization of the same fact
(usage present), so the reconcile arm's backfill never dead-letters a
settled live slot.
"""
import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path

import pytest
import yaml

from argus import events as events_mod
from argus.backend import ingest
from argus.backend.importer import derive_all, import_home
from argus.backend.normalizers.hermes import canonicalize
from argus.backend.storage import Store
from collector.config import CollectorConfig
from collector.reconciler import Reconciler, fact_sig

from conftest import assistant, make_real_format_home, user

REPO = Path(__file__).resolve().parent.parent
OPENAPI_PATH = REPO / "contracts" / "argus.openapi.yaml"
DOC = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
Schemas = DOC["components"]["schemas"]
BY_KIND = DOC["x-argus-payload-by-kind"]

#: the eight additive sub-fields (brief Interfaces, verbatim).
USAGE_FIELDS = ("input_tokens", "output_tokens", "cache_read_tokens",
                "cache_write_tokens", "reasoning_tokens",
                "estimated_cost_usd", "actual_cost_usd", "cost_source")

#: schema shape VERIFIED@2026-12-04 PRAGMA table_info against the sandbox's
#: own /root/replay-home/state.db (the table the design doc cites exists,
#: 7 rows, cols session_id/model/billing_provider/.../cost_source).
USAGE_TABLE_DDL = """
CREATE TABLE session_model_usage (
    session_id TEXT,
    model TEXT,
    billing_provider TEXT DEFAULT '',
    input_tokens INTEGER,
    output_tokens INTEGER,
    cache_read_tokens INTEGER,
    cache_write_tokens INTEGER,
    reasoning_tokens INTEGER,
    estimated_cost_usd REAL,
    actual_cost_usd REAL,
    cost_source TEXT
)
"""

_USAGE_INSERT = (
    "INSERT INTO session_model_usage (session_id, model, billing_provider,"
    " input_tokens, output_tokens, cache_read_tokens, cache_write_tokens,"
    " reasoning_tokens, estimated_cost_usd, actual_cost_usd, cost_source)"
    " VALUES (?,?,?,?,?,?,?,?,?,?,?)")


def base_event() -> dict:
    """A known-valid CanonicalEvent straight from the contract examples."""
    return json.loads(
        (REPO / "contracts" / "examples" / "valid-one-event.json").read_text(
            encoding="utf-8"))


def run_status_event(payload: dict) -> dict:
    d = base_event()
    d["kind"] = "run_status"
    d["payload"] = payload
    return d


def usage_home(tmp_path, rows=(), drop_table=False, sessions=None):
    """Mirror home: real-format sessions/messages plus the usage table."""
    sessions = sessions if sessions is not None else [
        {"id": "u-root", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:01:00", "end_reason": "cli_close",
         "model": "m-a",
         "messages": [user("go", ts="2026-01-01T10:00:00"),
                      assistant("done", ts="2026-01-01T10:01:00")]},
        {"id": "u-child", "parent": "u-root",
         "started_at": "2026-01-01T10:00:31",
         "ended_at": "2026-01-01T10:01:00", "end_reason": "agent_close",
         "model": "m-a",
         "messages": [user("child task", ts="2026-01-01T10:00:31"),
                      assistant("done", ts="2026-01-01T10:01:00")]},
    ]
    home = make_real_format_home(tmp_path / "home", sessions=sessions)
    con = sqlite3.connect(home / "state.db")
    if not drop_table:
        con.execute(USAGE_TABLE_DDL)
        for row in rows:
            con.execute(_USAGE_INSERT, row)
    con.commit()
    con.close()
    return home


DEFAULT_ROWS = [
    # (session_id, model, provider, in, out, cr, cw, rt, est, act, source)
    ("u-root", "m-a", "openai-api", 100, 20, 500, 7, 3, 0.01, 0.02, "api"),
    ("u-root", "m-b", "", 50, 10, 0, 0, 0, None, None, None),
    ("u-child", "m-a", "openai-api", 5, 1, 0, 0, 0, 0.0, 0.0, "none"),
]

EXPECTED_USAGE = {"input_tokens": 150, "output_tokens": 30,
                  "cache_read_tokens": 500, "cache_write_tokens": 7,
                  "reasoning_tokens": 3, "estimated_cost_usd": 0.01,
                  "actual_cost_usd": 0.02, "cost_source": "api"}


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def status_payloads(store):
    """[(kind, payload)] over the canonical plane, run/worker status only,
    ordered deterministically by run id (the Store's own read face)."""
    out = []
    for run in store.run_ids():
        for ev in store.canonical_by_run(run, limit=1000):
            if ev["kind"] in ("run_status", "worker_status"):
                out.append((ev["kind"], ev["payload"]))
    return out


def run_status_by_run(store):
    out = []
    for run in store.run_ids():
        for ev in store.canonical_by_run(run, limit=1000):
            if ev["kind"] == "run_status":
                out.append((ev["trace"]["run_id"], ev["payload"]))
    return out


# --------------------------------------------------- (a) validator surface

def test_validator_accepts_full_usage():
    ev = events_mod.CanonicalEvent.from_dict(
        run_status_event({"status": "done", "usage": dict(EXPECTED_USAGE)}))
    assert ev.payload["usage"] == EXPECTED_USAGE


def test_validator_accepts_partial_usage():
    ev = events_mod.CanonicalEvent.from_dict(
        run_status_event({"status": "done", "usage": {"input_tokens": 5}}))
    assert ev.payload["usage"] == {"input_tokens": 5}


def test_validator_accepts_run_status_without_usage():
    """Additive: the pre-v0.0.8 payload face validates exactly as before."""
    ev = events_mod.CanonicalEvent.from_dict(
        run_status_event({"status": "done", "end_reason": "cli_close"}))
    assert "usage" not in ev.payload


@pytest.mark.parametrize("field", ("input_tokens", "output_tokens",
                                   "cache_read_tokens", "cache_write_tokens",
                                   "reasoning_tokens"))
def test_validator_rejects_negative_token_counts(field):
    with pytest.raises(ValueError, match=field):
        events_mod.CanonicalEvent.from_dict(
            run_status_event({"status": "done", "usage": {field: -1}}))


@pytest.mark.parametrize("field", ("estimated_cost_usd", "actual_cost_usd"))
def test_validator_rejects_negative_costs(field):
    with pytest.raises(ValueError, match=field):
        events_mod.CanonicalEvent.from_dict(
            run_status_event({"status": "done", "usage": {field: -0.01}}))


def test_validator_rejects_bool_as_token_count():
    with pytest.raises(ValueError, match="input_tokens"):
        events_mod.CanonicalEvent.from_dict(
            run_status_event({"status": "done", "usage": {"input_tokens": True}}))


def test_validator_rejects_string_token_count():
    with pytest.raises(ValueError, match="output_tokens"):
        events_mod.CanonicalEvent.from_dict(
            run_status_event({"status": "done", "usage": {"output_tokens": "12"}}))


def test_validator_rejects_non_numeric_cost():
    with pytest.raises(ValueError, match="estimated_cost_usd"):
        events_mod.CanonicalEvent.from_dict(
            run_status_event({"status": "done",
                              "usage": {"estimated_cost_usd": "free"}}))


def test_validator_rejects_non_string_cost_source():
    with pytest.raises(ValueError, match="cost_source"):
        events_mod.CanonicalEvent.from_dict(
            run_status_event({"status": "done", "usage": {"cost_source": 1}}))


def test_validator_rejects_unknown_usage_key():
    with pytest.raises(ValueError, match="surprise"):
        events_mod.CanonicalEvent.from_dict(
            run_status_event({"status": "done",
                              "usage": {"surprise": 1}}))


def test_validator_rejects_non_object_usage():
    with pytest.raises(ValueError, match="usage"):
        events_mod.CanonicalEvent.from_dict(
            run_status_event({"status": "done", "usage": 42}))


def test_validator_rejects_usage_on_other_kinds():
    """1B hangs usage on run_status ONLY — worker_status stays the frozen
    {status} face (the 9-kind vocabulary and every other payload untouched)."""
    with pytest.raises(ValueError, match="undefined field"):
        events_mod.CanonicalEvent.from_dict({
            **base_event(), "kind": "worker_status",
            "payload": {"status": "done", "usage": {"input_tokens": 1}}})


def test_payload_field_sets_mirror_schema():
    """The events.py _PAYLOAD_FIELDS mirror equals the schema properties for
    all nine kinds (the module's stated consistency contract, extended by
    this blade's usage key)."""
    from argus.events import _PAYLOAD_FIELDS
    for kind, comp in BY_KIND.items():
        assert _PAYLOAD_FIELDS[kind] == set(Schemas[comp]["properties"]), kind


# --------------------------------------------- (b) import arm + idempotence

def test_import_attaches_aggregated_usage(store, tmp_path):
    home = usage_home(tmp_path, DEFAULT_ROWS)
    res = import_home(store, home, dataset_id="du")
    assert res["accepted"] > 0 and res["rejected"] == 0
    got = {run: payload for run, payload in run_status_by_run(store)
           if run == "u-root"}
    (payload,) = got.values()
    assert payload["usage"] == EXPECTED_USAGE


def test_double_import_same_store_zero_conflict(store, tmp_path):
    """Review Focus 1: usage inside the payload must not break the replay
    idempotence comparison — second import lands all-duplicate, ZERO
    rejected (no id-conflict), byte-for-byte stable payloads."""
    home = usage_home(tmp_path, DEFAULT_ROWS)
    r1 = import_home(store, home, dataset_id="du")
    first = json.dumps(status_payloads(store), sort_keys=True)
    r2 = import_home(store, home, dataset_id="du")
    assert r2["accepted"] == 0 and r2["rejected"] == 0
    assert r2["duplicate"] == r1["accepted"]
    again = json.dumps(status_payloads(store), sort_keys=True)
    assert again == first, "re-import rewrote a payload — SUM not stable"


def test_two_stores_from_same_home_bit_identical(tmp_path):
    """SUM order determinism: the (model, billing_provider) explicit sort
    makes two independent imports of one db byte-identical."""
    home = usage_home(tmp_path / "a", DEFAULT_ROWS)
    sa, sb = Store(tmp_path / "a.db"), Store(tmp_path / "b.db")
    try:
        import_home(sa, home, dataset_id="du")
        import_home(sb, home, dataset_id="du")
        da = json.dumps(status_payloads(sa), sort_keys=True)
        db_ = json.dumps(status_payloads(sb), sort_keys=True)
        assert da == db_
    finally:
        sa.close()
        sb.close()


#: F-T1-R1 mechanism nail. Rows 1-2 deliberately SHARE the full ORDER BY
#: key (session_id, model, billing_provider) — the tie case — and row 3
#: completes a unique-key tier sequence whose naive float SUM is
#: order-sensitive: (0.1+0.2)+0.3 == 0.6000000000000001 but
#: (0.3+0.2)+0.1 == 0.6 (verified probe, SQLite 3.46.1).
PERM_ROWS = [
    # (session_id, model, provider, in, out, cr, cw, rt, est, act, source)
    ("u-root", "m-a", "openai-api", 10, 1, 0, 0, 0, 0.1, None, "api"),
    ("u-root", "m-a", "openai-api", 20, 2, 0, 0, 0, 0.2, None, "api"),
    ("u-root", "m-b", "openai-api", 30, 3, 0, 0, 0, 0.3, None, "api"),
]


def test_two_homes_opposite_insertion_order_bit_identical(tmp_path):
    """F-T1-R1: the ORDER BY in _session_usage (hermes.py) is load-bearing,
    pinned at the MECHANISM face, not only at the observable face.

    Two homes carry the SAME logical usage rows but INSERT them in
    OPPOSITE physical order. With the sort, the canonical
    (session_id, model, billing_provider) accumulation order is identical
    and the two stores' run_status payload dumps are byte-equal. Without
    the sort, SQLite returns rowid (physical) order, the float SUM runs
    forward vs reversed, and the est tier diverges
    0.6000000000000001 vs 0.6 — this test goes RED if the ORDER BY is
    bypassed (mutation-proven; the same-DB tests above cannot see that
    because one home has one physical order either way).

    Tie-case note (recorded choice): the ORDER BY key is a total order ONLY
    while (session_id, model, billing_provider) is unique — true in the
    real state.db table, ABSENT in the synthetic USAGE_TABLE_DDL here.
    SQLite's sorter is not stable across equal keys (probe: reversed
    insertion returns the pair as [0.2, 0.1]), so determinism under a tie
    rests on IEEE-754 ADDITION COMMUTIVITY, not on key order: rows 1-2 tie
    and only swap the FIRST two addends, and (a+b)+c == (b+a)+c bit-for-bit,
    so the dumps stay byte-equal under either tie order. Chosen option:
    documented tie behavior + this pin, NOT a code-level secondary sort —
    a tie of >=3 rows with DISTINCT real values could still diverge under
    any physical order, and that shape is unreachable in the real table by
    its uniqueness constraint; the minimal honest nail is the pairwise tie
    plus the note, leaving production code untouched in this test-only
    blade."""
    home_a = usage_home(tmp_path / "a", PERM_ROWS)
    home_b = usage_home(tmp_path / "b", list(reversed(PERM_ROWS)))
    sa, sb = Store(tmp_path / "a.db"), Store(tmp_path / "b.db")
    try:
        ra = import_home(sa, home_a, dataset_id="du")
        rb = import_home(sb, home_b, dataset_id="du")
        assert ra["accepted"] > 0 and rb["accepted"] > 0
        assert ra["rejected"] == 0 and rb["rejected"] == 0
        da = json.dumps(status_payloads(sa), sort_keys=True)
        db_ = json.dumps(status_payloads(sb), sort_keys=True)
        assert da == db_, ("insertion-order permutation changed the usage "
                           "SUM — the ORDER BY in _session_usage is gone "
                           "or broken")
        # bind the mechanism without needing the mutation: the pinned dump
        # must carry the FORWARD canonical accumulation of the est tier
        # (reversed physical order without the sort would dump 0.6)
        for store_ in (sa, sb):
            (payload,) = [p for r, p in run_status_by_run(store_)
                          if r == "u-root"]
            assert payload["usage"]["estimated_cost_usd"] == 0.1 + 0.2 + 0.3
            assert payload["usage"]["input_tokens"] == 60
    finally:
        sa.close()
        sb.close()


def test_child_worker_status_never_carries_usage(store, tmp_path):
    home = usage_home(tmp_path, DEFAULT_ROWS)
    import_home(store, home, dataset_id="du")
    assert all("usage" not in p for kind, p in status_payloads(store)
               if kind == "worker_status")


# ------------------------------------------------ (c) honest-degradation

def test_home_without_usage_table_key_absent_green(store, tmp_path):
    """The 舊庫 path: table absent -> import GREEN, run_status carries NO
    usage key (never 0, never a crash)."""
    home = usage_home(tmp_path, drop_table=True)
    res = import_home(store, home, dataset_id="dd")
    assert res["accepted"] > 0 and res["rejected"] == 0
    assert all("usage" not in p for _k, p in status_payloads(store))


def test_empty_usage_table_key_absent(store, tmp_path):
    home = usage_home(tmp_path, rows=())
    res = import_home(store, home, dataset_id="de")
    assert res["rejected"] == 0
    assert all("usage" not in p for _k, p in status_payloads(store))


def test_all_null_column_group_absent_others_present(store, tmp_path):
    home = usage_home(
        tmp_path,
        rows=[("u-root", "m-a", "", 10, 2, None, None, None, None, None,
               "api")])
    import_home(store, home, dataset_id="dn")
    (payload,) = [p for r, p in run_status_by_run(store)
                  if r == "u-root"]
    assert payload["usage"] == {"input_tokens": 10, "output_tokens": 2,
                                "cost_source": "api"}


def test_mixed_cost_source_is_dropped_not_invented(store, tmp_path):
    """No single label exists across disagreeing rows -> honest absence."""
    home = usage_home(tmp_path, rows=[
        ("u-root", "m-a", "", 1, 1, 0, 0, 0, 0.0, 0.0, "api"),
        ("u-root", "m-b", "", 1, 1, 0, 0, 0, 0.0, 0.0, "cache"),
    ])
    import_home(store, home, dataset_id="dm")
    (payload,) = [p for r, p in run_status_by_run(store)
                  if r == "u-root"]
    assert "cost_source" not in payload["usage"]
    assert payload["usage"]["input_tokens"] == 2


def test_contextless_canonicalize_never_invents_usage():
    """Pure import sources WITHOUT state.db (context-less canonicalize, the
    context_from_raws replay shape) must not conjure a SUM."""
    raw = {"raw_id": "raw://dj/0190a1b2-c3d4-7000-8000-000000000001",
           "received_at": "2026-01-01T10:00:00+00:00", "dataset_id": "dj",
           "runtime": "hermes", "native_id": "s1",
           "payload": {"id": "s1", "parent_session_id": None,
                       "started_at": 1767261600.0, "ended_at": 1767261660.0,
                       "end_reason": "cli_close", "model": "m",
                       "title": None, "source": "oneshot"}}
    evs = canonicalize(raw)
    status = [e for e in evs if e["kind"] == "run_status"]
    assert status and all("usage" not in e["payload"] for e in status)


def test_derive_all_replay_from_raw_store_omits_usage(store, tmp_path):
    """RF3 honesty: the raw plane verbatimity forbids stashing usage rows;
    a replay rebuilt from raw alone therefore reports usage ABSENT — it
    must not fabricate a SUM it can no longer see, and must not raise."""
    home = usage_home(tmp_path, DEFAULT_ROWS)
    import_home(store, home, dataset_id="dr")
    replayed = list(derive_all(store))
    assert replayed, "the replay produced nothing"
    assert all("usage" not in ev["payload"]
               for ev in replayed if ev["kind"] == "run_status")


# ------------------------------------------- (d) openapi RUN-face additive

BASE_REF = "refs/tags/v0.0.7.1^{commit}"


def _base_doc():
    out = subprocess.run(
        ["git", "show", f"{BASE_REF}:contracts/argus.openapi.yaml"],
        cwd=str(REPO), capture_output=True, text=True, check=True)
    return yaml.safe_load(out.stdout)


@pytest.mark.skipif(not (REPO / ".git").exists(),
                    reason="F1 MINOR-2: git-history sentinel needs a .git "
                    "checkout; in git-less copies (sdist/tarball) SKIP "
                    "cleanly — the law stays ENFORCED wherever git exists")
def test_openapi_required_lists_zero_diff_vs_base():
    """1B discipline: required lists NEVER move. Every component that
    existed at v0.0.7.1 carries a byte-identical required list today."""
    # v0.0.10.2 Knife-3 EXEMPTION (OWNER「H4做」12/10, plan
    # 2026-12-10-v00102-h4-tristate.md): ToolResultPayload's required list
    # [ok] -> absent BY OWNER RULING — the ONE approved drift; the pure
    # relaxation keeps every previously-valid payload valid (ok is now
    # OPTIONAL tristate). All other components: required NEVER move.
    base = _base_doc()["components"]["schemas"]
    for name, sch in base.items():
        if name == "ToolResultPayload":
            assert Schemas["ToolResultPayload"].get("required", []) == [], \
                "H4 amendment must be the ONLY change: required relaxed, not replaced"
            continue
        want = sch.get("required", [])
        got = Schemas.get(name, {}).get("required", [])
        assert got == want, f"{name}: required list drifted vs {BASE_REF}"


@pytest.mark.skipif(not (REPO / ".git").exists(),
                    reason="F1 MINOR-2: git-history sentinel needs a .git "
                    "checkout; in git-less copies (sdist/tarball) SKIP "
                    "cleanly — the law stays ENFORCED wherever git exists")
def test_openapi_run_status_payload_additive_shape():
    rs = Schemas["RunStatusPayload"]
    assert rs["required"] == ["status"]
    assert rs["additionalProperties"] is False
    assert set(rs["properties"]) == {"status", "end_reason", "usage"}
    base_rs = _base_doc()["components"]["schemas"]["RunStatusPayload"]
    # the BASE-era property face is byte-frozen — only `usage` is new
    assert {k: v for k, v in rs["properties"].items() if k != "usage"} \
        == base_rs["properties"]
    usage = rs["properties"]["usage"]
    assert usage["type"] == "object"
    assert usage["additionalProperties"] is False
    assert "usage" not in usage.get("required", [])
    assert set(usage["properties"]) == set(USAGE_FIELDS)
    for f in USAGE_FIELDS[:5]:
        assert usage["properties"][f] == {"type": "integer", "minimum": 0}, f
    for f in USAGE_FIELDS[5:7]:
        assert usage["properties"][f] == {"type": "number", "minimum": 0}, f
    assert usage["properties"]["cost_source"] == {"type": "string"}


# ------------------------------------------------ cross-arm sig bridge

def _live_run_status(seq=500):
    """What the untouched hooks arm pushes for the same finalized fact:
    no state.db handle at fire time -> no usage key."""
    return {
        "event_id": "01910000-0000-7000-8000-0000000000f1",
        "occurred_at": "2026-01-01T10:01:00+00:00",
        "source": {"runtime": "hermes", "native_id": "u-root",
                   "native_type": "session",
                   "raw_ref": "raw://live/01910000-0000-7000-8000-0000000000f0"},
        "trace": {"run_id": "u-root"},
        "seq": seq,
        "kind": "run_status",
        "payload": {"status": "done", "end_reason": "cli_close"},
    }


def test_fact_sig_bridges_usage_on_run_status():
    with_usage = {**_live_run_status(),
                  "payload": {**_live_run_status()["payload"],
                              "usage": {"input_tokens": 1}}}
    assert fact_sig(_live_run_status()) == fact_sig(with_usage), \
        "usage made the arms' run_status sigs diverge (dead-letter storm)"
    # the exclusion is scoped to the usage KEY — any other run_status
    # payload drift still changes the sig (the bridge must not silently
    # widen past `usage`)
    drifted = {**_live_run_status(),
               "payload": {**_live_run_status()["payload"],
                           "end_reason": "agent_close"}}
    assert fact_sig(drifted) != fact_sig(_live_run_status())


def test_live_first_usage_backfill_never_dead_letters(tmp_path, store):
    """The dual-arm shape with a usage-bearing home: the live arm settled
    the run_status fact (no usage); the reconcile arm's usage-bearing
    mirror is sig-COVERED -> skipped, zero rejected, exactly one run_status
    in the canonical plane (no backfill dead-letter storm)."""
    home = usage_home(tmp_path, DEFAULT_ROWS)

    def door(events, origin):
        return ingest.ingest_events(store, {"events": events,
                                           "origin": origin})
    status, body = door([_live_run_status()], "live")
    assert status == 200
    assert body["results"][0]["disposition"] == "accepted"
    cfg = CollectorConfig(spool_path=tmp_path / "p" / "spool.jsonl",
                          base_url="http://door.invalid", background=False,
                          hermes_home=home)
    rec = Reconciler(cfg, home=home, post=door, ledger=[{
        "event_id": _live_run_status()["event_id"], "run_id": "u-root",
        "seq": 500, "kind": "run_status", "disposition": "accepted",
        "sig": fact_sig(_live_run_status()), "origin": "live",
        "at": "2026-01-01T10:01:01+00:00"}])
    stats = rec.tick()
    assert stats["rejected"] == 0, "usage drifted the arms apart (seq-conflict)"
    assert stats["skipped_covered"] >= 1
    assert len([1 for r, _p in run_status_by_run(store)
                if r == "u-root"]) == 1

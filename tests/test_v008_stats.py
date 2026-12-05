"""v0.0.8 T2 — stats_view aggregation deepening (plan Task 2).

Six additive faces on GET /api/v1/stats — PURE read-time derivation (R-B:
zero storage writes, zero touch of the interpretation comparison tuple):

    by_tool, worker_perf, failure_facets, bottleneck, trends, tokens

HONESTY LAWS this file pins (brief §Global Constraints):
  * every metric carries n/missing_n (or null == "nothing observed");
  * absent != 0 (no usage facts -> tokens all-null, missing_n = runs);
  * interrupted never folds into done (STATUS_MAP law);
  * no cause vocabulary anywhere in failure_facets (ruling 4A);
  * p50 is NEAREST-RANK (sorted, index (n-1)//2 — lower middle on even n),
    identical to the v0.0.4 duration law pinned in test_backend_stats.

TWIN SELECTION LAW (F-T1-R2 carry, plan §T1 landed interface): a run can
carry TWO run_status facts (live seq vs import seq) — one WITH usage, one
WITHOUT. stats resolves them ONCE per run:
  * run STATUS stays the existing terminal-event law (last-by-seq
    run_status of the main group — _group_status, untouched);
  * run USAGE is the LAST-BY-SEQ run_status fact that CARRIES a non-empty
    usage object; a usage-less twin never erases and never double-counts
    it. Import-first late-growth (probe A) keeps the stored (possibly
    stale) value — present-but-stale is a declared T6 CHANGELOG concern,
    not a stats invention.

HAND-COMPUTED CORPORA (per fixture below — every expected number derives
from the fixture's own table comment, never from running the code).

MUTATION KNIVES this file must catch:
  (a) picking usage from the LAST twin unconditionally (drops the
      usage-bearing earlier fact) -> tokens/trends missing here;
  (b) counting both twins -> n_runs_with_usage / bucket sums RED;
  (c) seq-adjacency pairing in by_tool (worker result answering a main
      call) -> ok_n/dur RED;
  (d) folding interrupted into done -> worker_perf RED;
  (e) dropping empty trend buckets -> boundaries tests RED;
  (f) 0 instead of null for absent tokens -> knife on the no-usage store;
  (g) FIRST-by-seq usage twin (mutant M1a / F-T2-R2) ->
      test_twin_double_carrying_run_takes_last_by_seq RED;
  (h) forced seq-ADJACENCY by_tool pairing (mutant M5 / F-T2-R3) ->
      test_by_tool_pairing_never_assumes_seq_adjacency RED;
  (i) exit_code_hist per-record (no event dedup; mutant M6 / F-T2-R4) ->
      test_exit_code_hist_re_quoted_result_event_counts_once RED;
  (j) trends range seeded from the string-MIN `since` (F-T2-R1 bug) ->
      test_trends_mixed_offset_cohort_equality RED;
  (k) by_tool pairing that grabs the GLOBALLY oldest unanswered call
      ignoring the name (final-review mutant B2b, M-B1) ->
      test_by_tool_pairing_keys_on_name_not_global_oldest RED.
  (l) v0.0.8 V-T (§7.5a): restoring the carrier-less null-gate on the
      trend COUNT buckets -> test_trends_empty_bucket_true_zero_kills_
      carrier_gate + the day-bucket renewal RED; dropping the I-3
      unbucketed ledger -> test_trends_unbucketed_runs_ledger RED.
"""
import hashlib
import json
from datetime import datetime, timedelta, timezone

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.query import TOKEN_COST_ABSENT_REASON, stats_view
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.events import new_event_id

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())
MARKER = "superpowers:brainstorming"


def validate(name, payload):
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def bus():
    return EventBus()


@pytest.fixture
def client(store, bus):
    with TestClient(create_app(store, bus)) as c:
        c.argus_bus = bus
        yield c


def mk_event(run="r1", seq=0, kind="message", payload=None, eid=None,
             ts=None, runtime="hermes", worker=None):
    eid = eid or new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-12-01T00:00:00+00:00",
        "source": {"runtime": runtime, "native_id": f"n-{eid[:8]}",
                   "native_type": "message", "raw_ref": f"raw://live/{eid}"},
        "trace": trace, "seq": seq, "kind": kind, "payload": payload,
    }


def batch(*events, origin="live"):
    return {"events": list(events), "origin": origin}


def post_ok(client, body):
    res = client.post("/ingest", json=body)
    assert res.status_code == 200, res.text
    return res.json()


def stats(client):
    body = client.get("/api/v1/stats").json()
    validate("StatsResponse", body)
    return body


# ------------------------------------------------------- tokens + twins law

# U-CORPUS (hand table; all 2026-12-01 UTC):
#  run  events                                                     usage
#  ---  --------------------------------------------------------  ----------------
#  u1   started 10:00:00 / run_status done usage{in:100,out:20}     one fact
#       @10:01:00 (seq1)
#  u2   started 11:00:00 / done usage{in:150,out:30,cache_read:5,   TWIN leg A
#       cache_write:2,reasoning:7,est:0.5,act:0.75,src:litellm}     (seq1, 11:01)
#       @11:01:00 / done NO usage @11:02:00 (seq2)                  TWIN leg B
#  u3   started 12:00:00 / failed @12:01:00 (no usage)              absent
#
# tokens: input 250, output 50, cache_read 5, reasoning 7,
#         cost_estimated 0.5, cost_actual 0.75,
#         n_runs_with_usage 2, missing_n 1        (u2 counted ONCE)
# missing.token: value 100+20+150+30+5+2+7=314 (grand total of every
#         token-field sum), n 2, missing_n 1, NO reason key (usage was
#         observed — 「來源未提供」 would be a lie here).
# missing.cost: value 0.75 (actuals preferred; no actual anywhere ->
#         estimated sum; none at all -> null), n 2, missing_n 1.


@pytest.fixture
def ucorpus(client):
    post_ok(client, batch(
        mk_event("u1", 0, kind="run_started", payload={"title": "u1"},
                 ts="2026-12-01T10:00:00+00:00"),
        mk_event("u1", 1, kind="run_status",
                 payload={"status": "done",
                          "usage": {"input_tokens": 100,
                                    "output_tokens": 20}},
                 ts="2026-12-01T10:01:00+00:00")))
    post_ok(client, batch(
        mk_event("u2", 0, kind="run_started", payload={"title": "u2"},
                 ts="2026-12-01T11:00:00+00:00"),
        mk_event("u2", 1, kind="run_status",
                 payload={"status": "done",
                          "usage": {"input_tokens": 150,
                                    "output_tokens": 30,
                                    "cache_read_tokens": 5,
                                    "cache_write_tokens": 2,
                                    "reasoning_tokens": 7,
                                    "estimated_cost_usd": 0.5,
                                    "actual_cost_usd": 0.75,
                                    "cost_source": "litellm"}},
                 ts="2026-12-01T11:01:00+00:00"),
        mk_event("u2", 2, kind="run_status", payload={"status": "done"},
                 ts="2026-12-01T11:02:00+00:00")))
    post_ok(client, batch(
        mk_event("u3", 0, kind="run_started", payload={"title": "u3"},
                 ts="2026-12-01T12:00:00+00:00"),
        mk_event("u3", 1, kind="run_status", payload={"status": "failed"},
                 ts="2026-12-01T12:01:00+00:00")))
    return client


def test_tokens_face_sums_selected_usage_facts_once(ucorpus):
    t = stats(ucorpus)["tokens"]
    assert t == {"input": 250, "output": 50, "cache_read": 5,
                 "reasoning": 7, "cost_estimated": 0.5,
                 "cost_actual": 0.75,
                 "n_runs_with_usage": 2, "missing_n": 1}


def test_twin_selection_never_double_counts(ucorpus):
    """KNIVES (a)+(b): usage rides the LAST-BY-SEQ fact that CARRIES a
    non-empty usage object; the usage-less later twin (import/live arm
    asymmetry, probe C) changes NOTHING: one run == one usage fact."""
    body = stats(ucorpus)
    assert body["tokens"]["n_runs_with_usage"] == 2
    assert body["tokens"]["input"] == 250       # 150 NOT 300
    assert body["totals"]["by_status"]["done"] == 2   # run status law intact


def test_twin_double_carrying_run_takes_last_by_seq(client):
    """KNIFE (g) = review mutant M1a (F-T2-R2): BOTH twins carry usage —
    111 at seq 1, 222 at seq 500 (probe-C shape with a usage-BEARING
    backfill). The LAST-BY-SEQ carrying fact wins, contributes exactly
    ONCE, and its OWN occurred_at places the tokens bucket; the dropped
    earlier fact's keys never leak in. A FIRST-by-seq mutant reddens
    this pin on both faces.
    Corpus dc1 (2026-12-01 UTC): started 10:00:00 / done+usage{in:111,
    out:11} @10:01 (seq1) / done+usage{in:222} @11:01 (seq500)."""
    post_ok(client, batch(
        mk_event("dc1", 0, kind="run_started", payload={"title": "dc1"},
                 ts="2026-12-01T10:00:00+00:00"),
        mk_event("dc1", 1, kind="run_status",
                 payload={"status": "done",
                          "usage": {"input_tokens": 111,
                                    "output_tokens": 11}},
                 ts="2026-12-01T10:01:00+00:00")))
    post_ok(client, batch(
        mk_event("dc1", 500, kind="run_status",
                 payload={"status": "done",
                          "usage": {"input_tokens": 222}},
                 ts="2026-12-01T11:01:00+00:00")))
    body = stats(client)
    assert body["tokens"]["input"] == 222       # LAST, never 111, never 333
    assert body["tokens"]["output"] is None     # selected fact lacks it:
                                                # absent != the dropped twin's 11
    assert body["tokens"]["n_runs_with_usage"] == 1
    assert body["tokens"]["missing_n"] == 0
    by_ts = {b["ts"]: b for b in body["trends"]["buckets"]}
    assert by_ts["2026-12-01T10:00:00+00:00"]["tokens_in"] is None
    assert by_ts["2026-12-01T11:00:00+00:00"]["tokens_in"] == 222


def test_missing_map_token_cost_honest_when_usage_present(ucorpus):
    """present-but-stale doctrine (F-T1-R2): the legacy reason string may
    only ship when the store truly observed NOTHING. u2/u3 carry a
    usage-less fact each or none -> n=2, value = grand totals, NO reason."""
    m = stats(ucorpus)["missing"]
    assert m["token"] == {"value": 314, "n": 2, "missing_n": 1}
    assert m["cost"] == {"value": 0.75, "n": 2, "missing_n": 1}


def test_tokens_absent_store_keeps_legacy_reason(client):
    """KNIFE (f): NO usage facts anywhere -> every token scalar null (never
    0), missing_n == runs, and the v0.0.7.1 honest-absence reason STAYS
    (the store-level claim: the source said nothing — live push arm)."""
    post_ok(client, batch(
        mk_event("n1", 0, kind="run_started", payload={},
                 ts="2026-12-01T10:00:00+00:00"),
        mk_event("n1", 1, kind="run_status", payload={"status": "done"},
                 ts="2026-12-01T10:01:00+00:00")))
    body = stats(client)
    assert body["tokens"] == {"input": None, "output": None,
                              "cache_read": None, "reasoning": None,
                              "cost_estimated": None, "cost_actual": None,
                              "n_runs_with_usage": 0, "missing_n": 1}
    assert body["missing"]["token"] == {"value": None, "n": 0,
                                        "missing_n": 1,
                                        "reason": TOKEN_COST_ABSENT_REASON}


def test_usage_only_costs_never_inflate_cost_value_from_tokens(client):
    """A usage fact with ONLY cost fields: token sums stay null (absent !=
    0) while cost reads the fact; missing.token value excludes nothing —
    it is the grand total of observed token fields, so null here."""
    post_ok(client, batch(
        mk_event("c1", 0, kind="run_started", payload={},
                 ts="2026-12-01T10:00:00+00:00"),
        mk_event("c1", 1, kind="run_status",
                 payload={"status": "done",
                          "usage": {"estimated_cost_usd": 0.25}},
                 ts="2026-12-01T10:01:00+00:00")))
    body = stats(client)
    assert body["tokens"]["input"] is None
    assert body["tokens"]["cost_estimated"] == 0.25
    assert body["tokens"]["cost_actual"] is None
    assert body["tokens"]["n_runs_with_usage"] == 1
    assert body["missing"]["token"]["value"] is None
    assert body["missing"]["cost"]["value"] == 0.25


def test_trends_token_buckets_place_usage_at_its_own_fact(ucorpus):
    """tokens_in/out ride the CHOSEN usage fact's occurred_at (event time,
    hour granularity: span 2h01m <= 7 days)."""
    buckets = stats(ucorpus)["trends"]["buckets"]
    by_ts = {b["ts"]: b for b in buckets}
    assert by_ts["2026-12-01T10:00:00+00:00"]["tokens_in"] == 100
    assert by_ts["2026-12-01T11:00:00+00:00"]["tokens_in"] == 150
    assert by_ts["2026-12-01T11:00:00+00:00"]["tokens_out"] == 30
    assert by_ts["2026-12-01T12:00:00+00:00"]["tokens_in"] is None


# ----------------------------------------------------------- by_tool law

# BT-CORPUS (run bt1 + worker w9, all 2026-12-05 UTC):
#  stream  call@ts            result@ts          ok      dur_ms
#  main    read_file 10:00:01 10:00:01.250       True     250
#  main    terminal  10:00:02 10:00:04           False   2000
#  main    terminal  10:00:05 -- (no result)     null     --  (pending)
#  w9      terminal  10:00:06 10:00:06.100       True     100
# KNIFE (c): the w9 result NEVER answers the main pending call (name-FIFO
# pairing stays stream-local — same discipline as _tool_rows/_pair_tool_calls).
# by_tool rows (sorted by name):
#   read_file: calls 1, ok_n 1, fail_n 0, p50 250
#   terminal:  calls 3, ok_n 1, fail_n 1, p50 = EVEN n [100, 2000] ->
#              nearest-rank lower middle = 100  (duration-law consistency)


@pytest.fixture
def btcorpus(client):
    def ev(run, seq, kind, payload, ts, worker=None):
        return mk_event(run, seq, kind=kind, payload=payload, ts=ts,
                        worker=worker)
    post_ok(client, batch(
        ev("bt1", 0, "run_started", {"title": "bt"},
           "2026-12-05T10:00:00+00:00"),
        ev("bt1", 1, "tool_call",
           {"name": "read_file", "args_excerpt": "{}"},
           "2026-12-05T10:00:01+00:00"),
        ev("bt1", 2, "tool_result",
           {"name": "read_file", "ok": True, "text_excerpt": "x"},
           "2026-12-05T10:00:01.250+00:00"),
        ev("bt1", 3, "tool_call",
           {"name": "terminal", "args_excerpt": "{}"},
           "2026-12-05T10:00:02+00:00"),
        ev("bt1", 4, "tool_result",
           {"name": "terminal", "ok": False, "text_excerpt": "boom"},
           "2026-12-05T10:00:04+00:00"),
        ev("bt1", 5, "tool_call",
           {"name": "terminal", "args_excerpt": "{}"},
           "2026-12-05T10:00:05+00:00"),
        ev("bt1", 6, "worker_spawned", {"goal_excerpt": "sub",
                                        "model": None},
           "2026-12-05T10:00:05.500+00:00", worker="w9"),
        ev("bt1", 7, "tool_call",
           {"name": "terminal", "args_excerpt": "{}"},
           "2026-12-05T10:00:06+00:00", worker="w9"),
        ev("bt1", 8, "tool_result",
           {"name": "terminal", "ok": True, "text_excerpt": "fine"},
           "2026-12-05T10:00:06.100+00:00", worker="w9"),
        ev("bt1", 9, "run_status", {"status": "done"},
           "2026-12-05T10:01:00+00:00")))
    return client


def test_by_tool_name_fifo_pairing_across_streams(btcorpus):
    rows = stats(btcorpus)["by_tool"]
    assert rows == [
        {"name": "read_file", "calls": 1, "ok_n": 1, "fail_n": 0,
         "p50_ms": 250},
        {"name": "terminal", "calls": 3, "ok_n": 1, "fail_n": 1,
         "p50_ms": 100},
    ]


def test_by_tool_p50_matches_duration_nearest_rank(btcorpus):
    """Even-n lower-middle: terminal durs [100, 2000] -> p50 100 == the
    v0.0.4 duration law index (n-1)//2, never the upper middle or a mean."""
    rows = {r["name"]: r for r in stats(btcorpus)["by_tool"]}
    assert rows["terminal"]["p50_ms"] == 100


def test_pending_call_counts_never_silently_fail(btcorpus):
    """absent != fail: the unanswered main-stream call is in `calls` but
    NOT in fail_n (the third state of _pair_tool_calls discipline)."""
    rows = {r["name"]: r for r in stats(btcorpus)["by_tool"]}
    assert rows["terminal"]["calls"] == 3
    assert rows["terminal"]["calls"] - rows["terminal"]["ok_n"] \
        - rows["terminal"]["fail_n"] == 1        # the pending one


def test_by_tool_pairing_never_assumes_seq_adjacency(client):
    """KNIFE (h) = review mutant M5 (F-T2-R3): the answer is NOT
    seq-adjacent to its call — call alpha (seq1), call beta (seq2),
    result alpha (seq3) INTERLEAVED. Name-FIFO pairs alpha correctly
    (ok_n 1, dur 4000) and leaves beta the pending third state; a
    forced-adjacency pairing (`call.seq == result.seq - 1`) either
    never pairs alpha or misroutes the result to beta — both redden
    this pin. Corpus ix1 (2026-12-05 UTC), single main stream."""
    def ev(seq, kind, payload, ts):
        return mk_event("ix1", seq, kind=kind, payload=payload, ts=ts)
    post_ok(client, batch(
        ev(0, "run_started", {"title": "ix"}, "2026-12-05T10:00:00+00:00"),
        ev(1, "tool_call", {"name": "alpha", "args_excerpt": "{}"},
           "2026-12-05T10:00:01+00:00"),
        ev(2, "tool_call", {"name": "beta", "args_excerpt": "{}"},
           "2026-12-05T10:00:02+00:00"),
        ev(3, "tool_result", {"name": "alpha", "ok": True,
                              "text_excerpt": "a"},
           "2026-12-05T10:00:05+00:00"),
        ev(4, "run_status", {"status": "done"},
           "2026-12-05T10:00:06+00:00")))
    assert stats(client)["by_tool"] == [
        {"name": "alpha", "calls": 1, "ok_n": 1, "fail_n": 0,
         "p50_ms": 4000},
        {"name": "beta", "calls": 1, "ok_n": 0, "fail_n": 0,
         "p50_ms": None},                 # pending: absent != fail (law)
    ]


def test_by_tool_pairing_keys_on_name_not_global_oldest(client):
    """M-B1 pin = final-review mutant B2b: pair the GLOBALLY oldest
    unanswered call ignoring the name. The ix1 corpus above is blind to
    it (its only result answers the globally oldest call anyway). Corpus
    ix2 is the discriminator: alpha called FIRST (seq1), beta called
    SECOND (seq2), and the globally earliest result (seq3) answers the
    OTHER name — BETA. Name-keyed FIFO: beta measured 3000ms, alpha
    stays the Unanswered third state; the second beta result (seq4)
    finds no open beta row and must orphan silently (no ghost call).
    The global-oldest mutant routes seq3 to alpha (ok_n 1, p50 4000)
    and seq4 to beta (p50 5000) — BOTH rows redden here. Counter totals
    are identical under the mutant (why it survived the whole suite:
    review §3). One 4-event pairing batch, single main stream."""
    def ev(seq, kind, payload, ts):
        return mk_event("ix2", seq, kind=kind, payload=payload, ts=ts)
    post_ok(client, batch(
        ev(0, "run_started", {"title": "ix"}, "2026-12-06T10:00:00+00:00"),
        ev(1, "tool_call", {"name": "alpha", "args_excerpt": "{}"},
           "2026-12-06T10:00:01+00:00"),
        ev(2, "tool_call", {"name": "beta", "args_excerpt": "{}"},
           "2026-12-06T10:00:02+00:00"),
        ev(3, "tool_result", {"name": "beta", "ok": True,
                              "text_excerpt": "b"},
           "2026-12-06T10:00:05+00:00"),
        ev(4, "tool_result", {"name": "beta", "ok": True,
                              "text_excerpt": "b2"},
           "2026-12-06T10:00:07+00:00"),
        ev(5, "run_status", {"status": "done"},
           "2026-12-06T10:00:08+00:00")))
    assert stats(client)["by_tool"] == [
        {"name": "alpha", "calls": 1, "ok_n": 0, "fail_n": 0,
         "p50_ms": None},   # the globally EARLIER unanswered call
        {"name": "beta", "calls": 1, "ok_n": 1, "fail_n": 0,
         "p50_ms": 3000},   # answered by ITS OWN name, never by seq-min
    ]


def test_bottleneck_slowest_tool_is_p50_based(btcorpus):
    assert stats(btcorpus)["bottleneck"]["slowest_tool"] == \
        {"name": "read_file", "p50_ms": 250}


# ------------------------------------------------------- worker_perf law

# WP-CORPUS (2026-12-06 UTC): fold = _project_status of the LAST
# worker_status per worker group (interrupted -> failed — knife (d)).
#  worker first-ts       terminal-ts        status       dur_ms
#  w-a  09:00:30         09:01:30 done                     60000
#  w-b  09:00:40         09:02:40 interrupted -> failed   120000
#  w-c  09:00:50         09:01:00 running (no end)           --
#  w-d  09:00:30         09:01:50 done                      80000
#  (main group NEVER appears in worker_perf — it is the run itself)
# rows sorted by status_fold:
#   done: runs_n 2, durs [60000, 80000] -> p50 60000 (lower middle),
#         avg 70000.0
#   failed: runs_n 1, p50 120000, avg 120000.0
#   running: runs_n 1, p50 null, avg null (no terminal clock — absent)


@pytest.fixture
def wpcorpus(client):
    def ev(seq, kind, payload, ts, worker=None, run="wp1"):
        return mk_event(run, seq, kind=kind, payload=payload, ts=ts,
                        worker=worker)
    post_ok(client, batch(
        ev(0, "run_started", {"title": "wp"}, "2026-12-06T09:00:00+00:00"),
        ev(1, "worker_spawned", {"goal_excerpt": "a"},
           "2026-12-06T09:00:30+00:00", worker="w-a"),
        ev(2, "worker_status", {"status": "done"},
           "2026-12-06T09:01:30+00:00", worker="w-a"),
        ev(3, "worker_spawned", {"goal_excerpt": "b"},
           "2026-12-06T09:00:40+00:00", worker="w-b"),
        ev(4, "worker_status", {"status": "interrupted"},
           "2026-12-06T09:02:40+00:00", worker="w-b"),
        ev(5, "worker_spawned", {"goal_excerpt": "c"},
           "2026-12-06T09:00:50+00:00", worker="w-c"),
        ev(6, "worker_status", {"status": "running"},
           "2026-12-06T09:01:00+00:00", worker="w-c"),
        ev(7, "worker_spawned", {"goal_excerpt": "d"},
           "2026-12-06T09:00:30+00:00", worker="w-d"),
        ev(8, "worker_status", {"status": "done"},
           "2026-12-06T09:01:50+00:00", worker="w-d"),
        ev(9, "run_status", {"status": "done"}, "2026-12-06T09:05:00+00:00")))
    return client


def test_worker_perf_folds_interrupted_to_failed_never_done(wpcorpus):
    rows = stats(wpcorpus)["worker_perf"]
    assert rows == [
        {"status_fold": "done", "runs_n": 2, "p50_ms": 60000,
         "avg_ms": 70000.0},
        {"status_fold": "failed", "runs_n": 1, "p50_ms": 120000,
         "avg_ms": 120000.0},
        {"status_fold": "running", "runs_n": 1, "p50_ms": None,
         "avg_ms": None},
    ]


def test_worker_perf_excludes_the_main_group(wpcorpus):
    """KNIFE: the run's OWN run_status fold is totals.by_status territory;
    worker_perf counts worker streams only (a 4-worker run contributes 4,
    never 5)."""
    assert sum(r["runs_n"] for r in stats(wpcorpus)["worker_perf"]) == 4


# ------------------------------------------------- failure_facets (4A law)

# FF-CORPUS (2026-12-07, one minute apart by seq via raw twins — the
# verification plane needs structured result twins, same shape as the
# v0.0.7.1 T5 mini-corpus):
#  f1  started / msg(MARKER twin) / call(terminal pytest -q twin) /
#      result(ok, twin exit_code 0, "5 passed") / msg(finishing twin) /
#      msg(executing-plans twin) / done
#  f2  started / call(terminal pytest twin) / result(ok TRUE twin BUT
#      exit_code 1, "2 failed") / failed     (R9 exit plane beats ok-blind)
#  m1  started / stage_marker(review) x2 / stage_marker(gate) / done
# expectations:
#   exit_code_hist {"0": 1, "1": 1}          (counts only — zero cause words)
#   failed_verifications 1
#   by_stage_kind {"review": 2, "gate": 1}


def _ff_ingest(client, store, run, events, twins):
    from argus.backend.ingest import ingest_events
    status, out = ingest_events(
        store, {"events": events, "origin": "historical_import",
                "_raw_twins": twins})
    assert status == 200, out


@pytest.fixture
def ffcorpus(client, store):
    def evt(seq, kind, payload, eid, ts, run):
        return {"event_id": eid, "occurred_at": ts,
                "source": {"runtime": "hermes", "native_id": f"n{seq}",
                           "native_type": "message",
                           "raw_ref": f"raw://h/{eid}"},
                "trace": {"run_id": run}, "seq": seq, "kind": kind,
                "payload": payload}

    def twin(eid, ts, payload):
        return {"ref": f"raw://h/{eid}",
                "raw": {"raw_id": f"raw://h/{eid}", "received_at": ts,
                        "dataset_id": "h", "runtime": "hermes",
                        "native_id": eid[:8], "payload": payload}}

    def build(run, build_kind):
        events, twins, seq = [], [], 0

        def add(kind, payload, *, tw=None):
            nonlocal seq
            eid = new_event_id()
            ts = f"2026-12-07T00:00:{seq:02d}+00:00"
            e = evt(seq, kind, payload, eid, ts, run)
            events.append(e)
            twins.append(twin(eid, ts, tw if tw is not None else e))
            seq += 1
        add("run_started", {"title": run})
        if build_kind == "ver":
            add("message", {"role": "user", "text": "go now"},
                tw={"role": "user", "content": f"go {MARKER} now"})
            cmd = json.dumps({"command": "pytest -q tests/f.py"})
            add("tool_call", {"name": "terminal", "args_excerpt": cmd},
                tw={"role": "assistant", "content": "",
                    "tool_calls": json.dumps([{"id": "tf1", "function": {
                        "name": "terminal", "arguments": cmd}}])})
            add("tool_result", {"name": "terminal", "ok": True,
                               "text_excerpt": "5 passed in 0.30s"},
                tw={"role": "tool",
                    "content": json.dumps({"output": "5 passed in 0.30s",
                                          "exit_code": 0, "error": None})})
            add("message", {"role": "user", "text": "wrap"},
                tw={"role": "user",
                    "content": "superpowers:finishing-a-development-branch"})
            add("message", {"role": "user", "text": "impl"},
                tw={"role": "user",
                    "content": "superpowers:executing-plans"})
            add("run_status", {"status": "done"})
        elif build_kind == "fail":
            cmd = json.dumps({"command": "pytest -q"})
            add("tool_call", {"name": "terminal", "args_excerpt": cmd},
                tw={"role": "assistant", "content": "",
                    "tool_calls": json.dumps([{"id": "tf2", "function": {
                        "name": "terminal", "arguments": cmd}}])})
            add("tool_result", {"name": "terminal", "ok": True,
                                "text_excerpt": "2 failed"},
                tw={"role": "tool",
                    "content": json.dumps({"output": "2 failed",
                                          "exit_code": 1,
                                          "error": None})})
            add("run_status", {"status": "failed"})
        else:                                  # stage markers
            add("stage_marker", {"stage_name": "r1", "stage_kind": "review"})
            add("stage_marker", {"stage_name": "r2", "stage_kind": "review"})
            add("stage_marker", {"stage_name": "g1", "stage_kind": "gate"})
            add("run_status", {"status": "done"})
        _ff_ingest(client, store, run, events, twins)

    build("f1", "ver")
    build("f2", "fail")
    build("m1", "markers")
    return client


def test_failure_facets_counts_only_zero_cause_vocabulary(ffcorpus):
    ff = stats(ffcorpus)["failure_facets"]
    assert ff["exit_code_hist"] == {"0": 1, "1": 1}
    assert ff["failed_verifications"] == 1
    assert ff["by_stage_kind"] == {"review": 2, "gate": 1}
    # 4A: no cause words ever enter the facets (they live in the event
    # plane's EXCERPTS, which stats never quotes).
    blob = json.dumps(ff)
    for word in ("reason", "because", "cause"):
        assert word not in blob


def test_exit_code_hist_counts_each_result_event_once(ffcorpus):
    """Same exit_code on TWO events == 2; ONE event surfacing through
    several verification records == 1 (dedup by event_id, honest per
    OBSERVATION not per record)."""
    hist = stats(ffcorpus)["failure_facets"]["exit_code_hist"]
    assert hist == {"0": 1, "1": 1}
    assert sum(hist.values()) == 2


def test_exit_code_hist_re_quoted_result_event_counts_once(client, store):
    """KNIFE (i) = review mutant M6 (F-T2-R4): ONE result event quoted by
    TWO verification records — a compound command (`ruff check . &&
    pytest -q`) matches the lint AND test check classes, so
    derive_verifications emits two (check, command) records whose
    evidence BOTH carry the same result event's structured exit_code.
    The dedup law counts the OBSERVATION once (event_id); a per-record
    mutant that drops the setdefault yields {"0": 2} — RED here.
    Corpus q1 (2026-12-08): started / call(terminal, twin tool_calls) /
    result(ok, twin exit_code 0) / done. records_total == 2 proves the
    re-quote surface actually exists (a corpus degraded to one record
    would make the dedup decorative again)."""
    from argus.backend.ingest import ingest_events

    cmd = json.dumps({"command": "ruff check . && pytest -q"})
    e_start, e_call, e_res, e_end = (new_event_id() for _ in range(4))

    def evt(seq, kind, payload, eid, ts):
        return {"event_id": eid, "occurred_at": ts,
                "source": {"runtime": "hermes", "native_id": f"n{seq}",
                           "native_type": "message",
                           "raw_ref": f"raw://h/{eid}"},
                "trace": {"run_id": "q1"}, "seq": seq, "kind": kind,
                "payload": payload}

    def twin(eid, ts, payload):
        return {"ref": f"raw://h/{eid}",
                "raw": {"raw_id": f"raw://h/{eid}", "received_at": ts,
                        "dataset_id": "h", "runtime": "hermes",
                        "native_id": eid[:8], "payload": payload}}

    events = [
        evt(0, "run_started", {"title": "q1"}, e_start,
            "2026-12-08T00:00:00+00:00"),
        evt(1, "tool_call", {"name": "terminal", "args_excerpt": cmd},
            e_call, "2026-12-08T00:00:01+00:00"),
        evt(2, "tool_result", {"name": "terminal", "ok": True,
                               "text_excerpt": "5 passed in 0.30s"},
            e_res, "2026-12-08T00:00:02+00:00"),
        evt(3, "run_status", {"status": "done"}, e_end,
            "2026-12-08T00:00:03+00:00"),
    ]
    twins = [
        twin(e_start, "2026-12-08T00:00:00+00:00", events[0]),
        twin(e_call, "2026-12-08T00:00:01+00:00",
             {"role": "assistant", "content": "",
              "tool_calls": json.dumps([{"id": "tq1", "function": {
                  "name": "terminal", "arguments": cmd}}])}),
        twin(e_res, "2026-12-08T00:00:02+00:00",
             {"role": "tool",
              "content": json.dumps({"output": "All checks passed!\n"
                                                 "5 passed in 0.30s",
                                     "exit_code": 0, "error": None})}),
        twin(e_end, "2026-12-08T00:00:03+00:00", events[3]),
    ]
    status, out = ingest_events(
        store, {"events": events, "origin": "historical_import",
                "_raw_twins": twins})
    assert status == 200, out
    body = stats(client)
    assert body["verification"]["records_total"] == 2   # two record legs
    hist = body["failure_facets"]["exit_code_hist"]
    assert hist == {"0": 1}          # ONE event, TWO quotes == count 1
    assert sum(hist.values()) == 1


def test_failure_facets_empty_store_is_empty_maps(client):
    ff = stats(client)["failure_facets"]
    assert ff == {"exit_code_hist": {}, "failed_verifications": 0,
                  "by_stage_kind": {}}


# ------------------------------------------------------ bottleneck facets

def test_bottleneck_rework_hotspots_are_counts_not_causes(ffcorpus):
    """f1 mirrors the v0.0.7.1 a-ver shape: finish -> implement order_note
    (phase-rank decrease). The hotspot is a COUNT; the payload names no
    cause (4A law — rework_hotspots[] carries phases + n only)."""
    spots = stats(ffcorpus)["bottleneck"]["rework_hotspots"]
    assert spots == [{"from_phase": "finish", "to_phase": "implement",
                      "rework_n": 1}]


def test_bottleneck_slowest_stage_consistency_invariant(ffcorpus):
    """slowest_stage_p50 reads the SAME descriptor step rows as
    avg_step_duration_ms: both null when nothing measurable, and when
    present the shape is {step_id, p50_ms}."""
    body = stats(ffcorpus)
    slow = body["bottleneck"]["slowest_stage_p50"]
    assert (slow is None) == (body["avg_step_duration_ms"] is None)
    if slow is not None:
        assert set(slow) == {"step_id", "p50_ms"}
        assert isinstance(slow["step_id"], str)
        assert slow["p50_ms"] >= 0


def test_bottleneck_empty_store_all_null(client):
    assert stats(client)["bottleneck"] == {
        "slowest_stage_p50": None, "slowest_tool": None,
        "rework_hotspots": []}


# ---------------------------------------------------------- trends laws

def _run_spanning(client, run, first, last):
    post_ok(client, batch(
        mk_event(run, 0, kind="run_started", payload={}, ts=first),
        mk_event(run, 1, kind="run_status", payload={"status": "done"},
                 ts=last)))


def test_trends_granularity_at_seven_day_boundary_inclusive(client):
    """span == exactly 7 days -> hour; 7 days + 1 microsecond -> day
    (brief: <= 7d = hour, > 7d = day; knife: a < vs <= slip reddens one)."""
    _run_spanning(client, "g1", "2026-11-01T00:00:00+00:00",
                  "2026-11-08T00:00:00+00:00")
    assert stats(client)["trends"]["granularity"] == "hour"


def test_trends_granularity_switches_to_day_beyond_seven_days(client):
    _run_spanning(client, "g2", "2026-11-01T00:00:00+00:00",
                  "2026-11-08T00:00:01+00:00")
    assert stats(client)["trends"]["granularity"] == "day"


def test_trends_hour_buckets_cross_day_boundary(client):
    """Events 23:59:30 / 00:01:10 -> hour buckets straddle midnight;
    every bucket in range ships EVEN with null contents (knife (e))."""
    post_ok(client, batch(
        mk_event("h1", 0, kind="run_started", payload={},
                 ts="2026-12-01T23:59:30+00:00"),
        mk_event("h1", 1, kind="run_status", payload={"status": "failed"},
                 ts="2026-12-02T00:01:10+00:00")))
    tr = stats(client)["trends"]
    assert tr["granularity"] == "hour"
    assert [b["ts"] for b in tr["buckets"]] == \
        ["2026-12-01T23:00:00+00:00", "2026-12-02T00:00:00+00:00"]
    b0, b1 = tr["buckets"]
    assert b0 == {"ts": "2026-12-01T23:00:00+00:00", "runs_n": 1,
                  "failed_n": 1, "tool_calls": 0,
                  "tokens_in": None, "tokens_out": None}
    # v0.0.8 V-T (§7.5a): every bucket carries TRUE counts — the 00:00
    # bucket has an event (the terminal fact at 00:01:10) but a start-
    # cohort EMPTY hour would now also ship 0/0/0, never nulls; failed
    # rides the START cohort (bucket = run start), so it stays in b0
    # and never moves here. Tokens stay null: no usage fact observed.
    assert b1 == {"ts": "2026-12-02T00:00:00+00:00", "runs_n": 0,
                   "failed_n": 0, "tool_calls": 0,
                   "tokens_in": None, "tokens_out": None}


def test_trends_day_buckets_carry_true_zeros_under_event_gaps(client):
    """§7.5a PIN RENEWAL (was: test_trends_day_buckets_emit_carrier_less_
    hours_as_nulls): the owner ruling retires the carrier-less all-null
    bucket for the COUNT columns — an event-less day inside the data
    window is a TRUE ZERO (this corpus genuinely started nothing that
    day; the cohort is the whole store and sum(runs_n) == totals.runs
    already held). The TOKEN columns keep null — a 0 there WOULD invent
    an observation (usage was never pushed pre-0.0.8); the frontend
    carries that honesty with a dashed bridge, not a number."""
    _run_spanning(client, "d1", "2026-11-01T00:00:00+00:00",
                  "2026-11-01T01:00:00+00:00")
    _run_spanning(client, "d2", "2026-11-09T00:00:00+00:00",
                  "2026-11-09T02:00:00+00:00")
    tr = stats(client)["trends"]
    assert tr["granularity"] == "day"
    assert len(tr["buckets"]) == 9          # 11-01 .. 11-09 inclusive
    assert tr["buckets"][0]["runs_n"] == 1
    empty = tr["buckets"][4]
    assert empty["ts"] == "2026-11-05T00:00:00+00:00"
    assert empty["runs_n"] == 0 and empty["tool_calls"] == 0
    assert empty["failed_n"] == 0
    assert empty["tokens_in"] is None       # unobserved stays null
    assert empty["tokens_out"] is None
    # the identity survives the renewal unchanged:
    assert sum(b["runs_n"] for b in tr["buckets"]) == 2


def test_trends_empty_bucket_true_zero_kills_carrier_gate(client):
    """V-T mutation knife (l): a same-window corpus with an EMPTY middle
    hour — the retired gate would null the middle bucket; the §7.5a law
    ships 0/0/0 counts + null tokens. Restoring the carrier-less branch
    reddens this pin on the 11:00 bucket."""
    post_ok(client, batch(
        mk_event("z1", 0, kind="run_started", payload={},
                 ts="2026-12-01T10:00:00+00:00"),
        mk_event("z1", 1, kind="run_status", payload={"status": "done"},
                 ts="2026-12-01T10:30:00+00:00"),
        mk_event("z2", 0, kind="run_started", payload={},
                 ts="2026-12-01T12:00:00+00:00"),
        mk_event("z2", 1, kind="run_status", payload={"status": "failed"},
                 ts="2026-12-01T12:10:00+00:00")))
    buckets = stats(client)["trends"]["buckets"]
    assert [b["ts"] for b in buckets] == [
        "2026-12-01T10:00:00+00:00", "2026-12-01T11:00:00+00:00",
        "2026-12-01T12:00:00+00:00"]
    assert buckets[1] == {"ts": "2026-12-01T11:00:00+00:00",
                          "runs_n": 0, "failed_n": 0, "tool_calls": 0,
                          "tokens_in": None, "tokens_out": None}


def test_trends_unbucketed_runs_ledger_closes_identity(client, store):
    """V-T carry I-3 (V1 review): a run whose START is unparseable CANNOT
    be bucketed — the old code dropped it silently, falsifying the
    declared sum(runs_n) == totals.runs. The store-door corpus here
    (store.put_canonical — the /ingest door reaches the same ledger,
    key-presence-only validation, see test_v008_v4a_edge_corpus) pins
    the ledger: no 500, the run is never invented a bucket position, and
    sum(runs_n) + unbucketed_runs == totals.runs closes. The key is
    ABSENT for a healthy corpus (absence == not asserted)."""
    _run_spanning(client, "ok1", "2026-12-01T08:00:00+00:00",
                  "2026-12-01T09:00:00+00:00")
    assert "unbucketed_runs" not in stats(client)["trends"]  # healthy: key absent
    store.put_canonical(mk_event("bad1", 0, kind="run_started",
                                 payload={"title": "bad1"},
                                 ts="not-a-timestamp"))
    body = stats(client)
    tr = body["trends"]
    assert body["totals"]["runs"] == 2
    assert "unbucketed_runs" in tr          # ledger asserted (I-3)
    assert sum(b["runs_n"] for b in tr["buckets"]) + \
        tr["unbucketed_runs"] == body["totals"]["runs"]
    assert tr["unbucketed_runs"] == 1
    validate("StatsResponse", body)         # additive key passes the schema


def test_trends_empty_store_is_hour_empty_buckets(client):
    assert stats(client)["trends"] == {"granularity": "hour",
                                       "buckets": []}


def test_trends_failed_n_is_start_cohort_sum_matches_totals(client):
    """sum(runs_n) == totals.runs and sum(failed_n) == failed by_status:
    cohort-by-start placement never double-places a run across buckets."""
    _run_spanning(client, "s1", "2026-12-01T05:00:00+00:00",
                  "2026-12-01T15:00:00+00:00")
    post_ok(client, batch(
        mk_event("s2", 0, kind="run_started", payload={},
                 ts="2026-12-01T06:00:00+00:00"),
        mk_event("s2", 1, kind="run_status", payload={"status": "failed"},
                 ts="2026-12-01T20:00:00+00:00")))
    body = stats(client)
    buckets = body["trends"]["buckets"]
    assert sum(b["runs_n"] or 0 for b in buckets) == body["totals"]["runs"]
    assert sum(b["failed_n"] or 0 for b in buckets) == \
        body["totals"]["by_status"]["failed"]


def test_trends_mixed_offset_cohort_equality(client):
    """F-T2-R1 (MANDATORY): contract-legal MIXED offsets — r1 starts
    20:00+08:00 (== 12:00Z, chronologically EARLIEST but lexicographically
    LATER than "13:00:00+00:00") and fails 20:30+08:00; r2 starts
    13:00+00:00, done 14:00+00:00. The trends RANGE must seed from the
    PARSED extremes of the event clock, so the r1 cohort member is never
    silently dropped: sum(runs_n) == totals.runs == 2 and sum(failed_n)
    == by_status.failed == 1. Seeding from _parse_ts(string-MIN since) —
    the F-T2-R1 bug — yields buckets [13:00, 14:00] with sums 1/0 (RED).
    The `window` DISPLAY face keeps its string-MIN since, untouched."""
    post_ok(client, batch(
        mk_event("mo1", 0, kind="run_started", payload={"title": "mo1"},
                 ts="2026-12-01T20:00:00+08:00"),
        mk_event("mo1", 1, kind="run_status", payload={"status": "failed"},
                 ts="2026-12-01T20:30:00+08:00")))
    post_ok(client, batch(
        mk_event("mo2", 0, kind="run_started", payload={"title": "mo2"},
                 ts="2026-12-01T13:00:00+00:00"),
        mk_event("mo2", 1, kind="run_status", payload={"status": "done"},
                 ts="2026-12-01T14:00:00+00:00")))
    body = stats(client)
    buckets = body["trends"]["buckets"]
    assert body["totals"]["runs"] == 2
    assert body["totals"]["by_status"]["failed"] == 1
    assert sum(b["runs_n"] or 0 for b in buckets) == body["totals"]["runs"]
    assert sum(b["failed_n"] or 0 for b in buckets) == \
        body["totals"]["by_status"]["failed"]
    # range opens at the PARSED min (12:00Z == 20:00+08:00), hour
    # granularity (2h span): 12:00 mo1-start, 13:00 mo2-start, 14:00 mo2-end
    assert [b["ts"] for b in buckets] == [
        "2026-12-01T12:00:00+00:00", "2026-12-01T13:00:00+00:00",
        "2026-12-01T14:00:00+00:00"]
    assert buckets[0]["runs_n"] == 1 and buckets[0]["failed_n"] == 1
    assert buckets[1]["runs_n"] == 1 and buckets[1]["failed_n"] == 0
    # window display face: legacy lexicographic string MIN stays put
    assert body["window"]["since"] == "2026-12-01T13:00:00+00:00"
    assert body["window"]["until"] == "2026-12-01T14:00:00+00:00"


# ------------------------------------------------- determinism + purity

def test_stats_view_repeat_call_is_identical(ucorpus, store):
    assert stats_view(store) == stats_view(store)


def test_stats_view_is_pure_read(ucorpus, store):
    """R-B: /stats writes NOTHING — the canonical + raw + interpretation
    tables' content digest is untouched across a stats call."""
    def digest():
        h = hashlib.sha256()
        with store._lock:
            for table in ("canonical", "raw", "interpretation"):
                rows = store._con.execute(
                    f"SELECT * FROM {table} ORDER BY rowid").fetchall()
                h.update(repr(rows).encode())
        return h.hexdigest()
    before = digest()
    stats_view(store)
    stats_view(store)
    assert digest() == before


def test_all_faces_validate_on_rich_corpus(ucorpus, btcorpus, wpcorpus,
                                           ffcorpus):
    """One combined corpus can't share a store across fixtures; the
    schema gate runs per face-corpus via stats() — this pins the merged
    read: every face key present on a non-empty store."""
    body = stats(ucorpus)
    for key in ("by_tool", "worker_perf", "failure_facets", "bottleneck",
                "trends", "tokens"):
        assert key in body, key


def test_new_faces_are_optional_backward_compat(ucorpus):
    """required list untouched (R7 convention): a pre-v0.0.8 payload
    (keys ABSENT) still validates."""
    body = stats(ucorpus)
    for k in ("by_tool", "worker_perf", "failure_facets", "bottleneck",
              "trends", "tokens"):
        del body[k]
    validate("StatsResponse", body)

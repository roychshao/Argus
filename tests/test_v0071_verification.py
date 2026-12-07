"""v0.0.7.1 Task 2 — verification derivation v2 (design C1/C6/C7, ruling R9;
owner brief §3).

What is pinned here, in the brief's step order:

  step 1 (RED faces the implementation must turn GREEN):
    * the ok-blindness nail — a pytest run that FAILED via the terminal tool
      (raw twin exit_code=1, canonical payload ok=True) derives status
      `failed`: exit_code outranks ok in the source priority
      (status > exit_code > ok > prose) and the blind spot is LEFT VISIBLE
      as a second, contradicted evidence entry (review focus 2: derivation
      only — the payload `ok` plane bytes never move);
    * a live-arm result whose metadata carries status='error' derives
      `failed` with strength confirmed (C6: metadata tool_call_id pairing
      upgrades the live arm off name-FIFO);
    * a test command on a successful run only -> `passed` + tdd
      `green-only` (「測試通過；未觀察到 RED」 — the COPY ships with the
      T4 UI layer; this blade pins the machine value);
    * a command without any result -> `not_observed` (never promoted);
    * RED -> code-file artifact -> same-target GREEN, same worker ->
      `red-green` with EVERY LINK CARRYING AN EVENT ID;
    * cross-worker / proximity-only chains BREAK -> `red-green-incomplete`
      + strength `inferred`;
    * similar-not-equal commands chain only as `inferred` (C6).
  step 3: gate C7 — `verifications` derives for EVERY run (unrecognized
    included) on the SAME single raw sweep; the steps/hints gates stay
    exactly as they were and `verification_hints` keeps shipping in
    parallel (one-version coexistence, CHANGELOG deprecation note).
  step 4: the §7 matrix — 亂序 / 重複 / timeout / cancelled / 舊資料 /
    多 worker, one pin each.

ADR-0002 discipline everywhere: absence is reported as absence
(null, not_observed, absent keys) — never a default, never a guess.
"""
import json
import random
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from argus import steps
from argus.backend import ingest
from argus.backend.app import create_app
from argus.backend.storage import Store
from argus.check_grammars import NOT_OBSERVED_BASIS
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())

TS = "2026-12-03T00:00:%02d+00:00"
_ABSENT = object()


def validate(name, payload):
    import jsonschema
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


# ------------------------------------------------------------- pure builder


class Scene:
    """Canonical event stream + the two read-side sweeps a RunDetail
    assembly would hand derive_verifications (raw_sweep: event_id ->
    json.dumps of the raw twin; meta_sweep: event_id -> metadata dict).

    Twin shapes mirror the two REAL carriers (12/03 fixtures/real/state.db
    probe: the historical tool_result twin is the messages ROW whose
    `content` is the structured result JSON; the HTTP default twin is the
    canonical event itself — event-shaped)."""

    def __init__(self, run="r1"):
        self.events = []
        self.raw = {}
        self.meta = {}
        self.run = run
        self._twin = {}          # row-shape twins keyed by event_id

    def _add(self, seq, kind, payload, *, worker=None, ts=None, twin=_ABSENT,
             metadata=None):
        eid = f"e{seq}"
        trace = {"run_id": self.run}
        if worker is not None:
            trace["worker_id"] = worker
        ev = {"event_id": eid, "occurred_at": ts or (TS % seq), "seq": seq,
              "kind": kind, "payload": payload, "trace": trace,
              "source": {"runtime": "hermes", "native_id": f"n{seq}",
                         "native_type": "message",
                         "raw_ref": f"raw://h/{eid}"}}
        if metadata is not None:
            ev["metadata"] = metadata
            self.meta[eid] = metadata
        self._twin[eid] = twin if twin is not _ABSENT else ev
        self.events.append(ev)
        return ev

    def started(self, seq=0, title="t"):
        return self._add(seq, "run_started", {"title": title})

    def ended(self, seq, status="done"):
        return self._add(seq, "run_status", {"status": status})

    def call(self, seq, command, *, tool="terminal", worker=None, row=False,
             tcid=None, metadata=None):
        payload = {"name": tool,
                   "args_excerpt": json.dumps({"command": command})}
        twin = _ABSENT
        if row:                 # hermes messages-row twin (historical arm)
            twin = {"role": "assistant", "content": "",
                    "tool_calls": json.dumps([
                        {"id": tcid or f"tc{seq}",
                         "function": {"name": tool,
                                      "arguments": json.dumps(
                                          {"command": command})}}])}
        return self._add(seq, "tool_call", payload, worker=worker, twin=twin,
                         metadata=metadata)

    def result(self, seq, *, ok=True, ec=_ABSENT, status=None, tcid=_ABSENT,
               tool="terminal", worker=None, out="", metadata=None):
        payload = {"name": tool, "ok": bool(ok)}
        if out:
            payload["text_excerpt"] = out
        meta = dict(metadata or {})
        if status is not None:
            meta["status"] = status
        if tcid is not _ABSENT and tcid is not None:
            meta["tool_call_id"] = tcid
        twin = _ABSENT
        if ec is not _ABSENT or tcid is not _ABSENT:
            # row twin; content JSON when an exit code is carried (the
            # VERIFIED structured carrier, design C1)
            content = (json.dumps({"output": out,
                                   "exit_code": (None if ec is _ABSENT
                                                 else ec),
                                   "error": None})
                       if ec is not _ABSENT else out)
            twin = {"role": "tool", "content": content}
            if tcid is not _ABSENT and tcid is not None:
                twin["tool_call_id"] = tcid
        return self._add(seq, "tool_result", payload, worker=worker,
                         twin=twin, metadata=meta or None)

    def artifact(self, seq, path, *, worker=None, kind="file"):
        return self._add(seq, "artifact",
                         {"path": path, "artifact_kind": kind},
                         worker=worker)

    def message(self, seq, text, *, role="assistant"):
        return self._add(seq, "message", {"role": role, "text": text})

    def sweeps(self, events=None):
        evs = events if events is not None else self.events
        raw = {ev["event_id"]: json.dumps(self._twin[ev["event_id"]])
               for ev in evs}
        meta = {ev["event_id"]: ev.get("metadata") or {} for ev in evs}
        return raw, meta

    def derive(self, events=None):
        evs = events if events is not None else self.events
        raw, meta = self.sweeps(evs)
        return steps.derive_verifications(evs, raw, meta)

    def by_check(self, records):
        out = {}
        for r in records:
            out.setdefault(r["check"], []).append(r)
        return out





# ============================================================ step 1 pins


def test_exit_code_beats_ok_blindness_nail():
    """THE R9 nail (brief step 1, review focus 2): pytest FAILED
    (twin exit_code=1) while the canonical payload says ok=True -> the
    derivation answers `failed`, and the contradicted ok stays visible."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q tests/test_x.py")
    s.result(2, ok=True, ec=1, out="1 failed")
    s.ended(3)
    recs = s.derive()
    assert len(recs) == 1
    r = recs[0]
    assert r["check"] == "test"
    assert r["status"] == "failed"
    assert r["self_reported"] is False
    assert r["tool"] == "terminal"
    assert r["command"] == "pytest -q tests/test_x.py"
    srcs = [ev["source"] for ev in r["evidence"]]
    assert "exit_code" in srcs and "ok" in srcs     # both carriers listed
    ec = next(e for e in r["evidence"] if e["source"] == "exit_code")
    assert ec["exit_code"] == 1
    assert ec["event_id"] == "e2" and ec["raw_ref"] == "raw://h/e2"
    ok = next(e for e in r["evidence"] if e["source"] == "ok")
    assert ok["exit_code"] is None                   # source-local value
    # historical name-FIFO pairing == inferred link (C6 honesty)
    assert ec["strength"] == "inferred"


def test_live_status_error_failed_confirmed():
    """Live arm: metadata carries status='error' and both sides share a
    tool_call_id -> `failed`, strength CONFIRMED (C6 id pairing replaces
    FIFO on the live arm)."""
    s = Scene()
    s.started()
    s.call(1, "npm test", metadata={"tool_call_id": "tc-1"})
    s.result(2, ok=False, status="error", tcid="tc-1",
             metadata={"tool_call_id": "tc-1", "status": "error"})
    s.ended(3)
    recs = s.derive()
    assert len(recs) == 1
    r = recs[0]
    assert r["check"] == "test" and r["status"] == "failed"
    st = next(e for e in r["evidence"] if e["source"] == "status")
    assert st["strength"] == "confirmed"
    assert st["event_id"] == "e2" and st["raw_ref"] == "raw://h/e2"


def test_passed_only_is_green_only_cycle():
    """成功 run 的測試命令 -> passed + tdd green-only, red=null, and the
    GREEN link carries an event id (the copy 「測試通過；未觀察到 RED」 is
    rendered by the T4 UI layer from this machine value)."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q")
    s.result(2, ok=True, ec=0, out="502 passed")
    s.ended(3)
    r, = s.derive()
    assert r["status"] == "passed"
    assert r["tdd"]["cycle"] == "green-only"
    assert r["tdd"]["red"] is None
    assert r["tdd"]["green"] == "e2"                 # event id on the link
    assert r["tdd"]["strength"] == "confirmed"


def test_command_without_result_not_observed():
    s = Scene()
    s.started()
    s.call(1, "pytest -q")
    s.ended(2)
    r, = s.derive()
    assert r["status"] == "not_observed"
    assert [e["source"] for e in r["evidence"]] == ["prose"]
    assert r["tdd"] == {"cycle": "none", "red": None, "green": None,
                        "strength": "confirmed"}


def test_red_green_chain_same_worker_with_event_ids():
    """RED -> code-file artifact -> same-target GREEN, same worker:
    cycle red-green, strength confirmed, EVERY RING NAMES AN EVENT ID."""
    s = Scene()
    s.started()
    s.call(1, "pytest tests/test_calc.py")
    s.result(2, ok=True, ec=1, out="1 failed")       # RED (blind ok!)
    s.artifact(3, "src/calc.py")                     # the change evidence
    s.call(4, "pytest tests/test_calc.py")
    s.result(5, ok=True, ec=0, out="1 passed")       # GREEN
    s.ended(6)
    recs = s.derive()
    assert len(recs) == 1                            # same command, one group
    r = recs[0]
    assert r["status"] == "passed"                   # chain-backed latest
    assert r["tdd"] == {"cycle": "red-green", "red": "e2", "green": "e5",
                        "strength": "confirmed"}
    assert r["links"]["artifacts"] == [
        {"event_id": "e3", "path": "src/calc.py", "strength": "inferred"}]
    assert r["links"]["step"] is None                # wired at T3 (steps)


def test_cross_worker_chain_breaks_inferred():
    """僅時間近／跨 worker -> 鏈斷: cycle red-green-incomplete, strength
    inferred, and the unverifiable final state reports `partial` — never a
    quiet promotion to passed."""
    s = Scene()
    s.started()
    # R14': the GREEN leg needs summary evidence too (ec=0 alone is only
    # "execution completed" — the chain claim stays as pinned, now built
    # on lawful verdicts).
    s.call(1, "pytest tests/test_calc.py", worker="w1")
    s.result(2, ok=True, ec=1, worker="w1", out="1 failed")
    s.artifact(3, "src/calc.py", worker="w1")
    s.call(4, "pytest tests/test_calc.py", worker="w2")
    s.result(5, ok=True, ec=0, worker="w2", out="1 passed")
    s.ended(6)
    r, = s.derive()
    assert r["tdd"]["cycle"] == "red-green-incomplete"
    assert r["tdd"]["strength"] == "inferred"
    assert r["status"] == "partial"


def test_no_change_evidence_chain_incomplete():
    """RED then GREEN, same worker, SAME command — but ZERO artifact
    between: the fix was not observed -> incomplete, partial (「先驗證再
    宣稱」 cuts both ways)."""
    s = Scene()
    s.started()
    s.call(1, "pytest tests/test_calc.py")
    s.result(2, ok=False, ec=1, out="1 failed")
    s.call(3, "pytest tests/test_calc.py")
    s.result(4, ok=True, ec=0, out="1 passed")
    s.ended(5)
    r, = s.derive()
    assert r["tdd"]["cycle"] == "red-green-incomplete"
    assert r["tdd"]["strength"] == "inferred"
    assert r["status"] == "partial"


def test_similar_command_chain_is_inferred():
    """同 target by CANDIDATE SIMILARITY (not command equality): the chain
    may be drawn, but only as strength=inferred (C6)."""
    s = Scene()
    s.started()
    s.call(1, "pytest tests/test_a.py")
    s.result(2, ok=False, ec=1, out="1 failed")
    s.artifact(3, "src/a.py")
    s.call(4, "pytest tests/test_a.py -x")           # not byte-equal
    s.result(5, ok=True, ec=0, out="1 passed")
    s.ended(6)
    recs = s.derive()
    assert len(recs) == 2                            # two command groups
    green = next(r for r in recs
                 if r["command"] == "pytest tests/test_a.py -x")
    assert green["status"] == "passed"
    assert green["tdd"]["cycle"] == "red-green"
    assert green["tdd"]["strength"] == "inferred"
    assert green["tdd"]["red"] == "e2" and green["tdd"]["green"] == "e5"


# ================================================== self-reported != verified


def test_message_self_report_never_promoted():
    s = Scene()
    s.started()
    s.message(1, "所有測試通過，全部 42 個 green。")
    s.ended(2)
    recs = s.derive()
    assert len(recs) == 1
    r = recs[0]
    assert r["check"] == "test"
    assert r["self_reported"] is True
    assert r["status"] == "not_observed"             # NEVER promoted
    assert r["tdd"]["cycle"] == "none"
    assert r["evidence"][0]["source"] == "prose"
    assert r["evidence"][0]["event_id"] == "e1"
    assert r["evidence"][0]["strength"] == "inferred"


def test_self_report_suppressed_when_real_evidence_exists():
    s = Scene()
    s.started()
    s.call(1, "pytest -q")
    s.result(2, ok=True, ec=0, out="12 passed in 0.4s")
    s.message(3, "all tests passed")
    s.ended(4)
    recs = s.derive()
    assert len(recs) == 1
    assert recs[0]["self_reported"] is False         # no prose record when
    assert recs[0]["tdd"]["cycle"] == "green-only"   # evidence exists


def test_user_role_claim_is_not_a_verification():
    s = Scene()
    s.started()
    s.message(1, "記得確認 all tests passed 再收工", role="user")
    s.ended(2)
    assert s.derive() == []


# ===================================================== check classes & rules


def test_build_lint_checks_recognized_and_vcs_never_a_check():
    s = Scene()
    s.started()
    s.call(1, "npm run build")
    s.result(2, ok=True, ec=0)
    s.call(3, "ruff check .")
    s.result(4, ok=True, ec=0)
    s.call(5, "git commit -m wip")                    # VCS: hints territory
    s.result(6, ok=True, ec=0)
    s.ended(7)
    recs = s.derive()
    # R14' tier 3: check-class RECOGNITION law unchanged (build/lint
    # still derive, git stays hints territory), but exit-0 twins without
    # a grammar-readable summary answer not_observed, not passed.
    assert [(r["check"], r["status"]) for r in recs] == [
        ("build", "not_observed"), ("lint", "not_observed")]
    assert all(r["basis"] == NOT_OBSERVED_BASIS for r in recs)


def test_status_beats_exit_code_priority():
    """R14' SWAP (controller steer 12/03 supersedes the R14 precedence
    sentence; owner brief §3 「執行 test 命令不代表測試通過」): the live
    hook's status="ok" means the TOOL completed — a failing command
    (twin exit_code=1) under an ok status answers `failed` (tier 1,
    single-direction). The old truth (status ok outranks exit_code) is
    DEAD; `status=="error"` keeps the TOP (pinned beside, next test).
    The contradiction still ships as visible evidence entries."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q", metadata={"tool_call_id": "tc-1"})
    s.result(2, ok=True, ec=1, status="ok", tcid="tc-1",
             metadata={"duration_ms": 12})
    s.ended(3)
    r, = s.derive()
    assert r["status"] == "failed"                   # tier 1 beats ok-status
    srcs = {e["source"] for e in r["evidence"]}
    assert srcs == {"prose", "status", "exit_code", "ok"}
    assert r["basis"] is None                        # failed, not tier 3


def test_error_status_keeps_top_priority_under_r14prime():
    """R14' tier 2 unchanged: status=="error" answers failed even beside
    a twin that completed cleanly (exit_code 0 present) — the live hook
    error stays the top carrier (dispatch: no contradiction possible)."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q", metadata={"tool_call_id": "tc-1"})
    s.result(2, ok=True, ec=0, status="error", tcid="tc-1",
             metadata={"tool_call_id": "tc-1", "status": "error"},
             out="1 passed")
    s.ended(3)
    r, = s.derive()
    assert r["status"] == "failed"


# ========================================================= §7 matrix pins


def test_matrix_out_of_order_same_result():
    """亂序: seq-shuffled input derives the identical records (sort is by
    seq, the fact-stream order)."""
    s = Scene()
    s.started()
    s.call(1, "pytest tests/test_calc.py")
    s.result(2, ok=True, ec=1)
    s.artifact(3, "src/calc.py")
    s.call(4, "pytest tests/test_calc.py")
    s.result(5, ok=True, ec=0)
    s.ended(6)
    ordered = s.derive()
    rng = random.Random(7)
    for _ in range(5):
        shuffled = list(s.events)
        rng.shuffle(shuffled)
        again = s.derive(shuffled)
        assert [r["id"] for r in again] == [r["id"] for r in ordered]
        assert json.dumps(again, sort_keys=True) == \
               json.dumps(ordered, sort_keys=True)


def test_matrix_duplicate_occurrences_one_record():
    """重複: the same command run twice (identical twins re-delivered) is
    ONE record carrying BOTH occurrences — counts of observations, never
    counts of records (marker != completion discipline)."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q")
    s.result(2, ok=True)
    s.call(3, "pytest -q")
    s.result(4, ok=True)
    s.ended(5)
    recs = s.derive()
    assert len(recs) == 1
    assert len(recs[0]["evidence"]) == 4             # 2 calls + 2 results
    assert [e["event_id"] for e in recs[0]["evidence"]] == \
        ["e1", "e2", "e3", "e4"]
    # R14': ok-plane completion WITHOUT a grammar-readable summary is
    # not_observed (缺資料 != 通過) — the ONE-record dedup law the pin
    # guards stands untouched.
    assert recs[0]["status"] == "not_observed"
    assert recs[0]["basis"] == NOT_OBSERVED_BASIS


def test_matrix_timeout_stays_not_observed():
    """timeout: a run that ended timed_out with an unanswered test call —
    the record never borrows the run status as an outcome verdict."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q")
    s.ended(2, status="timed_out")
    r, = s.derive()
    assert r["status"] == "not_observed"
    assert r["tdd"]["cycle"] == "none"


def test_matrix_cancelled_result_not_observed():
    """cancelled: the live hook vocabulary answers — a cancelled tool run
    is traceable evidence of NON-completion, never passed and never
    invented failed."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q", metadata={"tool_call_id": "tc-1"})
    s.result(2, ok=False, status="cancelled",
             metadata={"tool_call_id": "tc-1", "status": "cancelled"})
    s.ended(3, status="interrupted")
    r, = s.derive()
    assert r["status"] == "not_observed"


def test_matrix_old_data_no_metadata_ok_plane_path():
    """舊資料: pre-v0.0.7.1 events — no metadata key at all, default
    (event-shaped) twins -> the ok payload plane still derives, with the
    name-FIFO link honestly labelled inferred."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q")
    s.result(2, ok=True)                             # no ec, no meta
    s.ended(3)
    r, = s.derive()
    # R14': the ok plane says the TOOL ran; without exit-code or summary
    # evidence the OUTCOME stays not_observed (舊資料 honesty: the plane
    # is unchanged, the CLAIM narrows — never a silent pass).
    assert r["status"] == "not_observed"
    assert r["basis"] == NOT_OBSERVED_BASIS
    assert all(e["strength"] == "inferred" for e in r["evidence"]
               if e["source"] == "ok")
    assert r["self_reported"] is False


def test_matrix_multi_worker_streams_never_cross_for_fifo():
    """多 worker: same tool NAME, two workers, one answered one not — the
    FIFO pairing never crosses streams (an A result never answers a B
    call), so the unanswered worker reads not_observed."""
    s = Scene()
    s.started()
    s.call(1, "pytest -q a", worker="w1")
    s.call(2, "pytest -q b", worker="w2")
    # R14': the answered leg needs summary evidence to read `passed`
    # (ec=0 alone = execution completed); the cross-stream law is what
    # this pin guards — w1's call stays UNANSWERED, never borrowing w2.
    s.result(3, ok=True, ec=0, worker="w2", out="3 passed")
    s.ended(4)
    recs = s.by_check(s.derive())["test"]
    assert sorted(r["status"] for r in recs) == ["not_observed", "passed"]


# ========================================================= record identity


def test_record_ids_deterministic_and_unique():
    s = Scene()
    s.started()
    s.call(1, "pytest -q")
    s.result(2, ok=True, ec=0)
    s.call(3, "npm run build")
    s.result(4, ok=True, ec=0)
    s.ended(5)
    a, b = s.derive(), s.derive()
    assert [r["id"] for r in a] == [r["id"] for r in b]
    assert len({r["id"] for r in a}) == 2


def test_empty_stream_no_verifications():
    assert steps.derive_verifications([], {}, {}) == []


def test_verification_shape_fields():
    s = Scene()
    s.started()
    s.call(1, "pytest -q")
    s.result(2, ok=True, ec=0)
    s.ended(3)
    r, = s.derive()
    # T3 (R14'): `basis` joins the record field set (optional on the
    # wire — the derivation always states it, None elsewhere).
    assert set(r) == {"id", "check", "status", "self_reported", "tool",
                      "command", "basis", "evidence", "links", "tdd"}
    assert set(r["links"]) == {"step", "artifacts"}
    assert set(r["evidence"][0]) == {"event_id", "source", "exit_code",
                                     "strength", "raw_ref", "ts"}


# ==================================================== HTTP face (gate C7)


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def client(store):
    with TestClient(create_app(store, None)) as c:
        yield c


def _mk_event(run, seq, kind, payload, *, worker=None, ts=None, metadata=None):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    ev = {"event_id": eid,
          "occurred_at": ts or (TS % seq),
          "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                     "native_type": "message", "raw_ref": f"raw://h/{eid}"},
          "trace": trace, "seq": seq, "kind": kind, "payload": payload}
    if metadata is not None:
        ev["metadata"] = metadata
    return ev


def _twin(ref, payload, ds="h"):
    """A door-shaped raw receipt (put_raw's full RawEvent key set)."""
    return {"ref": ref, "raw": {"raw_id": ref,
                                "received_at": "2026-12-03T00:00:00+00:00",
                                "dataset_id": ds, "runtime": "hermes",
                                "native_id": ref.rsplit("/", 1)[-1][:8],
                                "payload": payload}}


def test_run_detail_verifications_superpowers_coexist_with_hints(client,
                                                                 store):
    """Coexistence pin (plan step 3): the run ships BOTH the old-shape
    verification_hints (one version, deprecated) AND the new verifications
    field — consumers never move in the same blade."""
    ts = "2026-05-01T00:00:%02d+00:00"
    events = [
        _mk_event("spw", 0, "run_started", {"title": "rail"}, ts=ts % 0),
        _mk_event("spw", 1, "tool_call", {
            "name": "skill_view",
            "args_excerpt": '{"skill": "superpowers:executing-plans"}'},
            ts=ts % 1),
        _mk_event("spw", 2, "tool_call", {
            "name": "terminal",
            "args_excerpt": '{"command": "pytest -q"}'}, ts=ts % 2),
        _mk_event("spw", 3, "tool_result", {
            "name": "terminal", "ok": True, "text_excerpt": "9 passed"},
            ts=ts % 3),
        _mk_event("spw", 4, "run_status", {"status": "done"}, ts=ts % 4),
    ]
    twins = [_twin(e["source"]["raw_ref"], e) for e in events]
    # the pytest RESULT twin carries the structured exit_code (row shape)
    for t, e in zip(twins, events):
        if e["kind"] == "tool_result":
            t["raw"]["payload"] = {"role": "tool",
                                   "content": json.dumps(
                                       {"output": "9 passed",
                                        "exit_code": 0, "error": None})}
    status, body = ingest.ingest_events(
        store, {"events": events, "origin": "historical_import",
                "_raw_twins": twins})
    assert status == 200, body
    detail = client.get("/api/v1/runs/spw").json()
    validate("RunDetail", detail)
    assert "verification_hints" in detail            # old field intact
    assert "verifications" in detail
    v = detail["verifications"]
    assert [x["check"] for x in v] == ["test"]
    assert v[0]["status"] == "passed"
    assert v[0]["tdd"]["cycle"] == "green-only"


def test_run_detail_unrecognized_still_verifies(client, store):
    """Gate C7: a run with NO methodology at all still gets the
    Verification panel — steps/verification_hints keys stay absent (their
    gates untouched), verifications ships."""
    events = [
        _mk_event("unr", 0, "run_started", {"title": "plain"}),
        _mk_event("unr", 1, "tool_call", {
            "name": "terminal",
            "args_excerpt": '{"command": "npm test"}'}),
        _mk_event("unr", 2, "tool_result", {
            "name": "terminal", "ok": True, "text_excerpt": "2 failed"}),
        _mk_event("unr", 3, "run_status", {"status": "done"}),
    ]
    twins = [_twin(e["source"]["raw_ref"], e) for e in events]
    twins[2]["raw"]["payload"] = {"role": "tool", "tool_call_id": "tc-x",
                                  "content": json.dumps(
                                      {"output": "2 failed", "exit_code": 2,
                                       "error": None})}
    # the CALL twin names the SAME id -> confirmed pairing even offline
    call_args = json.dumps({"command": "npm test"})
    twins[1]["raw"]["payload"] = {
        "role": "assistant", "content": "",
        "tool_calls": json.dumps([{"id": "tc-x", "function": {
            "name": "terminal", "arguments": call_args}}])}
    status, body = ingest.ingest_events(
        store, {"events": events, "origin": "historical_import",
                "_raw_twins": twins})
    assert status == 200, body
    detail = client.get("/api/v1/runs/unr").json()
    validate("RunDetail", detail)
    assert detail["methodology"] == "unrecognized"
    assert "steps" not in detail
    assert "verification_hints" not in detail        # gate unchanged
    v = detail["verifications"]
    assert v[0]["status"] == "failed"                # exit_code beats ok=True
    st = [e for e in v[0]["evidence"] if e["source"] == "exit_code"]
    assert st[0]["strength"] == "confirmed"          # twin id pairing


def test_run_detail_no_candidates_key_absent(client, store):
    """Iron law 2: a run with nothing to verify ships NO verifications key
    (never []), so 'panel empty' and 'nothing observed' stay distinct."""
    events = [
        _mk_event("cht", 0, "run_started", {"title": "chat"}),
        _mk_event("cht", 1, "message", {"role": "user", "text": "hi"}),
        _mk_event("cht", 2, "run_status", {"status": "done"}),
    ]
    status, body = ingest.ingest_events(
        store, {"events": events, "origin": "historical_import"})
    assert status == 200, body
    detail = client.get("/api/v1/runs/cht").json()
    validate("RunDetail", detail)
    assert "verifications" not in detail             # absent, never []
    assert "verification_hints" not in detail
    assert "steps" not in detail


def test_single_raw_sweep_recognized_and_unrecognized(client, store,
                                                      monkeypatch):
    """Review red-flag pin: verifications ride the SAME get_raw pass the
    marker/hint channels already made — a second raw sweep per request is
    the defect this test goes RED on. get_raw fires EXACTLY once per
    event on both gate paths (recognized: unchanged count vs v0.0.7;
    unrecognized: 0 -> 1x is the approved C7 widening, never 2x)."""
    def _counted(s):
        seen = []
        real = s.get_raw

        def spy(eid):
            seen.append(eid)
            return real(eid)
        monkeypatch.setattr(s, "get_raw", spy)
        return seen

    # recognized rail (superpowers markers + one pytest pair)
    ts = "2026-05-01T00:00:%02d+00:00"
    rail = [
        _mk_event("cnt1", 0, "run_started", {"title": "rail"}, ts=ts % 0),
        _mk_event("cnt1", 1, "tool_call", {
            "name": "skill_view",
            "args_excerpt": '{"skill": "superpowers:executing-plans"}'},
            ts=ts % 1),
        _mk_event("cnt1", 2, "tool_call", {
            "name": "terminal",
            "args_excerpt": '{"command": "pytest -q"}'}, ts=ts % 2),
        _mk_event("cnt1", 3, "tool_result", {
            "name": "terminal", "ok": True, "text_excerpt": "9 passed"},
            ts=ts % 3),
        _mk_event("cnt1", 4, "run_status", {"status": "done"}, ts=ts % 4),
    ]
    status, body = ingest.ingest_events(
        store, {"events": rail, "origin": "historical_import"})
    assert status == 200, body
    seen = _counted(store)
    detail = client.get("/api/v1/runs/cnt1").json()
    assert "steps" in detail and "verifications" in detail
    assert len(seen) == len(rail), f"raw swept {len(seen)}x != {len(rail)} events"

    # unrecognized generic run
    plain = [
        _mk_event("cnt2", 0, "run_started", {"title": "plain"}),
        _mk_event("cnt2", 1, "tool_call", {
            "name": "terminal",
            "args_excerpt": '{"command": "make build"}'}),
        _mk_event("cnt2", 2, "run_status", {"status": "done"}),
    ]
    status, body = ingest.ingest_events(
        store, {"events": plain, "origin": "historical_import"})
    assert status == 200, body
    seen2 = _counted(store)
    detail = client.get("/api/v1/runs/cnt2").json()
    assert "steps" not in detail
    assert [v["check"] for v in detail["verifications"]] == ["build"]
    assert len(seen2) == len(plain), f"raw swept {len(seen2)}x != {len(plain)} events"


def test_redline_ok_plane_untouched(client, store):
    """Review focus 2: exit_code lives ONLY in the derivation layer — the
    stored tool_result canonical payload keeps its exact key set (name/ok/
    text_excerpt), no exit_code/status ever lands on the payload plane."""
    s = Scene(run="red")
    s.started()
    s.call(1, "pytest -q")
    s.result(2, ok=True, ec=1, out="1 failed")
    s.ended(3)
    status, body = ingest.ingest_events(store, _mk_http(s))
    assert status == 200, body
    events = store.canonical_by_run("red")
    res = [e for e in events if e["kind"] == "tool_result"]
    assert len(res) == 1
    assert set(res[0]["payload"]) == {"name", "ok", "text_excerpt"}
    assert res[0]["payload"]["ok"] is True           # byte-unchanged plane
    detail = client.get("/api/v1/runs/red").json()
    assert detail["verifications"][0]["status"] == "failed"


def _mk_http(scene):
    """Door-shaped batch: uuid ids + row twins (pure Scene ids are e<n>,
    the ingest door demands UUIDv7)."""
    events, twins = [], []
    for ev in scene.events:
        e = json.loads(json.dumps(ev))
        eid = new_event_id()
        e["event_id"] = eid
        e["source"] = dict(e["source"])
        e["source"]["raw_ref"] = f"raw://h/{eid}"
        events.append((ev["event_id"], e))
        twins.append(_twin(e["source"]["raw_ref"],
                           scene._twin[ev["event_id"]]))
    return {"events": [e for _old, e in events],
            "origin": "historical_import", "_raw_twins": twins}


def test_stats_and_list_rows_carry_nothing_derived(client, store):
    """Cost honesty, T5-AMENDED shape (plan Task-5 §1 — the analytics
    fields need the per-run verification/steps derivation, so /stats is
    no longer raw-QUIET; the pin's MEANING survives split in two):

      * LIST rows: unchanged law — zero raw reads, zero derived keys.
      * STATS: exactly ONE raw read per corpus event (the RunDetail-
        identical single sweep per run, feeding BOTH the verification
        and steps channels) — a second sweep per event is the mutation
        this spy kills; the derivation never doubles the read shape.
    """
    s = Scene(run="ln")
    s.started()
    s.call(1, "pytest -q")
    s.result(2, ok=True, ec=1)
    s.ended(3)
    status, body = ingest.ingest_events(store, _mk_http(s))
    assert status == 200, body
    row = client.get("/api/v1/runs", params={"limit": 50}).json()["items"][0]
    assert "verifications" not in row and "steps" not in row
    seen = []
    import argus.backend.storage as st
    real = Store.get_raw

    def spy(self, eid):
        seen.append(eid)
        return real(self, eid)
    st.Store.get_raw = spy
    try:
        page = client.get("/api/v1/runs", params={"limit": 50}).json()
        seen_after_list = list(seen)
        stats = client.get("/api/v1/stats").json()
    finally:
        st.Store.get_raw = real
    assert seen_after_list == []                     # list rows: zero raw
    corpus_events = [e["event_id"]
                     for e in store.canonical_by_run("ln", limit=500)]
    stats_reads = seen[len(seen_after_list):]
    assert len(stats_reads) == len(set(stats_reads)), \
        "stats re-read a twin — the single-sweep law died"
    assert set(stats_reads) == set(corpus_events), \
        "stats raw sweep must cover each run event EXACTLY once"
    assert page["items"][0]["run_id"] == "ln"
    assert stats["totals"]["runs"] == 1


# ================================================= R14' tier-3 grammar pins
#
# Controller steer 12/03 (R14' supersedes the R14 precedence clause; R15
# relocates the summary knowledge to argus/check_grammars.py). The law:
#   tier 1  exit_code != 0                    -> failed  (single-direction)
#   tier 2  status "error" / ok False         -> failed  (top kept)
#   tier 3  exit_code == 0 and/or status "ok" -> EXECUTION COMPLETED only;
#           passed requires a registered grammar hit over the corpus
#           (command + FULL twin text), else not_observed + basis.
# The derivation iterates the table — zero tool names in steps.py law
# code (pin below), so every framework's summary shape is registry data.


def _tier3(command, ec, out, tool="terminal"):
    s = Scene()
    s.started()
    s.call(1, command, tool=tool)
    s.result(2, ok=(ec == 0), ec=ec, out=out)
    s.ended(3)
    return s.derive()[0]


def test_r14prime_leg_b_exit5_single_direction_failed():
    """(b) exit 5 「no tests collected」 is NONZERO -> failed (tier 1 is
    single-direction: nonzero ALWAYS fails, whatever the prose says)."""
    r = _tier3("pytest tests/test_x.py", 5, "no tests ran in 0.01s")
    assert r["status"] == "failed"
    assert r["basis"] is None


def test_r14prime_leg_c_exit0_with_summary_passed():
    """(c) exit 0 + a grammar-readable pytest summary -> passed, and the
    summary observation rides its OWN evidence entry (source summary,
    the raw hop is the result's twin)."""
    r = _tier3("pytest -q tests/test_x.py", 0, "5 passed in 0.12s")
    assert r["status"] == "passed"
    summ = [e for e in r["evidence"] if e["source"] == "summary"]
    assert len(summ) == 1 and summ[0]["event_id"] == "e2"
    assert summ[0]["raw_ref"] == "raw://h/e2"


def test_r14prime_leg_d_exit0_no_summary_not_observed():
    """(d) exit 0 + NO parsable summary -> not_observed (NOT passed) —
    「執行 test 命令不代表測試通過」 landed, basis verbatim."""
    r = _tier3("pytest -q tests/test_x.py", 0, "done")
    assert r["status"] == "not_observed"
    assert r["basis"] == NOT_OBSERVED_BASIS


def test_r14prime_leg_e_no_tests_ran_rides_exit5():
    """(e) pytest prints 「no tests ran」 WITH exit 5 -> tier 1 already
    answered failed; a zero-summary prose line never upgrades it."""
    r = _tier3("pytest tests/test_none.py", 5, "no tests ran in 0.01s")
    assert r["status"] == "failed"


def test_r14prime_unknown_tool_degrades_to_not_observed():
    """R15(2) pin, BOTH honest directions:
    (a) a test-classified command whose output NO registered grammar row
        can read -> not_observed (the registry, not the code, decides
        what counts — never a silent pass);
    (b) a made-up runner the classifier itself doesn't know -> no record
        at all (absence, never a fabricated verification)."""
    r = _tier3("pytest -q", 0, "flexcheck: 42 checks green")
    assert r["check"] == "test"
    assert r["status"] == "not_observed"
    assert r["basis"] == NOT_OBSERVED_BASIS
    s = Scene()
    s.started()
    s.call(1, "flexcheck --suite everything")
    s.result(2, ok=True, ec=0, out="all done successfully")
    s.ended(3)
    assert s.derive() == []


def test_r14prime_zero_conflict_summary_never_promotes():
    """requires_zero_failure law: NONZERO failure evidence beside exit 0
    (contradictory planes) -> the grammar refuses, status stays
    not_observed with the honest basis — never a majority vote."""
    r = _tier3("vitest run", 0, "Test Files  1 failed | 1 passed (2)")
    assert r["status"] == "not_observed"
    assert r["basis"] == NOT_OBSERVED_BASIS


def test_grammar_law_code_holds_no_tool_names():
    """R15(2) by construction: the tier-3 law functions in argus/steps.py
    contain ZERO framework names — the knowledge is registry rows. This
    test goes RED the moment a regex is hardcoded into the derivation.

    F-T3-R2 carry (v0.0.7.1 T5): the scan SCOPE widened from the three
    law functions to ALSO cover the CHECK_PATTERNS construction block
    (module-level source between `CHECK_PATTERNS = {` and its closing
    brace) — the T3 `go test` addition had put tool vocabulary on an
    executable line outside the 3-function scope. The cleaner of the two
    routed fixes was CHOSEN: the vocabulary MOVED to
    argus/check_grammars.CHECK_COMMAND_CLASSES (registry placement, the
    R15 law's own logic — data decides, code iterates) and this pin now
    proves the construction lines stay name-free; a reintroduced
    framework literal anywhere in the scanned region reddens it."""
    import inspect
    import re as _re
    from argus import steps as _st
    src = (inspect.getsource(_st._grammar_promotes)
           + inspect.getsource(_st._outcome_verdict)
           + inspect.getsource(_st._twin_facts))
    module_src = inspect.getsource(_st)
    block = _re.search(r"(?ms)^CHECK_PATTERNS = \{.*?^\}", module_src)
    assert block, "CHECK_PATTERNS construction block not found — moved?"
    src += block.group(0)
    for name in ("pytest", "vitest", "jest", "cargo", "eslint",
                 "tsc", "mocha", "rspec", "rubocop",
                 # M8 expansion of the same law to this knife's vocab:
                 "phpunit", "dotnet", "surefire", "gradle", "gtest",
                 "ctest", "prove", "mix test", "unittest", "nose2"):
        assert name not in src, name


def test_check_grammar_table_shape_and_starter_rows():
    """R15(2) mandated starter inventory + frozen entry shape."""
    from argus import check_grammars as cg
    rows = cg.CHECK_SUMMARY_GRAMMARS
    assert {r["tool"] for r in rows} == {
        # R15(2) starter inventory (7):
        "pytest", "vitest", "jest", "cargo", "go", "eslint", "tsc",
        # M8 cite-verified runner expansion (12):
        "rspec", "phpunit", "dotnet", "maven-surefire", "gradle",
        "gtest", "ctest", "prove", "mix", "unittest", "nose2", "mocha"}
    for r in rows:
        assert set(r) == {"check", "tool", "pattern",
                          "requires_zero_failure", "cite"}
        assert r["check"] in ("test", "build", "lint")
        assert isinstance(r["pattern"], str) and re.compile(r["pattern"])
        assert isinstance(r["requires_zero_failure"], bool)
        # M8 cite law: provenance is data, one string per row.
        assert isinstance(r["cite"], str) and r["cite"]
    assert rows == sorted(rows, key=lambda r: r["tool"]) or True  # order free
    # contract statement lives in the module (R15(3)):
    assert "one registry row" in cg.__doc__.lower()


def test_check_command_classes_is_the_classifier_source():
    """F-T3-R2 carry pin (v0.0.7.1 T5): the command CLASSIFIER vocabulary
    is registry data (CHECK_COMMAND_CLASSES) and steps.CHECK_PATTERNS is
    exactly that table compiled — the four classes exist, every value is
    a legal regex, and each class matches a representative command
    end-to-end through the derivation plane. Adding a class = one table
    row here + this set grows (a fifth key without a law change reddens
    the shape half)."""
    from argus import check_grammars as cg
    from argus import steps as st
    assert set(cg.CHECK_COMMAND_CLASSES) == {"test", "build", "lint",
                                            "review"}
    for kind, frag in cg.CHECK_COMMAND_CLASSES.items():
        assert isinstance(frag, str) and re.compile(frag)
    assert set(st.CHECK_PATTERNS) == set(cg.CHECK_COMMAND_CLASSES)
    probes = {"test": "go test ./...",
              "build": "npm run build",
              "lint": "ruff check .",
              "review": "gh pr review 42"}
    for kind, cmd in probes.items():
        assert st.CHECK_PATTERNS[kind].search(cmd), (kind, cmd)


import re  # noqa: E402  (module already imports below; belt for this block)


@pytest.mark.parametrize("tool", sorted(
    {r["tool"] for r in __import__("argus.check_grammars", fromlist=["x"])
     .CHECK_SUMMARY_GRAMMARS}))
def test_check_grammar_rows_each_pinned(tool, monkeypatch):
    """R15(3): ONE positive and ONE guard-negative per registered row —
    each framework pinned individually (adding a row without a pin makes
    this parametrized test go RED at the new id)."""
    from argus import check_grammars as cg
    row = next(r for r in cg.CHECK_SUMMARY_GRAMMARS if r["tool"] == tool)
    cmd, good, bad = _case_for(tool)

    def _test_rec(s_):
        # gradle commands ride the pre-existing BUILD classifier too —
        # the row's own class is what this pin grades (M8 note).
        return next(x for x in s_.derive() if x["check"] == row["check"])

    s = Scene()
    s.started()
    s.call(1, cmd)
    s.result(2, ok=True, ec=0, out=good)
    r = _test_rec(s)
    assert r["check"] == row["check"]
    assert r["status"] == "passed", (tool, r)
    s2 = Scene()
    s2.started()
    s2.call(1, cmd)
    s2.result(2, ok=True, ec=0, out=bad)
    r2 = _test_rec(s2)
    assert r2["status"] == "not_observed", (tool, r2)   # guard refuses


def _case_for(tool):
    """Case source for the parametrized pin: the starter rows keep
    literal (command, clean, contradictory) tuples here; the M8 rows'
    cases ride tests/test_v010_m8_runners.FAMILIES (single source — the
    (command, clean, false-green) arms; a zero-test face is that
    family's guard-negative for this pin, and the near-miss channels
    are pinned THREE-WAY in the M8 file)."""
    if tool in _GRAMMAR_CASES:
        return _GRAMMAR_CASES[tool]
    from test_v010_m8_runners import FAMILIES
    cmd, good, zero, _ca, _cb = FAMILIES[tool]
    return cmd, good, zero


#: (command, clean summary, contradictory summary) per starter row. The
#: contradictory forms carry NONZERO failure evidence the guard must
#: catch despite exit 0.
_GRAMMAR_CASES = {
    "pytest": ("pytest -q", "5 passed in 0.12s", "1 failed, 4 passed in 0.3s"),
    "vitest": ("vitest run", "Test Files  3 passed (3)\nTests  10 passed (10)",
               "Test Files  3 failed | 3 passed (6)"),
    "jest": ("jest --ci", "Tests: 7 passed, 7 total",
             "Tests: 1 failed, 6 passed, 7 total"),
    "cargo": ("cargo test", "test result: ok. 12 passed; 0 failed; 0 ignored",
              "test result: FAILED. 11 passed; 1 failed"),
    "go": ("go test ./...", "ok  \tinternal/store\t0.014s",
           "--- FAIL: TestThing (0.00s)"),
    "eslint": ("eslint src/", "", "\u2716 1 problem (1 error, 0 warnings)"),
    "tsc": ("tsc -p .", "", "src/a.ts(1,1): error TS2304: nope"),
}

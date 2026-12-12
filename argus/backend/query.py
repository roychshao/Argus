"""Query-side projections for /api/v1/* (v0.0.3 blade 4/8, Task 5).

Ruling R-L — the only inputs are the Canonical Store and the latest
interpretation record. argus/trace.py is deliberately NOT imported here:
the /api/v1/* surface mirrors the contract shapes (openapi
additionalProperties:false) directly; the Hermes plugin keeps its own
trace.py path untouched (brief: zero behaviour change). The one retained
session_id lives where the contract says — worker.session_id.

Stage model: events group by trace.worker_id (absent == the run's root,
the main worker); the main group comes first, then workers by their first
event seq — stage_count fields the UI pipeline reads ride this grouping.
This backend path never calls adapters.superpowers.classify (that stays
plugin-side): every stage is labelled kind 'other' and name 'main'/'' —
the KNOWN v0.0.3 SIMPLIFICATION (the stage_kind vocabulary migration is
v0.0.3+ per ADR-0003 §3; the contract's kind enum allows 'other', so the
shape holds). Methodology and dev_activity project from the interpretation
record (null methodology -> 'unrecognized', semantic-pipeline §Resolution;
dev_activity absent == never asserted, §Dev-Activity).

Run status follows storage-policy §5 (canonical six -> trace.py four:
done/failed/running/unknown, interrupted+timed_out -> failed, anything
outside the vocabulary -> unknown, never defaulted to done) folded per
trace.py Run.summary_row precedence: any failed stage -> failed, else any
running -> running, else all done -> done, else unknown.

v0.0.6 T2 (design §5.2-§5.4) adds ONE convergence point: _steps_projection,
called by run_detail only (list/stats rows stay lean). Steps and
verification hints are NEVER stored and NEVER ride the record — the builder-
check #6 ruling makes them query-time derivations over the SAME single raw-
twin sweep (markers and hint texts share one get_raw pass per request);
the record contributes only its methodology/recognition JUDGMENTS.
"""
import base64
import bisect
import json
import re
from datetime import datetime, timedelta, timezone
from types import MappingProxyType

from .. import steps
from .. import tasks as _tasks
from .. import rework as _rework
from ..artifacts_grammar import ARTIFACT_TOOLS, ARTIFACT_KIND_FILE, artifact_candidates
from . import runtimes_registry as _registry
from .storage import Store, json_bytes_default

__all__ = ["instance_info", "list_runs_page", "run_detail",
           "run_events_page", "interpretation_view", "stats_view",
           "RUN_EXISTS_SQL", "SYNTHETIC_DATASET_PREFIX"]

#: v0.0.4 T3 (design §4): a dataset id with this prefix is SYNTHETIC
#: (demo-generator output, imported through the real door). Detection is a
#: dataset-id probe — the id shape alone, no table, no flags. The generator
#: lands in T4; this constant is the contract of the `demo:` grammar.
SYNTHETIC_DATASET_PREFIX = "demo:"

#: v0.0.4 T4 (review carry F2, binding): the probe grammar is ANCHORED —
#: ^demo: on the dataset id, NEVER a substring test. 'my-demo-2026' and
#: 'xdemo:2' are real-data ids and must stay unlisted; 'demo:seed1' is the
#: generator's shape. tests/test_backend_demo.py::test_prefix_grammar_trap
#: pins both directions; substring/colon-drop mutations go RED there.
_SYNTHETIC_ID_RE = re.compile("^" + re.escape(SYNTHETIC_DATASET_PREFIX))

#: v0.0.7.1 T5 (brief §5「Token / cost 僅在來源確實提供時顯示」; wording
#: fixed in the v0.0.8 T3 fix round, review F-T3-R1 + controller R1/R3
#: ruling): this reason renders on BOTH the token and the cost triplet
#: legs, so the negation must cover BOTH fields — and it is phrased at
#: SOURCE level because the v0.0.8 1B amendment lets the contract carry
#: usage, so a contract-level denial would be stale whenever this fires.
#: It renders ONLY on the zero-usage leg (no usage facts observed);
#: never a 0 and never an estimate (缺資料不可當 0 law). Single site:
#: openapi + every test reference this constant by name, never a copy.
TOKEN_COST_ABSENT_REASON = "Source provided no token or cost data."

#: R-M / ADR-0004: what GET /api/v1/instance honestly reports.
#: CONTRACT_VERSION names the CONTRACT SERVED (capabilities negotiation key
#: — v0.0.4 T5 decision, ADR-0004 §Decision.4 + the /stats negotiation text):
#: the additive GET /api/v1/stats amendment changes no required field, no
#: schema and no event semantics, so the served contract identity STAYS
#: "0.0.3"; clients discover /stats by feature-probe (404), per the owner
#: ruling embedded in openapi — NOT by a contract_version bump.
CONTRACT_VERSION = "0.0.3"

#: v0.0.4 T5 (review F4 close): InstanceInfo.version is the PRODUCT RELEASE
#: label — what the dashboard sidebar renders (web/src/App.tsx reads
#: info.version). Bumping the release must move this, never the contract key
#: above. FastAPI's app.version in app.py carries the same release label.
#: v0.0.6 T5 (CF3, same convention): release label moved 0.0.5 -> 0.0.6;
#: contract key STAYS (the v0.0.6 read-model amendment is additive-only,
#: zero required-field change — ADR-0004 feature-probe discipline).
#: v0.0.7 T4 (same convention, approved release-label-trio exception):
#: 0.0.6 -> 0.0.7; contract key STAYS (the artifacts amendment is
#: additive-only — RunDetail +artifacts, zero required-field change).
#: interpretation.PRODUCED_BY deliberately STAYS @0.0.6: the scan logic
#: that stamps interpretation records did not change this blade —
#: artifact events are never methodology input (ADR-0001); the storage-
#: @0.0.4 precedent (v0.0.6 shipped with produced_by@0.0.3 unchanged
#: until the scan actually moved) applies verbatim.
#: v0.0.7.1 T5 (this blade): 0.0.7 -> 0.0.7.1; contract key STAYS
#: (additive-only read fields everywhere — ADR-0004). UNLIKE v0.0.7, the
#: scan logic DID move this line (T1 conflicts lift) —
#: interpretation.PRODUCED_BY was BUMPED to @0.0.7.1 for exactly that
#: reason (see the in-file comment there); storage.py carries ZERO diff
#: vs refs/tags/v0.0.7^{commit} (git-diff proof cited in the CHANGELOG —
#: the storage plane ships no version stamp of its own to move).
#: v0.0.8 T6 (this blade): 0.0.7.1 -> 0.0.8; contract key STAYS 0.0.3
#: (Event Protocol + openapi touched ADDITIVE-ONLY under the owner-1B
#: authorization, required lists byte-identical — ADR-0004). storage.py
#: AND interpretation.py carry ZERO diff vs refs/tags/v0.0.7.1^{commit}
#: (git-diff proofs cited in the CHANGELOG v0.0.8 section) -> the
#: PRODUCED_BY stamp deliberately STAYS @0.0.7.1: v0.0.8 moved no scan
#: logic, so the v0.0.7 precedent ("the stamp rides the scan logic, not
#: the release label") applies verbatim.
#: v0.0.8.1 T4 (this blade): 0.0.8 -> 0.0.8.1; contract key STAYS 0.0.3
#: (the sdd_evidence face is pure ADDITIVE-optional on RunDetail +
#: openapi RE-PIN `041871c0…`, required lists untouched — ADR-0004).
#: storage.py AND interpretation.py carry ZERO diff vs the v0.0.8.1
#: branch lineage base ea8ec66 (v0.0.8 tag NOT cut — awaiting Roy;
#: git-diff proofs cited in the CHANGELOG v0.0.8.1 section) ->
#: PRODUCED_BY deliberately STAYS
#: @0.0.7.1: v0.0.8.1 moved NO interpretation scan logic —
#: derive_sdd_evidence is a query-time view (steps.py, never stored,
#: never part of a revision comparison tuple), so the "stamp rides the
#: scan logic" precedent applies verbatim.
#: v0.0.9 T4 (this blade): 0.0.8.1 -> 0.0.9; contract key STAYS 0.0.3
#: (RunDetail +`tasks` (H1) and +`rework` (K1) are pure ADDITIVE-optional
#: READ keys — openapi RE-PIN chain `f2d3aa31…`(H1) -> `bfea40b9…`(K1,
#: live), required lists byte-identical — ADR-0004). storage.py AND
#: interpretation.py carry ZERO diff vs refs/tags/v0.0.8.1^{commit}
#: (git-diff proof cited in the CHANGELOG v0.0.9 section) ->
#: PRODUCED_BY deliberately STAYS
#: @0.0.7.1: v0.0.9 moved NO interpretation scan logic — the tasks
#: projection (argus/tasks.py) and the rework derivation (argus/rework.py)
#: are query-time pure views, exactly the v0.0.8.1 derive_sdd_evidence
#: precedent (never stored, never part of a revision comparison tuple;
#: steps.py's only v0.0.9 diff is the keyword-only attempt_trace on
#: derive_verifications, default False = pre-existing call sites
#: byte-identical, and interpretation.py's sole steps entry point is
#: classify_recognition — untouched). "The stamp rides the scan logic,
#: not the release label" (v0.0.6/0.0.7.1/0.0.8/0.0.8.1) applies verbatim.
#: v0.0.10 T4 (this blade): 0.0.9 -> 0.0.10; contract key STAYS 0.0.3
#: (MEP Phase 1 is wire-neutral by design — argus.openapi.yaml,
#: argus/events.py and collector/ carry ZERO diff vs the v0.0.9 branch
#: tip aca2438 (v0.0.9 tag NOT cut — awaiting Roy); git-diff proof cited
#: in the CHANGELOG v0.0.10 section. No RE-PIN: sentinel unchanged).
#: storage.py AND interpretation.py carry ZERO diff vs the same base ->
#: PRODUCED_BY deliberately STAYS
#: @0.0.7.1: v0.0.10 moved NO interpretation scan logic. The two stamp
#: entry points are untouched (interpretation.py's sole steps entry is
#: classify_recognition; the module diff vs v0.0.9 is 0 lines); the
#: steps.py diff is confined to the query-time derive_sdd_evidence face
#: — a keyword-only methodology=None parameter whose default binds THE
#: SAME module-table rows as every pre-port call site (byte-identical by
#: construction) — plus the read-time gate evidence_plane_open; neither
#: is ever stored nor part of a revision comparison tuple, exactly the
#: v0.0.8.1 derive_sdd_evidence precedent. The derivator SIGNATURE moved
#: (an adaptation-point parameterization per contracts §20), but the
#: STAMP rides the scan LOGIC that produces interpretation records — the
#: scan did not move, so re-stamping would lie about record provenance
#: (older records were not produced by different logic). The M2 wire
#: golden (docs/evidence/v010-m2/, 4-way byte-EQUAL) proves the whole
#: port is behavior-preserving. "The stamp rides the scan logic, not
#: the release label" (v0.0.6/0.0.7.1/0.0.8/0.0.8.1/0.0.9) applies
#: verbatim.
#: v0.0.10.2 honesty patch-insert (this knife, owner「開」12/10): the
#: read-side honesty law (H1 unmapped close wording -> unknown, H2
#: goal-less delegate stays unlabeled) + U1 census; PRODUCED_BY stays as
#: for v0.0.10.1 (interpretation scan logic otherwise unchanged since
#: 0.0.7.1). See docs/superpowers/plans/2026-12-10-v00102-honesty.md.
#: v0.0.10.1 patch-insert (this knife, owner ruling 12/07): 0.0.10 ->
#: 0.0.10.1 carries the POST-APPROVAL work on the v0.0.10 line (M6 ladder
#: retirement + order refresh, M7 debt knife, M8 runner table 7->19, M9
#: Relations fold, P-093 conflict fixture, P-094 merge-trailer discipline)
#: as a PATCH INSERT — same convention as v0.0.8.1 (24608ab/4deaee4).
#: Contract key STAYS 0.0.3 (no RE-PIN: wire surface untouched). Scan
#: logic STAYS byte-zero: argus/backend/interpretation.py, storage.py,
#: normalizers/, events.py, openapi.yaml and collector/ carry ZERO diff
#: vs tags/v0.0.9^{commit} aca24385 (git-diff proof cited in the
#: CHANGELOG v0.0.10.1 section) -> PRODUCED_BY deliberately STAYS
#: @0.0.7.1. steps.py / evidence_grammar.py / runtimes_registry.py /
#: trace.py moves after the v0.0.10 tag are query-time view + profile
#: plumbing; the load-bearing zero-drift proof is the M2/M8 wire golden
#: digest 1bfc11af…31f231d2 UNCHANGED THROUGHOUT every knife.
RELEASE_VERSION = "0.0.10.2"

#: raw_ref grammar, storage-policy §1/§2
_RAWREF_PREFIX = "raw://"

#: storage-policy §5 projection table (verbatim rows; off-table values ->
#: 'unknown' — never 'done', iron law 1).
STATUS_MAP = {"done": "done", "failed": "failed", "interrupted": "failed",
              "timed_out": "failed", "running": "running", "unknown": "unknown"}

RUN_EXISTS_SQL = "SELECT 1 FROM canonical WHERE run_id = ? LIMIT 1"


def run_exists(store: Store, run_id: str) -> bool:
    # v0.0.3.2 T1: this bypassing read was the last unlocked connection use
    # outside storage.py — same shared conn, same rule: take the store lock.
    with store._lock:
        row = store._con.execute(RUN_EXISTS_SQL, (run_id,)).fetchone()
    return row is not None


# ------------------------------------------------------------------ instance

def instance_info(store: Store) -> dict:
    """GET /api/v1/instance — registry 'test connection' answer (InstanceInfo).
    dataset_ids come from the Raw Store; the full scan is the known v0.0.3
    simplification (a DISTINCT query belongs to a storage.py blade later —
    this task adds no store methods)."""
    datasets = sorted({raw["dataset_id"] for raw in store.iter_raw()})
    return {
        "name": "Argus",
        "version": RELEASE_VERSION,
        "api_version": "v1",
        "dataset_ids": datasets,
        "capabilities": {
            "live_stream": True,          # this app implements /api/v1/stream
            "contract_version": CONTRACT_VERSION,
        },
    }


# ---------------------------------------------------------------- run facts

def _run_events(store: Store, run_id: str) -> list[dict]:
    """Every canonical event of one run, seq-ascending, paged to exhaustion."""
    events: list[dict] = []
    after: int | None = None
    while True:
        page = store.canonical_by_run(run_id, after_seq=after, limit=500)
        if not page:
            return events
        events.extend(page)
        after = page[-1]["seq"]


def _worker_groups(events: list[dict]) -> list[tuple[str, list[dict]]]:
    """Group by trace.worker_id; the root group (worker_id absent, or equal
    to the run's own id) leads, workers follow by first event seq (R-L)."""
    groups: dict[str, list[dict]] = {}
    for ev in events:
        wid = ev["trace"].get("worker_id") or events[0]["trace"]["run_id"]
        groups.setdefault(str(wid), []).append(ev)
    root = events[0]["trace"]["run_id"] if events else ""
    ordered = sorted(groups.items(), key=lambda kv: (kv[0] != root,
                                                     kv[1][0]["seq"]))
    return ordered


def _project_status(payload_status) -> str:
    """Last-resort mapping (F4 pin): CanonicalEvent.from_dict enforces the
    closed vocabulary upstream, so off-table values only arrive via bypassing
    callers — they map to 'unknown', never 'done'."""
    return STATUS_MAP.get(payload_status, "unknown")


def _group_status(evs: list[dict], is_main: bool) -> str:
    kind = "run_status" if is_main else "worker_status"
    last = [e for e in evs if e["kind"] == kind]
    if not last:
        return "unknown"
    return _project_status(last[-1]["payload"].get("status"))


def _tool_rows(evs: list[dict]) -> tuple[list[dict], int]:
    """trace.py ToolCall rows rebuilt from the fact stream: calls in seq
    order paired FIFO by tool name with their tool_result events. ok mirrors
    argus/runtimes/hermes.py:335 discipline — has_result AND not
    result-says-failure; the pairing key is the name (no call id on the
    canonical plane). tools_total is the real call count (no cap here)."""
    calls: list[dict] = []
    by_name: dict[str, list[dict]] = {}
    for ev in evs:
        if ev["kind"] == "tool_call":
            row = {"name": str(ev["payload"].get("name", "")),
                   "ok": False,                       # no result yet (pending)
                   "_answered": False,
                   "ts": ev["occurred_at"],
                   "args": ev["payload"].get("args_excerpt")}
            calls.append(row)
            by_name.setdefault(row["name"], []).append(row)
        elif ev["kind"] == "tool_result":
            name = str(ev["payload"].get("name", ""))
            open_rows = [r for r in by_name.get(name, [])
                         if not r["_answered"]]
            if open_rows:
                row = open_rows[0]
                row["_answered"] = True
                row["ok"] = bool(ev["payload"].get("ok", False))
    for r in calls:
        r.pop("_answered", None)
    return calls, len(calls)


def _facts(store: Store, run_id: str) -> dict:
    """The single per-run computation both projections read from."""
    events = _run_events(store, run_id)
    started_ev = next((e for e in events if e["kind"] == "run_started"), None)
    title = started_ev["payload"].get("title") if started_ev else None
    started = started_ev["occurred_at"] if started_ev else (
        events[0]["occurred_at"] if events else None)
    rec = store.latest_interpretation(run_id)
    methodology = rec["methodology"] if rec else None
    groups = _worker_groups(events)
    root = events[0]["trace"]["run_id"] if events else run_id
    stages = []
    for wid, evs in groups:
        is_main = wid == root
        spawn = next((e for e in evs if e["kind"] == "worker_spawned"), None)
        start_ev = next((e for e in evs if e["kind"] == "run_started"), None)
        tools, tools_total = _tool_rows(evs)
        summary = next((e["payload"].get("text")
                        for e in reversed(evs)
                        if e["kind"] == "message"
                        and e["payload"].get("role") == "assistant"), None)
        status = _group_status(evs, is_main)
        ended = None
        status_evs = [e for e in evs
                      if e["kind"] == ("run_status" if is_main else "worker_status")]
        if status_evs and status_evs[-1]["payload"].get("status") in (
                "done", "failed", "interrupted", "timed_out"):
            ended = status_evs[-1]["occurred_at"]
        stages.append({
            "name": "main" if is_main else "",   # R-L known simplification
            "kind": "other",                     # classify stays plugin-side
            "status": status,
            "started": evs[0]["occurred_at"],
            "ended": ended,
            "worker": {
                "session_id": wid,               # the contract's one session_id
                "model": (start_ev["payload"].get("model") if start_ev
                          else spawn["payload"].get("model"))
                if (start_ev or spawn) else None,
                "goal": spawn["payload"].get("goal_excerpt") if spawn else None,
                "summary": summary,
                "tools": tools,
                "status": status,
                "tools_total": tools_total,
            },
            "_runtime": evs[0]["source"]["runtime"],
        })
    statuses = [s["status"] for s in stages]
    if "failed" in statuses:
        status = "failed"
    elif "running" in statuses:
        status = "running"
    elif statuses and all(s == "done" for s in statuses):
        status = "done"
    else:
        status = "unknown"
    # v0.0.6 §5.4: the record's recognition JUDGMENT rides the wire when
    # present; a pre-v0.0.6 (NULL) record or a recordless run falls back to
    # deriving the ladder live from the events + the R-C conclusion — read
    # -time presentation, never a rewrite (test_run_detail_null_recognition
    # _old_record_falls_back pins the no-write half).
    if rec is not None and rec.get("recognition") is not None:
        recognition = rec["recognition"]
    else:
        recognition = steps.classify_recognition(
            events, methodology_resolved=methodology is not None)
    return {"events": events, "title": title, "started": started,
            "rec": rec, "methodology": methodology or "unrecognized",
            "recognition": recognition,
            "stages": stages, "status": status}


# -------------------------------------------------------------------- faces

def _summary_row(store: Store, run_id: str, f: dict | None = None) -> dict:
    """List-row projection; runtime field per contract amendment 2026-12-01
    (Roy): the run's source runtime id(s) from _runtime_of(f) — a single id
    when every event shares one runtime, else the DETERMINISTIC ORDER
    ','.join(sorted(ids)) (set iteration order is never exposed), else None
    (defensive: zero-event runs cannot exist via the API — run_ids() is
    event-derived)."""
    if f is None:
        f = _facts(store, run_id)
    stages = f["stages"]
    rts = _runtime_of(f)
    row = {
        "run_id": run_id,
        "title": f["title"],
        "started": f["started"],
        "methodology": f["methodology"],
        "stages_done": sum(1 for s in stages if s["status"] == "done"),
        "stages_total": len(stages),
        "status": f["status"],
        "runtime": (next(iter(rts)) if len(rts) == 1
                    else ",".join(sorted(rts)) if rts else None),
    }
    if f["rec"] is not None:                     # optional field: absent ==
        row["dev_activity"] = f["rec"]["dev_activity"]   # never asserted
    # v0.0.8 R3b (owner ruling B, ledger 12/05): OPTIONAL duration_ms —
    # the SAME derivation stats uses (_run_duration_ms, one law); an
    # unmeasured run OMITS the key entirely (never null, never 0 — the
    # _summary_row dev_activity precedent: absent == not asserted).
    dur = _run_duration_ms(f)
    if dur is not None:
        row["duration_ms"] = dur
    return row


def _runtime_of(f: dict) -> set[str]:
    return {e["source"]["runtime"] for e in f["events"]}


def _run_duration_validity(f: dict) -> tuple[str, int | None]:
    """(state, ms) of THE run-duration law for one facts dict — the
    classification face the stats duration facet reads for invalid
    accounting (v0.0.8 V1, design §7.1). Same endpoints as
    _run_duration_ms: run start -> the MAIN stage's terminal
    run_status ts. THIS is the single home of the main-stage name check
    (pin: tests/test_v008_r3b_duration.py::test_one_law_single_call_site
    greps the module for exactly one such comparison)."""
    main = next((s for s in f["stages"] if s["name"] == "main"), None)
    return _duration_state(f["started"],
                           main.get("ended") if main else None)


def _run_duration_ms(f: dict) -> int | None:
    """THE ONE RUN-DURATION LAW (v0.0.8 R3b, owner ruling B, ledger 12/05;
    validity classification folded in by V1, design §7.1, 12/05 owner
    review §1): run start -> the MAIN stage's terminal run_status ts, in
    whole ms. started == _facts["started"] (run_started ts, else first
    event); ended == the main group's last TERMINAL run_status event ts —
    the same value the detail face projects as stages[main].ended
    (done/failed/interrupted/timed_out are terminal; running/none is
    NOT). Unmeasurable -> None via _duration_state: INVALID (clock skew:
    delta < 0, or existing-but-unparseable endpoints) and UNMEASURED
    (missing/null endpoints) are BOTH excluded — the caller OMITS the
    fact (absent != 0, never null-filled; zero is a valid measurement) —
    identical missingness handling on every face. PURE over the facts
    dict (zero SQL, zero second sweep). stats_view's durations_ms
    accumulation and _summary_row's OPTIONAL duration_ms both call HERE —
    exactly two call sites, pinned by
    tests/test_v008_r3b_duration.py::test_one_law_single_call_site."""
    return _run_duration_validity(f)[1]


def list_runs_page(store: Store, *, runtime: str | None = None,
                   methodology: str | None = None, status: str | None = None,
                   limit: int = 25, cursor: dict | None = None) -> dict:
    """GET /api/v1/runs — deterministic keyset pagination (v0.0.3.1 audit A;
    Store.run_ids order is MIN(occurred_at), run_id tiebreak).

    R-CURSOR-1: the window is taken over the FULL ordered keyed run list
    FIRST — key = (run_first_ts, run_id), the run_ids() spine order — then
    the filters run WITHIN the window, and next_cursor is the LAST KEYED
    entry of the window (not the last returned item). Consequences, pinned
    by tests: a filtered-short page still advances correctly (no dup/skip
    across pages); a filtered-out row legitimately yields a short page.
    A run inserted BEHIND the cursor mid-traversal (backfill with an
    earlier first timestamp) is honestly outside the in-flight snapshot —
    a fresh traversal shows it. Perf note: per-run facts are computed ONLY
    for the windowed run_ids.
    cursor: None (first page) or a decode_cursor() dict — 'keyset' mode
    windows by key > cursor; 'offset' mode is the DEPRECATED v0.0.3 wire
    form and windows from an offset into the keyed list (compat kept).
    R-M: nothing is excluded by default — unrecognized runs ride the list.
    """
    keys = store.run_ids()
    first = store.run_first_ts()
    if cursor is None:
        start = 0
    elif cursor["mode"] == "keyset":
        want = (cursor["first_occurred_at"], cursor["run_id"])
        start = bisect.bisect_right([(first[r], r) for r in keys], want)
    else:                                   # deprecated legacy offset
        start = cursor["offset"]
    window = keys[start:start + limit]
    items = []
    for run_id in window:
        f = _facts(store, run_id)
        if runtime is not None and runtime not in _runtime_of(f):
            continue
        if methodology is not None:
            if f["rec"] is None:
                if methodology != "unrecognized":
                    continue
            elif methodology != (f["rec"]["methodology"] or "unrecognized"):
                continue                          # R-M: open record value
        if status is not None and f["status"] != status:
            continue
        items.append(_summary_row(store, run_id, f))
    nxt = start + len(window)
    return {"items": items,
            "next_cursor": (encode_cursor(first[window[-1]], window[-1])
                            if window and nxt < len(keys) else None)}


def encode_cursor(first_occurred_at: str, run_id: str) -> str:
    """Keyset cursor (v0.0.3.1 audit A): b64 of 'k:<iso>!<run_id>' — the
    run's ordering key itself, so concurrent inserts can never shift the
    frontier the way an offset could. Opaque on the wire (contract: cursor
    strings are opaque, so this format change is contract-free)."""
    payload = f"k:{first_occurred_at}!{run_id}"
    return "b64:" + base64.urlsafe_b64encode(payload.encode()).decode()


def decode_cursor(cursor: str) -> dict:
    """Dual-format decoder, opaque by contract; a cursor the server cannot
    decode is the caller's bug — raise ValueError and let app.py answer 400
    invalid-request.

    'k:<iso>!<run_id>' -> {"mode": "keyset", "first_occurred_at": ...,
                           "run_id": ...}          (current format)
    'o:<int>'          -> {"mode": "offset", "offset": <int>}
        DEPRECATED: the v0.0.3 offset form, accepted for in-flight clients
        and mapped onto the same keyed spine.
    """
    if not isinstance(cursor, str) or not cursor.startswith("b64:"):
        raise ValueError("not an Argus cursor")
    payload = base64.urlsafe_b64decode(cursor[4:].encode()).decode()
    head, sep, rest = payload.partition(":")
    if head == "k" and sep and "!" in rest:
        ts, bang, rid = rest.partition("!")
        if not ts:
            raise ValueError("malformed cursor payload")
        return {"mode": "keyset", "first_occurred_at": ts, "run_id": rid}
    if head == "o" and rest.isdigit():
        return {"mode": "offset", "offset": int(rest)}
    raise ValueError("malformed cursor payload")


def _steps_projection(store: Store, run_id: str,
                      events: list[dict],
                      raw_text_by_event: dict[str, str] | None = None,
                      ) -> tuple[dict | None, list[dict] | None]:
    """v0.0.6 §5.2/§5.3: the (steps, verification_hints) pair for one run,
    or (None, None) when the degradation holds (no record, methodology
    unresolved, or a methodology without a registered workflow descriptor).
    v0.0.7.1 T2: the raw sweep MOVED OUT to _raw_sweep_texts (the caller's
    single get_raw pass now also feeds the verifications channel — C7 — so
    this face consumes the texts instead of re-reading; passing raw_text_by_event
    as None keeps the historical self-sweeping behaviour for direct callers).

    Single raw sweep, one get_raw pass per event feeding BOTH channels:
    ``json.dumps(store.get_raw(eid).payload)`` is the verbatim raw twin —
    the same text the interpretation fingerprint scan uses (§Full-Text:
    canonical excerpts are lossy by contract and never consulted); orphan
    canonicals (no twin) are skipped exactly like _fingerprint_hits does.
    Marker extraction applies every registered fingerprint regex (the
    registry's LIVE aggregate, sorted-adapter order mirroring
    interpretation's discipline) via the pure steps.extract_markers;
    hints apply steps.VERIFICATION_PATTERNS to the same texts.

    Cost honesty (design §4-A): this repeats, per RunDetail request, the
    bounded per-run scan ingest already pays — local SQLite, hundreds of
    events per run, never the whole corpus (list/stats rows carry nothing
    derived).
    """
    rec = store.latest_interpretation(run_id)
    methodology = rec["methodology"] if rec else None
    if methodology is None:
        return None, None            # unrecognized: generic view, no rail
    workflow = _registry.workflows().get(methodology)
    if not workflow:
        return None, None            # no descriptor: keys stay ABSENT (§5.1)
    patterns = _registry.fingerprints()
    if raw_text_by_event is None:
        raw_text_by_event = _raw_sweep_texts(store, events)
    markers_by_event: dict[str, list[str]] = {}
    for ev in events:
        text = raw_text_by_event.get(ev["event_id"])
        if text is None:
            continue  # honest absence — an orphan canonical is no evidence
        hits: list[str] = []
        for adapter in sorted(patterns):
            hits.extend(steps.extract_markers(text, patterns[adapter]))
        markers_by_event[ev["event_id"]] = hits
    view = steps.derive_steps(events, markers_by_event, workflow)
    # v0.0.7.1 T3 (design C9, brief §1): step-level projection — render the
    # registered skill-step table into nested `steps` rows inside each
    # phase row. Methodologies WITHOUT a step table (fake runtime specs)
    # keep the byte-identical v0.0.6 phase shape — degradation is by
    # absence of the additive key, never an invented step.
    table = _registry.skill_steps().get(methodology)
    if table:
        view = steps.derive_step_layers(events, view, table,
                                        markers_by_event,
                                        raw_sweep=raw_text_by_event)
    return (view,
            steps.derive_verification(events, raw_text_by_event,
                                      steps.VERIFICATION_PATTERNS))


def _raw_sweep_texts(store: Store, events: list[dict]) -> dict[str, str]:
    """v0.0.7.1 T2 (design C7): the ONE raw-twin sweep a RunDetail request
    makes — event_id -> json.dumps(twin payload), the verbatim raw text.
    Feeds ALL FOUR channels (markers, hint patterns, exit_code dig,
    self-report prose) from a single get_raw pass per event; a second raw
    read per request is the review red-flag (plan step 2 — the
    read-call-count pin lives in tests/test_v0071_verification.py)."""
    texts: dict[str, str] = {}
    for ev in events:
        raw = store.get_raw(ev["event_id"])
        if raw is None:
            continue
        texts[ev["event_id"]] = json.dumps(raw["payload"],
                                           default=json_bytes_default)
    return texts


# ------------------------------------------------------- v0.0.7 T2 artifacts
#
# Design §3.3: the RunDetail `artifacts` roll-up is PURE derivation over
# the SAME event list _facts already fetched (canonical_by_run paging) —
# zero new SQL, zero second raw sweep; stage attribution REUSES the
# steps_view this same run_detail assembly already computed (None when
# the descriptor gate stays closed). The grammar import is read-only
# consumption of T1's single truth source (arm-identical by construction).

#: raw_ref prefix of the collector arm's per-event twin (mapper.py §1/323:
#: raw://live/<the event's OWN uuid>). The live arm therefore has NO
#: shared row handle between an artifact and its tool_call — the pairing
#: falls back to the batch-adjacent preceding grammar-hit call of the
#: same worker stream (T1 live fan-out returns [tool_call, *artifacts]
#: as ONE arrival batch).
_RAWREF_LIVE = _RAWREF_PREFIX + "live/"


def _pair_tool_calls(evs: list[dict]) -> dict[str, bool | None]:
    """tool_call event_id -> paired tool_result `ok` for ONE worker stream,
    following the _tool_rows name-FIFO discipline (:160-187 — the pairing
    key is the name, no call id on the canonical plane) but with the
    v0.0.7 three-state honest answer:
      True/False == a result event paired this call (verbatim payload ok);
      None       == NO result event observed for this call (未觀察到 —
                    never defaulted to False, never guessed True).
    Groups come from _worker_groups, so streams never bleed (a main
    result never answers a delegated worker's call)."""
    index: dict[str, bool | None] = {}
    for _wid, evs in _worker_groups(evs):
        open_by_name: dict[str, list[str]] = {}
        for ev in evs:
            if ev["kind"] == "tool_call":
                name = str(ev["payload"].get("name", ""))
                index[ev["event_id"]] = None            # pending: no evidence
                open_by_name.setdefault(name, []).append(ev["event_id"])
            elif ev["kind"] == "tool_result":
                name = str(ev["payload"].get("name", ""))
                queue = open_by_name.get(name)
                if queue:
                    eid = queue.pop(0)
                    index[eid] = bool(ev["payload"].get("ok", False))
    return index


def _artifact_stage(ts, worker_id, steps_view) -> str | None:
    """§3.3 stage attribution: phase IF AND ONLY IF the artifact ts falls
    inside that phase's span AND its worker is one of the phase's OWNING
    instances (steps instances carry worker_id). Everything else is null
    == 未觀察到 — no span (recognized run, timestampless instances), no
    steps_view (descriptor gate closed), outside-span ts or a non-owner
    worker never get an invented stage. Deterministic on overlap: rail
    order, first containment wins."""
    if steps_view is None or ts is None or worker_id is None:
        return None
    for phase in steps_view.get("phases", ()):
        span = phase.get("span")
        if not span or span.get("start") is None or span.get("end") is None:
            continue                      # no invented clocks (steps §5.2)
        owners = {inst.get("worker_id") for inst in phase.get("instances", ())}
        if worker_id not in owners:
            continue
        try:
            if _parse_ts(span["start"]) <= _parse_ts(ts) <= _parse_ts(span["end"]):
                return phase.get("phase")
        except (TypeError, ValueError):   # unparseable stamp: honest null
            continue
    return None


def _slots_take(pool: list[dict]) -> dict | None:
    """Consume one declaration slot from the grammar-hit call pool,
    seq-ascending, OPAQUE (truncated-excerpt) calls first: an artifact
    whose path matched no excerpt (lane 1) most plausibly rode a call
    whose full args were too long for the excerpt — pairing it with an
    opaque call carries the LEAST evidence contradiction. Parsed calls
    with unconsumed slots are the ordinal fallback (path counts drifted).
    Slot discipline (ledger F-T1-R1): ordinal within the pool, NEVER the
    seq-adjacent neighbour."""
    for c in pool:
        if c["opaque"] and not c["used"]:
            c["used"] = True
            return c
    for c in pool:
        if not c["opaque"] and c["remaining"]:
            c["remaining"].pop(0)
            return c
    return None


def _artifacts_view(events: list[dict], steps_view,
                    pair_index: dict[str, bool | None],
                    pairing_out: list | None = None) -> list[dict] | None:
    """RunDetail `artifacts` (design §3.3, plan T2 Interfaces).

    v0.0.7.1 T3 additive: `pairing_out` — when a list is passed, every
    occurrence's pairing is appended as {call, artifact, lane} for the
    relations derivation (SAME pairing, zero re-pairing; the public
    occurrence shape is byte-untouched — the call id rides ONLY the
    out-param, never the wire).

    Returns None when the run carries ZERO artifact events (iron law 2 —
    the key stays absent, an empty list never ships). Otherwise one
    entry per distinct path, first-occurrence (seq) order, occurrences
    seq-ascending:

      {path, kind, occurrences:[{event_id, seq, occurred_at, worker_id,
                                 ok, call_name, stage}]}

    Pairing artifact -> declaring tool_call (three lanes, evidence
    first, all of them ordinal — NEVER a seq-adjacency assumption,
    F-T1-R1 binding because T1 fans artifacts to the ROW TAIL):
      1. evidence:  the call's args_excerpt parses and DECLARES this
                    path (artifact_candidates over the excerpt — the
                    grammar, not a substring hunt);
      2. raw_ref:   same source row, grammar-hit calls (name in
                    ARTIFACT_TOOLS), seq-ordinal — the historical arm
                    where a truncated excerpt hid the path;
      3. live:      raw://live/ twin (per-event, no shared row handle) —
                    nearest preceding unconsumed grammar-hit call of the
                    same worker stream.
    A call outside ARTIFACT_TOOLS is never a pairing target (reads
    declare nothing — 不抽不猜). `ok` is the PAIRED call's answer from
    pair_index (_pair_tool_calls); unpaired or unanswered == null.
    `kind`: the event's artifact_kind verbatim when present; the generic
    ARTIFACT_KIND_FILE otherwise — both arms emit only that constant
    (ADR-0001), so absence carries no different fact (F-T1-R3
    absent-as-null discipline; no KeyError on summary anywhere here).
    """
    root = events[0]["trace"]["run_id"] if events else ""
    if not any(ev["kind"] == "artifact" for ev in events):
        return None                    # artifact-free run: cheap, key stays absent
    pool: dict[str, list[dict]] = {}
    for _wid, evs in _worker_groups(events):
        for ev in sorted(evs, key=lambda e: e["seq"]):
            if ev["kind"] != "tool_call":
                continue
            name = str(ev["payload"].get("name", ""))
            if name not in ARTIFACT_TOOLS:
                continue            # table miss: declares nothing, pairs nothing
            excerpt = ev["payload"].get("args_excerpt")
            remaining = [c["path"] for c in artifact_candidates(name, excerpt)] \
                if isinstance(excerpt, str) and excerpt else []
            opaque = bool(remaining) is False and not (
                isinstance(excerpt, str) and excerpt and _excerpt_parses(excerpt))
            wid = str(ev["trace"].get("worker_id") or root)
            pool.setdefault(wid, []).append({
                "eid": ev["event_id"], "name": name, "seq": ev["seq"],
                "raw_ref": ev["source"].get("raw_ref", ""),
                "remaining": remaining, "used": False, "opaque": opaque,
            })
    entries: dict[str, dict] = {}
    for ev in sorted(events, key=lambda e: e["seq"]):
        if ev["kind"] != "artifact":
            continue
        payload = ev["payload"]
        path = payload.get("path")
        if not isinstance(path, str) or not path:
            continue        # contract-invalid artifact: no evidence, no guess
        wid = str(ev["trace"].get("worker_id") or root)
        stream = pool.get(wid, ())
        mate = None
        lane = None
        for c in stream:                      # lane 1 — evidence
            if not c["opaque"] and path in c["remaining"]:
                c["remaining"].remove(path)
                mate = c
                lane = 1
                break
        if mate is None:                      # lane 2 — same source row
            mate = _slots_take([c for c in stream
                                if c["raw_ref"] == ev["source"].get("raw_ref")])
            lane = 2 if mate else None
        if mate is None and str(ev["source"].get("raw_ref", "")) \
                .startswith(_RAWREF_LIVE):    # lane 3 — live adjacency
            earlier = [c for c in stream if c["seq"] < ev["seq"]]
            mate = _slots_take(sorted(earlier, key=lambda c: c["seq"],
                                      reverse=True))
            lane = 3 if mate else None
        if pairing_out is not None:
            pairing_out.append({"call": mate["eid"] if mate else None,
                                "artifact": ev["event_id"], "lane": lane,
                                "path": path,
                                "occurred_at": ev["occurred_at"]})
        entry = entries.setdefault(path, {
            "path": path,
            "kind": payload.get("artifact_kind") or ARTIFACT_KIND_FILE,
            "occurrences": [],
        })
        entry["occurrences"].append({
            "event_id": ev["event_id"],
            "seq": ev["seq"],
            "occurred_at": ev["occurred_at"],
            "worker_id": wid,
            "ok": pair_index.get(mate["eid"]) if mate else None,
            "call_name": mate["name"] if mate else None,
            "stage": _artifact_stage(ev["occurred_at"], wid, steps_view),
        })
    return list(entries.values()) or None


def _excerpt_parses(excerpt: str) -> bool:
    """True when the excerpt is COMPLETE JSON (an object or the bytes
    envelope) — the opaque/evidence distinction. artifact_candidates
    returns [] for BOTH a truncated string and a parseable dict without
    table keys; without this probe a parsed-but-empty excerpt would be
    treated as a declaration slot and steal an ordinal pairing."""
    try:
        obj = json.loads(excerpt)
    except (ValueError, TypeError, RecursionError):
        return False
    return isinstance(obj, (dict, list, str, int, float, bool, type(None)))


# ------------------------------------------------- v0.0.7.1 T3 relations
#
# Design C3/R11 (grading law): NO Task/Project entities, NO new ids — the
# relation graph is PURE derivation over the keys the existing read faces
# already produce (zero new SQL, zero second sweep):
#
#   delegation   run/worker identity, trace.parent_worker_id or an event
#                metadata session pair == CONFIRMED; a delegate call
#                linked to a child stream ONLY by name-FIFO arrival order
#                == INFERRED, the basis string says so (反時間猜測 — brief
#                §1: 時間接近/檔案相同/文字相似不足以建立歸屬).
#   produced     artifact occurrence -> declaring call: the SAME v0.0.6
#                three-lane pairing (lane 1 declaration evidence and lane
#                2 same-raw_ref ordinal ride C3's confirmed carriers
#                path-occurrence/raw_ref; lane 3 live batch-adjacency is
#                時間接近 -> inferred).
#   verified-by  rides the T2 verification records' links.artifacts — the
#                link strength CARRIES THROUGH (positional chain evidence
#                is never promoted here).
#   candidate    same path in the command, or a temporal-proximity
#                window: INFERRED ONLY — a candidate never asserts more
#                than "worth a look" (措辭法: the basis states the
#                heuristic verbatim).


_RELATION_KIND_RANK = {"delegation": 0, "produced": 1, "verified-by": 2,
                       "candidate": 3}

_PRODUCED_LANE_BASIS = {
    1: ("confirmed", "artifact path declared in the pairing tool_call's "
                     "args_excerpt (grammar candidates — C3 carrier: "
                     "path-occurrence)"),
    2: ("confirmed", "same source row (raw_ref) ordinal pairing — the "
                     "truncated-excerpt lane (C3 carrier: raw_ref; "
                     "ledger F-T1-R1 ordinal discipline)"),
    3: ("inferred", "live-arm batch adjacency: nearest preceding "
                    "grammar-hit call of the same stream, no shared row "
                    "handle (temporal proximity — never confirmed)"),
}

#: Candidate proximity window (SECONDS) — a registered heuristic, stated
#: verbatim in every edge's basis; outside the window the pair produces
#: nothing. Chosen to bracket a tool call's own execution tail; it is
#: PRESENTATION-GRADE evidence only (candidate == inferred, always).
_CANDIDATE_PROXIMITY_S = 60


def _delegate_tool_names(events: list[dict]) -> set[str]:
    """Delegation-tool vocabulary via the RUNTIME BRIDGE (registry face),
    never a hardcoded name here: each source runtime's mapping table
    declares its own delegate tool name; unknown runtimes contribute
    nothing (safe degradation, brief §0 adapter requirement)."""
    names: set[str] = set()
    for rt in {ev["source"]["runtime"] for ev in events}:
        try:
            module = _registry.runtime_module(rt)
        except (KeyError, AttributeError):
            continue
        mapping = getattr(module, "_mapping", None)
        if isinstance(mapping, dict):
            name = mapping.get("delegate_tool_name")
            if isinstance(name, str) and name:
                names.add(name)
    return names


def _relations_view(events: list[dict], verifications: list[dict],
                    pairing: list[dict]) -> list[dict]:
    """RunDetail `relations` — graded edges over the keys the run already
    ships. Absent-when-empty (iron law 2). Deterministic order: kind rank,
    then the a-end's first-observed seq, then the b-end's, then derivation
    order; duplicates by (kind, a, b) keep the FIRST (stronger) arm."""
    if not events:
        return []
    root = str(events[0]["trace"]["run_id"])
    seq_of = {ev["event_id"]: ev["seq"] for ev in events}
    edges: list[tuple] = []          # (sort-key, edge-dict)

    def add(kind_rank, a_type, a_id, b_type, b_id, strength, basis,
            a_seq, b_seq):
        edges.append(((kind_rank, a_seq, b_seq, len(edges)),
                      {"kind": _KIND_NAMES[kind_rank], "a_type": a_type,
                       "a_id": a_id, "b_type": b_type, "b_id": b_id,
                       "strength": strength, "basis": basis}))

    groups = _worker_groups(events)
    gids = {wid for wid, _ in groups}
    first_seq = {wid: evs[0]["seq"] for wid, evs in groups}

    # ---- delegation: groups + spawn events + delegate-call FIFO ----
    for wid, evs in groups:
        if wid == root:
            continue
        parent = next((e["trace"].get("parent_worker_id") for e in evs
                       if e["trace"].get("parent_worker_id")), None)
        meta_pair = None
        for e in evs:
            m = e.get("metadata") or {}
            ps, cs = m.get("parent_session_id"), m.get("child_session_id")
            if ps or cs:
                meta_pair = (ps, cs)
                break
        if parent is not None:
            add(0, "run", root, "worker", wid, "confirmed",
                "parent/child session pair — trace.parent_worker_id on "
                "the worker's events (C3 confirmed carrier)",
                0, first_seq[wid])
            if parent in gids and parent != wid:
                add(0, "worker", parent, "worker", wid, "confirmed",
                    "parent/child session pair — trace.parent_worker_id "
                    "(worker identity on the fact stream)",
                    first_seq[parent], first_seq[wid])
        elif meta_pair is not None:
            add(0, "run", root, "worker", wid, "confirmed",
                "parent/child session pair — event metadata "
                "parent_session_id/child_session_id mirror (C3)",
                0, first_seq[wid])
        else:
            add(0, "run", root, "worker", wid, "confirmed",
                "worker identity — trace.run_id and trace.worker_id "
                "observed on the SAME events (attribution carrier per "
                "brief §1); no delegation event or parent link was "
                "observed (missing child session: membership is solid, the "
                "spawn activity is unobserved — never invented)",
                0, first_seq[wid])
        for e in evs:
            if e["kind"] != "worker_spawned":
                continue
            m = e.get("metadata") or {}
            if (e["trace"].get("parent_worker_id")
                    or m.get("parent_session_id")
                    or m.get("child_session_id")):
                add(0, "activity", e["event_id"], "worker", wid,
                    "confirmed",
                    "explicit delegation event (worker_spawned) carrying "
                    "a session/parent link (brief §1: an explicit "
                    "delegation event establishes the link)",
                    e["seq"], first_seq[wid])
            else:
                add(0, "activity", e["event_id"], "worker", wid,
                    "inferred",
                    "worker_spawned WITHOUT any id carrier — attributed "
                    "by stream arrival order (name-FIFO discipline; "
                    "anti-temporal-guessing)",
                    e["seq"], first_seq[wid])
    delegates = _delegate_tool_names(events)
    if delegates:
        for ev in events:
            if ev["kind"] != "tool_call":
                continue
            if str((ev.get("payload") or {}).get("name", "")) \
                    not in delegates:
                continue
            call_wid = str(ev["trace"].get("worker_id") or root)
            call_tid = (ev.get("metadata") or {}).get("tool_call_id")
            for wid, evs in groups:
                if wid == root or wid == call_wid:
                    continue
                child_wids = {str(e["trace"].get("parent_worker_id"))
                              for e in evs}
                if call_wid != root and call_wid not in child_wids:
                    continue
                if first_seq[wid] <= ev["seq"]:
                    continue          # child predates the call: no claim
                shared = call_tid is not None and any(
                    (e.get("metadata") or {}).get("tool_call_id") == call_tid
                    for e in evs)
                if shared:
                    add(0, "tool_call", ev["event_id"], "worker", wid,
                        "confirmed",
                        "live metadata tool_call_id shared by the "
                        "delegation call and the child stream (C6/C3 "
                        "id carrier)",
                        ev["seq"], first_seq[wid])
                else:
                    add(0, "tool_call", ev["event_id"], "worker", wid,
                        "inferred",
                        "name-FIFO: delegate call at seq "
                        f"{ev['seq']} precedes the child stream (first "
                        "event seq "
                        f"{first_seq[wid]}) — no shared id carrier "
                        "(inferred basis string, brief §4)",
                        ev["seq"], first_seq[wid])

    # ---- produced: the artifacts pairing, lanes graded ----
    for p in pairing:
        if p["call"] is None or p["lane"] is None:
            continue
        strength, basis = _PRODUCED_LANE_BASIS[p["lane"]]
        add(1, "tool_call", p["call"], "artifact", p["artifact"],
            strength, basis, seq_of.get(p["call"], 0),
            seq_of.get(p["artifact"], 0))

    # ---- verified-by: T2 links carry through ----
    linked: set[tuple] = set()
    for rec in verifications:
        for a in rec["links"]["artifacts"]:
            linked.add((rec["id"], a["event_id"]))
            add(2, "verification", rec["id"], "artifact", a["event_id"],
                a["strength"],
                "red->green chain change evidence observed BETWEEN the "
                "pair (T2 positional — strength carried through, never "
                "promoted)", seq_of.get(a["event_id"], 0),
                seq_of.get(a["event_id"], 0))

    # ---- candidate: similarity / proximity, inferred ONLY ----
    for rec in verifications:
        cmd = rec.get("command")
        if not cmd or rec["self_reported"]:
            continue
        stamps = [e["ts"] for e in rec["evidence"] if e.get("ts")]
        anchor = min(stamps) if stamps else None
        for p in pairing:
            if (rec["id"], p["artifact"]) in linked:
                continue
            path = p["path"]
            base = path.rsplit("/", 1)[-1]
            low = cmd.casefold()
            if path.casefold() in low or base.casefold() in low:
                add(3, "verification", rec["id"], "artifact",
                    p["artifact"], "inferred",
                    "command names the artifact path — same path / similar name "
                    "only, candidate relation (never a verified-by)",
                    seq_of.get(p["artifact"], 0),
                    seq_of.get(p["artifact"], 0))
            elif anchor and p["occurred_at"]:
                try:
                    near = abs((_parse_ts(anchor)
                                - _parse_ts(p["occurred_at"]))
                               .total_seconds()) <= _CANDIDATE_PROXIMITY_S
                except (TypeError, ValueError):
                    near = False
                if near:
                    add(3, "verification", rec["id"], "artifact",
                        p["artifact"], "inferred",
                        "verification observation within "
                        f"{_CANDIDATE_PROXIMITY_S}s of the artifact "
                        "occurrence — temporal proximity only, candidate relation "
                        "(anti-temporal-guessing: never confirmed)",
                        seq_of.get(p["artifact"], 0),
                        seq_of.get(p["artifact"], 0))

    edges.sort(key=lambda t: t[0])
    out, seen = [], set()
    for _k, edge in edges:
        key = (edge["kind"], edge["a_type"], edge["a_id"],
               edge["b_type"], edge["b_id"])
        if key in seen:
            continue              # first occurrence == stronger kind order
        seen.add(key)
        out.append(edge)
    return out


_KIND_NAMES = {0: "delegation", 1: "produced", 2: "verified-by",
               3: "candidate"}


# ---------------------------------------- v0.0.7.1 T3 links.step landing


def _verification_step_spans(steps_view: dict | None,
                             events: list[dict]) -> list[tuple]:
    """(step_id, start_ts, end_ts) per step carrying evidence events with
    clocks — the SPANS the verification landing reads. No invented
    clocks: steps with zero timed evidence simply never attract a link."""
    ts_by_id = {ev["event_id"]: ev.get("occurred_at") for ev in events}
    spans = []
    for phase in (steps_view or {}).get("phases", ()):
        for st in phase.get("steps", ()):
            stamps = [ts_by_id[e] for e in st["evidence"] if ts_by_id.get(e)]
            if stamps:
                try:
                    lo, hi = min(stamps, key=_parse_ts), max(stamps,
                                                            key=_parse_ts)
                except (TypeError, ValueError):
                    continue     # unparseable clocks: no invented span
                spans.append((st["step_id"], lo, hi))
    return spans


def _land_verification_steps(verifications: list[dict],
                             spans: list[tuple]) -> None:
    """T2 left links.step null; it LANDS here (pure, query-side).
    RULING (canonical semantics, T3 resume): among the step spans that
    contain ANY of the verification's evidence timestamps, the winner is
    the FIRST BY START ORDER (ties broken by sorted step_id) — not the
    holder of the earliest hit in evidence-arrival order. The span-side
    sort makes the verdict independent of caller enumeration/dict order:
    deterministic, overlap-safe, no clock invented. No span contains any
    evidence ts -> the field stays null (未觀察到, never a guessed
    attribution)."""
    for rec in verifications:
        parsed = []
        for ev in rec["evidence"]:
            try:
                if ev.get("ts"):
                    parsed.append(_parse_ts(ev["ts"]))
            except (TypeError, ValueError):
                continue
        if not parsed:
            continue
        for sid, s, e in sorted(spans, key=lambda t: (_parse_ts(t[1]), t[0])):
            if any(_parse_ts(s) <= stamp <= _parse_ts(e) for stamp in parsed):
                rec["links"]["step"] = sid
                break


# --------------------------------------------- v0.0.11 K4 wire-additive (E3)
#
# Profile-Spec §6-E3 / §9-K4 (Roy 12/12 pre-authorization §10-B「簽可即
# RE-PIN」): the TWO ADDITIVE, DARK read keys — `steps.graph` (the
# profile's DECLARED workflow graph, projected from the K2 WorkflowBlock
# v2 slots onto the observation face) + `profile_meta` (the minimal
# UI-projection set the K5 projector needs). ONE gate: the run's
# methodology resolves to a REGISTERED profile whose workflow block
# DECLARES the graph (nodes/edges non-empty). The built-ins are v1 (no
# graph slots) -> gate CLOSED -> BOTH keys ABSENT -> wire bytes UNCHANGED
# (the golden-digest dark proof, tests/test_v011_k4_wire_additive.py).
#
# profile_meta is a pure DISPLAY projection: NO stability / fingerprint /
# recognition / promotion data rides it (the identity plane is phased out
# — K1 cut; MetaBlock.stability stays in the leaf and the wire gates on
# NOTHING — Roy 12/12). The projection RE-STATES the registered rows
# verbatim (declaration fidelity — it never re-judges; every value domain
# stays whatever validate() reads from argus/profiles/domains.py — the
# single source; no second table is built here).


def _json_native(value):
    """§12 tuple law (the wire is JSON/list, never Python tuples):
    freeze()d profile rows are tuples of MappingProxyType — projected to
    plain lists/dicts at THIS single conversion site (recursively;
    unfrozen rows are handled defensively so the face is JSON-native
    whatever door handed the profile over)."""
    if isinstance(value, (tuple, list)):
        return [_json_native(v) for v in value]
    if isinstance(value, (dict, MappingProxyType)):
        return {k: _json_native(v) for k, v in value.items()}
    return value


def _declared_graph(prof) -> dict | None:
    """E3 `steps.graph`: project the DECLARED workflow graph onto the
    observation face — the nodes/edges rows verbatim, JSON-native.
    None == NOT DECLARED (no profile, no workflow block, or empty slots
    — the built-in v1 pair) -> the key stays ABSENT (dark law).
    Slot-level absence law: a slot that is not declared stays a key
    ABSENT from the graph (never rendered empty); edges imply nodes (L1
    at the register door), so a declared graph always carries `nodes` —
    the schema's required face."""
    wf = prof.workflow if prof is not None else None
    if wf is None or not (wf.nodes or wf.edges):
        return None
    graph: dict = {}
    if wf.nodes:
        graph["nodes"] = [_json_native(row) for row in wf.nodes]
    if wf.edges:
        graph["edges"] = [_json_native(row) for row in wf.edges]
    return graph


def _profile_meta(prof) -> dict:
    """E3 `profile_meta`: the MINIMAL UI-projection set (K5) — the
    profile id + the declared display prose ONLY (display_name: the v1
    slot; description: the v2 slot). Absent slots stay ABSENT (never
    rendered empty/none — the absence law). NO stability / fingerprint /
    recognition / promotion data ever rides this face (Roy 12/12: the
    identity plane is phased out — K1 cut; the wire gates on nothing)."""
    meta = prof.meta
    out = {"id": meta.id}
    if meta.display_name is not None:
        out["display_name"] = meta.display_name
    if meta.description is not None:
        out["description"] = meta.description
    return out


def _reserved_groups(prof) -> list | None:
    """K5 §4c `steps.reserved_groups`: the profile's DECLARED reserved
    descriptor group labels — the frontend literal groups (stepsModel.ts
    BOOTSTRAP/META) moved to the profile side; the wire adds the
    group-name list field. The backend steps.py reserved names stay the
    runtime mirror (zero-diff redline — the profile side only STATES
    them). None == NOT DECLARED (no profile / no meta / empty slot) ->
    the key stays ABSENT (dark law per key: the built-in v1 pair
    declares none -> wire bytes unchanged, golden 1f41b393… byte-equal)."""
    meta = prof.meta if prof is not None else None
    if meta is None or not meta.reserved_groups:
        return None
    return _json_native(meta.reserved_groups)


def run_detail(store: Store, run_id: str) -> dict:
    """GET /api/v1/runs/{run_id} — RunDetail == openapi shape (R-L); stages
    expose the public fields only (the internal _runtime tag is filtered).
    v0.0.6 additive: recognition always rides (string, §5.4); steps and
    verification_hints appear TOGETHER and only when the run's methodology
    resolves to a registered descriptor (_steps_projection gate) — absent
    keys, never null/empty degradation (§5.1, review focus 4).
    v0.0.7 additive (design §3.3): `artifacts` — the query-time artifact
    roll-up of the run's `artifact` events (stage attribution REUSES the
    steps_view computed right below; zero new SQL, zero second raw sweep).
    Appears ONLY when the run carries artifact events — absence == zero
    facts, an empty list never ships (iron law 2)."""
    f = _facts(store, run_id)
    detail = {
        "run_id": run_id,
        "title": f["title"],
        "started": f["started"],
        "methodology": f["methodology"],
        "recognition": f["recognition"],
        "stages": [{k: v for k, v in s.items() if not k.startswith("_")}
                   for s in f["stages"]],
    }
    if f["rec"] is not None:                     # optional field: absent ==
        detail["dev_activity"] = f["rec"]["dev_activity"]   # never asserted
    # v0.0.7.1 T2 (design C7): ONE raw sweep per request feeds every
    # read-time channel — markers/hints through _steps_projection (gates
    # unchanged), verifications through the pure derive (gates WIDENED:
    # all runs derive), the artifacts view needs no raw at all.
    texts = _raw_sweep_texts(store, f["events"])
    steps_view, hints = _steps_projection(store, run_id, f["events"], texts)
    # v0.0.11 K4 (Profile-Spec §6-E3 / §9-K4): the two ADDITIVE, DARK
    # wire keys. ONE gate — the run's methodology resolves to a
    # registered profile that DECLARES the v2 workflow graph (nodes/
    # edges). The built-in v1 profiles (and unrecognized runs) keep the
    # gate CLOSED: both keys ABSENT, wire bytes unchanged (the golden
    # 1f41b393… dark proof). steps.graph rides INSIDE the steps face
    # (the spec's own "steps." prefix: no descriptor -> no steps -> no
    # carrier — a steps face is NEVER invented for the graph);
    # profile_meta is the RunDetail-level display projection. The
    # lookup rides the registry accessor (the sanctioned crossing —
    # query.py routes every runtime question through it, the
    # workflows()/skill_steps() pattern); the live table is never read
    # raw here (§20 door law).
    prof = _registry.profiles().get(f["methodology"])
    graph = _declared_graph(prof)
    if graph is not None:
        detail["profile_meta"] = _profile_meta(prof)
        if steps_view is not None:
            steps_view["graph"] = graph
    # v0.0.11 K5 (Profile-Spec §4c): the reserved_groups wire field —
    # ADDITIVE+DARK, per-key gate: it rides ONLY when the run's profile
    # DECLARES meta.reserved_groups AND a steps face exists (the rail's
    # data home; no descriptor -> no steps -> no carrier, the K4 law).
    # The frontend literal groups read this declared list wire-first
    # with the steps.py runtime names as the documented mirror fallback
    # (the backend reserved names stay untouched — zero-diff redline).
    # The built-in v1 pair declares none -> ABSENT -> wire bytes
    # unchanged (the golden 1f41b393… dark proof).
    reserved = _reserved_groups(prof)
    if reserved is not None and steps_view is not None:
        steps_view["reserved_groups"] = reserved
    if steps_view is not None:
        detail["steps"] = steps_view
    if hints is not None:
        detail["verification_hints"] = hints     # DEPRECATED v0.0.7.1:
        #   coexists one version with `verifications` (CHANGELOG note)
    verifications = steps.derive_verifications(
        f["events"], texts,
        {ev["event_id"]: ev.get("metadata") or {} for ev in f["events"]})
    if verifications:
        # v0.0.7.1 T3: links.step LANDS (T2 left it null): the step-span
        # membership test is pure over the already-derived views.
        _land_verification_steps(
            verifications, _verification_step_spans(steps_view, f["events"]))
        detail["verifications"] = verifications  # absent == nothing observed
    pairing: list[dict] = []
    artifacts = _artifacts_view(f["events"], steps_view,
                                _pair_tool_calls(f["events"]), pairing)
    if artifacts:
        detail["artifacts"] = artifacts
    relations = _relations_view(f["events"], verifications, pairing)
    if relations:
        detail["relations"] = relations          # absent == zero edges
    # v0.0.8.1 T1 (design §2.3): additive `sdd_evidence` — query-time SDD
    # evidence derivation, riding the SAME texts/meta sweeps (no second raw
    # read). Produced ONLY when the run's methodology resolves to an
    # evidence-grammar registered methodology. v0.0.10 M2 (contracts
    # §20): the seam reads the PROFILE TABLE through the single
    # adaptation point steps.evidence_plane_open — for superpowers
    # (identity_scoped, registered on the built-in hermes carrier) this
    # is behavior-preserving; a profile-less methodology keeps today's
    # no-grammar default (never the legacy rows as a global fallback —
    # the M1 review risk item, closed). An empty derivation leaves the
    # key ABSENT — absent != empty array == no methodology carrier
    # observed (builder-check #6: pure read-time view, never stored,
    # never part of a revision).
    if steps.evidence_plane_open(f["methodology"]):
        sdd = steps.derive_sdd_evidence(
            f["events"], texts,
            {ev["event_id"]: ev.get("metadata") or {} for ev in f["events"]},
            methodology=f["methodology"])
        if sdd:
            detail["sdd_evidence"] = sdd
    else:
        sdd = None
    # v0.0.9 H1 (instruction §2, design §0 H1 row): the read-time TASK
    # projection — pure over the SAME f["events"] list (zero new SQL, zero
    # raw reads: the containment edges ride the canonical trace fields).
    # Gated by FACTS, not methodology: appears ONLY when the stream carries
    # at least one task fact (worker_spawned / stage_marker plan_task);
    # absent key == "No task data observed for this run." Tasks without
    # hierarchy facts ship containment_edges == [] (the §2.2 distinction:
    # tasks observed, relationship not recorded). Never stored, never part
    # of a revision (builder-check #6 family).
    tasks_view = _tasks.derive_tasks(f["events"])
    if tasks_view is not None:
        detail["tasks"] = tasks_view
    # v0.0.9 K1 (instruction §3, design §0 Rework row): the read-time
    # REWORK attempt-sequence projection — pure over the SAME events/
    # texts/meta the assembly already built (zero new SQL, zero second
    # raw sweep; lane 3 rides a second PURE pass of derive_verifications
    # with attempt_trace=True over the in-memory sweep — interpretation
    # unchanged, the raw plane is read once, builder-check #6 family).
    # The three deterministic signals are the ONLY lanes counted
    # (semantic-pipeline §17); the phase-regression lane keeps the
    # dashboard's order_notes law byte-compatible (rework_count == the
    # sum of by_signal.phase_regression across runs with a rail).
    # Appears ONLY when at least one instance was observed — absent
    # key == "No rework observed." (never null, never empty array).
    rework_view = _rework.derive_rework(
        f["events"], texts,
        {ev["event_id"]: ev.get("metadata") or {} for ev in f["events"]},
        steps_view=steps_view, sdd_records=sdd)
    if rework_view is not None:
        detail["rework"] = rework_view
    return detail


def run_events_page(store: Store, run_id: str, *, after_seq: int | None = None,
                    limit: int = 500) -> dict:
    """GET /api/v1/runs/{run_id}/events — the deterministic replay read:
    seq ascending, next_after_seq is the resume cursor (null at end)."""
    items = store.canonical_by_run(run_id, after_seq=after_seq, limit=limit)
    return {"items": items,
            "next_after_seq": items[-1]["seq"] if len(items) == limit else None}


def interpretation_view(store: Store, run_id: str) -> dict:
    """GET /api/v1/runs/{run_id}/interpretation — ruling R-M: latest record
    of the supersedes chain plus the full history, created_at ascending."""
    return {"current": store.latest_interpretation(run_id),
            "history": store.interpretation_history(run_id)}


# --------------------------------------------------------------------- stats
# v0.0.4 T3 — GET /api/v1/stats (contract amendment, OWNER approved 12/01;
# additive-only hunk). Design spec §3 pinned the shape; the aggregation is
# a PURE READ PROJECTION riding the locked Store faces only (run_ids,
# run_first_ts, _facts -> canonical_by_run/latest_interpretation, iter_raw)
# — no new tables, no storage.py edit, no unlocked store._con (the AST
# invariant test in test_backend_storage.py keeps its teeth here).

def _parse_ts(value: str) -> datetime:
    """ISO-8601 occurred_at -> aware datetime for ORDERED comparison.
    Lexicographic string order is NOT timestamp order across offsets.

    DURATION/TIME VALIDITY LAW (v0.0.8 V1, design §7.1 — the law's ONE
    documented home; every time consumer in this module reads through
    HERE):
      * a NAIVE stamp is UTC at read time (tzinfo absent == +00:00).
        This dissolves the F-T2-R12 observation: naive/aware mixes and
        mixed offsets never raise on ORDERED comparison — the returned
        datetimes are always aware, so every ordering (min/max, bucket
        membership, until-walk) uses the SAME normalization.
      * the law is READ-TIME ONLY: stored raw/canonical events are never
        rewritten (ADR-0001); the fix lives in the derivation path, so
        every face of one corpus agrees without touching the planes.
      * duration validity classification (valid ⇔ both endpoints parse
        AND delta_ms >= 0; delta < 0 == INVALID clock skew; missing /
        null / unparseable endpoint == UNMEASURED; zero == a VALID
        real measurement) is the single site _duration_state below —
        every duration consumer calls IT, none re-derives.
    Raises TypeError (non-str) / ValueError (unparseable str) — callers
    classify, never crash a face: an unparseable stamp is absent data.
    """
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)     # naive == UTC (law)
    return dt


#: The three outcomes of the validity law — one shared vocabulary.
DURATION_VALID, DURATION_INVALID, DURATION_UNMEASURED = (
    "valid", "invalid", "unmeasured")


def _duration_state(start, end) -> tuple[str, int | None]:
    """THE DURATION-VALIDITY CLASSIFICATION (v0.0.8 V1, design §7.1;
    owner review 12/05 §1 unblocks the negative-span guard registered
    by the R3b review as a v-next candidate — fixing it now is
    authorized by instruction, not drift).

    (state, ms) for the span start -> end, endpoints as stored:
      * VALID        — both endpoints present AND parse AND delta_ms >= 0
                       (zero is a REAL measurement, never dropped);
      * INVALID      — both endpoints EXIST but the measurement is broken:
                       delta_ms < 0 (clock skew) or an existing endpoint
                       that will not parse. Yields NO number: it never
                       enters any aggregate list (durations, worker/tool/
                       step durs, trends, bottleneck, p50/avg) — the
                       stats duration facet counts it separately as
                       invalid_n;
      * UNMEASURED   — an endpoint missing/null/absent: honest absence,
                       same exclusion, distinct accounting.
    Never an invented value: INVALID and UNMEASURED both return None ms,
    and no caller may null-fill or zero-fill them.
    """
    if not start or not end:
        return DURATION_UNMEASURED, None
    try:
        delta = _parse_ts(end) - _parse_ts(start)
    except (TypeError, ValueError):
        return DURATION_INVALID, None
    ms = int(round(delta.total_seconds() * 1000))
    if ms < 0:
        return DURATION_INVALID, None             # clock skew: never a number
    return DURATION_VALID, ms


def _methodology_bucket(rec: dict | None) -> str:
    """by_methodology key for one run, from the LATEST record of the
    supersedes chain ONLY (latest_interpretation — a superseded record
    never double-counts; mutation knife 4i). §3 key grammar:
      registered/fingerprint methodology -> that adapter id (e.g.
        'superpowers');
      judgment silent (methodology None) but the latest record carries
        declared evidence -> 'declared:<name>' (the declaration stays
        visible honestly, §Resolution: data is never dropped);
      anything else (no record, or None without declaration) ->
        'unrecognized'.
    Multiple declared values resolve by min() — deterministic, §R-C spirit."""
    if rec is not None and rec["methodology"] is not None:
        return str(rec["methodology"])
    if rec is not None:
        declared = sorted({str(ev["value"]) for ev in rec["evidence"]
                           if ev.get("type") == "declared"})
        if declared:
            return "declared:" + declared[0]
    return "unrecognized"


# ------------------------------------------------- v0.0.8 T2 deep-aggregates
#
# All SIX new faces are PURE read-time derivations over the SAME per-run
# facts the v0.0.7.1 stats loop already walks (R-B iron law: zero storage
# writes, zero new get_raw — the v0071 spy test pins the one-sweep shape).
# Cross-runtime comparison is deliberately NOT done (plan T2 Interfaces).

def _p50_nearest_rank(durations: list[int]) -> int | None:
    """The pinned p50 of v0.0.4 duration: NEAREST-RANK over the SORTED
    values, 1-based rank ceil(0.5*n) -> index (n-1)//2 — the lower middle
    on even n, never interpolated (Review Focus 4: one law, every face)."""
    if not durations:
        return None
    return sorted(durations)[(len(durations) - 1) // 2]


def _tool_perf_rows(events: list[dict]) -> list[dict]:
    """by_tool pairing: the SAME name-FIFO discipline as _tool_rows /
    _pair_tool_calls (the pairing key is the tool NAME — the canonical
    plane carries no call id — and streams never cross, so a worker's
    result never answers a main-stream call: NO seq-adjacency assumption).
    Third-state honesty: ok None == no result observed for that call
    (pending counts toward `calls`, never toward ok_n/fail_n — absent is
    not a failure). dur_ms rides both timestamps of a PAIRED call/result;
    an unparseable clock degrades to no measurement, never 0."""
    rows: list[dict] = []
    for _wid, evs in _worker_groups(events):
        by_name: dict[str, list[dict]] = {}
        for ev in evs:                          # evs are seq-ascending
            if ev["kind"] == "tool_call":
                name = str(ev["payload"].get("name", ""))
                row = {"name": name, "ok": None, "dur_ms": None,
                       "_answered": False, "_call_ts": ev["occurred_at"]}
                rows.append(row)
                by_name.setdefault(name, []).append(row)
            elif ev["kind"] == "tool_result":
                name = str(ev["payload"].get("name", ""))
                open_rows = [r for r in by_name.get(name, [])
                             if not r["_answered"]]
                if open_rows:
                    row = open_rows[0]
                    row["_answered"] = True
                    row["ok"] = bool(ev["payload"].get("ok", False))
                    # v0.0.8 V1 (design §7.1): the SHARED classification —
                    # an unparseable clock OR a negative span (result
                    # stamped BEFORE the call — clock skew) leaves dur_ms
                    # None: no measurement, never a negative number and
                    # never 0. The call still counts in `calls`/ok_n.
                    state, ms = _duration_state(row["_call_ts"],
                                                ev["occurred_at"])
                    if state == DURATION_VALID:
                        row["dur_ms"] = ms
    for r in rows:
        r.pop("_answered", None)
        r.pop("_call_ts", None)
    return rows


def _usage_fact(events: list[dict]) -> tuple[str, dict] | None:
    """THE TWIN SELECTION LAW (v0.0.8 T1 landed interface + F-T1-R2 carry,
    binding for stats): a run can carry TWO run_status facts — the live
    arm pushes NO usage, the import/reconcile arm backfills it, and first-
    arrival-wins can land either one first (probe C: seq 2 with usage +
    seq 500 without; probe A: import-first keeps a stale present value).

    Resolution (documented, pinned by tests/test_v008_stats.py):
      * run STATUS stays the standing terminal-event law — the LAST-BY-SEQ
        run_status of the main group (_group_status; deliberately NOT
        re-decided here).
      * run USAGE is read from the LAST-BY-SEQ run_status fact whose
        payload carries a NON-EMPTY usage object. The usage-carrying
        fact beats a usage-less twin; a later usage-less backfill never
        erases an earlier usage-bearing fact, and no run ever contributes
        usage twice (n_runs_with_usage counts RUNS, not facts).
      * absent != stale: an import-first stale present value counts as
        PRESENT (the honesty duty is the v0.0.8 CHANGELOG declaration —
        T6 carries it; stats never re-litigates it).
    Returns (occurred_at, usage) for that fact, or None == no usage
    anywhere in the run (tokens stay missing, never 0)."""
    best: tuple[str, dict] | None = None
    for ev in sorted(events, key=lambda e: e["seq"]):
        if ev["kind"] != "run_status":
            continue
        usage = ev["payload"].get("usage")
        if isinstance(usage, dict) and usage:
            best = (ev["occurred_at"], usage)
    return best


def _floor_ts(dt: datetime, granularity: str) -> datetime:
    """Bucket origin in UTC (lexicographic order is never assumed — the
    aware datums floor explicitly)."""
    dt = dt.astimezone(timezone.utc)
    if granularity == "hour":
        return dt.replace(minute=0, second=0, microsecond=0)
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


def _count_in(sorted_dts: list[datetime], lo: datetime,
              hi: datetime) -> int:
    """Half-open membership count [lo, hi) over a SORTED datetime list."""
    return (bisect.bisect_left(sorted_dts, hi)
            - bisect.bisect_left(sorted_dts, lo))


def _sum_in(entries: list[tuple[datetime, int]], lo: datetime,
            hi: datetime) -> int | None:
    """Same membership law for value-carrying entries; NO entry == no
    observation -> None (a token bucket with events but no usage fact is
    ABSENT, not zero — the trends bucket law)."""
    total, found = 0, False
    for ts, value in entries:
        if lo <= ts < hi:
            total += value
            found = True
    return total if found else None


def stats_view(store: Store) -> dict:
    """The whole-corpus snapshot behind GET /api/v1/stats. Cost note: one
    pass of per-run facts — identical read shape to walking /runs at
    limit=+inf — plus the raw dataset probe (same scan /instance makes).
    v0.0.7.1 T5 amendment (plan §5 additive): the verification/rework/
    step-duration metrics run the SAME per-run derivation as a RunDetail
    request (one raw-twin sweep per run, reused across the verification
    and steps channels — no second sweep), so the read shape now equals
    walking RunDetail at limit=+inf. Cost honesty (design §4-A): stated
    here and in the openapi description; /stats is the heavy aggregate
    face, refetch on the list-invalidate cadence, never on a poll loop.

    Metric DEFINITIONS (brief §5: numerator, denominator, exclusions,
    missingness — the 'missing' map ships the n/missing_n pairs):
      * verification counts — per VERIFICATION RECORD (derive_verifications,
        C7: every run incl. unrecognized derives); self_reported rows are
        records whose status is not_observed by backend law — they are
        NEVER counted toward passed (措辭法: 宣稱 != 證據).
      * runs_with_verification — runs with >= 1 record; denominator
        totals.runs; the complement is a GAP, not a pass.
      * rework_count — sum of steps-projection order_notes (phase-rank
        decreases; retry/rework stays a COUNT, cause never named); only
        runs whose methodology resolves to a registered descriptor
        contribute (denominator = runs_with_steps).
      * tool_calls_total — canonical tool_call EVENTS across the corpus
        (a call without a result still counts — 呼叫過 is the fact).
      * avg_step_duration_ms — mean over descriptor STEP ROWS of
        (max - min) evidence-event clock, rows with >= 1 parseable stamp;
        null when nothing measurable. NOT a step-completion claim.
      * token / cost — the event contract carries NO token or cost field
        (verified: the normalizer maps none); value null, n 0, missing_n
        = every run, reason TOKEN_COST_ABSENT_REASON — absent != 0.
    v0.0.8 T2 ADDITIVE deepening (plan Task 2; pure read-time, R-B):
      * by_tool — tool_call/tool_result pairs over the SAME name-FIFO
        discipline as _tool_rows (no seq-adjacency); calls counts every
        call, ok_n/fail_n only what a result ANSWERED (pending == the
        third state, never a silent fail); p50_ms = the pinned nearest-
        rank over paired call->result latencies, null when unmeasured.
      * worker_perf — worker groups only (main excluded), folded by the
        standing STATUS_MAP (interrupted/timed_out -> failed — an
        interrupted worker NEVER folds into done); runs_n counts worker
        STREAMS, p50/avg over streams with both clocks.
      * failure_facets — COUNTS and DISTRIBUTIONS only (exit_code_hist
        per result event, failed_verifications, by_stage_kind over
        stage_marker facts); ruling 4A: zero cause vocabulary.
      * bottleneck — slowest_stage_p50 / slowest_tool = the p50-ordered
        maxima of the populations the avg/by_tool already expose;
        rework_hotspots counts order_notes by (from_phase, to_phase) —
        a COUNT, never a causal claim.
      * trends — buckets over the `window` span: <= 7 days = hour,
        > 7 days = day. Runs bucket by START (cohort: sum(runs_n) +
        unbucketed_runs == totals.runs, sum(failed_n) +
        unbucketed_failed_n == by_status.failed — the V4a VT-N-2 fix
        gives the FAILED half its own symmetric ledger: a failed run
        excluded from the cohorts is LEDGED, so the identity never
        over-claims; both ledgers are optional, present iff > 0);
        tool calls and usage facts by their own
        event time. Every bucket in range SHIPS. v0.0.8 V-T (§7.5a
        owner ruling): the COUNT columns carry TRUE numbers for every
        bucket — an event-less bucket is an observed zero of this
        corpus-window (0 == genuinely nothing started, the cohort is
        the whole store); the TOKEN columns keep absent != 0 (no
        usage fact == null — bridged visually, never zero-filled,
        client side). unbucketed_runs is optional (present iff > 0):
        store-door runs whose START cannot be placed (see the cohort
        ledger above).
      * tokens — the T1 usage rollup via the TWIN SELECTION LAW
        (_usage_fact): one run contributes the LAST-BY-SEQ usage-
        CARRYING run_status fact; usage-less twins neither erase it nor
        double-count it. Absent keys == null contributions, never 0.
    NOT event-driven: staleness rule for clients is in the openapi
    description (refetch on the list-invalidate cadence)."""
    by_status = {"done": 0, "running": 0, "failed": 0, "unknown": 0}
    by_methodology: dict[str, int] = {}
    durations_ms: list[int] = []
    # v0.0.8 V1 (design §7.1): runs whose duration endpoints EXIST but are
    # INVALID (negative span / unparseable stamp) — a distinct honest
    # accounting line in the duration facet (invalid_n); they are ALSO
    # inside missing_n (missing_n stays runs - count, meaning unchanged).
    duration_invalid_n = 0
    until: str | None = None
    # v0.0.7.1 T5 accumulators (all additive metrics; 缺資料 != 0 — every
    # scalar ships beside its n/missing_n in the `missing` map).
    VER_STATUSES = ("passed", "failed", "partial", "not_observed",
                    "not_applicable")
    ver_counts = {s: 0 for s in VER_STATUSES}
    ver_records = 0
    ver_self_reported = 0
    runs_with_verification = 0
    runs_with_steps = 0
    rework_count = 0
    tool_calls_total = 0
    step_durations_ms: list[int] = []
    step_rows_measurable = 0        # descriptor rows seen (denominator)
    # ---- v0.0.8 T2 accumulators (deep-aggregation faces; every derived
    # sequence explicitly sorted at assembly — Review Focus: determinism
    # under PYTHONHASHSEED 0/1).
    tool_agg: dict[str, dict] = {}          # name -> {calls,ok_n,fail_n,durs}
    worker_agg: dict[str, dict] = {}        # status_fold -> {runs_n,durs}
    exit_hist: dict[int, int] = {}          # exit_code -> result-EVENT count
    stage_kind_counts: dict[str, int] = {}  # stage_marker stage_kind -> n
    step_dur_by_id: dict[str, list[int]] = {}
    # v0.0.8 V-T (carry I-3, V1 review): runs whose START cannot be
    # bucketed (missing or unparseable stamp — reachable through the
    # store door AND, per the V1 review §3 probe, the /ingest door:
    # events.py from_dict validates key PRESENCE only). They stay OUT of
    # the cohort lists (never an invented bucket position) but are
    # LEDGED in trends.unbucketed_runs so the §7.5a identity reads
    # sum(runs_n) + unbucketed_runs == totals.runs — the cohort law
    # stays verifiable instead of silently false.
    unbucketed_runs = 0
    # v0.0.8 V4a (VT-N-2, V-T review): the SAME ledger for the FAILED
    # half. A failed run whose START is unplaceable is still counted in
    # totals.by_status.failed, so WITHOUT this sub-ledger the declared
    # sum(failed_n) == by_status.failed OVER-CLAIMS (the bucket sums
    # silently miss that run). unbucketed_failed_n counts exactly the
    # failed runs excluded from the cohorts — a COUNT of exclusions,
    # never an invented bucket; a subset of unbucketed_runs, emitted
    # iff > 0.
    unbucketed_failed_n = 0
    rework_notes: dict[tuple[str, str], int] = {}
    event_times: list[datetime] = []        # every canonical occurred_at
    start_times: list[datetime] = []        # run START cohort
    failed_start_times: list[datetime] = [] # runs whose fold == failed
    tool_call_times: list[datetime] = []
    token_in_entries: list[tuple[datetime, int]] = []
    token_out_entries: list[tuple[datetime, int]] = []
    usage_sums: dict[str, int | float] = {}  # field -> corpus SUM (None-free)
    n_runs_with_usage = 0
    first_ts = store.run_first_ts()                 # locked SQL (MIN face)
    for run_id in store.run_ids():                  # locked, deterministic
        f = _facts(store, run_id)                   # locked reads only
        by_status[f["status"]] = by_status.get(f["status"], 0) + 1
        key = _methodology_bucket(f["rec"])
        by_methodology[key] = by_methodology.get(key, 0) + 1
        # duration: ONLY runs with a start AND a TERMINAL main-group end
        # count (§3: 'count' exposes the denominator under totals.runs).
        # v0.0.8 R3b: the derivation MOVED to _run_duration_ms — the
        # ONE LAW the /runs list items now share (byte-identical
        # semantics: started == the list rows' started; ended == main
        # stage's terminal run_status ts; unmeasured -> excluded, never
        # estimated).
        dur = _run_duration_ms(f)
        if dur is not None:
            durations_ms.append(dur)
        elif _run_duration_validity(f)[0] == DURATION_INVALID:
            duration_invalid_n += 1           # present-but-broken (V1 law)
        # ---- v0.0.8 T2: trends cohorts (runs are bucketed by START — a
        # run occupies exactly ONE runs_n/failed_n bucket; tool calls and
        # usage facts bucket by their OWN event time).
        if f["started"]:
            try:
                start_dt = _parse_ts(f["started"])
            except (TypeError, ValueError):
                # v0.0.8 V1: an unparseable START cannot be bucketed — the
                # run stays out of the cohort lists (honest degradation,
                # never a 500; from_dict checks key PRESENCE only, so
                # both the store door and /ingest can carry such stamps.
                # v0.0.8 V-T (I-3): it is LEDGED, not silently dropped.
                start_dt = None
            if start_dt is not None:
                start_times.append(start_dt)
                if f["status"] == "failed":
                    failed_start_times.append(start_dt)
            else:
                unbucketed_runs += 1
                # V4a (VT-N-2): the FAILED half of the exclusion is
                # LEDGED too — without it sum(failed_n) under-reports
                # by_status.failed while the contract claims equality.
                if f["status"] == "failed":
                    unbucketed_failed_n += 1
        else:
            # no start stamp at all (a run with zero events — store-door
            # only): unplaceable by the cohort law, ledged for the identity.
            unbucketed_runs += 1
            if f["status"] == "failed":           # V4a (VT-N-2), same law
                unbucketed_failed_n += 1
        # worker_perf: EVERY worker group of the run (main excluded —
        # the run's own fold is totals.by_status territory); the status
        # is already the folded last-by-seq worker_status of _facts
        # (interrupted/timed_out -> failed — never folds into done).
        for stage in f["stages"]:
            if stage["name"] == "main":
                continue
            acc = worker_agg.setdefault(stage["status"],
                                       {"runs_n": 0, "durs": []})
            acc["runs_n"] += 1
            # v0.0.8 V1 (design §7.1): the SHARED classification — a
            # clock-skewed (negative) or unparseable worker stream span
            # never enters durs; the stream still counts in runs_n.
            w_state, w_ms = _duration_state(stage["started"], stage["ended"])
            if w_state == DURATION_VALID:
                acc["durs"].append(w_ms)
        # by_tool: name-FIFO pairing over the run's groups (see
        # _tool_perf_rows — no seq-adjacency assumption anywhere).
        for row in _tool_perf_rows(f["events"]):
            acc = tool_agg.setdefault(row["name"], {"calls": 0, "ok_n": 0,
                                                    "fail_n": 0, "durs": []})
            acc["calls"] += 1
            if row["ok"] is True:
                acc["ok_n"] += 1
            elif row["ok"] is False:
                acc["fail_n"] += 1
            if row["dur_ms"] is not None:
                acc["durs"].append(row["dur_ms"])
        # tokens + trends usage entries over the SELECTED fact (twin law —
        # exactly one contribution per run, ever).
        usage = _usage_fact(f["events"])
        if usage is not None:
            n_runs_with_usage += 1
            usage_ts, usage_map = usage
            # v0.0.8 V1: a broken usage-fact stamp never 500s the face —
            # the SUMS (not time-keyed) still land; the trends bucket
            # entries (time-keyed) are the part that degrades honestly.
            try:
                usage_dt = _parse_ts(usage_ts)
            except (TypeError, ValueError):
                usage_dt = None
            for field, key in (("input_tokens", "input"),
                               ("output_tokens", "output"),
                               ("cache_read_tokens", "cache_read"),
                               ("cache_write_tokens", "cache_write"),
                               ("reasoning_tokens", "reasoning")):
                val = usage_map.get(field)
                if isinstance(val, int) and not isinstance(val, bool):
                    usage_sums[key] = usage_sums.get(key, 0) + val
                    if usage_dt is not None:
                        if key == "input":
                            token_in_entries.append((usage_dt, val))
                        elif key == "output":
                            token_out_entries.append((usage_dt, val))
            for field, key in (("estimated_cost_usd", "cost_estimated"),
                               ("actual_cost_usd", "cost_actual")):
                val = usage_map.get(field)
                if isinstance(val, (int, float)) \
                        and not isinstance(val, bool):
                    usage_sums[key] = usage_sums.get(key, 0) + val
        for ev in f["events"]:
            ts = ev["occurred_at"]
            # v0.0.8 V1: an unparseable stamp is ABSENT clock — the event
            # still contributes its COUNT faces (tool_calls_total,
            # stage_kind facts); only its time-keyed faces (event_times,
            # until, trends tool-call buckets) degrade honestly. No 500.
            try:
                parsed = _parse_ts(ts)
            except (TypeError, ValueError):
                parsed = None
            if parsed is not None:
                event_times.append(parsed)
                if until is None or parsed > _parse_ts(until):
                    until = ts
            if ev["kind"] == "tool_call":
                tool_calls_total += 1
                if parsed is not None:
                    tool_call_times.append(parsed)
            elif ev["kind"] == "stage_marker":
                # failure facets, by_stage_kind: a COUNT distribution over
                # the stage_kind facts that EXIST (no run-outcome claim,
                # no cause vocabulary — ruling 4A).
                kind = ev["payload"].get("stage_kind")
                if isinstance(kind, str) and kind:
                    stage_kind_counts[kind] = stage_kind_counts.get(kind,
                                                                    0) + 1
        # ---- v0.0.7.1 T5: the RunDetail-identical derivation, ONE sweep
        texts = _raw_sweep_texts(store, f["events"])
        verifications = steps.derive_verifications(
            f["events"], texts,
            {ev["event_id"]: ev.get("metadata") or {} for ev in f["events"]})
        if verifications:
            runs_with_verification += 1
        for r in verifications:
            ver_records += 1
            if r["status"] in ver_counts:
                ver_counts[r["status"]] += 1
            if r.get("self_reported"):
                ver_self_reported += 1
        # failure facets, exit_code_hist: ONE count per RESULT EVENT that
        # surfaced an exit code (dedup by event_id — the same result can
        # ride several verification records; the OBSERVATION is the fact,
        # not its re-quotes). Counts only — zero cause vocabulary (4A).
        ec_by_event: dict[str, int] = {}
        for r in verifications:
            for observation in r["evidence"]:
                code = observation.get("exit_code")
                if isinstance(code, int) and not isinstance(code, bool):
                    ec_by_event.setdefault(observation["event_id"], code)
        for code in ec_by_event.values():
            exit_hist[code] = exit_hist.get(code, 0) + 1
        steps_view, _hints = _steps_projection(store, run_id, f["events"],
                                               texts)
        if steps_view is not None:
            runs_with_steps += 1
            rework_count += len(steps_view["order_notes"])
            # bottleneck, rework_hotspots: the SAME order_notes counted
            # by (from_phase, to_phase) pair — a rework HOTSPOT is a
            # COUNT of rank-decrease transitions; no cause is ever named
            # (rail semantics law, ruling 4A).
            for note in steps_view["order_notes"]:
                spot = (str(note["from_phase"]), str(note["to_phase"]))
                rework_notes[spot] = rework_notes.get(spot, 0) + 1
            ts_by_id = {e["event_id"]: e["occurred_at"] for e in f["events"]}
            for phase in steps_view["phases"]:
                for st in phase.get("steps", ()):
                    if st.get("observable") is False:
                        continue    # descriptor-internal: NOT-APPLICABLE
                        # (原理上無事件時鐘可讀) — excluded from BOTH n and
                        # missing_n, never a fake gap (unknown≠0 law).
                    step_rows_measurable += 1
                    stamps = [ts_by_id[x] for x in st["evidence"]
                              if x in ts_by_id]
                    try:
                        lo = min(stamps, key=_parse_ts)
                        hi = max(stamps, key=_parse_ts)
                    except (TypeError, ValueError):
                        continue   # an unparseable clock: a GAP, never 0
                    # v0.0.8 V-T (carry N-2, V1 review): the delta ROUTES
                    # THROUGH THE HELPER — this was the one numeric
                    # end-minus-start site outside _duration_state. The
                    # min/max makes delta < 0 unreachable BY CONSTRUCTION
                    # (behaviour is bit-identical), but the law's grep
                    # surface is now the single symbol everywhere.
                    s_state, ms = _duration_state(lo, hi)
                    if s_state != DURATION_VALID:
                        continue   # defensive only — unreachable via min/max
                    step_durations_ms.append(ms)
                    # bottleneck, slowest_stage_p50: per descriptor step
                    # id over the SAME measurable rows the avg reads (the
                    # two views of one population — the nullity invariant
                    # pinned in tests/test_v008_stats.py).
                    sid = st.get("step_id")
                    if isinstance(sid, str):
                        step_dur_by_id.setdefault(sid, []).append(ms)
    since = min(first_ts.values()) if first_ts else None
    # p50 DEFINITION (pinned, Review Focus 4): NEAREST-RANK — sorted
    # durations, 1-based rank ceil(0.5 * n) -> index (n - 1) // 2. For even
    # n this is the LOWER middle (n=4 -> 2nd), never the upper-middle or an
    # interpolated mean of the two middles. avg = arithmetic mean (float).
    durations_ms.sort()
    n = len(durations_ms)
    runs = len(store.run_ids())
    sn = len(step_durations_ms)
    avg_step = (sum(step_durations_ms) / sn) if sn else None
    # ---- v0.0.8 T2 face assembly (every derived sequence EXPLICITLY
    # sorted — Review Focus: two PYTHONHASHSEED runs produce byte-equal
    # JSON; no set-iteration order is ever exposed).
    by_tool = [{"name": name, "calls": acc["calls"], "ok_n": acc["ok_n"],
                "fail_n": acc["fail_n"],
                "p50_ms": _p50_nearest_rank(acc["durs"])}
               for name, acc in sorted(tool_agg.items())]
    worker_perf = [{"status_fold": fold, "runs_n": acc["runs_n"],
                    "p50_ms": _p50_nearest_rank(acc["durs"]),
                    "avg_ms": (sum(acc["durs"]) / len(acc["durs"]))
                    if acc["durs"] else None}
                   for fold, acc in sorted(worker_agg.items())]
    failure_facets = {
        "exit_code_hist": {str(code): exit_hist[code]
                           for code in sorted(exit_hist)},
        "failed_verifications": ver_counts["failed"],
        "by_stage_kind": {kind: stage_kind_counts[kind]
                          for kind in sorted(stage_kind_counts)},
    }
    stage_p50 = {sid: _p50_nearest_rank(vals)
                 for sid, vals in step_dur_by_id.items()}
    stage_candidates = [(-val, sid) for sid, val in stage_p50.items()
                        if val is not None]
    slowest_stage = ({"step_id": min(stage_candidates)[1],
                      "p50_ms": -min(stage_candidates)[0]}
                     if stage_candidates else None)
    tool_candidates = [(-row["p50_ms"], row["name"]) for row in by_tool
                       if row["p50_ms"] is not None]
    slowest_tool = ({"name": min(tool_candidates)[1],
                     "p50_ms": -min(tool_candidates)[0]}
                    if tool_candidates else None)
    rework_hotspots = [{"from_phase": spot[0], "to_phase": spot[1],
                        "rework_n": count}
                       for spot, count in sorted(
                           rework_notes.items(),
                           key=lambda kv: (-kv[1], kv[0][0], kv[0][1]))]
    bottleneck = {"slowest_stage_p50": slowest_stage,
                  "slowest_tool": slowest_tool,
                  "rework_hotspots": rework_hotspots}
    # trends: read-time bucketing of the window the `window` face
    # already states (<= 7 days = hour, > 7 days = day; plan Task 2 —
    # the span law, never the wall-clock now).
    trends = {"granularity": "hour", "buckets": []}
    # F-T2-R1 (v0.0.8 T2 fix round): the trends RANGE seeds from the
    # PARSED extremes of the event clock — min/max over event_times —
    # NEVER from _parse_ts(since): the `window` face's `since` is the
    # lexicographic MIN of the raw SQL strings, and with contract-legal
    # MIXED UTC offsets a chronologically EARLIER run (20:00+08:00 ==
    # 12:00Z) sorts LATER as a string than "13:00:00+00:00" — the cohort
    # would silently drop it and falsify the declared law
    # sum(runs_n) == totals.runs / sum(failed_n) == by_status.failed
    # (pinned by test_trends_mixed_offset_cohort_equality). Every cohort
    # value (run START, usage facts, tool calls) IS a canonical event
    # time, so min(event_times) contains them ALL by construction and
    # the 7-day granularity span rides the same corrected range. The
    # `window` DISPLAY face below keeps its string-MIN `since` —
    # untouched legacy shape. Empty event clock -> existing degrade path
    # (hour, no buckets), unchanged.
    if event_times:
        since_dt, until_dt = min(event_times), max(event_times)
        granularity = ("hour" if (until_dt - since_dt)
                       <= timedelta(days=7) else "day")
        step = (timedelta(hours=1) if granularity == "hour"
                else timedelta(days=1))
        for series in (event_times, start_times, failed_start_times,
                       tool_call_times, token_in_entries,
                       token_out_entries):
            series.sort(key=lambda x: x[0] if isinstance(x, tuple) else x)
        buckets: list[dict] = []
        cursor = _floor_ts(since_dt, granularity)
        last = _floor_ts(until_dt, granularity)
        while cursor <= last:
            nxt = cursor + step
            bucket = {"ts": cursor.isoformat()}
            # v0.0.8 V-T (design §7.5a, OWNER RULING — "不連起來怎麼叫
            # Trend"): the carrier-less gate RETIRES for the COUNT
            # columns. The window is the WHOLE-corpus cohort and the
            # identity sum(runs_n) == totals.runs already holds, so an
            # event-less bucket is a TRUE ZERO — this corpus genuinely
            # started nothing in this window, not an invented number.
            # (Datasource-scope honesty rides the header's datasource
            # identity, not the buckets.) The TOKEN columns keep the
            # T1 law verbatim: NO usage fact == null (真未觀察) — the
            # 缺≠0 doctrine is carried by the frontend's dashed bridge
            # (visual continuity, NOT data continuity).
            bucket.update({
                "runs_n": _count_in(start_times, cursor, nxt),
                "failed_n": _count_in(failed_start_times, cursor, nxt),
                "tool_calls": _count_in(tool_call_times, cursor, nxt),
                "tokens_in": _sum_in(token_in_entries, cursor, nxt),
                "tokens_out": _sum_in(token_out_entries, cursor, nxt),
            })
            buckets.append(bucket)
            cursor = nxt
        trends = {"granularity": granularity, "buckets": buckets}
    if unbucketed_runs:
        # I-3 ledger (ABSENT == NOT ASSERTED, the R3b/V1 wire
        # discipline): present only when >0 so the identity
        # sum(runs_n) + unbucketed_runs == totals.runs closes on
        # store-door corpora; every normal corpus ships no key at all.
        trends["unbucketed_runs"] = unbucketed_runs
    if unbucketed_failed_n:
        # V4a VT-N-2 ledger — the symmetric FAILED half (same absent ==
        # not-asserted discipline): the identity
        # sum(failed_n) + unbucketed_failed_n == totals.by_status.failed
        # closes on corpora carrying a failed run with an unplaceable
        # START; a healthy corpus ships no key at all.
        trends["unbucketed_failed_n"] = unbucketed_failed_n
    # tokens: the T1 usage facts via the twin selection law (_usage_fact
    # — one contribution per run, double-counted twins impossible).
    token_totals = [usage_sums[k] for k in ("input", "output", "cache_read",
                                            "cache_write", "reasoning")
                    if k in usage_sums]
    token_grand_total = sum(token_totals) if token_totals else None
    cost_value = (usage_sums.get("cost_actual")
                  if usage_sums.get("cost_actual") is not None
                  else usage_sums.get("cost_estimated"))
    tokens = {"input": usage_sums.get("input"),
              "output": usage_sums.get("output"),
              "cache_read": usage_sums.get("cache_read"),
              "reasoning": usage_sums.get("reasoning"),
              "cost_estimated": usage_sums.get("cost_estimated"),
              "cost_actual": usage_sums.get("cost_actual"),
              "n_runs_with_usage": n_runs_with_usage,
              "missing_n": runs - n_runs_with_usage}
    # v0.0.8 V1 (design §7.1): the duration facet — avg/p50/count keep
    # their EXACT meaning (count == VALID measurements only). invalid_n
    # is the single additive OPTIONAL key: present iff > 0 runs carried
    # EXISTING-but-BROKEN endpoints (negative span / unparseable stamp —
    # clock skew territory). INVALID ⊆ missing_n (missing_n stays
    # runs - count, unchanged): a broken measurement is missing from the
    # aggregate AND separately honest about WHY it is missing. Absent
    # key == zero observed invalid runs (absence == not asserted, the
    # R3b duration_ms wire discipline).
    duration_facet = {"avg_ms": (sum(durations_ms) / n) if n else None,
                      "p50_ms": durations_ms[(n - 1) // 2] if n else None,
                      "count": n}
    if duration_invalid_n:
        duration_facet["invalid_n"] = duration_invalid_n
    return {
        "totals": {"runs": runs, "by_status": by_status},
        "by_methodology": by_methodology,
        "duration": duration_facet,
        "window": {"since": since, "until": until},
        # honest synthetic probe (design §4): dataset ids in the raw store
        # carrying the `demo:` prefix — listed iff present, never faked.
        "synthetic_datasets": sorted(
            {str(raw["dataset_id"]) for raw in store.iter_raw()
             if _SYNTHETIC_ID_RE.match(str(raw["dataset_id"]))}),
        # ---- v0.0.7.1 T5 additive (plan Task-5 §5.1; all optional keys,
        # required list untouched — R7 convention). Zero on an EMPTY store
        # is a TRUE zero (runs=0); on a non-empty store every scalar is
        # read together with its n/missing_n below (缺資料不可當 0 law).
        "runs_with_verification": runs_with_verification,
        "verification": {**ver_counts, "records_total": ver_records,
                         "self_reported": ver_self_reported},
        "rework_count": rework_count,
        "tool_calls_total": tool_calls_total,
        "avg_step_duration_ms": avg_step,
        # ---- v0.0.8 T2 additive faces (plan Task 2; all optional keys,
        # required list untouched — R7 convention, same discipline as the
        # T5 block above).
        "by_tool": by_tool,
        "worker_perf": worker_perf,
        "failure_facets": failure_facets,
        "bottleneck": bottleneck,
        "trends": trends,
        "tokens": tokens,
        "missing": {
            "run_duration_ms": {"value": (sum(durations_ms) / n) if n
                                else None,
                                "n": n, "missing_n": runs - n},
            "step_duration_ms": {"value": avg_step,
                                 "n": sn,
                                 "missing_n": step_rows_measurable - sn},
            "rework_count": {"value": rework_count, "n": runs_with_steps,
                             "missing_n": runs - runs_with_steps},
            "tool_calls_total": {"value": tool_calls_total, "n": runs,
                                 "missing_n": 0},
            "verification_records": {"value": ver_records,
                                     "n": runs_with_verification,
                                     "missing_n": runs - runs_with_verification},
            # v0.0.8 T1/T2 amendment (twin selection law in _usage_fact):
            # ZERO usage facts observed -> the v0.0.7.1 honest-absence
            # shape stands (value null + TOKEN_COST_ABSENT_REASON — every
            # store that saw no usage keeps the pinned legacy form).
            # >= 1 usage fact observed -> the triplets carry the REAL
            # denominators and the aggregate (token: grand total of the
            # five token fields; cost: actuals preferred, estimated only
            # where no actual was ever observed) — the reason string is
            # DROPPED, quoting the absence reason next to present data would
            # be the present-but-stale lie the honesty law forbids.
            "token": ({"value": None, "n": 0, "missing_n": runs,
                       "reason": TOKEN_COST_ABSENT_REASON}
                      if n_runs_with_usage == 0 else
                      {"value": token_grand_total,
                       "n": n_runs_with_usage,
                       "missing_n": runs - n_runs_with_usage}),
            "cost": ({"value": None, "n": 0, "missing_n": runs,
                      "reason": TOKEN_COST_ABSENT_REASON}
                     if n_runs_with_usage == 0 else
                     {"value": cost_value, "n": n_runs_with_usage,
                      "missing_n": runs - n_runs_with_usage}),
        },
    }

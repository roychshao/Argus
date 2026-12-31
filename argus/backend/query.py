"""The query face — the read model.

What remains:

  * the execution-fact face — events/title/started/stages/status, pure over the
    canonical store (zero identification);
  * the declaration face — the DECLARED profile faces (profile_meta + steps.graph +
    steps.reserved_groups) projected from the on-disk TOML declarations
    (``argus.backend.profile_files`` carrier, $ARGUS_DATA/profiles/) —
    render the workflow per the profile definition, never by any
    methodology-specific branch. The
    binding is PER-RUN — each run carries the profile id it bound
    (``Store.profile_bound_for``, first-wins through the ingest door),
    resolved against the declarations; the run list shows ONLY
    bound runs; an UNBOUND run shows facts only —
    the declared faces stay absent (a direct URL renders a sane empty
    state, never a fake profile). An empty/missing dir is the EMPTY
    SET — the declared faces stay absent (missing-dir = empty-set);
    a run's project is DERIVED
    at query time — the run_profile_bind → bound-declaration
    meta.project join (get_run_project, the ONE law; nothing stored per
    run); the list row carries it as an OPTIONAL key (the absence law),
    ``?project=`` filters the window, and GET /api/v1/projects lists
    the distinct sorted project names of the bound runs;
  * the tasks face — argus/tasks.py pure-fact projection (fact-gated);
  * the stats pure-event-derived face — totals/duration/window/synthetic_datasets/
    tool_calls_total/by_tool/worker_perf/trends/tokens/missing.

The KEEP-four (query.py single-source law): _json_native / _declared_graph /
_profile_meta / _reserved_groups — verbatim. Contract anchor:
contracts/semantic-pipeline.md (FROZEN — only the implementation moves).
"""
import base64
import bisect
import re
from datetime import datetime, timedelta, timezone
from types import MappingProxyType

from .. import tasks as _tasks
from .artifacts import derive_artifacts, derive_stage_groups
from .observation import (derive_phases, iteration_facts, mark_done,
                          worker_phase_facts)
from .profile_files import load_profile_file, profiles_dir
from .storage import Store

__all__ = ["instance_info", "list_runs_page", "list_projects", "run_detail",
           "run_events_page", "stats_view", "get_run_project",
           "RUN_EXISTS_SQL", "SYNTHETIC_DATASET_PREFIX"]

#: a dataset id with this prefix is SYNTHETIC
#: (demo-generator output, imported through the real door). Detection is a
#: dataset-id probe — the id shape alone, no table, no flags. The probe
#: grammar is ANCHORED — ^demo: on the dataset id, NEVER a substring test.
SYNTHETIC_DATASET_PREFIX = "demo:"
_SYNTHETIC_ID_RE = re.compile("^" + re.escape(SYNTHETIC_DATASET_PREFIX))

#: the missing-data-must-not-be-0 law — the honest-absence reason string (single site;
#: openapi + tests reference this constant by name, never a copy).
TOKEN_COST_ABSENT_REASON = "Source provided no token or cost data."

#: what GET /api/v1/instance honestly reports.
#: CONTRACT_VERSION names the CONTRACT SERVED (capabilities negotiation
#: key); InstanceInfo.version is the PRODUCT RELEASE label.
CONTRACT_VERSION = "0.0.3"
RELEASE_VERSION = "0.0.18"

#: storage-policy projection table (verbatim rows; off-table values ->
#: 'unknown' — never 'done').
STATUS_MAP = {"done": "done", "failed": "failed", "interrupted": "failed",
              "timed_out": "failed", "running": "running", "unknown": "unknown"}

RUN_EXISTS_SQL = "SELECT 1 FROM canonical WHERE run_id = ? LIMIT 1"


def run_exists(store: Store, run_id: str) -> bool:
    # this read touches the shared store connection outside storage.py —
    # same shared conn, same rule: take the store lock.
    with store._lock:
        row = store._con.execute(RUN_EXISTS_SQL, (run_id,)).fetchone()
    return row is not None


# ------------------------------------------------------------------ instance

def instance_info(store: Store) -> dict:
    """GET /api/v1/instance — registry 'test connection' answer (InstanceInfo).
    dataset_ids come from the Raw Store; the full scan is a known
    simplification (a DISTINCT query belongs in storage.py)."""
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
    to the run's own id) leads, workers follow by first event seq."""
    groups: dict[str, list[dict]] = {}
    for ev in events:
        wid = ev["trace"].get("worker_id") or events[0]["trace"]["run_id"]
        groups.setdefault(str(wid), []).append(ev)
    root = events[0]["trace"]["run_id"] if events else ""
    ordered = sorted(groups.items(), key=lambda kv: (kv[0] != root,
                                                     kv[1][0]["seq"]))
    return ordered


def _project_status(payload_status) -> str:
    """Last-resort mapping: CanonicalEvent.from_dict enforces the
    closed vocabulary upstream, so off-table values only arrive via bypassing
    callers — they map to 'unknown', never 'done'."""
    return STATUS_MAP.get(payload_status, "unknown")


def _group_status(evs: list[dict], is_main: bool) -> str:
    kind = "run_status" if is_main else "worker_status"
    last = [e for e in evs if e["kind"] == kind]
    if not last:
        # No terminal status event yet. A WORKER group that already
        # carries events is ACTIVE — the subagent is running (it has
        # not stopped, so no worker_status has been emitted). Honest
        # "running", never "unknown" for a live worker. The MAIN group
        # (the run itself) keeps "unknown" until a run_status lands.
        return "running" if (evs and not is_main) else "unknown"
    return _project_status(last[-1]["payload"].get("status"))


def _tool_rows(evs: list[dict]) -> tuple[list[dict], int]:
    """trace.py ToolCall rows rebuilt from the fact stream: calls in seq
    order paired FIFO by tool name with their tool_result events. ok law: has_result AND not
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
    """The single per-run computation both projections read from — the
    pure-fact face: events/title/started/stages/status; no
    identification rides the wire. `title` rides the
    runtime's own when it emits one, else the bound profile's DECLARED
    display_name (the _declared_project join discipline — declared
    prose, never fabricated)."""
    events = _run_events(store, run_id)
    started_ev = next((e for e in events if e["kind"] == "run_started"), None)
    title = started_ev["payload"].get("title") if started_ev else None
    if title is None:
        # the runtime may emit NO session title (hermes one-shots don't)
        # -> fall back to the bound profile's DECLARED display_name —
        # the same run_profile_bind -> declaration join get_run_project
        # uses. Unbound / undeclared -> stays None (absence law).
        title = _declared_display_name(store.profile_bound_for(run_id))
    started = started_ev["occurred_at"] if started_ev else (
        events[0]["occurred_at"] if events else None)
    groups = _worker_groups(events)
    root = events[0]["trace"]["run_id"] if events else run_id
    run_decls = store.artifact_decls_for_run(run_id)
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
        worker = {
            "session_id": wid,               # the contract's one session_id
            "model": (start_ev["payload"].get("model") if start_ev
                      else spawn["payload"].get("model"))
            if (start_ev or spawn) else None,
            "goal": spawn["payload"].get("goal_excerpt") if spawn else None,
            "summary": summary,
            "tools": tools,
            "status": status,
            "tools_total": tools_total,
        }
        # the worker's OWN inner-profile face — a MIRROR of the
        # run-level profile face in run_detail (same keys, same gating,
        # same absence law): pid = the worker's bound inner profile
        # (store.inner_profile_for — the worker_profile_bind fact,
        # first-wins; wid IS the worker entry's session_id, per the
        # collector); the bound id resolves against the on-disk
        # declarations. profile_id rides the BINDING fact even when
        # unresolved; inner_meta rides only the DECLARED structure
        # (profile_meta + steps — the run-level face's SAME shape, so
        # the frontend projector renders it unchanged). UNBOUND -> both
        # keys stay absent (None==NOT-DECLARED — the
        # source never said, never fabricate). The phase<->worker
        # mapping is NOT derived here (query-time law: the frontend
        # projector derives it from events; nothing stored, nothing
        # backend-side).
        pid = store.inner_profile_for(wid)
        if pid is not None:
            worker["profile_id"] = pid
            wprof = next((p for p in _declared_profiles()
                          if p.meta.id == pid), None)
            inner: dict = {}
            wgraph = _declared_graph(wprof)
            if wgraph is not None:
                inner["profile_meta"] = _profile_meta(wprof)
                inner["steps"] = {"graph": wgraph}
            wreserved = _reserved_groups(wprof)
            if wreserved is not None:
                inner.setdefault("steps", {})["reserved_groups"] = wreserved
            if inner:
                worker["inner_meta"] = inner
            # The worker's OWN observation face: the inner
            # declaration x the WORKER's events x the
            # WORKER's stored decl rows — the SAME derive_phases +
            # mark_done engine as the run-level face, scoped to the
            # worker stream. ABSENT when the inner declaration carries
            # no artifact path (derive_phases' absence law rides: no
            # carrier -> no face -> the key stays absent, never an
            # all-dark stand-in).
            if (wprof is not None and wprof.workflow is not None
                    and wprof.workflow.nodes):
                wwf = wprof.workflow
                wevents = [e for e in events
                           if (e.get("trace") or {}).get("worker_id") == wid]
                wevent_ids = {e["event_id"] for e in wevents}
                wdecls = [d for d in run_decls
                          if d.get("event_id") in wevent_ids]
                iphases = derive_phases(
                    [row["id"] for row in wwf.nodes],
                    wwf.artifacts, wdecls, wevents)
                iphases = mark_done(iphases, wwf.nodes, wwf.artifacts,
                                    wdecls, wevents)
                if iphases is not None:
                    worker["inner_phases"] = iphases
        stages.append({
            "name": "main" if is_main else "",   # known simplification
            "kind": "other",                     # classify stays plugin-side
            "status": status,
            "started": evs[0]["occurred_at"],
            "ended": ended,
            "worker": worker,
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
    return {"events": events, "title": title, "started": started,
            "stages": stages, "status": status}


def _declared_project(pid: str | None) -> str | None:
    """Resolve a bound profile id against the on-disk declarations and
    return its DECLARED project (the meta slot — the source of truth).
    None == unbound / no matching
    declaration / declaration without the project slot (the absence law:
    nothing is fabricated). "" is unreachable here: the profile door
    refuses empty prose — stored declarations only
    ever carry a non-empty project or none at all."""
    if pid is None:
        return None
    prof = next((p for p in _declared_profiles() if p.meta.id == pid), None)
    return prof.meta.project if prof is not None else None


def _declared_display_name(pid: str | None) -> str | None:
    """Resolve a bound profile id against the on-disk declarations and
    return its DECLARED display_name (the optional meta prose slot —
    the SAME join discipline as _declared_project). None == unbound /
    no matching declaration / declaration without the slot (the absence
    law: nothing is fabricated)."""
    if pid is None:
        return None
    prof = next((p for p in _declared_profiles() if p.meta.id == pid), None)
    return prof.meta.display_name if prof is not None else None


def get_run_project(store: Store, run_id: str) -> str | None:
    """Derive a run's project: ``run_profile_bind`` → the bound
    profile's declared ``meta.project``. The project lives in the profile meta (the declaration
    door is the single source of truth); a run DERIVES its project by
    joining its binding to the on-disk declaration — nothing is stored
    per run, nothing is copied at ingest. Unbound run, binding with no
    matching declaration (the TOML gone/invalid), or a declaration
    without the project slot -> None (the absence law: the source never
    said — never fabricated; the wire omits the key, never null-fills).
    First-wins is inherited from the binding itself (run_profile_bind
    is INSERT OR IGNORE — a run binds at most one profile, ever)."""
    return _declared_project(store.profile_bound_for(run_id))


def _summary_row(store: Store, run_id: str, f: dict | None = None) -> dict:
    """List-row projection — the fact face (no identification faces
    ride it). runtime field: the run's source runtime
    id(s) from _runtime_of(f) — a single id when every event shares one
    runtime, else the DETERMINISTIC ORDER ','.join(sorted(ids)) (set
    iteration order is never exposed), else None (defensive: zero-event
    runs cannot exist via the API — run_ids() is event-derived)."""
    if f is None:
        f = _facts(store, run_id)
    stages = f["stages"]
    rts = _runtime_of(f)
    row = {
        "run_id": run_id,
        "title": f["title"],
        "started": f["started"],
        "stages_done": sum(1 for s in stages if s["status"] == "done"),
        "stages_total": len(stages),
        "status": f["status"],
        "runtime": (next(iter(rts)) if len(rts) == 1
                    else ",".join(sorted(rts)) if rts else None),
    }
    # OPTIONAL duration_ms — the SAME derivation stats uses
    # (_run_duration_ms, one law); an unmeasured run OMITS the key
    # entirely (never null, never 0 — absent == not asserted).
    dur = _run_duration_ms(f)
    if dur is not None:
        row["duration_ms"] = dur
    # the run's OWN bound profile id (store.profile_bound_for — the
    # run_profile_bind fact). The list spine is bound_run_ids() — every
    # listed run carries a binding, so the key rides; the None guard is
    # the absence law (a binding the source never stated OMITS the key,
    # never null-fills).
    pid = store.profile_bound_for(run_id)
    if pid is not None:
        row["profile_id"] = pid
        # the run's DERIVED project — the bound declaration's
        # meta.project (get_run_project is the ONE derivation; resolved
        # here from the SAME binding read, so profile_id and project on
        # one row can never disagree). A bound profile that declares no
        # project OMITS the key — the absence law, the same discipline
        # duration_ms/profile_id ride (never null, never 0, never
        # fabricated; "" is unreachable — the profile door refuses it).
        project = _declared_project(pid)
        if project is not None:
            row["project"] = project
    return row


def _runtime_of(f: dict) -> set[str]:
    return {e["source"]["runtime"] for e in f["events"]}


def _run_duration_validity(f: dict) -> tuple[str, int | None]:
    """(state, ms) of THE run-duration law for one facts dict — the
    classification face the stats duration facet reads for invalid
    accounting. Same endpoints as
    _run_duration_ms: run start -> the MAIN stage's terminal
    run_status ts. THIS is the single home of the main-stage name check
    (pin: tests/test_v008_r3b_duration.py::test_one_law_single_call_site
    greps the module for exactly one such comparison)."""
    main = next((s for s in f["stages"] if s["name"] == "main"), None)
    return _duration_state(f["started"],
                           main.get("ended") if main else None)


def _run_duration_ms(f: dict) -> int | None:
    """THE ONE RUN-DURATION LAW: run start -> the MAIN stage's terminal run_status ts, in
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
                   status: str | None = None,
                   project: str | None = None,
                   limit: int = 25, cursor: dict | None = None) -> dict:
    """GET /api/v1/runs — deterministic keyset pagination
    (the spine order is MIN(occurred_at), run_id tiebreak).

    the spine is ``store.bound_run_ids()`` — the list shows ONLY bound
    runs; an unbound run is fully hidden (its events stay in storage —
    a direct run-detail URL renders a sane empty state, never a fake
    profile). bound_run_ids() keeps the SAME MIN(occurred_at)/run_id
    order as run_ids() (the canonical inner-join supplies the key), so
    every downstream law below is unchanged.

    ``project`` filters the window by the run's DERIVED project (the
    run_profile_bind → declared meta.project join — ``get_run_project``
    is the ONE derivation; a value no run in the window carries answers
    an empty page, never an error, never a fallthrough). The filter runs
    WITHIN the window exactly like runtime/status.

    the window is taken over the FULL ordered keyed run list
    FIRST — key = (run_first_ts, run_id), the bound-spine order — then
    the filters run WITHIN the window, and next_cursor is the LAST KEYED
    entry of the window (not the last returned item).
    cursor: None (first page) or a decode_cursor() dict — 'keyset' mode
    windows by key > cursor; 'offset' mode is the DEPRECATED legacy wire
    form and windows from an offset into the keyed list (compat kept).
    """
    keys = store.bound_run_ids()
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
        if status is not None and f["status"] != status:
            continue
        if project is not None and get_run_project(store, run_id) != project:
            continue
        items.append(_summary_row(store, run_id, f))
    nxt = start + len(window)
    return {"items": items,
            "next_cursor": (encode_cursor(first[window[-1]], window[-1])
                            if window and nxt < len(keys) else None)}


def list_projects(store: Store) -> dict:
    """GET /api/v1/projects — the distinct project names of the BOUND
    runs (the UI dropdown's data
    source). One derivation law: every bound run's project comes through
    ``get_run_project`` (run_profile_bind → declared meta.project) —
    None contributes nothing (a no-project profile and a ghost binding
    both stay off the roster), duplicates collapse, and the roster is
    SORTED ascending (deterministic; no set-iteration order is ever
    exposed — the same discipline every stats face follows). An empty
    corpus / no declared projects answers an empty list (missing-dir = empty-set),
    never an error."""
    projects = {p for p in (get_run_project(store, rid)
                            for rid in store.bound_run_ids())
                if p is not None}
    return {"projects": sorted(projects)}


def encode_cursor(first_occurred_at: str, run_id: str) -> str:
    """Keyset cursor: b64 of 'k:<iso>!<run_id>' — the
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
        DEPRECATED: the legacy offset form, accepted for in-flight clients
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


# ------------------------------------------------- declared profile carrier --
#: the DECLARED profiles live as TOML
#: files under $ARGUS_DATA/profiles (the profile_files carrier). The read
#: face loads the valid ones per request; an invalid file is skipped
#: honestly (a broken declaration never 500s the read face); a missing/
#: empty dir is the EMPTY SET (missing-dir = empty-set) — the declared faces stay
#: absent and the wire carries facts only.


def _declared_profiles() -> list:
    """Every VALID on-disk TOML declaration, sorted by meta.id (the
    deterministic binding order). Invalid files are skipped, never fatal."""
    d = profiles_dir()
    if not d.is_dir():
        return []
    out = []
    for path in sorted(d.glob("*.toml")):
        try:
            out.append(load_profile_file(path))
        except (OSError, ValueError):       # TOMLDecodeError ⊂ ValueError
            continue
    out.sort(key=lambda p: p.meta.id)
    return out


def _declared_profile():
    """The FIRST valid declared profile by id — the deterministic
    declaration-order projection.

    NOT the wire binding —
    ``run_detail`` resolves the run's OWN bound profile
    (``Store.profile_bound_for``) against ``_declared_profiles()``. This
    projection remains as the declared-order helper (the structural-law
    tests pin its no-argument signature); the wire never rides it
    anymore. None == nothing declared == the EMPTY SET (missing-dir = empty-set)."""
    profs = _declared_profiles()
    return profs[0] if profs else None


def _json_native(value):
    """Tuple law (the wire is JSON/list, never Python tuples):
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
    """`steps.graph`: project the DECLARED workflow graph onto the
    observation face — the nodes/edges rows verbatim, JSON-native.
    None == NOT DECLARED (no profile, no workflow block, or empty slots)
    -> the key stays ABSENT (dark law).
    Slot-level absence law: a slot that is not declared stays a key
    ABSENT from the graph (never rendered empty); edges imply nodes at
    the register door, so a declared graph always carries `nodes` —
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
    """`profile_meta`: the MINIMAL UI-projection set — the
    profile id + the declared display prose ONLY. Absent slots stay ABSENT (never
    rendered empty/none — the absence law). NO stability / fingerprint /
    recognition / promotion data ever rides this face — the wire gates
    on nothing."""
    meta = prof.meta
    out = {"id": meta.id}
    if meta.display_name is not None:
        out["display_name"] = meta.display_name
    if meta.description is not None:
        out["description"] = meta.description
    return out


def _reserved_groups(prof) -> list | None:
    """`steps.reserved_groups`: the profile's DECLARED reserved
    descriptor group labels — the frontend literal groups moved to the
    profile side; the wire adds the group-name list field. None == NOT
    DECLARED (no profile / no meta / empty slot) -> the key stays ABSENT
    (the absence law — there is no runtime mirror)."""
    meta = prof.meta if prof is not None else None
    if meta is None or not meta.reserved_groups:
        return None
    return _json_native(meta.reserved_groups)


def run_detail(store: Store, run_id: str) -> dict:
    """GET /api/v1/runs/{run_id} — RunDetail == openapi shape;
    stages expose the public fields only (the internal _runtime tag is
    filtered). The wire: run facts (title/started/
    stages/status) + the tasks projection (argus/tasks.py, fact-gated) +
    the DECLARED profile faces (profile_meta + steps.graph +
    steps.reserved_groups + steps.phases — the query-time matcher's
    face, riding ONLY when the bound
    profile declares artifacts rows with a path; else ABSENT — the
    absence law) of the run's OWN BOUND profile: the binding is per-run
    (store.profile_bound_for), the bound id resolved against the
    on-disk TOML declarations; NO global fallback. Faces that are not
    declared stay absent keys, never null/empty
    degradation (the absence law). An UNBOUND run: pid None -> the
    declared faces AND profile_id stay absent (a sane empty state for
    a direct URL — never a crash, never a fake profile)."""
    f = _facts(store, run_id)
    detail = {
        "run_id": run_id,
        "title": f["title"],
        "started": f["started"],
        "stages": [{k: v for k, v in s.items() if not k.startswith("_")}
                   for s in f["stages"]],
    }
    # the read-time TASK projection — pure over the
    # SAME f["events"] list; gated by FACTS (tasks.py
    # is a pure fact derivation).
    tasks_view = _tasks.derive_tasks(f["events"])
    if tasks_view is not None:
        detail["tasks"] = tasks_view
    # additive OPTIONAL key —
    # the absence law): the MAIN agent's derived artifact count — the
    # canonical events WITHOUT trace.worker_id (the evidence law: a
    # worker's files never count toward the run-level entry). PRESENT
    # IFF > 0 — never 0, never null (the run-level "Artifacts"
    # affordance renders ONLY on a present count). NOT profile-gated:
    # the face is observation-based, the bound profile is irrelevant.
    main_files = derive_artifacts(store, run_id, None)["files"]
    if main_files:
        detail["artifact_count"] = len(main_files)
    # additive OPTIONAL key — per-run token usage, derived from the
    # run's run_status usage fact (_usage_fact). PRESENT IFF a usage
    # fact exists; absent otherwise (the absence law — never a 0).
    usage_fact = _usage_fact(f["events"])
    if usage_fact is not None:
        _occ, usage = usage_fact
        detail["tokens"] = {
            "input": usage.get("input_tokens"),
            "output": usage.get("output_tokens"),
            "cost_estimated": usage.get("estimated_cost_usd"),
        }
    # additive OPTIONAL keys — per-worker and per-stage token usage.
    # Per-worker: from worker_status events' usage payload (emitted by the
    # collector at subagent_stop). PRESENT IFF a worker observed usage.
    # Per-stage: calculated — the run's total usage distributed across the
    # run's stages by stage_marker boundaries (calculation, per Roy).
    events = f["events"]
    worker_tokens: dict = {}
    stage_order: list = []
    for ev in events:
        kind = ev.get("kind")
        payload = ev.get("payload") or {}
        trace = ev.get("trace") or {}
        if kind == "worker_status":
            wid = trace.get("worker_id")
            usage = payload.get("usage")
            if wid and isinstance(usage, dict) and usage:
                worker_tokens[str(wid)] = {
                    "input": usage.get("input_tokens"),
                    "output": usage.get("output_tokens"),
                }
        elif kind == "stage_marker":
            sname = payload.get("stage_name")
            if sname and sname not in stage_order:
                stage_order.append(sname)
    if worker_tokens:
        detail["worker_tokens"] = worker_tokens
    if stage_order and detail.get("tokens"):
        total_in = detail["tokens"].get("input") or 0
        total_out = detail["tokens"].get("output") or 0
        # Calculate per-stage tokens by weighting each stage's tool-call
        # count (events between its stage_marker and the next), so stages
        # with more activity get more tokens — calculated, not equal.
        weights: dict = {}
        current = None
        for ev in events:
            if ev.get("kind") == "stage_marker":
                current = (ev.get("payload") or {}).get("stage_name")
            elif ev.get("kind") in ("tool_call", "tool_result") and current:
                weights[current] = weights.get(current, 0) + 1
        total_w = sum(weights.values()) or 1
        detail["stage_tokens"] = {
            name: {
                "input": round(total_in * weights.get(name, 0) / total_w),
                "output": round(total_out * weights.get(name, 0) / total_w),
            }
            for name in stage_order
        }
    # Per-DAG-node (stage) detail for the node popup — derived from the
    # run's stage_marker events and worker_spawned events. ADDITIVE
    # optional key; ABSENT == no stage markers observed.
    stage_events = [ev for ev in events if ev.get("kind") == "stage_marker"]
    if stage_events:
        stages_detail = []
        for i, ev in enumerate(stage_events):
            name = (ev.get("payload") or {}).get("stage_name")
            if not name:
                continue
            start = ev.get("occurred_at")
            end = (
                stage_events[i + 1].get("occurred_at")
                if i + 1 < len(stage_events)
                else None
            )
            spawned = []
            for ev2 in events:
                if ev2.get("kind") != "worker_spawned":
                    continue
                ts = ev2.get("occurred_at") or 0
                if start is not None and ts < start:
                    continue
                if end is not None and ts >= end:
                    continue
                wid = (ev2.get("trace") or {}).get("worker_id")
                if wid and wid not in spawned:
                    spawned.append(wid)
            entry = {
                "name": name,
                "started": start,
                "ended": end,
                "workers_spawned": spawned,
            }
            # Absence law: tokens key omitted when this stage observed no
            # usage (never a null/fabricated value).
            toks = (detail.get("stage_tokens") or {}).get(name)
            if toks:
                entry["tokens"] = toks
            stages_detail.append(entry)
        if stages_detail:
            detail["stages_detail"] = stages_detail
    # The DECLARED faces — the run's OWN bound profile: the binding is a per-run fact
    # (the run_profile_bind row the ingest door recorded); the bound id
    # resolves against the on-disk declarations. Each key still gates on
    # its own declaration (the absence law): UNBOUND (pid None) -> every
    # declared face stays absent (None==NOT-DECLARED — the sane empty
    # state); bound but UNRESOLVED (no matching declaration) -> the
    # binding fact rides as profile_id, the faces stay absent (nothing
    # is fabricated).
    pid = store.profile_bound_for(run_id)
    prof = None
    if pid is not None:
        detail["profile_id"] = pid
        prof = next((p for p in _declared_profiles()
                     if p.meta.id == pid), None)
    graph = _declared_graph(prof)
    if graph is not None:
        detail["profile_meta"] = _profile_meta(prof)
        detail["steps"] = {"graph": graph}
    reserved = _reserved_groups(prof)
    if reserved is not None:
        detail.setdefault("steps", {})["reserved_groups"] = reserved
    # the `steps.phases`
    # face — the query-time matcher (derive_phases) over the bound
    # declaration's artifacts rows (the verbatim `path` bindings) x the
    # run's STORED artifact declarations (artifact_decls_for_run — no
    # ORDER BY; the matcher sorts by seq) x the run's canonical events.
    # The matcher OWNS the absence law (None iff NO artifact row carries
    # a non-empty path): the key rides ONLY when the
    # bound profile DECLARES artifacts with a path, else it stays
    # ABSENT (never an all-unobserved carrier). Zero stored decl rows
    # is NOT absence: the face rides with every node `unobserved` (the
    # display state). UNBOUND/UNRESOLVED (prof None) -> no declared
    # paths -> the key never assembles. List face untouched — phases
    # ride DETAIL only.
    if prof is not None:
        wf = prof.workflow
        decls = store.artifact_decls_for_run(run_id)
        phases = derive_phases(
            [row["id"] for row in wf.nodes] if wf is not None else [],
            wf.artifacts if wf is not None else (),
            decls,
            f["events"])
        if phases is not None:
            # The done_when overlay:
            # a node rides status "done" iff EVERY ref of its
            # DECLARED done_when is satisfied by the run's OWN
            # evidence — stored decl rows (artifact legs, verbatim
            # path) x gate markers (check legs, stage_name == check
            # id). Node-agnostic: no phase name hardcoded; empty/
            # absent done_when never fabricates done. The projector +
            # currentNodeId consume "done" unchanged (the StepPhase
            # vocabulary already carries it — the frozen wire is
            # untouched), so current advances with real progress.
            phases = mark_done(phases,
                               wf.nodes if wf is not None else (),
                               wf.artifacts if wf is not None else (),
                               decls, f["events"])
            detail.setdefault("steps", {})["phases"] = phases
        # The live chip carrier: the
        # phase<->worker facts from WORKER-STATED markers — the same
        # done_when resolution the overlay uses (a marker naming a node
        # id directly, or a check id a node's done_when references).
        # The frontend chip face consumes it; ABSENT when no worker
        # stated a resolvable phase (the absence law — never an empty
        # carrier).
        facts = worker_phase_facts(f["events"],
                                   wf.nodes if wf is not None else ())
        if facts is not None:
            # additive OPTIONAL
            # per-row key — the absence law): each chip row carries the
            # worker's derived artifact count, PRESENT IFF > 0 (never
            # 0, never null — the frontend renders the "Artifacts ->"
            # affordance ONLY on a present count; the entry never
            # dead-links). The count is the SAME query-time derivation
            # the worker route serves (one law, one face).
            for row in facts:
                n = len(derive_artifacts(store, run_id,
                                         row["worker_id"])["files"])
                if n:
                    row["artifact_count"] = n
            detail["phase_workers"] = facts
        # The fix-loop face: per-node rework
        # counts from the iteration_marker events — a check the client is
        # iterating toward (mark-iteration <check-id>) resolves to the
        # node that GATES on it (the earliest declared gate). The frontend
        # renders "rework xN" on those nodes so a forward-only fix loop is
        # visible on the DAG; ABSENT when no iteration_marker resolves to a
        # rework >= 1 (the absence law — never an empty carrier, never 0).
        reworks = iteration_facts(f["events"],
                                    wf.nodes if wf is not None else ())
        if reworks is not None:
            detail["node_reworks"] = reworks
    return detail


def run_artifacts(store: Store, run_id: str) -> dict:
    """GET /api/v1/runs/{run_id}/artifacts — the run-level artifact face
    PLUS the STAGE GROUPING (the additive `stages` carrier).

    The grouping answers "which files did a given stage change" without
    dumping every touched file at once: one group per emitting
    ``trace.worker_id`` (the MAIN agent leads, worker groups follow by
    first-observation seq), each group carrying that worker's OWN
    derived file face + the stage names that worker STATED.

    The stage names come from ``worker_phase_facts`` — the SAME
    resolution the chip carrier uses (a name resolving to nothing is NOT
    a fact, never guessed) — against the run's OWN bound profile's
    declared nodes. UNBOUND / no resolvable facts -> every group's
    ``stage_names`` stays empty (the label rides nothing).

    ABSENCE LAW: ``stages`` rides the wire ONLY when a WORKER group
    carries files (``derive_stage_groups`` returns None otherwise) — a
    main-agent-only run keeps the flat ``files`` face alone, never an
    empty carrier.
    """
    face = derive_artifacts(store, run_id, None)
    pid = store.profile_bound_for(run_id)
    prof = (next((p for p in _declared_profiles() if p.meta.id == pid), None)
            if pid else None)
    nodes = (prof.workflow.nodes
             if (prof is not None and prof.workflow is not None) else ())
    facts = worker_phase_facts(_run_events(store, run_id), nodes)
    # worker_id -> the stage names that worker stated, first-stated order
    # (worker_phase_facts already returns the distinct facts in that
    # deterministic order).
    stage_names: dict[str, list[str]] = {}
    for fact in facts or ():
        stage_names.setdefault(str(fact["worker_id"]), []).append(
            fact["phase"])
    groups = derive_stage_groups(store, run_id, stage_names)
    if groups is not None:
        # additive OPTIONAL key — the absence law: present iff a worker
        # touched files (the RunDetail wire's additionalProperties:false
        # counterpart rides the artifacts face).
        face["stages"] = groups
    return face


def run_events_page(store: Store, run_id: str, *, after_seq: int | None = None,
                    limit: int = 500) -> dict:
    """GET /api/v1/runs/{run_id}/events — the deterministic replay read:
    seq ascending, next_after_seq is the resume cursor (null at end)."""
    items = store.canonical_by_run(run_id, after_seq=after_seq, limit=limit)
    return {"items": items,
            "next_after_seq": items[-1]["seq"] if len(items) == limit else None}


def _parse_ts(value: str) -> datetime:
    """ISO-8601 occurred_at -> aware datetime for ORDERED comparison.
    Lexicographic string order is NOT timestamp order across offsets.

    DURATION/TIME VALIDITY LAW (the law's ONE
    documented home; every time consumer in this module reads through
    HERE):
      * a NAIVE stamp is UTC at read time (tzinfo absent == +00:00).
        Naive/aware mixes and
        mixed offsets never raise on ORDERED comparison — the returned
        datetimes are always aware, so every ordering (min/max, bucket
        membership, until-walk) uses the SAME normalization.
      * the law is READ-TIME ONLY: stored raw/canonical events are never
        rewritten; the fix lives in the derivation path, so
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
    """THE DURATION-VALIDITY CLASSIFICATION.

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



# ------------------------------------------------- deep-aggregates
#
# All faces are PURE read-time derivations over the SAME per-run
# facts the stats loop already walks (zero storage
# writes, zero new get_raw — a single sweep).
# Cross-runtime comparison is deliberately NOT done.

def _p50_nearest_rank(durations: list[int]) -> int | None:
    """The pinned p50: NEAREST-RANK over the SORTED
    values, 1-based rank ceil(0.5*n) -> index (n-1)//2 — the lower middle
    on even n, never interpolated (one law, every face)."""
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
                    # the SHARED classification —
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
    """THE TWIN SELECTION LAW (binding for stats): a run can carry TWO run_status facts — the live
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
        PRESENT — stats never re-litigates the declared value.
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


# --------------------------------------------------------------------- stats
#: the pure-event-derived face: one pass of per-run facts + the raw dataset
#: probe (the same scan /instance makes). PURE READ PROJECTION riding the
#: locked Store faces only — no new tables, no storage.py edit.

def stats_view(store: Store) -> dict:
    """The whole-corpus snapshot behind GET /api/v1/stats — one pass of
    per-run facts, pure event derivations only (see the section note)."""
    by_status = {"done": 0, "running": 0, "failed": 0, "unknown": 0}
    durations_ms: list[int] = []
    duration_invalid_n = 0
    until: str | None = None
    tool_calls_total = 0
    tool_agg: dict[str, dict] = {}          # name -> {calls,ok_n,fail_n,durs}
    worker_agg: dict[str, dict] = {}        # status_fold -> {runs_n,durs}
    unbucketed_runs = 0
    unbucketed_failed_n = 0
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
        # duration: ONLY runs with a start AND a TERMINAL main-group end
        # count — the ONE law (_run_duration_ms), unmeasured/invalid are
        # excluded, never estimated (invalid_n counts them separately).
        dur = _run_duration_ms(f)
        if dur is not None:
            durations_ms.append(dur)
        elif _run_duration_validity(f)[0] == DURATION_INVALID:
            duration_invalid_n += 1           # present-but-broken
        # trends cohorts (runs bucket by START; the ledgers keep the
        # identity sum(runs_n) + unbucketed_runs == totals.runs verifiable)
        if f["started"]:
            try:
                start_dt = _parse_ts(f["started"])
            except (TypeError, ValueError):
                start_dt = None
            if start_dt is not None:
                start_times.append(start_dt)
                if f["status"] == "failed":
                    failed_start_times.append(start_dt)
            else:
                unbucketed_runs += 1
                if f["status"] == "failed":
                    unbucketed_failed_n += 1
        else:
            unbucketed_runs += 1
            if f["status"] == "failed":
                unbucketed_failed_n += 1
        # worker_perf: EVERY worker group of the run (main excluded); the
        # status is the folded last-by-seq worker_status of _facts.
        for stage in f["stages"]:
            if stage["name"] == "main":
                continue
            acc = worker_agg.setdefault(stage["status"],
                                        {"runs_n": 0, "durs": []})
            acc["runs_n"] += 1
            w_state, w_ms = _duration_state(stage["started"], stage["ended"])
            if w_state == DURATION_VALID:
                acc["durs"].append(w_ms)
        # by_tool: name-FIFO pairing over the run's groups (no
        # seq-adjacency assumption anywhere).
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
            # an unparseable stamp is ABSENT clock — the event still
            # contributes its COUNT faces; only time-keyed faces degrade
            # honestly. No 500.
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
    since = min(first_ts.values()) if first_ts else None
    # p50 DEFINITION (pinned): NEAREST-RANK — sorted durations, 1-based
    # rank ceil(0.5 * n) -> index (n - 1) // 2; avg = arithmetic mean.
    durations_ms.sort()
    n = len(durations_ms)
    runs = len(store.run_ids())
    # ---- face assembly (every derived sequence EXPLICITLY
    # sorted — two PYTHONHASHSEED runs produce byte-equal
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
    # trends: read-time bucketing of the window the `window` face
    # already states (<= 7 days = hour, > 7 days = day —
    # the span law, never the wall-clock now).
    trends = {"granularity": "hour", "buckets": []}
    # the trends RANGE seeds from the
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
            # the carrier-less gate RETIRES for the COUNT
            # columns. The window is the WHOLE-corpus cohort and the
            # identity sum(runs_n) == totals.runs already holds, so an
            # event-less bucket is a TRUE ZERO — this corpus genuinely
            # started nothing in this window, not an invented number.
            # (Datasource-scope honesty rides the header's datasource
            # identity, not the buckets.) The TOKEN columns keep the
            # usage law verbatim: NO usage fact == null (truly not observed) — the
            # absent != 0 doctrine is carried by the frontend's dashed bridge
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
        # ABSENT == NOT ASSERTED wire
        # discipline: present only when >0 so the identity
        # sum(runs_n) + unbucketed_runs == totals.runs closes on
        # store-door corpora; every normal corpus ships no key at all.
        trends["unbucketed_runs"] = unbucketed_runs
    if unbucketed_failed_n:
        # the symmetric FAILED half (same absent ==
        # not-asserted discipline): the identity
        # sum(failed_n) + unbucketed_failed_n == totals.by_status.failed
        # closes on corpora carrying a failed run with an unplaceable
        # START; a healthy corpus ships no key at all.
        trends["unbucketed_failed_n"] = unbucketed_failed_n
    # tokens: the usage facts via the twin selection law (_usage_fact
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
    # the duration facet — avg/p50/count keep
    # their EXACT meaning (count == VALID measurements only). invalid_n
    # is the single additive OPTIONAL key: present iff > 0 runs carried
    # EXISTING-but-BROKEN endpoints (negative span / unparseable stamp —
    # clock skew territory). INVALID ⊆ missing_n (missing_n stays
    # runs - count, unchanged): a broken measurement is missing from the
    # aggregate AND separately honest about WHY it is missing. Absent
    # key == zero observed invalid runs (absence == not asserted, the
    # duration_ms wire discipline).
    duration_facet = {"avg_ms": (sum(durations_ms) / n) if n else None,
                      "p50_ms": durations_ms[(n - 1) // 2] if n else None,
                      "count": n}
    if duration_invalid_n:
        duration_facet["invalid_n"] = duration_invalid_n
    return {
        "totals": {"runs": runs, "by_status": by_status},
        "duration": duration_facet,
        "window": {"since": since, "until": until},
        # honest synthetic probe: dataset ids in the raw store
        # carrying the `demo:` prefix — listed iff present, never faked.
        "synthetic_datasets": sorted(
            {str(raw["dataset_id"]) for raw in store.iter_raw()
             if _SYNTHETIC_ID_RE.match(str(raw["dataset_id"]))}),
        "tool_calls_total": tool_calls_total,
        "by_tool": by_tool,
        "worker_perf": worker_perf,
        "trends": trends,
        "tokens": tokens,
        "missing": {
            "run_duration_ms": {"value": (sum(durations_ms) / n) if n
                                else None,
                                "n": n, "missing_n": runs - n},
            "tool_calls_total": {"value": tool_calls_total, "n": runs,
                                 "missing_n": 0},
            # ZERO usage facts observed -> the honest-absence shape (value
            # null + TOKEN_COST_ABSENT_REASON); >= 1 -> the REAL
            # denominators and the aggregate (token: grand total of the
            # five token fields; cost: actuals preferred, estimated only
            # where no actual was ever observed).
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

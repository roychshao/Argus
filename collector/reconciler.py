"""argus-collector reconciler — the 對帳臂 (v0.0.5 T3, design §1).

Two legs, both aimed at what the READER can consume on this machine:

* ``messages.id`` cursor leg — state.db's messages table is INTEGER
  AUTOINCREMENT append-only (VERIFIED@hermes main git.14c58b5 probe and
  re-verified 2026-12-02 against the sandbox's own
  ``/root/replay-home/state.db`` — see task-3-report grounding table).
  Each tick consumes the rows with ``id > watermark``; the watermark is
  persisted across restarts (state file, atomic tmp+replace rewrite).
* ``sessions`` enumeration leg (review F-4, design §1 amendment at
  7e811e5) — a child session with ZERO message rows is invisible to the
  messages cursor, and a cron/background dispatch whose ``subagent_start``
  was missed fires nothing on the hooks arm. The sessions leg enumerates
  session rows whose consumed-fields content hash changed since the last
  settled view and pushes their canonical facts through this same door.

Cursor correctness under journal_mode=delete (the sandbox target measures
delete, NOT wal — 2026-12-02): for a SINGLE-WRITER APPEND-only messages
table the monotone AUTOINCREMENT id IS the cursor. The watermark advances
only across ids this tick fully accounted for, so a row committed during
the tick's SELECT has an id strictly above the snapshot's max and is
picked up by the NEXT tick — read-your-commits by construction (proven in
tests/test_collector_reconcile.py, in-process dual connection).

Arm shapes and honest terminals (task-1-review Q4 is the baseline):
- Events are built with the importer's OWN machinery through the
  sanctioned registry bridge: ``spec.read`` (verbatim state.db rows),
  ``spec.canonicalize`` (db-native content — the R3 caps live in
  normalizers/hermes.py) and the R4 per-run seq ranking, mirrored here
  over ``spec.row_order`` (reference: importer.py:245-260; the 5-line
  loop is re-implemented rather than reaching into a backend private).
- event_ids are minted ONCE per (native row, content-fact hash) into a
  collector-side manifest persisted in the state file — the twin of the
  backend's import_manifest (ruling R1). Re-push of a settled row lands
  ``duplicate`` with zero rewrite, never ``id-conflict``: this is the
  importer door path for "the event already exists" (brief STEP 3) and
  what makes crash replays converge (mutation gate i: break watermark
  persistence -> every tick replays -> duplicate forever -> the
  quiescence assertion goes RED).
- Cross-arm dedup therefore MUST NOT and does not rely on event_id
  equality (the arms mint independently — review Q4): a slot the hooks
  arm settled is detected from the delivered LEDGER and skipped
  (rejected minimization); a slot taken by something the ledger never
  saw (a historical import of the same home, a dead-lettered overlap)
  lands ``rejected``/seq-conflict and dead-letters — the honest terminal,
  documented with counts in task-3-report. And a run the hooks arm is
  STILL streaming never gets its unended db snapshot pushed at all: the
  ledger's live-origin lines defer it for as long as the row is unended
  (F-R1 fix round — grace expiry must not steal the live arm's next
  tail slot).
- Wire provenance: batches POST ``origin="historical_import"`` under
  dataset ``reconcile`` (existing enum + R-H dataset grammar — zero
  contract change; these ARE replays of durable state, and ``live``
  stays reserved for the hooks arm), while every event carries
  ``metadata.origin = "reconcile"`` (F2: metadata is free-valued) so the
  dashboard shows provenance honestly. Mutation gate iii removes the
  marker and the provenance test goes RED.

Task 2's open concern closes here: after a successful drain + crash the
fresh mapper would re-occupy slots the store already holds (post-drain
dead-letter storm). ``seed_mapper_seq`` computes the db-side per-run high
water through the SAME R4 plan and reseeds the mapper past it — the run's
"db high-water mark" task-2-report named as T3 surface (F-4 adjacent).

Fail-open discipline: ``tick()`` never raises; a missing/unreadable db
degrades to ``{"degraded": "db-unreachable"}`` — the hooks-only
spool/dead-letter chain (T2) is untouched and stays honest. With the
plugin arm absent (reconcile_enabled=False) the v0.0.4.x importer-only
behavior is byte-identical.

# UNVERIFIED on-host (enumerated in task-3-report):
#   R1  a live Hermes keeps appending to the SAME state.db while the
#       collector runs — the sandbox snapshot proves layout, not cadence.
#   R2  sessions-row in-place UPDATE semantics (started_at -> ended_at at
#       finalize): handled via content-hash keys; the live UPDATE pattern
#       is a GX10 checklist item.
#   R3  zero-event message rows (system roles) have no on-wire raw-only
#       receipt (door: 400 empty batch; _raw_twins is not a wire field) —
#       settled past the cursor without a push (concern C4).
"""
import hashlib
import json
import logging
import os
import urllib.error
import urllib.request
from pathlib import Path

from argus.backend import runtimes_registry
from argus.events import new_event_id

from .config import CollectorConfig
from .skeleton import apply_tier
from .spool import Spool

_logger = logging.getLogger("argus.collector.reconciler")

__all__ = ["Reconciler", "RECONCILE_DATASET", "RUNNING_GRACE_TICKS"]

#: the reconcile arm's dataset id inside the raw_ref grammar (ruling R-H:
#: its own dataset — never 'live', never colliding with a history import).
RECONCILE_DATASET = "reconcile"

#: running (ended_at NULL, no end_reason) session rows are deferred this
#: many ticks before their snapshot is pushed as-is — the hooks arm owns
#: normal live runs; the grace only decides when the db copy STARTS
#: speaking up. It never authorises stealing the live arm's next slot:
#: past grace, an unended snapshot is STILL deferred for as long as the
#: delivered ledger shows ANY live-origin entry for the run its events
#: land in (F-R1 fix round — the tail rank of an unended status event
#: equals the live mapper's next seq, so pushing it while the hooks arm
#: streams dead-letters the next hook event). The rule is deterministic
#: and needs no clock: "recent live activity" == any live-origin ledger
#: line for the run, because the branch is only reachable while the
#: session is absent from the ended evidence (unfinalized row).
RUNNING_GRACE_TICKS = 2

#: the fields canonicalize actually consumes — the content snapshot hashes
#: THESE ONLY (bookkeeping columns like active/compacted must never
#: re-mint an event id).
_MSG_FACT_FIELDS = ("session_id", "role", "content", "tool_name",
                    "tool_call_id", "tool_calls", "timestamp")
_SESS_FACT_FIELDS = ("id", "parent_session_id", "started_at", "ended_at",
                     "end_reason", "model", "title")

#: lexicographically after every ISO-8601 UTC instant the db can hold —
#: the tail rank of an unended session's status event (see _rank_key).
_RANK_TAIL = "9999-12-31T23:59:59+00:00"


def _fact_hash(payload: dict, fields: tuple) -> str:
    picked = {f: payload.get(f) for f in fields}
    blob = json.dumps(picked, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def fact_sig(ev: dict) -> str:
    """The cross-arm FACT signature: kind + owning worker + payload fields,
    deliberately TIME-FREE (the arms stamp different occurred_at values for
    one fact: hook wall-clock vs row timestamp). This is the dual-arm dedup
    key — event_id equality MUST NOT be used (the arms mint independently,
    task-1-review Q4). Slot equality is NOT a tiebreak this layer applies:
    a fact the sig cannot bridge (payload drift) lands on the same
    (run_id, seq) slot and is rejected DOOR-SIDE as seq-conflict, which
    dead-letters as the visible terminal (reviewer boundary table,
    probes-t3/q4_*). Built ONLY from values both arms derive through the
    SAME excerpt helpers, so a live event and the db canonicalization of
    its row share a sig."""
    payload = ev.get("payload") or {}
    if ev.get("kind") == "run_status":
        # v0.0.8 T1 (owner ruling 1B, additive): the OPTIONAL `usage` rollup
        # is DB-side enrichment only — the untouched live hooks arm
        # (collector/mapper.py, no state.db handle at fire time) never
        # carries it. Excluding the key keeps the two arms' run_status sigs
        # bridged, so the reconcile arm's usage-bearing snapshot of a
        # settled live slot skips COVERED instead of stealing the slot into
        # a seq-conflict dead-letter. The exclusion is scoped to run_status
        # ONLY: any other payload drift still changes the sig.
        payload = {k: v for k, v in payload.items() if k != "usage"}
    trace = ev.get("trace") or {}
    picked = {"kind": ev.get("kind"),
              "worker": trace.get("worker_id") or trace.get("run_id"),
              "payload": {k: payload[k] for k in sorted(payload)}}
    return hashlib.sha256(json.dumps(picked, sort_keys=True, default=str)
                          .encode("utf-8")).hexdigest()[:20]


class Reconciler:
    """The 對帳臂: messages.id cursor + sessions enumeration, one door.

    ``post`` (test seam): callable(events, origin) -> (status, body);
    the default is the HTTP front door against config.base_url — the
    exact code POST /ingest runs (ruling R-G). ``ledger`` overrides the
    delivered-ledger file with an in-memory list of the same records.
    """

    def __init__(self, config: CollectorConfig | None = None, *,
                 home=None, post=None, spool=None, ledger=None):
        self.config = config or CollectorConfig()
        self.home = (Path(home).expanduser() if home is not None
                     else Path(self.config.hermes_home).expanduser())
        self.state_path = Path(self.config.reconcile_state_path)
        self.ledger_path = Path(self.config.ledger_path)
        self.spool = spool if spool is not None else Spool(
            self.config.spool_path,
            dead_letter_path=self.config.dead_letter_path,
            max_bytes=self.config.spool_max_bytes)
        try:
            self.spool.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass                                # tick stays fail-open
        self._ledger_override = ledger
        self._post = post or self._post_http
        self._spec = runtimes_registry.lookup("hermes")
        self._ticks = 0

    # ----------------------------------------------------------- state file

    def _load_state(self) -> dict:
        try:
            with open(self.state_path, "r", encoding="utf-8") as fh:
                st = json.load(fh)
            if not isinstance(st, dict):
                raise ValueError("not an object")
        except (OSError, ValueError):
            st = {}
        st.setdefault("msg_watermark", 0)
        st.setdefault("manifest", {})          # '<native_type>:<id>@<hash>' -> [ids]
        st.setdefault("session_seen", {})      # sid -> settled fact hash
        st.setdefault("running_since", {})     # sid -> first tick seen running
        st.setdefault("deferred", {"messages": []})
        return st

    def _save_state(self, st: dict) -> None:
        """Atomic rewrite (tmp + os.replace): a crash mid-save leaves the
        PREVIOUS watermark intact — at-least-once on the cursor side
        (replay lands duplicate, never a skip)."""
        tmp = self.state_path.with_name(self.state_path.name + ".tmp")
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(st, fh, sort_keys=True)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.state_path)

    # ------------------------------------------------------------- door

    def _post_http(self, events, origin):
        body = json.dumps({"events": events, "origin": origin}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.config.base_url}/ingest", data=body, method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout_s) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            _logger.warning("argus-collector reconcile: /ingest answered HTTP %s",
                            exc.code)
            return exc.code, None
        except Exception as exc:
            _logger.warning("argus-collector reconcile: /ingest unreachable (%s)",
                            type(exc).__name__)
            return 0, None

    # ------------------------------------------------------- ledger helpers

    def _ledger_records(self) -> list[dict]:
        if self._ledger_override is not None:
            return list(self._ledger_override)
        out = []
        try:
            with open(self.ledger_path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue     # torn ledger line: the cursor+manifest
                        # replay path still guards convergence (gap material
                        # for the chaos invariant, counted there).
                    if isinstance(rec, dict):
                        out.append(rec)
        except OSError:
            pass
        return out

    def _covered(self) -> tuple:
        """(sig Counter, live-arm run evidence) from the delivered ledger.
        sig = the primary cross-arm dedup key (fact-identical, time-free).
        The second value REPLACES the former covered-slot set, which was
        dead code (F-R4: computed, never consumed — the sig path fully
        subsumes slot-based skipping): now the set of run_ids the HOOKS
        arm has delivered to the door (any disposition — a live-origin
        line proves the arm streams or streamed that run), read by the
        F-R1 unended-snapshot defer rule below."""
        sigs: dict[str, int] = {}
        live_runs: set[str] = set()
        for r in self._ledger_records():
            disp = r.get("disposition")
            if disp not in ("accepted", "duplicate", "rejected"):
                continue
            s = r.get("sig")
            if s and disp in ("accepted", "duplicate"):
                sigs[s] = sigs.get(s, 0) + 1
            if r.get("origin") == "live" and r.get("run_id") is not None:
                live_runs.add(str(r["run_id"]))
        return sigs, live_runs

    def _inflight(self) -> tuple:
        """(sig Counter, slot set) for canonical events physically in the
        spool — not yet settled, so neither covered nor lost: the tick
        defers rather than racing the live arm."""
        try:
            batch = self.spool.events()
        except OSError:
            return {}, set()
        sigs: dict[str, int] = {}
        slots = set()
        for ev in batch:
            sigs[fact_sig(ev)] = sigs.get(fact_sig(ev), 0) + 1
            run = (ev.get("trace") or {}).get("run_id")
            if run is not None and isinstance(ev.get("seq"), int):
                slots.add((run, ev["seq"]))
        return sigs, slots

    # ---------------------------------------------------- plan builder (R4)

    def _plan(self, st: dict) -> list[tuple[dict, list[dict]]]:
        """Read every row, canonicalize, key the manifest by
        (native_type, native_id, fact-hash), fill the minted ids. Mirrors
        importer.py:155-173 with a COLLECTOR-side manifest. Mutates st.
        Returns [(raw, events)] with seq NOT yet assigned."""
        rows = list(self._spec.read(self.home, RECONCILE_DATASET))
        plan: list[tuple[dict, list[dict]]] = []
        all_events: list[tuple[dict, dict]] = []
        for raw in rows:
            payload = raw["payload"]
            native_type = self._spec.native_type_of(payload)
            events = self._spec.canonicalize(raw)
            fields = (_MSG_FACT_FIELDS if native_type == "message"
                      else _SESS_FACT_FIELDS)
            fhash = _fact_hash(payload, fields)
            key = f"{native_type}:{raw['native_id']}@{fhash}"
            ids = st["manifest"].setdefault(key, [])
            while len(ids) < max(len(events), 1):
                ids.append(new_event_id())
            raw["raw_id"] = f"raw://{RECONCILE_DATASET}/{ids[0]}"
            for i, ev in enumerate(events):
                ev["event_id"] = ids[i]
                ev["source"]["raw_ref"] = f"raw://{RECONCILE_DATASET}/{ids[0]}"
                meta = ev.get("metadata") or {}
                meta.update({
                    "origin": "reconcile",             # provenance marker (gate iii)
                    "leg": native_type,
                    "tier": self.config.tier,
                    "profile": self.config.profile,
                    "reconcile_key": key,
                })
                ev["metadata"] = meta
            # R-COL-1 tier seam on BOTH arms (T4): a skeleton-profile
            # reconciler MUST NOT smuggle db-side prose through the same
            # door the hooks arm skeletonized — and the fact-sig dedup
            # needs the two arms' payloads to agree (a full-tier db
            # message vs a skeleton-tier live message would never bridge).
            # full == identity here (mapper/skeleton.apply_tier).
            events = [apply_tier(e, self.config.tier) for e in events]
            raw["_key"] = key
            plan.append((raw, events))
            all_events.extend((raw, ev) for ev in events)
        self._assign_seq_r4(all_events)
        return plan

    def _rank_key(self, raw: dict, ev: dict):
        """R4 occurred key + THE T3 UNENDED-STATUS PIN: a run/worker status
        event of a session row with no end evidence ranks at the tail
        instead of collating at started_at (normalizers/hermes.py:345
        status_at = ended or started). WHY: the hooks arm fires that event
        at the END of the run, so the tail rank keeps arm slots aligned
        while the run is still open (the F-4/merge correctness hinge).
        On finalized data the rank is the importer's R4 EXACTLY (proven:
        test_reconciler_converges_on_sandbox_snapshot slot-for-slot)."""
        payload = raw["payload"]
        if (self._spec.native_type_of(payload) == "session"
                and ev["kind"] in ("run_status", "worker_status")
                and payload.get("ended_at") is None
                and payload.get("end_reason") in (None, "")):
            return _RANK_TAIL
        return ev["occurred_at"]

    def _chunks(self, batch):
        """Door caps (same rule as plugin_entry.Collector._chunks — one
        batch is one dataset, every event submitted exactly once)."""
        chunk, size = [], 256
        for e in batch:
            b = len(json.dumps(e, default=str).encode("utf-8")) + 1
            if chunk and (len(chunk) >= self.config.batch_max_events
                          or size + b > self.config.batch_max_bytes):
                yield chunk
                chunk, size = [], 256
            chunk.append(e)
            size += b
        if chunk:
            yield chunk

    def status(self) -> dict:
        """Getter for Collector.status() (T3 status wiring). Never raises."""
        try:
            st = self._load_state()
            return {"enabled": self.config.reconcile_enabled,
                    "msg_watermark": st["msg_watermark"],
                    "sessions_seen": len(st.get("session_seen", {})),
                    "deferred_messages": len(st["deferred"].get("messages", [])),
                    "manifest_rows": len(st["manifest"]),
                    "home": str(self.home)}
        except Exception as exc:
            return {"enabled": self.config.reconcile_enabled,
                    "error": type(exc).__name__}

    def _assign_seq_r4(self, all_events) -> None:
        """R4 (reference: importer.py:_assign_seq): per run, integers
        0..n-1 in (occurred_at, native row order, position in the row).
        The tiebreak is the SPEC's own row_order through the registry
        bridge — the 5-line loop is mirrored rather than reaching into a
        backend private. The occurred key carries the T3 unended-status
        pin (_rank_key); on finalized data this is byte-identical to R4."""
        by_run: dict[str, list] = {}
        for raw, ev in all_events:
            by_run.setdefault(ev["trace"]["run_id"], []).append((raw, ev))
        for evs in by_run.values():
            order = sorted(
                enumerate(evs),
                key=lambda pair: (self._rank_key(pair[1][0], pair[1][1]),
                                  self._spec.row_order(pair[1][0]), pair[0]))
            for seq, (_, (_raw, ev)) in enumerate(order):
                ev["seq"] = seq

    # --------------------------------------------------- seq high-water seed

    def seed_mapper_seq(self, mapper) -> dict:
        """Close task-2's post-drain-crash window: reseed the live
        mapper's per-run counters PAST the db-side R4 high water, so a
        fresh Collector continues each run's slots beyond what state.db
        (and therefore the store, via any arm) already occupies. Returns
        {run_id: next_seq}; never raises (fail-open)."""
        try:
            st = self._load_state()
            plan = self._plan(st)
            self._save_state(st)           # minted manifest ids must survive
                                           # (a tick that finds them absent
                                           # would re-mint and break replay)
            by_run: dict[str, int] = {}
            for raw, events in plan:
                for ev in events:
                    # UNENDED status events (tail rank) have NOT been (and
                    # will not be) emitted by the live arm yet — the run's
                    # next live slot must clear only the FINITE-ranked
                    # events, keeping arm seq == rank aligned while the
                    # run is open.
                    if self._rank_key(raw, ev) == _RANK_TAIL:
                        continue
                    run = ev["trace"]["run_id"]
                    if ev["seq"] + 1 > by_run.get(run, 0):
                        by_run[run] = ev["seq"] + 1
            for run, nxt in by_run.items():
                if nxt > mapper._seq.get(run, 0):
                    mapper._seq[run] = nxt
            return by_run
        except Exception as exc:
            _logger.warning("argus-collector reconcile: seq seed skipped (%s) "
                            "— post-drain overlap lands as dead-letters "
                            "(visible, count-reconciled)", type(exc).__name__)
            return {}

    # ------------------------------------------------------------- the tick

    def tick(self) -> dict:
        """One reconcile pass. NEVER raises (fail-open, Global Constraints).

        Returns {pushed, accepted, duplicate, rejected, dead_lettered,
        skipped_covered, deferred, rows_seen, degraded, disabled, error}.
        ``pushed`` counts events SUBMITTED to the door this tick (the
        invariant currency); dispositions sum to exactly that per tick
        whenever the door answered.
        """
        stats = {"pushed": 0, "accepted": 0, "duplicate": 0, "rejected": 0,
                 "dead_lettered": 0, "skipped_covered": 0, "deferred": 0,
                 "rows_seen": 0, "degraded": None, "disabled": False,
                 "error": None}
        if not self.config.reconcile_enabled:
            stats["disabled"] = True
            return stats
        try:
            self._tick_inner(stats)
        except Exception as exc:                # belt: nothing surfaces
            stats["error"] = type(exc).__name__
            _logger.warning("argus-collector reconcile: tick failed fail-open "
                            "(%s) — watermark unchanged, next tick retries",
                            type(exc).__name__)
        return stats

    def _tick_inner(self, stats: dict) -> None:
        self._ticks += 1
        if not (self.home / "state.db").is_file():
            stats["degraded"] = "db-unreachable"        # hooks-only mode
            return
        try:
            st = self._load_state()
            plan = self._plan(st)
            # WRITE-AHEAD: minted manifest ids hit the state file BEFORE
            # the first submission (same discipline as the spool) — a
            # SIGKILL between door-ACK and the final save must replay as
            # DUPLICATE (stable ids), never re-mint into seq-conflicts.
            # (The CURSOR still lands last: at-least-once on rows.)
            self._save_state(st)
        except Exception as exc:
            stats["degraded"] = "db-unreachable"
            _logger.warning("argus-collector reconcile: state.db unreadable "
                            "(%s) — degrading to hooks-only (spool chain "
                            "untouched)", type(exc).__name__)
            return
        stats["rows_seen"] = len(plan)

        covered_sigs, live_runs = self._covered()
        inflight_sigs, inflight_slots = self._inflight()
        deferred_msgs = set(st["deferred"].get("messages", []))

        to_push: list[dict] = []
        handled_msgs: set[int] = set()       # consumed message ids this tick
        sess_marked: dict[str, str] = {}     # sid -> hash settled this tick
        deferred_this_tick: set[int] = set()
        max_mid = st["msg_watermark"]
        deferred_count = 0

        for raw, events in plan:
            payload = raw["payload"]
            native_type = self._spec.native_type_of(payload)
            if native_type == "message":
                mid = int(payload["id"])
                max_mid = max(max_mid, mid)
                if mid <= st["msg_watermark"] and mid not in deferred_msgs:
                    continue
                ref = ("m", mid)
            else:
                sid = str(payload["id"])
                cur_hash = raw["_key"].rpartition("@")[2]
                if st["session_seen"].get(sid) == cur_hash:
                    continue                 # this state of the row is settled
                finalized = (payload.get("ended_at") is not None
                             or payload.get("end_reason") not in (None, ""))
                if not finalized:
                    since = st["running_since"].setdefault(sid, self._ticks)
                    if self._ticks - since < RUNNING_GRACE_TICKS:
                        deferred_count += 1   # still running: hooks arm owns it
                        continue
                    # F-R1 (grace-expiry slot poisoning): past grace, the
                    # unended snapshot is STILL deferred while the ledger
                    # shows ANY live-origin entry for the run these events
                    # land in. WHY this is the whole rule: this branch is
                    # only reachable while the session is absent from the
                    # ended evidence, so "live entries for the run" IS
                    # "the hooks arm streams this run" — and an unended
                    # status event's tail rank (_rank_key) equals exactly
                    # the live mapper's next seq slot: pushing it steals
                    # that slot and the next hook event dead-letters.
                    # Deferring loses nothing the arms cannot say better:
                    # the run's messages are already ledger-sig-covered,
                    # and the status fact arrives with the live arm's own
                    # on_session_end — or, if the row finalizes first, via
                    # this leg's finalize path (content-hash re-push).
                    # Only runs the hooks arm NEVER touched (the F-4
                    # gap-fill shape) still take the snapshot past grace.
                    if any((e.get("trace") or {}).get("run_id") in live_runs
                           for e in events):
                        deferred_count += 1
                        continue
                ref = ("s", sid)

            # FACT-SIG dedup (the dual-arm merge rule — event_id equality
            # MUST NOT be used, review Q4): a fact the hooks arm settled at
            # the door is in the ledger's sig multiset; consume one unit and
            # skip (importer-door semantics for "event exists" = no second
            # write, zero rejects). A sig the ledger never saw is pushed:
            # gap-fill, or a conflict that dead-letters as the honest
            # terminal (Q4 baseline — no retry storm: the cursor advances).
            sigs = [fact_sig(e) for e in events]
            if any(inflight_sigs.get(sg, 0) > 0 for sg in sigs) \
                    or any(sl in inflight_slots
                           for sl in (((e.get("trace") or {}).get("run_id"),
                                       e.get("seq")) for e in events)):
                # live arm in flight for this same fact/slot: defer, never
                # race — the event is NOT consumed, the cursor holds.
                if ref[0] == "m":
                    deferred_this_tick.add(ref[1])
                deferred_count += 1
                continue
            pending = []
            for e, sg in zip(events, sigs):
                if covered_sigs.get(sg, 0) > 0:
                    covered_sigs[sg] -= 1
                    stats["skipped_covered"] += 1
                else:
                    pending.append(e)
            to_push.extend(pending)
            if ref[0] == "m":
                handled_msgs.add(ref[1])
            else:
                st["session_seen"][ref[1]] = cur_hash
                sess_marked[ref[1]] = cur_hash
                st["running_since"].pop(ref[1], None)

        # ---- push (chunked under the door caps, one dataset per batch)
        transport_failed = False
        if to_push:
            stats["pushed"] = len(to_push)
            answered_ids: set = set()
            for chunk in self._chunks(to_push):
                status, body = self._post(chunk, "historical_import")
                if status == 200 and body is not None:
                    by_id = {e["event_id"]: e for e in chunk}
                    answered_ids.update(by_id)
                    for res in body.get("results", []):
                        disp = res.get("disposition")
                        if disp in ("accepted", "duplicate", "rejected"):
                            stats[disp] += 1
                        if disp == "rejected":
                            ev = by_id.get(res.get("event_id"))
                            if ev is not None and self.spool.dead_letter(
                                    ev, f"reconcile-{res.get('reason', 'rejected')}"):
                                stats["dead_lettered"] += 1
                else:
                    transport_failed = True
                    break
            if transport_failed:
                # Rows submitted in a chunk the door never answered stay
                # UNCONSUMED: the next tick replays them and the manifest
                # makes the replay a duplicate — never a skip, never a
                # re-mint. Chunks that DID get a 200 keep their marks;
                # ledger-skipped rows were never submitted and keep theirs.
                submitted = {e["event_id"] for e in to_push}
                for raw, events in plan:
                    ids = {e.get("event_id") for e in events}
                    if not (ids & submitted) or (ids and ids <= answered_ids):
                        continue
                    payload = raw["payload"]
                    if self._spec.native_type_of(payload) == "message":
                        handled_msgs.discard(int(payload["id"]))
                        deferred_this_tick.add(int(payload["id"]))
                    else:
                        sid = str(payload["id"])
                        if sid in sess_marked:
                            st["session_seen"].pop(sid, None)
                            st["running_since"][sid] = self._ticks

        # ---- cursor frontier + deferred set (contiguous-advance rule)
        frontier = st["msg_watermark"]
        while (frontier + 1) in handled_msgs:
            frontier += 1
        carry = {m for m in deferred_msgs if m > frontier}
        st["deferred"] = {"messages": sorted(deferred_this_tick | carry)}
        stats["deferred"] = len(st["deferred"]["messages"]) + deferred_count
        st["msg_watermark"] = frontier
        self._save_state(st)


# --------------------------------------------------------------------------
# delivery ledger writer (used by Collector.pump — plugin_entry wiring).
# One JSON line per settled event: {event_id, run_id, seq, disposition,
# origin, occurred_at}. Appended OUTSIDE the critical lock-free path? No:
# pump calls it after the settle-write; failure is a WARNING, never a raise
# (fail-open) — a lost ledger line only re-opens a slot-skip for one row,
# and the seq-conflict dead-letter path keeps that outcome visible.
# --------------------------------------------------------------------------

def append_ledger(path: Path | str, events, results, origin: str, *,
                  trigger: int | None = None,
                  closed_tail: int | None = None) -> int:
    """Record pump/door outcomes; returns the number of lines written
    (0 + a warning on any failure). The line carries ``kind`` so the
    C2 compaction can classify runs closed/OPEN without re-reading any
    db (an accepted live run_status line IS the end-of-run fact)."""
    by_id = {e.get("event_id"): e for e in events if isinstance(e, dict)}
    n = 0
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as fh:
            for res in results or []:
                ev = by_id.get(res.get("event_id"))
                if ev is None or res.get("disposition") not in (
                        "accepted", "duplicate", "rejected"):
                    continue
                trace = ev.get("trace") or {}
                fh.write(json.dumps({
                    "event_id": res.get("event_id"),
                    "run_id": trace.get("run_id"),
                    "seq": ev.get("seq"),
                    "kind": ev.get("kind"),
                    "disposition": res.get("disposition"),
                    "sig": fact_sig(ev),           # T3 cross-arm dedup key
                    "origin": origin,
                    "at": _now(),
                }, sort_keys=True) + "\n")
                n += 1
            fh.flush()
            os.fsync(fh.fileno())
    except OSError as exc:
        _logger.warning("argus-collector: delivery-ledger write failed (%s) — "
                        "reconcile falls back to cursor+manifest replay",
                        type(exc).__name__)
        return n
    # C2 (task-3-report concerns): bounded growth. Cheap line count first;
    # the rewrite only happens past the trigger. Fail-open: a compaction
    # surprise leaves the file EXACTLY as the append left it (growth is a
    # cost ceiling, never a correctness path).
    try:
        compact_ledger(p, trigger=trigger, closed_tail=closed_tail)
    except Exception as exc:
        _logger.warning("argus-collector: ledger compaction skipped (%s)",
                        type(exc).__name__)
    return n


def _run_closed(rec: dict) -> bool:
    """The run-CLOSED fact on a single ledger line: the hooks arm's own
    END-OF-RUN event settled ACCEPTED (origin live — a reconcile-side
    run_status mirrors the db row, it does not prove an arm that
    STREAMED then ENDED; only live-origin lines ever feed the F-R1
    defer, so only they may close a run)."""
    return (rec.get("origin") == "live"
            and rec.get("kind") == "run_status"
            and rec.get("disposition") == "accepted")


def trim_ledger(records, *, closed_tail: int = 8) -> list[dict]:
    """The C2 bounded rule, deterministic and order-preserving (pure over
    the record list; ``compact_ledger`` is the file face):

    * a run is CLOSED once its lines contain an accepted live run_status
      (_run_closed); its LAST ``closed_tail`` lines survive, older ones
      drop;
    * an OPEN run — still streaming, or never ended — keeps EVERY line.
      This is the no-lost-truth half: the F-R1 defer reads only
      live-origin evidence for the run, and trimming an open run's line
      would silently re-open the grace-poison window (mutation gate ii).

    Why closing on run_status is SOUND for coverage the ledger also
    serves (cross-arm sig skipping): after a run ends, its db rows are
    settled by the CURSOR + manifest + session-hash legs regardless of
    what the ledger keeps — the ledger is the minimize-rejected
    accelerator (task-3-report C2's own analysis), and a closed run's
    tail still holds the run_status sig itself (the line is by
    construction in the tail — the classification is a fixed point).
    """
    if closed_tail < 1:
        closed_tail = 1
    by_run: dict = {}
    for i, r in enumerate(records):
        by_run.setdefault(r.get("run_id"), []).append(i)
    drop: set[int] = set()
    for idxs in by_run.values():
        if any(_run_closed(records[i]) for i in idxs):
            drop.update(idxs[:-closed_tail])
    return [r for i, r in enumerate(records) if i not in drop]


def compact_ledger(path: Path | str, *, trigger: int | None = None,
                   closed_tail: int | None = None) -> int:
    """File face of trim_ledger: read, decide, atomically rewrite ONLY
    when the file exceeds ``trigger`` settled lines. Torn lines are
    dropped by the rewrite (same repair-on-open policy as the spool — a
    lost line only re-opens one sig skip, cursor+manifest replay still
    guards convergence). Returns the number of lines dropped (0 == no
    rewrite); raises nothing that matters (callers fail-open)."""
    trig = LEDGER_COMPACT_TRIGGER_LINES if trigger is None else int(trigger)
    tail = LEDGER_CLOSED_TAIL_LINES if closed_tail is None else int(closed_tail)
    p = Path(path)
    try:
        with open(p, "r", encoding="utf-8") as fh:
            raw_lines = fh.read().splitlines()
    except OSError:
        return 0
    if len(raw_lines) <= trig:
        return 0
    records = []
    for ln in raw_lines:
        ln = ln.strip()
        if not ln:
            continue
        try:
            rec = json.loads(ln)
        except ValueError:
            continue
        if isinstance(rec, dict):
            records.append(rec)
    kept = trim_ledger(records, closed_tail=tail)
    tmp = p.with_name(p.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        for rec in kept:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, p)
    dropped = len(raw_lines) - len(kept)
    if dropped > 0:
        _logger.info("argus-collector: delivered ledger compacted — %d line(s) "
                     "dropped (closed-run tails, %d kept; open runs untouched)",
                     dropped, tail)
    return dropped


#: module defaults mirror config defaults (config owns the knob).
LEDGER_COMPACT_TRIGGER_LINES = 5000
LEDGER_CLOSED_TAIL_LINES = 8


def _now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

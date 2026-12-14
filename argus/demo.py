"""Argus v0.0.10.3 — demo corpus generator (PURE profile-driven, 12/12
full-cut architecture).

``python -m argus.demo seed [DIR] [--store PATH] [--count N] [--seed S]``
synthesizes a deterministic FACTS-ONLY corpus and imports it through the
ONE door: ``argus.backend.ingest.ingest_events`` (the POST /ingest
semantics made callable — the historical importer is CUT; there is no
second door). Every canonical event rides the door's private
``_raw_twins`` key — the caller's verbatim source rows — so every
event's provenance (``source.raw_ref`` → raw row) unfolds to a verbatim
row of the generated corpus file on disk. That is the honesty chain the
brief demands: a demo run looks exactly like an ingested one, AND is
provably synthetic (dataset id ``demo:<seed>``, banner driven by /stats
``synthetic_datasets``; the probe grammar is anchored ^demo:, never a
substring).

The corpus is PURE PROFILE-DRIVEN (Roy 12/11 §23-A3: "no longer care
which methodology it is — just render the workflow per the profile
definition"):

  * ``seed`` ALSO installs the demo declaration (``DEMO_PROFILE_TOML`` —
    a v2 meta+workflow profile: the workflow graph + view_hints rows)
    through the E1 carrier door (``profile_files.import_profile_file`` →
    ``$ARGUS_DATA/profiles/<id>.toml``). The read model then projects the
    declared faces (profile_meta + steps.graph +
    steps.reserved_groups) onto EVERY run's detail — every run renders
    from the declared profile; no identification, no registry, no
    fakeflow.
  * the FOUR statuses (done/failed/running/unknown) are presented via
    OBSERVATION CONDITIONS — run_status facts the source stated, and the
    honest absence of one (unknown is never defaulted to done) — never
    via identification buckets (those faces are CUT).
  * Task 6 (demo-fix, Roy 12/13): the demo is a LEGITIMATE showcase —
    every run's stream DECLARES one ``profile_bound`` event
    (payload.profile_id = the declaration's meta.id, ``DEMO_PROFILE_ID``).
    ``seed`` installs the declaration through the E1 carrier door BEFORE
    the corpus rides the ONE door, and every run renders from it — so
    the binding is STATED BY THE SOURCE, never fabricated store-side
    (iron law points the other way: a profile-less run never gets a
    bind). The seeded run list stays ALIVE under full-mask.

Corpus shapes (templates cycle over `count` runs; SIX templates — the
default count=10 hits the first four twice and unknown/rework once
each, so all four buckets are reachable):

  * done-full  — run_started → a delegated worker child walks its stream
                 (worker_spawned / tool_call / tool_result /
                 worker_status) while the main stream does its own tool
                 pairs; the run closes with a usage-carrying done fact
                 (the tokens twin law).
  * done-quick — a short run: one tool pair → run_status done.
  * failed     — a failing tool result → run_status failed; a delegated
                 child OBSERVES verify as failed (its worker_status),
                 so the declared rework edge (verify→implement,
                 rollback) renders ACTIVE on the graph face.
  * running    — an open run: run_status running (NOT terminal — the
                 duration denominator excludes it, never estimated).
  * unknown    — the transcript-pruned shape: run_started + a leftover
                 message, NO run_status fact → status unknown (iron law
                 1: never defaulted; also excluded from duration).
  * rework     — the rework loop: the verify gate is observed THREE
                 times (verify → failed → implement re-run → verify →
                 failed → implement re-run → verify passes → run done),
                 so the rework count for this run = 2 (the count law:
                 observed gate markers − 1, argus/tasks.count_reworks).
                 ASSUMPTION: the executor re-emits the verify marker on
                 re-runs — pending verification on a real executor.

Determinism: everything derives from ``--seed S`` (default 42) via
``random.Random(S)`` — run starts spread over a 30-day window anchored
at the fixed demo epoch (_ANCHOR_START), and event ids are
deterministically minted UUIDv7s — so two ``seed`` runs with the same
arguments produce BYTE-IDENTICAL events: a re-import under the same
dataset ids lands all-duplicate with the stats unchanged (no manifest
machinery needed; the importer's ledger left with the cut).

Store resolution mirrors the backend factory (``build_app``): $ARGUS_DB
(default ~/.argus/argus.db) for the db, $ARGUS_DATA (default ~/.argus)
for the declared-profile dir — the seeded store IS the served store.

NO AUTO-SEED (AMENDMENT, Roy 12/02, binding): nothing in app/ or boot
imports this module; the product never seeds itself. Seeding is a manual
operator command — screenshots shown to Roy are taken on a demo-seeded
store, and the empty-db state keeps its own honest control shot.
"""
import argparse
import json
import os
import random
import shutil
import sys
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .backend.ingest import ingest_events
from .backend.profile_files import import_profile_file
from .backend.query import SYNTHETIC_DATASET_PREFIX, stats_view
from .backend.storage import Store

__all__ = ["build_corpus", "seed", "verify", "main", "resolve_store",
           "resolve_data_dir", "format_stats_table", "DEFAULT_SEED",
           "DEFAULT_COUNT", "DEMO_PROFILE_ID", "DEMO_PROFILE_TOML"]

#: brief default: fixed seed argument for the timestamp spread
DEFAULT_SEED = 42
#: default number of runs (6 templates => full status coverage from
#: count >= 5; count=10 => the first four templates twice, unknown +
#: rework once each)
DEFAULT_COUNT = 10

#: 30-day spread window (design §4: timestamps spread over 30 days), fixed anchor so the
#: corpus is deterministic across invocations (see module docstring).
_ANCHOR_START = datetime(2026, 11, 1, tzinfo=timezone.utc)
_SPAN = timedelta(days=30)

MODELS = ("claude-opus-4-1", "qwen3.8-flash-next", "gpt-5.2-cod")

#: the source runtime id the corpus simulates (an open string on the cut
#: architecture — no registry validates it; continuity with the real
#: hermes-shaped sources the backend was built against).
RUNTIME = "hermes"

#: the demo declaration's profile id (kebab-string, ADR-0003 domain).
DEMO_PROFILE_ID = "demo-delivery"

#: the demo declaration — a legal v2 profile (meta + workflow ONLY):
#: the workflow graph (nodes/edges, lint laws L1–L10) + the activated
#: view_hints rows (§4a closed vocabulary). verify IS a gate (check_ref
#: resolves to the workflow.checks rows — check family minimally
#: restored, Roy ruling); the on=fail rollback edge = rework structure
#: (L4: only a gate holds rollback authority). Seeded through the
#: E1 carrier door so the read model projects it onto every run. Roy
#: 12/11 §23-A3: "no longer care which methodology it is — just render
#: the workflow per the profile definition".
DEMO_PROFILE_TOML = """\
# Demo delivery Profile — the demo corpus's declared workflow
# (Profile-Spec v2: meta + workflow ONLY). Seeded by
# `python -m argus.demo seed` through the E1 carrier door
# (import_profile_file) so every run's wire detail carries the declared
# faces (profile_meta + steps.graph + steps.reserved_groups).
[meta]
version = 2
id = "demo-delivery"
stability = "stable"
display_name = "Demo Delivery"
description = "declarative delivery workflow: design → implement → verify; the presentation reads only this declaration."
view_hints = [{ lane_by = "worker", layout = "dag", tone = "ok-first", emphasize = ["implement", "verify"] }]
reserved_groups = ["bootstrap", "meta"]

[meta.provenance]
generated_by = "human-authored"

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"
purpose = "polish the requirement into an executable form"

[[workflow.nodes]]
id = "implement"
label = "Implement"
done_when = ["artifact:ledger"]

[[workflow.nodes]]
id = "verify"
label = "Verify"
kind = "gate"
check_ref = ["check:verify-green"]
purpose = "only a green gate counts as done"

[[workflow.nodes]]
id = "complete"
label = "Complete"

[[workflow.edges]]
from = "design"
to = "implement"
kind = "sequential"

[[workflow.edges]]
from = "implement"
to = "verify"
kind = "sequential"

[[workflow.edges]]
from = "verify"
to = "complete"
kind = "sequential"
on = "pass"

[[workflow.edges]]
from = "verify"
to = "implement"
kind = "rollback"
on = "fail"

[[workflow.checks]]
id = "verify-green"
statement = "only a green gate counts as done"

[[workflow.artifacts]]
id = "ledger"
node = "implement"
requiredness = "required"
carries = { kind = "event", ref = "task-complete" }

[workflow.completion]
requires = ["artifact:ledger"]
note = "complete once the ledger is written"
"""

# ---------------------------------------------------------------- corpus gen
# Each template: fn(rng, t0, run_id, child_id) -> run dict. Event rows are
# (offset, kind, payload, is_child) tuples; offset "END" rides the run's
# rng-drawn duration (the terminal fact). Offsets are non-decreasing along
# seq, all fixed offsets < the template's minimum duration.


def _tpl_done_full(rng, t0, run_id, child_id):
    """The COMPLETE shape: a delegated worker child walks its stream while
    the main stream does its own tool pairs; closes with a usage-carrying
    done fact (the tokens twin law: one usage contribution per run).
    The child's stream also STATES the declared phases (design ->
    implement -> verify as stage_marker plan_task events): the tasks
    projection surfaces them as marker tasks whose status rides the
    child's own worker_status fact — the workflow zone's observation
    join binds real stated facts, never interpretation."""
    dur = rng.uniform(45 * 60, 3 * 3600)
    return {"t0": t0, "run_id": run_id, "child_id": child_id, "dur": dur,
            "events": [
                (0, "run_started",
                 {"title": "Refactor the import pipeline (full-workflow delivery)", "model": MODELS[0]},
                 False),
                (10, "worker_spawned",
                 {"goal_excerpt": "run the subtask through the whole delivery pipeline",
                  "model": MODELS[1]}, True),
                (20, "tool_call",
                 {"name": "terminal", "args_excerpt": "pytest tests/"},
                 True),
                (25, "tool_result", {"name": "terminal", "ok": True}, True),
                (30, "stage_marker",
                 {"stage_name": "design", "stage_kind": "plan_task"}, True),
                (40, "stage_marker",
                 {"stage_name": "implement", "stage_kind": "plan_task"},
                 True),
                (50, "stage_marker",
                 {"stage_name": "verify", "stage_kind": "plan_task"}, True),
                (300, "worker_status", {"status": "done"}, True),
                (400, "tool_call",
                 {"name": "read_file",
                  "args_excerpt": "argus/backend/query.py"}, False),
                (405, "tool_result", {"name": "read_file", "ok": True},
                 False),
                (410, "message",
                 {"role": "assistant", "text": "Full workflow done; delivery complete."},
                 False),
                ("END", "run_status",
                 {"status": "done",
                  "usage": {"input_tokens": 1500, "output_tokens": 420,
                            "estimated_cost_usd": 0.25}}, False),
            ]}


def _tpl_done_quick(rng, t0, run_id, child_id):
    dur = rng.uniform(8 * 60, 50 * 60)
    return {"t0": t0, "run_id": run_id, "child_id": child_id, "dur": dur,
            "events": [
                (0, "run_started",
                 {"title": "Spike: stats endpoint feasibility", "model": MODELS[1]},
                 False),
                (30, "tool_call",
                 {"name": "patch", "args_excerpt": "web/src/api.ts"},
                 False),
                (35, "tool_result", {"name": "patch", "ok": True}, False),
                (45, "message",
                 {"role": "assistant", "text": "Spike done; conclusion attached in the report."},
                 False),
                ("END", "run_status", {"status": "done"}, False),
            ]}


def _tpl_failed(rng, t0, run_id, child_id):
    """The failing observation: a tool result that says failed, then the
    run's own terminal failed fact (end_reason rides nothing — the fact
    plane carries status only). The main stream STATES design +
    implement as plan_task markers before the deploy attempt; the
    markers ride no worker stream, so their task status stays unknown
    (the failed run_status is a RUN fact, never folded into a task).
    A delegated child re-walks the gates: it STATES verify as a
    plan_task marker, and its own stream's worker_status says failed —
    the verify stage is OBSERVED failed, so the declared rework edge
    (verify→implement, rollback) renders ACTIVE on the graph face."""
    dur = rng.uniform(5 * 60, 70 * 60)
    return {"t0": t0, "run_id": run_id, "child_id": child_id, "dur": dur,
            "events": [
                (0, "run_started",
                 {"title": "Deploy scripts onto CI (failed, aborted)", "model": MODELS[2]},
                 False),
                (10, "stage_marker",
                 {"stage_name": "design", "stage_kind": "plan_task"},
                 False),
                (20, "stage_marker",
                 {"stage_name": "implement", "stage_kind": "plan_task"},
                 False),
                (25, "worker_spawned",
                 {"goal_excerpt": "re-run the verification gate", "model": MODELS[1]},
                 True),
                (30, "stage_marker",
                 {"stage_name": "verify", "stage_kind": "plan_task"}, True),
                (40, "worker_status", {"status": "failed"}, True),
                (50, "tool_call",
                 {"name": "terminal", "args_excerpt": "deploy.sh --prod"},
                 False),
                (55, "tool_result", {"name": "terminal", "ok": False},
                 False),
                (65, "message",
                 {"role": "assistant", "text": "Deployer offline; pausing for now."},
                 False),
                ("END", "run_status", {"status": "failed"}, False),
            ]}


def _tpl_running(rng, t0, run_id, child_id):
    """The open run: run_status running is NOT a terminal end — the
    duration denominator excludes it, never estimated (honesty carry).
    The main stream states ONE phase (design) so far — implement and
    verify stay NOT observed (the run never said; absence is stated)."""
    dur = rng.uniform(6 * 60, 90 * 60)
    return {"t0": t0, "run_id": run_id, "child_id": child_id, "dur": dur,
            "events": [
                (0, "run_started",
                 {"title": "WIP: Tailwind v4 upgrade", "model": MODELS[0]},
                 False),
                (10, "stage_marker",
                 {"stage_name": "design", "stage_kind": "plan_task"},
                 False),
                (30, "tool_call",
                 {"name": "write_file",
                  "args_excerpt": "web/tailwind.config.ts"}, False),
                (35, "tool_result", {"name": "write_file", "ok": True},
                 False),
                (45, "message",
                 {"role": "assistant",
                  "text": "Working through the breaking-change list first..."}, False),
                ("END", "run_status", {"status": "running"}, False),
            ]}


def _tpl_unknown(rng, t0, run_id, child_id):
    """The transcript-pruned shape: the run started and a message
    survived, but NO run_status fact exists -> status unknown (iron law
    1: never defaulted to done; no terminal end -> duration-excluded)."""
    dur = rng.uniform(3 * 60, 25 * 60)
    return {"t0": t0, "run_id": run_id, "child_id": child_id, "dur": dur,
            "events": [
                (0, "run_started",
                 {"title": "(transcript-pruned historical run)",
                  "model": MODELS[2]}, False),
                (60, "message",
                 {"role": "assistant",
                  "text": "(historical transcript pruned; no status events)"}, False),
            ]}


def _tpl_rework(rng, t0, run_id, child_id):
    """The rework loop: the verify gate is OBSERVED MULTIPLE times —
    the rework condition (the declared rollback edge verify->implement,
    kind=rollback) fires, the run walks back through implement, and
    verify is re-stated.

    ASSUMPTION: the executor re-emits the verify marker on re-runs —
    pending verification on a real executor.
    (ASSUMPTION, binding for this template: the executor RE-EMITS the
    verify plan_task marker on each rework pass. The count law keys on
    this re-emission — if a real executor merged re-runs into ONE
    marker, this run would under-report; the honest-absence shape then
    applies, never a fake number.)

    Shape: the main stream states design + implement; a delegated child
    walks verify -> (worker_status failed) -> implement re-run (main
    stream patch work) -> verify again -> (failed) -> implement re-run
    -> verify (passes, worker_status done); the run closes with
    run_status done. The verify plan_task stage_marker appears EXACTLY
    3 times in this run, so the rework count (count_reworks law:
    observed gate markers - 1) = 2."""
    dur = rng.uniform(25 * 60, 80 * 60)
    return {"t0": t0, "run_id": run_id, "child_id": child_id, "dur": dur,
            "events": [
                (0, "run_started",
                 {"title": "Verification gate re-run loop (rework)",
                  "model": MODELS[0]}, False),
                (10, "stage_marker",
                 {"stage_name": "design", "stage_kind": "plan_task"},
                 False),
                (20, "stage_marker",
                 {"stage_name": "implement", "stage_kind": "plan_task"},
                 False),
                (25, "worker_spawned",
                 {"goal_excerpt": "run the green gate; if not green, bounce back to implementation",
                  "model": MODELS[1]}, True),
                # verify pass 1 — the gate fires and says failed
                (30, "stage_marker",
                 {"stage_name": "verify", "stage_kind": "plan_task"}, True),
                (105, "worker_status", {"status": "failed"}, True),
                # implement re-run 1 — the main stream does the fix work
                (125, "tool_call",
                 {"name": "patch", "args_excerpt": "patch the core per the verification report"},
                 False),
                (130, "tool_result", {"name": "patch", "ok": True}, False),
                # verify pass 2 — the re-emitted marker, failed again
                (150, "stage_marker",
                 {"stage_name": "verify", "stage_kind": "plan_task"}, True),
                (225, "worker_status", {"status": "failed"}, True),
                # implement re-run 2
                (245, "tool_call",
                 {"name": "patch", "args_excerpt": "second-round patch"}, False),
                (250, "tool_result", {"name": "patch", "ok": True}, False),
                # verify pass 3 — the re-emitted marker, passes
                (270, "stage_marker",
                 {"stage_name": "verify", "stage_kind": "plan_task"}, True),
                (315, "worker_status", {"status": "done"}, True),
                (330, "message",
                 {"role": "assistant",
                  "text": "Three rounds done; green gate passed; delivery complete."}, False),
                ("END", "run_status", {"status": "done"}, False),
            ]}


TEMPLATES = [_tpl_done_full, _tpl_done_quick, _tpl_failed, _tpl_running,
             _tpl_unknown, _tpl_rework]

#: UUIDv7 mint base (the fixed demo epoch, ms) — deterministic ids keep
#: the re-import path all-duplicate without any ledger machinery.
_UUID_MS_BASE = int(_ANCHOR_START.timestamp() * 1000)


def _mint_event_ids(n: int, rng: random.Random) -> list:
    """n deterministic UUIDv7s (RFC 9562 layout: 48-bit unix_ts_ms |
    ver=7 | 12-bit sub-sequence | var=10 | rng-drawn 62-bit rand_b).
    Same (seed, count) -> byte-identical ids; the ms base bumps once per
    4096 ids so the 12-bit sub-sequence never overflows into the version
    nibble. The draw order is fixed (starts -> durations -> ids), so the
    whole corpus is a pure function of the seed."""
    ids = []
    for i in range(n):
        ms = _UUID_MS_BASE + (i >> 12)
        value = ((ms << 80) | (0x7 << 76) | ((i & 0xFFF) << 64)
                 | (0b10 << 62) | rng.getrandbits(62))
        ids.append(str(uuid.UUID(int=value)))
    return ids


def build_corpus(path: Path, dataset_id: str,
                 seed_value: int = DEFAULT_SEED,
                 count: int = DEFAULT_COUNT) -> Path:
    """Synthesize the corpus file at `path` (canonical events + their
    verbatim raw twin rows); returns the path. The seed command re-reads
    THIS file and walks it through the door — nothing is passed
    in-memory (the generator owns its corpus file, honest provenance)."""
    rng = random.Random(seed_value)
    span_s = (_SPAN - timedelta(hours=2)).total_seconds()
    starts = sorted(rng.uniform(0, span_s) for _ in range(count))
    runs = []
    for i, off in enumerate(starts):
        t0 = _ANCHOR_START + timedelta(seconds=off)
        run_id = f"demo-{seed_value}-r{i + 1:02d}"
        tpl = TEMPLATES[i % len(TEMPLATES)]
        runs.append(tpl(rng, t0, run_id, f"{run_id}-c1"))
    # Task 6 (demo-fix, Roy 12/13): the binding is DECLARED BY THE SOURCE.
    # seed() installs the declaration through the E1 carrier door BEFORE
    # the corpus rides the ONE door, and EVERY run renders from it — so
    # each run's stream declares EXACTLY ONE ``profile_bound`` event
    # naming the declaration's meta.id (``DEMO_PROFILE_ID``, pinned
    # equal to the TOML's meta.id by
    # test_declared_profile_toml_passes_the_validate_door). The row
    # rides the corpus file with its verbatim raw twin (the provenance
    # chain unfolds unchanged) and the door records the binding only
    # when the event is ACCEPTED. Iron law points the OTHER way: a run
    # without the declaration never gets a bind — here every run HAS
    # the declaration, so stating it is honest, never fabrication.
    for r in runs:
        r["events"].append(("END", "profile_bound",
                            {"profile_id": DEMO_PROFILE_ID}, False))
    n_events = sum(len(r["events"]) for r in runs)
    ids = _mint_event_ids(n_events, rng)
    events: list = []
    twins: list = []
    idx = 0
    for r in runs:
        for seq, (off, kind, payload, child) in enumerate(r["events"]):
            eid = ids[idx]
            idx += 1
            seconds = r["dur"] if off == "END" else off
            occurred = (r["t0"] + timedelta(seconds=seconds)) \
                .astimezone(timezone.utc).isoformat()
            sid = r["child_id"] if child else r["run_id"]
            trace = {"run_id": r["run_id"]}
            if child:
                # the ONE deterministic containment source (tasks.py §0):
                # the session-FK carrier rides trace.parent_worker_id.
                trace = {"run_id": r["run_id"],
                         "worker_id": r["child_id"],
                         "parent_worker_id": r["run_id"]}
            ref = f"raw://{dataset_id}/{eid}"
            events.append({
                "event_id": eid, "occurred_at": occurred,
                "source": {"runtime": RUNTIME, "native_id": sid,
                           "native_type": "message", "raw_ref": ref},
                "trace": trace, "seq": seq, "kind": kind,
                "payload": payload,
            })
            # the door's private-key shape: {"ref": raw_id, "raw": row}
            twins.append({"ref": ref, "raw": {
                "raw_id": ref, "received_at": occurred,
                "dataset_id": dataset_id, "runtime": RUNTIME,
                "native_id": sid,
                "payload": {"synthesized_by": "argus.demo",
                            "run_id": r["run_id"], "seq": seq,
                            "kind": kind, "payload": payload},
            }})
    doc = {"generated_by": "argus.demo", "dataset_id": dataset_id,
           "seed": seed_value, "count": count,
           "anchor": _ANCHOR_START.isoformat(),
           "events": events, "raw_rows": twins}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    return path


# ------------------------------------------------------------- store paths

def resolve_store(arg: str | Path | None) -> Path:
    """The backend factory's own rule (build_app): a directory (or
    extension-less path) gets `argus.db` inside; default $ARGUS_DB else
    ~/.argus/argus.db — the seeded store IS the served store."""
    if arg is None:
        arg = os.environ.get("ARGUS_DB") \
            or str(Path.home() / ".argus" / "argus.db")
    p = Path(arg).expanduser()
    if p.is_dir() or not p.suffix:
        p = p / "argus.db"
    return p


def resolve_data_dir(data_dir=None) -> Path:
    """Where the declared profile TOMLs live: $ARGUS_DATA, default
    ~/.argus (build_app's own default) — the read model's carrier dir."""
    if data_dir is not None:
        return Path(data_dir)
    return Path(os.environ.get("ARGUS_DATA")
                or str(Path.home() / ".argus"))


# -------------------------------------------------------------- the seed

#: chunk size under the door's MAX_EVENTS=500 cap with margin.
_CHUNK = 400


def _ingest_corpus(store: Store, corpus_path: Path) -> dict:
    """Read the generated corpus file back and walk it through the ONE
    door (ingest_events + the private _raw_twins key). Raises if the
    door refuses — a demo corpus must land whole or not at all."""
    doc = json.loads(Path(corpus_path).read_text(encoding="utf-8"))
    events, twins = doc["events"], doc["raw_rows"]
    tally = {"accepted": 0, "duplicate": 0, "rejected": 0}
    for i in range(0, len(events), _CHUNK):
        status, body = ingest_events(store, {
            "events": events[i:i + _CHUNK],
            "origin": "historical_import",
            "_raw_twins": twins[i:i + _CHUNK],
        })
        if status != 200:
            raise RuntimeError(
                f"the ingest door refused the demo corpus: {body}")
        for res in body["results"]:
            tally[res["disposition"]] += 1
    return tally


def seed(store_arg: str | Path | None = None, *,
         seed_value: int = DEFAULT_SEED, count: int = DEFAULT_COUNT,
         data_dir=None) -> dict:
    """Generate + import the demo corpus through the ONE door, and
    install the declared profile through the E1 carrier door. The
    corpus DECLARES one ``profile_bound`` event per run (Task 6,
    demo-fix: the declaration is installed BEFORE the corpus rides the
    door, and every run renders from it), so the seeded runs are BOUND
    — the full-mask read plane shows a live showcase. Returns an
    honest summary (dataset id, door dispositions, generated paths)."""
    db_path = resolve_store(store_arg)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    demo_dir = db_path.parent / "demo"
    dataset = f"{SYNTHETIC_DATASET_PREFIX}{seed_value}"
    corpus_path = build_corpus(demo_dir / "corpus.json", dataset,
                               seed_value, count)
    # The declaration: written as the source file (verbatim bytes ride
    # the carrier), then imported through the door — validate() refuses
    # a defective declaration BEFORE anything is stored.
    profile_src = demo_dir / "demo-profile.toml"
    profile_src.write_text(DEMO_PROFILE_TOML, encoding="utf-8")
    stored = import_profile_file(profile_src,
                                 data_dir=resolve_data_dir(data_dir))
    store = Store(db_path)
    try:
        tally = _ingest_corpus(store, corpus_path)
        s = stats_view(store)
    finally:
        store.close()
    return {
        "store": str(db_path),
        "seed": seed_value,
        "count": count,
        "dataset": dataset,
        "corpus": str(corpus_path),
        "profile": str(stored),
        "ingest": tally,
        "synthetic_datasets": s["synthetic_datasets"],
        "totals": s["totals"],
    }


# ---------------------------------------------------------------- verify

def format_stats_table(s: dict) -> str:
    """The console answer: totals / the four status buckets / duration /
    tool calls / window / synthetic list — computed ONLY from the stats
    dict. The four by_status buckets ARE the presentation (observation
    conditions); the identification buckets are CUT — nothing to print."""
    t = s["totals"]
    by = t["by_status"]
    d = s["duration"]
    w = s["window"]

    def dur(ms):
        if ms is None:
            return "Not available"
        m = ms / 60000
        return f"{m:.1f} min" if m < 90 else f"{m / 60:.1f} h"

    lines = [
        "ARGUS DEMO STATS (via /stats aggregation — stats_view)",
        f"  runs              : {t['runs']}",
        f"  by_status         : done {by.get('done', 0)} | failed {by.get('failed', 0)}"
        f" | running {by.get('running', 0)} | unknown {by.get('unknown', 0)}"
        f"  (sum == runs: {sum(by.values()) == t['runs']})",
        f"  duration          : avg {dur(d['avg_ms'])} | p50 {dur(d['p50_ms'])}"
        f" | count {d['count']}/{t['runs']} runs counted",
        f"  tool_calls_total  : {s['tool_calls_total']}",
        f"  window            : {w['since']}  ->  {w['until']}",
        f"  synthetic_datasets: "
        f"{', '.join(s['synthetic_datasets']) or '(none — real store)'}",
    ]
    return "\n".join(lines)


def verify(store_arg: str | Path | None = None, *,
           seed_value: int = DEFAULT_SEED, count: int = DEFAULT_COUNT,
           keep: bool = False) -> dict:
    """seed into a fresh (temp unless --store given) store -> stats_view
    -> print the table. Proves generator+door+aggregation agree. A
    throwaway run is FULLY throwaway: with no --store the declaration
    rides inside the temp root too — the real $ARGUS_DATA home is never
    touched (an explicit --store keeps the operator's resolved data dir,
    same rule as seed)."""
    temp_root = None
    if store_arg is None:
        temp_root = Path(tempfile.mkdtemp(prefix="argus-demo-verify-"))
        store_arg = temp_root / "argus-data"
    summary = seed(store_arg, seed_value=seed_value, count=count,
                   data_dir=(temp_root / "argus-data") if temp_root
                   else None)
    store = Store(resolve_store(store_arg))
    try:
        stats = stats_view(store)
    finally:
        store.close()
    print(format_stats_table(stats))
    print(json.dumps({k: summary[k] for k in
                      ("store", "dataset", "corpus", "profile")},
                     ensure_ascii=False, default=str))
    if temp_root is not None and not keep:
        shutil.rmtree(temp_root, ignore_errors=True)
    return stats


# ------------------------------------------------------------------------ CLI

def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(prog="argus.demo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("seed", help="synthesize + import the demo corpus")
    sp.add_argument("dir", nargs="?", default=None,
                    help="store directory (holds argus.db + demo/)")
    sp.add_argument("--store", default=None,
                    help="explicit store path (file or dir)")
    sp.add_argument("--count", type=int, default=DEFAULT_COUNT,
                    help=f"runs in the corpus (default {DEFAULT_COUNT})")
    sp.add_argument("--seed", type=int, default=DEFAULT_SEED,
                    help=f"timestamp-spread seed (default {DEFAULT_SEED})")
    vp = sub.add_parser("verify",
                        help="seed a temp store, print the stats table")
    vp.add_argument("--store", default=None)
    vp.add_argument("--count", type=int, default=DEFAULT_COUNT)
    vp.add_argument("--seed", type=int, default=DEFAULT_SEED)
    vp.add_argument("--keep", action="store_true",
                    help="with --store: leave the seeded store in place")
    args = ap.parse_args(argv)
    if args.cmd == "seed":
        out = seed(args.store or args.dir, seed_value=args.seed,
                   count=args.count)
        print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
        return out
    return verify(args.store, seed_value=args.seed, count=args.count,
                  keep=args.keep)


if __name__ == "__main__":
    main(sys.argv[1:])

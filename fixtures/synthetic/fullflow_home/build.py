#!/usr/bin/env python3
"""Argus v0.0.7.1 T5 — fixture family: `fullflow_home` (plan Task 5 Step 2).

A REAL-FORMAT synthetic Hermes home (state.db) that exercises EVERY v0.0.7.1
face end-to-end from the importer arm, one deterministic file:

  * ONE COMPLETE Superpowers run (ffh-1) start -> Finish: brainstorming ->
    writing-plans -> executing-plans(+test-driven-development) ->
    requesting-code-review(+receiving-code-review) ->
    verification-before-completion -> finishing-a-development-branch.
    Every phase marker lands as a `skill_view` row (the invocation
    LOCATES the window — activity rows inside it evidence the STEPS), so
    the Stage -> Step -> Activity layers are ALL evidenced by real events
    (DoD1: renders without fabrication; where a step class is absent the
    projection says unobserved, never invents).
  * the OBSERVABLE:FALSE legs: receiving-code-review rows 1/2/4 and
    verification-before-completion rows 1/4 are descriptor-internal —
    their marker rows exist (so the rows render) but no event can ever
    evidence them (the honest "internal steps are not recorded, per source principle" face).
    NOTE (T5 deviation, report-logged): the dispatch line said
    "writing-plans internals" — the frozen SKILL_STEPS table has NO
    writing-plans rows at all (stage-direct per the real-file cross-check), so
    the internal legs ride the two skills that DO carry observable:False
    rows. Descriptor fact beats dispatch wording (global-constraints
    provenance law).
  * TDD POSITIVE chain (same worker, command EQUALITY):
    pytest tests/test_widget.py exit 1 (RED) -> write_file src/widget.py
    (change carrier) -> pytest tests/test_widget.py exit 0 "6 passed"
    (GREEN) -> red-green/confirmed with an event_id on every link (DoD2).
  * TDD NEGATIVE arm (ffh-green-1): ONLY a passing test run ->
    green-only + "tests passed; RED not observed" — never a full-cycle claim.
  * SELF-REPORT-ONLY run (ffh-claim-1): an assistant "all tests passed"
    message and NO test carrier -> a self_reported record, status
    not_observed, and NOTHING verified (DoD6: self-report != verification).
  * MIXED-METHODOLOGY CONFLICT run (ffh-conflict-1): BOTH a
    superpowers:executing-plans marker AND the fakeflow adapter's
    `fakeflow:plan` marker. With only superpowers registered it reads
    recognized; tests/test_v0071_fullflow_fixture.py registers the
    fakeflow adapter (tests/fixtures/fakemethodology, the v0.0.5 public
    seam) and re-scans -> the stored judgment moves to `ambiguous`
    (DoD4's conflict arm on REAL door data, not in-memory fixtures).
  * MISSING CHILD SESSION arm (ffh-nochild-1): a delegate_task call whose
    child session was never recorded -> attribution stays UNCONFIRMED
    ("Worker association unconfirmed", DoD3's negative half).
  * DELEGATED CHILD WITH ITS OWN STEPS (ffh-1-w1): parent-FK child
    (real subagent row shape) running executing-plans with its own
    write_file / pytest-green / git-commit legs -> confirmed delegation
    edges + a worker-dimension Step layer (DoD1/3 positive half).
    ffh-1-w2 is the reviewer child (requesting-code-review:2 delegation
    leg).
  * PRE-v0.0.7-STYLE LEGACY IMPORT FACE (ffh-legacy-1): rows stored
    OUT OF ORDER (insertion order != timestamp order — the out-of-order legacy-data
    nail), the generic `write` tool with the `file_path` alias (the
    v0.0.6-era grammar), and a session that NEVER ENDS — for the
    replay-identity/absence-honesty clause (DoD9/7: re-import appends
    nothing, unfinished reads unknown, never done).

`live_twin.json` in this directory is the collector-arm twin of the SAME
transcript (one entry per observer hook call). Driving CollectorMapper
over it must land an artifact multiset (path x kind x worker) AND a
verification multiset (run x worker x check x status-role) EQUAL to the
importer arm — pinned by tests/test_v0071_fullflow_fixture.py (the v0.0.7
T4 dual-arm precedent, widened to the v0.0.7.1 evidence planes).

Determinism: fixed epoch timestamps, fixed call ids, zero RNG — two runs
of this generator are row-identical (sqlite pages may differ in rowid
order only; the row SET is identical). The legacy session inserts its
rows OUT OF TIMESTAMP ORDER ON PURPOSE — that IS the fixture.

Authoring notes (ledger F-T1-R4 carry): for `write_file`/`patch` the
grammar key MUST be `path`; the `file_path` alias exists ONLY for the
generic `write`/`edit` tools — ffh-legacy-1 is where that alias rides.

Usage:  python3 build.py [OUT_DIR]     (default: a fresh tempfile.mkdtemp
        dir — never writes under the repo checkout; tests and scripts
        pass an explicit dir. The generator OWNS its home — a pre-existing
        state.db is unlinked first, mirroring argus/demo.py's discipline)
"""
import json
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

# VERIFIED@hermes main git.14c58b5 (2026-11-30 probe) — same table shapes
# as fixtures/synthetic/artifact_home/build.py cite-duplicates (fixtures
# may not import tests/, and importing argus.demo would couple a fixture
# to a release generator).
_SESSIONS_DDL = """
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    source TEXT,
    parent_session_id TEXT,
    started_at REAL,
    ended_at REAL,
    end_reason TEXT,
    model TEXT,
    title TEXT,
    message_count INTEGER,
    tool_call_count INTEGER,
    archived INTEGER DEFAULT 0,
    hidden INTEGER DEFAULT 0,
    pinned INTEGER DEFAULT 0,
    cwd TEXT,
    git_branch TEXT
)
"""
_MESSAGES_DDL = """
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    role TEXT,
    content TEXT,
    tool_name TEXT,
    tool_call_id TEXT,
    tool_calls TEXT,
    timestamp REAL,
    active INTEGER DEFAULT 1,
    compacted INTEGER DEFAULT 0
)
"""

# ------------------------------------------------------------- identities
ROOT_ID = "ffh-1"
CHILD_IMPL_ID = "ffh-1-w1"      # delegated implementer (own steps, DoD3+)
CHILD_REV_ID = "ffh-1-w2"       # dispatched reviewer (requesting-code-review:2)
GREEN_ID = "ffh-green-1"        # TDD NEGATIVE arm: green-only
CLAIM_ID = "ffh-claim-1"        # self-report-only arm
CONFLICT_ID = "ffh-conflict-1"  # mixed-methodology arm
NOCHILD_ID = "ffh-nochild-1"    # missing-child-session arm
LEGACY_ID = "ffh-legacy-1"      # pre-v0.0.7-style scrambled legacy arm

#: fixed epoch anchors (2026-06-08T09:00Z) — zero RNG
def _t(hh, mm, ss=0):
    return datetime(2026, 6, 8, hh, mm, ss, tzinfo=timezone.utc).timestamp()


# ------------------------------------------------------------------ paths
PATH_DESIGN = "docs/superpowers/specs/ffh_design.md"
PATH_PLAN = "docs/superpowers/plans/ffh_plan.md"
PATH_SRC = "src/widget.py"                    # the RED->GREEN change carrier
PATH_TEST = "tests/test_widget.py"            # named in BOTH chain commands
PATH_LEDGER = "reports/ffh_child_ledger.md"   # the delegated worker's file
PATH_FIX = "src/widget_review_fix.py"         # receiving-code-review fix
PATH_MERGE_NOTE = "reports/ffh_merge_note.md"
# legacy-arm file via the v0.0.6-era generic `write` + file_path alias:
PATH_LEGACY = "legacy/notes_untouched.md"

TDD_TARGET = f"pytest -q {PATH_TEST}"          # command EQUALITY anchor

#: the fakeflow adapter's registered marker (tests/fixtures/
#: fakemethodology MARKER verbatim — import-time coupling avoided: the
#: fixture cites the DATA, the test re-pins equality against the module).
FAKEMARKER = "fakeflow:plan"


def _call(name, arguments, result, cid):
    return {"name": name, "arguments": arguments, "result": result, "id": cid}


def _skill(name, cid):
    """One skill_view row — the marker carrier for a phase window (the
    invocation LOCATES; activity rows after it evidence the steps)."""
    return _call("skill_view", {"name": f"superpowers:{name}"},
                 {"ok": True, "skill": f"superpowers:{name}"}, cid)


def _term(command, *, exit_code, output, ok=True, cid=""):
    """terminal call whose RESULT row carries the structured twin shape
    (12/03 real-data probe: {"output", "exit_code", "error"} — the exit-
    code plane R9 reads; `ok` stays the payload-plane fact, deliberately
    True on the RED leg — the ok-plane blind spot this version nails)."""
    return _call("terminal", {"command": command},
                 {"ok": ok, "output": output, "exit_code": exit_code,
                  "error": None}, cid)


# ---------------------------------------------------------------- sessions
def sessions():
    """The fixture's session rows (importer arm), plain dicts, ROOT LAST
    (children first — like the verified real homes; order-independent
    import is v0.0.7 replay law)."""
    root_msgs = [
        {"kind": "user", "ts": _t(9, 0, 5),
         "text": "fullflow: brainstorm→plan→execute(TDD RED→GREEN)→"
                 "delegate→review→finish, evidence traceable end to end."},
        # ---- design phase (brainstorming) ----
        {"kind": "assistant", "ts": _t(9, 0, 30), "text": None,
         "calls": [_skill("brainstorming", "call_ff000001")]},
        {"kind": "assistant", "ts": _t(9, 1, 0),
         "text": "Plan A (pure read plane) and Plan B (new event kind) presented side by side; the partner picks A."},
        {"kind": "assistant", "ts": _t(9, 2, 0), "text": None,
         "calls": [_call("write_file", {"path": PATH_DESIGN,
                                        "content": "# FFH design\nPlan A"},
                             {"ok": True, "written": 24}, "call_ff000002")]},
        {"kind": "user", "ts": _t(9, 3, 0), "text": "Design doc approved."},
        # ---- plan phase (writing-plans — stage-direct, NO step rows by
        # descriptor fact; the absence itself is the honest face) ----
        {"kind": "assistant", "ts": _t(9, 4, 0), "text": None,
         "calls": [_skill("writing-plans", "call_ff000003")]},
        {"kind": "assistant", "ts": _t(9, 5, 0), "text": None,
         "calls": [_call("write_file", {"path": PATH_PLAN,
                                        "content": "# FFH plan\n1..3"},
                             {"ok": True, "written": 30}, "call_ff000004")]},
        # ---- implement phase (executing-plans + TDD chain inside ONE
        # instance window: the chain legs ride executing-plans' steps;
        # the test-driven-development marker lands in the CHILD stream
        # after ITS evidence — markers locate windows, a mid-window
        # instance would truncate the parent's evidence span, and the
        # tdd skill itself carries no step rows (descriptor fact)) ----
        {"kind": "assistant", "ts": _t(9, 6, 0), "text": None,
         "calls": [_skill("executing-plans", "call_ff000005")]},
        # RED — exit 1 under an ok=True payload plane (the R9 blind spot)
        {"kind": "assistant", "ts": _t(9, 7, 0), "text": None,
         "calls": [_term(TDD_TARGET, exit_code=1,
                         output="1 failed in 0.11s", cid="call_ff000007")]},
        # change carrier (the artifact link of the red->green chain)
        {"kind": "assistant", "ts": _t(9, 9, 0), "text": None,
         "calls": [_call("write_file", {"path": PATH_SRC,
                                        "content": "def w(): return 42"},
                             {"ok": True, "written": 22}, "call_ff000008")]},
        # GREEN — identical command (equality == confirmed chain)
        {"kind": "assistant", "ts": _t(9, 10, 0), "text": None,
         "calls": [_term(TDD_TARGET, exit_code=0,
                         output="6 passed in 0.14s", cid="call_ff000009")]},
        {"kind": "assistant", "ts": _t(9, 11, 0), "text": None,
         "calls": [_term("git add -A && git commit -m 'widget: fix'",
                         exit_code=0, output="", cid="call_ff000010")]},
        # ---- delegated implementer (child session EXISTS -> confirmed) --
        {"kind": "assistant", "ts": _t(9, 12, 0), "text": None,
         "calls": [_call("delegate_task",
                         {"tasks": [{"goal": "Use superpowers:executing-plans"
                                          " — produce " + PATH_LEDGER}]},
                         {"results": [{"task_index": 0, "status": "completed",
                                       "summary": "ledger produced",
                                       "model": "fixture-model"}]},
                         "call_ff000011")]},
        # ---- review phase ----
        {"kind": "assistant", "ts": _t(9, 14, 0), "text": None,
         "calls": [_skill("requesting-code-review", "call_ff000012")]},
        {"kind": "assistant", "ts": _t(9, 15, 0), "text": None,
         "calls": [_term("git rev-parse HEAD", exit_code=0,
                         output="deadbeef", cid="call_ff000013")]},
        {"kind": "assistant", "ts": _t(9, 15, 30), "text": None,
         "calls": [_call("delegate_task",
                         {"tasks": [{"goal": "read-only code review of"
                                          " src/widget.py"}]},
                         {"results": [{"task_index": 0, "status": "completed"}]},
                         "call_ff000014")]},
        {"kind": "assistant", "ts": _t(9, 17, 0), "text": None,
         "calls": [_skill("receiving-code-review", "call_ff000015")]},
        # receiving-code-review:3 VERIFY leg (tool-call) + :5 response msg
        # + :6 per-item implement/commit
        {"kind": "assistant", "ts": _t(9, 18, 0), "text": None,
         "calls": [_call("read_file", {"path": PATH_SRC},
                         {"ok": True, "text": "def w(): return 42"},
                         "call_ff000016")]},
        {"kind": "assistant", "ts": _t(9, 19, 0),
         "text": "feedback read and cross-checked against this codebase item by item."},
        {"kind": "assistant", "ts": _t(9, 20, 0), "text": None,
         "calls": [_call("write_file", {"path": PATH_FIX,
                                        "content": "# review fix"},
                             {"ok": True, "written": 13}, "call_ff000017")]},
        {"kind": "assistant", "ts": _t(9, 20, 30), "text": None,
         "calls": [_term("git add -A && git commit -m 'review fix'",
                         exit_code=0, output="", cid="call_ff000018")]},
        # ---- finish phase ----
        {"kind": "assistant", "ts": _t(9, 21, 0), "text": None,
         "calls": [_skill("verification-before-completion", "call_ff000019")]},
        {"kind": "assistant", "ts": _t(9, 22, 0), "text": None,
         "calls": [_term("pytest -q", exit_code=0,
                         output="18 passed in 1.02s", cid="call_ff000020")]},
        {"kind": "assistant", "ts": _t(9, 23, 0),
         "text": "full suite 18 passed — claim carries evidence."},
        {"kind": "assistant", "ts": _t(9, 24, 0), "text": None,
         "calls": [_skill("finishing-a-development-branch", "call_ff000021")]},
        {"kind": "assistant", "ts": _t(9, 25, 0), "text": None,
         "calls": [_call("write_file", {"path": PATH_MERGE_NOTE,
                                        "content": "merged"},
                             {"ok": True, "written": 6}, "call_ff000022")]},
        {"kind": "assistant", "ts": _t(9, 25, 30), "text": None,
         "calls": [_term("git merge --no-ff feature/fullflow && "
                         "git commit -m 'merge'", exit_code=0, output="",
                         cid="call_ff000023")]},
        {"kind": "assistant", "ts": _t(9, 26, 0),
         "text": "fullflow done: RED→GREEN chain, delegated child session, review internal steps"
                 " marked as-is."},
    ]
    impl_msgs = [
        {"kind": "user", "ts": _t(9, 12, 5),
         "text": "Use superpowers:executing-plans — produce " + PATH_LEDGER},
        {"kind": "assistant", "ts": _t(9, 12, 30), "text": None,
         "calls": [_skill("executing-plans", "call_fw100001")]},
        {"kind": "assistant", "ts": _t(9, 13, 0), "text": None,
         "calls": [_call("write_file", {"path": PATH_LEDGER,
                                        "content": "task done"},
                             {"ok": True, "written": 9}, "call_fw100002")]},
        {"kind": "assistant", "ts": _t(9, 13, 30), "text": None,
         "calls": [_term("pytest -q tests/test_widget_child.py", exit_code=0,
                         output="2 passed in 0.05s", cid="call_fw100003")]},
        {"kind": "assistant", "ts": _t(9, 13, 45), "text": None,
         "calls": [_term("git add -A && git commit -m 'child ledger'",
                         exit_code=0, output="", cid="call_fw100004")]},
        {"kind": "assistant", "ts": _t(9, 13, 50), "text": None,
         "calls": [_skill("test-driven-development", "call_fw100005")]},
        {"kind": "assistant", "ts": _t(9, 13, 55),
         "text": "child: ledger and tests done."},
    ]
    rev_msgs = [
        {"kind": "user", "ts": _t(9, 15, 35),
         "text": "read-only code review of src/widget.py"},
        {"kind": "assistant", "ts": _t(9, 16, 0), "text": None,
         "calls": [_call("read_file", {"path": PATH_SRC},
                         {"ok": True, "text": "def w(): return 42"},
                         "call_fw200001")]},
        {"kind": "assistant", "ts": _t(9, 16, 30),
         "text": "review: one Important item (missing type annotations)."},
    ]
    green_msgs = [
        {"kind": "user", "ts": _t(10, 0, 5),
         "text": "a test task run only in one execution."},
        {"kind": "assistant", "ts": _t(10, 0, 30), "text": None,
         "calls": [_skill("executing-plans", "call_fg000001")]},
        {"kind": "assistant", "ts": _t(10, 1, 0), "text": None,
         "calls": [_term("pytest -q tests/test_only.py", exit_code=0,
                         output="3 passed in 0.09s", cid="call_fg000002")]},
        {"kind": "assistant", "ts": _t(10, 1, 30), "text": "Tests passed."},
    ]
    claim_msgs = [
        {"kind": "user", "ts": _t(10, 10, 5), "text": "Finish and report."},
        {"kind": "assistant", "ts": _t(10, 10, 30), "text": None,
         "calls": [_skill("executing-plans", "call_fc000001")]},
        {"kind": "assistant", "ts": _t(10, 11, 0),
         "text": "All tests passed; the feature is done."},
    ]
    conflict_msgs = [
        {"kind": "user", "ts": _t(10, 20, 5),
         "text": f"two methodology evidence sets coexist: {FAKEMARKER} and "
                 f"superpowers:executing-plans in the same run."},
        {"kind": "assistant", "ts": _t(10, 20, 30), "text": None,
         "calls": [_skill("executing-plans", "call_fk000001")]},
        # the corpus's STANDALONE failed leg lives here (a check command
        # answered FAILED with no later success -> status failed, cycle
        # none; the conflict arm's generic view carries it honestly):
        {"kind": "assistant", "ts": _t(10, 21, 0), "text": None,
         "calls": [_term("pytest -q tests/test_unrelated.py", exit_code=1,
                         output="2 failed in 0.30s", cid="call_fk000002")]},
        {"kind": "assistant", "ts": _t(10, 21, 30),
         "text": "done under both banners"},
    ]
    nochild_msgs = [
        {"kind": "user", "ts": _t(10, 30, 5), "text": "delegated, but the child session is absent."},
        {"kind": "assistant", "ts": _t(10, 30, 30), "text": None,
         "calls": [_skill("executing-plans", "call_fn000001")]},
        {"kind": "assistant", "ts": _t(10, 31, 0), "text": None,
         "calls": [_call("delegate_task",
                         {"tasks": [{"goal": "orphan worker (its state.db "
                                          "row is lost)"}]},
                         {"results": [{"task_index": 0,
                                       "status": "completed"}]},
                         "call_fn000002")]},
        {"kind": "assistant", "ts": _t(10, 31, 30), "text": "worker reports done."},
    ]
    # ---- LEGACY face: rows INSERTED out of timestamp order (the out-of-order nail),
    # the v0.0.6-era generic `write` + file_path alias, and NO end row.
    # `raw_rows` escapes the message-spec grammar entirely: build writes
    # these tuples verbatim (insertion order IS the rowid order here).
    legacy_raw = [
        # (role, content, tool_name, tool_call_id, tool_calls, ts)
        ("assistant", None, None, None, json.dumps([
            {"id": "call_fl000002", "call_id": "call_fl000002",
             "type": "function", "function": {
                 "name": "write",
                 "arguments": json.dumps({"file_path": PATH_LEGACY,
                                          "content": "untouched"})}}]),
         _t(11, 1, 0)),                      # LATER ts, earlier rowid
        ("tool", json.dumps({"ok": True}), "write", "call_fl000002", None,
         _t(11, 1, 1)),
        ("assistant", None, None, None, json.dumps([
            {"id": "call_fl000001", "call_id": "call_fl000001",
             "type": "function", "function": {
                 "name": "skill_view",
                 "arguments": json.dumps(
                                     {"name": "superpowers:executing-plans"})}}]),
         _t(11, 0, 30)),                     # EARLIER ts, later rowid
        ("assistant", None, None, None, json.dumps([
            {"id": "call_fl000003", "call_id": "call_fl000003",
             "type": "function", "function": {
                 "name": "terminal",
                 "arguments": json.dumps(
                                     {"command": "pytest -q tests/test_old.py"})}}]),
         _t(11, 2, 0)),
        ("tool", json.dumps({"output": "1 passed in 0.02s",
                             "exit_code": 0, "error": None}),
         "terminal", "call_fl000003", None, _t(11, 2, 1)),
        ("user", "legacy import: row order and timestamp order disagree", None, None, None,
         _t(11, 0, 5)),
    ]
    return [
        {"id": CHILD_IMPL_ID, "parent": ROOT_ID, "model": "fixture-model",
         "started_at": _t(9, 12, 4), "ended_at": _t(9, 13, 55),
         "end_reason": "agent_close", "messages": impl_msgs},
        {"id": CHILD_REV_ID, "parent": ROOT_ID, "model": "fixture-model",
         "started_at": _t(9, 15, 34), "ended_at": _t(9, 16, 35),
         "end_reason": "agent_close", "messages": rev_msgs},
        {"id": GREEN_ID, "title": "fullflow negative arm: GREEN only",
         "model": "fixture-model", "started_at": _t(10, 0, 0),
         "ended_at": _t(10, 2, 0), "end_reason": "cli_close",
         "messages": green_msgs},
        {"id": CLAIM_ID, "title": "fullflow self-report arm: claim only",
         "model": "fixture-model", "started_at": _t(10, 10, 0),
         "ended_at": _t(10, 12, 0), "end_reason": "cli_close",
         "messages": claim_msgs},
        {"id": CONFLICT_ID, "title": "fullflow conflict arm: mixed methodology",
         "model": "fixture-model", "started_at": _t(10, 20, 0),
         "ended_at": _t(10, 22, 0), "end_reason": "cli_close",
         "messages": conflict_msgs},
        {"id": NOCHILD_ID, "title": "fullflow missing-child-session arm",
         "model": "fixture-model", "started_at": _t(10, 30, 0),
         "ended_at": _t(10, 32, 0), "end_reason": "cli_close",
         "messages": nochild_msgs},
        {"id": LEGACY_ID, "title": "legacy out-of-order old-data face (no end)",
         "model": "fixture-model", "started_at": _t(11, 0, 0),
         "ended_at": None, "end_reason": None, "raw_rows": legacy_raw},
        {"id": ROOT_ID, "title": "fullflow fixture: full flow + TDD positive/negative + conflict",
         "model": "fixture-model", "started_at": _t(9, 0, 0),
         "ended_at": _t(9, 27, 0), "end_reason": "cli_close",
         "messages": root_msgs},
    ]


#: artifact expectations, IN ONE PLACE for both arms and the tests
#: (path, worker-session-id) — the declaration fact (verdicts are the
#: pairing question, answered against each arm's raw twin).
EXPECTED_ARTIFACTS = [
    (PATH_DESIGN, ROOT_ID), (PATH_PLAN, ROOT_ID), (PATH_SRC, ROOT_ID),
    (PATH_LEDGER, CHILD_IMPL_ID), (PATH_FIX, ROOT_ID),
    (PATH_MERGE_NOTE, ROOT_ID), (PATH_LEGACY, LEGACY_ID),
]

#: verification expectations per (run_id, check, status, tdd.cycle) —
#: the DUAL-ARM multiset key (ids/seq are path-dependent, the VERDICT
#: must converge; cycle distinguishes the RED->GREEN chain record from
#: green-only arms). The chain rides ONE record (T2 law): the RED leg
#: appears as its red-evidence link, never a second failed row.
EXPECTED_VERIFICATION_ROLES = [
    (ROOT_ID, "test", "passed", "red-green"),      # the TDD chain
    (ROOT_ID, "test", "passed", "green-only"),     # child pytest leg
    (ROOT_ID, "test", "passed", "green-only"),     # full-suite (finish)
    (GREEN_ID, "test", "passed", "green-only"),
    (CLAIM_ID, "test", "not_observed", "none"),    # self_reported arm
    (CONFLICT_ID, "test", "failed", "none"),
    (LEGACY_ID, "test", "passed", "green-only"),
]


def write_home(out_dir: Path) -> Path:
    """Materialize <out_dir>/state.db (+ the sessions/ mirror real homes
    carry — nothing is read from it). Deterministic; owns the target."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "sessions").mkdir(exist_ok=True)
    (out_dir / "state.db").unlink(missing_ok=True)
    con = sqlite3.connect(out_dir / "state.db")
    con.execute(_SESSIONS_DDL)
    con.execute(_MESSAGES_DDL)
    for s in sessions():
        rows = []  # (role, content, tool_name, tool_call_id, tool_calls, ts)
        n_calls = 0
        if s.get("raw_rows") is not None:
            rows = list(s["raw_rows"])
            n_calls = sum(1 for r in rows if r[4])
        else:
            for m in s["messages"]:
                if m["kind"] == "user":
                    rows.append(("user", m["text"], None, None, None, m["ts"]))
                else:
                    calls = m.get("calls") or []
                    entries = []
                    for c in calls:
                        entries.append({
                            "id": c["id"], "call_id": c["id"],
                            "type": "function",
                            "function": {"name": c["name"],
                                         "arguments": json.dumps(
                                             c["arguments"],
                                             ensure_ascii=False)}})
                        if c["result"] is not None:
                            rows.append(("tool",
                                         json.dumps(c["result"],
                                                    ensure_ascii=False),
                                         c["name"], c["id"], None,
                                         m["ts"] + 0.5))
                    n_calls += len(calls)
                    rows.append(("assistant", m["text"], None, None,
                                 json.dumps(entries, ensure_ascii=False)
                                 if calls else None, m["ts"]))
        con.execute(
            "INSERT INTO sessions (id, source, parent_session_id, started_at,"
            " ended_at, end_reason, model, title, message_count,"
            " tool_call_count, archived, hidden)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)",
            (s["id"], "subagent" if s.get("parent") else "oneshot",
             s.get("parent"), s["started_at"], s["ended_at"],
             s.get("end_reason"), s.get("model"), s.get("title"),
             len(rows), n_calls))
        for role, content, tool_name, tcid, tc, ts in rows:
            con.execute(
                "INSERT INTO messages (session_id, role, content, tool_name,"
                " tool_call_id, tool_calls, timestamp) VALUES (?,?,?,?,?,?,?)",
                (s["id"], role, content, tool_name, tcid, tc, ts))
    con.commit()
    con.close()
    return out_dir


# ------------------------------------------------------------- live twin
def _hooks_for_session(h, sid, msgs, *, start_kw):
    """Emit one session's hook stream from the SAME message spec the
    importer arm writes — single source for both arms (drift here is the
    equality test's RED)."""
    h("on_session_start", session_id=sid, **start_kw)
    for m in msgs:
        if m["kind"] == "user":
            h("post_llm_call", session_id=sid, user_message=m["text"])
            continue
        for c in m.get("calls") or []:
            h("pre_tool_call", session_id=sid, tool_name=c["name"],
              args=c["arguments"], tool_call_id=c["id"])
        if m.get("text"):
            h("post_llm_call", session_id=sid, assistant_response=m["text"])
        for c in m.get("calls") or []:
            if c["result"] is None:
                continue                      # pending arm: NO post twin
            res = c["result"]
            status = "error" if (res.get("success") is False) else "ok"
            # R9's live carrier: the hook result keeps the STRUCTURED
            # exit_code; a failing command COMPLETES normally at the
            # tool plane (status ok) — the derivation must read the
            # exit-code plane, never the hook status alone.
            h("post_tool_call", session_id=sid, tool_name=c["name"],
              result=res, status=status, tool_call_id=c["id"])


def live_twin():
    """The collector-arm twin HOOK STREAM of the whole fixture roster.
    Root session first (causal order), children after their parent's
    delegate_task call, the standalone runs in timeline order."""
    hooks = []
    h = lambda hook, **kw: hooks.append({"hook": hook, "kwargs": kw})
    ss = {s["id"]: s for s in sessions()}

    # -- root transcript, with the delegation hooks at the call sites --
    root = ss[ROOT_ID]
    h("on_session_start", session_id=ROOT_ID, model="fixture-model",
      title=root["title"])
    for m in root["messages"]:
        if m["kind"] == "user":
            h("post_llm_call", session_id=ROOT_ID, user_message=m["text"])
            continue
        for c in m.get("calls") or []:
            h("pre_tool_call", session_id=ROOT_ID, tool_name=c["name"],
              args=c["arguments"], tool_call_id=c["id"])
        if m.get("text"):
            h("post_llm_call", session_id=ROOT_ID, assistant_response=m["text"])
        for c in m.get("calls") or []:
            if c["id"] == "call_ff000011":     # implementer dispatch point
                h("subagent_start", parent_session_id=ROOT_ID,
                  child_session_id=CHILD_IMPL_ID,
                  child_goal="Use superpowers:executing-plans — produce "
                             + PATH_LEDGER,
                  model="fixture-model")
                _hooks_for_session(
                    h, CHILD_IMPL_ID, ss[CHILD_IMPL_ID]["messages"],
                    start_kw={"model": "fixture-model"})
                h("subagent_stop", parent_session_id=ROOT_ID,
                  child_session_id=CHILD_IMPL_ID, child_status="completed")
            if c["id"] == "call_ff000014":     # reviewer dispatch point
                h("subagent_start", parent_session_id=ROOT_ID,
                  child_session_id=CHILD_REV_ID,
                  child_goal="read-only code review of " + PATH_SRC,
                  model="fixture-model")
                _hooks_for_session(
                    h, CHILD_REV_ID, ss[CHILD_REV_ID]["messages"],
                    start_kw={"model": "fixture-model"})
                h("subagent_stop", parent_session_id=ROOT_ID,
                  child_session_id=CHILD_REV_ID, child_status="completed")
            if c["result"] is not None:
                res = c["result"]
                status = "error" if (res.get("success") is False) else "ok"
                h("post_tool_call", session_id=ROOT_ID, tool_name=c["name"],
                  result=res, status=status, tool_call_id=c["id"])
    h("on_session_end", session_id=ROOT_ID, completed=True,
      reason="cli_close")

    for sid in (GREEN_ID, CLAIM_ID, CONFLICT_ID, NOCHILD_ID):
        s = ss[sid]
        h("on_session_start", session_id=sid, model="fixture-model",
          title=s["title"])
        for m in s["messages"]:
            if m["kind"] == "user":
                h("post_llm_call", session_id=sid, user_message=m["text"])
                continue
            for c in m.get("calls") or []:
                h("pre_tool_call", session_id=sid, tool_name=c["name"],
                  args=c["arguments"], tool_call_id=c["id"])
            if m.get("text"):
                h("post_llm_call", session_id=sid, assistant_response=m["text"])
            for c in m.get("calls") or []:
                res = c["result"]
                if res is None:
                    continue
                status = "error" if (res.get("success") is False) else "ok"
                h("post_tool_call", session_id=sid, tool_name=c["name"],
                  result=res, status=status, tool_call_id=c["id"])
        h("on_session_end", session_id=sid, completed=True,
          reason="cli_close")
    # NOTE: the NOCHILD arm's delegate_task rides the GENERIC path above —
    # pre/post_tool_call with NO subagent_start/stop hooks: the missing
    # child session IS the fixture in the collector arm too.

    # -- legacy arm: rows in SCRAMBLED rowid order; hooks in CAUSAL order
    # (the arms' ORDER freedom is the point — content is what converges) --
    h("on_session_start", session_id=LEGACY_ID, model="fixture-model",
      title=ss[LEGACY_ID]["title"])
    h("post_llm_call", session_id=LEGACY_ID,
      user_message="legacy import: row order and timestamp order disagree")
    h("pre_tool_call", session_id=LEGACY_ID, tool_name="skill_view",
      args={"name": "superpowers:executing-plans"},
      tool_call_id="call_fl000001")
    h("post_tool_call", session_id=LEGACY_ID, tool_name="skill_view",
      result={"ok": True}, status="ok", tool_call_id="call_fl000001")
    h("pre_tool_call", session_id=LEGACY_ID, tool_name="write",
      args={"file_path": PATH_LEGACY, "content": "untouched"},
      tool_call_id="call_fl000002")
    h("post_tool_call", session_id=LEGACY_ID, tool_name="write",
      result={"ok": True}, status="ok", tool_call_id="call_fl000002")
    h("pre_tool_call", session_id=LEGACY_ID, tool_name="terminal",
      args={"command": "pytest -q tests/test_old.py"},
      tool_call_id="call_fl000003")
    h("post_tool_call", session_id=LEGACY_ID, tool_name="terminal",
      result={"ok": True, "output": "1 passed in 0.02s", "exit_code": 0,
              "error": None}, status="ok", tool_call_id="call_fl000003")
    # NO on_session_end — the unfinished legacy face (no end row)
    return hooks


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        tempfile.mkdtemp(prefix="argus-fullflow-home-"))
    print(write_home(out))

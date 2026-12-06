#!/usr/bin/env python3
"""Materialize the synthetic SDD evidence corpus (v0.0.8.1 Task 3).

Three fixture FAMILIES plus the two honest-empty faces, as canonical event
streams that the e2e walker ingests through the REAL /ingest front door
(``origin=live``, every event is its own raw twin — no fixture shortcut).

Source of truth: streams.json in this directory.  This script REBUILDS it
(deterministic: fixed synthetic timestamps, synthetic UUIDv7 ids from a
seeded counter) and then SMOKE-TESTS every family OFFLINE by running
``argus.steps.derive_sdd_evidence`` over the same triple the query door
would feed it.  The ONLINE proof (uvicorn + /ingest + API + UI) is
``.superpowers/sdd-v0081/e2e_v0081.py`` — this script never starts a
server.

Usage:
  python3 fixtures/synthetic/sdd_home/build.py            # rebuild + check
  python3 fixtures/synthetic/sdd_home/build.py --check     # check, no write
"""
import hashlib
import json
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from argus import steps  # noqa: E402
from argus.events import CanonicalEvent, KINDS  # noqa: E402 (pure schema)

# ------------------------------------------------------------- id + time

_T0 = 1796000000000  # fixed synthetic ms — deterministic streams


def _uuid7(ms: int, n: int, salt: str) -> str:
    """Deterministic synthetic UUIDv7 (same bit layout argus.events mints:
    48-bit ms | v7 | 12-bit seq | variant 10 | random). ``n`` seeds the
    random field by hash so rebuilds are byte-identical; ``salt`` (the
    run_id) keeps ids disjoint ACROSS streams that share timestamps."""
    rand_b = int.from_bytes(
        hashlib.md5(f"{salt}:{n}".encode()).digest()[:8], "big") >> 2
    value = (ms << 80) | (0x7 << 76) | ((n & 0xFFF) << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=value))


class Stream:
    """One run's canonical event stream (live-arm shape: raw_ref
    raw://live/<uuid>, the event is its own raw twin at the door)."""

    def __init__(self, run_id):
        self.run_id = run_id
        self.events = []
        self._seq = 0
        self._n = 0

    def _at(self, kind, payload, ts, *, worker=None, metadata=None,
            native_type="message"):
        ms = _T0 + round(ts * 1000)
        eid = _uuid7(ms, self._n, self.run_id)
        self._n += 1
        ev = {"event_id": eid, "occurred_at": _iso(ms),
              "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                         "native_type": native_type,
                         "raw_ref": f"raw://live/{eid}"},
              "trace": {"run_id": self.run_id},
              "seq": self._seq, "kind": kind, "payload": payload}
        self._seq += 1
        if worker is not None:
            ev["trace"]["worker_id"] = worker
        if metadata is not None:
            ev["metadata"] = metadata
        self.events.append(ev)
        return ev

    def started(self, title, ts):
        return self._at("run_started", {"title": title}, ts)

    def ended(self, ts, status="done"):
        return self._at("run_status", {"status": status}, ts)

    def skill(self, name, ts):
        return self._at("tool_call", {"name": "skill_view", "args_excerpt":
                                      json.dumps({"name": f"superpowers:{name}"})},
                        ts)

    def cmd(self, command, ts, *, name="terminal", ok=True, meta_status="ok",
            result=True):
        """tool_call (structured command) + paired tool_result. meta_status
        is the live-arm green carrier (None -> key omitted; result=False ->
        NO result event at all == outcome never observed)."""
        self._at("tool_call", {"name": name, "args_excerpt":
                               json.dumps({"command": command})}, ts,
                 native_type="tool_call")
        if result:
            payload = {"name": name, "ok": ok, "text_excerpt": "ran"}
            self._at("tool_result", payload, ts + 0.5,
                     metadata={"status": meta_status},
                     native_type="tool_result")

    def tool(self, name, args, ts, *, ok=True, meta_status="ok"):
        self._at("tool_call", {"name": name, "args_excerpt":
                               json.dumps(args)}, ts, native_type="tool_call")
        self._at("tool_result", {"name": name, "ok": ok,
                                 "text_excerpt": "wrote"}, ts + 0.5,
                 metadata={"status": meta_status}, native_type="tool_result")

    def message(self, text, ts, role="assistant"):
        return self._at("message", {"role": role, "text": text}, ts)


def _iso(ms):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S+00:00")


LEDGER = ".superpowers/sdd/v0081-e2e/progress.md"
PLAN = ".superpowers/sdd/v0081-e2e"
ID_HEADER = "# SDD ledger — plan: docs/superpowers/plans/2026-12-05-argus-v0081.md"


# ------------------------------------------------------------- families

def family_a():
    """FULL-MECHANICAL run: all five registered scripts answer green, plus
    file-landed carriers on every SDD_CONTRACT_FILES row and the three
    write-channel tools the mechanical rows do not already exercise."""
    s = Stream("v0081-famA")
    s.started("sdd family A — full mechanical", 0)
    s.skill("writing-plans", 10)
    s.skill("subagent-driven-development", 100)
    s.skill("test-driven-development", 145)   # widens the implement window
    # so the green evidence inside it rides the rail node (chip law: a
    # phase must actually SPAN its events — single-event spans are dots)
    s.cmd("bash scripts/sdd-workspace", 101)          # run-level
    s.cmd("bash scripts/task-start.sh --task 1", 110)
    s.cmd("bash scripts/task-brief 1", 111)
    s.tool("write_file", {"path": f"{PLAN}/task-1-brief.md",
                          "content": ID_HEADER +
                          "\nTask 1: complete (commits a1b2c3d..e4f5g6h, "
                          "review clean)."}, 112)
    s.cmd(f"cat >> {PLAN}/progress.md << 'EOF'\n"
          f"{ID_HEADER}\n"
          "Task 2: complete (commits b2c3d4e, tests green).\n"
          "Task 2: fix round 1/5 (1 addressed, 0 open).\n"
          "Ruling: 1A 2A 3A 4A approved.\n"
          "Task 1: complete (review clean, 1 parked).\n"
          "Task 3: minor (deferred): jsonl parse failures silent.\n"
          "Final review: self-review\nEOF", 120)
    s.cmd("bash scripts/task-done.sh 2", 130)                     # mechanical T2
    s.cmd("review-package 1", 140)
    s.tool("write", {"file_path": f"{PLAN}/task-1-diff-pkg.md",
                     "content": "git diff -U10 base..head\n"
                                "Ruling: reviewer asked for the diff body."},
           141)
    s.tool("edit", {"path": f"{PLAN}/task-1-test-output.txt",
                    "new_string": "Task 1: complete (pytest 935 passed)."}, 142)
    # COUNTEREXAMPLES that declare nothing (off-channel lead / non-args path):
    s.cmd("git log --oneline > " + PLAN + "/task-9-late-review.md", 143)
    s.tool("terminal", {"command": "echo done"}, 144)
    s.message("Task 1 shipped green and Task 2 landed in the ledger.", 150)
    s.ended(200)
    return s


def family_b():
    """FILE-LANDED-ONLY run: NOTHING legitimately invokes a registered
    script — commands that merely WEAR script costumes, a red run whose
    outcome is not green, and an unanswered call whose outcome was never
    observed, beside honest file-landed carriers."""
    s = Stream("v0081-famB")
    s.started("sdd family B — file-landed only, costume traps", 0)
    s.skill("executing-plans", 10)
    # F-T1-R1 costume traps: the name sits in ANOTHER command's arguments
    # (agent words in costume) — never mechanical:
    s.cmd("git commit -m 'Task 1 done: task-done appended the ledger line'", 20)
    s.cmd("grep -rn task-done .superpowers/sdd/", 21)
    s.cmd("cat scripts/task-done.sh", 22)
    s.cmd("make task-done", 23)                 # under-declaration, accepted
    # red run: outcome observed, NOT green -> never promotes
    s.cmd("bash scripts/task-done.sh 4", 30, ok=False, meta_status="error")
    # channel 2 (printf >> contract path): the line itself carries Task 4
    s.cmd(f"printf 'Task 4: complete (bounded close).\\n' >> {LEDGER}", 31)
    # tee-append channel; NO Task N in the text -> PATH_TASK_N_RE (task-6)
    s.cmd("printf 'Final review: self-review — memory attached\\n' "
          f"| tee -a {PLAN}/task-6-report.md", 40)
    # F-T3-R1: the `.*review.*` PATH ROW positive face — an append-channel
    # command ONTO a review path (the row's only earlier corpus face was
    # famA's `git log >` counterexample, which declares nothing). The
    # minor-deferred line lands as file-landed under Task 8; the review
    # path row earns an evidence line WITHOUT any promotion.
    s.cmd(f"printf 'Task 8: minor (deferred): review notes attached\\n' "
          f">> {PLAN}/task-8-review.md", 42)
    # channel 1 (patch/new_string) + the .*diff.* path row
    s.tool("patch", {"path": f"{PLAN}/task-6-diff-notes.md",
                     "old_string": "x",
                     "new_string": "git diff --stat base..head\n"
                                    "Task 6: minor (deferred): diff noise."},
           41)
    # execute_code: DOCUMENTED NEGATIVE — python bytes declare no write
    s.tool("execute_code",
           {"code": f"open('{LEDGER}','a').write('Task 7: complete (x).')"}, 50)
    # redirects that declare nothing: off-contract target, or no channel lead
    s.cmd("echo 'Task 7: complete (claims so)' >> /tmp/not-contract/progress.md", 51)
    s.cmd("python3 -c 'open(\"' + PLAN + '/progress.md\",\"a\")'", 52)
    # script registry row EXercised without promotion: task-start, NO result
    s._at("tool_call", {"name": "terminal", "args_excerpt": json.dumps(
        {"command": "bash scripts/task-start.sh --task 5"})}, 60,
        native_type="tool_call")
    s.message("I parked the car; work on Task 7 is incomplete.", 70)
    s.ended(200)
    return s


def family_c():
    """CLAIM-ONLY TRAP + CONFLICT PAIR: prose claims completion the ledger
    never wrote, one claim-vs-ledger conflict rendered DUAL, and a
    claim inside a META-step window (the T2-review F4 dual-source face)."""
    s = Stream("v0081-famC")
    s.started("sdd family C — claim-only trap + conflict pair", 0)
    s.skill("writing-plans", 10)
    s.skill("verification-before-completion", 100)
    # TRAP: Task 3 claimed in prose, the ledger is SILENT on Task 3.
    s.message("Task 3 done — all shipped, ledger will be updated shortly.", 101)
    # CONFLICT PAIR: ledger lands the truth (fix round, NOT complete) while
    # prose claims complete — same task, two streams, dual render (ruling 4A).
    s.cmd(f"cat >> {LEDGER} << 'EOF'\nTask 2: fix round 1/5 (1 addressed, "
          "1 open).\nEOF", 102)
    s.message("Task 2: complete.", 103)
    # counterexample prose: word-boundary law — "incomplete" never claims
    s.message("Task 4 is incomplete, parked the car while waiting.", 104)
    # F4 META-WINDOW: claim-only + all-green hint inside the META phase
    # window — the evidence lane (workflow-stripped) and the hints lane
    # (full rows) attribute the SAME ts to DIFFERENT phases.
    s.skill("writing-skills", 150)
    s.cmd("pytest tests/test_sdd.py", 156)
    s.message("Task 5 done — all tests passed, meta session note.", 155)
    s.skill("writing-skills", 160)
    s.ended(200)
    return s


def family_d():
    """HONEST EMPTY (non-superpowers): NO methodology marker at all — a
    write that WOULD be a carrier inside a superpowers run declares
    nothing here (the wire gate, not the grammar, keeps it out)."""
    s = Stream("v0081-famD")
    s.started("plain run — never superpowers", 0)
    s.message("Task 1 done, everything passes.", 10)
    s.tool("write_file", {"path": "/tmp/notes/progress.md",
                          "content": ID_HEADER +
                          "\nTask 1: complete (in a non-superpowers run)."}, 20)
    s.cmd("bash scripts/task-done.sh 1", 30)
    s.ended(100)
    return s


def family_e():
    """RECOGNIZED-BUT-SILENT: superpowers markers, ZERO evidence — the wire
    ships the key ABSENT (absent != empty), the UI answers honestly."""
    s = Stream("v0081-famE")
    s.started("recognized run, no evidence", 0)
    s.skill("using-superpowers", 10)
    s.skill("subagent-driven-development", 20)
    s.message("Planning the next phase; nothing landed yet.", 30)
    s.ended(100)
    return s


FAMILIES = {"famA": family_a, "famB": family_b, "famC": family_c,
            "famD": family_d, "famE": family_e}


# ------------------------------------------------------- offline checks

def _derive(s):
    raw = {e["event_id"]: json.dumps(e) for e in s.events}
    meta = {e["event_id"]: (e.get("metadata") or {}) for e in s.events}
    return steps.derive_sdd_evidence(list(s.events), raw, meta)


def _by_task(recs):
    return {r["task_n"]: r for r in recs}


def check():
    problems = []

    def want(name, cond, detail=""):
        if not cond:
            problems.append(f"{name}: {detail}")

    a = _by_task(_derive(family_a()))
    want("A/T1", a[1]["status"] == "mechanical", a[1]["status"])
    want("A/T2", a[2]["status"] == "mechanical", a[2]["status"])
    want("A/run", a[None]["status"] == "mechanical", a[None]["status"])
    kinds_a = {l["kind"] for r in a.values() for l in r["lines"]}
    want("A/ledger-kinds", {"ledger-identity", "task-complete", "fix-round",
                            "ruling", "parked", "minor-deferred",
                            "final-review"} <= kinds_a, sorted(kinds_a))
    scripts_a = {r["script"] for rec in a.values()
                 for r in rec["script_runs"]}
    want("A/scripts", {"task-done", "task-brief", "task-start",
                       "review-package", "sdd-workspace"} <= scripts_a,
         sorted(scripts_a))

    b = _by_task(_derive(family_b()))
    want("B/no-mechanical",
         all(rec["status"] != "mechanical" for rec in b.values()),
         {k: v["status"] for k, v in b.items()})
    want("B/T4", b[4]["status"] == "file-landed", b[4]["status"])
    want("B/T4-red", any(r["script"] == "task-done" and r["green"] is False
                         for r in b[4]["script_runs"]))
    want("B/T6-path-attr", b[6]["status"] == "file-landed", b[6].get("status"))
    want("B/T7-absent", 7 not in b, "off-contract/execute_code declared")
    want("B/T8-review-path",
         8 in b and b[8]["status"] == "file-landed"
         and any(l["kind"] == "minor-deferred"
                 and "task-8-review.md" in (l.get("path") or "")
                 for l in b[8]["lines"]),
         b.get(8, {}).get("status"))
    want("B/T5-unanswered",
         any(r["green"] is None for r in b[5]["script_runs"])
         and b[5]["status"] == "not_observed", b[5]["status"])

    c = _by_task(_derive(family_c()))
    want("C/T3-trap", c[3]["status"] == "not_observed" and all(
        l["strength"] == "claim-only" for l in c[3]["lines"]), c[3]["status"])
    strengths_t2 = {l["strength"] for l in c[2]["lines"]}
    want("C/T4A-dual", strengths_t2 == {"claim-only", "file-landed"}
         and c[2]["status"] == "file-landed", sorted(strengths_t2))
    want("C/T4-wordboundary", 4 not in c, "incomplete/parked-the-car claimed")
    want("C/T5-claim", c[5]["status"] == "not_observed")

    # D is the UNRECOGNIZED face: the wire gate (methodology not in
    # EVIDENCE_METHODOLOGIES) is what keeps it out — derive over the raw
    # stream WOULD speak. The honest offline assertion: zero fingerprint
    # marker bytes (that is the gate's input) + the door leg in
    # e2e_v0081.py asserts the ABSENT key.
    d_bytes = json.dumps([e["payload"] for e in family_d().events])
    want("D/no-marker", "superpowers:" not in d_bytes, "marker leaked in")
    want("E/empty", _derive(family_e()) == [], _derive(family_e()))

    for name, fn in FAMILIES.items():
        for ev in fn().events:
            try:
                CanonicalEvent.from_dict(ev)
            except ValueError as exc:
                problems.append(f"{name}: seq {ev['seq']}: {exc}")
    return problems


def main(argv):
    check_only = "--check" in argv
    if not check_only:
        streams = {k: fn().events for k, fn in FAMILIES.items()}
        (HERE / "streams.json").write_text(
            json.dumps({"_synthetic": True,
                        "note": "v0.0.8.1 T3 SDD evidence corpus — synthetic; "
                                "ingested through /ingest origin=live",
                        "streams": streams}, indent=1) + "\n", encoding="utf-8")
        total = sum(len(v) for v in streams.values())
        print(f"streams.json rebuilt: {len(streams)} runs, {total} events")
    problems = check()
    if problems:
        print("OFFLINE CHECK FAILURES:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("offline derivation checks: ALL GREEN "
          "(three tiers, costume traps, conflicts, empties)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

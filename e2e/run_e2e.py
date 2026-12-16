#!/usr/bin/env python3
"""Honest agent-in-the-loop E2E for Argus (12/16).

Runs a REAL client agent (hermes chat + LLM) through a software task with the
argus skills + collector active, then asserts against GROUND TRUTH (the backend
HTTP API + the sqlite DB) that the agent acted correctly. It NEVER trusts the
agent's self-report — the whole point of the 12/16 review was that a finished
run showed 1/7 because the agent under-marked AND falsely claimed it marked all.

Honesty contract:
  * Every assertion reads the backend API / DB, never the agent's summary.
  * The agent-correctness check (did the agent mark EVERY phase?) is the core
    assertion — it fails loudly if the agent under-marked (the 1/7 failure mode).
  * A negative control proves the harness is not a rubber stamp: it also records
    what a PARTIAL-marking run looks like, so "pass" can't be vacuous.

Prereqs (live infra, same as the live-test harness):
  * backend on 127.0.0.1:8230 (ARGUS_DB=/root/argus-livetest-data/argus.db)
  * gateway `hermes gateway run` (HERMES_HOME=/root/argus-demo-home) hosting the
    argus-collector plugin (ARGUS_COLLECTOR_BASE_URL=http://127.0.0.1:8230)
  * hermes venv at /root/.venvs/hermes

Usage:  python3 run_e2e.py            # run the agent + assert
        python3 run_e2e.py --assert-only   # skip the agent run, assert on an
                                           # existing e2e-notecount run
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request

BACKEND = "http://127.0.0.1:8230"
PROFILE_ID = "e2e-notecount"
REPO = "/workspace/artifacts/argus"
DEMO_HOME = "/root/argus-demo-home"
HERMES_BIN = "/root/.venvs/hermes/bin/hermes"
DB_PATH = "/root/argus-livetest-data/argus.db"
WORKDIR = "/tmp/argus-e2e-work"
PROMPT = os.path.join(REPO, "e2e", "prompt-notecount.txt")
SKILLS = ["argus-profile-forge", "argus-progress-mark"]

# ------------------------------------------------------------------ helpers
def _get(path: str):
    with urllib.request.urlopen(BACKEND + path, timeout=10) as r:
        return json.load(r)

def _get_all_events(run_id: str) -> list:
    """Fetch ALL events for a run, paginating — the events endpoint caps
    limit at 500, so a single limit=2000 would 400 (or silently truncate).
    Honest: never miss a stage mark because of a page cap."""
    items, after = [], None
    while True:
        q = f"/api/v1/runs/{run_id}/events?limit=500"
        if after is not None:
            q += f"&after_seq={after}"
        page = _get(q)
        items.extend(page["items"])
        after = page.get("next_after_seq")
        if after is None:
            return items

def log(msg: str) -> None:
    print(f"[e2e] {msg}", flush=True)

# ------------------------------------------------------------------ step 1
def sync_skills() -> None:
    """Copy the FIXED argus skills from the repo into the agent's skill home so
    the agent runs against the post-fix guidance (the demo-home copy is stale)."""
    for s in SKILLS:
        src = os.path.join(REPO, "skills", s)
        dst = os.path.join(DEMO_HOME, "skills", s)
        if not os.path.isdir(src):
            raise SystemExit(f"missing repo skill {src}")
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        log(f"synced skill {s} -> {dst}")
    # honesty guard: prove the fix actually landed in the synced copy
    pm = open(os.path.join(DEMO_HOME, "skills", "argus-progress-mark", "SKILL.md")).read()
    pf = open(os.path.join(DEMO_HOME, "skills", "argus-profile-forge", "SKILL.md")).read()
    assert "Report honestly" in pm, "progress-mark fix NOT in demo-home (stale sync)"
    assert "Path form" in pf or "VERBATIM" in pf, "profile-forge path-form fix NOT in demo-home"
    log("honesty guard: fixed-skill markers present in demo-home")

# ------------------------------------------------------------------ step 2
def launch_agent() -> subprocess.Popen:
    """Launch the REAL client agent in the background; return the Popen.
    `env` is a FRESH dict (not os.environ) so no inherited HERMES_* leaks in —
    the isolation the gateway recipe requires."""
    env = {
        "HOME": "/root/argus-demo-runhome",
        "HERMES_HOME": DEMO_HOME,
        "ARGUS_DATA": "/root/argus-livetest-data",
        "ARGUS_COLLECTOR_BASE_URL": BACKEND,
        "ARGUS_COLLECTOR_PROFILE": "livetest-sandbox",
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
    }
    os.makedirs(WORKDIR, exist_ok=True)
    logf = open(os.path.join(WORKDIR, "agent.log"), "w")
    log(f"launching agent (workdir={WORKDIR}, log={WORKDIR}/agent.log)")
    p = subprocess.Popen(
        [HERMES_BIN, "chat", "--query-file", PROMPT, "--oneshot",
         "--accept-hooks", "--max-turns", "80", "--run-budget", "2400"],
        cwd=WORKDIR, env=env, stdout=logf, stderr=subprocess.STDOUT,
    )
    return p

# ------------------------------------------------------------------ step 3
def wait_for_run(timeout_s: int = 1500):
    """Poll the backend until the e2e run appears (agent imported a profile)."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            runs = _get("/api/v1/runs")["items"]
            hit = [r for r in runs if r.get("profile_id") == PROFILE_ID]
            if hit:
                log(f"run appeared: {hit[0]['run_id'][:13]} (status={hit[0].get('status')})")
                return hit[0]
        except Exception as e:  # backend blip — keep polling
            log(f"poll error: {e}")
        time.sleep(5)
    raise SystemExit("TIMEOUT: e2e run never appeared (agent did not import a profile)")

# ------------------------------------------------------------------ step 4
def find_run() -> dict | None:
    runs = _get("/api/v1/runs")["items"]
    hit = [r for r in runs if r.get("profile_id") == PROFILE_ID]
    # the run with the most events is the real one (shells have few)
    best = None
    for r in hit:
        try:
            n = len(_get_all_events(r["run_id"]))
        except Exception:
            n = 0
        if best is None or n > best[1]:
            best = (r, n)
    return best[0] if best else None

def db_crosscheck(run_id: str) -> dict:
    """Independent ground-truth cross-check straight off the sqlite store —
    NOT via the API, so a backend read-bug can't make the e2e pass falsely."""
    con = sqlite3.connect(DB_PATH)
    try:
        n = lambda sql, *p: con.execute(sql, p).fetchone()[0]
        return {
            "canonical_events": n("SELECT COUNT(*) FROM canonical WHERE run_id=?", run_id),
            "stage_markers": n("SELECT COUNT(*) FROM canonical WHERE run_id=? AND kind='stage_marker'", run_id),
            "artifact_decls": n("SELECT COUNT(*) FROM artifact_decl WHERE run_id=?", run_id),
            "bound_to_profile": n("SELECT COUNT(*) FROM run_profile_bind WHERE run_id=? AND profile_id=?", run_id, PROFILE_ID),
        }
    finally:
        con.close()

# ------------------------------------------------------------------ step 5
def assert_ground_truth(run: dict) -> dict:
    """Assert against the backend API + an independent DB cross-check.
    Returns a results dict. Field names match the REAL run_detail shape:
    steps.phases == [{phase, status(done|observed|unobserved), span, instances}]."""
    run_id = run["run_id"]
    res = {}

    # A1: the run is bound to the VALID profile (API profile_id)
    detail = _get(f"/api/v1/runs/{run_id}")
    res["A1_run_bound"] = detail.get("profile_id") == PROFILE_ID
    res["profile_id"] = detail.get("profile_id")

    # A2: events flowed (the collector observed the agent)
    events = _get_all_events(run_id)
    kinds = {}
    for e in events:
        kinds[e.get("kind")] = kinds.get(e.get("kind"), 0) + 1
    res["A2_events"] = len(events)
    res["kinds"] = kinds

    # A3: the agent EMITTED marks (stage_marker > 0) — mechanism check
    res["A3_stage_markers"] = kinds.get("stage_marker", 0)

    # A4 (CORE — agent correctness): EVERY phase DONE. A phase is "done" iff
    # its declared done_when is satisfied by the run's OWN evidence (the agent's
    # mark-phase gate markers). This is the exact 1/7 assertion: under-marking
    # => fewer than total done => FAIL.
    steps = detail.get("steps") or {}
    phases = steps.get("phases") or []
    total = len(phases)
    done = sum(1 for p in phases if p.get("status") == "done")
    observed = sum(1 for p in phases if p.get("status") == "observed")
    res["A4_phases_total"] = total
    res["A4_done"] = done
    res["A4_observed"] = observed
    res["A4_all_done"] = (total > 0 and done == total)
    res["A4_phase_states"] = {p.get("phase"): p.get("status") for p in phases}

    # A5: progress honesty — the fraction the dashboard would render (done/total)
    res["A5_progress"] = f"{done}/{total}" if total else "n/a"

    # A6: artifact path-form (③) — total matched instances across phases. >0
    # means declared artifact paths matched stored paths byte-for-byte.
    res["A6_instances"] = sum(len(p.get("instances") or []) for p in phases)

    # Independent DB cross-check (does NOT go through the API)
    res["db"] = db_crosscheck(run_id)
    return res

# ------------------------------------------------------------------ report
def report(res: dict, agent_rc: int | None) -> int:
    print("\n" + "=" * 64)
    print("E2E RESULTS — ground truth (backend API + independent DB cross-check,")
    print("NOT the agent's self-report)")
    print("=" * 64)
    ok = True
    def check(name, passed, detail=""):
        nonlocal ok
        ok = ok and passed
        print(f"  [{'PASS' if passed else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    check("A1 run bound to valid profile", res["A1_run_bound"], f"profile_id={res['profile_id']}")
    check("A2 collector observed events", res["A2_events"] > 0,
          f"events={res['A2_events']} kinds={res['kinds']}")
    check("A3 agent emitted stage marks", res["A3_stage_markers"] > 0,
          f"stage_markers={res['A3_stage_markers']}")
    check("A4 CORE: agent marked EVERY phase done", res["A4_all_done"],
          f"{res['A4_done']}/{res['A4_phases_total']} done, {res['A4_observed']} observed  states={res['A4_phase_states']}")
    db = res["db"]
    # honesty: the DB cross-check must AGREE with the API (no fabricated read)
    db_agree = (db["stage_markers"] == res["A3_stage_markers"]
                and db["bound_to_profile"] == (1 if res["A1_run_bound"] else 0))
    check("A7 DB cross-check agrees with API", db_agree,
          f"db={db}")
    print(f"  [info] A5 progress={res['A5_progress']}  A6 artifact instances={res['A6_instances']}")
    print(f"  [info] agent exit={agent_rc}")
    print("=" * 64)
    print("VERDICT:", "PASS — agent acted correctly + chain is honest" if ok
          else "FAIL — the FAIL line(s) above show agent under-marking or a broken chain")
    return 0 if ok else 1

def negative_control() -> int:
    """Prove the harness is NOT a rubber stamp: run the SAME assertions against
    a known under-marked run and verify the harness reports FAIL. If it 'passed'
    a run whose phases are not all done, the e2e would be dishonest."""
    run = find_run()
    if run is None:
        print(f"[neg-ctl] no run for profile_id={PROFILE_ID} — cannot demonstrate "
              f"(pass --profile-id <a under-marked run>)")
        return 1
    res = assert_ground_truth(run)
    core_pass = (res["A1_run_bound"] and res["A3_stage_markers"] > 0
                 and res["A4_all_done"])
    caught = not core_pass
    print("[neg-ctl] same assertions against a (possibly) under-marked run "
          f"profile_id={PROFILE_ID}:")
    print(f"[neg-ctl]   A3 stage_markers={res['A3_stage_markers']}  "
          f"A4 {res['A4_done']}/{res['A4_phases_total']} done  "
          f"states={res['A4_phase_states']}")
    print(f"[neg-ctl]   harness core verdict = {'FAIL' if caught else 'PASS'}")
    if caught:
        print("[neg-ctl] PASS — harness correctly REFUSES an under-marked run "
              "(not a rubber stamp)")
        return 0
    print("[neg-ctl] this run is fully marked; pick a under-marked --profile-id "
          "to demonstrate the catch")
    return 1


# ------------------------------------------------------------------ main
def main() -> int:
    global PROFILE_ID
    ap = argparse.ArgumentParser()
    ap.add_argument("--assert-only", action="store_true",
                    help="skip the agent run; assert on an existing run")
    ap.add_argument("--profile-id", default=PROFILE_ID,
                    help="target run's profile_id (default e2e-notecount)")
    ap.add_argument("--negative-control", action="store_true",
                    help="run the assertions against a under-marked run and "
                         "verify the harness reports FAIL (proves it is not a "
                         "rubber stamp)")
    args = ap.parse_args()
    PROFILE_ID = args.profile_id

    if args.negative_control:
        return negative_control()

    if not args.assert_only:
        sync_skills()
        proc = launch_agent()
        run = wait_for_run()
        # let the agent finish (it may keep marking/writing after the run appears)
        try:
            agent_rc = proc.wait(timeout=1800)
        except subprocess.TimeoutExpired:
            agent_rc = None
            log("agent did not exit within 1800s; asserting on current state")
        log(f"agent exited rc={agent_rc}")
    else:
        agent_rc = None

    run = find_run()
    if run is None:
        print(f"FAIL: no {PROFILE_ID} run found in the backend")
        return 1
    res = assert_ground_truth(run)
    return report(res, agent_rc)

if __name__ == "__main__":
    sys.exit(main())
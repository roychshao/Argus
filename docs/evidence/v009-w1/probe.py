#!/usr/bin/env python3
"""W1 probe: boot the real server face over the worktree code, seed demo 42,
ingest sdd_home, report which runs carry steps/tasks/rework keys."""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_W1_ROOT", str(Path(__file__).resolve().parents[3])))
DIST = ROOT / "web" / "dist"
sys.path.insert(0, str(ROOT))
from argus.demo import seed as demo_seed  # noqa: E402

TMP = Path("/tmp/argus-w1-probe")
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"
demo_seed(DB, seed_value=42)

PORT = int(os.environ.get("ARGUS_W1_PORT", "8971"))
srv = TMP / "serve.py"
srv.write_text(
    "import sys\n"
    f"sys.path.insert(0, '{ROOT}')\n"
    "from argus.backend.app import build_app\n"
    "import uvicorn\n"
    f"uvicorn.run(build_app(), host='127.0.0.1', port={PORT}, log_level='warning')\n",
    encoding="utf-8")
proc = subprocess.Popen([sys.executable, str(srv)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        env=dict(os.environ, ARGUS_DB=str(DB), ARGUS_DATA=str(TMP),
                                ARGUS_WEB_DIST=str(DIST)))


def api(path, payload=None):
    req = urllib.request.Request(
        base + path,
        data=None if payload is None else json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, json.loads(r.read())


base = f"http://localhost:{PORT}"
try:
    for _ in range(80):
        try:
            if api("/api/v1/instance")[0] == 200:
                break
        except Exception:
            time.sleep(0.25)
    streams = json.loads((ROOT / "fixtures/synthetic/sdd_home/streams.json")
                         .read_text(encoding="utf-8"))["streams"]
    for fam, evs in streams.items():
        api("/ingest", {"events": evs, "origin": "live"})
    st, first = api("/api/v1/runs?limit=100")
    runs = {r["run_id"]: r for r in first["items"]}
    cur = first.get("next_cursor")
    while cur:
        st, nxt = api(f"/api/v1/runs?limit=100&cursor={cur}")
        runs.update({r["run_id"]: r for r in nxt["items"]})
        cur = nxt.get("next_cursor")
    out = []
    for rid, r in runs.items():
        st, d = api(f"/api/v1/runs/{urllib.parse.quote(rid)}")
        rw = d.get("rework")
        out.append({"run_id": rid, "methodology": r.get("methodology"),
                    "recognition": r.get("recognition"),
                    "status": r.get("status"),
                    "steps": bool(d.get("steps")),
                    "order_notes": len((d.get("steps") or {}).get("order_notes", [])),
                    "tasks": bool(d.get("tasks")),
                    "task_n": len((d.get("tasks") or {}).get("items", [])),
                    "rework": bool(rw),
                    "rework_instances": (rw or {}).get("summary", {}).get("instances", 0),
                    "by_signal": (rw or {}).get("summary", {}).get("by_signal"),
                    "stages": len(d.get("stages", []))})
    print(json.dumps({"count": len(runs), "runs": out}, indent=1))
    # full sample of one rework run
    for o in out:
        if o["rework"]:
            st, d = api(f"/api/v1/runs/{urllib.parse.quote(o['run_id'])}")
            Path("/tmp/argus-w1-probe/rework-sample.json").write_text(
                json.dumps(d["rework"], indent=1))
            break
finally:
    proc.terminate()
    proc.wait(timeout=10)

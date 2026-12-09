#!/usr/bin/env python3
"""Z-R capture v2 — one process, all faces, deterministic-old ids.

Writes into --out:
  new_run_detail.dark.json / new_run_detail.lit.json  (same store: pure insertion pair)
  old_run_detail.dark.json / old_run_detail.lit.json  (deterministic ids: byte-comparable)
"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, "/workspace/artifacts/argus/.superpowers/wt-zr1")
from fastapi.testclient import TestClient
import argus.deviations as deviations
import argus.skill_def as skill_def
from argus.backend.app import create_app
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.backend.query import run_detail
from argus.backend.ingest import ingest_events
from collector.mapper import CollectorMapper

ROOT = Path("/workspace/artifacts/argus/.superpowers/wt-zr1")
SKILL = (ROOT / "tests/fixtures/skills/fake-user-skill/SKILL.md").read_text("utf-8")
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)

def w(name, d):
    (out / name).write_text(json.dumps(d, ensure_ascii=False, sort_keys=True,
                                        indent=1), "utf-8")

# --- NEW live run through the REAL HTTP door (post-B1 collector arm) ---
db = out / "new.db"; db.unlink(missing_ok=True)
store = Store(db)
client = TestClient(create_app(store, EventBus()))
m = CollectorMapper()
sid = "zr-new"
evs = m.map_hook("on_session_start", session_id=sid, model="m")
evs += m.map_hook("pre_tool_call", session_id=sid, tool_name="skill_view",
                  args={"name": "fake-user-skill"}, tool_call_id=f"{sid}-c1")
# declared step 1 (read + restate) NEVER occurs in-window -> the skipped leg
evs += m.map_hook("post_tool_call", session_id=sid, tool_name="skill_view",
                  result=SKILL, status="ok", duration_ms=3, tool_call_id=f"{sid}-c1")
evs += m.map_hook("pre_tool_call", session_id=sid, tool_name="terminal",
                  args={"command": "pytest tests/test_x"}, tool_call_id=f"{sid}-c2")
evs += m.map_hook("post_tool_call", session_id=sid, tool_name="terminal",
                  result="12 passed in 2.1s", status="ok", duration_ms=2100,
                  tool_call_id=f"{sid}-c2")
evs += m.map_hook("on_session_end", session_id=sid, completed=True)
r = client.post("/ingest", json={"events": evs, "origin": "live"})
assert r.status_code == 200, r.text
SHIPPED = deviations.DEVIATIONS_WIRE
w("new_run_detail.shipped.json", run_detail(store, sid))
deviations.DEVIATIONS_WIRE = not SHIPPED
w("new_run_detail.inverted.json", run_detail(store, sid))
deviations.DEVIATIONS_WIRE = SHIPPED
d = run_detail(store, sid)
print("NEW lit:", {k: len(v) if isinstance(v, list) else v
                   for k, v in d.items()
                   if k in ("deviations", "sequences", "skill_contracts")})
if "deviations" in d:
    print("  rows:", json.dumps(d["deviations"], ensure_ascii=False)[:700])
if "sequences" in d:
    print("  seq:", json.dumps(d["sequences"], ensure_ascii=False)[:400])

# --- OLD excerpt-era run: EXACT pre-B1 writer face (fold+cap400), det ids ---
legacy = " ".join(SKILL.split())[:400]
db2 = out / "old.db"; db2.unlink(missing_ok=True)
store2 = Store(db2)
seqn = 0; events = []; twins = []
def add(kind, payload, raw=None):
    global seqn
    seqn += 1
    ts = format(1764460800000, "012x")
    h = hashlib.sha256(f"zr-old:{seqn}".encode()).hexdigest()
    eid = f"{ts[:8]}-{ts[8:12]}-7{h[:3]}-a{h[3:6]}-{h[6:18]}"
    ev = {"event_id": eid,
          "occurred_at": "2026-12-05T00:00:%02d+00:00" % seqn,
          "source": {"runtime": "hermes", "native_id": f"o{seqn}",
                     "native_type": "probe", "raw_ref": f"raw://live/{eid}"},
          "trace": {"run_id": "zr-old"}, "seq": seqn, "kind": kind,
          "payload": payload, "metadata": {}}
    events.append(ev)
    if raw is not None:
        twins.append({"ref": ev["source"]["raw_ref"],
                      "raw": {"raw_id": ev["source"]["raw_ref"],
                              "received_at": ev["occurred_at"],
                              "dataset_id": "live", "runtime": "hermes",
                              "native_id": ev["source"]["native_id"],
                              "payload": dict(raw)}})
    return ev
add("run_started", {"title": "pre-B1 era run"})
add("tool_call", {"name": "skill_view",
                  "args_excerpt": json.dumps({"name": "fake-user-skill"})})
add("tool_result", {"name": "skill_view", "ok": True, "text_excerpt": legacy},
    raw={"session_id": "zr-old-s", "role": "tool",
         "tool_name": "skill_view", "content": legacy})
add("tool_call", {"name": "terminal", "args_excerpt": "pytest tests/test_x"})
add("tool_result", {"name": "terminal", "ok": True,
                    "text_excerpt": "12 passed in 2.1s"},
    raw={"session_id": "zr-old-s", "role": "tool",
         "tool_name": "terminal", "content": "12 passed in 2.1s"})
add("run_status", {"status": "done"})
code, body = ingest_events(store2, {"events": events, "origin": "live",
                                    "_raw_twins": twins})
assert code == 200, (code, body)
w("old_run_detail.shipped.json", run_detail(store2, "zr-old"))
deviations.DEVIATIONS_WIRE = not SHIPPED
w("old_run_detail.inverted.json", run_detail(store2, "zr-old"))
d2 = run_detail(store2, "zr-old")
print("OLD shipped:", [k for k in ("deviations","sequences","skill_contracts") if k in d2], "shipped-flag:", SHIPPED)
deviations.DEVIATIONS_WIRE = SHIPPED

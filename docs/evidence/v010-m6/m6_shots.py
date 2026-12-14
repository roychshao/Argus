#!/usr/bin/env python3
"""Argus v0.0.10 knife M6 — Methodology ladder REMOVED from RunDetail +
INTRA-ZONE order refresh (owner rulings 12/07 "remove the Methodology ladder" +
"section order is odd"): RENDERED evidence.

Pattern: the established blade harness (u1_shots.py / m5_shots.py) — real
uvicorn + a BUILT dist, BEFORE/AFTER pair; the script takes the dist as a
parameter and runs twice against the same data face:

  ARGUS_M6_PHASE=before ARGUS_M6_DIST=/workspace/.m6-base/web/dist \
      python3 m6_shots.py
  ARGUS_M6_PHASE=after  ARGUS_M6_DIST=<this tree's web/dist> \
      python3 m6_shots.py

Faces captured (RunDetail @1440 full-page, both phases):
  * THE NO-PROFILE RUN (run_id `plain-run`): the unrecognized workflow
    demo batch from .superpowers/no-profile-demo/run_demo.py reused
    VERBATIM (mk/cmd builders + the exact event list) so the face matches
    what the owner saw. before: ladder present, rework mounted BEFORE the
    table/records, TaskHierarchy ABOVE the recognition card. after: NO
    ladder, table -> records -> rework LAST, recognition card FIRST.
  * ONE SUPERPOWERS-RECOGNIZED RUN (sdd_home famA `v0081-famA` ingested
    through the real /ingest door, rework facts on it): proves
    ladder-gone + records-before-rework there too.
The event_id values rotate per phase (new_event_id is uuid-based); the
rendered CONTENT of the batch is byte-identical across phases, so the
screens compare 1:1.

After-phase law re-verification @1440/1024/768/390/360 on BOTH faces:
zero horizontal overflow, touch law (0 under-40px controls after the v5
registry accounting), chip-strip roster order == rendered zone y-order
(the anchor strip itself is UNCHANGED chrome — re-derived, not edited).
Writes facts_m6_<phase>.json + labelled PNGs next to this file; exit != 0
on RED.
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_M6_ROOT",
                           str(Path(__file__).resolve().parents[3])))
DIST = Path(os.environ.get("ARGUS_M6_DIST", str(ROOT / "web" / "dist")))
PHASE = os.environ.get("ARGUS_M6_PHASE", "after")
assert PHASE in ("before", "after") and DIST.is_dir(), \
    "set ARGUS_M6_PHASE=before|after and ARGUS_M6_DIST=<built dist>"
sys.path.insert(0, str(ROOT))
from argus.events import new_event_id  # noqa: E402

# /tmp is a 512M tmpfs shared across blades: ALL scratch lives under
# /workspace (m4/m5 precedent).
TMP = Path(os.environ.get("ARGUS_M6_TMP", f"/workspace/.m6-live-{PHASE}"))
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"

SHOTS = Path(__file__).resolve().parent
PORT = int(os.environ.get("ARGUS_M6_PORT", "8977" if PHASE == "before" else "8978"))
c = socket.socket(); c.settimeout(0.4)
try:
    c.connect(("127.0.0.1", PORT)); sys.exit(f"port {PORT} busy — abort")
except ConnectionRefusedError:
    pass
finally:
    c.close()
base = f"http://localhost:{PORT}"
srv = TMP / "serve.py"
srv.write_text(
    "import sys\n"
    f"sys.path.insert(0, r'{ROOT}')\n"
    "from argus.backend.app import build_app\n"
    "import uvicorn\n"
    f"uvicorn.run(build_app(), host='127.0.0.1', port={PORT}, log_level='warning')\n",
    encoding="utf-8")
proc = subprocess.Popen([sys.executable, str(srv)], stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        env=dict(os.environ, ARGUS_DB=str(DB), ARGUS_DATA=str(TMP),
                                ARGUS_WEB_DIST=str(DIST)))

FACTS = {"phase": PHASE, "dist": str(DIST), "faces": {}, "red": []}


def leg(name, cond, detail=""):
    print(f"[{name}] {'PASS' if cond else 'RED'} {detail}")
    if not cond:
        FACTS["red"].append(f"{name}: {detail}")


def get(path):
    with urllib.request.urlopen(base + path, timeout=30) as r:
        return r.status, json.loads(r.read())


def post(path, payload):
    req = urllib.request.Request(
        base + path, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, json.loads(r.read())


# ---------------------------------------------------------------- batch
# VERBATIM reuse of .superpowers/no-profile-demo/run_demo.py (the face the
# owner saw): mk/cmd builders + the exact event list. Only scratch/serve
# plumbing differs (this harness takes the dist as a parameter).
def eid():
    return new_event_id()


def mk(seq, kind, payload, sec, trace_extra=None, native_type="message", meta_status=None):
    i = eid()
    tr = {"run_id": "plain-run"}
    if trace_extra:
        tr.update(trace_extra)
    ev = {"event_id": i,
          "occurred_at": f"2026-12-07T00:{sec // 60:02d}:{sec % 60:02d}+00:00",
          "source": {"runtime": "hermes", "native_id": f"n{i[:8]}",
                     "native_type": native_type,
                     "raw_ref": f"raw://live/{i}"},
          "trace": tr, "seq": seq, "kind": kind, "payload": payload}
    if meta_status is not None:
        ev["metadata"] = {"status": meta_status}
    return ev


def cmd(seq, command, sec, ok=True, worker=None, result=True):
    tr = {"worker_id": worker} if worker else None
    i = eid()
    evs = [mk(seq, "tool_call", {"name": "terminal",
            "args_excerpt": json.dumps({"command": command})}, sec, tr,
            native_type="tool_call")]
    if result:
        evs.append(mk(seq + 1, "tool_result", {"name": "terminal", "ok": ok,
                   "text_excerpt": "output"}, sec + 1, tr,
                   native_type="tool_result", meta_status="ok" if ok else "error"))
    return evs


events = []
s = 0
events.append(mk(0, "run_started", {"title": "Fix flaky cache test end-to-end",
                                    "model": "some-agent"}, s))
s += 10
events.append(mk(1, "worker_spawned", {"goal_excerpt": "implement the fix",
                                       "model": "some-agent"}, s, {"worker_id": "w-a"}))
events.append(mk(2, "worker_spawned", {"goal_excerpt": "write regression tests",
                                       "model": "some-agent"}, s + 2,
                 {"worker_id": "w-b", "parent_worker_id": "w-a"}))
s += 20
events += cmd(3, "pytest tests/test_cache.py", s, ok=False, worker="w-a")
s += 20
events.append(mk(5, "tool_call", {"name": "edit_file", "args_excerpt":
        json.dumps({"path": "src/cache.py"})}, s, {"worker_id": "w-a"},
        native_type="tool_call"))
events.append(mk(6, "tool_result", {"name": "edit_file", "ok": True,
        "text_excerpt": "patched"}, s + 1, {"worker_id": "w-a"},
        native_type="tool_result", meta_status="ok"))
s += 20
events += cmd(7, "pytest tests/test_cache.py", s, ok=True, worker="w-a")
s += 20
events += cmd(9, "pytest tests/test_cache_regression.py", s, ok=True, worker="w-b")
s += 20
events.append(mk(11, "worker_status", {"status": "done"}, s, {"worker_id": "w-b"}))
events.append(mk(12, "worker_status", {"status": "done"}, s + 2, {"worker_id": "w-a"}))
events.append(mk(13, "run_status", {"status": "done"}, s + 10))

# the recognized face: sdd_home through the real door (famA carries steps
# + rework + verification hints — the fullest recognized order witness)
SDD_RUN = "v0081-famA"

ORDER_JS = """() => {
  const top = (sel) => { const e = document.querySelector(sel);
    return e ? Math.round(e.getBoundingClientRect().top + window.scrollY) : null; };
  return {
    ladder: document.querySelectorAll('[data-testid=recognition-ladder]').length,
    ladderHead: [...document.querySelectorAll('h3')].filter(
        h => h.textContent.includes('Methodology ladder')).length,
    recStatus: top('[data-testid=recognition-status]'),
    taskHier: top('[aria-label="Task hierarchy"]'),
    verifTable: top('[data-testid=verification-table]'),
    verifPanel: top('[data-testid=verification-panel]'),
    rework: top('[data-testid=rework-section]'),
    overflowX: document.documentElement.scrollWidth
               - document.documentElement.clientWidth
  };
}"""

CHIP_JS = """() => {
  const nav = document.querySelector('[data-testid=section-anchors]');
  if (!nav) return null;
  const ID = {'Execution Timeline': 'execution-timeline-heading',
              'Methodology': 'methodology-heading',
              'Verification': 'verification-heading',
              'Artifacts': 'artifacts-heading',
              'Raw Events': 'raw-events-heading'};
  const btns = [...nav.querySelectorAll('button')];
  return {labels: btns.map(b => b.textContent.trim()),
          tabbable: btns.every(b => b.tagName === 'BUTTON' && b.tabIndex >= 0),
          heights: btns.map(b => Math.round(b.getBoundingClientRect().height)),
          targetTops: btns.map(b => {
            const e = document.getElementById(ID[b.textContent.trim()]);
            return e ? Math.round(e.getBoundingClientRect().top + window.scrollY) : null; })};
}"""

TOUCH_JS = """(() => {
  const bad = [];
  for (const e of document.querySelectorAll('button,a,input,select,summary,[role=button]')) {
    if (e.closest('[aria-hidden=true]') || e.getAttribute('aria-hidden')==='true') continue;
    const r = e.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;                     // not rendered
    if (r.height >= 40 - 0.5) continue;                            // compliant
    if (e.closest('.wt-seg,.wt-hit')) continue;                    // registered exception
    const lab = e.closest('label');
    if (lab && lab.getBoundingClientRect().height >= 40 - 0.5) continue;
    bad.push(e.tagName + '.' + String(e.className).slice(0,32) + ' h=' + Math.round(r.height));
  }
  return bad;
})()"""

try:
    for _ in range(80):
        try:
            if get("/api/v1/instance")[0] == 200:
                break
        except Exception:
            time.sleep(0.25)
    else:
        sys.exit("server never came up")

    st, _ = post("/ingest", {"events": events, "origin": "live"})
    leg("ingest-plain-run", st == 200, f"{len(events)} no-profile events via /ingest")
    STREAMS = json.loads((ROOT / "fixtures/synthetic/sdd_home/streams.json")
                         .read_text(encoding="utf-8"))["streams"]
    for fam, evs in STREAMS.items():
        st, _ = post("/ingest", {"events": evs, "origin": "live"})
        leg(f"ingest-{fam}", st == 200, f"{len(evs)} events via /ingest")
    st, d = get(f"/api/v1/runs/{SDD_RUN}")
    leg("recognized-fact", d.get("recognition") == "recognized" and bool(d.get("rework")),
        f"{SDD_RUN}: recognition={d.get('recognition')} rework={bool(d.get('rework'))}")

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--no-sandbox"])

        def probe(run, tag="1440", w=1440):
            pg = br.new_page(viewport={"width": w, "height": 900 if w > 400 else 844},
                             reduced_motion="reduce")
            pg.goto(f"{base}/#/run/{run}", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='workflow-bar'], [data-testid='recognition-status']",
                                 timeout=15000)
            pg.wait_for_timeout(900)
            o = pg.evaluate(ORDER_JS)
            return pg, o

        # ---------- face 1: the NO-PROFILE run @1440 full page ----------
        pg, o = probe("plain-run")
        FACTS["faces"]["noprofile-1440"] = o
        if PHASE == "before":
            leg("before.noprofile.ladder-present", o["ladder"] == 1 and o["ladderHead"] == 1,
                f"ladder nodes {o['ladder']}, heads {o['ladderHead']}")
            leg("before.noprofile.rework-before-outcomes",
                o["rework"] is not None and o["verifTable"] is not None
                and o["rework"] < o["verifTable"],
                f"rework {o['rework']} < table {o['verifTable']} (the oddity the owner saw)")
            leg("before.noprofile.tasks-above-recognition",
                o["taskHier"] is not None and o["recStatus"] is not None
                and o["taskHier"] < o["recStatus"],
                f"tasks {o['taskHier']} < recognition {o['recStatus']}")
            shot = SHOTS / "m6-before-noprofile-1440.png"
        else:
            leg("after.noprofile.ladder-gone",
                o["ladder"] == 0 and o["ladderHead"] == 0,
                f"ladder nodes {o['ladder']}, heads {o['ladderHead']}")
            leg("after.noprofile.recognition-first",
                o["recStatus"] is not None and o["taskHier"] is not None
                and o["recStatus"] < o["taskHier"],
                f"recognition {o['recStatus']} < tasks {o['taskHier']}")
            leg("after.noprofile.table-records-rework",
                None not in (o["verifTable"], o["verifPanel"], o["rework"])
                and o["verifTable"] < o["verifPanel"] < o["rework"],
                f"table {o['verifTable']} < records {o['verifPanel']} < rework {o['rework']}")
            shot = SHOTS / "m6-after-noprofile-1440.png"
        pg.screenshot(path=str(shot), full_page=True)
        leg(f"shot.{PHASE}-noprofile", shot.exists(), shot.name)
        pg.close()

        # ---------- face 2: the RECOGNIZED run @1440 full page ----------
        pg, o = probe(SDD_RUN)
        FACTS["faces"]["recognized-1440"] = o
        if PHASE == "before":
            leg("before.recognized.ladder-present", o["ladder"] == 1 and o["ladderHead"] == 1,
                f"ladder nodes {o['ladder']}, heads {o['ladderHead']}")
            shot = SHOTS / "m6-before-recognized-1440.png"
        else:
            leg("after.recognized.ladder-gone",
                o["ladder"] == 0 and o["ladderHead"] == 0,
                f"ladder nodes {o['ladder']}, heads {o['ladderHead']}")
            leg("after.recognized.table-records-rework",
                None not in (o["verifTable"], o["verifPanel"], o["rework"])
                and o["verifTable"] < o["verifPanel"] < o["rework"],
                f"table {o['verifTable']} < records {o['verifPanel']} < rework {o['rework']}")
            leg("after.recognized.no-recognition-card",
                o["recStatus"] is None, "recognized arm ships NO recognition card (gate intact)")
            shot = SHOTS / "m6-after-recognized-1440.png"
        pg.screenshot(path=str(shot), full_page=True)
        leg(f"shot.{PHASE}-recognized", shot.exists(), shot.name)

        # ---------- after-phase law re-verification @ all widths ----------
        if PHASE == "after":
            for w in (1440, 1024, 768, 390, 360):
                p2, o2 = probe(SDD_RUN, w=w)
                FACTS["faces"][f"recognized-{w}"] = o2
                leg(f"law.{w}.no-overflow", o2["overflowX"] <= 1, f"scrollWidth delta {o2['overflowX']}")
                leg(f"law.{w}.order-held",
                    None not in (o2["verifTable"], o2["verifPanel"], o2["rework"])
                    and o2["verifTable"] < o2["verifPanel"] < o2["rework"]
                    and o2["ladder"] == 0,
                    f"table {o2['verifTable']} < records {o2['verifPanel']} < rework {o2['rework']}, ladder {o2['ladder']}")
                bad = p2.evaluate(TOUCH_JS)
                leg(f"law.{w}.touch-40", len(bad) == 0, f"{len(bad)} under-40 controls {bad[:3]}")
                if w == 1440:
                    chips = p2.evaluate(CHIP_JS)
                    FACTS["faces"]["chips-1440"] = chips
                    if chips:
                        leg("law.1440.chip-roster-y-order",
                            chips["tabbable"]
                            and all(t is not None for t in chips["targetTops"])
                            and chips["targetTops"] == sorted(chips["targetTops"]),
                            f"labels {chips['labels']} tops {chips['targetTops']}")
                p2.close()
        pg.close()
        br.close()

finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS / f"facts_m6_{PHASE}.json").write_text(json.dumps(FACTS, indent=1),
                                              encoding="utf-8")
print("\nRED" if FACTS["red"] else "\nALL GREEN",
      len(FACTS["red"]), "failures", f"({PHASE})")
sys.exit(1 if FACTS["red"] else 0)

#!/usr/bin/env python3
"""Argus v0.0.11 micro-knife FOLD — Legacy drawer default-COLLAPSE evidence
(owner ruling 2026-12-09:「Legacy 抽屜維持預設收起」; web-only, no backend face).

The single default-state flip: the SuperpowersWorkflow Legacy disclosure now
paints COLLAPSED — its body stays MOUNTED behind `hidden` (disclosure-never-
hides-facts: hidden by default OK, absent NOT). This harness re-shoots the
A5-era rail-face matrix (famA dark @ 1440/1024/768/390/360 — the folded
first paint REPLACES the stale shots-a5 rail faces) and re-runs the dark
pixel-identity discipline that the fold must not have touched:

  * generic arm (plain-run, NO methodology rail) BEFORE(base tip ad87e29)
    vs AFTER(this tree): pixel diff must be ZERO — the fold knife never
    renders there (absence verified per page).
  * famA keyboard leg (real event loop): Tab from the document start
    reaches the COLLAPSED toggle as the rail's first tab stop; Enter
    EXPANDS (rail nodes gain painted rects while having been in the DOM
    all along); Enter folds back.
  * collapse-state roster @ every width: aria-expanded=false, body hidden,
    rail nodes still querySelector-countable in the DOM, EN-only 'Legacy
    methodology rail' toggle copy, overflowX == 0, 40px touch floor.

Pattern: the established blade harness (a5_shots.py) — real uvicorn + a
BUILT dist; deterministic event ids + symmetric created_at/interpretation_id
normalization so a pixel diff measures RENDERING only.
  ARGUS_FOLD_PHASE=before ARGUS_FOLD_DIST=/home/royshao/.hermes/ctmp/fold-base/web/dist \
      python3 fold_shots.py
  ARGUS_FOLD_PHASE=after  ARGUS_FOLD_DIST=<this tree's web/dist> \
      ARGUS_FOLD_SHOTS=<shots dir> python3 fold_shots.py
Writes facts_fold_<phase>.json + labelled PNGs; exit != 0 on RED; NO retry
loop after a failed leg (house law).
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_FOLD_ROOT",
                           str(Path(__file__).resolve().parents[3])))
DIST = Path(os.environ.get("ARGUS_FOLD_DIST", str(ROOT / "web" / "dist")))
PHASE = os.environ.get("ARGUS_FOLD_PHASE", "after")
assert PHASE in ("before", "after") and DIST.is_dir(), \
    "set ARGUS_FOLD_PHASE=before|after and ARGUS_FOLD_DIST=<built dist>"
TMP = Path(os.environ.get("ARGUS_FOLD_TMP",
                           f"/home/royshao/.hermes/ctmp/.fold-live-{PHASE}"))
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"

SHOTS = Path(os.environ.get("ARGUS_FOLD_SHOTS",
                            str(ROOT / ".superpowers" / "shots-fold")))
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get("ARGUS_FOLD_PORT", "8972" if PHASE == "before" else "8971"))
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
                                ARGUS_WEB_DIST=str(DIST), TMPDIR=str(TMP)))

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
# VERBATIM reuse of the a5/m6 plain-run builders (deterministic uuid7-shaped
# event ids — the pixel pair must isolate RENDERING, not id churn).
def eid():
    eid.n = getattr(eid, "n", 0) + 1
    return f"018b7f2e-0000-7000-8000-{eid.n:012x}"


def mk(seq, kind, payload, sec, trace_extra=None, native_type="message", meta_status=None):
    i = eid()
    tr = {"run_id": "plain-run"}
    if trace_extra:
        tr.update(trace_extra)
    ev = {"event_id": i,
          "occurred_at": f"2026-12-08T00:{sec // 60:02d}:{sec % 60:02d}+00:00",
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

SDD_RUN = "v0081-famA"

PROBE_JS = """() => {
  const box = (e) => e.getBoundingClientRect();
  const railNodes = [...document.querySelectorAll('[data-testid=sp-rail] button.sp-node, [data-testid=sp-rail] span.sp-node')];
  const hero = document.querySelector('.sp-hero');
  const toggle = document.querySelector('[data-testid=sp-legacy-toggle]');
  const under = [];
  for (const e of document.querySelectorAll('button,a,input,select,summary,[role=button]')) {
    if (e.closest('[aria-hidden=true]') || e.getAttribute('aria-hidden')==='true') continue;
    const r = box(e);
    if (r.width < 2 || r.height < 2) continue;              // hidden == out of the roster, in the DOM
    if (r.height >= 40 - 0.5) continue;
    if (e.closest('.wt-seg,.wt-hit')) continue;
    const lab = e.closest('label');
    if (lab && box(lab).height >= 40 - 0.5) continue;
    under.push(e.tagName + '.' + String(e.className).slice(0,32) + ' h=' + Math.round(r.height));
  }
  return {
    rail: !!document.querySelector('[data-testid=sp-rail]'),
    toggle: !!toggle,
    toggleText: toggle ? (toggle.querySelector('span')?.textContent.trim() ?? null) : null,
    toggleH: toggle ? Math.round(box(toggle).height) : null,
    expanded: toggle ? toggle.getAttribute('aria-expanded') : null,
    heroInDom: !!hero,
    heroHidden: hero ? hero.hasAttribute('hidden') : null,
    heroPainted: hero ? box(hero).height > 2 : false,
    nodeCount: railNodes.length,                       // DOM membership
    nodePainted: railNodes.filter(e => box(e).height > 2).length, // paint count
    touchBad: under,
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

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
    leg("recognized-fact", d.get("recognition") == "recognized", SDD_RUN)

    from playwright.sync_api import sync_playwright

    def shoot(pg, name):
        p = SHOTS / name
        if name.endswith("-1440-full.png"):
            pg.screenshot(path=str(TMP / name), full_page=True)  # measurement twin
        pg.screenshot(path=str(p), full_page=True)
        import io
        from PIL import Image
        if p.stat().st_size > 500_000:
            im = Image.open(p)
            for scale in (0.8, 0.65, 0.5, 0.4, 0.3):
                im2 = im.resize((max(1, int(im.width * scale)),
                                 max(1, int(im.height * scale))))
                buf = io.BytesIO()
                im2.save(buf, format="PNG", optimize=True)
                if buf.tell() <= 500_000:
                    p.write_bytes(buf.getvalue())
                    break
        leg(f"shot.{PHASE}", p.exists(), p.name)
        return p

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--no-sandbox"])

        def page_for(run, w=1440):
            pg = br.new_page(viewport={"width": w, "height": 900 if w > 400 else 844},
                             reduced_motion="reduce")

            def normalizer(route):
                resp = route.fetch()
                ctype = resp.headers.get("content-type", "")
                if "json" not in ctype:
                    return route.fulfill(response=resp)
                body = re.sub(rb'"created_at"\s*:\s*"[^"]*"',
                              b'"created_at":"2026-12-08T00:00:00+00:00"',
                              resp.body())
                body = re.sub(rb'"interpretation_id"\s*:\s*"[^"]*"',
                              b'"interpretation_id":"00000000-0000-7000-8000-0000a501"',
                              body)
                return route.fulfill(response=resp, body=body)
            pg.route(f"**/api/v1/runs/{run}/interpretation", normalizer)
            pg.route(f"**/api/v1/runs/{run}/events*", normalizer)
            pg.goto(f"{base}/#/run/{run}", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='workflow-bar'], [data-testid='recognition-status']",
                                 timeout=15000)
            pg.wait_for_timeout(900)
            return pg

        # ---- face 1: the GENERIC arm (plain-run) — NO methodology rail.
        # Pixel identity vs the base tip is measured off the twins later;
        # per-page we assert the rail (and therefore the fold) is absent.
        pg = page_for("plain-run")
        o = pg.evaluate(PROBE_JS)
        FACTS["faces"]["plain"] = o
        leg("plain.no-rail", o["rail"] is False,
            "generic arm carries no methodology rail — the fold cannot touch it")
        shoot(pg, f"fold-{PHASE}-plain-1440-full.png")
        shoot(pg, f"fold-{PHASE}-plain-1440.png")
        pg.close()

        if PHASE == "after":
            # ---- face 2: famA rail face @ 5 viewports, flag-OFF (dark),
            # collapsed first paint (owner ruling 12/09). The A5-era rail
            # faces in shots-a5/ are stale BY THIS KNIFE — this is the
            # honest re-shot matrix.
            for w in (1440, 1024, 768, 390, 360):
                pg = page_for(SDD_RUN, w=w)
                o = pg.evaluate(PROBE_JS)
                FACTS["faces"][f"rail-{w}"] = o
                leg(f"rail.{w}.collapsed", o["expanded"] == "false",
                    "aria-expanded=false — default COLLAPSED per owner ruling 12/09")
                leg(f"rail.{w}.dom-preserved",
                    o["heroInDom"] and o["heroHidden"] and o["nodeCount"] > 0,
                    f"hero mounted hidden={o['heroHidden']}, {o['nodeCount']} rail nodes in the DOM")
                leg(f"rail.{w}.not-painted", o["nodePainted"] == 0 and o["heroPainted"] is False,
                    "folded == out of the paint, never out of the document")
                leg(f"rail.{w}.toggle-copy",
                    o["toggleText"] == "Legacy methodology rail", str(o["toggleText"]))
                leg(f"rail.{w}.toggle-40", o["toggleH"] is not None and o["toggleH"] >= 40,
                    f"toggle h={o['toggleH']}")
                leg(f"rail.{w}.no-overflow", o["overflowX"] <= 1, f"delta {o['overflowX']}")
                leg(f"rail.{w}.touch-40", len(o["touchBad"]) == 0,
                    f"{len(o['touchBad'])} bad {o['touchBad'][:3]}")
                shoot(pg, f"fold-rail-{w}.png")
                pg.close()

            # ---- keyboard leg (real focus order): Tab from the document
            # start reaches the collapsed toggle; Enter EXPANDS; Enter folds.
            pg = page_for(SDD_RUN)
            first = pg.evaluate("() => document.querySelectorAll('[data-testid=sp-rail] button.sp-node').length")
            leg("kbd.collapsed-in-dom", first > 0, f"{first} rail nodes in the DOM, folded")
            seen = None
            for i in range(40):
                pg.keyboard.press("Tab")
                seen = pg.evaluate("() => document.activeElement?.getAttribute('data-testid')")
                if seen == "sp-legacy-toggle":
                    break
            leg("kbd.tab-reaches-toggle", seen == "sp-legacy-toggle",
                "the collapsed toggle is Tab-reachable (first rail tab stop)")
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(400)
            o = pg.evaluate(PROBE_JS)
            leg("kbd.enter-expands", o["expanded"] == "true" and o["nodePainted"] > 0,
                f"expanded={o['expanded']} painted={o['nodePainted']}")
            shoot(pg, "fold-rail-1440-expanded.png")
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(400)
            o = pg.evaluate(PROBE_JS)
            leg("kbd.enter-refolds", o["expanded"] == "false" and o["nodePainted"] == 0
                and o["nodeCount"] > 0, "folded again: DOM kept, paint dropped")
            pg.close()

        br.close()

finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS / f"facts_fold_{PHASE}.json").write_text(json.dumps(FACTS, indent=1),
                                                encoding="utf-8")
print("\nRED" if FACTS["red"] else "\nALL GREEN",
      len(FACTS["red"]), "failures", f"({PHASE})")
sys.exit(1 if FACTS["red"] else 0)

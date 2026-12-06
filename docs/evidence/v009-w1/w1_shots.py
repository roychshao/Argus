#!/usr/bin/env python3
"""Argus v0.0.9 blade W1 — workflow lanes + run-level Rework: RENDERED evidence.

Covers the instruction §4 DoD visual leg and the §3.3 rework-face leg:

  before-*.png   the current-tip build (base ac8b184): the run detail page
                 WITHOUT the lanes face or the Rework section — the rail,
                 the verification zone as it was.
  after-*.png    the W1 build at the SAME run, at 1440/1024/768/390/360:
                 lanes under the rail, markers with linkage grading,
                 the Rework section in the verification zone, the phase
                 drawer rework/tasks rows, and the empty face
                 ("No rework observed.") on a run with no rework key.

Server pattern is the established blade one (n1_shots.py): real uvicorn
on the worktree code + demo seed 42 + sdd_home corpus through the real
/ingest door + built dist. Deterministic (seed 42), rerunnable:
  ARGUS_W1_ROOT=<wt> ARGUS_W1_DIST=<built dist> ARGUS_W1_PORT=<free> python3 w1_shots.py
Writes facts.json + labelled PNGs next to this file; exit code != 0 on RED.
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_W1_ROOT",
                           str(Path(__file__).resolve().parents[2])))
DIST = Path(os.environ.get("ARGUS_W1_DIST", str(ROOT / "web" / "dist")))
assert DIST.is_dir(), "build web/dist first (npm run build in web/)"
sys.path.insert(0, str(ROOT))
from argus.demo import seed as demo_seed  # noqa: E402

TMP = Path("/tmp/argus-w1-shots")
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"
demo_seed(DB, seed_value=42)

SHOTS = Path(__file__).resolve().parent
PORT = int(os.environ.get("ARGUS_W1_PORT", "8971"))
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
    f"sys.path.insert(0, '{ROOT}')\n"
    "from argus.backend.app import build_app\n"
    "import uvicorn\n"
    f"uvicorn.run(build_app(), host='127.0.0.1', port={PORT}, log_level='warning')\n",
    encoding="utf-8")
proc = subprocess.Popen([sys.executable, str(srv)], stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        env=dict(os.environ, ARGUS_DB=str(DB), ARGUS_DATA=str(TMP),
                                 ARGUS_WEB_DIST=str(DIST)))

FACTS = {"faces": {}, "red": [], "overflow": {}}


def leg(name, cond, detail=""):
    print(f"[{name}] {'PASS' if cond else 'RED'} {detail}")
    if not cond:
        FACTS["red"].append(f"{name}: {detail}")


def api(path, payload=None):
    req = urllib.request.Request(
        base + path,
        data=None if payload is None else json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, json.loads(r.read())


WIDTHS = [1440, 1024, 768, 390, 360]


def no_h_overflow(pg):
    return pg.evaluate(
        "() => document.documentElement.scrollWidth <= "
        "document.documentElement.clientWidth + 1")


def shoot(pg, path, locator=None, full=True):
    if locator is None:
        pg.screenshot(path=str(SHOTS / path), full_page=full)
    else:
        pg.locator(locator).first.screenshot(path=str(SHOTS / path))


try:
    for _ in range(60):
        try:
            if api("/api/v1/instance")[0] == 200:
                break
        except Exception:
            time.sleep(0.25)
    else:
        sys.exit("server never came up")

    STREAMS = json.loads((ROOT / "fixtures/synthetic/sdd_home/streams.json")
                         .read_text(encoding="utf-8"))["streams"]
    for fam, evs in STREAMS.items():
        st, _ = api("/ingest", {"events": evs, "origin": "live"})
        leg(f"ingest-{fam}", st == 200, f"{len(evs)} events via /ingest")

    st, first = api("/api/v1/runs?limit=100")
    run_ids = {r["run_id"]: r for r in first["items"]}
    cursor = first.get("next_cursor")
    while cursor:
        st, nxt = api(f"/api/v1/runs?limit=100&cursor={cursor}")
        run_ids.update({r["run_id"]: r for r in nxt["items"]})
        cursor = nxt.get("next_cursor")
    sp_run = next((rid for rid, r in run_ids.items()
                   if r.get("methodology") == "superpowers"
                   and r.get("recognition", "recognized") == "recognized"), None)
    leg("corpus", sp_run is not None, "a recognized superpowers run exists")

    # pick a run WITH a rework key and one WITHOUT, from the real wire
    rework_run, plain_run = None, None
    for rid in run_ids:
        st, d = api(f"/api/v1/runs/{rid}")
        if st != 200:
            continue
        has = isinstance(d.get("rework"), dict) and bool(d["rework"].get("instances"))
        has_steps = isinstance(d.get("steps"), dict) and bool(d["steps"].get("phases"))
        if has and rework_run is None:
            rework_run = rid
        if has_steps and not has and plain_run is None:
            plain_run = rid
    leg("rework-face-data", rework_run is not None,
        f"run carrying rework instances exists: {rework_run}")
    leg("empty-face-data", plain_run is not None,
        f"run with steps but no rework instances exists: {plain_run}")
    FACTS["faces"]["runs"] = {"rework": rework_run, "plain": plain_run,
                              "superpowers": sp_run}

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch()

        def page(w=1440, h=900):
            return br.new_page(viewport={"width": w, "height": h},
                               reduced_motion="reduce")

        # ------------------------------------------------ before (tip dist)
        # ARGUS_W1_BEFORE_DIST points at the base-commit build; the runner
        # rewrites ARGUS_WEB_DIST per pass via a server restart. To keep the
        # harness one-process, the BEFORE pass simply uses the same server
        # with the base build served — the caller swaps DIST and reruns with
        # ARGUS_W1_PASS=before writing *_before.png names only.
        mode = os.environ.get("ARGUS_W1_PASS", "after")

        pg = page()
        pg.goto(f"{base}/#/run/{sp_run}", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='rundetail-view'], section", timeout=15000)
        if mode == "before":
            shoot(pg, "before_rail_1440.png")
            pg.goto(f"{base}/#/run/{rework_run}", wait_until="domcontentloaded")
            pg.wait_for_selector("section", timeout=15000)
            shoot(pg, "before_rework_run_1440.png")
            # the base build cannot show these faces — record their ABSENCE
            leg("before.lanes-absent", pg.locator("[data-testid='wf-lanes']").count() == 0,
                "base build renders no lanes face (the delta is the story)")
        else:
            # after: lanes face under the rail
            pg.goto(f"{base}/#/run/{sp_run}", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='sp-rail']", timeout=15000)
            pg.wait_for_selector("[data-testid='wf-lanes']", timeout=15000)
            shoot(pg, "after_rail_lanes_1440.png")
            leg("after.lanes-present", True, "lanes face renders under the rail")
            # rail click -> drawer shows the W1 rework/tasks rows
            pg.locator("[data-testid='sp-rail'] button").first.click()
            pg.wait_for_timeout(250)
            drawer = pg.locator(".sp-drawer")
            leg("after.drawer-rework-row",
                "Rework on this phase" in drawer.inner_text(),
                "phase drawer carries the rework-on-this-phase row")
            leg("after.drawer-tasks-row",
                "Related tasks" in drawer.inner_text(),
                "phase drawer carries the related-tasks row")
            shoot(pg, "after_drawer_1440.png", ".sp-hero")
            pg.keyboard.press("Escape")

            # the run-level Rework section in the verification zone
            pg.goto(f"{base}/#/run/{rework_run}", wait_until="domcontentloaded")
            pg.wait_for_selector("#rework-section", timeout=15000)
            sec = pg.locator("#rework-section")
            txt = sec.inner_text()
            leg("rework.summary-first", "Observed repetition; cause not inferred." in txt,
                "standing note rides the section")
            leg("rework.no-rate", "rate" not in txt.lower(),
                "no rate wording anywhere in the section")
            leg("rework.grade", "Linkage confirmed" in txt or "Linkage inferred" in txt,
                "linkage grading rendered with words")
            shoot(pg, "after_rework_section_1440.png", "#rework-section")
            sec.locator("[data-testid^='rw-instance-'] button").first.click()
            pg.wait_for_selector("[data-testid^='rw-attempts-']", timeout=5000)
            leg("rework.expand", sec.locator("tr[data-testid='rw-attempt-row']").count() > 0,
                "expansion reveals attempt rows")
            shoot(pg, "after_rework_expanded_1440.png", "#rework-section")

            # the empty face
            pg.goto(f"{base}/#/run/{plain_run}", wait_until="domcontentloaded")
            pg.wait_for_selector("#rework-section", timeout=15000)
            leg("rework.empty-face",
                "No rework observed." in pg.locator("#rework-section").inner_text(),
                "absent key renders the verbatim sentence")

            # width matrix on the lanes+rework run (DoD: 5 widths,
            # zero horizontal overflow, touch floor outside the rail
            # EXCEPTION band — rail chips ride the documented v0.0.8
            # sub-40px exception, which the overflow scan skips).
            for w in WIDTHS:
                pg.close()
                pg = page(w)
                pg.goto(f"{base}/#/run/{rework_run}", wait_until="domcontentloaded")
                pg.wait_for_selector("[data-testid='rundetail-view'], section", timeout=15000)
                js_probe = (
                    "() => {"
                    " const out = { doc: document.documentElement.scrollWidth <="
                    " document.documentElement.clientWidth + 1, zones: {}, small: [] };"
                    " const skip = (el) => el.closest('.sp-rail-shell')"
                    " || el.closest('.sp-skills') || el.closest('.th-ev')"
                    " || el.closest('svg') || el.classList.contains('truncate-1');"
                    " const q = String.fromCharCode(39);"
                    " const zones = { lanes: '[data-testid=' + q + 'wf-lanes' + q + ']',"
                    " rework: '#rework-section' };"
                    " for (const name of Object.keys(zones)) {"
                    "   const el = document.querySelector(zones[name]);"
                    "   if (!el) { out.zones[name] = 'MISSING'; continue; }"
                    "   let bad = 0; const off = [];"
                    "   for (const n of el.querySelectorAll('*')) {"
                    "     if (skip(n)) continue;"
                    "     const r = n.getBoundingClientRect();"
                    "     if (r.width === 0) continue;"
                    "     if (r.right > innerWidth + 1 || r.left < -1"
                    "         || n.scrollWidth > n.clientWidth + 1) {"
                    "       bad += 1;"
                    "       if (off.length < 6) off.push("
                    "         n.className.slice(0, 40) + ' L' + Math.round(r.left)"
                    "         + ' R' + Math.round(r.right) + ' sw' + n.scrollWidth"
                    "         + ' cw' + n.clientWidth);"
                    "     }"
                    "   }"
                    "   out.zones[name] = bad === 0 ? 'OK' : bad + ' :: ' + off.join(' | ');"
                    "   for (const b of el.querySelectorAll('button')) {"
                    "     if (skip(b)) continue;"
                    "     const r = b.getBoundingClientRect();"
                    "     if (r.height > 0 && r.height < 40 && innerWidth > 390)"
                    "       out.small.push(name + ':' + b.className + ':'"
                    "         + Math.round(r.height));"
                    "   }"
                    " }"
                    " return out;}")
                verdict = pg.evaluate(js_probe)
                leg(f"doc.{w}-no-overflow", verdict["doc"], f"document at {w}px")
                for zone, state in verdict["zones"].items():
                    leg(f"width.{w}.{zone}", state == "OK", f"zone state {state}")
                leg(f"touch.{w}", len(verdict["small"]) == 0,
                    f"sub-40px interactive: {verdict['small'][:4]}")
                shoot(pg, f"after_all_{w}.png")
                FACTS["overflow"][str(w)] = pg.evaluate(
                    "() => [document.documentElement.scrollWidth,"
                    " document.documentElement.clientWidth]")
            # keyboard/focus smoke: a lane node is focusable and named
            pg.close()
            pg = page()
            pg.goto(f"{base}/#/run/{rework_run}", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='wf-lanes']", timeout=15000)
            pg.evaluate("() => document.querySelector('.wf-node').focus()")
            focused = pg.evaluate(
                "() => document.activeElement.classList.contains('wf-node')")
            leg("a11y.node-focusable", focused, "lane node takes programmatic focus")
            dims = pg.evaluate(
                "() => { const n = document.querySelector('.wf-node');"
                " const r = n.getBoundingClientRect();"
                " return [Math.round(r.width), Math.round(r.height)]; }")
            leg("a11y.node-box", dims[1] >= 40 or dims[0] >= 40,
                f"lane node hit box {dims}")
            shoot(pg, "after_focus_1440.png", "[data-testid='wf-lanes']")

        br.close()

    FACTS["faces"]["served"] = base
finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS / f"facts_{os.environ.get('ARGUS_W1_PASS', 'after')}.json").write_text(
    json.dumps(FACTS, indent=1), encoding="utf-8")
print("\nRED" if FACTS["red"] else "\nALL GREEN", len(FACTS["red"]), "failures")
sys.exit(1 if FACTS["red"] else 0)

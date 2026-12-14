#!/usr/bin/env python3
"""Argus v0.0.10 knife M5 — fact-gated section anchor chips under Run
Overview: RENDERED evidence (owner 12/07 "yes").

Pattern: the established blade harness (u1_shots.py / m4_shots.py) — real
uvicorn + demo seed 42 + the sdd_home corpus through the real /ingest door +
a BUILT dist. BEFORE/AFTER pair, the script takes the dist as a parameter
and runs twice against the same deterministic data face:

  ARGUS_M5_PHASE=before ARGUS_M5_DIST=<dist built at tip bc2d5f4> \
      python3 m5_shots.py
  ARGUS_M5_PHASE=after  ARGUS_M5_DIST=<this tree's web/dist> \
      python3 m5_shots.py

Faces captured on the RunDetail route (the demo run carries ALL fact
families, so the full five-chip roster is the rendered truth here):
  before @1440 : no chip strip (the page as shipped at the base tip).
  after  @1440 : ONE-ROW strip directly under Run Overview — five real
                 buttons >=40px, then the CLICKED-DESTINATION proof: the
                 Raw Events chip activated, its heading landed below the
                 sticky topnav (scroll-margin law), zero horizontal
                 overflow.
  after  @390  : the strip WRAPS to multiple lines — zero horizontal
                 overflow @390 and @360.
Writes facts_m5_<phase>.json + labelled PNGs next to this file; exit != 0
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

ROOT = Path(os.environ.get("ARGUS_M5_ROOT",
                           str(Path(__file__).resolve().parents[3])))
DIST = Path(os.environ.get("ARGUS_M5_DIST", str(ROOT / "web" / "dist")))
PHASE = os.environ.get("ARGUS_M5_PHASE", "after")
assert PHASE in ("before", "after") and DIST.is_dir(), \
    "set ARGUS_M5_PHASE=before|after and ARGUS_M5_DIST=<built dist>"
sys.path.insert(0, str(ROOT))
from argus.demo import seed as demo_seed  # noqa: E402

# /tmp is a 512M tmpfs shared across blades: ALL scratch lives under
# /workspace (m4 precedent).
TMP = Path(os.environ.get("ARGUS_M5_TMP", f"/workspace/.m5-live-{PHASE}"))
os.environ["TMPDIR"] = str(TMP)
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"
demo_seed(DB, seed_value=42)

SHOTS = Path(__file__).resolve().parent
PORT = int(os.environ.get("ARGUS_M5_PORT", "8975" if PHASE == "before" else "8976"))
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

FACTS = {"phase": PHASE, "dist": str(DIST), "faces": {}, "red": [],
         "chips": {}}

RUN = "demo-42-r01"   # the deterministic full-fact demo run (v5 walker's pick)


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


CHIP_JS = """() => {
  const nav = document.querySelector('[data-testid=section-anchors]');
  if (!nav) return {present: false};
  const btns = [...nav.querySelectorAll('button')];
  return {present: true,
          count: btns.length,
          labels: btns.map(b => b.textContent.trim()),
          heights: btns.map(b => Math.round(b.getBoundingClientRect().height)),
          tops: btns.map(b => Math.round(b.getBoundingClientRect().top + window.scrollY)),
          tabbable: btns.every(b => b.tagName === 'BUTTON' && !b.hasAttribute('tabindex')
                                    && !b.hasAttribute('aria-current')),
          collapsed: btns.some(b => b.hasAttribute('aria-expanded')),
          navTop: Math.round(nav.getBoundingClientRect().top + window.scrollY),
          overTop: Math.round(document.querySelector('[data-testid=run-overview]')
                              .getBoundingClientRect().bottom + window.scrollY)};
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

    STREAMS = json.loads((ROOT / "fixtures/synthetic/sdd_home/streams.json")
                         .read_text(encoding="utf-8"))["streams"]
    for fam, evs in STREAMS.items():
        st, _ = post("/ingest", {"events": evs, "origin": "live"})
        leg(f"ingest-{fam}", st == 200, f"{len(evs)} events via /ingest")

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch()

        for w, tag in ((1440, "1440"), (390, "390"), (360, "360")):
            pg = br.new_page(viewport={"width": w, "height": 900 if w > 400 else 844},
                             reduced_motion="reduce")
            pg.goto(f"{base}/#/run/{RUN}", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='workflow-bar']", timeout=15000)
            pg.wait_for_timeout(700)
            chips = pg.evaluate(CHIP_JS)
            no_ovf = pg.evaluate(
                "() => document.documentElement.scrollWidth <="
                " document.documentElement.clientWidth + 1")
            FACTS["chips"][tag] = {**chips, "no_overflow": no_ovf}

            if PHASE == "before":
                leg(f"before.{tag}.no-strip", not chips.get("present", False),
                    f"chips present={chips.get('present')}")
                if w == 1440:
                    shot = SHOTS / f"m5-before-rundetail-{tag}.png"
                    pg.screenshot(path=str(shot))
                    leg("shot.before-1440", shot.exists(), shot.name)
            else:
                leg(f"law.{tag}.no-overflow", no_ovf, f"document @ {w}px")
                if chips.get("present"):
                    leg(f"after.{tag}.buttons", chips["count"] >= 1
                        and chips["tabbable"] and not chips["collapsed"],
                        f"{chips['count']} real buttons, tab order, no aria-current/expanded")
                    leg(f"after.{tag}.touch-40", all(h >= 39.5 for h in chips["heights"]),
                        f"heights {chips['heights']}")
                if w == 1440:
                    # full five-chip roster on a full-fact demo run + the
                    # strip rides its OWN row directly under the overview
                    leg("after.1440.roster",
                        chips["labels"] == ["Execution Timeline", "Methodology",
                                            "Verification", "Artifacts", "Raw Events"],
                        str(chips["labels"]))
                    leg("after.1440.single-row", len(set(chips["tops"])) == 1,
                        f"distinct tops {sorted(set(chips['tops']))}")
                    leg("after.1440.under-overview",
                        chips["navTop"] >= chips["overTop"] - 2
                        and chips["navTop"] < min(chips["tops"]) + 900,
                        f"strip top {chips['navTop']} vs overview bottom {chips['overTop']}")
                    shot = SHOTS / f"m5-after-rundetail-{tag}.png"
                    pg.screenshot(path=str(shot))
                    leg("shot.after-1440", shot.exists(), shot.name)
                    # CLICKED-DESTINATION proof: activate Raw Events LAST
                    pg.locator("[data-testid='section-anchors'] button",
                               has_text="Raw Events").click()
                    pg.wait_for_timeout(1200)   # smooth scroll settles
                    land = pg.evaluate("""() => {
                      // the OVERLAY bar: the <header> topnav exists ONLY in
                      // topnav mode (<1024px); in sidebar mode the sticky
                      // element is the aside — a horizontal neighbour, not
                      // an overlay, so the occlusion budget is 0.
                      const h = document.querySelector('header.sidebar-shell');
                      const r0 = h ? h.getBoundingClientRect() : null;
                      const bar = r0 && r0.top === 0 && r0.width > innerWidth * 0.5
                        ? Math.round(r0.height) : 0;
                      const t = document.getElementById('raw-events-heading');
                      const r = t.getBoundingClientRect();
                      return {top: Math.round(r.top), bar,
                              inView: r.top > 0 && r.top < innerHeight};
                    }""")
                    FACTS["chips"]["click-destination"] = land
                    leg("after.1440.click-lands-clear", land["inView"]
                        and land["top"] >= land["bar"] - 2,
                        f"heading top {land['top']} vs sticky bar {land['bar']}")
                    shot = SHOTS / "m5-after-click-raw-events-1440.png"
                    pg.screenshot(path=str(shot))
                    leg("shot.after-click", shot.exists(), shot.name)
                    # back to top for the narrow faces (fresh pages anyway)
                else:
                    rows = len(set(chips["tops"]))
                    leg(f"after.{tag}.wraps-no-scroll",
                        chips["count"] == 5 and rows >= 2 and no_ovf,
                        f"{chips['count']} chips over {rows} rows @ {w}px")
                    if w == 390:
                        pg.locator("[data-testid='section-anchors']"). \
                          screenshot(path=str(SHOTS / f"m5-after-strip-{tag}.png"))
                        leg("shot.after-390", (SHOTS / f"m5-after-strip-{tag}.png").exists(),
                            f"m5-after-strip-{tag}.png")
                        # sticky TOPNAV mode: the anchors must not fight the
                        # overlay bar (scroll-margin-top law) — click proof
                        # where the bar actually covers content.
                        pg.locator("[data-testid='section-anchors'] button",
                                   has_text="Raw Events").click()
                        pg.wait_for_timeout(1400)
                        land = pg.evaluate("""() => {
                          const h = document.querySelector('header.sidebar-shell');
                          const r0 = h ? h.getBoundingClientRect() : null;
                          const bar = r0 && r0.top === 0 ? Math.round(r0.height) : 0;
                          const t = document.getElementById('raw-events-heading');
                          const r = t.getBoundingClientRect();
                          return {top: Math.round(r.top), bar,
                                  inView: r.top > 0 && r.top < innerHeight};
                        }""")
                        FACTS["chips"]["390-click"] = land
                        leg("after.390.click-clears-topnav", land["inView"]
                            and land["bar"] > 0 and land["top"] >= land["bar"] - 2,
                            f"heading top {land['top']} vs topnav {land['bar']}")
            pg.close()
        br.close()

finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS / f"facts_m5_{PHASE}.json").write_text(json.dumps(FACTS, indent=1),
                                              encoding="utf-8")
print("\nRED" if FACTS["red"] else "\nALL GREEN",
      len(FACTS["red"]), "failures", f"({PHASE})")
sys.exit(1 if FACTS["red"] else 0)

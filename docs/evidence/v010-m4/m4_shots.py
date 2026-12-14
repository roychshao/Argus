#!/usr/bin/env python3
"""Argus v0.0.10 knife M4 — remove the Tree|List toggle affordance:
RENDERED evidence (owner ruling 2026-12-07 "just remove the tree option outright").

Pattern: the established blade harness (u1_shots.py) — real uvicorn +
demo seed 42 + the sdd_home corpus through the real /ingest door + a BUILT
dist. The blade's evidence is a BEFORE/AFTER pair, so the script takes the
dist it serves as a parameter and is run twice against the same
deterministic data face:

  ARGUS_M4_PHASE=before ARGUS_M4_DIST=<dist built at tip 0243006> \
      python3 m4_shots.py
  ARGUS_M4_PHASE=after  ARGUS_M4_DIST=<this worktree's web/dist> \
      python3 m4_shots.py

Face captured: the task-hierarchy section at 1440 (wide) and 390 (narrow).
  before: the Tree|List toggle VISIBLE (the misleading affordance the
          owner ordered gone) over the nested containment rows.
  after:  NO toggle anywhere; nested rows are the wide face; the flat
          companion table is band-hidden on wide, VISIBLE on narrow
          (lanes-face pattern) — zero horizontal overflow.
Writes facts_m4_<phase>.json + labelled PNGs next to this file; exit != 0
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

ROOT = Path(os.environ.get("ARGUS_M4_ROOT",
                           str(Path(__file__).resolve().parents[3])))
DIST = Path(os.environ.get("ARGUS_M4_DIST", str(ROOT / "web" / "dist")))
PHASE = os.environ.get("ARGUS_M4_PHASE", "after")
assert PHASE in ("before", "after") and DIST.is_dir(), \
    "set ARGUS_M4_PHASE=before|after and ARGUS_M4_DIST=<built dist>"
sys.path.insert(0, str(ROOT))
from argus.demo import seed as demo_seed  # noqa: E402
from argus.events import new_event_id  # noqa: E402

# /tmp is at capacity on this host: ALL scratch lives under /workspace.
TMP = Path(os.environ.get("ARGUS_M4_TMP", f"/workspace/.m4-live-{PHASE}"))
os.environ["TMPDIR"] = str(TMP)
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"
demo_seed(DB, seed_value=42)

SHOTS = Path(__file__).resolve().parent
PORT = int(os.environ.get("ARGUS_M4_PORT", "8971" if PHASE == "before" else "8972"))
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
         "visibility": {}}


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


# m4-probe: a deterministic two-level containment fact (spawned worker
# w-m, then a child spawned ON w-m's stream carrying trace.
# parent_worker_id=w-m). The normalizer's session-FK walk is the ONLY
# source of the nesting (never names/order/proximity), so this probe
# rides real derivation — it just guarantees a depth-1 row for the
# before/after face at every run of this script (the shipped demo/sdd_home
# corpus carries no task-to-task edge).
def probe_batch():
    def mk(seq, kind, payload, sec, trace_extra=None):
        eid = new_event_id()
        tr = {"run_id": "m4-probe"}
        if trace_extra:
            tr.update(trace_extra)
        return {"event_id": eid,
                "occurred_at": f"2026-12-07T00:00:{sec:02d}+00:00",
                "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                           "native_type": "message",
                           "raw_ref": f"raw://live/{eid}"},
                "trace": tr, "seq": seq, "kind": kind, "payload": payload}
    return {"events": [
        mk(0, "run_started", {"title": "M4 probe — nested containment"}, 0),
        mk(1, "worker_spawned", {"goal_excerpt": "parent worker", "model": "m"}, 10,
           {"worker_id": "w-m"}),
        mk(2, "worker_spawned", {"goal_excerpt": "child worker", "model": "m"}, 20,
           {"worker_id": "w-c", "parent_worker_id": "w-m"}),
        mk(3, "worker_status", {"status": "done"}, 30, {"worker_id": "w-c"}),
        mk(4, "worker_status", {"status": "done"}, 40, {"worker_id": "w-m"}),
        mk(5, "run_status", {"status": "done"}, 50),
    ], "origin": "live"}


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

    # deterministic run pick: the m4-probe batch, confirmed through the
    # wire to carry a task-to-task containment edge (real derivation)
    st, body = post("/ingest", probe_batch())
    leg("ingest-m4-probe", st == 200, str(body)[:120])
    picked = "m4-probe"
    st, dsel = get(f"/api/v1/runs/{picked}")
    edges = (dsel.get("tasks") or {}).get("containment_edges") or []
    leg("wire.nesting-edge",
        any(e.get("parent_target_kind") == "task" for e in edges),
        f"{len(edges)} containment edges")
    FACTS["faces"]["run"] = picked
    FACTS["faces"]["task_nodes"] = len((dsel.get("tasks") or {}).get("items") or [])

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch()

        def page(w=1440, h=900):
            return br.new_page(viewport={"width": w, "height": h},
                               reduced_motion="reduce")

        def vis(pg, sel):
            loc = pg.locator(sel)
            return loc.count(), (loc.first.is_visible() if loc.count() else False)

        for w in (1440, 390):
            pg = page(w)
            pg.goto(f"{base}/#/run/{picked}", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='task-hierarchy']", timeout=15000)
            n_tree, tree_shown = vis(pg, "[data-testid='task-tree'] .th-node")
            n_tab, tab_shown = vis(pg, "[data-testid='task-list-table']")
            n_btn = pg.locator("[data-testid^='task-mode-']").count()
            # an INTERACTIVE element literally named Tree/List — the
            # affordance itself, counted on the real painted section
            n_named = pg.evaluate(
                "() => { const q = String.fromCharCode(39);"
                " const root = '[data-testid=' + q + 'task-hierarchy' + q + ']';"
                " return [...document.querySelectorAll(root + ' button, ' + root + ' a')]"
                ".filter(e => ['Tree','List'].includes(e.textContent.trim())).length; }")
            n_press = pg.locator("[data-testid='task-hierarchy'] [aria-pressed]").count()
            no_ovf = pg.evaluate(
                "() => document.documentElement.scrollWidth <="
                " document.documentElement.clientWidth + 1")
            vkey = f"{w}px"
            FACTS["visibility"][vkey] = {
                "tree_nodes": n_tree, "tree_visible": tree_shown,
                "table_present": n_tab, "table_visible": tab_shown,
                "mode_buttons": n_btn, "named_toggles": n_named,
                "aria_pressed": n_press, "no_overflow": no_ovf}
            pg.locator("[data-testid='task-hierarchy']").first \
              .scroll_into_view_if_needed()
            pg.wait_for_timeout(150)
            shot = SHOTS / f"m4-{PHASE}-task-{w}.png"
            pg.locator("[data-testid='task-hierarchy']").first \
              .screenshot(path=str(shot))
            leg(f"shot.{vkey}", shot.exists(), str(shot.name))
            leg(f"law.{vkey}.no-overflow", no_ovf, f"document @ {w}px")

            if PHASE == "before":
                # the BEFORE face documents what the owner saw: the toggle
                # rides the page over the SAME nested facts — the affordance
                # sold a choice between views of identical content.
                leg(f"before.{vkey}.toggle-present", n_btn == 2 and n_named == 2,
                    f"{n_btn} mode buttons, {n_named} named Tree/List")
                leg(f"before.{vkey}.nesting-rows", n_tree >= 2 and tree_shown,
                    f"{n_tree} nested rows visible")
                if w == 1440:
                    leg(f"before.wide.table-not-shown",
                        n_tab == 0 or not tab_shown,
                        "first paint is tree mode; the table rides the toggle")
            else:
                leg(f"after.{vkey}.toggle-GONE",
                    n_btn == 0 and n_named == 0 and n_press == 0,
                    f"buttons={n_btn} named={n_named} pressed={n_press}")
                leg(f"after.{vkey}.nesting-rows-render", n_tree >= 2,
                    f"{n_tree} nested nodes in the tree face")
                if w == 1440:
                    leg("after.wide.tree-visible", tree_shown,
                        "nested containment rows are THE wide face")
                    leg("after.wide.table-in-DOM-hidden",
                        n_tab == 1 and not tab_shown,
                        "companion always rendered, band-hidden on wide")
                else:
                    leg("after.narrow.band-flip", (not tree_shown) and tab_shown,
                        "container band flips to the flat companion")
                    leg("after.narrow.companion-rows",
                        pg.locator("[data-testid='task-list-row']").count() >= 2,
                        "flat stacked rows carry the narrow face")
            pg.close()
        br.close()

finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS / f"facts_m4_{PHASE}.json").write_text(json.dumps(FACTS, indent=1),
                                              encoding="utf-8")
print("\nRED" if FACTS["red"] else "\nALL GREEN",
      len(FACTS["red"]), "failures", f"({PHASE})")
sys.exit(1 if FACTS["red"] else 0)

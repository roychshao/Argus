#!/usr/bin/env python3
"""Argus v0.0.9 knife U1 — §5 UI refinement + W1 P3 closes: RENDERED evidence.

Pattern: the established blade harness (w1_shots.py / n1_shots.py) — real
uvicorn on THIS worktree's code + demo seed 42 + the sdd_home corpus
through the real /ingest door + the built dist. Deterministic, rerunnable:

  ARGUS_U1_ROOT=<wt> ARGUS_U1_DIST=<built dist> ARGUS_U1_PORT=<free> \
      python3 u1_shots.py

Three U1 probe runs ride the ingest door with the K1 wire recipe
(canonical events + _raw_twins exit-code twins — no backend diff; the
door function is the same producer path the importer uses):

  u1-laneless  a failed->re-run pytest pair whose attempts sit BEFORE
               the run's first marker observation -> the verification_retry
               lands in NO lane window (W1 review P3-b face).
  u1-para      two peer WORKER streams with overlapping recorded intervals
               over a recognized rail -> the parallel sentence on true
               peers, the interval-overlap sentence on the run stream
               (W1 review P3-c face).
  u1-dense     four same-phase marker occurrences clamped to one lane edge
               -> the vertical fan: every chip keeps its own hit target,
               pairwise node-box collision stays 0 (W1 review P3-d face).

U1 FIX ROUND (review P2-1): the fan buckets on PROXIMITY (one chip
footprint, 34% of the track = the .wf-node-slot max-width law), not on
exact clamped-edge equality — and the collision legs run against
demo-42-r01 ITSELF at all five widths, not only the crafted probe.

The §5.4 matrix (instruction 2026-12-06 §5.4) — seven named faces:
  dashboard desktop + mobile          u1-01-dashboard-1440/390.png
  Run Detail hierarchy + workflow     u1-02-rundetail-1440.png
  expanded task detail/provenance     u1-03-task-provenance-1440.png
  expanded rework attempt sequence    u1-04-rework-expanded-1440.png
  workflow parallel work + dependency u1-05-parallel-lanes-1440.png
  partial / empty states              u1-06-empty-partial-1440.png
  narrow mobile layout                u1-07-narrow-390.png / -360.png
plus the width matrix on demo-42-r01 (§5.3: zero overflow at
1440/1024/768/390/360 + 40px touch floor) and the §5.2 reading-order leg
(verification/rework painted ABOVE the artifacts zone).
Writes facts_u1.json + labelled PNGs next to this file; exit != 0 on RED.
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_U1_ROOT",
                           str(Path(__file__).resolve().parents[3])))
DIST = Path(os.environ.get("ARGUS_U1_DIST", str(ROOT / "web" / "dist")))
assert DIST.is_dir(), "build web/dist first (npm run build in web/)"
sys.path.insert(0, str(ROOT))
from argus.demo import seed as demo_seed  # noqa: E402
from argus.events import new_event_id  # noqa: E402

# /tmp is at capacity on this host: ALL scratch lives under /workspace.
TMP = Path(os.environ.get("ARGUS_U1_TMP", "/workspace/.u1-live"))
os.environ["TMPDIR"] = str(TMP)
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"
demo_seed(DB, seed_value=42)

SHOTS = Path(__file__).resolve().parent
PORT = int(os.environ.get("ARGUS_U1_PORT", "8963"))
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

FACTS = {"faces": {}, "red": [], "overflow": {}, "collision": {}}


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


# ------------------------------------------------------- probe builders
# The K1 wire recipe (tests/test_v009_k1_rework.py): canonical events +
# _raw_twins whose tool_result payload is the exit-code twin.
def mk_event(run, seq, kind, payload, ts, worker=None, dataset="h"):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {"event_id": eid, "occurred_at": ts,
            "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                       "native_type": "message",
                       "raw_ref": f"raw://{dataset}/{eid}"},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def twin(ref, payload, dataset="h"):
    return {"ref": ref, "raw": {"raw_id": ref, "received_at": "2026-12-06T00:00:00+00:00",
                               "dataset_id": dataset, "runtime": "hermes",
                               "native_id": ref.rsplit("/", 1)[-1][:8],
                               "payload": payload}}


def pytest_twin(exit_code):
    return {"role": "tool", "content": json.dumps(
        {"output": "5 passed in 0.10s" if exit_code == 0 else "1 failed in 0.10s",
         "exit_code": exit_code, "error": None})}


def skill_call(run, seq, ts, skill):
    return mk_event(run, seq, "tool_call", {
        "name": "skill_view",
        "args_excerpt": json.dumps({"name": f"superpowers:{skill}"})}, ts)


def ts_of(sec):
    return f"2026-12-06T00:{sec // 60:02d}:{sec % 60:02d}+00:00"


def batch_laneless():
    """failed->re-run pytest pair BEFORE the run's first marker -> the
    attempt seqs land outside every lane window (P3-b face)."""
    run = "u1-laneless"
    evs = [mk_event(run, 0, "run_started", {"title": "U1 P3-b — windowless retry"}, ts_of(0))]
    fails = mk_event(run, 1, "tool_call", {"name": "terminal", "args_excerpt": json.dumps(
        {"command": "pytest -q tests/test_u1_laneless.py"})}, ts_of(1))
    fails_r = mk_event(run, 2, "tool_result", {"name": "terminal", "ok": False,
                                               "text_excerpt": "1 failed in 0.10s"}, ts_of(2))
    rerun = mk_event(run, 3, "tool_call", {"name": "terminal", "args_excerpt": json.dumps(
        {"command": "pytest -q tests/test_u1_laneless.py"})}, ts_of(3))
    rerun_r = mk_event(run, 4, "tool_result", {"name": "terminal", "ok": True,
                                               "text_excerpt": "5 passed in 0.10s"}, ts_of(4))
    evs += [fails, fails_r, rerun, rerun_r]
    evs.append(skill_call(run, 5, ts_of(5), "subagent-driven-development"))
    evs.append(skill_call(run, 6, ts_of(6), "writing-plans"))
    evs.append(mk_event(run, 7, "run_status", {"status": "done"}, ts_of(7)))
    twins = [twin(e["source"]["raw_ref"], e) for e in evs]
    for t, e in zip(twins, evs):
        if e is fails_r:
            t["raw"]["payload"] = pytest_twin(1)
        if e is rerun_r:
            t["raw"]["payload"] = pytest_twin(0)
    return run, {"events": evs, "origin": "live", "_raw_twins": twins}


def batch_para():
    """two peer worker streams with strictly overlapping recorded
    intervals over a recognized root rail (P3-c face)."""
    run = "u1-para"
    mk = lambda seq, kind, payload, sec, w=None: mk_event(run, seq, kind, payload, ts_of(sec), worker=w)  # noqa: E731
    evs = [
        mk(0, "run_started", {"title": "U1 P3-c — peer parallel workers"}, 0),
        mk(1, "tool_call", {"name": "skill_view", "args_excerpt": json.dumps(
            {"name": "superpowers:using-superpowers"})}, 5),
        mk(2, "worker_spawned", {"goal_excerpt": "implement blade a", "model": "m-a"}, 10, "w-a"),
        mk(3, "tool_call", {"name": "skill_view", "args_excerpt": json.dumps(
            {"name": "superpowers:executing-plans"})}, 15, "w-a"),
        mk(4, "worker_spawned", {"goal_excerpt": "implement blade b", "model": "m-b"}, 20, "w-b"),
        mk(5, "tool_call", {"name": "skill_view", "args_excerpt": json.dumps(
            {"name": "superpowers:test-driven-development"})}, 25, "w-b"),
        mk(6, "worker_status", {"status": "done"}, 40, "w-a"),
        mk(7, "worker_status", {"status": "done"}, 60, "w-b"),
        mk(8, "run_status", {"status": "done"}, 65),
    ]
    twins = [twin(e["source"]["raw_ref"], e) for e in evs]
    return run, {"events": evs, "origin": "live", "_raw_twins": twins}


def batch_dense():
    """four same-phase marker occurrences + one far-lane node: the first
    four clamp to left 17 and must fan vertically, keeping every chip
    clickable with zero node-box overlap (P3-d face)."""
    run = "u1-dense"
    evs = [mk_event(run, 0, "run_started", {"title": "U1 P3-d — dense clamped lane"}, ts_of(0))]
    for seq in range(1, 5):
        evs.append(skill_call(run, seq, ts_of(seq), "subagent-driven-development"))
    evs.append(skill_call(run, 60, ts_of(70), "writing-plans"))
    evs.append(mk_event(run, 61, "run_status", {"status": "done"}, ts_of(75)))
    twins = [twin(e["source"]["raw_ref"], e) for e in evs]
    return run, {"events": evs, "origin": "live", "_raw_twins": twins}


WIDTHS = [1440, 1024, 768, 390, 360]


def shoot(pg, path, locator=None, full=True):
    if locator is None:
        pg.screenshot(path=str(SHOTS / path), full_page=full)
    else:
        pg.locator(locator).first.screenshot(path=str(SHOTS / path))


try:
    for _ in range(80):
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

    # The twin-carrying probes ride the DOOR function (ingest_events):
    # _raw_twins is a private door key by contract R-G, never a wire
    # field — the HTTP face would (rightly) reject it. This is the same
    # producer path the importer uses, against the same DB the server
    # reads; query-time derivation makes it live immediately.
    from argus.backend import ingest as ingest_door
    from argus.backend.storage import Store
    dstore = Store(DB)
    for run, batch in (batch_laneless(), batch_para(), batch_dense()):
        st, body = ingest_door.ingest_events(
            dstore, {**batch, "origin": "historical_import"})
        leg(f"ingest-{run}", st == 200, str(body)[:120])
    dstore.close()

    # wire-level face confirmation BEFORE touching a browser
    for rid, want in (("u1-laneless", "verification_retry"),):
        st, d = api(f"/api/v1/runs/{rid}")
        sigs = [i["signal"] for i in (d.get("rework") or {}).get("instances", [])]
        leg(f"wire-{rid}", want in sigs, f"rework signals {sigs}")
    st, dl = api("/api/v1/runs/u1-laneless")
    legs_phases = [p["phase"] for p in (dl.get("steps") or {}).get("phases", [])]
    leg("wire-u1-laneless.rail", bool(legs_phases), f"rail phases {legs_phases}")
    st, dp = api("/api/v1/runs/u1-para")
    n_workers = len({(s.get("worker") or {}).get("session_id") for s in dp["stages"]})
    leg("wire-u1-para.workers", n_workers >= 3, f"{n_workers} streams incl. root")

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        br = pw.chromium.launch()

        def page(w=1440, h=900):
            return br.new_page(viewport={"width": w, "height": h},
                               reduced_motion="reduce")

        def no_h_overflow(pg):
            return pg.evaluate(
                "() => document.documentElement.scrollWidth <= "
                "document.documentElement.clientWidth + 1")

        # face 1 — dashboard, desktop + mobile
        pg = page()
        pg.goto(f"{base}/#/", wait_until="domcontentloaded")
        pg.wait_for_selector("section, main", timeout=15000)
        shoot(pg, "u1-01-dashboard-1440.png")
        leg("face.dashboard-1440", True, "dashboard painted")
        pg.close()
        pg = page(390)
        pg.goto(f"{base}/#/", wait_until="domcontentloaded")
        pg.wait_for_selector("section, main", timeout=15000)
        leg("face.dashboard-390.no-overflow", no_h_overflow(pg), "dashboard @390")
        shoot(pg, "u1-01b-dashboard-390.png")

        # face 2 — Run Detail with hierarchy and workflow (demo-42-r01)
        pg.close()
        pg = page()
        pg.goto(f"{base}/#/run/demo-42-r01", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='wf-lanes']", timeout=15000)
        pg.wait_for_selector("[data-testid='task-hierarchy']", timeout=15000)
        leg("face.rundetail.lanes+hierarchy", True, "lanes + hierarchy both paint")
        # §5.2 reading order leg: verification zone painted ABOVE artifacts
        order = pg.evaluate(
            "() => { const q = (s) => document.querySelector(s);"
            " const v = q('[data-testid=\"verification-zone\"]');"
            " const a = q('[data-testid=\"artifacts-zone\"]');"
            " const m = q('[data-testid=\"methodology-zone\"]');"
            " const r = q('#raw-events-heading');"
            " if (!v || !a || !m || !r) return 'MISSING';"
            " const y = (e) => e.getBoundingClientRect().top + scrollY;"
            " return (y(m) < y(v) && y(v) < y(a) && y(a) < y(r))"
            "     ? 'OK' : `BAD ${y(m)} ${y(v)} ${y(a)} ${y(r)}`; }")
        leg("law.5.2-reading-order", order == "OK", f"zone y-order: {order}")
        shoot(pg, "u1-02-rundetail-1440.png")

        # face 3 — expanded task detail / provenance
        pg.wait_for_selector("[data-testid='task-row']", timeout=15000)
        pg.locator("[data-testid='task-row']").first.click()
        pg.wait_for_timeout(200)
        leg("face.task-provenance.open",
            pg.locator("[data-testid='task-provenance']").count() > 0,
            "task row expansion reveals provenance")
        shoot(pg, "u1-03-task-provenance-1440.png",
              "[data-testid='task-hierarchy']")

        # face 4 — expanded rework attempt sequence
        pg.locator("#rework-section [data-testid^='rw-instance-'] button").first.click()
        pg.wait_for_selector("[data-testid^='rw-attempts-']", timeout=5000)
        leg("face.rework.attempt-rows",
            pg.locator("#rework-section tr[data-testid='rw-attempt-row']").count() > 0,
            "attempt rows render with the standing note")
        shoot(pg, "u1-04-rework-expanded-1440.png", "#rework-section")

        # the phase drawer with the U1-pinned blocks (P3-a arm, live copy)
        pg.locator("[data-testid='sp-rail'] button").first.click()
        pg.wait_for_timeout(250)
        dtext = pg.locator(".sp-drawer").inner_text()
        leg("face.drawer.rework-row", "Rework on this phase" in dtext,
            "drawer carries the rework block")
        leg("face.drawer.tasks-row",
            "Related tasks" in dtext and (
                "hierarchy comes only from the Task hierarchy" in dtext
                or "worker windows" in dtext
                or "No task data observed" in dtext),
            "drawer carries the tasks block (rows+disclaimer or a stated empty)")
        shoot(pg, "u1-04b-drawer-1440.png", ".sp-hero")
        pg.keyboard.press("Escape")

        # face 5 — workflow with parallel work and dependencies (u1-para)
        pg.goto(f"{base}/#/run/u1-para", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='wf-lanes']", timeout=15000)
        notes = pg.locator("[data-testid='wf-parallel-note']").count()
        run_notes = pg.locator("[data-testid='wf-overlap-run-note']").count()
        leg("p3c.peer-parallel-sentence", notes >= 1, f"{notes} peer parallel notes")
        leg("p3c.run-overlap-sentence", run_notes >= 2, f"{run_notes} run-stream overlap notes")
        ptext = pg.locator("[data-testid='wf-lanes']").inner_text()
        leg("p3c.no-parallel-on-root-pairs", "u1-para and" not in ptext,
            "the parallel sentence never names the run stream")
        leg("p3c.dependency-sentence", "Dependencies: Not observed" in ptext,
            "the standing dependency sentence rides the lanes face")
        shoot(pg, "u1-05-parallel-lanes-1440.png", "[data-testid='wf-lanes']")

        # face 5b — the ledger laneless caption still ships (famA)
        pg.goto(f"{base}/#/run/v0081-famA", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='wf-marker-runlevel']", timeout=15000)
        leg("p3b.ledger-caption-unchanged",
            "attach to task identity, not to a phase lane" in
            pg.locator("[data-testid='wf-marker-runlevel']").inner_text(),
            "the ledger sentence ships verbatim (pin intact)")

        # face 6 — the windowless laneless caption (u1-laneless)
        st, dl2 = api("/api/v1/runs/u1-laneless")
        vr_id = next((i["id"] for i in dl2["rework"]["instances"]
                      if i["signal"] == "verification_retry"), None)
        pg.goto(f"{base}/#/run/u1-laneless", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='wf-marker-laneless']", timeout=15000)
        ltext = pg.locator("[data-testid='wf-marker-laneless']").inner_text()
        leg("p3b.laneless-caption", "does not land on a phase lane from their recorded facts" in ltext
            and "Rework section" in ltext, f"caption: {ltext}")
        leg("p3b.no-ledger-sentence-borrowed", "attach to task identity" not in ltext,
            "the ledger WHY is never borrowed for a retry")
        leg("p3b.retry-has-no-lane-chip",
            vr_id is not None
            and pg.locator(f"[data-testid='wf-marker-{vr_id}']").count() == 0,
            f"the windowless retry id {vr_id} claims no lane chip")
        shoot(pg, "u1-06-laneless-caption-1440.png", "[data-testid='wf-lanes']")

        # face 7 — partial / empty states
        pg.goto(f"{base}/#/run/demo-42-r02", wait_until="domcontentloaded")
        pg.wait_for_selector("#rework-section", timeout=15000)
        leg("face.empty-rework", "No rework observed." in
            pg.locator("#rework-section").inner_text(),
            "absent key renders the verbatim sentence")
        shoot(pg, "u1-07-empty-partial-1440.png", "#rework-section")

        # P3-d — dense fan: hit targets + zero collision, at 1440
        pg.close()
        pg = page()
        pg.goto(f"{base}/#/run/u1-dense", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='wf-lanes']", timeout=15000)
        boxes = pg.evaluate(
            "() => [...document.querySelectorAll('[data-testid=' + String.fromCharCode(39) + 'wf-lanes' + String.fromCharCode(39) + '] .wf-node')]"
            ".map(n => { const r = n.getBoundingClientRect();"
            " return [r.left, r.top, r.right, r.bottom]; })")
        overlap = 0
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1:
                    overlap += 1
        leg("p3d.node-box-collision-zero", overlap == 0,
            f"{len(boxes)} dense nodes, {overlap} overlapping pairs")
        FACTS["collision"]["u1-dense"] = {"nodes": len(boxes), "pairs": overlap}
        clicked = 0
        total = pg.locator("[data-testid='wf-lanes'] .wf-node").count()
        for i in range(total):
            node = pg.locator("[data-testid='wf-lanes'] .wf-node").nth(i)
            node.scroll_into_view_if_needed()
            box = node.bounding_box()   # viewport coords after the scroll
            pg.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            pg.wait_for_timeout(150)
            if pg.locator(".sp-drawer").is_visible():
                clicked += 1
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(80)
        leg("p3d.every-dense-node-mouse-clickable",
            clicked == total,
            f"{clicked}/{total} nodes opened the drawer by MOUSE")
        shoot(pg, "u1-05b-dense-fan-1440.png", "[data-testid='wf-lanes']")

        # §5.3 width matrix on the busiest run (demo-42-r01)
        for w in WIDTHS:
            pg.close()
            pg = page(w)
            pg.goto(f"{base}/#/run/demo-42-r01", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='wf-lanes']", timeout=15000)
            pg.wait_for_selector("#rework-section", timeout=15000)
            # U1 fix round (review P2-1): the §5.3 no-overlap law MEASURED
            # ON THE FLAGSHIP — pairwise node-box collision count on
            # demo-42-r01 at every width (the crafted u1-dense probe alone
            # half-closed it). Hidden faces report zero visible boxes.
            dboxes = pg.evaluate(
                "() => [...document.querySelectorAll('[data-testid=' + String.fromCharCode(39) + 'wf-lanes' + String.fromCharCode(39) + '] .wf-node')]"
                ".map(n => { const r = n.getBoundingClientRect();"
                " return [r.left, r.top, r.right, r.bottom]; })"
                ".filter(b => b[2] > b[0] && b[3] > b[1])")
            doverlap = 0
            for i in range(len(dboxes)):
                for j in range(i + 1, len(dboxes)):
                    a, b = dboxes[i], dboxes[j]
                    if a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1:
                        doverlap += 1
            leg(f"p2-1.collision.{w}.demo-42-r01-zero", doverlap == 0,
                f"{len(dboxes)} demo nodes at {w}px, {doverlap} overlapping pairs")
            FACTS["collision"][f"demo-42-r01@{w}"] = {"nodes": len(dboxes), "pairs": doverlap}
            js_probe = (
                "() => {"
                " const out = { doc: document.documentElement.scrollWidth <="
                " document.documentElement.clientWidth + 1, zones: {}, small: [] };"
                " const skip = (el) => el.closest('.sp-rail-shell')"
                " || el.closest('.sp-skills') || el.closest('.th-ev')"
                " || el.closest('svg') || el.classList.contains('truncate-1');"
                " const q = String.fromCharCode(39);"
                " const zones = { lanes: '[data-testid=' + q + 'wf-lanes' + q + ']',"
                " rework: '#rework-section',"
                " hierarchy: '[data-testid=' + q + 'task-hierarchy' + q + ']' };"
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
            shoot(pg, f"u1-08-all_{w}.png")
            FACTS["overflow"][str(w)] = pg.evaluate(
                "() => [document.documentElement.scrollWidth,"
                " document.documentElement.clientWidth]")

        # narrow mobile layout face (§5.4 last item) + keyboard affordance
        pg.close()
        pg = page(390)
        pg.goto(f"{base}/#/run/demo-42-r01", wait_until="domcontentloaded")
        pg.wait_for_selector(".wf-list", state="visible", timeout=15000)
        visible_lanes = pg.locator("[data-testid='wf-lanes'] .wf-lane-track").first.is_visible()
        leg("narrow.list-face-shown", not visible_lanes,
            "lane band hidden at 390 — the list fallback carries it")
        shoot(pg, "u1-07-narrow-390.png")
        pg.close()
        pg = page(360)
        pg.goto(f"{base}/#/run/demo-42-r01", wait_until="domcontentloaded")
        pg.wait_for_selector(".wf-list", state="visible", timeout=15000)
        shoot(pg, "u1-07b-narrow-360.png")
        leg("narrow.360-no-overflow", no_h_overflow(pg), "run detail @360")
        pg.close()
        pg = page()
        pg.goto(f"{base}/#/run/demo-42-r01", wait_until="domcontentloaded")
        pg.wait_for_selector(".wf-node", timeout=15000)
        pg.evaluate("() => document.querySelector('.wf-node').focus()")
        focused = pg.evaluate(
            "() => document.activeElement.classList.contains('wf-node')")
        leg("a11y.node-focusable", focused, "lane node takes keyboard focus")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(200)
        leg("a11y.node-enter-opens-drawer",
            pg.locator(".sp-drawer").is_visible(), "Enter opens the phase drawer")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(150)
        leg("a11y.escape-closes-drawer",
            not pg.locator(".sp-drawer").is_visible(), "Escape closes it")
        br.close()

    FACTS["faces"]["served"] = base
finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS / "facts_u1.json").write_text(json.dumps(FACTS, indent=1), encoding="utf-8")
print("\nRED" if FACTS["red"] else "\nALL GREEN", len(FACTS["red"]), "failures")
sys.exit(1 if FACTS["red"] else 0)

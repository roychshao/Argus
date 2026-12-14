#!/usr/bin/env python3
"""Argus v0.0.10 knife M9 — U1-era figure RE-SHOOT + Relations fold evidence.

Why: docs/evidence/argus-v009-010-combined-report.html embedded six v0.0.9-u1
figures (u1-01, u1-02, u1-03, u1-05b, u1-06, u1-07) whose faces predate M4
(the Tree|List toggle they show was REMOVED), M6 (intra-zone order) and now
M9 (the Relations fold). THE SAME faces (same routes, same seeds — demo 42 +
the sdd_home corpus + the three U1 probe runs) are re-shot here against the
CURRENT tip build, Part A live, as u1r-* into shots/. The ORIGINALS stay
untouched in docs/evidence/v009-u1 (history stands); the report swaps in the
u1r faces with a "re-shot at <tip>" provenance note.

Pattern: the established blade harness (u1_shots.py / m4_shots.py) — real
uvicorn on THIS tree + demo seed 42 + the sdd_home corpus through the real
/ingest door + the twin-carrying probes through the door function + a BUILT
dist (web/dist at the pinned tip). Deterministic, rerunnable x2 (the run
hashes every PNG; byte-equality across runs is the determinism gate).

Extra M9 legs (the owner ruling "the left side of Relations is too empty as
well — make relations foldable" — this script PROVES the live fold, the vitest
pins hold the source):
  * first-paint states: edges>0 expanded with the count; the crafted
    NO-relations run m9-empty folded with the honest zero word;
  * the toggle flips the DOM (aria-expanded true<->false, the edge list
    enters/leaves the DOM — never a hidden duplicate);
  * keyboard legs: Tab-focusable button, Enter toggles, Escape folds;
  * folded-layout roster at 1440/1024/768/390/360: zero horizontal
    overflow, the summary row is the collapsed height, Evidence
    completeness sits directly beneath it (takes the flow — no left
    dead-space column of tall rail content), touch floor >= 40px.
Writes facts_u1r.json + labelled PNGs into shots/; exit != 0 on RED.
"""
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_M9_ROOT",
                           str(Path(__file__).resolve().parents[3])))
DIST = Path(os.environ.get("ARGUS_M9_DIST", str(ROOT / "web" / "dist")))
assert DIST.is_dir(), "build web/dist first (npm run build in web/)"
sys.path.insert(0, str(ROOT))
from argus.demo import seed as demo_seed  # noqa: E402
from argus.events import new_event_id  # noqa: E402

# /tmp is at capacity on this host: ALL scratch lives under /workspace.
TMP = Path(os.environ.get("ARGUS_M9_TMP", "/workspace/.m9-live"))
os.environ["TMPDIR"] = str(TMP)
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"
demo_seed(DB, seed_value=42)

SHOTS = Path(__file__).resolve().parent / "shots"
SHOTS.mkdir(exist_ok=True)
PORT = int(os.environ.get("ARGUS_M9_PORT", "8977"))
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

TIP = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                     capture_output=True, text=True).stdout.strip()
FACTS = {"build_pin": TIP, "faces": {}, "red": [], "fold": {},
         "widths": {}, "hashes": {}}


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
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as exc:
        print(f"HTTP {exc.code} on {path}: {exc.read().decode()[:300]}")
        raise


# ------------------------------------------------- probe builders (VERBATIM
# from docs/evidence/v009-u1/u1_shots.py — the SAME crafted faces)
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


def shot_sha(name):
    return hashlib.sha256((SHOTS / name).read_bytes()).hexdigest()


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

    from argus.backend import ingest as ingest_door
    from argus.backend.storage import Store
    dstore = Store(DB)
    for run, batch in (batch_laneless(), batch_para(), batch_dense()):
        st, body = ingest_door.ingest_events(
            dstore, {**batch, "origin": "historical_import"})
        leg(f"ingest-{run}", st == 200, str(body)[:120])
    dstore.close()

    # wire-level confirmations BEFORE the browser (same faces, same seeds)
    st, dl = api("/api/v1/runs/demo-42-r01")
    n_edges = len(dl.get("relations") or [])
    leg("wire.demo-42-r01.relations", n_edges > 0, f"{n_edges} edges on the flagship")
    st, dl2 = api("/api/v1/runs/u1-laneless")
    sigs = [i["signal"] for i in (dl2.get("rework") or {}).get("instances", [])]
    leg("wire.u1-laneless", "verification_retry" in sigs, f"rework signals {sigs}")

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

        # ---- face 1 — dashboard, desktop (dashboard FIRST: the run roster
        # must match the original face BEFORE the m9-empty probe exists)
        pg = page()
        pg.goto(f"{base}/#/", wait_until="domcontentloaded")
        pg.wait_for_selector("section, main", timeout=15000)
        shoot(pg, "u1r-01-dashboard-1440.png")
        leg("face.dashboard-1440", True, "dashboard painted")

        # ---- M9 fold legs on the flagship (expanded default — edges>0)
        pg.goto(f"{base}/#/run/demo-42-r01", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='relations-list']", timeout=15000)
        state = pg.locator("[data-testid='relations-toggle']").get_attribute("aria-expanded")
        leg("fold.default-expanded", state == "true",
            f"aria-expanded={state} with {n_edges} edges")
        count_line = pg.locator("[data-testid='relations-toggle']").inner_text()
        # the .ds-kpi-label carrier face uppercases the line (house cap
        # label) — the copy LAW rides the model string, proven case-free.
        leg("fold.count-summary", f"{n_edges} edges observed" in count_line.lower() or
            (n_edges == 1 and "1 edge observed" in count_line.lower()),
            f"summary: {count_line!r}")
        rows_open = pg.locator("[data-testid='relations-list'] .vp-steps li").count()
        leg("fold.facts-visible", rows_open == n_edges,
            f"{rows_open}/{n_edges} edge rows on first paint")
        # toggle flips the DOM (live click leg)
        pg.locator("[data-testid='relations-toggle']").click()
        leg("fold.click-folds",
            pg.locator("[data-testid='relations-toggle']").get_attribute("aria-expanded") == "false"
            and pg.locator("[data-testid='relations-list'] .vp-steps").count() == 0,
            "aria false + the list is GONE from the DOM (not hidden)")
        pg.locator("[data-testid='relations-toggle']").click()
        leg("fold.click-expands",
            pg.locator("[data-testid='relations-toggle']").get_attribute("aria-expanded") == "true"
            and pg.locator("[data-testid='relations-list'] .vp-steps li").count() == n_edges,
            "the flip is round-trip")
        # keyboard legs: Tab focus, Enter toggles, Escape folds (house law)
        pg.evaluate("() => document.querySelector('[data-testid=\"relations-toggle\"]').focus()")
        focused = pg.evaluate(
            "() => document.activeElement.getAttribute('data-testid') === 'relations-toggle'")
        leg("fold.keyboard-focus", focused, "the toggle takes keyboard focus")
        pg.keyboard.press("Enter")
        leg("fold.enter-folds",
            pg.locator("[data-testid='relations-toggle']").get_attribute("aria-expanded") == "false",
            "Enter flips the disclosure")
        pg.keyboard.press("Enter")
        pg.keyboard.press("Escape")
        leg("fold.escape-folds",
            pg.locator("[data-testid='relations-toggle']").get_attribute("aria-expanded") == "false",
            "Escape folds (house a11y law)")
        pg.keyboard.press("Enter")  # back to the DEFAULT expanded face for the shot
        FACTS["fold"]["demo-42-r01"] = {"edges": n_edges, "rows": rows_open}

        # ---- face 2 — Run Detail with hierarchy and workflow (same route)
        pg.wait_for_selector("[data-testid='wf-lanes']", timeout=15000)
        pg.wait_for_selector("[data-testid='task-hierarchy']", timeout=15000)
        leg("face.rundetail.lanes+hierarchy", True, "lanes + hierarchy both paint")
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
        shoot(pg, "u1r-02-rundetail-1440.png")

        # ---- face 3 — expanded task detail / provenance
        pg.wait_for_selector("[data-testid='task-row']", timeout=15000)
        pg.locator("[data-testid='task-row']").first.click()
        pg.wait_for_timeout(200)
        leg("face.task-provenance.open",
            pg.locator("[data-testid='task-provenance']").count() > 0,
            "task row expansion reveals provenance")
        shoot(pg, "u1r-03-task-provenance-1440.png",
              "[data-testid='task-hierarchy']")
        pg.close()

        # ---- face 5b — the dense fan (u1-dense)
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
        shoot(pg, "u1r-05b-dense-fan-1440.png", "[data-testid='wf-lanes']")

        # ---- face 6 — the windowless laneless caption (u1-laneless)
        pg.goto(f"{base}/#/run/u1-laneless", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='wf-marker-laneless']", timeout=15000)
        ltext = pg.locator("[data-testid='wf-marker-laneless']").inner_text()
        leg("p3b.laneless-caption", "does not land on a phase lane from their recorded facts" in ltext,
            f"caption: {ltext}")
        shoot(pg, "u1r-06-laneless-caption-1440.png", "[data-testid='wf-lanes']")
        pg.close()

        # ---- face 7 — partial / empty states (demo-42-r02 rework face)
        pg = page()
        pg.goto(f"{base}/#/run/demo-42-r02", wait_until="domcontentloaded")
        pg.wait_for_selector("#rework-section", timeout=15000)
        leg("face.empty-rework", "No rework observed." in
            pg.locator("#rework-section").inner_text(),
            "absent key renders the verbatim sentence")
        shoot(pg, "u1r-07-empty-partial-1440.png", "#rework-section")

        # ---- M9 empty-relations probe: NO tool_call/artifact/verification
        # facts -> the relations key never ships -> FOLDED BY DEFAULT face.
        st, body = api("/ingest", {"events": [
            mk_event("m9-empty", 0, "run_started", {"title": "M9 — no relations observed"},
                     ts_of(0), dataset="live"),
            mk_event("m9-empty", 1, "run_status", {"status": "done"}, ts_of(30),
                     dataset="live"),
        ], "origin": "live"})
        leg("ingest-m9-empty", st == 200, str(body)[:120])
        st, de = api("/api/v1/runs/m9-empty")
        leg("wire.m9-empty.no-relations", de.get("relations") is None,
            "the key never ships empty (iron law 2) — the honest face it drives")
        pg.goto(f"{base}/#/run/m9-empty", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='relations-list']", timeout=15000)
        leg("fold.empty-default-folded",
            pg.locator("[data-testid='relations-toggle']").get_attribute("aria-expanded") == "false",
            "zero edges -> the summary row only")
        esummary = pg.locator("[data-testid='relations-toggle']").inner_text()
        leg("fold.empty-zero-word", "no relations observed" in esummary.lower(),
            f"summary: {esummary!r}")
        pg.locator("[data-testid='relations-toggle']").click()  # one Enter away
        leg("fold.empty-one-enter-open", "the derivation carried no edges" in
            pg.locator("[data-testid='relations-list']").inner_text(),
            "expanding reveals the full honest sentence")
        pg.close()

        # ---- folded-layout width matrix on the flagship: overflow /
        # collision / summary-row geometry / touch floor at every face
        for w in WIDTHS:
            pg = page(w)
            pg.goto(f"{base}/#/run/demo-42-r01", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='relations-toggle']", timeout=15000)
            pg.locator("[data-testid='relations-toggle']").click()  # user-folds
            geo = pg.evaluate(
                "() => { const rail = document.querySelector('[data-testid=\"methodology-rail\"]');"
                " const rel = document.querySelector('[data-testid=\"relations-list\"]');"
                " const comp = document.querySelector('[data-testid=\"evidence-completeness\"]');"
                " const btn = document.querySelector('[data-testid=\"relations-toggle\"]');"
                " const rr = rel.getBoundingClientRect(), cr = comp.getBoundingClientRect(),"
                " br = btn.getBoundingClientRect();"
                " const rowGap = parseFloat(getComputedStyle(rail).rowGap) || 0;"
                " const bodyIn = !!rel.querySelector('.vp-steps, p');"
                " let below = 0;"
                " for (const n of rel.querySelectorAll('*'))"
                "   if (n.getBoundingClientRect().bottom > br.bottom + 1) below += 1;"
                " return { relTop: rr.top, relBottom: rr.bottom, btnH: br.height,"
                " compTop: cr.top, gap: cr.top - rr.bottom, rowGap, bodyIn, below,"
                " doc: document.documentElement.scrollWidth <="
                " document.documentElement.clientWidth + 1 }; }")
            leg(f"folded.{w}.body-gone", not geo["bodyIn"],
                "folded Relations ships its summary row ONLY")
            leg(f"folded.{w}.nothing-under-summary", geo["below"] == 0,
                f"{geo['below']} stray descendants under the summary (rel h={geo['relBottom'] - geo['relTop']:.0f})")
            leg(f"folded.{w}.completeness-takes-flow",
                abs(geo["gap"] - geo["rowGap"]) < 1.5,
                f"completeness sits EXACTLY one rail-gap under the folded summary "
                f"(gap {geo['gap']:.1f} == rowGap {geo['rowGap']:.1f}) — no dead column")
            leg(f"folded.{w}.touch-floor", geo["btnH"] >= 40,
                f"summary row height {geo['btnH']:.1f}px")
            leg(f"folded.{w}.no-overflow", geo["doc"], f"document @ {w}px folded state")
            shot = f"u1r-fold-{w}.png"
            pg.locator("[data-testid='methodology-rail']").scroll_into_view_if_needed()
            pg.wait_for_timeout(120)
            pg.screenshot(path=str(SHOTS / shot))
            FACTS["widths"][str(w)] = geo
            # expanded-state overflow (the untouched default face)
            pg.reload(wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='relations-toggle']", timeout=15000)
            leg(f"expanded.{w}.no-overflow", no_h_overflow(pg), f"document @ {w}px")
            pg.close()

        br.close()

    FACTS["faces"]["served"] = base
    for p in sorted(SHOTS.glob("u1r-*.png")):
        FACTS["hashes"][p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS.parent / "facts_u1r.json").write_text(json.dumps(FACTS, indent=1),
                                             encoding="utf-8")
print("\nRED" if FACTS["red"] else "\nALL GREEN", len(FACTS["red"]), "failures")
sys.exit(1 if FACTS["red"] else 0)

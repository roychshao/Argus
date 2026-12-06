# Argus R1 knife — FRESH screenshot matrix for the combined v0.0.8 + v0.0.8.1
# report. Tip 634afe6 (branch v0.0.8.1-r1), demo:42 seed + sdd_home fixture
# corpus + live edge injections, ALL through the real app (uvicorn + /ingest
# origin=live), same server pattern as .superpowers/sdd-v0081/e2e_v0081.py
# and .superpowers/sdd-v008/r5_shots.py. 14 labelled faces + a facts.json of
# live-computed identities for Part IV of the report.
import hashlib
import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_R1_ROOT",
                           "/workspace/artifacts/argus/.superpowers/wt-r1"))
DIST = ROOT / "web" / "dist"
assert DIST.is_dir(), "build web/dist first (npm run build in wt-r1/web/)"
sys.path.insert(0, str(ROOT))
from argus.demo import seed as demo_seed  # noqa: E402
from argus.events import new_event_id  # noqa: E402

TMP = Path("/tmp/argus-r1-shots")
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"
demo_seed(DB, seed_value=42)

SHOTS = ROOT / "docs" / "evidence" / "r1-shots"
SHOTS.mkdir(parents=True, exist_ok=True)

PORT = int(os.environ.get("ARGUS_R1_PORT", "8951"))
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

FACTS = {"faces": {}, "identities": {}, "red": []}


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


def mkev(run, seq, kind, payload, ts, worker=None):
    eid = new_event_id()
    tr = {"run_id": run}
    if worker:
        tr["worker_id"] = worker
    return {"event_id": eid, "occurred_at": ts,
            "source": {"runtime": "hermes", "native_id": f"n-{eid[:8]}",
                       "native_type": kind, "raw_ref": f"raw://live/{eid}"},
            "trace": tr, "seq": seq, "kind": kind, "payload": payload}


try:
    deadline = time.time() + 25
    while time.time() < deadline:
        try:
            api("/api/v1/instance"); break
        except Exception:
            time.sleep(0.3)
    else:
        sys.exit("server never came up")

    # ---- sdd_home corpus through the REAL front door (v0.0.8.1 T3 pattern)
    STREAMS = json.loads((ROOT / "fixtures/synthetic/sdd_home/streams.json")
                         .read_text(encoding="utf-8"))["streams"]
    for fam, evs in STREAMS.items():
        st, body = api("/ingest", {"events": evs, "origin": "live"})
        leg(f"ingest-{fam}", st == 200, f"{len(evs)} events via /ingest")

    # ---- edge injections (Part IV faces riding real door, v5 pattern)
    # b: clock-skew run (end BEFORE start -> duration INVALID, invalid_n+)
    st, _ = api("/ingest", {"events": [
        mkev("r1-skew", 0, "run_started", {}, "2026-12-01T10:00:00+00:00"),
        mkev("r1-skew", 1, "run_status", {"status": "done"},
             "2026-12-01T09:00:00+00:00")], "origin": "live"})
    leg("ingest-skew", st == 200, "negative-span run through /ingest")
    # token series real points on two separate days -> the dashed bridge face
    for d, tin in (("03", 100), ("05", 200)):
        st, _ = api("/ingest", {"events": [
            mkev(f"r1-usage-{d}", 0, "run_started", {},
                 f"2026-12-{d}T12:00:00+00:00"),
            mkev(f"r1-usage-{d}", 1, "run_status",
                 {"status": "done", "usage": {"input_tokens": tin,
                                              "output_tokens": 10}},
                 f"2026-12-{d}T12:30:00+00:00")], "origin": "live"})
        leg(f"ingest-usage-{d}", st == 200, "usage-bearing terminal fact")
    # zero-span worker stage (started == ended at second resolution)
    st, _ = api("/ingest", {"events": [
        mkev("r1-zero", 0, "run_started", {}, "2026-12-01T14:00:00+00:00"),
        mkev("r1-zero", 1, "tool_call", {"name": "terminal",
             "args_excerpt": "{\"command\": \"pytest -q\"}"},
             "2026-12-01T14:05:00+00:00", worker="r1-zero-w1"),
        mkev("r1-zero", 2, "worker_status", {"status": "done"},
             "2026-12-01T14:05:00+00:00", worker="r1-zero-w1"),
        mkev("r1-zero", 3, "run_status", {"status": "done"},
             "2026-12-01T14:10:00+00:00")], "origin": "live"})
    leg("ingest-zero", st == 200, "zero-span worker stage through /ingest")

    # ---- live identities (Part IV: computed here, asserted, reported)
    st, stats = api("/api/v1/stats")
    tr = stats["trends"]; tot = stats["totals"]
    runs_vals = [b["runs_n"] for b in tr["buckets"]]
    ident = {
        "sum(runs_n)+unbucketed_runs==totals.runs":
            sum(runs_vals) + tr.get("unbucketed_runs", 0) == tot["runs"],
        "sum(failed_n)+unbucketed_failed_n==totals.by_status.failed":
            sum(b["failed_n"] for b in tr["buckets"])
            + tr.get("unbucketed_failed_n", 0) == tot["by_status"]["failed"],
        "true-zero buckets present (count family, int 0 not null)":
            any(v == 0 for v in runs_vals),
        "invalid_n == 1 after live skew": stats["duration"].get("invalid_n") == 1,
        "invalid_n subset missing_n (missing_n==runs-count)":
            stats["duration"].get("invalid_n", 0)
            <= stats["missing"]["run_duration_ms"]["missing_n"] == tot["runs"]
            - stats["duration"]["count"],
    }
    FACTS["identities"] = {k: bool(v) for k, v in ident.items()}
    for k, v in ident.items():
        leg("identity", v, k)

    # ---- replay idempotency (v0.0.8.1 E-leg face)
    def _canon_digest():
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        rows = con.execute("SELECT event_id, run_id, seq, occurred_at, kind, "
                           "event FROM canonical ORDER BY run_id, seq").fetchall()
        con.close()
        return hashlib.sha256(repr(rows).encode()).hexdigest(), len(rows)

    faceA0 = json.dumps(api("/api/v1/runs/v0081-famA")[1].get("sdd_evidence"),
                        sort_keys=True, ensure_ascii=False)
    d0, n0 = _canon_digest()
    st, body = api("/ingest", {"events": STREAMS["famA"], "origin": "live"})

    def _disp(x):
        out = []
        if isinstance(x, dict):
            if "disposition" in x:
                out.append(x["disposition"])
            for v in x.values():
                out += _disp(v)
        elif isinstance(x, list):
            for v in x:
                out += _disp(v)
        return out

    dup = all(d == "duplicate" for d in _disp(body))
    FACTS["identities"]["replay: all dispositions duplicate"] = bool(dup)
    faceA1 = json.dumps(api("/api/v1/runs/v0081-famA")[1].get("sdd_evidence"),
                        sort_keys=True, ensure_ascii=False)
    d1, n1 = _canon_digest()
    FACTS["identities"]["replay: evidence face byte-identical"] = faceA0 == faceA1
    FACTS["identities"]["replay: canonical rows stable"] = (d0 == d1 and n0 == n1)
    leg("replay", faceA0 == faceA1 and d0 == d1,
        f"rows {n0}={n1}, face {'byte-identical' if faceA0 == faceA1 else 'DRIFT'}")

    # ====================================================== the 14 faces
    from playwright.sync_api import sync_playwright

    def shot(pg, path, full=False, sel=None):
        p = SHOTS / path
        if sel:
            pg.locator(sel).first.screenshot(path=str(p))
        else:
            pg.screenshot(path=str(p), full_page=full)
        return p

    with sync_playwright() as pw:
        br = pw.chromium.launch()

        def page(w=1440, h=900):
            return br.new_page(viewport={"width": w, "height": h},
                               reduced_motion="reduce")

        # 01 — Dashboard @1440 (demo + sdd_home + edges, one corpus)
        pg = page(); pg.goto(base + "/#/", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='dashboard-view']", timeout=15000)
        pg.wait_for_timeout(700)
        shot(pg, "r1-01-dashboard-1440.png", full=True); pg.close()

        # 02 — Trends close-up: dashed bridge (token null gap) + true-zero
        pg = page(); pg.goto(base + "/#/", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='trend-chart']", timeout=15000)
        pg.wait_for_timeout(700)
        nb = pg.locator("[data-testid='trend-bridge']").count()
        leg("face-02", nb >= 1, f"trend-bridge elements: {nb}")
        shot(pg, "r1-02-trends-bridge-1440.png",
             sel="[data-testid='trend-chart']"); pg.close()

        # 03 — Stats absence faces + invalid pill (KPI duration cell)
        pg = page(); pg.goto(base + "/#/", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='kpi-band']", timeout=15000)
        pg.wait_for_timeout(700)
        txt = pg.locator("[data-testid='kpi-cell-duration']").inner_text()
        leg("face-03", "invalid" in txt, f"duration KPI note: {txt!r}")
        shot(pg, "r1-03-stats-invalid-pill-1440.png",
             sel="[data-testid='kpi-band']"); pg.close()

        # 04/05 — Runs Explorer @1440 + @390
        for n, (w, tag, full) in enumerate(((1440, "1440", True),
                                            (390, "390", True)), start=4):
            pg = page(w, 900 if w >= 768 else 844)
            pg.goto(base + f"/#/runs", wait_until="domcontentloaded")
            pg.wait_for_selector(".runs-row", timeout=15000)
            pg.wait_for_timeout(500)
            shot(pg, f"r1-{n:02d}-runs-{tag}.png", full=full); pg.close()

        # 06 — RunDetail six zones, top @1440 (demo sdd_full run)
        pg = page(); pg.goto(base + "/#/run/demo-42-r01", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='workflow-bar']", timeout=15000)
        pg.wait_for_timeout(700)
        zones = {z: pg.locator(f"[data-testid='{z}']").count() for z in
                 ("run-overview", "execution-timeline", "methodology-zone",
                  "artifacts-zone", "verification-zone", "events-page")}
        leg("face-06", all(v >= 1 for v in zones.values()), str(zones))
        shot(pg, "r1-06-rundetail-sixzones-1440.png", full=True); pg.close()

        # 07 — Timeline two-track with the REAL zero-span micro-tick
        pg = page(); pg.goto(base + "/#/run/r1-zero", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='workflow-bar']", timeout=15000)
        pg.wait_for_timeout(600)
        ticks = pg.locator(".wt-seg-tick").count()
        leg("face-07", ticks >= 1, f".wt-seg-tick count: {ticks}")
        shot(pg, "r1-07-timeline-zero-tick-1440.png",
             sel="[data-testid='execution-timeline']"); pg.close()

        # 08 — Methodology rail with SDD evidence chips (famA: all-mechanical)
        pg = page(); pg.goto(base + "/#/run/v0081-famA", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='sp-rail']", timeout=15000)
        pg.wait_for_timeout(700)
        chips = pg.locator("[data-testid^='sdd-rail-chips']").count()
        mech = pg.locator(".sdd-tier-mechanical").count()
        leg("face-08", chips >= 1 and mech >= 1, f"chips={chips} mechanical glyphs={mech}")
        shot(pg, "r1-08-methodology-rail-chips-1440.png",
             sel="[data-testid='sp-rail']"); pg.close()

        # 09 — Evidence drawer, three tiers + claim-only trap + conflict dual
        pg = page(); pg.goto(base + "/#/run/v0081-famC", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='sp-rail']", timeout=15000)
        pg.wait_for_timeout(500)
        pg.locator("[data-testid='sp-rail'] button[data-phase]").first.click()
        pg.wait_for_timeout(700)
        claim = pg.locator("[data-testid='sdd-row'][data-sdd-strength='claim-only']").count()
        fll = pg.locator("[data-testid='sdd-row'][data-sdd-strength='file-landed']").count()
        t3 = pg.locator("[data-testid='sdd-task-3']")
        notobs = t3.count() and "Not observed" in t3.inner_text()
        leg("face-09", claim >= 3 and fll >= 1 and notobs,
            f"claim-only rows={claim}, file-landed rows={fll}, task3 'Not observed'={notobs}")
        shot(pg, "r1-09-evidence-drawer-tiers-1440.png", full=True); pg.close()

        # 10 — honest empty: recognized-but-silent (famE) drawer quiet line
        pg = page(); pg.goto(base + "/#/run/v0081-famE", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='sp-rail']", timeout=15000)
        pg.wait_for_timeout(500)
        pg.locator("[data-testid='sp-rail'] button[data-phase]").first.click()
        pg.wait_for_timeout(600)
        empty = pg.locator("[data-testid='sdd-empty']")
        leg("face-10", empty.count() == 1
            and "No SDD evidence recorded for this run" in empty.inner_text(),
            "famE honest quiet line")
        shot(pg, "r1-10-evidence-empty-famE-1440.png", full=True); pg.close()

        # 11 — Artifacts lane (zone 4, three-state track). demo-42-r10 is
        # the artifact-bearing run in this seeded corpus (artifacts==1 face).
        pg = page(); pg.goto(base + "/#/run/demo-42-r10", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='artifact-lane']", timeout=15000)
        pg.wait_for_timeout(600)
        rows = pg.locator("[data-testid='artifact-lane'] .art-row, "
                          "[data-testid='artifact-lane'] li").count()
        leg("face-11", rows >= 1, f"artifact rows visible: {rows}")
        shot(pg, "r1-11-artifacts-lane-1440.png",
             sel="[data-testid='artifacts-zone']"); pg.close()

        # 12 — Verification zone (zone 5 table + ladder) — r10 carries a
        # verification fact in this corpus (verif==1).
        pg = page(); pg.goto(base + "/#/run/demo-42-r10", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='verification-table']", timeout=15000)
        pg.wait_for_timeout(600)
        shot(pg, "r1-12-verification-zone-1440.png",
             sel="[data-testid='verification-zone']"); pg.close()

        # 13 — Raw Events: search hits + inline inspector open (zone 6)
        pg = page(); pg.goto(base + "/#/run/demo-42-r01", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='events-page']", timeout=15000)
        pg.wait_for_timeout(1200)
        pg.fill("[data-testid='v2-search']", "tool")
        pg.wait_for_timeout(500)
        n_rows = pg.locator("[data-testid='events-page'] li.ev-row").count()
        leg("face-13a", n_rows >= 1, f"search 'tool' -> {n_rows} narrowed rows")
        pg.locator("[data-testid='events-page'] li.ev-row button").first.click()
        pg.wait_for_selector("[data-testid='event-inspector']", timeout=10000)
        pg.wait_for_timeout(400)
        ins = pg.locator("[data-testid='event-inspector']").count()
        leg("face-13", ins >= 1, "inline inspector open under search")
        shot(pg, "r1-13-raw-events-search-inspector-1440.png",
             sel="[data-testid='events-page']"); pg.close()

        # 14 — RunDetail @390 full page (responsive honesty face)
        pg = page(390, 844)
        pg.goto(base + "/#/run/demo-42-r01", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='workflow-bar']", timeout=15000)
        pg.wait_for_timeout(700)
        shot(pg, "r1-14-rundetail-390-full.png", full=True); pg.close()

        br.close()

finally:
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except Exception:
        proc.kill()

(SHOTS / "r1-facts.json").write_text(
    json.dumps(FACTS, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
print("RED LEGS:", FACTS["red"] or "none")
sys.exit(1 if FACTS["red"] else 0)

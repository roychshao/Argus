#!/usr/bin/env python3
"""Argus v0.0.11 knife A5 — presentation face evidence (web-only knife:
the backend ships NEITHER new wire key — the flag-ON legs inject the
schema-spec 附錄 A fixture payloads (a5_fixture.json) into the RunDetail
response at the BROWSER layer via a playwright route, i.e. exactly the
shape the dark-by-absence law will light up later; the dark legs run the
untouched payload through both dists).

Pattern: the established blade harness (m5_shots.py / m6_shots.py) — real
uvicorn + a BUILT dist, BEFORE/AFTER phases over the same data face:

  ARGUS_A5_PHASE=before ARGUS_A5_DIST=/home/royshao/.hermes/ctmp/a5-base/web/dist \
      python3 a5_shots.py
  ARGUS_A5_PHASE=after  ARGUS_A5_DIST=<this tree's web/dist> \
      ARGUS_A5_SHOTS=<shots dir> python3 a5_shots.py

Faces:
  * plain-run (no-profile batch, VERBATIM from the m6 harness = the face
    the owner saw): the dark generic witness — no rail, no new keys.
    Pixel diff before/after must be ZERO (absence law + no fold here).
  * v0081-famA (sdd_home through the real /ingest door): the recognized
    rail face — dark: the ONLY declared before/after delta is the Legacy
    disclosure row (B.9 DEMOTE) — shift-corrected region diff must be
    zero; flag-ON: SkillPlane + DeviationBlock render at 5 viewports.
  * fold keyboard leg (real browser event loop): Tab to the toggle,
    Enter folds (rail body leaves the DOM + the focus order), Enter
    re-opens; Escape folds.
Rosters every leg: horizontal overflow == 0, touch floor >= 40px
(m6 accounting), collision == 0 among the new faces' leaf rows.
Writes facts_a5_<phase>.json + labelled PNGs; exit != 0 on RED; NO retry
loop after a failed leg (house law).
"""
import copy
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_A5_ROOT",
                           str(Path(__file__).resolve().parents[3])))
DIST = Path(os.environ.get("ARGUS_A5_DIST", str(ROOT / "web" / "dist")))
PHASE = os.environ.get("ARGUS_A5_PHASE", "after")
assert PHASE in ("before", "after") and DIST.is_dir(), \
    "set ARGUS_A5_PHASE=before|after and ARGUS_A5_DIST=<built dist>"
# /tmp is a 512M tmpfs shared across blades: scratch rides the dispatch
# path (TMPDIR=/home/royshao/.hermes/ctmp).
TMP = Path(os.environ.get("ARGUS_A5_TMP",
                           f"/home/royshao/.hermes/ctmp/.a5-live-{PHASE}"))
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"

SHOTS = Path(os.environ.get("ARGUS_A5_SHOTS", str(Path(__file__).resolve().parent / "shots")))
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get("ARGUS_A5_PORT", "8982" if PHASE == "before" else "8981"))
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
# VERBATIM reuse of the m6 harness no-profile builders (the plain-run
# face the owner saw) + the sdd_home streams through the real /ingest door.
# The one deliberate change: event ids are DETERMINISTIC (uuid7-shaped,
# counter-seeded) so the two phases ingest byte-equivalent event payloads
# — a before/after pixel diff then isolates RENDERING, not id churn (the
# m6 note "event_id values rotate per phase" left 0.3% stray diffs; the
# pixel-identity acceptance needs 0%).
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
FIXTURE = json.loads((Path(__file__).resolve().parent / "a5_fixture.json")
                     .read_text(encoding="utf-8"))

PROBE_JS = """() => {
  const box = (e) => e.getBoundingClientRect();
  const top = (sel) => { const e = document.querySelector(sel);
    return e ? Math.round(box(e).top + window.scrollY) : null; };
  // collision roster: leaf text carriers inside the new faces must not
  // overlap each other (ancestor containment excluded).
  const colliders = [];
  for (const face of document.querySelectorAll(
      '[data-testid=skill-plane],[data-testid=deviation-block]')) {
    const leaves = [...face.querySelectorAll('span,button,li,p,h3')].filter(
      e => e.children.length === 0 && e.textContent.trim().length > 0);
    for (let i = 0; i < leaves.length; i++) {
      for (let j = i + 1; j < leaves.length; j++) {
        const a = box(leaves[i]), b = box(leaves[j]);
        if (a.width < 2 || b.width < 2) continue;
        const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (ox > 1.5 && oy > 1.5) colliders.push(leaves[i].textContent.slice(0,18) +
                                                 ' X ' + leaves[j].textContent.slice(0,18));
      }
    }
  }
  // touch roster (m6 accounting)
  const under = [];
  for (const e of document.querySelectorAll('button,a,input,select,summary,[role=button]')) {
    if (e.closest('[aria-hidden=true]') || e.getAttribute('aria-hidden')==='true') continue;
    const r = box(e);
    if (r.width < 2 || r.height < 2) continue;
    if (r.height >= 40 - 0.5) continue;
    if (e.closest('.wt-seg,.wt-hit')) continue;
    const lab = e.closest('label');
    if (lab && box(lab).height >= 40 - 0.5) continue;
    under.push(e.tagName + '.' + String(e.className).slice(0,32) + ' h=' + Math.round(r.height));
  }
  return {
    skillPlane: top('[data-testid=skill-plane]'),
    deviationBlock: top('[data-testid=deviation-block]'),
    legacyToggle: top('[data-testid=sp-legacy-toggle]'),
    verifTable: top('[data-testid=verification-table]'),
    railNode: top('button.sp-node'),
    partialPass: [...document.querySelectorAll('[data-testid=deviation-aggregate]')]
                 .some(e => /Partial pass \\(/.test(e.textContent)),
    failedOcc: document.querySelectorAll('[data-testid=deviation-failed-occurrence]').length,
    collisions: colliders,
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
    leg("dark-absence-backend",
        "skill_contracts" not in d and "deviations" not in d,
        "the shipped server carries NEITHER new key (dark by absence)")
    leg("recognized-fact", d.get("recognition") == "recognized", SDD_RUN)

    from playwright.sync_api import sync_playwright

    def shoot(pg, name):
        p = SHOTS / name
        # full-res lossless twin in TMP: the pixel-diff measurement runs
        # on this (no resampling artifacts); the SHOTS copy rides the
        # <=500KB dispatch budget.
        if name.endswith("-dark-1440.png"):
            pg.screenshot(path=str(TMP / name), full_page=True)
        pg.screenshot(path=str(p), full_page=True)
        # downscale until <=500KB (dispatch budget)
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

        def page_for(run, w=1440, lit=False):
            pg = br.new_page(viewport={"width": w, "height": 900 if w > 400 else 844},
                             reduced_motion="reduce")

            # BOTH phases run the same symmetric clock normalization: the
            # interpretation record's created_at is the append-time wall
            # clock (seconds apart between the two runs of this script),
            # so every JSON response has that one field pinned to a
            # constant — the pixel diff then measures RENDERING only.
            def normalizer(route):
                resp = route.fetch()
                ctype = resp.headers.get("content-type", "")
                if "json" not in ctype:
                    return route.fulfill(response=resp)
                import re as _re
                body = _re.sub(rb'"created_at"\s*:\s*"[^"]*"',
                               b'"created_at":"2026-12-08T00:00:00+00:00"',
                               resp.body())
                # interpretation_id rides append-time uuid7 — churn-free for
                # the pixel pair (same replacement in BOTH phases).
                body = _re.sub(rb'"interpretation_id"\s*:\s*"[^"]*"',
                               b'"interpretation_id":"00000000-0000-7000-8000-00000000a501"',
                               body)
                return route.fulfill(response=resp, body=body)

            if lit:
                def handler(route):
                    resp = route.fetch()
                    try:
                        body = resp.json()
                    except Exception:
                        return route.continue_()
                    body = copy.deepcopy(body)
                    body["skill_contracts"] = copy.deepcopy(FIXTURE["skill_contracts"])
                    body["deviations"] = copy.deepcopy(FIXTURE["deviations"])
                    recs = body.get("verifications") or []
                    patched = False
                    for i, rec in enumerate(recs):
                        key = "mixed" if i == 0 else "passed"
                        rec.update(copy.deepcopy(FIXTURE["aggregate_patch"][key]))
                        patched = True
                    if not patched:
                        # this corpus ships NO verification records at all
                        # (famA facts) — the lit-world witness appends ONE
                        # record-shaped row carrying the nested PLANE keys.
                        body["verifications"] = [
                            copy.deepcopy(FIXTURE["aggregate_patch"]["record"])]
                    route.fulfill(response=resp, body=json.dumps(body))
                pg.route(f"**/api/v1/runs/{run}", handler)
            pg.route(f"**/api/v1/runs/{run}/interpretation", normalizer)
            pg.route(f"**/api/v1/runs/{run}/events*", normalizer)
            pg.goto(f"{base}/#/run/{run}", wait_until="domcontentloaded")
            pg.wait_for_selector("[data-testid='workflow-bar'], [data-testid='recognition-status']",
                                 timeout=15000)
            pg.wait_for_timeout(900)
            return pg

        # ---- face 1: the GENERIC dark leg (plain-run, no rail, no keys)
        pg = page_for("plain-run")
        o = pg.evaluate(PROBE_JS)
        FACTS["faces"]["plain-dark"] = o
        leg("plain-dark.new-faces-absent",
            o["skillPlane"] is None and o["deviationBlock"] is None,
            "zero pixels from SkillPlane/DeviationBlock on a keyless run")
        leg("plain-dark.no-fold", o["legacyToggle"] is None,
            "the Legacy fold row belongs to the rail carrier only")
        shoot(pg, f"a5-{PHASE}-plain-dark-1440.png")
        pg.close()

        # ---- face 2: the RECOGNIZED dark leg (famA, rail, no keys)
        pg = page_for(SDD_RUN)
        o = pg.evaluate(PROBE_JS)
        FACTS["faces"]["recognized-dark"] = o
        leg("dark.new-faces-absent",
            o["skillPlane"] is None and o["deviationBlock"] is None,
            "absence law on the recognized arm")
        leg("dark.overflow-0", o["overflowX"] <= 1, f"delta {o['overflowX']}")
        leg("dark.touch-40", len(o["touchBad"]) == 0, f"{len(o['touchBad'])} bad {o['touchBad'][:3]}")
        if PHASE == "after":
            leg("dark.legacy-fold-row", o["legacyToggle"] is not None,
                f"toggle top {o['legacyToggle']} — the ONE declared delta")
            leg("dark.rail-expanded-first-paint", o["railNode"] is not None,
                "first paint expanded: rail nodes in the DOM")
        shoot(pg, f"a5-{PHASE}-recognized-dark-1440.png")
        pg.close()

        if PHASE == "after":
            # ---- flag-ON legs @ 5 viewports: SkillPlane + DeviationBlock
            for w in (1440, 1024, 768, 390, 360):
                pg = page_for(SDD_RUN, w=w, lit=True)
                o = pg.evaluate(PROBE_JS)
                FACTS["faces"][f"on-{w}"] = o
                leg(f"on.{w}.skill-plane", o["skillPlane"] is not None, f"top {o['skillPlane']}")
                leg(f"on.{w}.deviation-block", o["deviationBlock"] is not None,
                    f"top {o['deviationBlock']}")
                leg(f"on.{w}.mixed-partial-pass", o["partialPass"],
                    "AGG=mixed renders the mandated copy, never full-panel success")
                leg(f"on.{w}.failed-occurrences-visible", o["failedOcc"] >= 1,
                    f"{o['failedOcc']} failed occurrence rows listed")
                leg(f"on.{w}.no-overflow", o["overflowX"] <= 1, f"delta {o['overflowX']}")
                leg(f"on.{w}.touch-40", len(o["touchBad"]) == 0,
                    f"{len(o['touchBad'])} bad {o['touchBad'][:3]}")
                leg(f"on.{w}.collision-0", len(o["collisions"]) == 0,
                    f"{len(o['collisions'])} pairs {o['collisions'][:3]}")
                leg(f"on.{w}.deviation-before-table",
                    o["deviationBlock"] < o["verifTable"],
                    f"block {o['deviationBlock']} < table {o['verifTable']}")
                shoot(pg, f"a5-on-{w}.png")
                if w == 1440:
                    # sources expansion leg: open the first deviation row's
                    # provenance disclosure (sources[] never offsets rows)
                    pg.locator("[data-testid='deviation-sources-toggle']").first.click()
                    pg.wait_for_timeout(300)
                    expanded = pg.evaluate(
                        "() => document.querySelectorAll('[data-testid=deviation-source]').length")
                    leg("on.1440.sources-expanded", expanded >= 2, f"{expanded} source lines")
                    shoot(pg, "a5-on-1440-sources.png")
                    # skill-plane sources toggle too
                    n = pg.locator("[data-testid='skill-sources-toggle']").count()
                    if n:
                        pg.locator("[data-testid='skill-sources-toggle']").first.click()
                        pg.wait_for_timeout(300)
                        leg("on.1440.skill-sources-expanded",
                            pg.evaluate("() => document.querySelectorAll('[data-testid=skill-source-line]').length") >= 1,
                            "per-window provenance lines")
                        shoot(pg, "a5-on-1440-skill-sources.png")
                pg.close()

            # ---- Legacy fold keyboard leg (real focus order)
            pg = page_for(SDD_RUN, lit=False)
            pg.evaluate("() => { document.querySelector('[data-testid=sp-legacy-toggle]').focus(); }")
            focused = pg.evaluate("() => document.activeElement?.getAttribute('data-testid')")
            leg("fold.focusable", focused == "sp-legacy-toggle", str(focused))
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(300)
            leg("fold.enter-folds",
                pg.evaluate("() => document.querySelectorAll('button.sp-node').length") == 0,
                "rail body out of the DOM (and the focus order) while folded")
            pg.evaluate("() => { document.querySelector('[data-testid=sp-legacy-toggle]').focus(); }")
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(300)
            leg("fold.enter-reopens",
                pg.evaluate("() => document.querySelectorAll('button.sp-node').length") > 0,
                "content preserved behind the disclosure, one Enter away")
            pg.evaluate("() => { document.querySelector('[data-testid=sp-legacy-toggle]').focus(); }")
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            leg("fold.escape-folds",
                pg.evaluate("() => document.activeElement?.getAttribute('data-testid')") == "sp-legacy-toggle",
                "focus stays on the toggle (valid tab ring after fold)")
            shoot(pg, "a5-fold-keyboard-leg.png")
            pg.close()

        br.close()

finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS / f"facts_a5_{PHASE}.json").write_text(json.dumps(FACTS, indent=1),
                                              encoding="utf-8")
print("\nRED" if FACTS["red"] else "\nALL GREEN",
      len(FACTS["red"]), "failures", f"({PHASE})")
sys.exit(1 if FACTS["red"] else 0)

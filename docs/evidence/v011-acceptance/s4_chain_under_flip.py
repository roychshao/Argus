#!/usr/bin/env python3
"""Argus v0.0.11 Stage-4 endgame knife — CHAIN COMPLETION UNDER SCRATCH-LIT
GATE 2 (the flip applied in THIS worktree only; uncommitted; mainline
skill_def.py:112 stays False).

The four prior stages (A1..A6, Z-CAR, Blade-B, L2, re-pin legs) proved
load -> detection -> observation -> deviation -> wire in isolation. This
script closes the chain IN ONE LIVING PIPELINE under the lit flag:

  W legs (wire):  live uvicorn on THIS tree's code + demo seed 42 + the
                  sdd_home families through the real /ingest door + ONE
                  fresh-synthetic SKILL.md (s4-synthetic-SKILL.md, >400
                  chars, written next to this script) driven through the
                  collector mapper into the same door, DOUBLE-LOADED
                  (famC-style per-load law) with both loads ANSWERED by
                  full-text raw twins (Z-CAR B1 live arm).
                  - money shot: a REAL contract_sha256 finally rides the
                    wire face — reconciled against an INDEPENDENT
                    sha256 of the SKILL.md bytes (and the 400-char trunc
                    hypothesis falsified);
                  - per-load law: two loads -> two value-identical rows,
                    zero collapse;
                  - honest absence intact: the famC fixture face still
                    ships rows WITHOUT sha (unanswered loads never gain
                    a fabricated one);
                  - Appendix A schema validation (Draft2020-12, the
                    shipped contracts/argus.openapi.yaml @ bafec670);
                  - L2 law re-check on a live lit face:
                    DeviationSource.contract_sha never null;
                  - dark CONTROL: the SAME store copied and re-read with
                    the flag False (mainline default) => skill_contracts
                    key absent + every other face byte-identical
                    (pure-insertion proof on a NEW run, era-boundary
                    law).

  S legs (shots): playwright face captures — skill_contracts +
                  deviations on the famC-style double-load runs, and the
                  sha CHIP render on the money run (chip title == the
                  full 64-hex).

Deterministic and rerunnable:
  ARGUS_S4_ROOT=<wt> ARGUS_S4_PORT=<free> python3 s4_chain_under_flip.py
Writes PNGs + wire JSONs + facts_s4.json next to this file; exit != 0 RED.
"""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ARGUS_S4_ROOT",
                           str(Path(__file__).resolve().parents[3])))
MAIN = Path("/workspace/artifacts/argus")
sys.path.insert(0, str(ROOT))
DIST = ROOT / "web" / "dist"
assert DIST.is_dir(), "build web/dist first (npm run build in web/)"
SHOTS = Path(__file__).resolve().parent

from argus.demo import seed as demo_seed           # noqa: E402
from argus import skill_def                        # noqa: E402

PORT = int(os.environ.get("ARGUS_S4_PORT", "8971"))
TMP = Path(os.environ.get("ARGUS_S4_TMP", str(MAIN / ".superpowers/tmp/s4run")))
subprocess.run(["rm", "-rf", str(TMP)], check=True)
TMP.mkdir(parents=True)
DB = TMP / "argus.db"
demo_seed(DB, seed_value=42)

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
proc = subprocess.Popen([sys.executable, str(srv)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        env=dict(os.environ, ARGUS_DB=str(DB),
                                ARGUS_DATA=str(TMP),
                                ARGUS_WEB_DIST=str(DIST)))

FACTS = {"legs": [], "red": [], "wire": {}}


def leg(name, cond, detail=""):
    print(f"[{name}] {'PASS' if cond else 'RED'} {detail}")
    FACTS["legs"].append({"leg": name, "ok": bool(cond), "detail": detail})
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


# ---------------------------------------------------------------- fixture
SKILL_FILE = SHOTS / "s4-synthetic-SKILL.md"
SKILL_TEXT = SKILL_FILE.read_text(encoding="utf-8")
EXPECTED_SHA = hashlib.sha256(SKILL_TEXT.encode("utf-8")).hexdigest()
TRUNC_SHA = hashlib.sha256(SKILL_TEXT[:400].encode("utf-8")).hexdigest()
RUN = "s4-chain"

try:
    for _ in range(120):
        try:
            if api("/api/v1/instance")[0] == 200:
                break
        except Exception:
            time.sleep(0.25)
    else:
        sys.exit("server never came up")

    leg("W.flag", skill_def.SKILL_CONTRACTS_WIRE is True,
        "scratch worktree boots with gate 2 LIT (uncommitted flip)")

    # families through the door (famC-style fixture face incl. doubles)
    STREAMS = json.loads((ROOT / "fixtures/synthetic/sdd_home/streams.json")
                         .read_text(encoding="utf-8"))["streams"]
    for fam, evs in STREAMS.items():
        st, _ = api("/ingest", {"events": evs, "origin": "live"})
        leg(f"W.ingest-{fam}", st == 200, f"{len(evs)} events")

    # the fresh-synthetic run through the collector door (Z-CAR live arm)
    from collector.mapper import CollectorMapper
    m = CollectorMapper()
    sid = RUN
    evs = m.map_hook("on_session_start", session_id=sid, model="m-s4")
    evs += m.map_hook("pre_tool_call", session_id=sid, tool_name="skill_view",
                      args={"name": "s4-acceptance-skill"},
                      tool_call_id=f"{sid}-c1")
    evs += m.map_hook("post_tool_call", session_id=sid, tool_name="skill_view",
                      result=SKILL_TEXT, status="ok", duration_ms=4,
                      tool_call_id=f"{sid}-c1")
    evs += m.map_hook("pre_tool_call", session_id=sid,
                      tool_name="terminal",
                      args={"command": "pytest tests/test_s4_window_a.py"},
                      tool_call_id=f"{sid}-c2")
    evs += m.map_hook("post_tool_call", session_id=sid, tool_name="terminal",
                      result="3 passed in 0.10s", status="ok",
                      duration_ms=100, tool_call_id=f"{sid}-c2")
    # famC-style DOUBLE LOAD of the SAME skill, second load also answered
    evs += m.map_hook("pre_tool_call", session_id=sid, tool_name="skill_view",
                      args={"name": "s4-acceptance-skill"},
                      tool_call_id=f"{sid}-c3")
    evs += m.map_hook("post_tool_call", session_id=sid, tool_name="skill_view",
                      result=SKILL_TEXT, status="ok", duration_ms=4,
                      tool_call_id=f"{sid}-c3")
    evs += m.map_hook("on_session_end", session_id=sid, completed=True)
    st, body = api("/ingest", {"events": evs, "origin": "live"})
    leg("W.ingest-money", st == 200, str(body)[:140])

    # ------------------------------------------------ money shot (wire)
    st, d = api(f"/api/v1/runs/{RUN}")
    (SHOTS / "money_run.wire.json").write_text(
        json.dumps(d, ensure_ascii=False, sort_keys=True, indent=1),
        encoding="utf-8")
    sc = d.get("skill_contracts") or []
    shas = [r.get("contract_sha256") for r in sc]
    leg("W.money-rows-2", len(sc) == 2,
        f"double load -> {len(sc)} per-load rows, zero collapse")
    leg("W.money-sha-real", all(s == EXPECTED_SHA for s in shas),
        f"REAL contract_sha256 on the wire face == independent sha256 of "
        f"s4-synthetic-SKILL.md bytes ({EXPECTED_SHA[:16]}…); "
        f"truncation hypothesis {'REJECTED' if TRUNC_SHA != EXPECTED_SHA else 'COLLAPSED'} "
        f"(trunc400 sha {TRUNC_SHA[:12]}… != full-text sha {EXPECTED_SHA[:12]}…)")
    leg("W.money-sha-not-trunc", all(s != TRUNC_SHA for s in shas),
        "Z-CAR full-text carrier confirmed live: sha is NOT the 400-cap face")
    leg("W.money-status-honest",
        all(r["steps_status"] == "not_observed" for r in sc),
        "steps_status ships the honest display state (no step extractor "
        "exists for an unregistered contract — never fabricated)")
    leg("W.money-vias",
        all(r["declared_via"] == "absent" and r["detected_via"] == "event"
            for r in sc),
        "DETECTED-only face: declared_via=absent is the truth (no [skill] "
        "section declares this dataset)")

    dv = d.get("deviations")
    leg("W.money-dev-present", isinstance(dv, list) and len(dv) >= 1,
        f"deviations face lit ({len(dv or [])} row(s) — carrier probe "
        f"answered on both windows)")
    if isinstance(dv, list):
        srcs = [s for r in dv for s in r.get("sources", [])]
        leg("W.l2-no-null-sha",
            all(isinstance(s.get("contract_sha"), str)
                and len(s["contract_sha"]) == 64 for s in srcs),
            "L2 law holds on a LIVE lit face: every DeviationSource "
            "carries a non-null 64-hex contract_sha")
        leg("W.dev-sha-reconcile",
            all(s["contract_sha"] == EXPECTED_SHA for s in srcs),
            "deviation sources carry the SAME independently-computed sha")
        kinds = sorted({r["kind"] for r in dv})
        leg("W.dev-kinds", all(k in ("Completed", "Missing", "Skipped",
                                     "Unverified") for k in kinds),
            f"kinds {kinds}")
        coalesce = {(r["skill_id"], r["assertion_row_key"], r["kind"])
                    for r in dv}
        leg("W.dev-coalesce", len(coalesce) == len(dv),
            "coalescing law: row identity unique per (skill,row,kind)")

    # ------------------------------------------- honest absence under flip
    st, dfc = api("/api/v1/runs/v0081-famC")
    (SHOTS / "famc_lit.wire.json").write_text(
        json.dumps(dfc, ensure_ascii=False, sort_keys=True, indent=1),
        encoding="utf-8")
    scfc = dfc.get("skill_contracts") or []
    leg("W.famC-4-rows", len(scfc) == 4,
        f"famC double-load face: {len(scfc)} rows (4 loads, per-load law)")
    leg("W.famC-honest-absence",
        all("contract_sha256" not in r for r in scfc),
        "unanswered loads under flip STILL ship no sha — iron law 2 alive")
    leg("W.famC-dev-absent", "deviations" not in dfc,
        "no carrier => no contract domain => deviations key ABSENT "
        "(never null, never [])")

    # ------------------------------------------------ Appendix A validity
    import yaml, jsonschema
    SPEC = yaml.safe_load(
        (ROOT / "contracts/argus.openapi.yaml").read_text(encoding="utf-8"))

    def validator(name):  # repo pattern: tests/test_event_schema.py:25
        return jsonschema.Draft202012Validator(
            {"$ref": f"#/components/schemas/{name}",
             "components": SPEC["components"]})

    for name, rows in (("SkillContractEntry", sc + scfc),
                       ("DeviationEntry", dv if isinstance(dv, list) else [])):
        v = validator(name)
        errs = [e for r in rows for e in v.iter_errors(r)]
        leg(f"W.schema-{name}", not errs,
            f"{len(rows)} rows vs shipped Appendix A @ bafec670: "
            f"{len(errs)} violation(s)" + (f" :: {errs[0].message}" if errs else ""))

    # ------------------------------------------------ dark control (same store)
    import sqlite3
    # The live server holds the WAL; checkpoint INTO the main db file FIRST,
    # else the copy reads a truncated store (probe pitfall, not a product
    # seam — the read path itself is exercised on the live server above).
    _con = sqlite3.connect(str(DB))
    _con.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    _con.close()
    shutil.copyfile(DB, TMP / "argus_dark.db")
    dark_script = TMP / "dump_dark.py"
    dark_script.write_text(
        "import sys, json\n"
        f"sys.path.insert(0, r'{MAIN}')\n"
        "from argus import skill_def\n"
        "assert skill_def.SKILL_CONTRACTS_WIRE is False, 'mainline must stay dark'\n"
        "from argus.backend.storage import Store\n"
        "from argus.backend.query import run_detail\n"
        "import pathlib\n"
        "s = Store(pathlib.Path(sys.argv[1]))\n"
        "json.dump(run_detail(s, sys.argv[2]), open(sys.argv[3], 'w'),\n"
        "            ensure_ascii=False, sort_keys=True, indent=1)\n",
        encoding="utf-8")
    for rid, out in ((RUN, TMP / "money_run.dark.json"),
                     ("v0081-famC", TMP / "famc.dark.json")):
        r = subprocess.run([sys.executable, str(dark_script),
                            str(TMP / "argus_dark.db"), rid, str(out)],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-400:]
    dDark = json.loads((TMP / "money_run.dark.json").read_text("utf-8"))
    leg("W.dark-key-absent", "skill_contracts" not in dDark,
        "mainline default (False): NEW run ships NO skill_contracts key")
    lit_wo = {k: v for k, v in d.items() if k != "skill_contracts"}
    dark_wo = {k: v for k, v in dDark.items() if k != "skill_contracts"}
    leg("W.dark-pure-insertion",
        json.dumps(lit_wo, sort_keys=True) == json.dumps(dark_wo, sort_keys=True),
        "flag off/on differ ONLY by the skill_contracts key on a fresh run "
        "(every other face byte-identical — the derive-always/serialize-on-"
        "flag law alive on new data, not just golden dumps)")
    fcDark = json.loads((TMP / "famc.dark.json").read_text("utf-8"))
    leg("W.famC-dark-equals-lit-minus-key",
        json.dumps({k: v for k, v in fcDark.items() if k != "skill_contracts"},
                   sort_keys=True)
        == json.dumps({k: v for k, v in dfc.items() if k != "skill_contracts"},
                      sort_keys=True),
        "famC face: pure insertion also on the fixture corpus")

    # ------------------------------------------------------- S legs (UI)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()

        def page(w=1440, h=900):
            return br.new_page(viewport={"width": w, "height": h},
                               reduced_motion="reduce")

        pg = page()
        # the money run: skill plane with REAL sha chips + deviation block
        pg.goto(f"{base}/#/run/{RUN}", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='skill-load-row']", timeout=15000)
        rows = pg.locator("[data-testid='skill-load-row']").count()
        leg("S.money-rows", rows == 2, f"{rows} skill-load rows render")
        chips = pg.locator("[data-testid='skill-load-row'] .chip[title]")
        titles = [chips.nth(i).get_attribute("title")
                  for i in range(chips.count())]
        leg("S.money-sha-chip", any(t == EXPECTED_SHA for t in titles),
            f"chip title carries the FULL 64-hex independently-computed sha "
            f"({[t[:16] for t in titles]})")
        if pg.locator("[data-testid='deviation-block']").count():
            leg("S.money-dev-face", True, "deviation block renders")
            pg.locator("[data-testid='deviation-block']") \
              .screenshot(path=str(SHOTS / "s4-02-deviation-face-money-1440.png"))
        else:
            leg("S.money-dev-face", False, "deviation block MISSING on lit run")
        pg.locator("[data-testid='skill-plane']") \
          .screenshot(path=str(SHOTS / "s4-01-skillplane-money-1440.png"))
        pg.screenshot(path=str(SHOTS / "s4-03-rundetail-money-full-1440.png"),
                      full_page=True)
        pg.close()

        # famC under flip: per-load double rows, honest absence rendered
        pg = page()
        pg.goto(f"{base}/#/run/v0081-famC", wait_until="domcontentloaded")
        pg.wait_for_selector("[data-testid='skill-load-row']", timeout=15000)
        rows = pg.locator("[data-testid='skill-load-row']").count()
        leg("S.famC-rows", rows == 4, f"{rows} per-load rows (double load)")
        ch_titles = [pg.locator("[data-testid='skill-load-row'] .chip[title]")
                     .nth(i).get_attribute("title")
                     for i in range(pg.locator(
                         "[data-testid='skill-load-row'] .chip[title]").count())]
        leg("S.famC-no-sha-chips",
            all("contract sha" not in (t or "") for t in ch_titles),
            "unanswered loads render NO sha chip — absence shown as absence")
        # Absence law INVERTED for the no-carrier run (DeviationBlock.tsx
        # :217 — key absent + no plane keys => the block renders NOTHING,
        # zero pixels; the stated-empty sentence belongs to key-present-
        # EMPTY, which never occurs for famC — honest absence, not a gap).
        dev_pixels = pg.locator("[data-testid='deviation-block']").count()
        leg("S.famC-dev-zero-pixels", dev_pixels == 0,
            "no-carrier run: the deviation block claims ZERO pixels — "
            "absence rendered AS absence (pinned law, not a missing face)")
        leg("S.famC-skillplane-present",
            pg.locator("[data-testid='skill-plane']").count() == 1,
            "the skill_contracts face itself renders (lit under flip)")
        pg.locator("[data-testid='skill-plane']") \
          .screenshot(path=str(SHOTS / "s4-04-skillplane-famC-doubleload-1440.png"))
        pg.screenshot(path=str(SHOTS / "s4-05-rundetail-famC-full-1440.png"),
                      full_page=True)
        br.close()
finally:
    proc.terminate()
    proc.wait(timeout=10)

(SHOTS / "facts_s4.json").write_text(json.dumps(FACTS, indent=1),
                                     encoding="utf-8")
print(f"\nRESULT: {'RED (%d)' % len(FACTS['red']) if FACTS['red'] else 'ALL GREEN'} "
      f"— {len(FACTS['legs'])} legs")
for r in FACTS["red"]:
    print("  RED:", r)
sys.exit(1 if FACTS["red"] else 0)

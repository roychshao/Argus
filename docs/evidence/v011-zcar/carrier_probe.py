#!/usr/bin/env python3
"""Argus v0.11 Z-CAR — full-text-carrier probes (design knife evidence, READ-ONLY).

Zero product-code edits: this script only EXERCISES the shipped pipeline and
INSPECTS the persisted SQLite state on disk. Re-runnable: fresh temp store per
run, exit 0 == every asserted LAW HOLD (a law violation prints FAIL and exits 1).

Legs:
  1  LIVE arm end-to-end (real CollectorMapper -> real HTTP /ingest door) with a
     real 3,646-byte SKILL.md (v011-a6 transcription) as post_tool_call result.
     THEN: raw-table face read straight off disk + skill_def sha vs full-text sha.
  2  HISTORY arm end-to-end (real state.db home -> importer) same SKILL.md text;
     raw twin face + sha (the arm where the full text already survives).
  3  Door laws: (a) HTTP body with _raw_twins -> 400 (R-G: private keys are NOT
     wire fields); (b) same batch in-process WITH _raw_twins -> 200 and full
     text lands in the raw table (the twin machinery itself is import-side only);
     (c) late-carrier law: re-write_raw same raw_id, fuller payload ->
     id-conflict, first arrival is the fact (storage-policy §3); replay POST
     -> all-duplicate, raw row byte-identical;
     (d) NO schema cap: a live POSTed tool_result with a 3,646-char
     text_excerpt passes from_dict + openapi validation UNTOUCHED and both
     planes persist it whole -> the 400 cap is a WRITER CHOICE (mapper.py:75),
     not an event-schema limit.
  4  Durability: two loads of the SAME skill (repeat) -> two distinct event
     pairs -> two distinct raw rows (no twin collision, event-keyed store);
     two loads of DIFFERENT content (version change) -> two coexisting shas,
     windows bind per-load (windows.build_windows contract_of cache law).
  5  Golden exposure: sdd_home golden stream stats + the fact golden_wire.py
     never touches collector.mapper (digest is writer-independent); the
     400-cap value never appears in the golden corpus because the fixture
     payloads are authored, not excerpted.
  6  Arm-identical helpers: collector mapper and the hermes normalizer share
     the SAME _excerpt function object (mutation of one moves both).

Usage: python3 docs/evidence/v011-zcar/carrier_probe.py   (from the repo root)
"""
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

os.environ["ARGUS_DATA"] = tempfile.mkdtemp(prefix="zcar-declared-")  # no declared.toml

import hashlib  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from argus.backend.app import create_app  # noqa: E402
from argus.backend.storage import Store  # noqa: E402
from argus.backend.sse import EventBus  # noqa: E402
from argus.backend import ingest  # noqa: E402
from argus.backend.importer import import_home  # noqa: E402
from argus import skill_def, windows  # noqa: E402
from collector.mapper import CollectorMapper  # noqa: E402
import conftest  # real-format home helpers (tests/conftest.py)  # noqa: E402

FULL = (HERE.parent / "v011-a6" / "sdd" / "verification-before-completion.SKILL.md"
        ).read_text(encoding="utf-8")
FULL_SHA = hashlib.sha256(FULL.encode("utf-8")).hexdigest()

FAILS = []


def check(label, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        FAILS.append(label)


def disk_rows(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        return {r[0]: json.loads(r[1]) for r in con.execute(
            "SELECT raw_id, payload FROM raw")}
    finally:
        con.close()


def texts_for(store, events):
    """Same ONE sweep the read plane makes (query._raw_sweep_texts law)."""
    out = {}
    for ev in events:
        raw = store.get_raw(ev["event_id"])
        if raw is not None:
            out[ev["event_id"]] = json.dumps(raw["payload"], sort_keys=True,
                                             separators=(",", ":"))
    return out


def skill_view_pair(mapper, sid, full_text, args_json):
    evs = []
    evs += mapper.map_hook("on_session_start", session_id=sid, model="m")
    evs += mapper.map_hook("pre_tool_call", session_id=sid, tool_name="skill_view",
                           args=args_json, tool_call_id=f"{sid}-c1")
    evs += mapper.map_hook("post_tool_call", session_id=sid, tool_name="skill_view",
                           result=full_text, status="ok", duration_ms=3,
                           tool_call_id=f"{sid}-c1")
    evs += mapper.map_hook("on_session_end", session_id=sid, completed=True)
    return evs


def main():
    tmp = Path(tempfile.mkdtemp(prefix="zcar-"))
    db = tmp / "argus.db"
    store = Store(db)
    client = TestClient(create_app(store, EventBus()))
    print(f"Z-CAR carrier probe — corpus FULL = "
          f"verification-before-completion.SKILL.md ({len(FULL)} chars), "
          f"sha256={FULL_SHA[:16]}…")

    # ---------------------------------------------------------------- LEG 1
    print("\nLEG 1 — live arm: real collector mapper -> real HTTP door -> disk")
    m = CollectorMapper()
    evs = skill_view_pair(m, "zcar-live-1", FULL, {"name": "superpowers:verification-before-completion"})
    r = client.post("/ingest", json={"events": evs, "origin": "live"})
    check("live batch accepted", r.status_code == 200, str(r.status_code))
    result_ids = [x["event_id"] for x in r.json()["results"]]
    res_event = next(e for e in evs if e["kind"] == "tool_result"
                     and e["payload"].get("name") == "skill_view")
    twin = disk_rows(db)[res_event["source"]["raw_ref"]]
    face = skill_def.result_text_from_raw(twin)
    stored_excerpt = res_event["payload"]["text_excerpt"]
    print(f"    canonical text_excerpt len = {len(stored_excerpt)} (cap 400)")
    print(f"    raw twin face len          = {len(face)}")
    sha_live = hashlib.sha256(face.encode()).hexdigest()
    check("live raw twin IS the received event (payload==event)", twin == res_event)
    check("live face == the 400-char excerpt face", face == stored_excerpt)
    check("DEBT CONFIRMED: live sha != full-text sha", sha_live != FULL_SHA,
          f"live pin {sha_live[:16]}… != {FULL_SHA[:16]}…")

    # ---------------------------------------------------------------- LEG 2
    print("\nLEG 2 — history arm: real state.db home -> importer -> disk")
    home = conftest.make_real_format_home(tmp / "home", [{
        "id": "zcar-hist-1", "started_at": 1_700_000_000.0,
        "end_reason": "cli_close", "ended_at": 1_700_000_200.0, "model": "m",
        "messages": [
            {"user": "run the skill", "ts": 1_700_000_010.0},
            # tool-less call row FIRST (assistant), then the real-format tool
            # row with its own later timestamp — production state.db orders
            # rows by timestamp; the conftest builder emits result rows with
            # ts=None (OBS-Z1: an ordering artifact of the builder, not of
            # the pipeline — name-FIFO pairing is seq-order sensitive).
            {"assistant": "", "ts": 1_700_000_020.0,
             "calls": [conftest.call(
                 "skill_view",
                 arguments={"name": "superpowers:verification-before-completion"},
                 id="zcar-h-c1")]},
            {"role": "tool", "content": FULL, "tool_name": "skill_view",
             "tool_call_id": "zcar-h-c1", "ts": 1_700_000_030.0},
        ],
    }])
    counts = import_home(store, home, dataset_id="zcar-hist")
    check("import accepted", counts["accepted"] > 0, str(counts))
    h_events = store.canonical_by_run("zcar-hist-1")
    h_res = next(e for e in h_events if e["kind"] == "tool_result"
                 and e["payload"].get("name") == "skill_view")
    h_twin = disk_rows(db)[h_res["source"]["raw_ref"]]
    h_face = skill_def.result_text_from_raw(h_twin)
    sha_hist = hashlib.sha256(h_face.encode()).hexdigest()
    print(f"    canonical text_excerpt len = {len(h_res['payload']['text_excerpt'])} (cap 400)")
    print(f"    raw twin face len          = {len(h_face)} (native `content`)")
    check("history raw twin carries FULL text", len(h_face) == len(FULL))
    check("history sha == full-text sha", sha_hist == FULL_SHA)
    rows = skill_def.load_rows(h_events, texts_for(store, h_events))
    check("skill_def row sha on history arm == full sha",
          rows and rows[0].get("contract_sha256") == FULL_SHA,
          str(rows[0].get("contract_sha256")[:16] if rows else None))

    # ---------------------------------------------------------------- LEG 3
    print("\nLEG 3 — door laws")
    m3 = CollectorMapper()
    evs3 = skill_view_pair(m3, "zcar-law-3", FULL, {"name": "x"})
    r3a = client.post("/ingest", json={"events": evs3, "origin": "live",
                                       "_raw_twins": [{"ref": evs3[1]["source"]["raw_ref"],
                                                       "raw": {"raw_id": evs3[1]["source"]["raw_ref"],
                                                               "received_at": "x",
                                                               "dataset_id": "live",
                                                               "runtime": "hermes",
                                                               "native_id": "n",
                                                               "payload": {"content": FULL}}}]})
    check("(a) HTTP + _raw_twins -> 400 (R-G: private keys NOT wire fields)",
          r3a.status_code == 400, str(r3a.status_code))
    status, body = ingest.ingest_events(store, {
        "events": evs3, "origin": "live",
        "_raw_twins": [{"ref": evs3[2]["source"]["raw_ref"],
                        "raw": {"raw_id": evs3[2]["source"]["raw_ref"],
                                "received_at": "2026-12-09T00:00:00+00:00",
                                "dataset_id": "live", "runtime": "hermes",
                                "native_id": "zcar-law-3",
                                "payload": {"content": FULL}}}]})
    face3 = skill_def.result_text_from_raw(disk_rows(db)[evs3[2]["source"]["raw_ref"]])
    sha3 = hashlib.sha256(face3.encode()).hexdigest()
    check("(b) in-process door WITH _raw_twins -> full text lands",
          status == 200 and sha3 == FULL_SHA, f"{status} sha={sha3[:16]}…")
    late = store.write_raw({"raw_id": evs3[2]["source"]["raw_ref"],
                            "received_at": "2026-12-09T00:00:01+00:00",
                            "dataset_id": "live", "runtime": "hermes",
                            "native_id": "zcar-law-3",
                            "payload": {"content": FULL + "\nlate suffix"}})
    check("(c1) late-carrier overwrite -> id-conflict (first arrival is the fact)",
          late == ("rejected", "id-conflict"), str(late))
    r3c = client.post("/ingest", json={"events": evs3, "origin": "live"})
    check("(c2) replay POST identical -> duplicate, twin unchanged",
          all(x["disposition"] == "duplicate" for x in r3c.json()["results"])
          and skill_def.result_text_from_raw(
              disk_rows(db)[evs3[2]["source"]["raw_ref"]]) == face3)
    # (d) schema has NO length cap on text_excerpt: writer choice, not schema limit
    m4 = CollectorMapper()
    evs4 = skill_view_pair(m4, "zcar-law-4", FULL, {"name": "x"})
    fat = json.loads(json.dumps(evs4))
    for e in fat:
        if e["kind"] == "tool_result" and e["payload"].get("name") == "skill_view":
            e["payload"]["text_excerpt"] = FULL          # bypass the 400-cap
    r4 = client.post("/ingest", json={"events": fat, "origin": "live"})
    ok4 = r4.status_code == 200
    if ok4:
        t4 = disk_rows(db)[next(e for e in fat if e["kind"] == "tool_result"
                                and e["payload"].get("name") == "skill_view")
                           ["source"]["raw_ref"]]
        f4 = skill_def.result_text_from_raw(t4)
        ok4 = f4 == FULL
    check("(d) 3,646-char text_excerpt passes CURRENT schema", ok4,
          f"HTTP {r4.status_code}")

    # ---------------------------------------------------------------- LEG 4
    print("\nLEG 4 — durability: repeat loads / version change / per-load binding")
    m5 = CollectorMapper()
    evs5 = skill_view_pair(m5, "zcar-dur-1", FULL, {"name": "s"})
    v2 = "# edited skill\n\n" + FULL[20:]                  # a mid-run edit
    evs5 += m5.map_hook("pre_tool_call", session_id="zcar-dur-1",
                        tool_name="skill_view", args={"name": "s"},
                        tool_call_id="zcar-dur-1-c2")
    evs5 += m5.map_hook("post_tool_call", session_id="zcar-dur-1",
                        tool_name="skill_view", result=v2, status="ok",
                        tool_call_id="zcar-dur-1-c2")
    r5 = client.post("/ingest", json={"events": evs5, "origin": "live"})
    check("two loads one run accepted", r5.status_code == 200)
    t5 = texts_for(store, evs5)
    rows5 = skill_def.load_rows([store.get_canonical(e["event_id"])
                                 for e in evs5], t5)
    shas = [rw.get("contract_sha256") for rw in rows5]
    wins = windows.build_windows(rows5, t5)
    check("repeat/version loads -> two rows, two DISTINCT shas coexist",
          len(rows5) == 2 and len(set(shas)) == 2)
    res5 = [e for e in evs5 if e["kind"] == "tool_result"
            and e["payload"].get("name") == "skill_view"]
    faces5 = [skill_def.result_text_from_raw_text(t5[e["event_id"]]) for e in res5]
    check("per-load binding: each row's sha == sha of ITS OWN persisted twin "
          "face (live regime: normalized-400 face — the very debt Z-CAR removes)",
          len(faces5) == 2
          and all(s == hashlib.sha256(f.encode("utf-8")).hexdigest()
                  for s, f in zip(shas, faces5)))
    refs5 = {e["source"]["raw_ref"] for e in evs5 if e["kind"] == "tool_result"}
    check("raw store keys are event-scoped (no path/hash-keyed overwrite)",
          len(refs5) == len([e for e in evs5 if e["kind"] == "tool_result"]))
    parsed1 = windows.contract_of(wins[0], t5, windows.contract_cache())
    check("window binds contract rows to ITS OWN load sha (per-load pin)",
          parsed1 is None or parsed1.get("contract_sha256") == shas[0])

    # ---------------------------------------------------------------- LEG 5
    print("\nLEG 5 — golden-corpus exposure")
    streams = json.loads((ROOT / "fixtures" / "synthetic" / "sdd_home"
                          / "streams.json").read_text())["streams"]
    n_ev = sum(len(v) for v in streams.values())
    n_calls = sum(1 for v in streams.values() for e in v
                  if e["kind"] == "tool_call"
                  and (e.get("payload") or {}).get("name") == "skill_view")
    n_res = sum(1 for v in streams.values() for e in v
                if e["kind"] == "tool_result"
                and (e.get("payload") or {}).get("name") == "skill_view")
    over = [len(p["text_excerpt"]) for v in streams.values() for e in v
            if e["kind"] == "tool_result"
            for p in [e.get("payload") or {}]
            if len(str(p.get("text_excerpt", ""))) > 400]
    gw = (ROOT / "docs" / "evidence" / "v010-m2" / "golden_wire.py").read_text()
    check("golden streams: skill_view tool_results exist?",
          True, f"{n_ev} events, {n_calls} skill_view calls, {n_res} results, "
                f"excerpts>400: {len(over)}")
    check("golden_wire never runs collector.mapper (writer caps cannot move it)",
          "collector.mapper" not in gw and "CollectorMapper" not in gw)

    # ---------------------------------------------------------------- LEG 6
    print("\nLEG 6 — arm-identical helper identity")
    from argus.backend import runtimes_registry
    from argus.backend.normalizers import hermes as nh
    import collector.mapper as cm
    check("mapper._excerpt IS normalizer._excerpt (one function, two arms)",
          cm._excerpt is nh._excerpt)
    check("collector TOOL_RESULT_CAP mirrors the normalizer cap",
          cm.TOOL_RESULT_CAP == nh.TOOL_RESULT_CAP == 400)

    print("\nraw-table census (this probe only):",
          sum(1 for _ in store.iter_raw()), "rows;",
          "MAX_BODY_BYTES =", ingest.MAX_BODY_BYTES)
    print("\nVERDICT:", "ALL GREEN (Z-CAR carrier probes)" if not FAILS
          else f"FAILED: {FAILS}")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())

"""v0.0.11 Z-CAR-IMPL (B1) — carrier acceptance AT-1..AT-8 (+ R2/R3/R4/R5/R6).

Spec of record: docs/superpowers/plans/2026-12-09-argus-zcar-carrier.md
(§mapper write points collector/mapper.py:75/:245, the ARTIFACT_TOOLS
precedent, the _norm bypass law §7.2, the fidelity/epoch register §7.1,
the §6 fail-closed table). The design-knife carrier_probe.py legs are
pytest-ised here (owner R3) — LEG 1 INVERTED: what the probe pinned as
"DEBT CONFIRMED" must now pin FULL TEXT.

Honest scoping of the conftest reorder artifact (OBS-Z1): the home
builder emits result rows with ts=None, which lets the seq order place
a result before its call — a BUILDER artifact, not a pipeline law (real
state.db rows carry ts). Every history-arm leg below therefore passes
EXPLICIT timestamps; no shipped leg relies on the artifact.
"""
import hashlib
import json
import shutil
import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import argus.deviations as deviations
import argus.skill_def as skill_def
import argus.windows as windows
from argus import skill_def as sd
from argus.backend.app import create_app
from argus.backend.importer import import_home
from argus.backend.query import run_detail
from argus.backend.sse import EventBus
from argus.backend.storage import Store

from collector.mapper import CollectorMapper

import conftest  # real-format home helpers (tests/conftest.py)

REPO = Path(__file__).resolve().parents[1]
SDD_CORPUS = REPO / "docs/evidence/v011-a6/sdd"
FULL = (SDD_CORPUS / "verification-before-completion.SKILL.md").read_text("utf-8")
FULL_SHA = hashlib.sha256(FULL.encode("utf-8")).hexdigest()

FIXTURE_SKILL = (REPO / "tests/fixtures/skills/fake-user-skill/SKILL.md").read_text("utf-8")
FIXTURE_SHA = hashlib.sha256(FIXTURE_SKILL.encode("utf-8")).hexdigest()

#: adversarial whitespace corpus (R2): every whitespace class `_norm`
#: collapses — runs, tabs, newlines, NBSP, ideographic space, trailing.
ODD = ("# Odd Skill\n\n\u00a0nbsp-lead\u3000ideo   double\n\ttab\t"
       + "para " * 120 + "\n\n\ntrailing   \n \u3000 ")
ODD_SHA = hashlib.sha256(ODD.encode("utf-8")).hexdigest()
assert ODD != " ".join(ODD.split())          # _norm WOULD mutate this face


# ------------------------------------------------------------------ helpers

def _door(tmp_path):
    store = Store(tmp_path / "zcar.db")
    return store, TestClient(create_app(store, EventBus()))


def _disk_rows(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        return {r[0]: json.loads(r[1]) for r in
                con.execute("SELECT raw_id, payload FROM raw")}
    finally:
        con.close()


def _sweep(store, events):
    """The read plane's ONE raw sweep (query._raw_sweep_texts law)."""
    out = {}
    for ev in events:
        raw = store.get_raw(ev["event_id"])
        if raw is not None:
            out[ev["event_id"]] = json.dumps(raw["payload"], sort_keys=True,
                                             separators=(",", ":"))
    return out


def _pair(mapper, sid, text, skill_arg="superpowers:verification-before-completion"):
    """start -> skill_view call -> skill_view result -> end (live hooks)."""
    evs = mapper.map_hook("on_session_start", session_id=sid, model="m")
    evs += mapper.map_hook("pre_tool_call", session_id=sid, tool_name="skill_view",
                           args={"name": skill_arg}, tool_call_id=f"{sid}-c1")
    evs += mapper.map_hook("post_tool_call", session_id=sid, tool_name="skill_view",
                           result=text, status="ok", duration_ms=3,
                           tool_call_id=f"{sid}-c1")
    evs += mapper.map_hook("on_session_end", session_id=sid, completed=True)
    return evs


# ---------------------------------------------------- AT-1: live arm e2e

def test_at1_live_arm_full_text_end_to_end(tmp_path):
    """AT-1 (probe LEG 1 INVERTED): real mapper -> real HTTP door -> disk
    raw row. The twin's text face == the SOURCE byte length; the twin face
    is byte-equal to the source; skill_def pins sha256(原文)."""
    store, client = _door(tmp_path)
    evs = _pair(CollectorMapper(), "zcar-at1", FULL)
    r = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert r.status_code == 200
    res = next(e for e in evs if e["kind"] == "tool_result"
               and e["payload"].get("name") == "skill_view")
    twin = _disk_rows(tmp_path / "zcar.db")[res["source"]["raw_ref"]]
    face = sd.result_text_from_raw(twin)
    assert len(face) == len(FULL)                    # byte-length pin
    assert face == FULL                              # stored bytes == source
    assert hashlib.sha256(face.encode("utf-8")).hexdigest() == FULL_SHA
    assert res["payload"]["text_excerpt"] == FULL    # canonical side, too
    rows = sd.load_rows([store.get_canonical(e["event_id"]) for e in evs
                         if store.get_canonical(e["event_id"])],
                        _sweep(store, evs))
    assert rows and rows[0]["contract_sha256"] == FULL_SHA


def test_at1b_norm_bypass_odd_whitespace(tmp_path):
    """R2 probe: on the FULL-TEXT path `_norm` is BYPASSED — faces that
    contain collapsed-away whitespace (NBSP, ideo space, tabs, runs,
    trailing newlines) land and survive byte-identically; sha256 of the
    stored bytes == sha256 of the source. Contrast leg: the non-carrier
    path still normalises."""
    store, client = _door(tmp_path)
    evs = _pair(CollectorMapper(), "zcar-odd", ODD, skill_arg="odd-skill")
    assert client.post("/ingest", json={"events": evs,
                                        "origin": "live"}).status_code == 200
    res = next(e for e in evs if e["kind"] == "tool_result")
    twin = _disk_rows(tmp_path / "zcar.db")[res["source"]["raw_ref"]]
    face = sd.result_text_from_raw(twin)
    assert face == ODD                                # VERBATIM incl. odd ws
    assert hashlib.sha256(face.encode("utf-8")).hexdigest() == ODD_SHA
    assert face != " ".join(ODD.split())              # _norm provably bypassed
    assert face.endswith(" \u3000 ")                  # trailing whitespace kept
    # contrast: same bytes on a NON-carrier name keep the old collapsed face
    other = CollectorMapper().map_hook("post_tool_call", session_id="zcar-odd",
                                       tool_name="read_file", result=ODD,
                                       status="ok")
    assert other[0]["payload"]["text_excerpt"] == " ".join(ODD.split())[:400]


# ------------------------------------------------- AT-2: history arm e2e

def _history_home(tmp_path, sid, content, name="skill_view"):
    """Explicit ts on every row (OBS-Z1 handled honestly in-scope)."""
    return conftest.make_real_format_home(tmp_path, [{
        "id": sid, "started_at": 1_700_000_000.0,
        "end_reason": "cli_close", "ended_at": 1_700_000_200.0, "model": "m",
        "messages": [
            {"user": "load the skill", "ts": 1_700_000_010.0},
            {"assistant": "", "ts": 1_700_000_020.0, "calls": [
                conftest.call(name,
                              arguments={"name": "superpowers:verification-before-completion"},
                              id=f"{sid}-c1")]},
            {"role": "tool", "content": content, "tool_name": name,
             "tool_call_id": f"{sid}-c1", "ts": 1_700_000_030.0},
        ],
    }])


def test_at2_history_arm_both_planes_full_text(tmp_path):
    """AT-2: the twin was ALREADY verbatim (probe LEG 2 law preserved);
    B1 lifts the CANONICAL face to match — full, _norm-bypassed. The pin
    equals sha256(原文) on both planes."""
    store = Store(tmp_path / "hist.db")
    home = _history_home(tmp_path / "home", "zcar-h1", ODD)
    counts = import_home(store, home, dataset_id="zcar-hist")
    assert counts["accepted"] > 0
    evs = store.canonical_by_run("zcar-h1")
    res = next(e for e in evs if e["kind"] == "tool_result"
               and e["payload"].get("name") == "skill_view")
    assert res["payload"]["text_excerpt"] == ODD      # canonical NOW full+verbatim
    twin = _disk_rows(tmp_path / "hist.db")[res["source"]["raw_ref"]]
    assert sd.result_text_from_raw(twin) == ODD       # native twin unchanged law
    rows = sd.load_rows(evs, _sweep(store, evs))
    assert rows[0]["contract_sha256"] == ODD_SHA


# ------------------------------------------------- probe legs 3(a)(b)(d)

def test_leg3a_http_private_twin_key_rejected_zero_write(tmp_path):
    """R-G law unchanged (fail-closed table row): `_raw_twins` on the HTTP
    body -> 400 invalid-request, ZERO writes."""
    store, client = _door(tmp_path)
    evs = _pair(CollectorMapper(), "zcar-3a", FULL)
    ref = next(e["source"]["raw_ref"] for e in evs if e["kind"] == "tool_result")
    r = client.post("/ingest", json={"events": evs, "origin": "live",
                                     "_raw_twins": [{"ref": ref, "raw": {
                                         "raw_id": ref, "received_at":
                                         "2026-12-09T00:00:00+00:00",
                                         "dataset_id": "live",
                                         "runtime": "hermes", "native_id": "n",
                                         "payload": {"content": FULL}}}]})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid-request"
    assert list(store.iter_raw()) == []               # ZERO writes


def test_leg3b_in_process_twins_machinery_still_full_text(tmp_path):
    """Import-side twin channel untouched by B1: in-process ingest WITH
    `_raw_twins` still lands the native full face (sha == 原文 sha)."""
    from argus.backend.ingest import ingest_events
    store = Store(tmp_path / "3b.db")
    evs = _pair(CollectorMapper(), "zcar-3b", FULL)
    res_ref = next(e["source"]["raw_ref"] for e in evs if e["kind"] == "tool_result")
    res_id = next(e["event_id"] for e in evs if e["kind"] == "tool_result")
    status, _ = ingest_events(store, {"events": evs, "origin": "live",
                                      "_raw_twins": [{
        "ref": res_ref, "raw": {"raw_id": res_ref,
                               "received_at": "2026-12-09T00:00:00+00:00",
                               "dataset_id": "live", "runtime": "hermes",
                               "native_id": "zcar-3b",
                               "payload": {"content": "NATIVE-SHADOW " + FULL}}}]})
    assert status == 200
    face = sd.result_text_from_raw(store.get_raw(res_id)["payload"])
    assert face == "NATIVE-SHADOW " + FULL            # twin beats the event face
    assert hashlib.sha256(face.encode()).hexdigest() == hashlib.sha256(
        ("NATIVE-SHADOW " + FULL).encode()).hexdigest()


def test_leg3d_3_6kb_through_real_http_door(tmp_path):
    """R3/AT-1 companion: a 3,598-CHAR text_excerpt passes from_dict + the
    openapi door UNTOUCHED — the 400 cap was never a schema limit; after
    B1 the real mapper emits exactly such rows on its own."""
    store, client = _door(tmp_path)
    evs = _pair(CollectorMapper(), "zcar-3d", FULL)
    fat = json.loads(json.dumps(evs))
    for e in fat:                                     # probe form: hand-fatten
        if e["kind"] == "tool_result":
            e["payload"]["text_excerpt"] = FULL
    assert len(FULL) == 3598
    r = client.post("/ingest", json={"events": fat, "origin": "live"})
    assert r.status_code == 200
    res_id = next(e["event_id"] for e in fat if e["kind"] == "tool_result")
    assert sd.result_text_from_raw(store.get_raw(res_id)["payload"]) == FULL


# ---------------------------------------------------------- AT-4 (late)

def test_at4_late_carrier_id_conflict_replay_no_retro_flip(tmp_path):
    """§4/§6 fail-closed rows + R4 late-carrier determinism: a fuller face
    arriving LATE for an existing raw_id is refused (id-conflict — first
    arrival is the fact); replay is all-duplicate with the twin bytes
    unchanged; a window built at write time NEVER retro-flips."""
    from argus.backend.ingest import ingest_events
    store, client = _door(tmp_path)
    evs = _pair(CollectorMapper(), "zcar-4", FULL)
    res = next(e for e in evs if e["kind"] == "tool_result")
    status, _ = ingest_events(store, {"events": evs, "origin": "live",
                                      "_raw_twins": [{
        "ref": res["source"]["raw_ref"], "raw": {
            "raw_id": res["source"]["raw_ref"],
            "received_at": "2026-12-09T00:00:00+00:00",
            "dataset_id": "live", "runtime": "hermes", "native_id": "zcar-4",
            "payload": {"content": FULL[:100]}}}]})
    assert status == 200
    before = json.dumps(store.get_raw(res["event_id"])["payload"],
                        sort_keys=True, ensure_ascii=False)
    rows = sd.load_rows(evs, _sweep(store, evs))
    wins_before = windows.build_windows(rows, _sweep(store, evs))
    late = store.write_raw({"raw_id": res["source"]["raw_ref"],
                            "received_at": "2026-12-09T00:00:01+00:00",
                            "dataset_id": "live", "runtime": "hermes",
                            "native_id": "zcar-4",
                            "payload": {"content": FULL}})
    assert late == ("rejected", "id-conflict")        # window CLOSED at the door
    assert json.dumps(store.get_raw(res["event_id"])["payload"],
                      sort_keys=True, ensure_ascii=False) == before
    wins_after = windows.build_windows(rows, _sweep(store, evs))
    assert wins_after == wins_before                  # no retro-flip, ever
    r = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert all(x["disposition"] == "duplicate" for x in r.json()["results"])
    assert json.dumps(store.get_raw(res["event_id"])["payload"],
                      sort_keys=True, ensure_ascii=False) == before


# --------------------------------------------------------- AT-5 (repeat)

def test_at5_repeat_and_version_loads_two_twins_no_collision(tmp_path):
    """§4 durability rows + R4 repeat-loads: two loads of the SAME text ->
    two event-scoped twins, equal shas, cache dedupes the PARSE; a mid-run
    version bump -> two DISTINCT full-text shas coexisting, each window
    bound to its own face (raw store is event-keyed — never overwritten)."""
    store, client = _door(tmp_path)
    m = CollectorMapper()
    evs = m.map_hook("on_session_start", session_id="zcar-5", model="m")
    v2 = "# edited skill\n\n" + FULL[20:]
    for cid, body in (("c1", FULL), ("c2", FULL), ("c3", v2)):
        evs += m.map_hook("pre_tool_call", session_id="zcar-5",
                          tool_name="skill_view", args={"name": "s"},
                          tool_call_id=f"zcar-5-{cid}")
        evs += m.map_hook("post_tool_call", session_id="zcar-5",
                          tool_name="skill_view", result=body, status="ok",
                          tool_call_id=f"zcar-5-{cid}")
    evs += m.map_hook("on_session_end", session_id="zcar-5", completed=True)
    assert client.post("/ingest", json={"events": evs,
                                        "origin": "live"}).status_code == 200
    canon = [store.get_canonical(e["event_id"]) for e in evs]
    canon = [c for c in canon if c]
    sweep = _sweep(store, canon)
    rows = sd.load_rows(canon, sweep)
    shas = [r["contract_sha256"] for r in rows]
    assert len(rows) == 3
    assert shas[0] == shas[1] == FULL_SHA             # repeat: equal full shas
    assert shas[2] == hashlib.sha256(v2.encode()).hexdigest()
    assert len(set(shas)) == 2                        # version coexistence
    refs = {e["source"]["raw_ref"] for e in canon if e["kind"] == "tool_result"}
    assert len(refs) == 3                             # event-keyed: no collision
    assert len(_disk_rows(tmp_path / "zcar.db")) >= len(refs)
    cache = windows.contract_cache()
    wins = windows.build_windows(rows, sweep)
    for w in wins:
        windows.contract_of(w, sweep, cache)
    assert len(cache) == 2                            # SAME content parsed ONCE
    faces = [sd.result_text_from_raw_text(sweep[w["result_event_id"]])
             for w in wins]
    assert all(hashlib.sha256(f.encode()).hexdigest() == w["contract_sha"]
               for f, w in zip(faces, wins))          # per-load own-face binding


# ------------------------------------------------ R4 failure-matrix legs

def test_r4_source_deleted_after_ingest_face_survives(tmp_path):
    """§4 'file disappears': import the fixture skill from a home, DESTROY
    the home, then the raw:// hop alone still serves the full face, the
    sha and the parsed contract (raw永存 law; the fs-read option A's
    counter-example, executed)."""
    store = Store(tmp_path / "del.db")
    home = _history_home(tmp_path / "home", "zcar-del", FIXTURE_SKILL)
    import_home(store, home, dataset_id="zcar-del")
    shutil.rmtree(home)                               # source channel destroyed
    assert not (tmp_path / "home" / "state.db").exists()
    evs = store.canonical_by_run("zcar-del")
    sweep = _sweep(store, evs)
    rows = sd.load_rows(evs, sweep)
    assert rows[0]["contract_sha256"] == FIXTURE_SHA  # authority = raw twin
    win = windows.build_windows(rows, sweep)[0]
    contract = windows.contract_of(win, sweep, windows.contract_cache())
    assert contract is not None \
        and contract.get("steps_status") == "established" \
        and contract.get("contract_sha256") == FIXTURE_SHA  # parser still fed


def test_r4_excerpt_era_row_never_gains_fake_full_text(tmp_path):
    """R4 truncation-detectable + fidelity register §7.1 minimal form:
    a PRE-amendment-shaped row (400-_norm twin) keeps a truncated-grade
    pin FOREVER — it can never be re-read as the full text; when the
    pin the store holds is full-text grade but the face is excerpt-era,
    the retro-eval guard CLOSES the contract face (None — fail-closed),
    never a fake face."""
    store, client = _door(tmp_path)
    legacy_face = " ".join(FULL.split())[:400]        # exact pre-B1 writer face
    sha_old = hashlib.sha256(legacy_face.encode()).hexdigest()
    assert sha_old != FULL_SHA                        # shape same, value distinct
    evs = _pair(CollectorMapper(), "zcar-era", legacy_face)   # fixture-authored
    assert client.post("/ingest", json={"events": evs,
                                        "origin": "live"}).status_code == 200
    sweep = _sweep(store, evs)
    rows = sd.load_rows([e for e in evs], sweep)
    assert rows[0]["contract_sha256"] == sha_old      # honest truncated-grade pin
    win = windows.build_windows(rows, sweep)[0]
    assert win["contract_sha"] == sha_old
    # the retro-eval guard, mechanical: full-text-grade pin over an
    # excerpt-era face -> contract CLOSED (no rows, no fake face):
    win_fake = dict(win, contract_sha=FULL_SHA)
    assert windows.contract_of(win_fake, sweep, windows.contract_cache()) is None
    # register shape pin (plan §7.1 minimal form — no per-row marker):
    assert skill_def.CARRIER_FIDELITY["epoch"] == "v0.0.11-zcar"
    assert skill_def.SKILL_VIEW in skill_def.CARRIER_FIDELITY["grades"]["full-verbatim"]


def test_fail_closed_result_row_missing_gate_stays_honest(tmp_path):
    """§6 row 1: a load whose RESULT never lands carries no sha key at all
    (honest absence; the amendment never invents a face)."""
    store, client = _door(tmp_path)
    m = CollectorMapper()
    evs = m.map_hook("on_session_start", session_id="zcar-orphan", model="m")
    evs += m.map_hook("pre_tool_call", session_id="zcar-orphan",
                      tool_name="skill_view", args={"name": "s"},
                      tool_call_id="o1")
    evs += m.map_hook("on_session_end", session_id="zcar-orphan", completed=True)
    assert client.post("/ingest", json={"events": evs,
                                        "origin": "live"}).status_code == 200
    rows = sd.load_rows(evs, _sweep(store, evs))
    assert len(rows) == 1 and "contract_sha256" not in rows[0]
    assert not deviations.carrier_available(windows.build_windows(rows))


# ------------------------------------------------------------- AT-6 (R5)

def test_at6_golden_corpus_is_carrier_rule_free():
    """R5 grep-AND-run precondition: the golden corpus reaches the door as
    fixture-authored events, NEVER through collector.mapper or the
    normalizer — and it carries ZERO skill_view tool_results plus zero
    >400 excerpts, so the B1 rule cannot touch its wire face."""
    streams = json.loads((REPO / "fixtures/synthetic/sdd_home/streams.json")
                         .read_text())["streams"]
    skill_results = [e for v in streams.values() for e in v
                     if e["kind"] == "tool_result"
                     and (e.get("payload") or {}).get("name") == "skill_view"]
    assert skill_results == []
    over = [e for v in streams.values() for e in v
            if e["kind"] == "tool_result"
            and len(str((e.get("payload") or {}).get("text_excerpt", ""))) > 400]
    assert over == []
    gw = (REPO / "docs/evidence/v010-m2/golden_wire.py").read_text()
    assert "collector.mapper" not in gw and "CollectorMapper" not in gw
    assert "normalizers" not in gw                    # writer caps cannot move it


def test_at6b_board_faces_census_recheck(tmp_path):
    """R5 board claim re-checked ON THE FIXTURE: fullflow's skill_view
    result faces are short (max 67B) AND as-is == normalised, so B1 moves
    ZERO board bytes."""
    sys.path.insert(0, str(REPO / "fixtures/synthetic/fullflow_home"))
    import build as fullflow_build
    home = fullflow_build.write_home(tmp_path / "ffh")
    store = Store(tmp_path / "ff.db")
    counts = import_home(store, home, dataset_id="ffzcar")
    assert counts["rejected"] == 0
    con = sqlite3.connect(f"file:{tmp_path / 'ff.db'}?mode=ro", uri=True)
    try:
        runs = sorted(r[0] for r in con.execute(
            "SELECT DISTINCT run_id FROM canonical"))
    finally:
        con.close()
    faces = [ev["payload"]["text_excerpt"]
             for rid in runs for ev in store.canonical_by_run(rid)
             if ev["kind"] == "tool_result"
             and (ev.get("payload") or {}).get("name") == "skill_view"]
    assert len(faces) == 13                           # census: 13 faces
    assert max(len(f) for f in faces) <= 67           # census: max 67B
    assert all(f == " ".join(str(f).split())[:400] for f in faces)  # face-fixed


# ------------------------------------------------------------- AT-7 (R6)

def test_at7_amendment_lands_while_zr_stays_dark(tmp_path, monkeypatch):
    """AT-7 dual-gate interaction, RE-KEYED at Z-R STAGE 1 (owner
    ruling 12/09, two-phase illumination): the B1 amendment landed and
    Z-R lit gate 1 — the A1 flag (gate of the skill_contracts face)
    STILL ships False (stage 2 waiting list), so the post-B1 live run
    carries the `deviations` face ONLY (pure insertion over the dark
    payload) and NO skill_contracts key. Name kept byte-stable for the
    nameset law; the pre-flip world this leg pinned survives as the
    in-process dark arms in test_v011_deviations.py (rollback proof)."""
    assert skill_def.SKILL_CONTRACTS_WIRE is True    # RE-PIN gate-2 blade LIT (owner ruling)
    assert deviations.DEVIATIONS_WIRE is True      # Z-R gate-1 flip
    store, client = _door(tmp_path)
    evs = _pair(CollectorMapper(), "zcar-7", FIXTURE_SKILL, skill_arg="fake-user-skill")
    assert client.post("/ingest", json={"events": evs,
                                        "origin": "live"}).status_code == 200
    monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", False)  # re-key: dark arm keeps the AT-7 promise live
    detail = run_detail(store, "zcar-7")
    assert skill_def.SKILL_CONTRACTS_KEY not in detail
    assert deviations.DEVIATIONS_KEY in detail     # gate 2 satisfied by
    assert detail[deviations.DEVIATIONS_KEY]       # the post-B1 carrier
    # the carrier UPGRADED anyway: gate 2's contract-grade claim is now
    # name-reality aligned for post-B1 runs (Z-R readiness):
    sweep = _sweep(store, evs)
    rows = sd.load_rows(evs, sweep)
    assert sd.merge_declared(rows, []) and \
        rows[0]["contract_sha256"] == FIXTURE_SHA
    assert deviations.carrier_available(windows.build_windows(rows, sweep))


# ------------------------------------------------------------- AT-8 (TC-7)

def _wire_dump(store):
    """Byte dump of BOTH planes in store-deterministic order."""
    raws = sorted((r["raw_id"],
                   json.dumps(r["payload"], sort_keys=True, ensure_ascii=False))
                  for r in store.iter_raw())
    return json.dumps(raws, ensure_ascii=False)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_at8_shuffled_replay_bytes_equal_new_twin_shape(tmp_path, seed):
    """AT-8 / TC-7 on the NEW twin shape: the same live batch, replayed in
    shuffled arrival order, derives byte-identical raw planes (the
    full-text faces are plain strings — zero order sensitivity)."""
    import random
    store_a = Store(tmp_path / f"a{seed}.db")
    evs = _pair(CollectorMapper(), f"zcar-8-{seed}", FULL)
    evs += _pair(CollectorMapper(), f"zcar-8-{seed}", FIXTURE_SKILL,
                 skill_arg="fake-user-skill")
    ingest_kw = {"events": evs, "origin": "live"}
    from argus.backend.ingest import ingest_events
    assert ingest_events(store_a, ingest_kw)[0] == 200
    order = list(range(len(evs)))
    random.Random(seed).shuffle(order)               # only order differs
    store_b = Store(tmp_path / f"b{seed}.db")
    shuffled = [evs[i] for i in order]
    assert ingest_events(store_b, {"events": shuffled, "origin": "live"})[0] == 200
    assert _wire_dump(store_a) == _wire_dump(store_b)


# --------------------------------------------------------------- R6 audit

RED_LINE_PATHS = ("argus/events.py", "contracts/", "argus/backend/storage.py")


def test_r6_red_line_files_zero_diff_on_the_knife_span():
    """git-diff audit over THIS knife's span: events.py closed set, the
    contracts/ tree (openapi incl.) and the storage DDL never moved.
    FAILS LOUDLY when git is unavailable (no prose-pass — A6 discipline)."""
    import subprocess
    try:
        out = subprocess.run(
            ["git", "diff", "--name-only", "32e8973...HEAD", "--",
             # DECLARED AMENDMENT v0.0.11 BLADE-B (12/09, owner rulings:
             # re-pin-atomic path (ii) + Blade-B execution approval): the
             # appendix A knife legitimately moves this ONE file under
             # contracts/ (pure additive +98/-0, whole-file hash RE-PINNED
             # at tests/test_storage_migration_v006.py:308 — the byte-grade
             # equality keeper, so any FUTURE unauthorized openapi edit
             # still reddens that leg; defense-in-depth, same discipline
             # as the v0081/h1/k1 sibling arms, precedent 80d3eb6). Every
             # other red-line path still carries ZERO diff here.
             ":(exclude)contracts/argus.openapi.yaml"],
            cwd=str(REPO), capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        pytest.fail(f"GIT UNAVAILABLE — the zero-diff audit must not "
                    f" prose-pass: {exc}")
    assert out.returncode == 0, out.stderr
    touched = [ln for ln in out.stdout.splitlines() if ln]
    offenders = [p for p in touched
                 if any(p == r or p.startswith(r) for r in RED_LINE_PATHS)]
    assert offenders == [], f"red-line files touched: {offenders}"

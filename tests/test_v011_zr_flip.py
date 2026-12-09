"""v0.0.11 Z-R STAGE 1 — the gate-1 illumination knife (owner ruling 12/09).

Flip protocol of record: argus/deviations.py module docstring (FLIP
PROTOCOL + FLIP LEDGER), .superpowers/sdd-v011/a3-report.md,
zcar-impl-report.md (Z-R readiness: precondition holds post-B1). The
movement this knife performs is EXACTLY the protocol's single legal one:

  * gate 1 (``DEVIATIONS_WIRE``) ships True — one module-level constant,
    single-surface, reversible (set it back False to restore the pre-flip
    wire byte-for-byte; see test_rollback_revert_is_pure_removal);
  * gate 2 (``carrier_available()``) is factory-shut by law: the probe
    source carries ZERO diff in this knife, and every face that needs a
    contract-grade carrier stays ABSENT on runs without one (no retro
    face, no era bypass — test_fidelity_boundary_*).
  * the A1 face (``SKILL_CONTRACTS_WIRE`` -> ``skill_contracts``) is
    NOT part of stage 1: still ships False, key still absent (stage 2
    waiting list; LIMIT-4 — zero RE-PIN legs ride this knife).

Law citations ride the modules (§9 discipline); this file restates none.
"""
import hashlib
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import argus.deviations as deviations
import argus.skill_def as skill_def
import argus.windows as windows
from argus import sequences
from argus.backend.app import create_app
from argus.backend.ingest import ingest_events
from argus.backend.query import run_detail
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from collector.mapper import CollectorMapper

ROOT = Path(__file__).resolve().parents[1]
SKILL_MD = (ROOT / "tests" / "fixtures" / "skills" /
            "fake-user-skill" / "SKILL.md").read_text("utf-8")
SKILL_SHA = hashlib.sha256(SKILL_MD.encode("utf-8")).hexdigest()

KINDS = frozenset({"Missing", "Skipped", "Out of Order", "Modified",
                   "Unverified"})


def _door(tmp_path):
    store = Store(tmp_path / "zr.db")
    return store, TestClient(create_app(store, EventBus()))


def _live_skill_run(client, sid):
    """Real pipeline, REAL door: genuine skill_view events through the
    post-B1 collector hooks — fake self-made skill loaded, step 2
    (`pytest` verification) executed in-window, step 1 (read + restate)
    never observed in-window, terminal done."""
    m = CollectorMapper()
    evs = m.map_hook("on_session_start", session_id=sid, model="m")
    evs += m.map_hook("pre_tool_call", session_id=sid, tool_name="skill_view",
                      args={"name": "fake-user-skill"},
                      tool_call_id=f"{sid}-c1")
    evs += m.map_hook("post_tool_call", session_id=sid, tool_name="skill_view",
                      result=SKILL_MD, status="ok", duration_ms=3,
                      tool_call_id=f"{sid}-c1")
    evs += m.map_hook("pre_tool_call", session_id=sid, tool_name="terminal",
                      args={"command": "pytest tests/test_x"},
                      tool_call_id=f"{sid}-c2")
    evs += m.map_hook("post_tool_call", session_id=sid, tool_name="terminal",
                      result="12 passed in 2.1s", status="ok",
                      duration_ms=2100, tool_call_id=f"{sid}-c2")
    evs += m.map_hook("on_session_end", session_id=sid, completed=True)
    r = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert r.status_code == 200, r.text
    return evs


# ------------------------------------------------------------ flip shape

def test_gate1_ships_lit_single_surface_gate2_factory():
    """The flip per protocol: gate 1 = True, and it is the ONLY shipped
    assignment of gate 1 in the product tree (single-surface law); the
    carrier probe (gate 2) and the A1 flag are zero-movement here
    (stage-2 waiting list)."""
    assert deviations.DEVIATIONS_WIRE is True
    assert skill_def.SKILL_CONTRACTS_WIRE is True    # stage 2 LIT (RE-PIN gate-2 blade)
    assign = re.compile(r"^\s*DEVIATIONS_WIRE\s*=", re.M)
    hits = []
    for py in sorted((ROOT / "argus").rglob("*.py")):
        if assign.search(py.read_text("utf-8")):
            hits.append(py.relative_to(ROOT).as_posix())
    assert hits == ["argus/deviations.py"]           # exactly one site
    src = (ROOT / "argus" / "deviations.py").read_text("utf-8")
    # gate 2 stays structural, per-run, zero config (FLIP PROTOCOL): no
    # env/config knob anywhere in carrier_available's CODE (docstring
    # excluded via ast) — the probe was not made steerable by this knife:
    import ast
    tree = ast.parse(src)
    probe = next(n for n in ast.walk(tree)
                 if isinstance(n, ast.FunctionDef)
                 and n.name == "carrier_available")
    body_src = ast.unparse(probe)
    assert not re.search(r"getenv|environ|argus\.config", body_src)


# ------------------------------------------------- lit face on a real run

def test_live_skill_run_lights_deviations_face(tmp_path):
    """GATE-1 face, live: fresh run through the real HTTP door with
    genuine skill_view events => the `deviations` key ships per the A0
    schema (§4 row keys, §3 sources, contract-grade evidence); the A1
    `skill_contracts` key stays absent (stage boundary), and the run's
    rest is byte-identical apart from the pure insertion."""
    store, client = _door(tmp_path)
    _live_skill_run(client, "zr-live")
    detail = run_detail(store, "zr-live")
    assert deviations.DEVIATIONS_KEY in detail
    rows = detail[deviations.DEVIATIONS_KEY]
    assert rows and all(r["kind"] in KINDS for r in rows)
    for r in rows:
        assert {"skill_id", "kind", "assertion_row_key", "sources",
                "contract_versions", "strength"} <= set(r)
        assert {s["contract_sha"] for s in r["sources"]
                if "contract_sha" in s} <= {SKILL_SHA}
    # the self-made skill has zero registered grammar rows: absence-type
    # rows NEVER fire without a detector (inert-window law) — the honest
    # stage-1 face of THIS corpus is the Unverified family only:
    assert {r["kind"] for r in rows} == {"Unverified"}
    # RE-PIN gate-2 blade (owner ruling): gate 2 LIT — the A1 face now
    # ships on a real skill_view run (pure insertion; roster legs 1-5
    # evidence). Stage-boundary absence superseded.
    assert skill_def.SKILL_CONTRACTS_KEY in detail
    assert detail[skill_def.SKILL_CONTRACTS_KEY]
    # the engine face rides the SAME two gates; this generic corpus
    # carries no pairing observations -> honest absence (iron law 2):
    assert sequences.SEQUENCES_KEY not in detail


# ------------------------------------ fidelity register boundary (gate 2)

def _excerpt_era_run(store):
    """A run in the EXACT pre-B1 (excerpt-era) writer shape: the raw
    twin face is the mapper's fold+cap400 view of the SAME skill —
    fixed ids, replay-stable."""
    legacy = " ".join(SKILL_MD.split())[:400]
    seqn = 0
    events, twins = [], []

    def add(kind, payload, raw=None):
        nonlocal seqn
        seqn += 1
        ts = format(1764460800000, "012x")
        h = hashlib.sha256(f"zr-era:{seqn}".encode()).hexdigest()
        eid = f"{ts[:8]}-{ts[8:12]}-7{h[:3]}-a{h[3:6]}-{h[6:18]}"
        ev = {"event_id": eid,
              "occurred_at": "2026-12-05T00:00:%02d+00:00" % seqn,
              "source": {"runtime": "hermes", "native_id": f"o{seqn}",
                         "native_type": "probe",
                         "raw_ref": f"raw://live/{eid}"},
              "trace": {"run_id": "zr-era"}, "seq": seqn, "kind": kind,
              "payload": payload, "metadata": {}}
        events.append(ev)
        if raw is not None:
            twins.append({"ref": ev["source"]["raw_ref"],
                          "raw": {"raw_id": ev["source"]["raw_ref"],
                                  "received_at": ev["occurred_at"],
                                  "dataset_id": "live",
                                  "runtime": "hermes",
                                  "native_id": ev["source"]["native_id"],
                                  "payload": dict(raw)}})
        return ev
    add("run_started", {"title": "excerpt-era run"})
    add("tool_call", {"name": "skill_view",
                      "args_excerpt": json.dumps(
                          {"name": "fake-user-skill"})})
    r = add("tool_result", {"name": "skill_view", "ok": True,
                             "text_excerpt": legacy},
            raw={"session_id": "s", "role": "tool",
                 "tool_name": "skill_view", "content": legacy})
    add("run_status", {"status": "done"})
    code, body = ingest_events(store, {"events": events, "origin": "live",
                                       "_raw_twins": twins})
    assert code == 200, body
    return events


def test_fidelity_boundary_excerpt_era_face_unchanged(tmp_path,
                                                      monkeypatch):
    """OLD run, NEW default: an excerpt-era carrier is NOT a
    contract-grade declared domain the flag can wake — the folded
    face parses ZERO class-(i) assertion rows, every window is inert,
    and every gate-2-requiring face stays ABSENT. The wire with the
    shipped (lit) default is byte-equal to the forced-dark (pre-flip)
    wire: the flip changes NOTHING on old-run faces."""
    store, client = _door(tmp_path)
    _excerpt_era_run(store)
    lit_detail = run_detail(store, "zr-era")
    lit = json.dumps(lit_detail, sort_keys=True)
    assert "deviations" not in lit                  # no face, no key
    assert sequences.SEQUENCES_KEY not in lit_detail
    # RE-PIN gate-2 re-key (owner ruling): the READ-PATH display face is
    # era-neutral — the old run gains skill_contracts as a PURE
    # INSERTION; adjudication faces (deviations/sequences) stay absent
    # via the fidelity register (era window keeps ITS OWN contract →
    # zero assertion rows → inert → iron law 2, law UNCHANGED).
    assert skill_def.SKILL_CONTRACTS_KEY in lit_detail
    monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", False)
    monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", False)
    dark = json.dumps(run_detail(store, "zr-era"), sort_keys=True)
    stripped = {k: v for k, v in lit_detail.items()
                if k != skill_def.SKILL_CONTRACTS_KEY}
    assert dark == json.dumps(stripped, sort_keys=True)   # byte-for-byte


def test_fidelity_boundary_mechanism_is_the_probe_not_the_flag(tmp_path):
    """Structural witness for the boundary leg above: the era run DOES
    carry a window (the probe passes on its own-era sha — gate 2 stays
    honest, never retro-faked), and that window's contract parses to
    ZERO assertion rows (truncation law), so the lit adjudication is
    empty -> absent by iron law 2. The absence is data-honest, not a
    flag shortcut."""
    store, client = _door(tmp_path)
    events = _excerpt_era_run(store)
    canon = [c for c in store.canonical_by_run("zr-era")]
    sweep = {}
    from argus.backend.storage import json_bytes_default
    for ev in canon:
        raw = store.get_raw(ev["event_id"])
        if raw is not None:
            sweep[ev["event_id"]] = json.dumps(raw["payload"],
                                               default=json_bytes_default)
    wins = windows.build_windows(skill_def.load_rows(canon, sweep), sweep)
    assert wins and deviations.carrier_available(wins)   # probe factory
    parsed = windows.contract_of(wins[0], sweep, windows.contract_cache())
    assert parsed is None or not parsed.get("declared_steps")


# --------------------------------------------------------- rollback face

def test_rollback_revert_is_pure_removal(tmp_path, monkeypatch):
    """Rollback law (FLIP LEDGER): re-setting gate 1 False — the ONE
    line this knife moved — restores the pre-flip payload EXACTLY:
    the lit wire minus the deviations key is byte-identical to the
    wire read with the flag forced back off. No surgery anywhere else
    is needed or legal."""
    store, client = _door(tmp_path)
    _live_skill_run(client, "zr-rb")
    lit_detail = run_detail(store, "zr-rb")
    assert deviations.DEVIATIONS_KEY in lit_detail
    monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", False)
    back = run_detail(store, "zr-rb")
    assert deviations.DEVIATIONS_KEY not in back
    stripped = {k: v for k, v in lit_detail.items()
                if k != deviations.DEVIATIONS_KEY}
    assert json.dumps(back, sort_keys=True) == \
        json.dumps(stripped, sort_keys=True)

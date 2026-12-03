"""v0.0.5 T4 — the privacy-tier seam (design §2 R-COL-1).

Two faces, both real plumbing (Global Constraints: events go through the
front door):
  * unit face: mapper in tier="skeleton" -> whitelist transform, the
    metadata.tier marker on EVERY kind, config switch semantics;
  * end-to-end face: hooks -> skeleton events -> POST /ingest (real
    uvicorn door) -> interpretation scan (raw-twin full-text,
    §Full-Text) -> the READ faces the unchanged UI consumes.
    Review focus 4 lives here: the FINGERPRINT CHANNEL SURVIVES skeleton
    mode (skill_view markers still detectable), while message prose is
    honestly absent — the tier marker rides the event so the evidence
    panel never pretends full. Backend zero diff: NOTHING here edits
    argus/**; the UI text path is verified through the existing contract
    faces (/runs/{id}/events, /runs/{id}/interpretation).

Mutation gate (i) (task-4 brief): a skeleton transform that DROPS the
fingerprint channel turns test_fingerprint_channel_survives_end_to_end
(and its unit twin) RED — proven with the /tmp control-hash recipe.
"""
import json
import time
import urllib.request

import pytest

from argus.backend.app import create_app
from argus.backend.storage import Store
from collector import plugin_entry
from collector.config import CollectorConfig, TIERS
from collector.mapper import CollectorMapper
from collector.skeleton import (extract_fingerprint_markers, skeletonize,
                                apply_tier)

from test_collector_live_loop import _Server, FakeCtx

MARKER = "superpowers:test-driven-development"


# --------------------------------------------------------------- fixtures

@pytest.fixture
def server_store(tmp_path):
    store = Store(tmp_path / "argus.db")
    server = _Server(create_app(store))
    yield server, store
    server.stop()


def _collector(server, tmp_path, tier):
    cfg = CollectorConfig(base_url=server.base_url,
                          spool_path=tmp_path / f"spool-{tier}.jsonl",
                          background=False, tier=tier)
    ctx = FakeCtx()
    return plugin_entry.register(ctx, config=cfg), ctx


def _drive_skillview_session(ctx, sid="sk-sess-1"):
    """A session whose ONLY marker surface is the tool_call args (the
    verified real format keeps the skill_view marker there — adapters/
    superpowers.py docstring) plus prose everywhere else."""
    ctx.hooks["on_session_start"](session_id=sid, model="m-1")
    ctx.hooks["post_llm_call"](session_id=sid, turn_id="t1",
                              user_message=f"load {MARKER} and go",
                              assistant_response="loading the skill now")
    ctx.hooks["pre_tool_call"](session_id=sid, tool_name="skill_view",
                              args={"name": MARKER, "note": "x" * 300},
                              tool_call_id="tc1", turn_id="t1")
    ctx.hooks["post_tool_call"](session_id=sid, tool_name="skill_view",
                                args={"name": MARKER},
                                result=json.dumps({"body": f"{MARKER} prose body"}),
                                status="ok", duration_ms=7, tool_call_id="tc1")
    ctx.hooks["subagent_start"](parent_session_id=sid, child_session_id="kid-1",
                                child_goal=f"use {MARKER} for the review")
    ctx.hooks["subagent_stop"](parent_session_id=sid, child_session_id="kid-1",
                               child_status="completed", duration_ms=90)
    ctx.hooks["on_session_end"](session_id=sid, completed=True,
                                reason="cli_close")


def _get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read())


# ----------------------------------------------------------------- config

def test_tier_config_surface():
    # default full (design §2: same-machine deploy is the default)
    assert CollectorConfig().tier == "full"
    assert TIERS == ("full", "skeleton")
    with pytest.raises(ValueError):
        CollectorConfig(tier="summary")            # the opt-out is binary
    # per-profile switch: one CollectorConfig per profile (design §1) —
    # the seam is the config value; env face below.
    assert CollectorConfig(tier="skeleton").tier == "skeleton"
    cfg = CollectorConfig.from_env({"ARGUS_COLLECTOR_TIER": "skeleton"})
    assert cfg.tier == "skeleton"
    cfg = CollectorConfig.from_env({"ARGUS_COLLECTOR_TIER": "full"})
    assert cfg.tier == "full"


# ------------------------------------------------------------ unit face

def test_full_tier_is_the_identity_control():
    m = CollectorMapper(CollectorConfig(tier="full"))
    evs = m.map_hook("post_llm_call", session_id="s1",
                     user_message="hello there", assistant_response="gen")
    assert [e["payload"].get("text") for e in evs] == ["hello there", "gen"]
    assert all(e["metadata"]["tier"] == "full" for e in evs)


def test_skeleton_drops_prose_keeps_structural_and_marker():
    sid = "s1"
    kinds = {}
    m2 = CollectorMapper(CollectorConfig(tier="skeleton"))
    seq_in = [
        ("on_session_start", {"session_id": sid, "model": "m-1", "title": "a title"}),
        ("post_llm_call", {"session_id": sid, "user_message": "hello there"}),
        ("pre_tool_call", {"session_id": sid, "tool_name": "terminal",
                           "args": {"command": "echo hi"}, "tool_call_id": "tc1"}),
        ("post_tool_call", {"session_id": sid, "tool_name": "terminal",
                            "result": "hi", "status": "ok",
                            "duration_ms": 5, "tool_call_id": "tc1"}),
        ("subagent_start", {"parent_session_id": sid, "child_session_id": "kid",
                            "child_goal": "do the thing", "model": "m-2"}),
        ("subagent_stop", {"parent_session_id": sid, "child_session_id": "kid",
                           "child_status": "completed", "duration_ms": 40}),
        ("on_session_end", {"session_id": sid, "completed": True}),
    ]
    for hook, kw in seq_in:
        for e in m2.map_hook(hook, **kw):
            kinds.setdefault(e["kind"], []).append(e)

    # prose bodies GONE
    assert "text" not in kinds["message"][0]["payload"]
    assert kinds["message"][0]["payload"]["role"] == "user"    # structural
    assert "text_excerpt" not in kinds["tool_result"][0]["payload"]
    assert kinds["tool_result"][0]["payload"]["ok"] is True    # structural
    assert "goal_excerpt" not in kinds["worker_spawned"][0]["payload"]
    assert kinds["worker_spawned"][0]["payload"]["model"] == "m-2"
    assert "title" not in kinds["run_started"][0]["payload"]
    # structural surfaces KEEP: status/duration mirror, run_status fact
    assert kinds["run_status"][0]["payload"]["status"] == "done"
    assert kinds["tool_result"][0]["metadata"]["duration_ms"] == 5
    # the tier marker rides EVERY event (honesty chain, UI text path)
    for evs in kinds.values():
        for e in evs:
            assert e["metadata"]["tier"] == "skeleton"
    # tool_call keeps name; args survives ONLY as marker text (none here)
    tc = kinds["tool_call"][0]["payload"]
    assert tc["name"] == "terminal"
    assert "args_excerpt" not in tc        # no marker -> field omitted (iron law 2)


def test_skeleton_artifact_keeps_path_strips_summary():
    """v0.0.7 T1 pin (plan Step 6): skeleton.py needs ZERO code for the
    artifact kind — TEXT_KEYS already strips `summary` (prose) and
    `path`/`artifact_kind` are structural, so the current file already
    enforces the privacy policy. This test locks that state into policy:
    a reclassification of path into prose (or of artifact_kind) turns
    this RED."""
    ev = {"event_id": "0190a1b2-c3d4-7000-8000-0000000000aa",
          "occurred_at": "2026-01-01T10:00:00+00:00",
          "source": {"runtime": "hermes", "native_id": "1",
                     "native_type": "message",
                     "raw_ref": "raw://live/0190a1b2-c3d4-7000-8000-0000000000aa"},
          "trace": {"run_id": "s1", "worker_id": "s1"},
          "seq": 3, "kind": "artifact",
          "payload": {"path": "notes/秘密.md", "artifact_kind": "file",
                      "summary": "a prose summary of the file body"}}
    assert skeletonize(ev)["payload"] == {"path": "notes/秘密.md",
                                          "artifact_kind": "file"}
    assert apply_tier(ev, "full") == ev          # full == identity control
    sk = apply_tier(ev, "skeleton")
    assert sk["payload"] == {"path": "notes/秘密.md", "artifact_kind": "file"}
    assert "metadata" not in sk or sk["metadata"]["tier"] == "skeleton"


def test_marker_extraction_is_the_whitelist_channel():
    args = json.dumps({"name": MARKER, "note": "x" * 300})
    assert extract_fingerprint_markers(args) == [MARKER]
    ev = {"kind": "tool_call",
          "payload": {"name": "skill_view", "args_excerpt": args},
          "metadata": {"tier": "skeleton"}}
    out = skeletonize(ev)
    assert out["payload"]["name"] == "skill_view"
    assert out["payload"]["args_excerpt"] == MARKER   # prose out, marker in
    assert apply_tier(ev, "full") is ev               # identity, no copy


# --------------------------------------------------------- end-to-end face

def test_fingerprint_channel_survives_end_to_end(server_store, tmp_path):
    """THE review-focus-4 proof: a skeleton-mode run lands in the store
    with NO prose, and the UNCHANGED backend scanner still identifies
    the methodology through the surviving fingerprint channel."""
    server, store = server_store
    col, ctx = _collector(server, tmp_path, "skeleton")
    _drive_skillview_session(ctx)
    stats = col.pump()
    assert stats["posted"] and not stats["failed"] and stats["rejected"] == 0

    events = _get(f"{server.base_url}/api/v1/runs/sk-sess-1/events?limit=500")["items"]
    by_kind = {}
    for e in events:
        by_kind.setdefault(e["kind"], []).append(e)
    # honesty: prose absent ON THE WIRE (the UI text path renders this as
    # its existing honest empty — zero backend diff to verify)
    assert all("text" not in e["payload"] for e in by_kind["message"])
    assert all("text_excerpt" not in e["payload"] for e in by_kind["tool_result"])
    # tier marker readable through the contract's metadata face (api.ts
    # CanonicalEvent.metadata — existing field, F2 ruling)
    assert all(e["metadata"]["tier"] == "skeleton" for e in events)
    # fingerprint channel SURVIVES: the scanner reads the raw twin (== the
    # received canonical event on the HTTP face) -> args marker hits
    interp = _get(f"{server.base_url}/api/v1/runs/sk-sess-1/interpretation")
    assert interp["current"]["methodology"] == "superpowers"
    fps = [ev for ev in interp["current"]["evidence"] if ev["type"] == "fingerprint"]
    assert fps, "skeleton mode must not lose the fingerprint evidence"
    tc_ids = {e["event_id"] for e in by_kind["tool_call"]}
    assert any(ev["ref"] in tc_ids for ev in fps)   # ref == surviving tool_call


def test_skeleton_message_only_marker_degrades_honestly(server_store, tmp_path):
    """The documented COST half (design §2): when the marker lived ONLY
    in message prose, skeleton mode has NO hit — the run renders
    unrecognized, never a fabricated trace. A silent-pass here would
    mean the test isn't proving the degradation is honest."""
    server, store = server_store
    col, ctx = _collector(server, tmp_path, "skeleton")
    sid = "sk-silent"
    ctx.hooks["on_session_start"](session_id=sid, model="m-1")
    ctx.hooks["post_llm_call"](session_id=sid, user_message=f"{MARKER} please")
    ctx.hooks["pre_tool_call"](session_id=sid, tool_name="terminal",
                              args={"command": "ls"}, tool_call_id="tc9")
    ctx.hooks["on_session_end"](session_id=sid, completed=True)
    col.pump()
    interp = _get(f"{server.base_url}/api/v1/runs/{sid}/interpretation")
    # interpretation.py:204 — the unrecognized projection is methodology
    # None on the record (the run list renders it 'unrecognized')
    assert interp["current"]["methodology"] is None
    assert interp["current"]["evidence"] == []


def test_skeleton_cross_arm_sig_convergence(server_store, tmp_path):
    """Both arms skeletonize: the live arm's marker-extracted tool_call
    and the reconcile arm's db canonicalization of the SAME row share a
    fact_sig -> skipped_covered, zero conflicts. A tier seam on only one
    arm would split every sig and storm seq-conflicts (C1 quantified)."""
    from collector.reconciler import Reconciler, fact_sig
    from conftest import make_real_format_home
    server, store = server_store
    col, ctx = _collector(server, tmp_path, "skeleton")
    sid = "xarm-1"
    ctx.hooks["on_session_start"](session_id=sid, model="m-1")
    ctx.hooks["pre_tool_call"](session_id=sid, tool_name="skill_view",
                              args={"name": MARKER}, tool_call_id="tc1")
    ctx.hooks["post_tool_call"](session_id=sid, tool_name="skill_view",
                                result="ok body", status="ok",
                                duration_ms=3, tool_call_id="tc1")
    ctx.hooks["on_session_end"](session_id=sid, completed=True)
    col.pump()

    # the SAME session as db rows for the reconcile arm
    home = make_real_format_home(
        tmp_path / "home",
        sessions=[{"id": sid, "started_at": "2026-12-02T01:00:00",
                   "ended_at": "2026-12-02T01:05:00", "end_reason": "cli_close",
                   "model": "m-1",
                   "messages": [{"assistant": "", "ts": "2026-12-02T01:01:00",
                                 "calls": [{"name": "skill_view",
                                            "arguments": {"name": MARKER},
                                            "result": "ok body"}]}]}])
    rec_cfg = CollectorConfig(base_url=server.base_url, tier="skeleton",
                              spool_path=tmp_path / "rec-spool.jsonl",
                              hermes_home=home)
    rec = Reconciler(rec_cfg)
    # tick until quiescent (grace + settle), door answers for real
    for _ in range(4):
        stats = rec.tick()
    assert stats["rejected"] == 0, f"tier-split sigs would storm conflicts: {stats}"
    runs = _get(f"{server.base_url}/api/v1/runs?limit=100")["items"]
    assert [r["run_id"] for r in runs if r["run_id"] == sid] == [sid]

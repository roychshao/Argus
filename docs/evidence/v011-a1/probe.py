#!/usr/bin/env python3
"""v0.0.11 A1 — collector raw FULL-TEXT carrier probe (plan §1-A1 ③;
schema-spec TBD-6; BASE §C.3 UNVERIFIED precondition; P-S serial continues
as P-A1-*). Throwaway evidence, zero shipped-code effect.

Question: does the FULL SKILL.md text of a skill_view tool_result land in
the RAW plane (reachable by the raw://<dataset_id>/<event_id> one hop) on
each arm?

  Arm 1  collector LIVE hooks arm: real CollectorMapper (collector/mapper.py)
         consumes a post_tool_call hook whose result is a >400-char fake
         SKILL.md, events go through the real ingest door (origin=live),
         then the read plane hops store.get_raw(result_event_id).
  Arm 2  importer/history door shape: real ingest door with the door-private
         _raw_twins channel carrying a native message row (the
         backend/importer.py:173-185 pattern — raw_id set to the native row,
         twins fan out per ref).
  Arm 3  golden corpus check: the famA streams the golden harness ingests
         (fixtures/synthetic/sdd_home/streams.json) — count skill_view
         carriers and inspect the persisted raw twin FACE (the harness
         posts origin=live over HTTP, so twin == received event per
         argus/backend/ingest.py).

Run:  python3 docs/evidence/v011-a1/probe.py  (from the repo root)
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from argus import skill_def                                   # noqa: E402
from argus.backend.ingest import ingest_events                # noqa: E402
from argus.backend.storage import Store                       # noqa: E402
import collector.mapper as mapper_mod                         # noqa: E402

FAKE_SKILL_MD = (ROOT / "tests" / "fixtures" / "skills" /
                 "fake-selfmade-skill" / "SKILL.md").read_text(encoding="utf-8")


def arm1_live_hooks():
    st = Store(Path(tempfile.mkdtemp()) / "a1.db")
    m = mapper_mod.CollectorMapper()
    events = []
    for hook, kw in (
            ("on_session_start", {"session_id": "s-live", "model": "m"}),
            ("pre_tool_call", {"session_id": "s-live", "tool_name": "skill_view",
                               "args": {"name": "fake-selfmade-skill"},
                               "tool_call_id": "tc1"}),
            ("post_tool_call", {"session_id": "s-live", "tool_name": "skill_view",
                                "args": {"name": "fake-selfmade-skill"},
                                "tool_call_id": "tc1",
                                "result": FAKE_SKILL_MD, "status": "ok",
                                "duration_ms": 7}),
            ("on_session_end", {"session_id": "s-live", "completed": True})):
        events.extend(m.map_hook(hook, **kw))
    status, body = ingest_events(st, {"events": events, "origin": "live"})
    assert status == 200, body
    result_id = next(e["event_id"] for e in events
                     if e["kind"] == "tool_result")
    twin = st.get_raw(result_id)["payload"]
    text = skill_def.result_text_from_raw(twin)
    return {"full_text_landed": text == FAKE_SKILL_MD,
            "text_len": len(text), "full_len": len(FAKE_SKILL_MD),
            "truncated": text != FAKE_SKILL_MD,
            "note": "twin == received canonical event (ingest.py door); "
                    "mapper cap text_excerpt=%d"
                    % mapper_mod.TOOL_RESULT_CAP}


def arm2_importer_twins():
    st = Store(Path(tempfile.mkdtemp()) / "a2.db")
    from argus.events import new_event_id
    ids = [new_event_id(), new_event_id()]
    native_result = {"session_id": "s-hist", "role": "tool",
                     "tool_name": "skill_view", "content": FAKE_SKILL_MD,
                     "tool_call_id": "tc1", "timestamp": "2026-12-08T00:00:01+00:00"}
    ref = f"raw://hist-dset/{ids[1]}"
    events = [
        {"event_id": ids[0], "occurred_at": "2026-12-08T00:00:00+00:00",
         "source": {"runtime": "hermes", "native_id": "r1", "native_type":
                    "message", "raw_ref": f"raw://hist-dset/{ids[0]}"},
         "trace": {"run_id": "hist-run"}, "seq": 0, "kind": "tool_call",
         "payload": {"name": "skill_view",
                     "args_excerpt": '{"name": "fake-selfmade-skill"}'}},
        {"event_id": ids[1], "occurred_at": "2026-12-08T00:00:01+00:00",
         "source": {"runtime": "hermes", "native_id": "r2", "native_type":
                    "message", "raw_ref": ref},
         "trace": {"run_id": "hist-run"}, "seq": 1, "kind": "tool_result",
         "payload": {"name": "skill_view", "ok": True,
                     "text_excerpt": FAKE_SKILL_MD[:400]}},
    ]
    status, body = ingest_events(st, {
        "events": events, "origin": "historical_import",
        "_raw_twins": [{"ref": ref, "raw": {
            "raw_id": ref, "received_at": "2026-12-08T00:00:01+00:00",
            "dataset_id": "hist-dset", "runtime": "hermes",
            "native_id": "r2", "payload": native_result}}]})
    assert status == 200, body
    twin = st.get_raw(ids[1])["payload"]
    text = skill_def.result_text_from_raw(twin)
    return {"full_text_landed": text == FAKE_SKILL_MD,
            "text_len": len(text),
            "note": "raw:// one hop suffices when the twin is the native "
                    "row (importer.py:173-185 pattern; storage-policy §1 "
                    "verbatim payload)"}


def arm3_golden_corpus():
    streams = json.loads((ROOT / "fixtures" / "synthetic" / "sdd_home" /
                          "streams.json").read_text())["streams"]
    st = Store(Path(tempfile.mkdtemp()) / "a3.db")
    pairs = 0
    res = 0
    faces = []
    for fam in sorted(streams):
        events = streams[fam]
        pairs += sum(1 for e in events
                     if e.get("kind") == "tool_call" and (e.get("payload") or {})
                     .get("name") == "skill_view")
        res += sum(1 for e in events
                   if e.get("kind") == "tool_result" and (e.get("payload") or
                                                          {}).get("name") == "skill_view")
        status, body = ingest_events(st, {"events": events, "origin": "live"})
        assert status == 200, body
        for e in events:
            if e.get("kind") == "tool_result" and (e.get("payload") or {}).get(
                    "name") == "skill_view":
                twin = st.get_raw(e["event_id"])["payload"]
                t = skill_def.result_text_from_raw(twin)
                faces.append(len(t) if t else None)
    return {"skill_view_load_calls_in_corpus": pairs,
            "skill_view_result_events_in_corpus": res,
            "result_raw_text_lens": faces,
            "note": "the golden synthetic corpus models skill_view loads as "
                    "CALL-ONLY facts (no result events anywhere) — the A1 "
                    "scan face detects every load (per-load rows, famC "
                    "duplicate included) with NO sha: honest absence, and "
                    "invisible on the wire because the flag is dark"}


def main():
    print("=== v011-A1 raw full-text carrier probe ===")
    print("fixture SKILL.md len:", len(FAKE_SKILL_MD), "(>400: %s)" %
          (len(FAKE_SKILL_MD) > mapper_mod.TOOL_RESULT_CAP))
    for name, fn in (("ARM 1 collector-live hooks", arm1_live_hooks),
                     ("ARM 2 importer/history twin door", arm2_importer_twins),
                     ("ARM 3 golden fam-corpus twin face", arm3_golden_corpus)):
        r = fn()
        print(f"\n[{name}]")
        for k, v in r.items():
            print(f"  {k}: {v}")
    print("""
VERDICT: raw full-text lands on the IMPORTER/HISTORY arm (raw:// one hop
suffices — TBD-6 resolves YES for that arm). On the COLLECTOR LIVE hooks
arm the persisted raw face is the received canonical event whose
tool_result text_excerpt carries the mapper's 400-char cap (arm 1 FACT).
The golden corpus itself models loads as CALL-ONLY pairs (arm 3: 10 calls,
0 result events) — there the scan face detects the loads with NO sha
(honest absence; wire invisible under the dark flag).

IN-AUTHORITY FIX SHIPPED (this knife): the read plane (argus/skill_def.py)
computes contract_sha256 over the raw:// one-hop face on BOTH twin shapes
(arm-symmetric, schema-spec §1 contract_sha256 row) — tests
test_importer_arm_sha_is_raw_full_text / test_live_arm_sha_is_the_persisted
_raw_face pin the symmetry and the truncation honestly.

SUB-FINDING SF-A1-1 (registered, plan §1-A1 'additive fix' escalation): a
live-arm FULL-TEXT raw carrier is structurally unreachable from
collector/mapper.py alone — every cheaper channel is red-lined:
  * canonical payload keys: closed set, argus/events.py:76-85 (red line:
    events zero-diff);
  * batch _raw_twins over HTTP: R-G — door-private keys are not wire
    fields (argus/backend/app.py /ingest guard; IngestRequest
    additionalProperties false);
  * metadata: contract rule is correlation/lifecycle fields ONLY
    (collector/mapper.py _MIRROR_KEYS comment) — not a prose carrier.
Amendment shape (PROPOSAL for the owner; candidate future knife Z-CAR):
either an additive tool_result payload field with the events.py+openapi
vocabulary bump (contract event, RE-PIN-adjacent — owner-gated) or
extending the reconcile arm to deliver native-row twins through a
sanctioned door path. Until then skill_def sha on live runs is honestly
the sha of the truncated raw face (steps parse = A2's problem to degrade
under the spec §1 steps_status not_observed law, not to fabricate).""")


if __name__ == "__main__":
    main()

# ================================================================ H4 legs
# Knife-3 (owner「H4做」12/10): tool_result `ok` becomes TRI-STATE —
# true only when positively readable, false only when negatively read,
# ABSENT when nothing was said (unreadable content / silent status).
import json
import uuid

from argus.backend.normalizers.hermes import canonicalize
from collector.mapper import CollectorMapper
from collector.config import CollectorConfig


def _tool_row(mid, n, content, tcid):
    return canonicalize({"raw_id": f"raw://d1/0190a1b2-c3d4-7000-8000-{n:012d}",
                         "payload": {
                             "id": mid, "session_id": "s1", "role": "tool",
                             "content": content, "tool_call_id": tcid,
                             "tool_name": "terminal",
                             "created_at": "2026-01-10T10:00:00"}})


def _tr(out):
    rows = [e for e in out if e["kind"] == "tool_result"]
    assert rows, out
    return rows[0]


def test_history_arm_malformed_content_omits_ok():
    # OLD law: content unreadable == "no failure marker found" == ok=True.
    # NEW law: nothing readable -> the ok KEY IS ABSENT (carrier-less).
    tr = _tr(_tool_row("m1", 1, "Traceback... not JSON at all", "c1"))
    assert "ok" not in tr["payload"], tr["payload"]


def test_history_arm_null_content_omits_ok():
    tr = _tr(_tool_row("m1n", 2, None, "c1n"))
    assert "ok" not in tr["payload"], tr["payload"]


def test_history_arm_parseable_dict_keeps_bool_ok():
    tr = _tr(_tool_row("m2", 3, json.dumps({"success": True}), "c2"))
    assert tr["payload"]["ok"] is True         # byte-identical to old law
    tr = _tr(_tool_row("m3", 4, json.dumps({"success": False}), "c3"))
    assert tr["payload"]["ok"] is False        # failure marker unchanged


def test_history_arm_plain_string_content_keeps_true():
    # readable NON-JSON-marked legacy rows: a plain string content that
    # PARSES as JSON (quoted string) has no failure marker == True, kept.
    tr = _tr(_tool_row("m35", 5, json.dumps("done ok"), "c35"))
    assert tr["payload"]["ok"] is True


def test_history_arm_unlinked_still_false():
    # linkage claim != content claim: result row with no tool_call_id keeps
    # ok=False verbatim (R3 docstring law, untouched by this knife).
    tr = _tr(_tool_row("m4", 6, json.dumps({"success": True}), None))
    assert tr["payload"]["ok"] is False


def _mk_mapper():
    return CollectorMapper(CollectorConfig(profile="default", tier="full"))


def test_live_arm_silent_status_omits_ok():
    m = _mk_mapper()
    base = dict(session_id="s", tool_name="terminal",
                result="did whatever", tool_call_id="k1")
    for n, (status, want) in enumerate(
            ((None, "absent"), ("blocked", "absent"), ("cancelled", "absent"),
             ("weird", "absent"), ("ok", True), ("error", False))):
        evs = m.map_hook("post_tool_call", **{**base, "status": status})
        p = [e for e in evs if e["kind"] == "tool_result"][0]["payload"]
        if want == "absent":
            assert "ok" not in p, (status, p)
        else:
            assert p.get("ok") is want, (status, p)


def test_read_side_carrier_absence_is_honest():
    # read side needs NO new code: _occurrence_carriers gates on
    # `payload.get("ok") is not None` (steps.py:606) and twin-success is
    # already tri-state — this leg KEEPS that property pinned.
    from argus import steps
    ev = {"event_id": "x1", "kind": "tool_result", "seq": 1,
          "occurred_at": "2026-01-10T10:00:00",
          "payload": {"name": "terminal", "text_excerpt": "boom"},
          "trace": {}, "source": {}}
    carriers = steps._occurrence_carriers(ev, None, {})
    assert all(c[0] != "ok" for c in carriers), carriers

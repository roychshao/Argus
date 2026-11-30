"""v0.0.1.1 ACCEPTANCE E2E: a real-FORMAT superpowers home plays end-to-end.

Headline proof of the whole v0.0.1.1 bet: a home built ONLY in the VERIFIED
real persistence format (state.db sessions+messages; hermes main
git.14c58b5, 2026-11-30 probe — plan header "Verified format facts") flows
through sources -> superpowers adapter -> plugin_api router -> the shipped
dashboard bundle and lands in the DOM at 420px as:

  * a teal `superpowers` methodology badge (NOT the `unrecognized` fallback),
    detected ONLY via the marker riding INSIDE the skill_view call's JSON
    arguments: no other slot in this fixture carries a `superpowers:` token
    (child goals are marker-free, delegate summaries are marker-free), so
    the badge can only render through the v0.0.1.1 ToolCall.args scan path,
  * a `plan_task` row and a `review` row — the two delegate children, each
    linked ONLY via the parent_session_id FK (+ goal-text evidence).

Second test: the carried drawer-heading fix — a 503-call worker must read
"Tools (503)" + "+3 more" (tools_total), not the 500-capped list length.

Screenshots: like test_frontend_render.py, runs write to the pytest tmp dir
so reruns never dirty tracked evidence. The committed acceptance shot
docs/evidence/v011-pipeline.png is (re)captured by running THIS test once
with ARGUS_EVIDENCE_PATH=docs/evidence/v011-pipeline.png set.

Skips (with a loud reason) if chromium, vendored React, or playwright is
unavailable in this environment.
"""

import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

import test_frontend_render as tfr  # noqa: E402  (Server + playwright helpers)

pytestmark = pytest.mark.skipif(
    not (tfr.CHROMIUM and tfr.REACT.is_file()),
    reason="e2e skipped: "
    + ("no chromium binary" if not tfr.CHROMIUM else "")
    + (" and" if not tfr.CHROMIUM and not tfr.REACT.is_file() else "")
    + (" no vendored React (tests/harness/react.min.js)" if not tfr.REACT.is_file() else ""),
)

PLAN_GOAL = "Task 1: implement the real-format sources reader (pure functions only)"
# Marker-free on purpose: 'review'/'VERDICT' keep it classified kind=review
# (argus/adapters/superpowers.py _REVIEW_RE) without carrying a
# `superpowers:` token — the ONLY marker in this fixture rides in the
# skill_view call args below.
REVIEW_GOAL = ("Review the reader diff in dashboard/plugin_api.py as a "
               "reviewer subagent and file a VERDICT:")


def _superpowers_sessions(c):
    """One top-level run: skill_view with the marker ONLY in the call args
    (verified real placement), then ONE delegate_task launching the two
    children below; children are source='subagent' rows under the FK."""
    return [
        {
            "id": "sp-root",
            "started_at": "2026-01-15T09:00:00",
            "ended_at": "2026-01-15T09:03:00",
            "end_reason": "cli_close",
            "model": "gpt-root",
            "messages": [
                c.user("Run the Argus v0.0.1.1 plan with subagents"),
                # Marker lives in the ARGUMENTS JSON; the result payload
                # deliberately carries no 'superpowers:' string so detection
                # can only succeed via ToolCall.args (the v0.0.1.1 gain).
                c.assistant(calls=[c.call(
                    "skill_view",
                    arguments={"name": "superpowers:subagent-driven-development"},
                    result={"success": True,
                            "instructions": "plan + parallel subagents"})],
                    ts="2026-01-15T09:00:10"),
                c.assistant(calls=[c.delegate_call(
                    [PLAN_GOAL, REVIEW_GOAL],
                    [{"status": "completed", "summary": "reader reconciled, tests green",
                      "model": "gpt-plan"},
                     {"status": "completed", "summary": "VERDICT: approved",
                      "model": "gpt-review"}])],
                    ts="2026-01-15T09:00:30"),
                c.assistant("plan executed and reviewed", ts="2026-01-15T09:03:00"),
            ],
        },
        {
            "id": "20260115_090031_plan",
            "parent": "sp-root",
            "started_at": "2026-01-15T09:00:31",
            "ended_at": "2026-01-15T09:02:00",
            "end_reason": "agent_close",
            "model": "gpt-plan",
            "messages": [
                c.user(PLAN_GOAL),
                c.assistant(calls=[
                    c.call("read_file", arguments={"path": "argus/sources.py"},
                           result={"ok": True}),
                    c.call("write_file", arguments={"path": "argus/sources.py"},
                           result={"ok": True})],
                    ts="2026-01-15T09:01:00"),
                c.assistant("reader done, tests green", ts="2026-01-15T09:02:00"),
            ],
        },
        {
            "id": "20260115_090032_review",
            "parent": "sp-root",
            "started_at": "2026-01-15T09:00:32",
            "ended_at": "2026-01-15T09:02:30",
            "end_reason": "agent_close",
            "model": "gpt-review",
            "messages": [
                c.user(REVIEW_GOAL),
                c.assistant(calls=[c.call(
                    "read_file", arguments={"path": "dashboard/plugin_api.py"},
                    result={"ok": True})], ts="2026-01-15T09:01:30"),
                c.assistant("VERDICT: approved", ts="2026-01-15T09:02:30"),
            ],
        },
    ]


def test_real_format_superpowers_home_renders_pipeline(tmp_path):
    """Headline acceptance: real-format home -> superpowers badge +
    plan_task row + review row, at a 420px viewport."""
    c = tfr._conftest()
    home = tfr._build_home(tmp_path, sessions=_superpowers_sessions(c))
    s = tfr.Server(home)
    try:
        with tfr._playwright_page(s) as page:
            page.goto(s.url("/harness/index.html"))
            page.wait_for_selector(".argus-row")

            # no uncaught page errors anywhere on the journey
            assert page.locator("[data-harness-error]").count() == 0

            # badge: detected from marker-in-ARGS alone (fixture scrubbed
            # of every other superpowers: token; unit-level pin:
            # tests/test_superpowers_adapter.py::test_marker_only_in_skill_view_args_is_detected).
            # Must NOT be 'unrecognized'.
            badge = page.locator(".argus-badge--teal")
            assert badge.count() == 1, "teal methodology badge missing"
            assert badge.inner_text().strip() == "superpowers"
            body = page.locator("body").inner_text()
            assert "unrecognized" not in body, "run fell through to the fallback"

            # rows: main + the two FK-linked delegate children
            assert page.locator(".argus-row").count() == 3
            assert page.locator(".argus-kind--plan_task").count() == 1
            assert page.locator(".argus-kind--review").count() == 1

            # stage names are the goal's first 60 chars (adapter contract)
            assert PLAN_GOAL[:60] in body
            assert REVIEW_GOAL[:60] in body

            # statuses: completed results over non-empty transcripts -> done
            rows = page.locator(".argus-row")
            for i in (1, 2):
                assert "\u2705" in rows.nth(i).inner_text()

            # drawer on the review child: goal + VERDICT summary + tools list
            page.locator(".argus-kind--review").first.click()
            page.wait_for_selector(".argus-drawer")
            drawer = page.locator(".argus-drawer").inner_text()
            drawer_up = drawer.upper()  # CSS uppercases the h4 heading
            assert "VERDICT: APPROVED" in drawer_up          # final summary
            assert REVIEW_GOAL[:60].upper() in drawer_up     # goal (500-char excerpt)
            assert "TOOLS (1)" in drawer_up                  # child's real tool count

            # committed-when-requested acceptance screenshot at 420px
            shot = tmp_path / "v011-pipeline.png"
            page.screenshot(path=str(shot))
            assert shot.is_file()
            print("v011-pipeline stddev: %.1f" % tfr._pixel_sane(shot))
            ev = os.environ.get("ARGUS_EVIDENCE_PATH")
            if ev:
                Path(ev).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(shot, ev)
                print("evidence written to", ev)
    finally:
        s.stop()


def test_drawer_heading_prints_tools_total_not_capped_length(tmp_path):
    """Carried v0.0.1 fix, REAL-BROWSER check: a worker with 503 calls is
    capped to a 500-item tools list + tools_total=503 server-side; the drawer
    must read 'Tools (503)' with a '+3 more' tail, never 'Tools (500)'."""
    c = tfr._conftest()
    calls = [c.call("read_file", arguments={"path": "f%d.py" % i})
             for i in range(503)]  # no result rows: cap behaviour only
    sessions = [{
        "id": "cap500",
        "started_at": "2026-01-16T00:00:00",
        "ended_at": "2026-01-16T00:01:00",
        "end_reason": "cli_close",
        "messages": [c.user("stress the tool cap"),
                     c.assistant(calls=calls, ts="2026-01-16T00:00:30"),
                     c.assistant("done", ts="2026-01-16T00:01:00")],
    }]
    home = tfr._build_home(tmp_path, sessions=sessions)
    s = tfr.Server(home)
    try:
        with tfr._playwright_page(s) as page:
            page.goto(s.url("/harness/index.html?drawer=main"))
            page.wait_for_selector(".argus-drawer")
            assert page.locator(".argus-drawer").count() == 1
            drawer = page.locator(".argus-drawer")
            # CSS uppercases the h4; match case-insensitively.
            assert "TOOLS (503)" in drawer.inner_text().upper(), (
                "heading printed the capped list length, not tools_total")
            assert drawer.locator(".argus-more").inner_text() == "+3 more"
            assert drawer.locator(".argus-tools li").count() == 500
            assert page.locator("[data-harness-error]").count() == 0
    finally:
        s.stop()

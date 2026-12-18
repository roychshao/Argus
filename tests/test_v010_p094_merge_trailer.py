"""P-094 pin — house settlement merges must carry the Co-authored-by trailer.

Pure string test over ``scripts/settle_merge.sh`` (no git execution, zero
backend behaviour). Origin: final-review-B §3 MINOR-1 — SDD knife settlement
merges landed as plain ``git merge --no-ff`` without the house trailer,
while direct commits complied. The 30 trailer-less merges already in tagged
(or cascading) ancestry are recorded in docs/evidence/v010-p094/inventory.txt
and are NEVER rewritten (tags pin the histories). This knife closes P-094
forward-looking: every future settlement merge runs the script — which pins
author identity per-command (`git -c`, never exported GIT_*) and composes the
merge message as ``<subject>\\n\\n<exact trailer>`` — and these two pins keep
the script itself honest.
"""

import os
import stat
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "settle_merge.sh"

TRAILER = "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"


def _script_text() -> str:
    if not SCRIPT.exists():
        pytest.skip("scripts/settle_merge.sh absent in this checkout")
    return SCRIPT.read_text(encoding="utf-8")


def test_settle_merge_script_ships_executable():
    assert SCRIPT.exists(), (
        "P-094 durable fix: scripts/settle_merge.sh must ship — settlement "
        "merges must not rely on remembering the -m trailer incantation"
    )
    # The exec bit is a POSIX-only filesystem attribute; Windows mode bits
    # don't carry S_IXUSR. Assert it only where it exists — the exists()
    # check above still runs on every platform (don't skip the whole test).
    if os.name == "posix":
        assert SCRIPT.stat().st_mode & stat.S_IXUSR, "settle_merge.sh must be executable"


def test_settle_merge_message_template_carries_author_flag_and_exact_trailer():
    text = _script_text()
    # (a) author identity pinned per-command, house style (Roy), never exported
    assert '-c "user.name=Roy"' in text, "author name must be pinned via git -c"
    assert '-c "user.email=roych.shao@gmail.com"' in text, "author email must be pinned via git -c"
    assert "export GIT_" not in text, "house law: no exported GIT_* author vars"
    # (b) the merge is a --no-ff settlement merge whose -m message ends with
    #     the exact trailer line, separated from the subject by a blank line
    assert "merge --no-ff" in text, "settlement merges stay --no-ff"
    assert f'TRAILER="{TRAILER}"' in text, "exact house trailer must be the message constant"
    assert '${message}\n\n${TRAILER}' in text, (
        "-m template must be '<message subject>' + blank line + exact trailer"
    )
    # (c) refuses a dirty tree (settlement happens only after the knife commits)
    assert "git status --porcelain" in text, "dirty-tree guard must exist"

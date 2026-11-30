"""Task 2: Argus home probe tests.

Run: python3 -m pytest (from repo root /workspace/artifacts/argus)
"""

import json
import sqlite3

from argus.probe import probe_home


def _make_synthetic_home(tmp_path):
    """A minimal fake Hermes home: state.db + one session jsonl with a delegate_task marker."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    db = tmp_path / "state.db"
    con = sqlite3.connect(db)
    # Placeholder schema; real schema is discovered at the (deferred) real-data checkpoint.
    con.execute(
        "CREATE TABLE sessions (id TEXT PRIMARY KEY, parent_id TEXT, created_at TEXT)"
    )
    con.commit()
    con.close()

    sess = tmp_path / "sessions"
    sess.mkdir()
    line = {"role": "gpt", "content": "hi", "tool_calls": ["delegate_task"]}
    (sess / "20260101_x.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")
    return tmp_path


def test_probe_synthetic_home(tmp_path):
    home = _make_synthetic_home(tmp_path)
    payload = probe_home(home)

    assert payload["errors"] == []

    # state.db discovered read-only
    assert payload["state_db"]["exists"] is True
    assert "sessions" in payload["state_db"]["tables"]
    assert "parent_id" in payload["state_db"]["sessions_columns"]

    # session files listed with line counts and delegate markers
    names = [f["name"] for f in payload["session_files"]]
    assert "20260101_x.jsonl" in names
    sf = payload["session_files"][0]
    assert sf["lines"] == 1
    assert sf["delegate_markers"] >= 1
    assert "role" in sf["sample_gpt_turn_keys"]


def test_probe_home_path_with_space(tmp_path):
    # regression: sqlite URI must be percent-encoded (as_uri), not f-string concatenated
    home = _make_synthetic_home(tmp_path / "hermes home")
    payload = probe_home(home)
    assert payload["state_db"]["exists"] is True
    assert payload["errors"] == []


def test_probe_missing_state_db_skips_gracefully(tmp_path):
    sessions = tmp_path / "sessions"
    sessions.mkdir()
    payload = probe_home(tmp_path)
    assert payload["state_db"]["exists"] is False
    assert payload["session_files"] == []
    assert payload["errors"] == []  # absent db is expected, not an error


def test_probe_nonexistent_home_does_not_raise(tmp_path):
    payload = probe_home(tmp_path / "nope")
    assert payload["state_db"]["exists"] is False
    assert payload["session_files"] == []
    assert any("nope" in e for e in payload["errors"])

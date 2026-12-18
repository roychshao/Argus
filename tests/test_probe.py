"""Task 2: Argus home probe tests.

Run: python3 -m pytest (from repo root /workspace/artifacts/argus)
"""

import json
import sqlite3

from argus.probe import main, probe_home


def _make_synthetic_home(tmp_path):
    """Task 2's canonical minimal probe home, kept INLINE: test_probe tests the
    probe tool's jsonl SURVEY ability (sessions/*.jsonl may still exist as
    legacy/pending-cache files); the sources reader itself is DB-only since
    v0.0.1.1 and the old shared make_home builder is retired."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(tmp_path / "state.db")
    con.execute("CREATE TABLE sessions (id TEXT PRIMARY KEY, parent_id TEXT, created_at TEXT)")
    con.commit()
    con.close()
    sess = tmp_path / "sessions"
    sess.mkdir()
    line = {"role": "gpt", "content": "hi", "tool_calls": ["delegate_task"]}
    (sess / "20260101_x.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")
    return tmp_path


def test_default_home_empty_env_falls_back(monkeypatch):
    # Final-review wave 6: an empty HERMES_HOME behaves like unset (the
    # `or` form plugin_api._home already used).
    from pathlib import Path
    from argus.probe import default_home
    monkeypatch.setenv("HERMES_HOME", "")
    assert default_home() == Path.home() / ".hermes"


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
    # F6: the declaration-health section is env-resolved and independent of
    # the hermes home, so it rides EVERY return path (even home-not-found).
    assert "declaration_health" in payload


def test_probe_wal_db_never_modifies_db_file(tmp_path):
    # Documented read-only boundary: sqlite may CREATE -wal/-shm sidecars when
    # reading a WAL-mode db whose sidecars are absent, but the .db itself must
    # be untouched (size + mtime unchanged). See probe.py module docstring.
    db = tmp_path / "state.db"
    con = sqlite3.connect(db)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute(
        "CREATE TABLE sessions (id TEXT PRIMARY KEY, parent_id TEXT, created_at TEXT)"
    )
    con.commit()
    con.close()
    for sidecar in (db.with_name("state.db-wal"), db.with_name("state.db-shm")):
        sidecar.unlink(missing_ok=True)  # simulate a sidecar-less WAL db
    before = db.stat()
    payload = probe_home(tmp_path)
    after = db.stat()
    assert payload["state_db"]["exists"] is True
    assert (after.st_size, after.st_mtime_ns) == (before.st_size, before.st_mtime_ns)


# ---- F6: declaration-health survey (argus store + profiles dir) -------------
# The collector's deferred-bind state (_pending_bind) is IN-MEMORY, so the
# probe derives the same facts from the on-disk store: a run that minted
# (has canonical events) but never bound (no run_profile_bind row) IS the F1
# deferred state; the minting tool_call's args_excerpt is the only on-disk
# trace of the deferred import path.


def _isolate_argus_env(monkeypatch, tmp_path):
    """Pin ARGUS_DB/ARGUS_DATA under tmp_path so the survey never reads the
    real ~/.argus (the store there may hold real runs)."""
    data = tmp_path / "argus-home"
    monkeypatch.setenv("ARGUS_DATA", str(data))
    monkeypatch.setenv("ARGUS_DB", str(data / "argus.db"))
    return data / "argus.db", data


def _make_argus_store(db_path, wal=False):
    """Minimal argus store matching the storage DDL subset the probe reads."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    if wal:
        con.execute("PRAGMA journal_mode=WAL")
    con.execute(
        "CREATE TABLE canonical (event_id TEXT PRIMARY KEY, run_id TEXT "
        "NOT NULL, seq INTEGER NOT NULL, occurred_at TEXT NOT NULL, "
        "kind TEXT NOT NULL, event TEXT NOT NULL)")
    con.execute(
        "CREATE TABLE run_profile_bind (run_id TEXT PRIMARY KEY, "
        "profile_id TEXT NOT NULL)")
    con.commit()
    return con


def _put_event(con, run_id, seq, kind, occurred_at, payload):
    """Insert one canonical event in the REAL stored shape (event column =
    the full event JSON, payload nested — verified against the live store)."""
    ev = {"event_id": f"{run_id}-{kind}-{seq}", "kind": kind, "seq": seq,
          "occurred_at": occurred_at, "trace": {"run_id": run_id},
          "payload": payload}
    con.execute(
        "INSERT INTO canonical (event_id, run_id, seq, occurred_at, kind, "
        "event) VALUES (?, ?, ?, ?, ?, ?)",
        (ev["event_id"], run_id, seq, occurred_at, kind, json.dumps(ev)))


def test_declaration_health_counts_minted_unbound_runs(tmp_path, monkeypatch):
    db, _ = _isolate_argus_env(monkeypatch, tmp_path)
    con = _make_argus_store(db)
    # run A: minted AND bound -> healthy.
    _put_event(con, "runA", 1, "run_started", "2026-12-18T03:00:00Z",
               {"title": None, "model": None})
    con.execute("INSERT INTO run_profile_bind (run_id, profile_id) "
                "VALUES ('runA', 'profile-a')")
    # run B: minted, bind DEFERRED (the F1 state — no bind row).
    _put_event(con, "runB", 1, "run_started", "2026-12-18T03:01:00Z",
               {"title": None, "model": None})
    con.commit()
    con.close()

    dh = probe_home(_make_synthetic_home(tmp_path / "hh"))["declaration_health"]
    assert dh["store_exists"] is True
    assert dh["store_path"] == str(db)
    assert dh["minted_unbound_runs"] == 1
    assert dh["unbound_run_ids"] == ["runB"]


def test_declaration_health_derives_last_deferred_bind_path(tmp_path, monkeypatch):
    db, _ = _isolate_argus_env(monkeypatch, tmp_path)
    con = _make_argus_store(db)
    # Two unbound runs: the LAST one (newest) must win, and the path comes
    # from the minting tool_call's args_excerpt — a quoted path with a space
    # (the F3 regression form). The excerpt is stored in the collector's real
    # form: str(args) = a Python-repr string. Verbatim extraction: whatever
    # token is stored is what the probe reports.
    _put_event(con, "runOld", 2, "tool_call", "2026-12-18T03:00:00Z",
               {"name": "terminal",
                "args_excerpt": str({"command": "argus import-profile /old/x.toml"})})
    quoted = 'argus import-profile "C:/My Docs/broken.toml"'
    _put_event(con, "runNew", 1, "run_started", "2026-12-18T03:05:00Z",
               {"title": None, "model": None})
    _put_event(con, "runNew", 2, "tool_call", "2026-12-18T03:05:01Z",
               {"name": "terminal", "args_excerpt": str({"command": quoted})})
    con.commit()
    con.close()

    dh = probe_home(_make_synthetic_home(tmp_path / "hh"))["declaration_health"]
    assert dh["last_deferred_bind_path"] == "C:/My Docs/broken.toml"


def test_declaration_health_derives_bare_deferred_bind_path(tmp_path, monkeypatch):
    db, _ = _isolate_argus_env(monkeypatch, tmp_path)
    con = _make_argus_store(db)
    _put_event(con, "runBare", 2, "tool_call", "2026-12-18T03:00:00Z",
               {"name": "terminal",
                "args_excerpt": "argus import-profile /home/roy/p.toml"})
    con.commit()
    con.close()

    dh = probe_home(_make_synthetic_home(tmp_path / "hh"))["declaration_health"]
    assert dh["last_deferred_bind_path"] == "/home/roy/p.toml"


def test_declaration_health_counts_profile_files(tmp_path, monkeypatch):
    _, data = _isolate_argus_env(monkeypatch, tmp_path)
    profiles = data / "profiles"
    profiles.mkdir(parents=True)
    (profiles / "a.toml").write_text("[meta]\nid = 'a'\n", encoding="utf-8")
    (profiles / "b.toml").write_text("[meta]\nid = 'b'\n", encoding="utf-8")
    (profiles / "notes.md").write_text("not a profile", encoding="utf-8")

    dh = probe_home(_make_synthetic_home(tmp_path / "hh"))["declaration_health"]
    assert dh["profiles_dir"] == str(profiles)
    assert dh["profiles_dir_exists"] is True
    assert dh["profile_files"] == 2


def test_declaration_health_missing_profiles_dir(tmp_path, monkeypatch):
    _isolate_argus_env(monkeypatch, tmp_path)  # data dir never created

    dh = probe_home(_make_synthetic_home(tmp_path / "hh"))["declaration_health"]
    assert dh["profiles_dir_exists"] is False
    assert dh["profile_files"] == 0


def test_declaration_health_absent_store_not_created(tmp_path, monkeypatch):
    db, _ = _isolate_argus_env(monkeypatch, tmp_path)  # no store built

    payload = probe_home(_make_synthetic_home(tmp_path / "hh"))
    dh = payload["declaration_health"]
    assert dh["store_exists"] is False
    assert dh["minted_unbound_runs"] == 0
    assert dh["unbound_run_ids"] == []
    assert dh["last_deferred_bind_path"] is None
    assert payload["errors"] == []  # absent store is a normal state
    assert not db.exists()  # read-only: an absent store is NEVER created


def test_declaration_health_never_modifies_store(tmp_path, monkeypatch):
    # The probe's read-only hard rule extends to the argus store: the .db
    # bytes must be untouched even for a WAL-mode db without sidecars.
    db, _ = _isolate_argus_env(monkeypatch, tmp_path)
    con = _make_argus_store(db, wal=True)
    _put_event(con, "runB", 1, "run_started", "2026-12-18T03:01:00Z",
               {"title": None, "model": None})
    con.commit()
    con.close()
    for sidecar in (db.with_name("argus.db-wal"), db.with_name("argus.db-shm")):
        sidecar.unlink(missing_ok=True)  # simulate a sidecar-less WAL db
    before = db.stat()

    probe_home(_make_synthetic_home(tmp_path / "hh"))
    after = db.stat()
    assert (after.st_size, after.st_mtime_ns) == (before.st_size, before.st_mtime_ns)


def test_main_prints_declaration_health(tmp_path, monkeypatch, capsys):
    db, data = _isolate_argus_env(monkeypatch, tmp_path)
    con = _make_argus_store(db)
    _put_event(con, "runB", 2, "tool_call", "2026-12-18T03:00:00Z",
               {"name": "terminal",
                "args_excerpt": "argus import-profile /home/roy/p.toml"})
    con.commit()
    con.close()
    (data / "profiles").mkdir(parents=True)
    (data / "profiles" / "a.toml").write_text("[meta]\nid = 'a'\n",
                                              encoding="utf-8")

    rc = main([str(tmp_path / "hh")])
    out = capsys.readouterr().out
    assert rc == 0
    assert "declaration:" in out
    assert "minted_unbound=1" in out
    assert "files=1" in out
    assert "/home/roy/p.toml" in out

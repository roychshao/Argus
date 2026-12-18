"""Collector drop-observability + .exe import-grammar tests (item #9).

The installer's "empty dashboard" trap had three silent layers. These pin the
two CODE fixes (the README/troubleshooting fix is docs-only):

  * Fix A — a session with NO declared run still drops its events (iron law,
    unchanged), but the drop is now OBSERVABLE: `dropped_no_run` counts every
    drop, `status()` exposes it, and the gateway log gets ONE INFO line per
    session (never per event — zero spam) telling the operator how to fix it.
  * Fix B — `_IMPORT_PROFILE_RE` tolerates the Windows console-script suffix
    (`.exe`): `argus.exe import-profile x.toml` / `python.exe -m ...` /
    `.venv\\Scripts\\argus.exe ...` now match. A bare-argus-only regex silently
    missed them, so the run was never declared. Bare forms still match.

The double-escape hardening the proposal floated is deliberately NOT here:
Roy verified (hermes_cli/plugins.py:1328 passes hook args as a dict; Win32
folds consecutive backslashes in drive-letter paths, so a doubled-backslash
token still opens the right file) that `open()` is unaffected — a non-issue,
not implemented, not flagged upstream.
"""
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.config import CollectorConfig
from collector.hermes.entry import Collector
from collector.hermes.mapper import CollectorMapper, _IMPORT_PROFILE_RE

_MIN_PROFILE = '[meta]\nid = "prof-1"\nname = "P"\n'


# --- Fix B: the import grammar tolerates the .exe suffix --------------------


def test_import_regex_tolerates_exe_suffix():
    """Windows venv invocations must match (the bare-argus regex missed them)."""
    forms = (
        "argus import-profile x.toml",
        "argus.exe import-profile x.toml",
        r"C:\venv\Scripts\argus.exe import-profile x.toml",
        "python -m argus.backend.profile_files x.toml",
        "python.exe -m argus.backend.profile_files x.toml",
        "argus x.toml",
        "argus.exe x.toml",
    )
    for cmd in forms:
        assert _IMPORT_PROFILE_RE.search(cmd), cmd


# --- F3: quoted paths + flag-order grammars ---------------------------------


def test_import_regex_captures_quoted_paths():
    r"""F3/RC3: a profile path wrapped in quotes (double OR single) — possibly
    containing spaces — must still be captured. The old bare-only capture
    `[^\s\"']+` excluded quotes, so `argus import-profile "my prof.toml"`
    silently missed and never declared the run."""
    cases = (
        ('argus import-profile "my prof.toml"', "my prof.toml"),
        ("argus import-profile 'single.toml'", "single.toml"),
        ('argus import-profile "C:\\Users\\roych\\a b.toml"',
         "C:\\Users\\roych\\a b.toml"),
    )
    for cmd, want in cases:
        m = _IMPORT_PROFILE_RE.search(cmd)
        assert m, cmd
        assert _import_path(m) == want, cmd


def test_import_regex_tolerates_flags_before_import_profile():
    """F3/RC3: flags between the binary and `import-profile` (e.g.
    `argus --data-dir X import-profile Y.toml`, or a bare `--verbose`) must
    still match — the command head used to require `import-profile` directly
    after `argus`."""
    cmds = (
        "argus --data-dir /x import-profile prof.toml",
        "argus --data-dir=/x import-profile prof.toml",
        "argus --verbose import-profile prof.toml",
        "argus --no-color --data-dir /x import-profile prof.toml",
    )
    for cmd in cmds:
        m = _IMPORT_PROFILE_RE.search(cmd)
        assert m, cmd
        assert _import_path(m) == "prof.toml", cmd


def _import_path(m):
    """The captured profile path from an _IMPORT_PROFILE_RE match — the first
    non-None alternation group (double-quoted | single-quoted | bare)."""
    return next((g for g in m.groups() if g is not None), None)


def test_exe_form_declares_run(tmp_path):
    """Behavioral: `argus.exe import-profile <valid.toml>` declares the run
    (so subsequent events record instead of dropping) — end to end."""
    p = tmp_path / "prof-1.toml"
    p.write_text(_MIN_PROFILE)
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                args=f"argus.exe import-profile {p}")
    assert m.run_id_for("s") is not None  # run declared -> not dropped


# --- Fix A: drops for an undeclared session are observable ------------------


def test_undeclared_session_drops_counted_warned_once(caplog):
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="ghost", model="gpt")
    with caplog.at_level(logging.INFO, logger="argus.collector"):
        for _ in range(3):
            m.map_hook("pre_tool_call", session_id="ghost",
                       tool_name="terminal", args="ls")
    assert m.dropped_no_run >= 3  # every drop counted
    warns = [r.getMessage() for r in caplog.records
             if "has NO declared run" in r.getMessage()]
    assert len(warns) == 1  # ONE line per session, never per event
    assert "ghost" in warns[0]
    assert "import-profile" in warns[0]  # tells the operator how to fix it


def test_drop_warning_is_once_per_session_not_global(caplog):
    """Two DIFFERENT undeclared sessions each get their own single warning."""
    m = CollectorMapper(CollectorConfig())
    for sid in ("a", "b"):
        m.map_hook("on_session_start", session_id=sid, model="gpt")
    with caplog.at_level(logging.INFO, logger="argus.collector"):
        m.map_hook("pre_tool_call", session_id="a", tool_name="terminal", args="ls")
        m.map_hook("pre_tool_call", session_id="a", tool_name="terminal", args="pwd")
        m.map_hook("pre_tool_call", session_id="b", tool_name="terminal", args="ls")
    warns = [r.getMessage() for r in caplog.records
             if "has NO declared run" in r.getMessage()]
    assert len(warns) == 2  # one per session (a, b), not one per event


def test_status_exposes_dropped_no_run():
    col = Collector(CollectorConfig())
    st = col.status()
    assert "dropped_no_run" in st
    assert st["dropped_no_run"] == 0
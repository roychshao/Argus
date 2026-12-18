"""Run-declaration root fix — F1: mint decoupled from read (no fabrication).

The 11:14 failure Roy hit: the agent ran ``argus import-profile <path>`` but the
path was UNREADABLE (an MSYS ``/c/...`` arg on Windows), so the collector minted
NO run and silently dropped every event — the dashboard stayed empty with zero
signal, and the agent had no way to know the declaration failed.

F1 ruling: the run is declared on the GRAMMAR MATCH (the session DID run the
command — that is the only honest evidence a run exists), while ``profile_bound``
(the bind) is emitted only when a REAL read succeeds. Iron law preserved:
no grammar match -> no run; no successful read -> no profile_id -> no bind.
An unbound (minted but never bound) run stays hidden from the full-mask list,
so a prose-mentioned import can never fabricate a visible dashboard entry.
"""
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.config import CollectorConfig
from collector.hermes.mapper import CollectorMapper

_MIN_PROFILE = '[meta]\nid = "prof-1"\nname = "P"\n'


# --- F1 core: grammar match on an unreadable path still declares the run -----


def test_grammar_match_unreadable_path_mints_run_without_binding():
    """Iron-law no-fabrication: the import grammar matches but NO candidate
    path is readable -> the run is STILL minted (the session ran the command,
    so its events must flow, not drop) but profile_bound is NEVER emitted
    (no real read -> no profile_id -> no bind)."""
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    # An absolute path that matches the grammar but does not exist anywhere.
    events = m.map_hook(
        "pre_tool_call", session_id="s", tool_name="terminal",
        args="argus import-profile /no/such/dir/ghost-profile.toml")

    # The run is minted on the grammar match (even though the read failed).
    assert m.run_id_for("s") is not None
    # Events FLOW (the iron law no longer drops a session that ran the import).
    assert m.dropped_no_run == 0
    kinds = [e["kind"] for e in events]
    assert "run_started" in kinds
    assert "tool_call" in kinds
    # No bind: the read never succeeded -> no profile_id -> no profile_bound.
    assert "profile_bound" not in kinds


def test_readable_path_still_mints_and_binds():
    """Regression guard: the happy path is unchanged — a readable profile
    mints the run AND emits profile_bound with the real meta.id."""
    prof = Path(__file__).parent / "_tmp_f1_readable.toml"
    prof.write_text(_MIN_PROFILE, encoding="utf-8")
    try:
        m = CollectorMapper(CollectorConfig())
        m.map_hook("on_session_start", session_id="s", model="gpt")
        events = m.map_hook("pre_tool_call", session_id="s",
                            tool_name="terminal",
                            args=f"argus import-profile {prof}")
        assert m.run_id_for("s") is not None
        bound = [e for e in events if e["kind"] == "profile_bound"]
        assert len(bound) == 1
        assert bound[0]["payload"]["profile_id"] == "prof-1"
    finally:
        prof.unlink(missing_ok=True)


def test_deferred_bind_self_heals_when_profile_becomes_readable(tmp_path):
    """F1 deferred self-heal: the import grammar matched but the profile was
    UNREADABLE at that moment, so the run was minted with the bind DEFERRED.
    Once the file becomes readable, a LATER tool_call re-attempts the read and
    emits the profile_bound (real profile_id) — the run self-heals into a bound,
    visible run without the agent doing anything. The bind is emitted exactly
    once (the pending entry is cleared after it fires)."""
    prof = tmp_path / "late.toml"
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    # (1) profile does not exist yet -> run minted, bind deferred.
    evs1 = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                      args=f"argus import-profile {prof}")
    assert m.run_id_for("s") is not None
    assert "profile_bound" not in [e["kind"] for e in evs1]
    # (2) the file becomes readable.
    prof.write_text(_MIN_PROFILE, encoding="utf-8")
    # (3) a later, unrelated tool_call re-attempts the deferred bind.
    evs2 = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                      args="echo hello")
    kinds2 = [e["kind"] for e in evs2]
    assert "profile_bound" in kinds2
    bound = next(e for e in evs2 if e["kind"] == "profile_bound")
    assert bound["payload"]["profile_id"] == "prof-1"
    # the deferred bind fired once and is cleared (no repeat emission).
    evs3 = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                      args="echo again")
    assert "profile_bound" not in [e["kind"] for e in evs3]


def test_deferred_bind_warns_once_per_session(caplog):
    """F4 observability: when the import grammar matches but the profile is
    UNREADABLE, the run is still minted (events flow) and the bind deferred —
    and the gateway log gets exactly ONE INFO line per session saying WHY the
    run is unbound. The old bare `except` swallowed this silently (RC4). The
    self-heal re-attempts on later tool_calls must NOT re-warn (zero spam)."""
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    with caplog.at_level(logging.INFO, logger="argus.collector"):
        # grammar matches, profile unreadable -> mint + defer + warn ONCE
        m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                   args="argus import-profile /no/such/ghost.toml")
        # later tool_calls re-attempt the (still-unreadable) bind -> no re-warn
        m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                   args="echo hi")
        m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                   args="echo again")
    warns = [r.getMessage() for r in caplog.records
             if "could not be read" in r.getMessage()]
    assert len(warns) == 1  # once per session, not per self-heal re-attempt
    assert "/no/such/ghost.toml" in warns[0]  # names the path that failed


# --- Bug A: a quoted BINARY path must still match (false-negative fix) ------


def test_quoted_binary_import_mints_run():
    """Bug A (snake-game live failure, 2026-12-18): the agent ran the import
    with the BINARY wrapped in quotes (``"C:/.../argus.exe" import-profile
    x.toml``) — a full venv path it quoted out of caution. The grammar must
    match it (the session DID run the command) and mint the run; a quoted
    binary must NOT silently drop the declaration (the false-negative that
    left the dashboard empty with zero signal). The profile path here is
    unreadable, so the bind defers (no profile_bound) but the run + event
    stream exist."""
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    events = m.map_hook(
        "pre_tool_call", session_id="s", tool_name="terminal",
        args='"C:/Users/x/Argus/.venv/Scripts/argus.exe" import-profile snake.toml')
    assert m.run_id_for("s") is not None, "quoted binary must match + mint"
    kinds = [e["kind"] for e in events]
    assert "run_started" in kinds
    assert "profile_bound" not in kinds  # unreadable path -> bind defers


def test_json_escaped_quoted_binary_import_mints_run():
    """Bug A, JSON-escape form: the hook delivers a dict args stringified by
    ``_json_args``, so the binary's closing quote arrives as ``\\"``. The
    grammar must tolerate the backslash-escaped quote too."""
    import json
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    args = json.dumps({"command": '"C:/x/argus.exe" import-profile snake.toml'})
    events = m.map_hook("pre_tool_call", session_id="s",
                        tool_name="terminal", args=args)
    assert m.run_id_for("s") is not None, "JSON-escaped quoted binary must match + mint"
    assert "run_started" in [e["kind"] for e in events]


# --- Bug B: only command-carrying fields declare; prose fields never do -----
# The live ghost-run (2026-12-18): a `memory` tool call whose `old_text`
# QUOTED the import command minted a run + deferred its bind, misattributing
# the session's early events. _pre_tool_call must scan ONLY the fields that
# carry a command (command/code/...), never prose fields (content/old_text/
# new_string/...). Field-NAME shape, not a tool_name whitelist: runtime-
# agnostic, so a new/renamed command tool is auto-covered (a whitelist would
# silently miss it -> the Bug-A false-negative class).


def _declare(m, tool_name, args):
    return m.map_hook("pre_tool_call", session_id="s",
                      tool_name=tool_name, args=args)


def test_command_field_import_declares_run():
    """A real import in the terminal `command` field declares the run."""
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    events = _declare(m, "terminal",
                      {"command": "argus import-profile /no/such/ghost.toml"})
    assert m.run_id_for("s") is not None
    assert "run_started" in [e["kind"] for e in events]


def test_code_field_import_declares_run():
    """A real import inside execute_code's `code` field declares the run."""
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    events = _declare(m, "execute_code",
                      {"code": "subprocess.run('argus import-profile "
                               "/no/such/ghost.toml', shell=True)"})
    assert m.run_id_for("s") is not None
    assert "run_started" in [e["kind"] for e in events]


def test_memory_patch_prose_does_not_mint_run():
    """Bug B: a memory tool call whose old_text QUOTES the import command must
    NOT declare a run — the prose is not the session running the command. The
    ghost run would misattribute the session's early events (data integrity)."""
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    _declare(m, "memory", {"target": "memory",
                           "operations": [{"action": "patch",
                                          "old_text": "run `argus import-profile <x>.toml`"}]})
    assert m.run_id_for("s") is None, "memory prose must not mint a ghost run"


def test_write_file_content_prose_does_not_mint_run():
    """Bug B: write_file content quoting the import command must not declare."""
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    _declare(m, "write_file", {"path": "README.md",
                               "content": "Run `argus import-profile x.toml`."})
    assert m.run_id_for("s") is None


def test_patch_new_string_prose_does_not_mint_run():
    """Bug B: patch new_string quoting the import command must not declare."""
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    _declare(m, "patch", {"path": "a.py", "old_string": "x",
                          "new_string": "# argus import-profile y.toml"})
    assert m.run_id_for("s") is None

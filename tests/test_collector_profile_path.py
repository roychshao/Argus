"""Collector profile-path resolution — the session_cwd binding fix.

The argus-collector plugin runs in the GATEWAY process, but the client
agent's profile files live in the agent's SESSION workspace. A RELATIVE
``argus import-profile <path>`` arg must therefore resolve against the
agent session's cwd — hermes' public plugin API
``hermes_cli.plugin_session.session_cwd()`` ("the calling session's
recorded working directory ... never the gateway process's own cwd") —
NOT the gateway process cwd (which is a different directory entirely).

Laws under test:
  * absolute path  -> passes through untouched (gateway-cwd independent)
  * relative path  -> resolves against session_cwd(); binds when found
  * unresolvable relative path -> falls back to the raw arg so open()
    fails and the iron law DROPS the bind (no run, no profile_bound;
    a profile_id is never fabricated)
  * the session_cwd() reader degrades to "" when the hermes API is
    unavailable (standalone / non-gateway context) — never raises.
"""
import builtins
import logging
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes import mapper as mapper_mod
from collector.hermes.config import CollectorConfig
from collector.hermes.mapper import CollectorMapper


_PROFILE = '''\
[meta]
id = "relpath-prof"
name = "P"
'''


def _mk():
    return CollectorMapper(CollectorConfig())


def _start(m, sid="s"):
    m.map_hook("on_session_start", session_id=sid, model="gpt")


def _import(m, args, sid="s"):
    return m.map_hook("pre_tool_call", session_id=sid,
                      tool_name="terminal", args=args)


def _kinds(evs):
    return [e["kind"] for e in evs]


def _bound_id(evs):
    for e in evs:
        if e["kind"] == "profile_bound":
            return e["payload"].get("profile_id")
    return None


# ---------------------------------------------------------------- absolute
def test_absolute_path_binds(tmp_path):
    """An absolute import path binds regardless of any process cwd."""
    p = tmp_path / "abs.toml"
    p.write_text(_PROFILE)
    m = _mk()
    _start(m)
    evs = _import(m, f"argus import-profile {p}")
    assert "profile_bound" in _kinds(evs)
    assert _bound_id(evs) == "relpath-prof"
    assert "run_started" in _kinds(evs)
    assert m.run_id_for("s") is not None


# ---------------------------------------------------------------- relative
def test_relative_path_resolves_against_session_cwd(tmp_path, monkeypatch):
    """A relative import resolves against session_cwd() (agent workspace)."""
    (tmp_path / "rel.toml").write_text(_PROFILE)
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: str(tmp_path))
    m = _mk()
    _start(m)
    evs = _import(m, "argus import-profile rel.toml")
    assert "profile_bound" in _kinds(evs)
    assert _bound_id(evs) == "relpath-prof"
    assert m.run_id_for("s") is not None


def test_relative_path_wrong_session_cwd_still_mints_run_no_bind(tmp_path, monkeypatch):
    """F1: session_cwd() pointing elsewhere -> the relative arg does NOT
    resolve, so the read fails and NO bind is emitted — but the run IS still
    minted on the grammar match (the session ran the command), so its events
    flow instead of being silently dropped. This is the 11:14 bug fixed: an
    unresolvable path no longer blanks the whole session. Iron law preserved:
    no successful read -> no profile_id -> no profile_bound."""
    (tmp_path / "rel.toml").write_text(_PROFILE)
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: str(other))
    m = _mk()
    _start(m)
    evs = _import(m, "argus import-profile rel.toml")
    assert "profile_bound" not in _kinds(evs)
    # F1: the run is minted on the grammar match (events flow), bind deferred.
    assert m.run_id_for("s") is not None
    assert "run_started" in _kinds(evs)


def test_unresolvable_relative_path_still_mints_run_no_bind(tmp_path, monkeypatch):
    """F1: no session cwd at all -> raw arg -> open() fails -> NO bind, but the
    run IS still minted on the grammar match (events flow). Iron law preserved:
    a profile_id is never fabricated (no bind without a real read)."""
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: "")
    m = _mk()
    _start(m)
    evs = _import(m, "argus import-profile ghost.toml")
    assert "profile_bound" not in _kinds(evs)
    # F1: the run is minted on the grammar match (events flow), bind deferred.
    assert m.run_id_for("s") is not None
    assert "run_started" in _kinds(evs)


# ------------------------------------------- Bug C 5.2: the `cd` target
def test_cd_target_resolves_relative_import(tmp_path, monkeypatch):
    """Bug C 5.2: `cd <dir> && argus import-profile <relative.toml>` — the
    gateway can't see the client shell's cd, so the collector parses the cd
    target out of the command string + adds it to the candidate chain. The
    relative path resolves via the cd dir (NOT the session cwd) -> bind."""
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "rel.toml").write_text(_PROFILE)
    home = tmp_path / "home"
    home.mkdir()
    # session cwd = home (does NOT hold rel.toml) — only the cd target finds it
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: str(home))
    m = _mk()
    _start(m)
    evs = _import(m, f"cd {proj} && argus import-profile rel.toml")
    assert "profile_bound" in _kinds(evs), "the cd target must resolve the import"
    assert _bound_id(evs) == "relpath-prof"
    assert m.run_id_for("s") is not None


def test_cd_target_quoted_dir_resolves(tmp_path, monkeypatch):
    """A quoted `cd \"<dir>\"` (a Windows path with spaces) is parsed too."""
    proj = tmp_path / "my proj"
    proj.mkdir()
    (proj / "rel.toml").write_text(_PROFILE)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: str(home))
    m = _mk()
    _start(m)
    evs = _import(m, f'cd "{proj}" && argus import-profile rel.toml')
    assert "profile_bound" in _kinds(evs)
    assert _bound_id(evs) == "relpath-prof"


def test_no_cd_still_defers_when_unresolvable(tmp_path, monkeypatch):
    """Regression guard: WITHOUT a cd, an unresolvable relative path still
    mints + defers (the cd parsing must not change the no-cd behavior)."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: str(home))
    m = _mk()
    _start(m)
    evs = _import(m, "argus import-profile ghost.toml")
    assert "profile_bound" not in _kinds(evs)
    assert m.run_id_for("s") is not None


def test_win_path_helper_normalizes_msys():
    """The MSYS `/c/x` -> `C:/x` normalization used for the cd target."""
    assert mapper_mod._win_path("/c/Users/roych/proj") == "C:/Users/roych/proj"
    assert mapper_mod._win_path("/d/x") == "D:/x"
    assert mapper_mod._win_path("C:/already") == "C:/already"  # unchanged
    assert mapper_mod._win_path("/no-drive") == "/no-drive"   # unchanged


def test_defer_warning_names_session_cwd_and_candidates(tmp_path, monkeypatch,
                                                        caplog):
    """Bug C 5.3: the deferred-bind warning names the session cwd + the
    candidate paths it searched, so an operator with an empty dashboard can
    see WHY the run is unbound (a relative path resolving against the session
    cwd, not a `cd` in the command)."""
    home = tmp_path / "home"
    home.mkdir()

    # session cwd = home (does NOT hold ghost.toml) -> unresolvable -> defer
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: str(home))
    m = _mk()
    _start(m)
    with caplog.at_level(logging.INFO, logger="argus.collector"):
        _import(m, "argus import-profile ghost.toml")
    warns = [r.getMessage() for r in caplog.records
             if "could not be read" in r.getMessage()]
    assert len(warns) == 1
    msg = warns[0]
    assert str(home) in msg                              # names the session cwd
    # the searched chain includes the session-cwd join (not just the raw arg)
    assert os.path.join(str(home), "ghost.toml") in msg


# ---------------------------------------------------------------- helper
def test_session_cwd_helper_returns_empty_without_gateway(monkeypatch):
    """_session_cwd() degrades to "" when the hermes API is absent."""
    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "hermes_cli.plugin_session":
            raise ImportError("no gateway in this process")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    assert mapper_mod._session_cwd() == ""


def test_resolve_profile_path_unit_matrix(tmp_path, monkeypatch):
    """Direct unit matrix on _resolve_profile_path (no hook plumbing)."""
    (tmp_path / "here.toml").write_text(_PROFILE)
    m = _mk()
    # absolute passthrough
    assert m._resolve_profile_path("/etc/hostname") == "/etc/hostname"
    # relative + session_cwd hit
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: str(tmp_path))
    assert m._resolve_profile_path("here.toml") == str(tmp_path / "here.toml")
    # relative + session_cwd miss -> raw fallback
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: "/nope-xyz")
    assert m._resolve_profile_path("here.toml") == "here.toml"
    # empty session cwd -> raw fallback
    monkeypatch.setattr(mapper_mod, "_session_cwd", lambda: "")
    assert m._resolve_profile_path("here.toml") == "here.toml"


# ---------------------------------------------------------------- MSYS (F2)
def test_msys_drive_path_maps_to_native_drive_candidate():
    """F2/RC2: a git-bash MSYS path /c/Users/... must ALSO be tried as the
    native C:/Users/... form. Native open() mis-resolves the /c/... form on
    Windows (a leading slash resolves against the current drive root, yielding
    <cwd-drive>:\\c\\...), so the bind would be dropped even though the file
    exists. The candidate chain adds the mapped drive so the gateway can find
    the real file. The mapping is narrow (one letter then a slash) — a plain
    POSIX absolute path like /usr/... never gets a bogus mapping."""
    m = _mk()
    cands = m._profile_path_candidates("/c/Users/roych/projects/p.toml")
    assert cands[0] == "/c/Users/roych/projects/p.toml"   # raw tried first
    assert "C:/Users/roych/projects/p.toml" in cands       # MSYS-mapped form
    # another drive letter maps too
    assert "D:/x/p.toml" in m._profile_path_candidates("/d/x/p.toml")
    # a non-drive absolute path must NOT get a mapping
    assert m._profile_path_candidates("/usr/share/p.toml") == ["/usr/share/p.toml"]
    # a relative path gets no MSYS mapping (only the session-cwd join)
    assert m._profile_path_candidates("rel.toml") == ["rel.toml"]


def test_resolve_profile_path_picks_first_existing_candidate(monkeypatch):
    """The chain returns the first candidate that EXISTS — so an MSYS raw that
    misses but a mapped native that hits resolves to the native path (the read
    then succeeds instead of dropping the bind). This is the 11:14 repair."""
    m = _mk()
    existing = {"C:/x.toml"}  # only the mapped native form "exists"
    monkeypatch.setattr(mapper_mod.os.path, "isfile", lambda p: p in existing)
    assert m._resolve_profile_path("/c/x.toml") == "C:/x.toml"

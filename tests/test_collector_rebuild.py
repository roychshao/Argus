"""Collector rebuild tests — minimal live collector (Route B, 2026-12-12).

Validates the standalone plugin against the SURVIVING Argus contract:
mapper hook->event (every event must pass ``CanonicalEvent.from_dict`` iron
laws + the /ingest ``raw://live/<uuidv7>`` dataset rule), the vendored
UUIDv7 minter, the fail-open Collector handle/pump/retry, and the plugin
manifest shape (``provides_hooks`` == the registered hooks).

The collector itself never imports ``argus`` (host-standalone); these tests
import it only to assert the wire contract, exactly as the /ingest door does.
"""
import json
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.config import CollectorConfig
from collector.hermes.entry import HOOK_NAMES, Collector, register
from collector.hermes.mapper import CollectorMapper
from collector.hermes.u7 import new_event_id
from argus.events import CanonicalEvent

_UUID7 = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


def _valid(ev):
    """Every mapped event must survive the door's iron laws + dataset rule."""
    CanonicalEvent.from_dict(ev)
    assert ev["source"]["raw_ref"].startswith("raw://live/")
    assert _UUID7.match(ev["event_id"])
    return ev


def _declared(tmp_path, sid="s", pid="prof-1"):
    """A mapper with a run DECLARED on `sid` (via a root import) — events on
    `sid` are then recorded instead of dropped. Fresh mapper + minted run."""
    p = tmp_path / f"{pid}.toml"
    p.write_text(f'[meta]\nid = "{pid}"\nname = "P"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id=sid, model="gpt")
    m.map_hook("pre_tool_call", session_id=sid, tool_name="terminal",
                args=f"argus import-profile {p}")
    return m


# ------------------------------------------------------------- vendored minter
def test_uuidv7_is_monotonic_and_wellformed():
    ids = [new_event_id() for _ in range(200)]
    assert all(_UUID7.match(i) for i in ids)
    assert ids == sorted(ids)  # lexicographic monotonic within the process


# ------------------------------------------------------- vendored vocabulary
def test_vendored_artifact_vocab_table_matches_argus():
    # SYNC pin (Task 6 drift guard): the collector's VENDORED vocabulary
    # TABLE must stay == argus.artifacts_grammar.ARTIFACT_TOOLS. The
    # plugin is STANDALONE by law (no ``argus`` import at runtime — the
    # vocabulary is vendored in artifact_vocab.py, same convention as
    # u7.py), so the two copies are pinned equal HERE, in the tests.
    from argus.artifacts_grammar import ARTIFACT_TOOLS as SOURCE
    from collector.hermes.artifact_vocab import ARTIFACT_TOOLS as VENDORED
    assert VENDORED == SOURCE


# ---------------------------------------------------------- session lifecycle
def test_run_started_carries_the_cached_model(tmp_path):
    # on_session_start no longer emits; the declaring import stamps run_started
    # with the title/model cached at session start.
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-1"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s1", model="gpt")
    evs = m.map_hook("pre_tool_call", session_id="s1", tool_name="terminal",
                     args=f"argus import-profile {p}")
    started = next(e for e in evs if e["kind"] == "run_started")
    assert _valid(started)["payload"]["model"] == "gpt"


def test_session_end_status_never_defaulted_done(tmp_path):
    m = CollectorMapper(CollectorConfig())
    for i, sid in enumerate(["a", "b", "c", "d", "e"]):
        p = tmp_path / f"{sid}.toml"
        p.write_text(f'[meta]\nid = "prof-{i}"\n')
        m.map_hook("on_session_start", session_id=sid, model="gpt")
        m.map_hook("pre_tool_call", session_id=sid, tool_name="terminal",
                    args=f"argus import-profile {p}")
    assert m.map_hook("on_session_end", session_id="a", completed=True)[0]["payload"]["status"] == "done"
    assert m.map_hook("on_session_end", session_id="b", interrupted=True)[0]["payload"]["status"] == "interrupted"
    assert m.map_hook("on_session_end", session_id="c", reason="cli_close")[0]["payload"]["status"] == "done"
    assert m.map_hook("on_session_end", session_id="d", reason="something crashed")[0]["payload"]["status"] == "failed"
    assert m.map_hook("on_session_end", session_id="e")[0]["payload"]["status"] == "unknown"


def test_child_session_emits_no_run_events():
    m = CollectorMapper(CollectorConfig())
    m.map_hook("subagent_start", parent_session_id="p", child_session_id="c", child_goal="g")
    assert m.map_hook("on_session_start", session_id="c") == []
    assert m.map_hook("on_session_end", session_id="c") == []


# ------------------------------------------------------------------ turn face
def test_post_llm_call_emits_user_and_assistant_messages(tmp_path):
    m = _declared(tmp_path, "s")
    evs = m.map_hook("post_llm_call", session_id="s", user_message="hi",
                     assistant_response="yo")
    assert len(evs) == 2
    assert {e["payload"]["role"] for e in evs} == {"user", "assistant"}
    for e in evs:
        _valid(e)


def test_post_llm_call_omits_empty_side(tmp_path):
    m = _declared(tmp_path, "s")
    evs = m.map_hook("post_llm_call", session_id="s", user_message="hi")
    assert len(evs) == 1 and evs[0]["payload"]["role"] == "user"


# ------------------------------------------------------------------ tool face
def test_pre_tool_call_requires_name():
    m = CollectorMapper(CollectorConfig())
    with pytest.raises(ValueError):
        m.map_hook("pre_tool_call", session_id="s")  # no tool_name


def test_tool_result_ok_is_tristate(tmp_path):
    m = _declared(tmp_path, "s")
    assert m.map_hook("post_tool_call", session_id="s", tool_name="t", status="ok")[0]["payload"]["ok"] is True
    assert m.map_hook("post_tool_call", session_id="s", tool_name="t", status="error")[0]["payload"]["ok"] is False
    blocked = m.map_hook("post_tool_call", session_id="s", tool_name="t", status="blocked")[0]
    assert "ok" not in blocked["payload"]  # did-not-complete is neither pass nor fail


# -------------------------------------------------------------- subagent face
def test_child_rides_the_parent_declared_run(tmp_path):
    # spawn-time pin: a child rides the run its parent is in; it does NOT mint
    # its own, and self-identifies as the worker.
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-1"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="root", model="gpt")
    imp = m.map_hook("pre_tool_call", session_id="root", tool_name="terminal",
                     args=f"argus import-profile {p}")
    root_run = next(e for e in imp if e["kind"] == "profile_bound")["trace"]["run_id"]
    m.map_hook("subagent_start", parent_session_id="root",
               child_session_id="mid", child_goal="g")
    ev = _valid(m.map_hook("post_tool_call", session_id="mid", tool_name="t",
                           status="ok")[0])
    assert ev["trace"]["run_id"] == root_run
    assert ev["trace"]["worker_id"] == "mid"


def test_subagent_stop_maps_status(tmp_path):
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-1"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="p", model="gpt")
    m.map_hook("pre_tool_call", session_id="p", tool_name="terminal",
                args=f"argus import-profile {p}")
    m.map_hook("subagent_start", parent_session_id="p",
               child_session_id="c", child_goal="g")
    ev = m.map_hook("subagent_stop", parent_session_id="p", child_session_id="c",
                    child_status="completed")[0]
    assert ev["kind"] == "worker_status" and ev["payload"]["status"] == "done"


# ------------------------------------------------- profile binding (run declare)
def test_pre_tool_call_import_profile_mints_run_and_binds(tmp_path):
    # (a) a valid profile TOML referenced by `argus import-profile <file>`
    # DECLARES a new run: run_started + tool_call + profile_bound, and the
    # run_id is a MINTED uuid7 — never the session id.
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-1"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    evs = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {p}")
    kinds = [e["kind"] for e in evs]
    assert "run_started" in kinds and "tool_call" in kinds and "profile_bound" in kinds
    bound = _valid(next(e for e in evs if e["kind"] == "profile_bound"))
    assert bound["payload"]["profile_id"] == "prof-1"
    assert _UUID7.match(bound["trace"]["run_id"])
    assert bound["trace"]["run_id"] != "s"


def test_pre_tool_call_missing_or_invalid_profile_file_emits_no_bind(tmp_path):
    # (b) missing/invalid file → NO profile_bound (only the normal tool_call);
    # absence means the source never said — never fabricate a profile_id.
    # (The session already has a declared run, so the tool_call records.)
    m = _declared(tmp_path, "s")
    missing = tmp_path / "nope.toml"
    evs = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {missing}")
    assert [e["kind"] for e in evs] == ["tool_call"]
    bad = tmp_path / "bad.toml"
    bad.write_text("this is not = = valid toml")
    evs = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {bad}")
    assert [e["kind"] for e in evs] == ["tool_call"]
    nometa = tmp_path / "nometa.toml"
    nometa.write_text('title = "no meta block"\n')
    evs = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {nometa}")
    assert [e["kind"] for e in evs] == ["tool_call"]


def test_pre_tool_call_non_import_command_emits_only_tool_call(tmp_path):
    # (c) a non-import command (e.g. ls) → only tool_call.
    m = _declared(tmp_path, "s")
    for args in ("ls -la", "cat /x/p.toml", "argus serve"):
        evs = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                         args=args)
        assert [e["kind"] for e in evs] == ["tool_call"]


def test_pre_tool_call_bare_and_module_grammars_bind(tmp_path):
    # the other two documented grammars: bare `argus <f>` and
    # `python -m argus.backend.profile_files <f>` (argus console script ==
    # profile_files:main, which strips the optional import-profile token).
    # Each root import DECLARES a run (mints a uuid7 run_id) + binds.
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-2"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    for args in (f"argus {p}",
                 f"python -m argus.backend.profile_files {p}",
                 {"command": f"argus import-profile {p}"}):
        evs = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                         args=args)
        kinds = [e["kind"] for e in evs]
        assert "run_started" in kinds and "profile_bound" in kinds
        bound = next(e for e in evs if e["kind"] == "profile_bound")
        assert bound["payload"]["profile_id"] == "prof-2"
        assert _UUID7.match(bound["trace"]["run_id"])


# ------------------------------------------------------------- unrootable -> raise
def test_hook_without_session_id_raises():
    m = CollectorMapper(CollectorConfig())
    with pytest.raises(ValueError):
        m.map_hook("pre_tool_call", tool_name="t")  # no session_id


def test_unknown_hook_is_ignored():
    m = CollectorMapper(CollectorConfig())
    assert m.map_hook("some_future_hook", session_id="s") == []


# ------------------------------------------------------------- Collector handle
class _SpyMapper:
    def __init__(self, raise_on=None):
        self.raise_on = raise_on
        self.seen = []

    def map_hook(self, hook, **kwargs):
        if hook == self.raise_on:
            raise RuntimeError("boom")
        self.seen.append(hook)
        return [{"event_id": "x", "kind": "message"}]


def test_handle_is_fail_open():
    c = Collector(CollectorConfig(background=False), mapper=_SpyMapper(raise_on="pre_tool_call"))
    c.handle("pre_tool_call", session_id="s")  # must NOT raise
    c.handle("post_llm_call", session_id="s")  # other hooks still work
    assert c.peek()  # the non-raising hook enqueued


# ------------------------------------------------------------------------- pump
class _FakeResp:
    def __init__(self, status, body):
        self.status = status
        self._body = json.dumps(body).encode()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_pump_posts_origin_live(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout):
        captured["body"] = json.loads(req.data)
        captured["url"] = req.full_url
        return _FakeResp(200, {"results": []})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    c = Collector(CollectorConfig(background=False, base_url="http://x"))
    c._pending.extend([{"event_id": "e1"}, {"event_id": "e2"}])
    stats = c.pump()
    assert stats["posted"] == 2 and not stats["failed"]
    assert captured["body"]["origin"] == "live"
    assert captured["url"].endswith("/ingest")
    assert len(captured["body"]["events"]) == 2


def test_pump_retries_on_5xx(monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen",
                        lambda req, timeout: _FakeResp(503, {}))
    c = Collector(CollectorConfig(background=False))
    c._pending.extend([{"event_id": "e1"}])
    stats = c.pump()
    assert stats["failed"] and c.peek()  # re-queued, not dropped


def test_pump_drops_on_non_retryable_4xx(monkeypatch):
    monkeypatch.setattr("urllib.request.urlopen",
                        lambda req, timeout: _FakeResp(400, {}))
    c = Collector(CollectorConfig(background=False))
    c._pending.extend([{"event_id": "e1"}])
    stats = c.pump()
    assert stats["dropped"] >= 1 and not c.peek()  # dropped, not re-sent


# ------------------------------------------------------------- manifest shape
def test_plugin_manifest_shape():
    manifest = yaml.safe_load((ROOT / "collector" / "hermes" / "plugin.yaml").read_text())
    assert manifest["name"] == "argus-collector"
    assert manifest["manifest_version"] == 2
    assert manifest["python_dependencies"] == []  # stdlib-only declaration
    assert set(manifest["provides_hooks"]) == set(HOOK_NAMES)


def test_register_exposed_at_plugin_package_level():
    import collector.hermes
    assert hasattr(collector.hermes, "register")
    assert callable(collector.hermes.register)


def test_register_binds_every_hook():
    registered = {}

    class _Ctx:
        def register_hook(self, name, cb):
            registered[name] = cb

    col = register(_Ctx(), CollectorConfig(background=False))
    assert set(registered) == set(HOOK_NAMES)
    assert all(callable(cb) for cb in registered.values())
    col.stop()
"""argus-convention helper plugin contract tests (marker-reliability blade).

The helper registers ONE cache-safe system prompt section via the public
``ctx.register_system_prompt_section`` API — static text by contract design
(rendered once per new session, frozen on compression, not re-read on
resume). These tests pin the contract call shape, the action rules the
text must carry inline, and the manifest shape. The host source
(`hermes_cli/plugins_context.py:838`) is the authority: id 1-128 chars
lowercase [a-z0-9._-], position "after_memory", max_chars int 1-4000.
"""
import importlib.util
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "client-helper" / "hermes" / "argus_convention"


def _load():
    spec = importlib.util.spec_from_file_location(
        "argus_convention", PLUGIN_DIR / "__init__.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakeCtx:
    def __init__(self):
        self.sections = []

    def register_system_prompt_section(self, id, content, *, position, max_chars):
        self.sections.append((id, content, position, max_chars))


def test_register_calls_contract_api():
    mod = _load()
    ctx = _FakeCtx()
    mod.register(ctx)
    assert len(ctx.sections) == 1
    sid, text, pos, mx = ctx.sections[0]
    assert sid == "argus.convention"
    assert pos == "after_memory"
    assert mx == 1500
    assert text == mod.CONVENTION_TEXT


def test_convention_text_carries_action_rules():
    t = _load().CONVENTION_TEXT
    for needle in ("argus mark-gate <check-id>",
                   "argus mark-iteration <check-id>",
                   "argus validate-profile", "argus import-profile",
                   "FIRST and LAST",
                   "argus-progress-mark", "argus-profile-forge",
                   "inner profile"):                      # inner-profile clause marker
        assert needle in t, needle
    assert len(t) <= 4000  # host section cap
    assert len(t) <= _load().MAX_CHARS  # self-cap: the clause must fit the section budget


def test_manifest_shape():
    m = yaml.safe_load((PLUGIN_DIR / "plugin.yaml").read_text())
    assert m["name"] == "argus-convention"
    assert m["manifest_version"] == 2
    assert m["api_version"] == 1
    assert m["python_dependencies"] == []
    assert m["provides_hooks"] == []

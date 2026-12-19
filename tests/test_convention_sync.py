"""A↔C drift pin (Roy ruling: 組件 C refactors together with 組件 A).

Lexical pin only: the command spellings the convention depends on must
exist on BOTH sides — the plugin's system-prompt section and the
progress-mark skill. If either side renames a command form, this fails.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "client-helper" / "hermes" / "argus_convention" / "__init__.py"
SKILL = ROOT / "skills" / "argus-progress-mark" / "SKILL.md"


def _section_text():
    spec = importlib.util.spec_from_file_location("argus_convention", PLUGIN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CONVENTION_TEXT


def test_section_and_skill_share_command_spelling():
    t = _section_text()
    skill = SKILL.read_text()
    for needle in ("argus mark-phase <check-id>",
                   "argus mark-iteration <check-id>"):
        assert needle in t, f"section missing {needle!r}"
        assert needle in skill, f"skill missing {needle!r} (drift!)"


def test_skill_carries_the_retroactive_law():
    skill = SKILL.read_text()
    assert "Phases completed before import" in skill
    assert "retroactive" in skill.lower()

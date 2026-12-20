"""A↔C drift pin (Roy ruling: component C refactors together with component A).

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
    for needle in ("argus mark-gate <check-id>",
                   "argus mark-iteration <check-id>"):
        assert needle in t, f"section missing {needle!r}"
        assert needle in skill, f"skill missing {needle!r} (drift!)"


def test_skill_carries_the_retroactive_law():
    skill = SKILL.read_text()
    assert "Phases completed before import" in skill
    assert "retroactive" in skill.lower()


def test_inner_profile_trigger_is_shape_based_not_desire_based():
    """The main-agent forge trigger and the worker-law trigger must be the
    SAME shape-based criterion (sub-flow workers only) -- one trigger, not
    two. Desire-based wording ("only when the client wants") must not
    survive: a worker with a single action gets no inner profile."""
    plugin = _section_text()
    run_laws = (ROOT / "skills" / "argus-profile-forge" / "RUN-LAWS.md").read_text()
    # shape-based criterion present on BOTH surfaces (whitespace-normalized:
    # both surfaces line-wrap the phrase, so collapse runs of whitespace)
    for surface in (plugin, run_laws):
        assert "sequence of ordered steps" in " ".join(surface.split()), surface[:80]
    # desire-based trigger gone from the worker law
    assert "only when the client wants" not in " ".join(run_laws.split()).lower()

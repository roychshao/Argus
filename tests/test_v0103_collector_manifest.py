"""v0.0.10.3 knife-2 keeper legs — collector native manifest + U0 entry.

Law: a plugin install must NOT change what the collector DOES; the manifest
and the __init__ re-export are pure install surface. These legs byte-pin
both new files and prove the runtime objects are identity-untouched.
"""
import hashlib
import yaml  # plugin.yaml is YAML despite the suffix (docs manifest example)
from pathlib import Path

import collector

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_YAML = ROOT / "collector" / "plugin.yaml"
INIT_PY = ROOT / "collector" / "__init__.py"

#: byte state at landing (owner「先進倉好了」12/11). Any later change rides
#: a declared amendment + re-pin, same discipline as every frozen pin.
PIN_PLUGIN_YAML = "fdf7ae80fbe181def3753734bce23b4f88d5199f7e41313b548d9f0719086799"   # sha256sum at landing
PIN_INIT_PY = "4fdcd996a4a65c9ae895f5b90523f9735feb1931ba499e6bfeac5398d039ff85"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_manifest_parses_and_declares_the_shipped_surface():
    m = yaml.safe_load(PLUGIN_YAML.read_text(encoding="utf-8"))
    assert m["name"] == "argus-collector"
    assert m["python_dependencies"] == []          # stdlib-only law
    assert m["config_schema"].keys() == {"base_url", "profile", "tier"}


def test_manifest_keys_match_the_env_seam_name_for_name():
    from collector.config import CollectorConfig
    import inspect
    src = inspect.getsource(CollectorConfig.from_env)
    for key in ("base_url", "profile", "tier"):
        assert f"ARGUS_COLLECTOR_{key.upper()}" in src


def test_register_is_the_package_entry_symbol_identity():
    from collector import plugin_entry
    assert collector.register is plugin_entry.register
    assert collector.register.__doc__  # the real function, not a stub


def test_importing_the_package_starts_nothing():
    # importing must not spawn the push thread (host safety law): no thread
    # named for the collector exists merely from `import collector`.
    import threading
    assert not [t for t in threading.enumerate()
                if "argus" in (t.name or "").lower()]


def test_byte_pins():
    import tests.test_v0103_collector_manifest as self_mod  # noqa
    if self_mod.PIN_PLUGIN_YAML:
        assert sha(PLUGIN_YAML) == self_mod.PIN_PLUGIN_YAML
    if self_mod.PIN_INIT_PY:
        assert sha(INIT_PY) == self_mod.PIN_INIT_PY


def test_runbook_no_longer_hands_a_manifest_into_the_user():
    doc = (ROOT / "docs" / "collector-install.md").read_text(encoding="utf-8")
    assert "cat > ~/.hermes/plugins/argus-collector/plugin.yaml" not in doc

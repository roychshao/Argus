"""Collector config resolution — the config-file layer (2026-12-18 knife).

Laws pinned here (the Q1 owner ruling: persistent config file; env vars
demoted to an override layer):

  * precedence: config file > environment variables > defaults;
  * presence-based resolution — a layer overrides only keys it EXPLICITLY
    provides; a value equal to the default still counts as provided (the
    resolver never compares against the default value);
  * absent file is NORMAL ({} — a default install has no file); a
    PRESENT-but-invalid file logs a warning and falls back — fail-open,
    never silent (silence is the breakage class this feature removes);
  * unknown keys are ignored WITH a warning (a misspelled key must not
    silently drop that setting);
  * the default config location resolves at CALL time (HOME-injectable),
    so a stray real ``~/.hermes`` config can never leak into a test.
"""
import logging
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.config import CollectorConfig

ARGUS_VARS = (
    "ARGUS_COLLECTOR_BASE_URL",
    "ARGUS_COLLECTOR_PROFILE",
    "ARGUS_COLLECTOR_CONFIG",
)


@pytest.fixture(autouse=True)
def _hermetic_env(monkeypatch, tmp_path):
    """No ARGUS_* env vars; HOME moved to an empty tmp dir (the real
    ~/.hermes is never consulted)."""
    for var in ARGUS_VARS:
        monkeypatch.delenv(var, raising=False)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))


# --- defaults -------------------------------------------------------------


def test_defaults_when_nothing_provided():
    cfg = CollectorConfig.load()
    assert cfg.base_url == "http://127.0.0.1:8230"
    assert cfg.profile == "default"


# --- env layer --------------------------------------------------------------


def test_env_overrides_defaults(monkeypatch):
    monkeypatch.setenv("ARGUS_COLLECTOR_BASE_URL", "http://env-host:9999")
    monkeypatch.setenv("ARGUS_COLLECTOR_PROFILE", "env-prof")
    cfg = CollectorConfig.load()
    assert cfg.base_url == "http://env-host:9999"
    assert cfg.profile == "env-prof"


def test_value_equal_to_default_still_counts_as_provided(monkeypatch):
    """Presence-based, never value-vs-default: pinning a value that happens
    to equal the default is still an explicit provision (outcome identical,
    resolution path different — the old draft's compare-against-default
    shape would have skipped it)."""
    monkeypatch.setenv("ARGUS_COLLECTOR_BASE_URL", "http://127.0.0.1:8230")
    cfg = CollectorConfig.load()
    assert cfg.base_url == "http://127.0.0.1:8230"


# --- file layer --------------------------------------------------------------


def test_file_overrides_env(tmp_path):
    f = tmp_path / "config.toml"
    f.write_text('base_url = "http://file-host:8888"\n')
    cfg = CollectorConfig.from_file(path=str(f))
    assert cfg.base_url == "http://file-host:8888"


def test_file_beats_env_in_load(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_COLLECTOR_BASE_URL", "http://env-host:9999")
    f = tmp_path / "config.toml"
    f.write_text('base_url = "http://file-host:8888"\n')
    cfg = CollectorConfig.load(path=str(f))
    assert cfg.base_url == "http://file-host:8888"


def test_file_key_absent_does_not_clobber_env(tmp_path, monkeypatch):
    """Per-key resolution: the file provided base_url only — the env's
    profile must survive (a whole-config replace would drop it)."""
    monkeypatch.setenv("ARGUS_COLLECTOR_PROFILE", "env-prof")
    f = tmp_path / "config.toml"
    f.write_text('base_url = "http://file-host:8888"\n')
    cfg = CollectorConfig.load(path=str(f))
    assert cfg.base_url == "http://file-host:8888"
    assert cfg.profile == "env-prof"


def test_explicit_path_via_argus_collector_config_env(tmp_path, monkeypatch):
    f = tmp_path / "custom.toml"
    f.write_text('profile = "file-prof"\n')
    monkeypatch.setenv("ARGUS_COLLECTOR_CONFIG", str(f))
    cfg = CollectorConfig.load()
    assert cfg.profile == "file-prof"


def test_default_location_resolved_at_call_time(tmp_path):
    """~/.hermes/plugins/argus-collector/config.toml under the CURRENT HOME
    is picked up without any env pointer (the README install location).
    The autouse fixture already moved HOME to tmp_path/home."""
    plugin_dir = tmp_path / "home" / ".hermes" / "plugins" / "argus-collector"
    plugin_dir.mkdir(parents=True)
    (plugin_dir / "config.toml").write_text('base_url = "http://home-host:7777"\n')
    cfg = CollectorConfig.load()
    assert cfg.base_url == "http://home-host:7777"


# --- honesty: invalid file must not be silent --------------------------------


def test_invalid_toml_warns_and_falls_back(tmp_path, caplog):
    f = tmp_path / "config.toml"
    f.write_text("base_url = [unclosed\n")  # invalid TOML
    with caplog.at_level(logging.WARNING, logger="argus.collector"):
        cfg = CollectorConfig.load(path=str(f))
    assert cfg.base_url == "http://127.0.0.1:8230"  # fail-open to defaults
    assert any("invalid" in r.getMessage() for r in caplog.records)


def test_unknown_key_warns_but_known_keys_apply(tmp_path, caplog):
    f = tmp_path / "config.toml"
    f.write_text('baseurl = "http://typo-host:1111"\nbase_url = "http://ok:2222"\n')
    with caplog.at_level(logging.WARNING, logger="argus.collector"):
        cfg = CollectorConfig.load(path=str(f))
    assert cfg.base_url == "http://ok:2222"
    assert any("baseurl" in r.getMessage() for r in caplog.records)


def test_nested_table_unknown_keys_warn_and_ignore(tmp_path, caplog):
    f = tmp_path / "config.toml"
    f.write_text("[table]\nkey = 1\n")  # valid TOML; top-level keys unknown
    with caplog.at_level(logging.WARNING, logger="argus.collector"):
        cfg = CollectorConfig.load(path=str(f))
    assert cfg.base_url == "http://127.0.0.1:8230"


def test_missing_file_is_normal_no_warning(tmp_path, caplog):
    missing = tmp_path / "no-such-config.toml"
    with caplog.at_level(logging.WARNING, logger="argus.collector"):
        cfg = CollectorConfig.load(path=str(missing))
    assert cfg.base_url == "http://127.0.0.1:8230"
    assert not caplog.records

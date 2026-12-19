"""Collector configuration — minimal standalone rebuild (2026-12-12).

One CollectorConfig per plugin instance (= per Hermes profile). Values also
read from the environment (``ARGUS_COLLECTOR_*``) so a host install never
needs code edits: the native-plugin guide requires honoring env overrides
named after each ``config_schema`` key, because the plugin.yaml -> ctx
settings-delivery seam is unverified on-host. Both paths feed the same keys.

Config file support (2026-12-18): the collector reads settings from a TOML
file at ``~/.hermes/plugins/argus-collector/config.toml`` (or the path in
``$ARGUS_COLLECTOR_CONFIG``). Environment variables are ephemeral (lost on
terminal close or gateway restart); the file is persistent — the fix for
the silent-breakage class where a custom backend vanishes with the shell.

Precedence: config file > environment variables > defaults. Each layer
overrides only the keys it EXPLICITLY provides (presence-based resolution;
a value equal to the default still counts as provided). A present-but-
invalid file logs a warning and falls back — fail-open, never silent.

Minimal scope: tier / spool / reconciler / dead-letter / ledger knobs are
NOT here — this rebuild is the live-push core only (see the plan doc).
"""
import logging
import os
from dataclasses import dataclass
from pathlib import Path

_logger = logging.getLogger("argus.collector")

#: the only config keys (flat TOML table) the collector consumes
_CONFIG_KEYS = ("base_url", "profile")


def _default_config_path() -> Path:
    """The plugin-dir config location: ``config.toml`` sitting next to this
    module — i.e. inside the installed plugin directory. Anchoring to
    ``__file__`` (not a hard-coded ``~/.hermes``) makes the default resolve
    the same on every OS: Windows installs the plugin under
    ``%LOCALAPPDATA%\\hermes``, Linux/macOS under ``~/.hermes``, and the
    config file lives in the plugin dir either way."""
    return Path(__file__).resolve().parent / "config.toml"


def _read_config_file(path=None, environ=None) -> dict:
    """Return the config-file overrides as ``{key: value}``; ``{}`` when
    there is nothing to read.

    * absent file -> ``{}`` (normal: a default install has no file)
    * present but unparseable / non-table / no TOML parser -> ``{}`` PLUS a
      warning log. The collector stays fail-open (defaults win), but a
      typo'd config must never masquerade as a clean default install —
      silence is the failure mode this feature exists to remove.
    * unknown keys are ignored WITH a warning (a misspelled key would
      otherwise silently drop that setting).
    """
    env = os.environ if environ is None else environ
    if path is not None:
        p = Path(path)
    elif env.get("ARGUS_COLLECTOR_CONFIG"):
        p = Path(env["ARGUS_COLLECTOR_CONFIG"])
    else:
        p = _default_config_path()

    if not p.is_file():
        return {}

    try:
        import tomllib
    except ImportError:
        try:
            import tomli as tomllib
        except ImportError:
            _logger.warning(
                "argus-collector: no TOML parser available (Python < 3.11 "
                "without tomli); config file %s ignored", p)
            return {}

    try:
        with open(p, "rb") as f:
            data = tomllib.load(f)
    except Exception as exc:
        _logger.warning(
            "argus-collector: config file %s is invalid (%s: %s); falling "
            "back to environment/defaults for this run",
            p, exc.__class__.__name__, exc)
        return {}

    if not isinstance(data, dict):
        _logger.warning(
            "argus-collector: config file %s is not a TOML table; ignoring", p)
        return {}

    unknown = sorted(set(data) - set(_CONFIG_KEYS))
    if unknown:
        _logger.warning(
            "argus-collector: config file %s has unknown key(s) %s "
            "(ignored); known keys: %s",
            p, ", ".join(unknown), ", ".join(_CONFIG_KEYS))

    return {k: str(data[k]) for k in _CONFIG_KEYS if k in data}


@dataclass
class CollectorConfig:
    base_url: str = "http://127.0.0.1:8230"  # Argus backend default port
    profile: str = "default"                 # Hermes profile this instance tags
    background: bool = True                 # dedicated push thread (docs endorse)
    poll_interval_s: float = 0.2            # idle poll gap on the push thread
    timeout_s: float = 10.0                 # per-POST urlopen timeout
    batch_max_events: int = 500             # /ingest MAX_EVENTS door cap
    batch_max_bytes: int = 3_500_000        # 4 MB cap with envelope headroom
    retry_base_s: float = 1.0               # exponential backoff base
    retry_cap_s: float = 60.0               # exponential backoff cap
    retry_full_jitter: bool = True          # full jitter (reliability-spec MUST)
    preimport_buf_max: int = 200            # pre-import replay buffer entries
                                            # per session; 0 = off. Dataclass
                                            # only — no env/file wiring (YAGNI).

    def __post_init__(self):
        self.base_url = str(self.base_url).rstrip("/")

    @classmethod
    def from_env(cls, environ=None) -> "CollectorConfig":
        env = os.environ if environ is None else environ
        kw = {}
        if env.get("ARGUS_COLLECTOR_BASE_URL"):
            kw["base_url"] = env["ARGUS_COLLECTOR_BASE_URL"]
        if env.get("ARGUS_COLLECTOR_PROFILE"):
            kw["profile"] = env["ARGUS_COLLECTOR_PROFILE"]
        return cls(**kw)

    @classmethod
    def from_file(cls, path=None, environ=None) -> "CollectorConfig":
        """Config from the TOML file alone (no env overlay)."""
        return cls(**_read_config_file(path, environ))

    @classmethod
    def load(cls, path=None, environ=None) -> "CollectorConfig":
        """Effective config: defaults < environment variables < config file.

        The single entry point ``register()`` uses. ``path``/``environ`` are
        injection seams for tests; production callers pass nothing.
        """
        env = os.environ if environ is None else environ
        kw = {}
        if env.get("ARGUS_COLLECTOR_BASE_URL"):
            kw["base_url"] = env["ARGUS_COLLECTOR_BASE_URL"]
        if env.get("ARGUS_COLLECTOR_PROFILE"):
            kw["profile"] = env["ARGUS_COLLECTOR_PROFILE"]
        kw.update(_read_config_file(path, environ))
        return cls(**kw)

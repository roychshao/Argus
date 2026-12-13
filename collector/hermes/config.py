"""Collector configuration — minimal standalone rebuild (2026-12-12).

One CollectorConfig per plugin instance (= per Hermes profile). Values also
read from the environment (``ARGUS_COLLECTOR_*``) so a host install never
needs code edits: the native-plugin guide requires honoring env overrides
named after each ``config_schema`` key, because the plugin.yaml -> ctx
settings-delivery seam is unverified on-host. Both paths feed the same keys.

Minimal scope: tier / spool / reconciler / dead-letter / ledger knobs are
NOT here — this rebuild is the live-push core only (see the plan doc).
"""
import os
from dataclasses import dataclass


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
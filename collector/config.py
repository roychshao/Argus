"""Collector configuration (v0.0.5 T1).

One CollectorConfig per plugin instance = per profile (design §1 topology;
recon Q4 defaults to the 'default' profile, F1). Values also read from the
environment so a host install never requires code edits; the Hermes plugin
settings surface (plugin.yaml config_schema, docs/developer-guide/plugins)
is the T4 distribution work.

F2 ruling (ledger 12/02 + design §5): ``origin='live'`` and the privacy
``tier`` ride the CanonicalEvent ``metadata`` object — an EXISTING contract
field (argus.openapi.yaml components.schemas.CanonicalEvent.metadata,
``type: object, additionalProperties: {}`` — free-valued by contract, not
schema-frozen). Zero contract change; the batch-level ``origin`` field of
IngestRequest stays the normative transport provenance (unchanged door).
"""
from dataclasses import dataclass, field
from pathlib import Path

#: design §1 R-COL-1: full is the default tier (same-machine deploy, F1);
#: the skeleton transform lands in T4 (collector/skeleton.py).
TIERS = ("full", "skeleton")


def _default_spool_path() -> Path:
    # The plugin-data convention (docs/developer-guide/plugins,
    # "Store durable state"): survives updates, follows the active profile.
    # T1 keeps the path in config; ctx.state/plugin_data_dir() wiring is a
    # GX10-host integration point (# UNVERIFIED on-host, see plugin_entry).
    return Path.home() / ".hermes" / "plugin-data" / "argus-collector" / "spool.jsonl"


@dataclass
class CollectorConfig:
    base_url: str = "http://127.0.0.1:8230"   # Argus backend default port (docker/Dockerfile CMD)
    profile: str = "default"                  # Hermes profile id this collector serves
    tier: str = "full"                        # privacy tier (R-COL-1; skeleton = T4)
    spool_path: Path = field(default_factory=_default_spool_path)
    background: bool = True                   # dedicated push thread (observer-hooks docs endorse offloading)
    poll_interval_s: float = 0.2
    timeout_s: float = 10.0
    batch_max_events: int = 500               # openapi IngestRequest maxItems (door cap, §Retry split is T2)

    def __post_init__(self):
        self.base_url = str(self.base_url).rstrip("/")
        if self.tier not in TIERS:
            raise ValueError(f"tier {self.tier!r} not in {TIERS}")
        self.spool_path = Path(self.spool_path)

    @classmethod
    def from_env(cls, environ=None) -> "CollectorConfig":
        import os
        env = os.environ if environ is None else environ
        kw = {}
        if env.get("ARGUS_COLLECTOR_BASE_URL"):
            kw["base_url"] = env["ARGUS_COLLECTOR_BASE_URL"]
        if env.get("ARGUS_COLLECTOR_PROFILE"):
            kw["profile"] = env["ARGUS_COLLECTOR_PROFILE"]
        if env.get("ARGUS_COLLECTOR_TIER"):
            kw["tier"] = env["ARGUS_COLLECTOR_TIER"]
        if env.get("ARGUS_COLLECTOR_SPOOL"):
            kw["spool_path"] = Path(env["ARGUS_COLLECTOR_SPOOL"])
        return cls(**kw)

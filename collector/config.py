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


def _default_hermes_home() -> Path:
    # T3 reconcile target: the SAME default the reader uses
    # (argus/probe.py:26-28 — $HERMES_HOME else ~/.hermes). Roy 12/02
    # ruling: the sandbox's own Hermes is the validation target.
    import os
    return Path(os.environ.get("HERMES_HOME") or "~/.hermes").expanduser()


@dataclass
class CollectorConfig:
    base_url: str = "http://127.0.0.1:8230"   # Argus backend default port (docker/Dockerfile CMD)
    profile: str = "default"                  # Hermes profile id this collector serves
    tier: str = "full"                        # privacy tier (R-COL-1; skeleton = T4)
    spool_path: Path = field(default_factory=_default_spool_path)
    background: bool = True                   # dedicated push thread (observer-hooks docs endorse offloading)
    poll_interval_s: float = 0.2
    timeout_s: float = 10.0
    batch_max_events: int = 500               # openapi IngestRequest maxItems (door cap; §Retry split)
    batch_max_bytes: int = 3_500_000          # §Retry bullet 3 / integration-contract §2: 4 MB batch cap with envelope headroom
    # ---- T2: reliability-spec §5/§Retry knobs -----------------------------
    retry_base_s: float = 1.0                 # §Retry bullet 1: base 1s
    retry_cap_s: float = 60.0                 # §Retry bullet 1: cap 60s
    # §Retry bullet 1 (reliability-spec.md:46-47): exponential backoff with
    # FULL JITTER is a contract MUST (RULING R-T2-1, review F-T2-1) — the
    # production default is therefore True. The knob exists ONLY as a test
    # seam: deterministic retry-schedule tests construct with
    # retry_full_jitter=False explicitly; nothing else may rely on it.
    retry_full_jitter: bool = True
    dead_letter_path: Path | None = None      # None -> sibling of spool_path
    # Buffer size cap: reliability-spec §5 is SILENT on overflow strategy,
    # so T2 chose fail-fast-on-newest + counter + dead-letter 'spool-cap'
    # honest gap marking (task-2-report documents the ruling; global
    # constraint "不可靜默丟棄" holds because the payload is preserved).
    spool_max_bytes: int = 64 * 1024 * 1024
    # ---- T3: reconciler (對帳臂) knobs --------------------------------------
    hermes_home: Path = field(default_factory=_default_hermes_home)
    # the state.db the cursor legs read (Roy 12/02: the sandbox's OWN
    # Hermes is the validation target; $HERMES_HOME is the same default
    # the reader uses — argus/probe.py:26-28).
    reconcile_enabled: bool = True      # False == importer-only (v0.0.4.x)
    reconcile_interval_s: float = 30.0  # tick period on the push thread
    reconcile_state_path: Path | None = None   # None -> beside the spool
    # delivered-ledger: one line per SETTLED door outcome, written by
    # pump(); the cross-arm dedup signal (slots, not event_ids — review Q4).
    ledger_path: Path | None = None            # None -> beside the spool
    # C2 (task-3-report concerns): the ledger's UNBOUNDED growth gets a
    # bounded trim. Deterministic rule, no lost truth: a run is CLOSED
    # once the ledger holds an ACCEPTED live-origin run_status line for it
    # (the hooks arm's own end-of-run fact; the line is by construction in
    # that run's tail, so the classification is a stable fixed point).
    # Closed runs keep only their last `ledger_closed_tail_lines` lines;
    # OPEN (still-streaming or never-ended) runs keep EVERY line — that is
    # the F-R1 defer evidence (an unended snapshot may only be deferred
    # while a live-origin line proves the hooks arm streams that run, so
    # trimming one would re-open the grace-poison window).
    ledger_compact_trigger_lines: int = 5000   # lines before a rewrite
    ledger_closed_tail_lines: int = 8          # kept per closed run

    def __post_init__(self):
        self.base_url = str(self.base_url).rstrip("/")
        if self.tier not in TIERS:
            raise ValueError(f"tier {self.tier!r} not in {TIERS}")
        self.spool_path = Path(self.spool_path)
        # T2: dead-letter lives beside the spool, in collector-controlled
        # space only (§5: the backend MUST NOT know the buffer exists).
        self.dead_letter_path = (Path(self.dead_letter_path)
                                 if self.dead_letter_path is not None
                                 else self.spool_path.with_name("dead_letter.jsonl"))
        # T3: reconcile state + delivery ledger follow the spool dir when
        # not set explicitly (same plugin-data convention).
        self.hermes_home = Path(self.hermes_home).expanduser()
        if self.reconcile_state_path is None:
            self.reconcile_state_path = self.spool_path.with_name("reconcile_state.json")
        self.reconcile_state_path = Path(self.reconcile_state_path)
        if self.ledger_path is None:
            self.ledger_path = self.spool_path.with_name("delivered_ledger.jsonl")
        self.ledger_path = Path(self.ledger_path)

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
        if env.get("ARGUS_COLLECTOR_HOME"):        # T3: reconcile target
            kw["hermes_home"] = Path(env["ARGUS_COLLECTOR_HOME"])
        if env.get("ARGUS_COLLECTOR_RECONCILE", "").lower() in ("0", "off", "false"):
            kw["reconcile_enabled"] = False        # importer-only fallback
        return cls(**kw)

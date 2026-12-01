"""Argus backend normalizer package (v0.0.3): per-runtime raw->canonical maps.

`hermes.py` holds the Hermes state.db normalizer; `maps/<runtime>.toml` holds
the per-runtime tool->activity vocabulary data files
(contracts/activity-taxonomy.md §Mapping). The normalizers never import the
dashboard and use stdlib + argus.* only.

v0.0.4 T1 wiring note: importing this package imports every built-in
runtime normalizer module, and each self-registers its RuntimeSpec with
`argus.backend.runtimes_registry.register()` at its module tail — the SAME
public API a third-party integration calls (docs/runtime-integration-guide.md).
There is deliberately no discovery scan: one explicit import line per
built-in, greppable and lint-checked.
"""
from . import hermes  # noqa: F401 — built-in runtime self-registration

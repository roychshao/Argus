"""Argus backend normalizer package (v0.0.3): per-runtime raw->canonical maps.

`hermes.py` holds the Hermes state.db normalizer; `maps/<runtime>.toml` holds
the per-runtime tool->activity vocabulary data files
(contracts/activity-taxonomy.md §Mapping). The normalizers never import the
dashboard and use stdlib + argus.* only.
"""

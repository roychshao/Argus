"""Argus collector — the Hermes-side push plugin (v0.0.5 T1 skeleton).

Lives at repo top level (NOT under argus/ — the import-direction rule of
docs/runtime-integration-guide.md §2: integrations outside argus/ import
argus.backend[.runtimes_registry] only). Shipped into
``~/.hermes/plugins/argus-collector/`` per the T4 runbook.

Modules:
    plugin_entry  register(ctx) — the Hermes plugin SDK surface
    mapper        observer hook kwargs -> CanonicalEvent dicts (Event Protocol)
    spool         minimal append-only JSONL buffer (T2 hardens)
    config        base_url / profile / tier / spool path

The host imports `register` from THIS package (plugin.yaml surface, docs
fetched 12/11 — seam UNVERIFIED as U0 until the first GX10 load):
"""

from .plugin_entry import register  # noqa: F401  (host entry symbol, U0)

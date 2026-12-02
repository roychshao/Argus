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

Status: SKELETON — buffer policy, retry/backoff and the reconciler arm are
T2/T3 (docs/superpowers/specs/2026-12-02-argus-v005-design.md §3).
"""

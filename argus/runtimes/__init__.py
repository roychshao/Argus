"""Argus runtime modules (v0.0.2 slice 3, Task 4).

One module per Hermes-state reader; ``hermes.py`` is the relocated body of
the former ``argus.sources`` (behavior unchanged — see the facade kept at
``argus/sources.py`` for the stable import surface).  A module here
satisfies ``argus.interfaces.ArgusSource`` structurally: it exposes
``runtime_id``, ``list_runs`` and ``get_run_detail``.
"""

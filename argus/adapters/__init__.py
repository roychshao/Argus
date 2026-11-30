"""Argus semantics adapters.

Each adapter module is a sibling that turns a neutral ``Run`` (as produced by
``argus.sources``) into a methodology-shaped ``Run``: it labels the run and
rewrites the generic delegate stages the source layer cannot classify.  Adapters
are PURE — no filesystem, sqlite, or network access — they consume exactly the
Run objects their caller loaded (``sources.get_run_detail`` and friends).  That
is what lets ``hephaestus`` later join here as another sibling module without
touching sources or the trace model.

Convention for callers::

    from argus.adapters import superpowers
    run = superpowers.classify(run, children)
"""

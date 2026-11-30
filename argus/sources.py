"""Argus sources — compatibility facade for argus.runtimes.hermes.

v0.0.2 Task 4 moved the Hermes state.db reader body, verbatim, to
``argus/runtimes/hermes.py`` (runtime modules now live under
``argus.runtimes``).  This module keeps ``argus.sources`` as the stable
import surface for plugin_api, dashboard code, and every existing test:
it rebinds the public and private names those callers reference —

  * ``list_runs`` / ``get_run_detail`` / ``UnknownSession`` (public API),
  * ``WARNINGS`` — the SAME list object as the body's module ledger, not
    a copy (tests clear it through this name; a copy would silently
    break the per-call warning contract),
  * ``_mapping`` / ``_query_sessions`` / ``_iso`` (private names the
    plugin_api salvage path references),
  * ``runtime_id`` (interface constant, trans-bound from the body),

and aliases ``__file__`` to the body file so test_sources.py's
UNVERIFIED-layout guard keeps scanning the real mapping lines instead of
going silently vacuous.

No logic lives here.  New code may import ``argus.runtimes.hermes``
directly; ``argus.sources`` remains supported.
"""

from .runtimes import hermes as _h
from .runtimes.hermes import (  # noqa: F401  (re-exports: the stable surface)
    UnknownSession,
    _iso,
    _mapping,
    _query_sessions,
    get_run_detail,
    list_runs,
)

WARNINGS = _h.WARNINGS          # same object, not a copy (see docstring)
runtime_id = _h.runtime_id
__file__ = _h.__file__          # UNVERIFIED guard reads sources.__file__

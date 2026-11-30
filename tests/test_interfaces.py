"""Task 4 (v0.0.2 slice 3): interface Protocols + sources relocation.

Pins the seams the release depends on:
  * argus.sources stays the stable import surface (facade) for the Hermes
    reader, whose body now lives at argus/runtimes/hermes.py;
  * the two source-ish Protocols and MethodologyAdapter are
    @runtime_checkable and real MODULES satisfy them via isinstance() —
    the house idiom (modules, not instances, implement these protocols);
  * shared mutable state (WARNINGS) is the SAME object across facade and
    body, and the UNVERIFIED guard's `sources.__file__` alias still points
    at the real body file.
"""

from argus import sources
from argus.interfaces import (
    ArgusSource,
    CanonicalEventNormalizer,
    MethodologyAdapter,
)


def test_sources_facade_satisfies_argus_source():
    assert isinstance(sources, ArgusSource)
    assert sources.runtime_id == "hermes"


def test_hermes_runtime_body_satisfies_argus_source():
    from argus.runtimes import hermes

    assert hermes.runtime_id == "hermes"
    assert isinstance(hermes, ArgusSource)


def test_warnings_is_one_shared_list_object():
    from argus.runtimes import hermes

    # same object, not a copy: a facade-local copy would silently break
    # the per-call ledger contract (tests clear sources.WARNINGS).
    assert sources.WARNINGS is hermes.WARNINGS


def test_superpowers_adapter_module_satisfies_methodology_adapter():
    from argus.adapters import superpowers

    assert superpowers.methodology_id == "superpowers"
    assert isinstance(superpowers, MethodologyAdapter)


def test_private_names_importable_from_facade():
    # plugin_api salvage path + tests reference these private names.
    from argus.sources import UnknownSession, _iso, _mapping, _query_sessions

    assert issubclass(UnknownSession, KeyError)
    assert callable(_query_sessions)
    assert callable(_iso)
    assert "state_db_file" in _mapping and "sessions_table" in _mapping


def test_facade_file_alias_points_at_the_real_body():
    # test_sources.py's UNVERIFIED guard scans open(sources.__file__); the
    # facade must alias it so the guard keeps reading the moved body.
    from argus.runtimes import hermes

    assert sources.__file__ == hermes.__file__
    with open(sources.__file__, encoding="utf-8") as f:
        src = f.read()
    assert '"sessions_table": "sessions"' in src


def test_canonical_event_normalizer_protocol_shape():
    # No v0.0.2 implementation (the live path lands in v0.0.3); pin that
    # the contract exists and isinstance behaves structurally.
    class _FakeNormalizer:
        runtime_id = "hermes"

        def canonicalize(self, raw):
            ...

    assert isinstance(_FakeNormalizer(), CanonicalEventNormalizer)
    assert not isinstance(object(), CanonicalEventNormalizer)

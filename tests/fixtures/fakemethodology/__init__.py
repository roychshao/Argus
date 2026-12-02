"""The fake SECOND METHODOLOGY adapter (v0.0.5 T4 — the counterpart of
v0.0.4's fake-runtime proof, design §3: 'Adding a methodology without
touching Core' needs only a fingerprint-table entry + an adapter-side map
file, never a Core edit).

`fakeflow` is a methodology namespace that no shipped code detects:
  * a fingerprint slice entry (adapter id -> marker regex) — the ONLY
    thing the detection pipeline consults (interpretation.FINGERPRINTS is
    the live aggregate of registered slices; §Full-Text scan reads it),
  * a maps/fakeflow.toml activity map (the data face a real methodology
    integration would carry),
  * a live-only runtime spec (read=None: the fake declares NO history
    plane; import_home refuses it honestly — the registry's documented
    opt-out, exercised here for free).

'INERT' is the claim under test (tests/test_extensibility_fake_methodology.py):
registering it changes the interpretation of NOTHING except runs carrying
fakeflow markers, and unregistering reverts those too — plus the two
Core files the claim must never need (interpretation.py, storage.py) are
hash-pinned to the v0.0.5 BASE (0c2f922) inside the suite, exactly like
v0.0.4's fake runtime pinned storage.py/app.py.

Test tree only; never registered at import (registration hygiene mirrors
fixtures/fakeruntime: every test registers and tears down).
"""
import re
from pathlib import Path

from argus.backend import runtimes_registry

#: the methodology (adapter) id this fake contributes
METHODOLOGY_ID = "fakeflow"
#: the runtime carrier id — a methodology rides a spec's fingerprints
#: slice; the carrier is live-only (no reader).
RUNTIME_ID = "fakemethodsource"

MARKER = "fakeflow:plan"
FINGERPRINT = re.compile(r"fakeflow:[a-z]+")

MAPS_DIR = Path(__file__).parent / "maps"
MAPPING_VERSION = "fakeflow-v1"

WARNINGS: list[str] = []


def canonicalize(raw):
    """Never runs: the fake has no history plane. Required shape-wise —
    an honest empty is the documented live-only stance (registry field
    contract: 'may be None for a live-only runtime'; read=None already
    refuses import, this fn is unreachable through any door)."""
    return []


def row_order(raw):
    return (0, 0.0, "")


def warn(message):
    WARNINGS.append(message)


def make_spec():
    return runtimes_registry.RuntimeSpec(
        runtime_id=RUNTIME_ID,
        canonicalize=canonicalize,
        read=None,                       # live-only: NO history plane
        row_order=row_order,
        warn=warn,
        maps_dir=MAPS_DIR,
        mapping_version=MAPPING_VERSION,
        fingerprints={METHODOLOGY_ID: FINGERPRINT},
        reader_hint="tests/fixtures/fakemethodology (synthetic, test-only)",
    )


def register():
    runtimes_registry.register(make_spec())


def unregister():
    return runtimes_registry.unregister(RUNTIME_ID)

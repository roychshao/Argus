"""v0.0.5 T4 — the methodology-symmetry proof: a second fake methodology
adapter registers, detects, and stays INERT to everything else — zero
Core diff (design §3, the counterpart of v0.0.4's
test_extensibility_fake_runtime).

The claim has three legs, all run against the REAL door (ingest_events
semantics path) and the REAL scanner:
  1. registration through the PUBLIC registry API only makes
     `fakeflow:<word>` markers in raw twins detectable — nothing else
     about `fakeflow` is wired into Core;
  2. inertness: superpowers runs and marker-free runs interpret
     IDENTICALLY with and without the fake registered (the point of
     'adapter inert' — adding a methodology must not shift existing
     attribution), and unregistering reverts fakeflow runs to the
     honest unrecognized projection;
  3. the hash pins: interpretation.py + storage.py byte-identical to
     BASE 0c2f922 — 'proof by data, not by code' is CI-asserted, not
     documented-and-hoped (v0.0.4 recipe, same mutation heritage).
"""
import hashlib
from pathlib import Path

import pytest

from argus.backend import ingest
from argus.backend.interpretation import scan_run
from argus.backend.storage import Store
from argus.events import new_event_id
from argus import events as events_module

from fixtures.fakemethodology import (MARKER, METHODOLOGY_ID, register,
                                      unregister)

REPO = Path(__file__).resolve().parent.parent

#: BASE 0c2f922 blobs (git show <base>:<path> | sha256sum). The pin's
#: update owner is any future blade that LEGITIMATELY edits these files —
#: it re-pins inside its own commit and says so in its report (v0.0.4
#: convention, test_extensibility_fake_runtime header).
#: UPDATE v0.0.7 T1 (as the pin comment instructs): STORAGE re-pinned for
#: the ONE additive read-only query stored_event_seqs(store, run_id) — the
#: replay tail-append helper (design 2026-12-03 §Goal-2; plan Task 1).
#: ZERO DDL, zero write paths, event-output rows untouched; the tail-append
#: itself lives in importer.py (outside the pinned core face). Pinned by
#: tests/test_importer_replay_tail.py. Any further drift is the lie.
#: UPDATE v0.0.6 T2 (as the pin comment instructs): both blobs re-pinned
#: for the F-DECLARED-CARRIED-RULINGS Core touch — interpretation.py gains
#: the §5.4 recognition judgment (steps import + ladder call + comparison
#: tuple third member + PRODUCED_BY@0.0.6 + record key) and storage.py the
#: additive recognition column (CREATE tail + idempotent PRAGMA-then-ALTER
#: + _INTERP_COLS/put/row→dict). Event-output rows: zero diff, reviewer-
#: verified. The 'second methodology touches no Core' claim moves to this
#: pair of blobs; the diff SCOPE itself is pinned below.
#: UPDATE v0.0.7.1 T1 (as the pin comment instructs): INTERPRETATION only
#: re-pinned for the additive ambiguous-state wire — the R-C min() branch
#: gains a distinct-strong-adapter CONFLICT SET beside it (projection
#: semantics unchanged) and the ladder call gains the keyword-only
#: `conflicts` argument. Single-adapter runs: byte-identical judgments
#: (golden table pinned in tests/test_v0071_detection.py). STORAGE: ZERO
#: diff this blade — its pin stays at the v0.0.7 blob.
#: UPDATE v0.0.7.1 T5 (this blade, as the pin comment instructs):
#: INTERPRETATION re-pinned for the PRODUCED_BY stamp bump
#: @0.0.6 -> @0.0.7.1 (the T5 closeout that owes the in-file protocol —
#: scan logic MOVED in T1, so the stamp rides; the constant line + its
#: comment block are the ONLY diff in the file). STORAGE: ZERO diff this
#: blade (git diff vs refs/tags/v0.0.7^{commit} empty — cited in the
#: CHANGELOG); its pin stays at the v0.0.7 blob, unchanged.
INTERPRETATION_BASE_SHA256 = (
    "45c65b80d2bf56fa120f263f104938aedc99c0fbb7085b20d4a58fd2fb0b07eb")
STORAGE_BASE_SHA256 = (
    "aa00a7e6f8397cf2b4d379414da56aef32435ff525d8415a653146a2493d6723")


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def fakeflow():
    register()
    try:
        yield
    finally:
        unregister()


def _ingest(store, run_id, raw_text, seq=0, kind="message", name=None):
    """One event through the door; the HTTP-style raw twin IS the
    received event (ingest.py), so raw_text riding in the payload (or in
    the tool_call name/args) is exactly what the scanner regexes."""
    eid = new_event_id()
    payload = ({"name": name, "args_excerpt": raw_text}
               if kind == "tool_call" else
               {"role": "user", "text": raw_text})
    ev = {"event_id": eid,
          "occurred_at": "2026-12-02T00:00:00+00:00",
          "source": {"runtime": "hermes", "native_id": f"n-{run_id}",
                     "native_type": "session", "raw_ref": f"raw://live/{eid}"},
          "trace": {"run_id": run_id}, "seq": seq, "kind": kind,
          "payload": payload}
    status, body = ingest.ingest_events(
        store, {"events": [ev], "origin": "live"})
    assert status == 200, body
    return ev


# ------------------------------------------------------------ leg 3: pins

def test_core_files_hash_pinned_to_base():
    for rel, want in (("argus/backend/interpretation.py",
                       INTERPRETATION_BASE_SHA256),
                      ("argus/backend/storage.py", STORAGE_BASE_SHA256)):
        got = hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
        assert got == want, f"{rel} drifted from BASE 0c2f922 — the "  \
            "'second methodology touches no Core' claim needs a re-pin"


# ------------------------------------------------- legs 1+2: detect + inert

def test_fakeflow_marker_detected_after_public_registration(store, fakeflow):
    ev = _ingest(store, "mm-1", f"booted under {MARKER} — inert demo")
    rec = store.latest_interpretation("mm-1")   # ingest already ran scan_run (R-J)
    assert rec["methodology"] == METHODOLOGY_ID
    assert {"type": "fingerprint", "ref": ev["event_id"],
            "value": MARKER} in rec["evidence"]


def test_superpowers_attribution_unmoved(store):
    """INERTNESS half A: a real superpowers marker run interprets the
    SAME whether or not fakeflow is registered — no attribution drift,
    no evidence-order change."""
    ev = _ingest(store, "sp-1", "ran a skill_view superpowers:brainstorming",
                 kind="tool_call", name="skill_view")
    base = store.latest_interpretation("sp-1")
    assert base["methodology"] == "superpowers"
    register()
    try:
        assert scan_run(store, "sp-1", {}) is None, \
            "fakeflow must not re-judge an existing superpowers run"
        again = store.latest_interpretation("sp-1")
        assert again["methodology"] == base["methodology"]
        assert again["evidence"] == base["evidence"]
    finally:
        unregister()
    # marker-free run never resolves to the fake, either way
    _ingest(store, "pl-1", "plain prose, nothing registered sees this")
    assert store.latest_interpretation("pl-1")["methodology"] is None


def test_unregister_reverts_honestly(store):
    """INERTNESS half B: withdrawal is total — the projection goes back
    to unrecognized and the FINGERPRINTS aggregate returns to its
    built-in identity (the process-global hygiene test_backend_
    interpretation.py pins)."""
    from argus.backend.interpretation import FINGERPRINTS
    from argus.backend import runtimes_registry
    baseline = dict(runtimes_registry.fingerprints())
    assert METHODOLOGY_ID not in baseline
    register()
    try:
        assert METHODOLOGY_ID in runtimes_registry.fingerprints()
        _ingest(store, "mm-2", f"{MARKER} while registered")
        assert store.latest_interpretation("mm-2")["methodology"] == METHODOLOGY_ID
    finally:
        unregister()
    assert runtimes_registry.fingerprints() == baseline
    # a NEW judgment after withdrawal must not see fakeflow: re-scan by
    # appending a fresh event (ingest re-runs scan_run, R-J) — the
    # methodology returns to None (evidence keeps the honest fingerprint
    # of the still-registered superpowers adapter, fakeflow contributes
    # nothing).
    _ingest(store, "mm-2", f"{MARKER} again after withdrawal", seq=1)
    rec = store.latest_interpretation("mm-2")
    assert rec["methodology"] is None          # honest unrecognized


def test_map_file_is_data_not_code(fakeflow):
    """The map-file leg of the fixture: the registry reads
    maps/fakeflow.toml through the SAME public face every runtime map
    uses — proof the methodology integration needs only registration
    DATA (pattern + toml), never a code path."""
    from argus.backend import runtimes_registry
    tool_map, version = runtimes_registry.tool_map_for("fakemethodsource")
    assert version == "fakeflow-v1"
    assert tool_map == {"fakeflow_review": "REVIEW", "fakeflow_run": "EXECUTE"}

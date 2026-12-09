"""v0.0.11 L2 — DeviationSource.contract_sha null-channel knife tests.

Hazard-sweep L2 (docs/evidence/v011-bladeB/hazard-sweep.md §3-L2): the
Unverified tail-container selector (deviations.unverified_rows) could
name a run-tail window whose load result never landed — windows.py's
「result never landed carries NO contract_sha」 law admitted the
channel and the code's own falsiness guards (deviations.py
``if s["contract_sha"]`` / ``else []``) proved the author saw it.
Applied OpenAPI Appendix A (owner 12/09 ruling, knife 9299108) declares
``DeviationSource.required: [window, contract_sha, evidence]`` with
``contract_sha`` a NON-NULLABLE string pattern — so a null on that face
is a contract breach, never an honest absence.

Fix law (schema-spec §3 source row: contract_sha = the contract of the
NAMED window's own declared domain): when the run's last window owns no
declared domain the container steps back to the last window that DOES.
Under an open gate 2 (carrier probe) the step-back always exists; the
whole wire-visible corpus space where the tail already carries a sha is
byte-identical to the pre-fix face (golden zero-drift legs).

Families:
① unit: no-sha tail + earlier contract window -> source names the
   contract window (sha, ordinal, bounds) — the L2 channel, closed;
② unit: fully contract-less window list stays wire-dark (carrier probe
   False) and the pure-function defensive face keeps the old shape
   (never fabricates a sha here — nothing reaches the wire);
③ end-to-end: a synthetic corpus (real ingest -> storage -> run_detail)
   that DOES reach the channel pre-fix: one landed skill_view load with
   a declared-but-unexecuted verification + a trailing unanswered
   skill_view call. Wire payload asserted schema-clean against the
   APPLIED contracts/argus.openapi.yaml components.
"""
import hashlib
import json
from pathlib import Path

import pytest
import yaml
import jsonschema

from argus import deviations
from argus.backend.ingest import ingest_events
from argus.backend.query import run_detail
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_MD = (ROOT / "tests" / "fixtures" / "skills" /
              "fake-user-skill" / "SKILL.md")
SPEC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text(
    encoding="utf-8"))
COMPONENTS = SPEC["components"]["schemas"]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _deref(node):
    """Inline the component's $refs (single-document, no cycles in the
    deviation family)."""
    if isinstance(node, dict):
        if "$ref" in node:
            return _deref(COMPONENTS[node["$ref"].rsplit("/", 1)[-1]])
        return {k: _deref(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_deref(v) for v in node]
    return node


def _win(ordinal, lo, hi, skill, contract_sha):
    return {"load_ordinal": ordinal, "seq_lo": lo, "seq_hi": hi,
            "skill_id": skill, "contract_sha": contract_sha,
            "load_event_id": None, "result_event_id": None}


SHA_F = "f" * 64
SHA_A = "a" * 64


# ===================================================== ① channel, unit face
def test_l2_tail_without_contract_steps_back_to_last_contract_window():
    """W2 (tail) never got its load result -> owns no declared domain
    (windows.py law); the Unverified source names W1 — W1's bounds,
    ordinal and sha. contract_versions follows the source (⋃ law §4)."""
    wins = [_win(1, 1, 5, "s", SHA_F), _win(2, 5, None, "s", None)]
    rows = deviations.unverified_rows([("test", None, "S2")], wins, "s")
    assert len(rows) == 1
    src = rows[0]["sources"][0]
    assert src["contract_sha"] == SHA_F
    assert src["window"] == {"load_ordinal": 1, "seq_lo": 1, "seq_hi": 5}
    assert rows[0]["contract_versions"] == [{"sha": SHA_F,
                                             "load_ordinal": 1}]
    jsonschema.validate(rows[0], _deref(COMPONENTS["DeviationEntry"]),
                        format_checker=jsonschema.FormatChecker())


def test_l2_multi_contract_windows_still_step_to_the_latest_one():
    """Step-back lands on the LAST window that carries a contract, not
    the first: W3 sha-less -> W2 (later than W1) owns the container."""
    wins = [_win(1, 1, 5, "s", SHA_F), _win(2, 5, 9, "s", SHA_A),
            _win(3, 9, None, "s", None)]
    rows = deviations.unverified_rows([("test", None, "S2")], wins, "s")
    src = rows[0]["sources"][0]
    assert src["contract_sha"] == SHA_A
    assert src["window"]["load_ordinal"] == 2


def test_l2_tail_with_contract_untouched_zero_drift():
    """Every corpus shape that existed before this knife (tail carries
    a sha) keeps the EXACT pre-fix face: container == tail."""
    wins = [_win(1, 1, 5, "s", SHA_F), _win(2, 5, None, "s", SHA_A)]
    rows = deviations.unverified_rows([("test", None, "S2")], wins, "s")
    src = rows[0]["sources"][0]
    assert src["contract_sha"] == SHA_A
    assert src["window"]["load_ordinal"] == 2
    assert rows[0]["contract_versions"] == [{"sha": SHA_A,
                                             "load_ordinal": 2}]


# ============================================== ② wire-dark defensive face
def test_l2_all_windows_contractless_is_wire_dark_and_unfabricated():
    """No window carries a contract => gate 2 is CLOSED (probe pinned
    below and at test_v011_deviations.py) => this face never reaches the
    wire. The pure function keeps the honest pre-fix shape: tail named,
    contract_sha null ON THE DERIVE FACE ONLY, contract_versions [] —
    never a fabricated sha."""
    wins = [_win(1, 1, None, "s", None)]
    assert deviations.carrier_available(wins) is False
    rows = deviations.unverified_rows([("test", None, "S2")], wins, "s")
    assert rows[0]["sources"][0]["contract_sha"] is None
    assert rows[0]["contract_versions"] == []


# ============================================== ③ end-to-end: wire evidence
class Run:
    """One canonical run (q_p6 kit shape, local so this file stays
    self-contained): seq-ordered events + history-arm raw twins."""

    def __init__(self, run_id, dataset="live", runtime="hermes"):
        self.events, self.twins, self._seq = [], [], 0
        self.run_id, self.dataset, self.runtime = run_id, dataset, runtime

    def add(self, kind, payload):
        self._seq += 1
        eid = new_event_id()
        ev = {"event_id": eid,
              "occurred_at": "2026-12-09T00:00:%02d+00:00" % min(self._seq,
                                                                 59),
              "source": {"runtime": self.runtime,
                         "native_id": f"n{self._seq}",
                         "native_type": "probe",
                         "raw_ref": f"raw://{self.dataset}/{eid}"},
              "trace": {"run_id": self.run_id}, "seq": self._seq,
              "kind": kind, "payload": payload,
              "metadata": {"origin": "test"}}
        self.events.append(ev)
        return ev

    def skill_load(self, skill_arg, full_text):
        self.add("tool_call", {"name": "skill_view",
                               "args_excerpt": json.dumps({"name": skill_arg})})
        res = self.add("tool_result", {"name": "skill_view", "ok": True,
                                       "text_excerpt": full_text[:400]})
        self.twins.append({"ref": res["source"]["raw_ref"],
                           "raw": {"raw_id": res["source"]["raw_ref"],
                                   "received_at": res["occurred_at"],
                                   "dataset_id": self.dataset,
                                   "runtime": self.runtime,
                                   "native_id": res["source"]["native_id"],
                                   "payload": {"session_id": "s1",
                                               "role": "tool",
                                               "tool_name": "skill_view",
                                               "content": full_text}}})

    def ingest(self, store, origin="live"):
        batch = {"events": list(self.events), "origin": origin,
                 "_raw_twins": self.twins}
        code, body = ingest_events(store, batch)
        assert code == 200, body


@pytest.fixture()
def store(tmp_path):
    return Store(tmp_path / "argus.db")


def _l2_corpus():
    """The three-joint trigger (hazard-sweep §3-L2): a window WITH a
    contract declaring an unexecuted verification (S2 fires) PLUS a
    LATER load whose result never lands (tail owns no domain)."""
    text = FIXTURE_MD.read_text(encoding="utf-8")
    r = Run("run-l2")
    r.add("run_started", {"title": "L2 null-channel corpus"})
    r.skill_load("fake-user-skill", text)
    r.add("tool_call", {"name": "read_file",
                        "args_excerpt": json.dumps({"path": "notes.md"})})
    r.add("run_status", {"status": "done"})
    r.add("tool_call", {"name": "skill_view",
                        "args_excerpt": json.dumps(
                            {"name": "fake-user-skill"})})   # never lands
    return r, sha(text)


def test_l2_wire_synthetic_corpus_carries_no_null_contract_sha(store):
    """The synthetic corpus reaches the (pre-fix) channel end-to-end and
    the wire face is now schema-clean: the Unverified source names the
    landed load's window with its real sha — key present, string,
    matching the pattern."""
    r, corpus_sha = _l2_corpus()
    r.ingest(store)
    detail = run_detail(store, "run-l2")
    devs = detail[deviations.DEVIATIONS_KEY]
    unv = [d for d in devs if d["kind"] == "Unverified"]
    assert unv, "corpus must produce the Unverified row"
    src = unv[0]["sources"][0]
    assert "contract_sha" in src
    assert src["contract_sha"] == corpus_sha
    assert isinstance(src["contract_sha"], str)
    assert src["window"]["load_ordinal"] == 1
    # the pre-fix breach shape is GONE from the payload:
    for row in devs:
        for s in row["sources"]:
            assert s["contract_sha"] is not None, \
                "L2 channel reopened: null contract_sha on the wire"


def test_l2_wire_payload_validates_against_applied_openapi(store):
    """Whole-deviations payload of the L2 corpus passes the APPLIED
    Appendix A nodes (DeviationEntry + nested DeviationSource/
    ContractWindow) — the exact components at contracts/
    argus.openapi.yaml @ the Blade-B tip."""
    r, _ = _l2_corpus()
    r.ingest(store)
    detail = run_detail(store, "run-l2")
    entry = _deref(COMPONENTS["DeviationEntry"])
    for row in detail[deviations.DEVIATIONS_KEY]:
        jsonschema.validate(row, entry,
                            format_checker=jsonschema.FormatChecker())

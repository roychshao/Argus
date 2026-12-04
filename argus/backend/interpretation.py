"""Interpretation engine — canonical events (+ raw full text) -> interpretation
records (v0.0.3 blade 3/8, Task 4).

The whole of contracts/semantic-pipeline.md made callable: the field table is
§Record, the two evidence types are §Evidence, the projection rules are
§Resolution, the raw hop is §Full-Text, the declared channel is §Declared,
append-only re-judgment is §Revision and the dev_activity ladder is
§Dev-Activity. ADR-0001 separates this layer from the fact stream; ADR-0002
makes its evidence purely deterministic — no confidence scores anywhere.

Evidence collection (controller rulings R-A..R-F, this blade):

* fingerprint — regexes live in ``FINGERPRINTS`` (v0.0.4 T1: the live
  aggregate of the RuntimeRegistry's registered fingerprint slices); the
  ``superpowers`` pattern
  IS the adapter's ``_MARKER_RE`` object, crossed once in
  ``runtimes_registry`` and never re-compiled
  (tests/test_superpowers_adapter.py guards single source of truth). Matching
  runs against the RAW payload of each canonical event's twin
  (``Store.get_raw``, JSON-dumped) — never against canonical excerpts:
  every cap (goal 500 / args 200 / result 400 / text 2000) is a known
  false-negative source (§Full-Text, ruling: the raw hop is the contract's
  point). Each hit yields ``{"type": "fingerprint", "ref": <canonical
  event_id whose raw_ref reaches the row>, "value": <matched marker>}``
  (R-A), deduped on identical value+ref.
* declared — a run maps to the declared tables through the ``dataset_id`` of
  its rows (raw_ref / raw row, storage-policy §1/§2) and the ``runtime`` of
  its sources; ``[dataset]`` wins over ``[runtime]`` (R-F). A hit yields
  ``{"type": "declared", "ref": "config://declared", "value": <name>}``.

Methodology resolution (R-C): any fingerprint hit -> that adapter id; else a
declared name that IS a registered fingerprint id -> that id (declaration
corroborates registration); else ``None`` — an unregistered declaration
projects ``unrecognized`` but its evidence item stays on the record
(§Resolution: data is never dropped or mislabeled).

dev_activity (R-D): no activity_index rows -> ``None`` (absence is not
false); any non-UNKNOWN category -> ``True``; rows but all UNKNOWN ->
``False`` (§Dev-Activity ladder — population of the index is Task 5's wire).

Revision (R-B, extended v0.0.6 T2): compare the fresh result against
``latest`` on ``(methodology, dev_activity, recognition)`` ONLY —
evidence-only drift is recalculation, not re-judgment, and appends nothing
(replay stability); steps/verification-hints are query-time derivations and
deliberately NOT in the tuple (§5.2 builder-check #6). A change appends a
new record with ``supersedes`` pointing at the previous end of the chain
(§Revision: never mutate in place). ``scan_run`` returns the appended record
dict, or ``None`` when nothing changed. Old (pre-ALTER) records carry
recognition NULL: the next append-time judgment writes the value alongside
(§5.4 NULL backfill — reads never rewrite).

Pure read/append against the Task-2 Store; no HTTP surface in this blade.
"""
import json
import re
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from .. import steps
from ..events import new_event_id
from . import runtimes_registry as _registry
from .storage import Store, json_bytes_default

__all__ = ["FINGERPRINTS", "PRODUCED_BY", "DECLARED_REF",
           "scan_run", "load_declared"]

#: adapter id -> deterministic marker regex (§Evidence table). The registered
#: set IS this dict's keys (R-C). v0.0.4 T1: it is the registry's LIVE
#: aggregate object — runtime modules register slices through
#: RuntimeSpec.fingerprints (hermes contributes ``superpowers``, whose
#: pattern IS the adapter's _MARKER_RE object — crossed in
#: runtimes_registry, never re-compiled here; tests pin the identity), and
#: a test-time third-party registration appears here without import.
FINGERPRINTS: dict[str, re.Pattern] = _registry.fingerprints()

#: v0.0.7.1 T5 closeout BUMP (review-directed): the scan JUDGMENT changed
#: this line (v0.0.7.1 T1 — the R-C conflicts lift feeds `conflicts` to
#: the ladder and a run can now PROJECT the fifth state `ambiguous`
#: instead of a collapsed `recognized`), so the producer stamp moves
#: @0.0.6 -> @0.0.7.1 (v0.0.6 T2 precedent: the stamp rides a scan-logic
#: change, not the release label). Replay stability is UNTOUCHED: the
#: §Revision comparison tuple is (methodology, dev_activity,
#: recognition) only — re-scanning a same-judgment run still appends
#: NOTHING (R-B; test_revision_idempotent_* pins ride on unchanged).
#: storage.py carries ZERO diff vs refs/tags/v0.0.7^{commit} (git
#: diff-checked in T5, cited in the CHANGELOG) — no DDL/schema touch, so
#: the storage plane needs no re-pin at all: the trio follows the CODE,
#: not the calendar.
PRODUCED_BY = "argus-backend/interpretation@0.0.7.1"
DECLARED_REF = "config://declared"

_PAGE = 500  # canonical_by_run page size — scans page until exhausted


def _utc_now_iso() -> str:
    """UTC wall clock, record-creation instant (§Record). Seam for tests."""
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------- declared file


def load_declared(path: Path) -> dict[str, str]:
    """Parse `$ARGUS_DATA/declared.toml` (§Declared) into a flat
    key -> methodology-name map; [dataset] entries are inserted last so the
    more precise declaration wins an identical-key tie (R-F).

    Missing file, missing section, or unreadable TOML = no declarations ({}):
    the channel is an optional enhancement, never a precondition — this
    function MUST NOT raise on absent/broken input."""
    try:
        with Path(path).open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    out: dict[str, str] = {}
    for section in ("runtime", "dataset"):
        sec = data.get(section)
        if isinstance(sec, dict):
            out.update({str(k): v for k, v in sec.items() if isinstance(v, str)})
    return out


# ------------------------------------------------------------------- internals


def _run_events(store: Store, run_id: str) -> list[dict]:
    """Every canonical event of one run, seq-ascending, paged to exhaustion."""
    events: list[dict] = []
    after: int | None = None
    while True:
        page = store.canonical_by_run(run_id, after_seq=after, limit=_PAGE)
        if not page:
            return events
        events.extend(page)
        after = page[-1]["seq"]


def _fingerprint_hits(store: Store, events: list[dict]):
    """Scan each event's RAW twin full text (§Full-Text); returns
    (evidence items in (seq, adapter, marker) order, hit adapter ids).

    The sweep target is ``json.dumps(store.get_raw(event_id).payload)`` —
    canonical message.text/args_excerpt are NEVER consulted: the caps that
    make them lossy are this contract's registered false-negative source."""
    evidence: list[dict] = []
    seen: set[tuple] = set()
    adapters: list[str] = []
    for ev in events:
        raw = store.get_raw(ev["event_id"])
        if raw is None:
            continue  # honest absence: an orphan canonical is no evidence
        text = json.dumps(raw["payload"], default=json_bytes_default)
        for adapter in sorted(FINGERPRINTS):
            for marker in sorted(FINGERPRINTS[adapter].findall(text)):
                # R-A dedupe: identical value+ref appears exactly once
                key = ("fingerprint", ev["event_id"], marker)
                if key in seen:
                    continue
                seen.add(key)
                evidence.append({"type": "fingerprint",
                                 "ref": ev["event_id"], "value": marker})
                adapters.append(adapter)
    return evidence, adapters


def _declared_name(events: list[dict], declared: dict[str, str]) -> str | None:
    """Run -> declared-key resolution with §Declared precedence: any row's
    dataset_id (parsed from raw_ref, storage-policy §1) wins; failing that,
    the run's source runtime id. Deterministic: keys checked sorted."""
    if not declared:
        return None
    datasets: set[str] = set()
    runtimes: set[str] = set()
    for ev in events:
        ref = ev["source"]["raw_ref"]
        datasets.add(ref[len("raw://"):].rsplit("/", 1)[0])
        runtimes.add(ev["source"]["runtime"])
    for key in sorted(datasets):
        if key in declared:
            return declared[key]
    for key in sorted(runtimes):
        if key in declared:
            return declared[key]
    return None


def _dev_activity(store: Store, run_id: str) -> bool | None:
    """§Dev-Activity ladder (R-D): no rows -> None (absence never becomes a
    value); any non-UNKNOWN category -> True; rows but all UNKNOWN -> False."""
    acts = store.activities_for_run(run_id)
    if not acts:
        return None
    return any(a["category"] != "UNKNOWN" for a in acts)


# ------------------------------------------------------------------- scan_run


def scan_run(store: Store, run_id: str,
             declared: dict[str, str] | None = None) -> dict | None:
    """Re-judge one run from deterministic evidence; append iff the judgment
    changed. Returns the appended §Record dict, or None (identical
    (methodology, dev_activity, recognition) to latest — steps recomputed is
    not a revision, §Revision idempotency / ruling R-B as extended v0.0.6)."""
    events = _run_events(store, run_id)
    evidence, fp_adapters = _fingerprint_hits(store, events)

    name = _declared_name(events, declared or {})
    if name is not None:
        item = {"type": "declared", "ref": DECLARED_REF, "value": name}
        if item not in evidence:
            evidence.append(item)

    if fp_adapters:
        methodology = min(fp_adapters)  # R-C: a fingerprint hit decides; the
        #  single PROJECTION stays deterministic by adapter id (v0.0.6
        #  behaviour, untouched) — but v0.0.7.1 T1 (C4) no longer lets that
        #  min() silently COLLAPSE a multi-adapter conflict: the distinct
        #  STRONG-evidence adapters ride to the ladder as `conflicts` and
        #  the run projects the fifth state `ambiguous` instead of a
        #  borrowed single-methodology `recognized` (R13: additive state,
        #  methodology column semantics unchanged).
    elif name in FINGERPRINTS:
        methodology = name  # declared corroborates a registered adapter
    else:
        methodology = None  # unrecognized projection; evidence keeps the rest

    strong_adapters = set(fp_adapters)
    if name in FINGERPRINTS:
        strong_adapters.add(name)
    conflicts = (sorted(strong_adapters)
                 if len(strong_adapters) > 1 else None)

    dev = _dev_activity(store, run_id)
    # v0.0.6 §5.4: the orthogonal observation-completeness judgment.
    # methodology_resolved is exactly the R-C conclusion being non-None
    # (fingerprint OR registered-declared); the ladder itself lives in
    # argus/steps.py (pure, I/O-free). v0.0.7.1 T1 adds the conflicts
    # signal (len>1 distinct STRONG adapters, else None — None keeps the
    # ladder byte-identical to v0.0.6).
    recognition = steps.classify_recognition(
        events, methodology_resolved=(methodology is not None),
        conflicts=conflicts)

    latest = store.latest_interpretation(run_id)
    if (latest is not None
            and (latest["methodology"], latest["dev_activity"],
                 latest.get("recognition")) == (methodology, dev,
                                                recognition)):
        return None

    rec = {
        "interpretation_id": new_event_id(),
        "run_id": run_id,
        "methodology": methodology,
        "dev_activity": dev,
        "recognition": recognition,
        "evidence": evidence,
        "supersedes": latest["interpretation_id"] if latest else None,
        "produced_by": PRODUCED_BY,
        "created_at": _utc_now_iso(),
    }
    store.put_interpretation(rec)
    return rec

"""Argus v0.0.11 A3 — deviation read-face engine (plan §1-A3 ②).

declared × observed diff adjudicated PER (assertion_row, W_k) — the
window is the sole judgment coordinate (schema-spec §2/§4; Model B kept
whole by REV5 §0.1/§2.3). Field shapes ride the A0 schema home
(``2026-12-08-argus-schema-spec.md`` in the plans docs dir — §3 sources,
§4 deviation row, §5 verification planes); this module is an
implementer, not a second definition point (§9 discipline: cites only).

Law anchors (cite-only, no restatement):
  * Missing = four-condition conjunction, simultaneously (schema-spec
    §4.1; REV5 §1.2). Status is not the gate, coverage is (§4.1 closing).
  * COMPLETION_COVER has ONE definition point here (§4.2): form 1
    run-terminal (closes ONLY the last attempted window, never
    retro-fires); form 2 ledger = CONSTANT-FALSE — see
    ``_ledger_completion_cover`` (LIMIT-1 dark-by-law); form 3 does not
    exist (an ending load defines a right bound, not completion — every
    ``¬COVER`` degradation below is the honest ``not_observed`` display
    state, never a negative verdict, §11 wording law).
  * Skipped := ``¬OBS_W(S) ∧ FLOW_W(S)`` — both quantifiers strictly
    inside one window (schema-spec §4.3 Skipped law; REV4 §2.3/§2.5-3,
    kept by REV5 §2.3 closing).
  * Inert-window law: a window with zero grammar-row hits fires NO
    absence-type row (schema-spec §4.3; REV4 §2.5 law 2).
  * Coalescing law: row identity = ``(skill_id, assertion_row_key,
    kind)``; multi-window firings merge into ONE row with per-window
    evidence as ``sources[]`` (schema-spec §3/§4.3; REV4 §2.5 law 1).
    Same row_key, different kind => two rows. Cross-version sameness is
    the normalized TEXT only, ordinal never participates, and the merge
    result affects coalescing, never per-window judgment (§4.3 比較律;
    REV4 §2.6).
  * Verification = three planes over one chain (schema-spec §5; REV5
    §4.1): PLANE-1 ``class(V,A)`` per-coordinate single value under
    S0 ▸ S4 ▸ S3 ▸ S1 ▸ S2 (REV4 §4.1/§4.2 — definitions and the
    chain carried unchanged, 「零變動」 per REV5 §0.1); PLANE-2
    ``occurrences[]`` FULL multiset, a passed row NEVER offsets a
    failed row (§15 conflict law 4A same source, REV5 §5-7); PLANE-3
    ``aggregate`` ∈ {passed, failed, mixed, no-result} derived at READ
    time — the record plane ships zero diff. Deviation firing ⇔ S2∨S3
    (placement rulings unchanged, schema-spec §5 row 2).
  * E-3 observation gate (kept, merged into this knife — BASE §D.2
    row E-3; contracts §22.8/§18): skill-plane faces ride the
    grammar_scoped gate — registered grammar + at least one verbatim
    hit render honestly under an UNRECOGNIZED identity; the §18
    red line (identity fields never written from here) is STRUCTURAL:
    this module never names, reads for judgment, or writes the identity
    plane (source-scan pins in tests/test_v011_deviations.py).

WIRE PRESENCE — TWO-GATE DARK LAW (schema-spec §8; plan §0-2, §6-2;
F-A1-R1 ordering constraint) — FLIP PROTOCOL:
  gate 1 (feature flag): ``DEVIATIONS_WIRE`` — module-level, ships
    False. Flipping it is ONLY legal inside a SEPARATE owner-approved
    knife (Z-R: flag flip + famA/famC re-pin table, LIMIT-4). No other
    knife, test or report may set the shipped default.
  gate 2 (carrier-availability probe): ``carrier_available()`` — the
    run must actually carry a skill window whose load pinned a
    contract-grade raw-face sha. Per F-A1-R1 the Z-R flip is ORDERED
    AFTER the Z-CAR full-text-carrier amendment (the live arm's sha
    today rides a truncated raw face — A1 report); the probe keeps a
    flag flip ALONE incapable of lighting rows on non-contract-grade
    carriers, so the flip is a two-knife sequence by construction:
    Z-CAR first (carrier), Z-R second (flag + re-pin table).
  ``deviations_wire_open`` = gate1 AND gate2. Flag off => the derive
    may compute (golden 不驚動 How: derive-layer only) and NOTHING is
    serialized: RunDetail keys stay ABSENT (never null, never empty
    arrays — iron law 2). In-process monkeypatch of gate 1 in tests
    proves the lit SHAPE only; it never ships.

  FLIP LEDGER (this protocol's own bookkeeping — the ONLY legal place
    to record a gate-1 movement): knife Z-R STAGE 1 (owner ruling
    12/09: two-phase illumination — gate 1 lit ALONE, gate 2 untouched
    and unfalsified) flipped ``DEVIATIONS_WIRE`` False -> True as a
    single-assignment, reversible constant edit; the shipped default
    is now True. Gate 2 stays FACTORY: ``carrier_available()`` carries
    ZERO diff — a run without a contract-grade carrier load still
    serializes NOTHING under the lit flag (the probe, not the flag,
    owns that absence). Stage 2 (owner verdict pending): the A1
    ``SKILL_CONTRACTS_WIRE`` face + the famA/famC re-pin table
    (LIMIT-4) — NOTHING in this file moves before that ruling.
    Rollback law: reverting this knife is the one-line re-set
    ``DEVIATIONS_WIRE = False`` — every wire face returns
    byte-identical to the pre-flip state (proved in
    docs/evidence/v011-zr/stage1/, no surgery).

A4 SEAM (E-1 sequences engine, plan §1-A4 — DELIVERED by knife A4 as
argus/sequences.py; zero signature change here, zero A3 rework, exactly
as this seam was cut):
  * Observation attribution flows through the observer protocol below
    (``observe(skill_id, window, events)`` / ``detector(...)`` /
    ``contradictions(...)``). A3 ships two implementations over shipped
    surfaces: ``TableObserver`` (evidence-class grammar rows flattened
    from the caller-supplied step tables — the same class semantics
    steps.derive_step_layers's window_events/class_hits already ship,
    with the window predicate swapped to the schema-spec §2 membership
    test) and ``RuleObserver`` (row_key -> predicate over one event —
    the fake-corpus form, and exactly the shape A4's sequence-grammar
    provider will deliver). A4 plugs in behind the SAME three methods:
    no signature change in this module, no A3 rework.
  * Out-of-Order fires from declaration ordinals × first-observed seq
    per window (shipped order facts; E-1 rev3 L-T1 strict integer seq,
    L-T2 window membership — ⊑ never binds window semantics).
  * Modified is emitted ONLY from contradiction evidence an observer
    reports via ``contradictions()`` — the forbid-as-abuse law (REV4
    §2.3 Modified axis; plan §1-A4 「forbid 零列」): a claim alone never
    makes a Modified row. A3's shipped observers report none (the
    artifact-face declared-path vocabulary has no carrier yet — the
    forbid/require clauses are A4), so the arm is exercised through the
    seam in tests and empty in production.
"""
from __future__ import annotations

from argus import skill_parser, steps
from argus import windows as _w

__all__ = [
    "DEVIATIONS_KEY", "DEVIATIONS_WIRE", "COVERAGE_UNDECIDED_MARKER",
    "deviations_wire_open", "carrier_available",
    "TableObserver", "RuleObserver",
    "derive_deviation_rows", "complete_cover", "classify_coordinate",
    "aggregate_of", "occurrences_of", "verify_planes", "unverified_rows",
    "unverified_for_run",
    "observation_gate_grammar_scoped", "declared_verification_targets",
]

#: the RunDetail optional read key (schema-spec §8; the staged openapi
#: node = spec 附錄 A DeviationEntry — NOT applied to contracts/* here).
DEVIATIONS_KEY = "deviations"

#: wire gate 1. Z-R STAGE 1 FLIP (owner ruling 12/09, two-phase
#: illumination): shipped True. This assignment is the ONLY shipped value
#: of gate 1 in the repository (single-surface, reversible — set False to
#: restore every pre-flip wire face byte-for-byte; see docstring FLIP
#: LEDGER). Gate 2 (``carrier_available()``) is UNTOUCHED and keeps
#: gate-2-only faces absent by construction. Flipping here = knife Z-R
#: only (FLIP PROTOCOL); no other knife, test or report moves this line.
DEVIATIONS_WIRE = True

#: the LIMIT-1 TBD marker text (schema-spec §4.2 form-2 row / §0 TBD-1);
#: a grep pin proves it stays welded to the constant-false arm.
COVERAGE_UNDECIDED_MARKER = "coverage-mapping: UNDECIDED"

_ORDER_SEP = "\u227a"           # ≺ — order-face row_key connector (§4.3)

#: the window's own load-pair events never self-evidence (marker 只定位
#: law mirrored from the shipped window_events: the invocation LOCATES
#: the window; activity evidence is what it does NOT include).
_LOAD_EVENT_KEYS = ("load_event_id", "result_event_id")


def _carriage_events(window, events):
    skip = {window.get(k) for k in _LOAD_EVENT_KEYS if window.get(k)}
    return [ev for ev in events
            if _w.in_window(window, ev.get("seq", 0))
            and ev.get("event_id") not in skip]

#: absence-type kinds (the inert-window law's quantifier domain,
#: schema-spec §4.3: these never fire in a zero-hit window).
_ABSENCE_KINDS = frozenset({"Missing", "Skipped"})


# ------------------------------------------------------------- wire gates
def carrier_available(windows) -> bool:
    """Gate 2 (two-gate dark law, docstring): this run carries at least
    one skill window whose load pinned a contract sha — a real declared
    domain, contract-grade by the raw:// hop. Structural, per-run, zero
    config; with no carrier there is nothing to serialize even under a
    lit gate 1."""
    return any(w.get("contract_sha") for w in windows)


def deviations_wire_open(windows) -> bool:
    """Both gates required; flag off => False regardless of carriers
    (absence-by-darkness; the byte-identity pin TC-dark in
    tests/test_v011_deviations.py)."""
    return bool(DEVIATIONS_WIRE) and carrier_available(windows)


# ------------------------------------------------------ completion coverage
def _ledger_completion_cover(assertion_row, window, events):
    """COMPLETION_COVER form 2 (ledger) — CONSTANT FALSE, dark by law.

    LIMIT-1 (plan 卷首; REV5 §1.3-C and §2.1 form 2; contracts §22.2):
    no existing contract defines a completion-scope -> assertion-row
    coverage mapping, so this arm can NEVER fire. The encoding is a
    literal False — NOT an if-status branch in disguise (plan §1-A3:
    「非 if-status 偷渡」): there is no mapping table, no mapping
    carrier, no mapping-shaped read of completion lines anywhere in
    this module (source pin: grep of the mapping vocabulary hits zero).
    coverage-mapping: UNDECIDED (owner-pending) — lighting this arm is
    the independent future knife Z-L whose parent is the owner-funded
    mapping amendment (schema-spec §0 TBD-1, §4 Z-L register).
    """
    return False


def complete_cover(*, is_last_attempted, ended, latest_status,
                   positive_completion_evidence,
                   assertion_row=None, window=None, events=()):
    """COMPLETION_COVER(S, W) — the ONE definition point (schema-spec
    §4.2; REV5 §2.1). Returns ``(covers, form)``.

    Form 1 run-terminal: W == the last ATTEMPTED window ∧ ENDED ∧ the
    latest terminal == done ∧ positive completion evidence — closes
    THAT window only; earlier windows are never retro-judged (REV5
    §2.2-1, §1.4 row e). Form 2 ledger: constant-false (above; the
    branch below is structurally dead, kept as the single named seam
    the Z-L amendment lands on). Form 3 does not exist: the next load
    only ends a window (``window['seq_hi'] is not None`` is the
    ended-by-reload fact — right bound, never completion)."""
    if (is_last_attempted and ended and latest_status == "done"
            and positive_completion_evidence):
        return True, "run-terminal"
    if _ledger_completion_cover(assertion_row, window, events):   # dead
        return True, "ledger"
    return False, None


# --------------------------------------------------------------- observers
class RuleObserver:
    """row_key -> predicate(one event) grammar rows: the fake-corpus
    form the CR-4-shaped fixtures use, and the exact delivery shape of
    A4's sequence-grammar provider through the same protocol.
    ``detector`` answers per row — a row with no grammar row has NO
    detector, so Missing condition 2 (DET) fails honestly (BASE M3
    「無偵測器」 family, schema-spec §1 steps_status cite).
    """

    def __init__(self, rules=None, contradictions=None):
        #: rules: {row_key: callable(event) -> bool | None} — a None
        #: predicate is a REGISTERED grammar row that matches nothing in
        #: this corpus: detector present (DET true), observation empty —
        #: the honest shape REV5 §1.2 condition 2 distinguishes.
        self._rules = dict(rules or {})
        self._contradictions = list(contradictions or ())

    def detector(self, skill_id, row_key):
        return row_key in self._rules

    def observe(self, skill_id, window, events):
        hits = {}
        inside = _carriage_events(window, events)
        for row_key, pred in self._rules.items():
            if pred is None:
                continue
            got = [ev for ev in inside if pred(ev)]
            if got:
                hits[row_key] = got
        return hits

    def contradictions(self, skill_id, window, events):
        """[{row: <row view>, event: <carrying event>}] — seam-only in
        A3 (forbid-as-abuse law, module docstring)."""
        return [c for c in self._contradictions
                if _w.in_window(window, c["event"].get("seq", 0))]


class TableObserver:
    """The SHIPPED-facts observer: evidence-class grammar rows flattened
    from caller-supplied step tables (plain data — the BACKEND mount
    reads the profile registry; this module performs zero registry
    lookups and names zero methodologies). Class-hit semantics mirror
    the shipped class_hits machinery of steps.derive_step_layers (same
    kinds table, same command probes, same skill-marker law) with the
    window predicate = schema-spec §2 membership (L-T2)."""

    def __init__(self, step_tables, *, markers_by_event=None,
                 raw_sweep=None):
        #: step_tables: iterable of {skill: [rows with title/evidence]}
        self._rows = {}                 # row_key -> [evidence classes]
        for table in step_tables or ():
            for rows in (table or {}).values():
                for row in rows or ():
                    key = skill_parser._row_key(row.get("title") or "")
                    if key:
                        self._rows.setdefault(key, []).extend(
                            row.get("evidence") or ())
        self._markers = markers_by_event or {}
        self._raw = raw_sweep or {}
        self._probes = {"test-run":
                        steps.VERIFICATION_PATTERNS["test-observed"],
                        "git-commit": steps.GIT_COMMIT_PROBE}

    def detector(self, skill_id, row_key):
        return row_key in self._rows    # a registered grammar row exists

    def observe(self, skill_id, window, events):
        hits = {}
        inside = _carriage_events(window, events)
        for row_key, classes in self._rows.items():
            got = [ev for ev in inside if self._class_hit(ev, classes,
                                                          skill_id)]
            if got:
                hits[row_key] = got
        return hits

    def contradictions(self, skill_id, window, events):
        return []                       # A3 ships no artifact-face
                                        # vocabulary yet (A4 seam)

    def _class_hit(self, ev, classes, skill):
        for cls in classes:
            if cls == "skill-marker":
                if any(steps.skill_of(m) != skill
                       for m in self._markers.get(ev["event_id"], ())):
                    return True
            elif (kinds := steps._STEP_CLASS_KINDS.get(cls)) is not None:
                if ev.get("kind") in kinds:
                    return True
            elif (probe := self._probes.get(cls)) is not None:
                if ev.get("kind") == "tool_call":
                    twin = steps._twin_of(self._raw.get(ev["event_id"]))
                    cmd = steps._call_command(ev, twin)
                    if cmd and probe.search(cmd):
                        return True
        return False


# ------------------------------------------------------------- derivation
def derive_deviation_rows(events, win_list, texts, *, observer):
    """Read-time deviation derivation for ONE run (schema-spec §4).

    Inputs: canonical event dicts (ANY order), the §2 windows, the
    caller's ONE raw-twin sweep (``texts``), an observer. Pure over
    data: shuffled input => byte-identical output (every scan sorts by
    (seq, event_id); every collection keyed deterministically — TC-7).

    Returns ``{"deviations": [row...]  (schema-spec §4 shapes),
    "not_observed": [note...]  (step-observation display-state notes —
    NEVER deviations, BASE §C.1), "attempted": {load_ordinal: bool},
    "last_attempted_ordinal": int|None}``.
    """
    evs = sorted(events, key=lambda e: (e.get("seq", 0),
                                        e.get("event_id", "")))
    cache = _w.contract_cache()
    ended = _w.run_ended(evs)
    latest = _w.run_latest_status(evs)
    positive_done = latest == "done"      # the terminal event is the
                                          # done-evidence carrier (§4.2
                                          # form 1, runtime facts)

    # pass 1 — per-window attribution (attempted(W) facts ride it)
    per_win = []
    for win in sorted(win_list, key=lambda x: x["load_ordinal"]):
        parsed = _w.contract_of(win, texts, cache)
        rows = _assertion_rows(parsed)
        hits, det = {}, {}
        if rows and win.get("skill_id"):
            hits = observer.observe(win["skill_id"], win, evs) or {}
            det = {r["row_key"]: bool(
                observer.detector(win["skill_id"], r["row_key"]))
                for r in rows}
        per_win.append({
            "win": win, "rows": rows, "hits": hits, "det": det,
            # attempted(W): grammar-row hits of THIS window's declared
            # domain only (the count is per contract(sha(L_k)); foreign
            # bytes in the span belong to other coordinates).
            "attempted": sum(len(hits.get(r["row_key"]) or ())
                             for r in rows) >= 1,
        })
    tail = _w.last_attempted([p["win"] for p in per_win],
                             [p["attempted"] for p in per_win])

    firings, notes = [], []
    for p in per_win:
        win, rows, hits = p["win"], p["rows"], p["hits"]
        is_tail = tail is not None and tail["load_ordinal"] == \
            win["load_ordinal"]
        for r in rows:
            if hits.get(r["row_key"]):
                # OBS_W hit: S rides observed/claimed and EXITS the
                # absence domain — condition 1 fails and, per REV5
                # §1.1/§1.2-4, the ATTRIBUTION arm (condition 4) is the
                # same mechanical hit, not a cover fact: two proof
                # powers, one row (TC-14a).
                continue
            flow_events = _flow_w(rows, hits, r)
            cover, form = complete_cover(
                is_last_attempted=is_tail, ended=ended,
                latest_status=latest, positive_completion_evidence=
                positive_done, assertion_row=r, window=win, events=evs)
            if flow_events:
                # positive same-window evidence -> Skipped (never also
                # a Missing: the kinds answer different contract
                # questions about one row; here flow pre-empts absence
                # claims, REV4 §2.3 Skipped axis)
                if p["attempted"]:        # inert-window law gate
                    firings.append((("Skipped", r), win,
                                    _source(win, r,
                                            evidence_events=flow_events)))
                continue
            if p["attempted"] and p["det"].get(r["row_key"]) and ended \
                    and cover:
                # conditions 1-4 in one conjunction (schema-spec §4.1):
                # 1 ¬OBS_W above; 2 DET ∧ SCAN(ended, R6 law); 3 COVER;
                # 4 own-carrier exclusion — a cover-carrying event that
                # IS S's observation carrier can never reach here (it
                # would have hit as an OBS, §1.2-4 note).
                firings.append((("Missing", r), win, _source(win, r)))
            elif not cover or not p["det"].get(r["row_key"]):
                # honest degradation on every failed arm (schema-spec
                # §4.2: ¬COVER never rules; §4.1-2: ¬DET never rules)
                note = _not_observed_note(win, r, ended=ended)
                if not p["det"].get(r["row_key"]):
                    note["context"] = "NO DETECTOR REGISTERED FOR THIS ROW"
                elif not p["attempted"]:
                    # inert-window law presentation face (schema-spec
                    # §4.3): zero hits, nothing to judge inside — note
                    # only, never a row.
                    note["context"] = "NO EXECUTION TRACE OBSERVED IN THIS WINDOW"
                notes.append(note)
        # Out-of-Order: same-window pair inversion (REV4 §2.5 law 3);
        # inert windows may still fire POSITIVE rows (the law
        # suppresses ABSENCE-type only).
        firings.extend(_order_rows(win, rows, hits))
        for c in observer.contradictions(win.get("skill_id"), win, evs):
            firings.append((("Modified", c["row"]), win,
                            _source(win, c["row"],
                                    evidence_events=[c["event"]])))
    rows_out = _coalesce(firings)
    return {"deviations": rows_out, "not_observed": notes,
            "attempted": {p["win"]["load_ordinal"]: p["attempted"]
                          for p in per_win},
            "last_attempted_ordinal": (tail or {}).get("load_ordinal")}


def _assertion_rows(parsed):
    """class-(i) rows ONLY are assertion rows (schema-spec §1
    declared_steps row; §6 產物面 — class (ii) candidates never enter
    an absent judgment: no claim, no absence proposition, REV5 §5-6).
    """
    if not parsed or parsed.get("steps_status") != "established":
        return []
    return [r for r in parsed.get("declared_steps", ())
            if r.get("row_key")]


def _flow_w(rows, hits, r):
    """FLOW_W(S): a LATER-declared row observed INSIDE the same window
    — the stream flowed past S's declared position (schema-spec §4.3
    Skipped law — positive, same-window quantifier, never borrowed)."""
    out = []
    for t in rows:
        if t["ordinal"] > r["ordinal"] and hits.get(t["row_key"]):
            out.extend(hits[t["row_key"]])
    return out


def _order_rows(win, rows, hits):
    """Out-of-Order firings for one window: declared ordinal vs first-
    observed seq, both endpoints OBS_W-positive (a missing endpoint is
    an ABSENCE proposition — Missing/Skipped territory, never a
    sequence claim). row_key = (sha, S≺T): version-local by
    construction, 「永不合併」 across versions (REV4 §2.6 order face).
    """
    out = []
    first = {r["row_key"]: [ev["seq"] for ev in (hits.get(r["row_key"])
                                                 or [])] for r in rows}
    for s in rows:
        for t in rows:
            if s["ordinal"] >= t["ordinal"]:
                continue                  # declared S before T
            if not (first[s["row_key"]] and first[t["row_key"]]):
                continue
            if min(first[t["row_key"]]) < min(first[s["row_key"]]):
                pair = _PairRow(s, t, win)
                carriers = [ev for row in (s, t)
                            for ev in (hits.get(row["row_key"]) or [])]
                out.append((("Out of Order", pair), win,
                            _source(win, pair, evidence_events=carriers)))
    return out


class _PairRow(dict):
    """Order-face row view (assertion_row_key = the pair encoding,
    schema-spec §4.3 行身分 row, order face)."""

    def __init__(self, s, t, win):
        super().__init__(
            row_key="%s#%s%s%s" % ((win.get("contract_sha") or "")[:12],
                                   s["row_key"], _ORDER_SEP, t["row_key"]),
            ordinal=s["ordinal"],
            text="%s %s %s" % (s["text"], _ORDER_SEP, t["text"]))


def _source(win, r, *, evidence_events=()):
    """One sources[] entry (schema-spec §3): the window, the contract
    version, per-event provenance riding the existing raw:// hop
    (零新載體). Absence rows legitimately carry an empty evidence
    list — the ABSENCE plus the window is the claim (REV4 §2.6)."""
    seen, evidence = set(), []
    for ev in sorted(evidence_events, key=lambda e: (e.get("seq", 0),
                                                     e["event_id"])):
        if ev["event_id"] in seen:
            continue
        seen.add(ev["event_id"])
        evidence.append({"event_id": ev["event_id"], "seq": ev["seq"],
                         "raw_ref": (ev.get("source") or {}).get(
                             "raw_ref")})
    return {"window": {"load_ordinal": win["load_ordinal"],
                       "seq_lo": win["seq_lo"], "seq_hi": win["seq_hi"]},
            "contract_sha": win.get("contract_sha"),
            "evidence": evidence}


def _not_observed_note(win, r, *, ended):
    """The honest degradation (schema-spec §4.2: ¬COVER => not_observed,
    run_status irrelevant; §11 wording law — display state, never a
    negative verdict)."""
    note = {"skill_id": win.get("skill_id"),
            "assertion_row_key": r["row_key"], "state": "not_observed",
            "window": {"load_ordinal": win["load_ordinal"],
                       "seq_lo": win["seq_lo"], "seq_hi": win["seq_hi"]}}
    if not ended:
        note["context"] = "ABSENCE VERDICT NOT YET DUE"      # R6 arm
    elif win.get("seq_hi") is not None:
        note["context"] = ("WINDOW ENDED BY RELOAD; NO COMPLETION "
                           "ASSERTION OBSERVED AT ITS END")   # form-3
    else:
        note["context"] = "NO COMPLETION COVERAGE"           # §22.2
    return note


# ------------------------------------------------------------ coalescing
def _coalesce(firings):
    """The coalescing law (schema-spec §4.3 行身分 row; REV4 §2.5 law
    1): identity (skill_id, assertion_row_key, kind) fires in N windows
    => EXACTLY ONE row, window evidence merged into sources[] (3 windows
    ≠ 3 rows — 1 row, 3 sources). contract_versions = ⋃(sources
    .contract_sha) derived, never hand-filled; observed_evidence =
    ⋃sources.evidence convenience projection for old readers (REV4
    §2.6 additive)."""
    merged: dict = {}
    for (kind, r), win, src in firings:
        ident = (win.get("skill_id"), r["row_key"], kind)
        row = merged.get(ident)
        if row is None:
            merged[ident] = row = {
                "skill_id": win.get("skill_id"), "kind": kind,
                "assertion_row_key": r["row_key"],
                "sources": [], "_ords": set(),
                "strength": "confirmed",   # E-1 ladder carried (BASE
                                           # §B.5): grammar-hit evidence
                                           # is verbatim; the inferred
                                           # tier rides A4's sequence
                                           # associations
            }
        ordn = src["window"]["load_ordinal"]
        if ordn not in row["_ords"]:       # one source per window
            row["_ords"].add(ordn)
            row["sources"].append(src)
    rows_out = []
    for ident in sorted(merged):
        row = merged[ident]
        row["sources"].sort(key=lambda s: s["window"]["load_ordinal"])
        del row["_ords"]
        pairs = sorted({(s["contract_sha"], s["window"]["load_ordinal"])
                        for s in row["sources"] if s["contract_sha"]})
        row["contract_versions"] = [{"sha": sha, "load_ordinal": k}
                                    for sha, k in pairs]
        seen, union = set(), []
        for s in row["sources"]:
            for ev in s["evidence"]:
                if ev["event_id"] not in seen:
                    seen.add(ev["event_id"])
                    union.append(ev)
        row["observed_evidence"] = sorted(union,
                                          key=lambda e: (e.get("seq", 0),
                                                         e["event_id"]))
        rows_out.append(row)
    return rows_out


# ------------------------------------------------- verification: 3 planes
def classify_coordinate(bound_occ, r_nonempty):
    """PLANE-1 chain S0 ▸ S4 ▸ S3 ▸ S1 ▸ S2, one value per coordinate
    (schema-spec §5; REV4 §4.1 definitions, §4.2 completeness/mutual-
    exclusion proof carried — 「零變動」 per REV5 §0.1). bound_occ:
    occurrences bound to (V, A) — verdicts passed/failed/None;
    r_nonempty: R(V) ≠ ∅ (any runner occurrence at all)."""
    if any(o.get("verdict") == "passed" for o in bound_occ):
        return "S0"                       # >=1 VALID passed — the
                                          # meaning fixed by REV5 §4.1,
                                          # never "all passed"
    if any(o.get("verdict") == "failed" for o in bound_occ):
        return "S4"
    if bound_occ:
        return "S3" if all(_qualless(o) for o in bound_occ) else "S4"
    return "S1" if r_nonempty else "S2"


def _qualless(o):
    """QUALLESS(O) read over the SHIPPED occurrence face: verdict None
    is the record-plane fold of the definition's arms (no carrier / no
    result observed) — the third arm is record-plane shape this view
    never sees a non-None verdict for."""
    return o.get("verdict") is None


def aggregate_of(occurrences):
    """PLANE-3 derived display object (schema-spec §5 PLANE-3 row):
    passed | failed | mixed | no-result. Read-time only — the record
    plane ships zero diff (§5 承載紀律 row). ``mixed`` legality:
    AGG=mixed ∧ class=S0 coexist (different objects, REV5 §4.2); the
    full-green render ban is the UI's law (plan §1-A5)."""
    if not occurrences:
        return None
    has_p = any(o.get("verdict") == "passed" for o in occurrences)
    has_f = any(o.get("verdict") == "failed" for o in occurrences)
    if has_p and has_f:
        return "mixed"
    if has_p:
        return "passed"
    if has_f:
        return "failed"
    return "no-result"


def occurrences_of(record):
    """PLANE-2 material: the FULL multiset bound to a coordinate —
    every occurrence row, FAIL rows included, NOTHING filtered (the
    non-offset law is §15 4A same-source, REV5 §5-7: passed never
    offsets failed, both ship)."""
    return list(record.get("attempt_trace") or [])


def declared_verification_targets(contract_rows):
    """The contract's declared V face: check classes named by the
    verification-mention token surface of class-(i) rows (rev2 §4.2
    階3 — shipped literal token regex via the A2 face) resolved through
    the shipped CHECK_PATTERNS vocabulary; zero identity-face names, zero
    new regexes here."""
    targets = set()
    for row in contract_rows:
        if not row.get("verification_mention"):
            continue
        for check, rx in steps.CHECK_PATTERNS.items():
            if rx.search(row.get("text") or ""):
                targets.add(check)
    return targets


def verify_planes(declared_checks, records, artifact_paths):
    """Per-coordinate three-plane view over the SHIPPED verification
    records (steps.derive_verifications face, attempt_trace=True form).
    Coordinates: (check, artifact) per-artifact when artifact faces
    exist (REV4 §4.3 TC-15e per-artifact law), else (check, None).
    Returns {(check, art): {class, occurrences, aggregate}} plus the
    S2/S3 firing list (placement: deviations fire ⇔ S2∨S3, schema-spec
    §5 row 2)."""
    planes, firings = {}, []
    by_check: dict = {}
    for rec in records:
        if rec.get("self_reported"):
            continue                      # a claim stream is not an
                                          # attempt sequence (shipped
                                          # record law — cite §5 plane
                                          # material notes)
        by_check.setdefault(rec["check"], []).append(rec)
    arts = sorted(set(artifact_paths)) or [None]
    for check in sorted(declared_checks):
        rows = [o for rec in by_check.get(check, ())
                for o in occurrences_of(rec)]
        for art in arts:
            if art is None:
                bound = rows
            else:
                tokens = steps._target_tokens(art)
                bound = [o for o in rows
                         if tokens & steps._target_tokens(
                             o.get("command") or "")]
            klass = classify_coordinate(bound, bool(rows))
            planes[(check, art)] = {"class": klass, "occurrences": bound,
                                    "aggregate": aggregate_of(bound)}
            if klass in ("S2", "S3"):
                firings.append((check, art, klass))
    return planes, firings


def unverified_rows(firings, win_list, skill_id):
    """Unverified catalogue rows (schema-spec §4 sub_state row; REV4
    §4.3 TC-15c/f shapes): S2 -> not_executed, S3 -> no_result. The
    coordinate is verification-plane; the row still names a §2 window
    container — the run's last window (honest: no per-V window fact is
    shipped until A4's binding lands).

    L2 law (schema-spec §3 source row: contract_sha is the contract
    version OF THE NAMED WINDOW'S OWN declared domain): a run-tail
    window whose load result never landed owns no declared domain
    (windows.py build_windows docstring — 「load whose result never
    landed carries NO contract_sha」), so it can never honestly BE the
    source named here. When the last window carries no contract_sha the
    container steps back to the last window that DOES — the run's most
    recent contract window (wiring Appendix A DeviationSource declares
    contract_sha required and non-nullable: a null there is a contract
    breach, never an honest absence — hazard-sweep L2, owner 12/09).
    Under an open wire gate 2 (carrier probe) at least one window
    carries a sha, so the step-back exists whenever the mount reaches
    this function from the wire; a fully contract-less window list is
    wire-dark by the probe and keeps the row shape byte-identical to
    the pre-fix face (defensive arms below stay, never fabricating).
    """
    rows = []
    tail = max(win_list, key=lambda w: w["load_ordinal"], default=None)
    if tail is not None and not tail.get("contract_sha"):
        carrier = max((w for w in win_list if w.get("contract_sha")),
                      key=lambda w: w["load_ordinal"], default=None)
        if carrier is not None:
            tail = carrier
    for check, art, klass in sorted(firings):
        rk = "%s:%s" % (check, art) if art else check
        row = {"skill_id": skill_id, "kind": "Unverified",
               "assertion_row_key": rk,
               "sub_state": "not_executed" if klass == "S2" else
               "no_result",
               "strength": "confirmed"}
        if tail is not None:
            row["sources"] = [_source(tail, row)]
            row["contract_versions"] = (
                [{"sha": tail["contract_sha"],
                  "load_ordinal": tail["load_ordinal"]}]
                if tail.get("contract_sha") else [])
        rows.append(row)
    return rows


def unverified_for_run(win_list, texts, verifications, artifact_paths):
    """Mount helper (schema-spec §5 placement row: deviations fire ⇔
    S2∨S3): contract-declared verification targets per skill window ×
    the run's SHIPPED verification records -> Unverified catalogue rows.
    Pure over the caller's existing faces (zero extra raw reads; the
    records are derive_verifications output the request already has).
    Returns rows in (skill_id, assertion_row_key) order — deterministic.
    """
    cache = _w.contract_cache()
    per_skill: dict = {}
    for win in sorted(win_list, key=lambda w: w["load_ordinal"]):
        parsed = _w.contract_of(win, texts, cache)
        for row in _assertion_rows(parsed):
            per_skill.setdefault(win["skill_id"], set()).update(
                declared_verification_targets([row]))
    out = []
    for skill in sorted(k for k in per_skill if k is not None):
        planes, firings = verify_planes(per_skill[skill], verifications,
                                        artifact_paths)
        out.extend(unverified_rows(firings, win_list, skill))
    return sorted(out, key=lambda r: (str(r["skill_id"]),
                                      r["assertion_row_key"],
                                      r["sub_state"]))


# ---------------------------------------------------------------- E-3 gate
def observation_gate_grammar_scoped(*, registered_rows_present, stream_hit):
    """contracts §22.8 / §18 code gate, merged into this knife (BASE
    §D.2 row E-3 「保留、併刀」): the skill-plane observation face
    renders iff (1) grammar rows are REGISTERED in this install for the
    carrier family AND (2) the run's own stream carries >= 1 verbatim
    hit. Identity resolution is NOT an input — the parameter list IS
    the proof; the §18 red line (a grammar hit never writes the
    identity field, never becomes a third evidence type, never forms an
    identity claim) holds structurally: this module performs zero
    identity-plane reads/writes (source-scan pin)."""
    return bool(registered_rows_present) and bool(stream_hit)


# tokenization rides steps._target_tokens (both faces, shipped law).

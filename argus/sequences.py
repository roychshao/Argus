"""Argus v0.0.11 A4 — the E-1 sequences engine (plan §1-A4; E-1 rev3).

ONE engine, declarative rows (X1 no-second-engine law): the legacy
red->green chain law retired from ``argus/steps.py`` lives here as ONE
built-in declarative row, ``fix-chain-builtin`` (rev2 §4.1 D1 rowform,
rev3 §3.3), evaluated by the same generic predicate/pairing/window
machinery that consumes any profile-declared ``sequences`` slot.

Law anchors (cite-only, §9 discipline — this module restates no law):
  * grammar productions + constraints C1-C10: ``argus/e1_grammar.ebnf``
    (the single truth source; the lint tables below MIRROR it and the
    drift pin in tests/test_v011_e1_grammar_selfcheck.py proves it).
  * canonical rule examples: ``argus/grammar_examples.yaml`` (same dir;
    design-doc prose may only NAME entries here, never restate YAML —
    rev3 §3.4 single-truth-source law).
  * pool total order ⊑ = rank(seq, plane, idx): ``argus/windows.rank``
    (rev3 §1.2); pairing endpoints compare STRICT integer seq (L-T1,
    legacy verbatim steps.py:1114/1117/1139 — the deleted block);
    window membership reuses ``argus/windows.in_window`` (L-T2 — ⊑ plays
    NO role in window semantics; a between window is the half-open form
    {seq_lo: seq(A)+1, seq_hi: seq(B)} evaluated by that ONE test).
  * compound fan-out law (L-T4, A4 fix round 1): a clause over a
    <keyexpr-list> is the conjunction of its component matches (C11);
    the chain row's tier-0 key is (command ∧ check) because the legacy
    deriver's per-group scoping must stay a DATA key, not engine state
    (E-1 doc §9; corpora E7/E8 are its permanent regression legs in
    tests/test_v011_e1_sequences.py).
  * association ladder candidate/supported (rev3 §2.3; confirmed is
    UNREACHABLE by pure sequence grammar — no production issues it).
  * legacy wire-vocabulary alias map (rev3 §2.4, FROZEN): the retired
    chain field's strength word is the image of association_strength
    under this table ONLY — changing a value here is a RE-PIN event,
    not an implementation choice.
  * asymmetry law (REV2 §3.4 kept): require-miss degrades the row, it
    never deletes it (the Skipped general form); forbid-hit zeroes the
    row (the Modified/forbid-as-abuse law — plan §1-A4 「forbid 零列」).

X7-A (owner formal ruling 12/09: option A — SUPERSET PROJECTION, rev3
§7 column 1 — knife A4f unfreeze): the engine emits ONE observation row
for EVERY matching B occurrence. A flaky group
(fail->fix->green1->break->fix->green2) yields BOTH green rows — the
intermediate green's trajectory exists and carries per-row provenance
(each row's own endpoints + its own between-window hits). ENGINE-LAYER
FILTERING IS FORBIDDEN by the ruling: no emit-time grouping, merging
or de-duplication anywhere above the pairing laws; noise control is a
PRESENTATION-LAYER concern only. The owner fork's rejected arm (the
group-scope key of rev3 §7 column 2) stays absent — grep of that
reserved key name over argus/ == zero, pinned in
tests/test_v011_e1_sequences.py. The legacy tdd-field face is the IMAGE
of this superset emit under the per-group max-seq projection
(``project_max_seq_per_group`` — pure function, sited next to the alias
map): its wire bytes are unchanged from the pre-A4f tip (acceptance
CRITERION, not aspiration — G-golden digest 040c9591 byte-equal, the
v0071 four tables byte-equal, the D1-flaky face legs byte-equal).

DARK SURFACE: the engine's own observations ride the SAME two-gate dark
law as A3 (deviations' feature flag AND the carrier probe — the mount
in backend/query.py reuses ``deviations_wire_open``); the retired
chain's wire field is a pure projection of engine output and ships
byte-identical, so dark stays dark and no RE-PIN is invoked (contracts
zero-touch; the sequences schema nodes stay deferred per plan §0-2
option (a)).
"""
from __future__ import annotations

import copy
import re
from pathlib import Path

from argus import windows as _w

__all__ = [
    "SEQUENCES_KEY", "BUILTIN_ROWS", "build_pool", "register_rows",
    "lint_rule_lines", "evaluate", "observations_for", "chain_field",
    "legacy_strength", "LEGACY_ALIAS_MAP", "project_max_seq_per_group",
    "SequenceObserver", "endpoint_hits",
]

HERE = Path(__file__).resolve().parent
GRAMMAR_FILE = HERE / "e1_grammar.ebnf"
EXAMPLES_FILE = HERE / "grammar_examples.yaml"

#: the optional read-plane key for the engine's own observations. Never
#: serialized under the dark gates (iron law 2: absent, not null).
SEQUENCES_KEY = "sequences"

_CHAIN_RULE_ID = "fix-chain-builtin"

# ------------------------------------------------------------ lint tables
# These mirror grammar.ebnf's productions; the self-check pytest greps
# the EBNF text and pins equality (drift = fail). C-numbers name
# constraints.

#: <kind-name> closed vocabulary (EBNF production; events.py mirror).
KIND_NAMES = frozenset({
    "run_started", "run_status", "stage_marker", "worker_spawned",
    "worker_status", "tool_call", "tool_result", "artifact", "message",
})
#: <field-path> envelope arms (both planes accept these, C3/C4).
ENVELOPE_FIELDS = {"occurred_at", "trace.run_id", "trace.worker_id",
                   "trace.stage_id", "trace.parent_worker_id",
                   "source.runtime", "source.native_type"}
#: occurrence-plane fields (C4) — OCCURRENCE-ONLY arms.
OCC_FIELDS = frozenset({"check", "verdict", "worker",
                        "binding_strength", "row_hit"})
#: event-plane extras (C3): kind is matched by the kind: slot, seq is
#: content-match only, occurred_at has NO ordering production (C3).
EVENT_EXTRA_FIELDS = frozenset({"kind", "seq", "occurred_at", "command"})
#: per-kind payload closed sets (events.py:76-86 mirror, design §2.2).
PAYLOAD_FIELDS = {
    "run_started": {"title", "model", "runtime_version"},
    "run_status": {"status", "end_reason", "usage"},
    "stage_marker": {"stage_name", "stage_kind"},
    "worker_spawned": {"goal_excerpt", "model"},
    "worker_status": {"status"},
    "tool_call": {"name", "args_excerpt"},
    "tool_result": {"name", "ok", "text_excerpt"},
    "artifact": {"path", "artifact_kind", "summary"},
    "message": {"role", "text"},
}
#: verdict values (C4 closed set).
VERDICT_VALUES = frozenset({"passed", "failed", "not_observed"})
#: <full-rule> keys (C1 closed set) and <ref-rule> keys (C7).
RULE_KEYS = frozenset({"rule", "before", "after", "associate", "between",
                       "cite"})
REF_KEYS = frozenset({"rule", "ref"})
#: the checks-family row-id roster stub for C4's row_hit existence check
#: (X13: the self-check runs against this; registration passes the
#: profile's own checks rows when a declaration file exists).
DEFAULT_ROW_ROSTER = frozenset({"test-observed", "vcs-observed"})
#: association clause keys (EBNF <clause>).
CLAUSE_KEYS = frozenset({"match", "a_key", "b_key", "context"})

_FIELD_OPS = {
    "eq": (frozenset({"field", "op", "value", "cite"}), "value"),
    "in": (frozenset({"field", "op", "values", "cite"}), "values"),
    "match": (frozenset({"field", "op", "pattern", "cite"}), "pattern"),
    "present": (frozenset({"field", "op", "cite"}), None),
}


# ------------------------------------------------------------- pool (⊑)
def build_pool(events, occurrences):
    """The merged evaluation pool (rev3 §1.1/§1.2): every canonical event
    at plane 0 (idx 0) and every occurrence at plane 1, ordered by
    ``windows.rank`` (⊑ = (seq, plane, idx)). Occurrence idx == position
    in the construction-order list the deriver already built (the
    streams-sorted-by-head-seq x seq-ascending x fixed checks-tuple
    law), so ⊑ is a pure function of the stored event multiset —
    replay-deterministic (rev3 §1.4).
    """
    pool = [{"plane": _w.RANK_PLANE_EVENT, "seq": int(ev.get("seq", 0)),
             "idx": 0, "ref": ev}
            for ev in events]
    pool.extend({"plane": _w.RANK_PLANE_OCCURRENCE,
                 "seq": int(occ.get("seq", 0)), "idx": i, "ref": occ}
                for i, occ in enumerate(occurrences))
    pool.sort(key=_rank)
    return pool


def _rank(m):
    return _w.rank(m["seq"], m["plane"], m["idx"])


def _worker_of(m, root=""):
    """Stream identity for the same_stream context gate (the legacy
    law: pairing NEVER crosses streams silently — the deleted ladder's
    worker comparisons, steps.py:1126/:1132/:1152 @ 98ab19b)."""
    if m["plane"] == _w.RANK_PLANE_OCCURRENCE:
        return str(m["ref"].get("worker") or root)
    return str((m["ref"].get("trace") or {}).get("worker_id") or root)


def _value(m, field):
    """Field resolution on a pool member, plane-gated (the C3/C4
    table's evaluation face). None = field absent (never a match)."""
    obj = m["ref"]
    if m["plane"] == _w.RANK_PLANE_OCCURRENCE:
        if field in ("command", "check", "verdict", "worker"):
            return obj.get(field)
        if field == "binding_strength":
            # call<->result twin strength of the occurrence (rev3 §2.2;
            # the occurrence row's own "strength" slot).
            return obj.get("strength")
        if field == "row_hit":
            return obj.get("row_hit")
        if field == "seq":
            return m["seq"]
        if field == "occurred_at":
            return (obj.get("call") or {}).get("occurred_at")
        if field.startswith("trace."):
            return ((obj.get("call") or {}).get("trace") or {}).get(
                field[6:])
        return None
    if field == "kind":
        return obj.get("kind")
    if field == "seq":
        return m["seq"]
    if field == "command":
        payload = obj.get("payload") or {}
        cmd = payload.get("command")
        if isinstance(cmd, str):
            return cmd
        meta = obj.get("metadata") if isinstance(obj.get("metadata"),
                                               dict) else {}
        return meta.get("command")
    return _dotted(obj, field)


def _dotted(obj, path):
    cur = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


# ------------------------------------------------------------- matching
def _match_field(m, fm):
    op = fm["op"]
    if op == "eq":
        v = _value(m, fm["field"])
        return v is not None and v == fm["value"]
    if op == "in":
        v = _value(m, fm["field"])
        return v is not None and v in fm["values"]
    if op == "match":
        v = _value(m, fm["field"])
        return isinstance(v, str) and re.search(fm["_re"], v) is not None
    if op == "present":
        return _value(m, fm["field"]) is not None
    return False


def _predicate_hit(m, pred, plane=None):
    """Evaluate a <predicate> (plane given) against a pool member."""
    if plane == "event" and m["plane"] != _w.RANK_PLANE_EVENT:
        return False
    if plane == "occurrence" and m["plane"] != _w.RANK_PLANE_OCCURRENCE:
        return False
    kind_spec = pred.get("kind")
    if kind_spec is not None:
        kinds = KIND_NAMES if kind_spec == "any" else set(
            kind_spec if isinstance(kind_spec, list) else [kind_spec])
        if m["ref"].get("kind") not in kinds:
            return False
    if "any_of" in pred:
        conj = all(_match_field(m, fm) for fm in pred.get("where", ()))
        return bool(conj or any(
            _predicate_hit(m, sub, plane=plane) for sub in pred["any_of"]))
    for fm in pred.get("where", ()):
        if not _match_field(m, fm):
            return False
    return True


def _endpoint_hit(m, endpoint):
    (plane, pred), = endpoint.items()
    return _predicate_hit(m, pred, plane=plane)


def _keyexpr_values(m, kx):
    """keyexpr -> the SET of key strings (equality = set equality,
    overlap = non-empty intersection; a bare string keyexpr is
    'command')."""
    if isinstance(kx, str):
        v = _value(m, kx)
        return {v} if isinstance(v, str) and v else set()
    if "field" in kx:
        v = _value(m, kx["field"])
        return {v} if isinstance(v, str) and v else set()
    if "tokens" in kx:
        frm = kx.get("from", "command")
        src = (_value(m, "command") if frm == "command"
               else _value(m, frm["field"]))
        if not isinstance(src, str):
            return set()
        # target-token normalization mirrors the deleted
        # steps._target_tokens law (cite steps.py:783-787 @ 98ab19b):
        # match text, stripped and casefolded.
        return {mt.group(0).strip().lower() for mt in
                kx["_re"].finditer(src) if mt.group(0).strip()}
    return set()


def _clause_ok(a, b, clause):
    if isinstance(clause["a_key"], list) or isinstance(clause["b_key"],
                                                       list):
        # L-T4 compound identity key (C11 guarantees equal arity):
        # the clause holds iff EVERY component match holds — a generic
        # conjunction over pool members only; no group state enters the
        # engine, the key lives in the row data (X3 law).
        for kx_a, kx_b in zip(clause["a_key"], clause["b_key"]):
            if not _clause_ok(a, b, {**clause, "a_key": kx_a,
                                     "b_key": kx_b}):
                return False
        return True
    ka = _keyexpr_values(a, clause["a_key"])
    kb = _keyexpr_values(b, clause["b_key"])
    if clause["match"] == "equality":
        if not ka or ka != kb:
            return False
    elif not (ka & kb):                     # overlap
        return False
    if clause.get("context", "any") == "same_stream" and \
            _worker_of(a) != _worker_of(b):
        return False
    return True


# ------------------------------------------------------ between windows
def _between_scan(rule, a, b, pool):
    """Evaluate between{require,forbid} over the MERGED pool (C6) with
    the ONE membership test: the strict both-ends between interval
    (seq(A), seq(B)) is the half-open window [seq(A)+1, seq(B)) —
    integer seq, so windows.in_window decides it; no second comparison
    law lives here (reuse law, plan §1-A4; L-T2: ⊑ plays no role).
    Returns (require_hits, forbid_hits)."""
    bt = rule.get("_between")
    if not bt:
        return [], []
    win = {"seq_lo": a["seq"] + 1, "seq_hi": b["seq"]}
    inside = [m for m in pool if _w.in_window(win, m["seq"])]
    req = [m for m in inside if _endpoint_hit(m, bt["require"])] \
        if "require" in bt else []
    forb = [m for m in inside if _endpoint_hit(m, bt["forbid"])] \
        if "forbid" in bt else []
    return req, forb


def endpoint_hits(endpoint, pool):
    """Public OBS_W-shaped face: which pool members satisfy an endpoint
    predicate (the same-window quantifier the deviations observer
    protocol consumes — plan §1-A4 ③)."""
    return [m["ref"] for m in pool if _endpoint_hit(m, endpoint)]


# ------------------------------------------------------------ pairing
def _pair_for(rule, b, pool):
    """L-T1..T3 for one B endpoint (rev3 §1.3): candidates pair ⟺ STRICT
    integer seq(A) < seq(B) (own-call/sibling ties structurally
    unpairable — L-T1, a feature not a bug); tiers = associate clause
    order, FIRST satisfied clause wins (C1); A* = ⊑-argmax of the
    winning tier (⊑ total → unique).

    X7-A (ruled 12/09, knife A4f): the superset fan lives in the B loop
    of evaluate(), not here — this returns THE pair for THIS one B (the
    ⊑-argmax A*, L-T3) and evaluate() calls it for every matching B
    occurrence, so a flaky corpus fans into one row per green there and
    nowhere else. No filtering, grouping or merging at this layer
    (engine-layer filtering forbidden; noise control = presentation
    layer only)."""
    before = [m for m in pool
              if _endpoint_hit(m, rule["_before"]) and m["seq"] < b["seq"]]
    for i, clause in enumerate(rule["_associate"]):
        tier = [a for a in before if _clause_ok(a, b, clause)]
        if tier:
            return max(tier, key=_rank), i
    return None, None


def _associate_strength(rule, b, clause, require_present, require_hit):
    """The rev3 §2.3 ladder (association face): candidate is the floor
    for any key-compatible pair; supported additionally needs an
    EQUALITY clause on a same_stream context AND a require-window hit —
    content identity plus declared-change evidence. confirmed: no
    production issues it (§2.3 reserved tier — unreachable here)."""
    if (clause["match"] == "equality"
            and clause.get("context", "any") == "same_stream"
            and require_present and require_hit):
        return "supported"
    return "candidate"


def evaluate(rules, pool):
    """Evaluate registered rule rows over a merged pool ->
    SequenceObservation rows (rev3 §2.4 shape), in (rule order, ⊑ of B)
    order. forbid-hit zeroes the row (forbid-as-abuse); require-miss
    degrades (complete=False) and never deletes (Skipped general form —
    the asymmetry law).

    SUPERSET EMIT (X7-A, owner ruling 12/09): one row per EVERY matching
    B occurrence of the after endpoint — every hit is evaluated and
    emitted. No emit-time filtering, grouping, merging or de-duplication
    (engine-layer filtering forbidden; noise control = presentation
    layer only). The legacy single-row tdd face is the image of this
    output under the per-group max-seq projection sited beside the
    alias map, not a narrower scan."""
    out = []
    for rule in rules:
        bs = sorted((m for m in pool if _endpoint_hit(m, rule["_after"])),
                    key=_rank)
        for b in bs:
            a, tier_i = _pair_for(rule, b, pool)
            if a is None:
                continue
            bt = rule.get("_between") or {}
            req, forb = _between_scan(rule, a, b, pool)
            if forb:
                continue                      # forbid-as-abuse: zero row
            strength = _associate_strength(
                rule, b, rule["_associate"][tier_i],
                "require" in bt,
                bool(req) if "require" in bt else True)
            # Completeness law (REV4 §2.5 concurrency-order arm; the
            # retired block spelled it "between and same_stream",
            # steps.py:1159-1161 @ 98ab19b): a REQUIRE claim across two
            # streams is proximity, not completion — degrade, never
            # delete (asymmetry law). Rows without a require clause
            # assert no change evidence, so nothing gates on it here.
            complete = ("require" not in bt
                        or (bool(req)
                            and _worker_of(a) == _worker_of(b)))
            out.append({
                "rule": rule["rule"],
                "before": {"plane": a["plane"], "seq": a["seq"],
                           "member": a["ref"]},
                "after": {"plane": b["plane"], "seq": b["seq"],
                          "member": b["ref"]},
                "clause": tier_i,
                "association_strength": strength,
                "complete": complete,
                "between": {"require": [m["ref"] for m in req],
                            "forbid": [m["ref"] for m in forb]},
            })
    return out


def observations_for(observations):
    """The wire-serializable face of engine observations (only ever
    mounted under the two dark gates — docstring). Pool refs project to
    citation ids; the vocabulary is the NEW one (rev3 §2.4: legacy words
    never enter this field)."""
    return [{
        "rule": obs["rule"],
        "clause": obs["clause"],
        "association_strength": obs["association_strength"],
        "complete": obs["complete"],
        "before": {"plane": obs["before"]["plane"],
                   "seq": obs["before"]["seq"]},
        "after": {"plane": obs["after"]["plane"], "seq": obs["after"]["seq"]},
        "between": {"require": sorted(
            e.get("event_id") for e in obs["between"]["require"]),
            "forbid": sorted(
                e.get("event_id") for e in obs["between"]["forbid"])},
    } for obs in observations]


# ------------------------------------------------- legacy field projection
#: the FROZEN alias table (rev3 §2.4): the ONLY mapping from
#: association_strength to the retired chain law's wire strength word.
#: Bijective onto {confirmed, inferred}; any change here = a RE-PIN
#: event, never an implementation choice (X1 double-face pin asserts the
#: bijection). tdd wire vocabulary: cite steps.py:1108-1160 (deleted).
LEGACY_ALIAS_MAP = {"supported": "confirmed",   # cite: rev3 §2.4 row 1
                    "candidate": "inferred"}    # cite: rev3 §2.4 row 2


def legacy_strength(association_strength):
    return LEGACY_ALIAS_MAP[association_strength]


def project_max_seq_per_group(observations):
    """The legacy single-row face as a PURE PROJECTION (X7-A, owner
    ruling 12/09; rev3 §7 column 1): the image of the engine's superset
    emit under the per-group max-seq selection. Key = (rule, check,
    command) of the row's after-endpoint; value = the row whose
    after-endpoint carries the greatest seq — exactly what the retired
    imperative deriver showed (one record per verification target, the
    LAST answered occurrence's pairing, steps.py:1108-1160 @ 98ab19b).

    Sited beside the alias map: the two together ARE the legacy face —
    this selects WHICH row, ``chain_field`` + ``legacy_strength`` spell
    it in the frozen wire vocabulary. Nothing is filtered at the emit
    layer (engine-layer filtering forbidden — the rows all exist; this
    is selection, not deletion; noise control = presentation layer
    only). Zero identity-plane literals: the key space is occurrence
    DATA (check/command values), read structurally — no plane-identity
    name is ever consulted (G-nobranch law). Event-plane
    after-endpoints carry no check/command; they project under the
    (rule, None, None) key (defined behavior — no legacy face consumes
    it)."""
    face = {}
    for obs in observations:
        member = obs["after"]["member"]
        key = (obs["rule"], member.get("check"), member.get("command"))
        cur = face.get(key)
        if cur is None or obs["after"]["seq"] > cur["after"]["seq"]:
            face[key] = obs
    return face


def chain_field(green, observations):
    """Pure projection of the engine's fix-chain observations onto the
    retired chain wire field (X1: a function, not a second law).
    Returns ``(field, links_artifacts)`` with the exact shapes of the
    deleted imperative block (steps.py:1108-1170 @ 98ab19b). ``green``
    is the group's status occurrence (answered[-1]) or None.

    Degenerate arms (no association exists → no ladder value, the words
    are the deleted block's own literals, cited):
      * no green endpoint            -> cycle "none" (absence);
      * green answered-failed        -> cycle "none" + the red leg id;
      * green, no engine pair        -> "green-only", strength literal
        "confirmed" (cite steps.py:1146-1148) — the claim is about the
        ABSENCE of a red, nothing was associated;
      * paired, complete             -> "red-green";
      * paired, incomplete           -> "red-green-incomplete" (the
        require-miss degradation — the Skipped general form).
    links.artifacts entries ride the historical "inferred" word (cite
    steps.py:1151-1154/:1163-1165) — a BINDING face, never this table's
    association vocabulary (rev3 §2.1: one word, two meanings, fixed).
    """
    none_field = {"cycle": "none", "red": None, "green": None,
                  "strength": "confirmed"}
    if green is None:
        return none_field, []
    if green["verdict"] == "failed":
        # the retired block's failed arm (:1171-1172 @ 98ab19b): the
        # red leg is the status itself; a not_observed status carries
        # NOTHING (no claim, no leg — the deletion kept it so).
        field = dict(none_field)
        field["red"] = green["verdict_event"]
        return field, []
    if green["verdict"] != "passed":
        return none_field, []
    # Single-row lookup BY PROJECTION (X7-A, knife A4f): the group's
    # max-seq row is exactly the row whose after-endpoint IS this green
    # whenever it exists — green is the group's last ANSWERED
    # occurrence, every chain row's after-endpoint is a passed
    # (= answered) occurrence, and pairing is seq-monotone (a candidate
    # before an earlier green is before green too). Equivalence pinned
    # by test_projection_equals_single_row_face.
    pair = project_max_seq_per_group(observations).get(
        (_CHAIN_RULE_ID, green["check"], green["command"]))
    if pair is None:
        return ({"cycle": "green-only", "red": None,
                 "green": green["verdict_event"], "strength": "confirmed"},
                [])
    field = {"cycle": "red-green" if pair["complete"]
             else "red-green-incomplete",
             "red": pair["before"]["member"]["verdict_event"],
             "green": green["verdict_event"],
             "strength": legacy_strength(pair["association_strength"])}
    links = [{"event_id": e["event_id"],
              "path": (e.get("payload") or {}).get("path"),
              "strength": "inferred"}
             for e in pair["between"]["require"]]
    return field, links


# ------------------------------------------------------------ registration
def _compile_walk(node):
    """Pre-compile every <regex> slot at registration (the _REGEX_SLOTS
    law: unparseable patterns die at load, never at observation)."""
    if isinstance(node, dict):
        for k in ("pattern", "tokens"):
            if isinstance(node.get(k), str):
                try:
                    node["_re"] = re.compile(node[k])
                except re.error as exc:
                    raise ValueError(f"grammar: unparseable {k} regex "
                                     f"(EBNF <regex>): {exc}") from None
        for v in node.values():
            _compile_walk(v)
    elif isinstance(node, list):
        for v in node:
            _compile_walk(v)


def lint_rule_lines(rows, *, roster=None):
    """Registration lint driven by the grammar productions (C1-C10):
    the formalized port of the rev3 design-time self-check seed
    (`_check_rows` recursion anchored on the EBNF productions, rev3
    §3.4). Raises ValueError naming the violated constraint (C1...C10).
    ref-rules (C7) expand here into deep copies of their targets."""
    target = copy.deepcopy(list(rows) if isinstance(rows, list) else [rows])
    _active_roster[0] = frozenset(roster) if roster else DEFAULT_ROW_ROSTER
    try:
        _check_rows(target, _active_roster[0])
    finally:
        _active_roster[0] = DEFAULT_ROW_ROSTER
    return target


def _check_rows(rows, roster):
    if not isinstance(rows, list):
        raise ValueError("rules: rule-lines must be a list (C1)")
    for i, entry in enumerate(rows):
        _check_one_rule(entry, f"rules[{i}]", roster)
    for i, entry in enumerate(rows):          # C7 second pass: expand
        if "ref" in entry:
            rows[i] = _expand_ref(rows, entry, f"rules[{i}]")


def _expand_ref(rows, entry, at, _chain=None):
    seen = set(_chain or ())
    for j, e in enumerate(rows):
        if e.get("rule") != entry["ref"]:
            continue
        if "ref" in e:
            if j in seen:
                raise ValueError(f"{at}: ref graph is cyclic at "
                                 f"{entry['ref']!r} (C7)")
            target = _expand_ref(rows, e, at, seen | {j})
        else:
            target = e
        if not {"before", "after", "associate"} <= set(target):
            raise ValueError(f"{at}: ref target {entry['ref']!r} is not "
                             "a full-rule (C7)")
        merged = copy.deepcopy(target)
        merged["rule"] = entry["rule"]
        merged["cite"] = (f"ref {entry['ref']} (C7 expansion) — "
                          + str(target.get("cite", "")))
        return merged
    # C7: the target may also live in the BUILT-IN roster.
    for builtin in globals().get("BUILTIN_ROWS", ()) or ():
        if builtin.get("rule") == entry["ref"] and \
                {"before", "after", "associate"} <= set(builtin):
            merged = copy.deepcopy(builtin)
            merged["rule"] = entry["rule"]
            merged["cite"] = (f"ref {entry['ref']} (C7 expansion, "
                              "built-in target) — "
                              + str(builtin.get("cite", "")))
            return merged
    # a self/loop ref or a missing target: the rule id never resolves
    raise ValueError(f"{at}: ref target {entry['ref']!r} resolves to no "
                     "full-rule in the slot or the built-in roster (C7)")


def _check_one_rule(entry, at, roster):
    if not isinstance(entry, dict):
        raise ValueError(f"{at}: a rule entry must be a map (C1)")
    keys = set(entry)
    if keys == REF_KEYS:
        return
    if keys - RULE_KEYS or not {"rule", "before", "after", "associate",
                                "cite"} <= keys:
        raise ValueError(f"{at}: rule keys outside the C1 closed set "
                         "rule/before/after/associate[/between]/cite (C1)")
    if not isinstance(entry["cite"], str):
        raise ValueError(f"{at}.cite: rule-level cite is REQUIRED (C10)")
    for side in ("before", "after"):
        _check_endpoint(entry[side], f"{at}.{side}")
    bt = entry.get("between", "absent")
    if bt != "absent":
        if not isinstance(bt, dict) or not bt or \
                set(bt) - {"require", "forbid"}:
            raise ValueError(f"{at}.between: needs >= 1 of require/forbid "
                             "(C9)")
        for side in ("require", "forbid"):
            if side in bt:
                _check_endpoint(bt[side], f"{at}.between.{side}")
    assoc = entry["associate"]
    if not isinstance(assoc, list) or not assoc:
        raise ValueError(f"{at}.associate: needs >= 1 clause, order == "
                         "tier order, first satisfied wins (C1)")
    for j, cl in enumerate(assoc):
        cat = f"{at}.associate[{j}]"
        if not isinstance(cl, dict) or set(cl) - CLAUSE_KEYS or \
                not {"match", "a_key", "b_key"} <= set(cl):
            raise ValueError(f"{cat}: clause keys must be match/a_key/"
                             "b_key[/context] (C1)")
        if cl["match"] not in ("equality", "overlap"):
            raise ValueError(f"{cat}: match ∈ equality|overlap (C1)")
        if cl.get("context", "any") not in ("same_stream", "any"):
            raise ValueError(f"{cat}: context ∈ same_stream|any")
        for side in ("a_key", "b_key"):
            _check_keyexpr(cl[side], f"{cat}.{side}")
        # C11 (L-T4): scalar reads as arity 1; both sides must carry
        # the same arity for the componentwise conjunction to be a
        # total key.
        _na = len(cl["a_key"]) if isinstance(cl["a_key"], list) else 1
        _nb = len(cl["b_key"]) if isinstance(cl["b_key"], list) else 1
        if _na != _nb:
            raise ValueError(f"{cat}: a_key/b_key arity mismatch "
                             f"({_na} vs {_nb}) — compound keys pair "
                             "componentwise (C11)")


def _check_endpoint(node, at):
    if not isinstance(node, dict) or len(node) != 1 or \
            list(node)[0] not in ("event", "occurrence"):
        raise ValueError(f"{at}: endpoint must be a one-key map "
                         "{event:} or {occurrence:} (C6 form)")
    plane = list(node)[0]
    _check_predicate(node[plane], plane, f"{at}.{plane}")


def _check_predicate(node, plane, at, kinds=()):
    if not isinstance(node, dict) or not node or \
            set(node) - {"kind", "where", "any_of"}:
        raise ValueError(f"{at}: predicate keys must be a non-empty "
                         "subset of kind/where/any_of (C2)")
    if plane == "occurrence" and "kind" in node:
        raise ValueError(f"{at}: occurrence predicates carry no kind "
                         "column (C4)")
    known = set(kinds)
    if "kind" in node:
        ks = node["kind"]
        vals = ks if isinstance(ks, list) else [ks]
        for v in vals:
            if v != "any" and v not in KIND_NAMES:
                raise ValueError(f"{at}: unknown kind {v!r} — the "
                                 "<kind-name> closed set (C3)")
        known |= {v for v in vals if v in KIND_NAMES}
    for i, sub in enumerate(node.get("any_of", ())):
        if not isinstance(sub, dict) or set(sub) - {"kind", "where"} \
                or "any_of" in sub:
            raise ValueError(f"{at}.any_of[{i}]: members are plain "
                             "predicates, no nesting (C2)")
        _check_predicate(sub or {"kind": "any"}, plane,
                         f"{at}.any_of[{i}]", known)
    for i, fm in enumerate(node.get("where", ())):
        _check_field_match(fm, plane, f"{at}.where[{i}]", known)


def _path_ok(field, plane):
    if plane == "occurrence":
        if field in OCC_FIELDS or field == "command":
            return True
        return (field in ENVELOPE_FIELDS
                or field.startswith("trace.")
                or field.startswith("metadata.")
                or field.startswith("source.") or field == "seq"
                or field == "occurred_at")
    if field.startswith("payload."):
        return True                          # kind-gated below (C3)
    return (field in EVENT_EXTRA_FIELDS or field in ENVELOPE_FIELDS
            or field == "command" or field.startswith("source.")
            or field.startswith("metadata.")
            or field.startswith("trace."))


def _check_field_match(fm, plane, at, known_kinds):
    if not isinstance(fm, dict):
        raise ValueError(f"{at}: field-match must be a map (EBNF "
                         "<field-match>)")
    op = fm.get("op")
    if op not in _FIELD_OPS:
        raise ValueError(f"{at}: op ∈ eq|in|match|present (EBNF "
                         "<field-match>)")
    legal, need = _FIELD_OPS[op]
    if set(fm) - legal or "field" not in fm or (need and need not in fm):
        raise ValueError(f"{at}: field-match/op shape illegal (EBNF "
                         "<field-match>)")
    field = fm["field"]
    if plane == "occurrence" and (field.startswith("payload.")
                                  or field == "kind"):
        raise ValueError(f"{at}: {field!r} is an event-plane path — the "
                         "occurrence surface carries no payload/kind "
                         "(C4 double-plane gate)")
    if plane == "event" and field in OCC_FIELDS:
        raise ValueError(f"{at}: {field!r} is occurrence-plane only "
                         "(C4 double-plane gate)")
    if not _path_ok(field, plane):
        raise ValueError(f"{at}: field {field!r} not matchable on the "
                         f"{plane} plane (C3/C4)")
    if field == "seq" and op not in ("eq", "in"):
        raise ValueError(f"{at}: seq is content-match only (eq/in), never "
                         "an ordering operand — the L-T1 law lives in the "
                         "algorithm, not the declaration (C3)")
    if field == "verdict" and op == "eq" and \
            fm.get("value") not in VERDICT_VALUES:
        raise ValueError(f"{at}: verdict outside the closed set (C4)")
    if field == "row_hit" and op == "eq":
        if fm.get("value") not in _active_roster[0]:
            raise ValueError(f"{at}: row_hit value {fm.get('value')!r} is "
                             "not a checks-family row id of this roster "
                             "(C4/X13)")
    if op == "match":
        try:
            re.compile(fm["pattern"])
        except re.error as exc:
            raise ValueError(f"{at}: regex unparseable at registration "
                             f"(law: fail at load): {exc}") from None
        if field.startswith("payload."):
            # C3 payload table membership: the sub-key must name a field
            # of SOME kind's closed set (kind-exact gating is a
            # registration refinement; evaluation reads real payloads).
            sub = field.split(".", 1)[1].split(".")[0]
            gated = (known_kinds or KIND_NAMES)
            if not any(sub in PAYLOAD_FIELDS[k] for k in gated
                       if k in PAYLOAD_FIELDS):
                raise ValueError(f"{at}: payload path {field!r} names no "
                                 "kind's closed payload set (C3)")


_active_roster = [DEFAULT_ROW_ROSTER]


def _check_keyexpr(kx, at):
    if isinstance(kx, list):
        # <keyexpr-list> (L-T4 compound key, C11): components are
        # plain <keyexpr> — lists never nest; arity parity is a
        # clause-level check in _check_one_rule.
        if not kx:
            raise ValueError(f"{at}: a <keyexpr-list> needs >= 1 "
                             "component (C11)")
        for j, comp in enumerate(kx):
            if isinstance(comp, list):
                raise ValueError(f"{at}[{j}]: nested <keyexpr-list> is "
                                 "not a production (C11)")
            _check_keyexpr(comp, f"{at}[{j}]")
        return
    if isinstance(kx, str):
        if kx != "command":
            raise ValueError(f"{at}: the only bare keyexpr string is "
                             "'command' (C5)")
        return
    if not isinstance(kx, dict):
        raise ValueError(f"{at}: keyexpr must be a string or a map (C5)")
    if "const" in kx:
        raise ValueError(f"{at}: const() parses but is RESERVED — "
                         "registration rejects it (C8)")
    if set(kx) == {"field"}:
        if kx["field"] == "seq":
            raise ValueError(f"{at}: seq is never an association key — "
                             "ordering is engine-internal (C3/L-T1)")
        return
    if "tokens" in kx:
        if set(kx) - {"tokens", "from"}:
            raise ValueError(f"{at}: tokens() keys must be tokens[/from] "
                             "(C5 — no named regex constants)")
        try:
            re.compile(kx["tokens"])
        except re.error as exc:
            raise ValueError(f"{at}: tokens regex unparseable at "
                             f"registration: {exc}") from None
        frm = kx.get("from", "command")
        if isinstance(frm, dict):
            if set(frm) != {"field"} or frm["field"] == "seq":
                raise ValueError(f"{at}: from must be 'command' or "
                                 "{field: path} (C5)")
        elif frm != "command":
            raise ValueError(f"{at}: from must be 'command' or "
                             "{field: path} (C5)")
        return
    raise ValueError(f"{at}: keyexpr form unknown (C5)")


def register_rows(rows, *, roster=None):
    """Validate + precompile rule rows into the evaluation form (rows
    are linted deep-copied; unparseable regex, zombie keys and reserved
    forms die HERE, never at observation)."""
    cleaned = copy.deepcopy(list(rows))
    _active_roster[0] = frozenset(roster) if roster else \
        DEFAULT_ROW_ROSTER
    try:
        _check_rows(cleaned, _active_roster[0])
    finally:
        _active_roster[0] = DEFAULT_ROW_ROSTER
    out = []
    for entry in cleaned:
        e = copy.deepcopy(entry)
        _compile_endpoint(e["before"])
        _compile_endpoint(e["after"])
        row = {"rule": e["rule"], "cite": e.get("cite"),
               "_before": e["before"], "_after": e["after"],
               "_associate": e["associate"]}
        for cl in row["_associate"]:
            for side in ("a_key", "b_key"):
                _compile_walk(cl[side])
        bt = e.get("between")
        if isinstance(bt, dict):
            for side in ("require", "forbid"):
                if side in bt:
                    _compile_endpoint(bt[side])
            row["_between"] = bt
        out.append(row)
    return out


def _compile_endpoint(endpoint):
    (plane, pred), = endpoint.items()
    _compile_walk(pred)
    for sub in pred.get("any_of", ()):
        _compile_walk(sub)


# --------------------------------------------------- the built-in roster
#: the target-token pattern: the deleted steps._TARGET_RE (steps.py:
#: 406-411, re.IGNORECASE — the law retired WITH the block it served;
#: cite-only). C5: the legacy law enters as a LITERAL plus a cite, never
#: as a named constant smuggled across domains.
BUILTIN_TARGET_TOKENS_RE = (
    r"(?i)(?:^|\s)(?P<p>[\w./@+-]*/(?:test_|tests?/|spec_|conftest)"
    r"[\w./@+-]*|[\w./@+-]*[/\\](?:tests?|spec)[\\/\w.-]*|[\w./@+-]+"
    r"\.(?:py|js|jsx|ts|tsx|rs|go|java|rb))(?=\s|$)")

#: the code-path window pattern: the deleted steps._CODE_EXT_RE
#: (steps.py:399-401, re.IGNORECASE; docs/markdown deliberately
#: excluded — recorded decision, the require-face of the law).
BUILTIN_CODE_PATH_RE = (
    r"(?i)\.(?:py|js|jsx|ts|tsx|rs|go|java|c|cc|cpp|h|hpp|rb|sh|swift|kt"
    r"|php|toml|ya?ml|json)$")

# ONE built-in declarative row — the retired imperative chain law, in the
# rev3 §3.3 canonical D1 rowform (argus/grammar_examples.yaml entry
# "d1-builtin-fix-chain-rowform"). This data is that entry with the X14
# roster nail: the endpoints carry NO static row_hit clause because the
# chain law is checks-family-general — the deleted block fired for
# build/lint/review groups too (steps.py:1108-1170 @ 98ab19b), and a
# single eq value could not say so. Structural isomorphism to the
# example (modulo that nail and the regex literals the anchor law
# allows) is pinned in tests/test_v011_e1_grammar_selfcheck.py.
#
# associate tier order mirrors the deleted ladder (L-T1/L-T3/L-T4):
#   [0] command∧check EQUALITY, same stream (legacy same_w — :1125-1127;
#       the retired deriver iterated groups keyed by (check,command), so
#       the tier was group-scoped by construction — the compound key is
#       that scoping's declarative home, L-T4: one command declaring
#       multiple checks fans out into per-check evaluation)
#   [1] target-token OVERLAP, same stream (legacy similar — :1131-1136;
#       sibling checks pair HERE, exactly where the legacy ladder put
#       them, never in tier [0])
#   [2] target-token OVERLAP, any stream  (legacy cross∩overlap :1137-42)
#   [3] command EQUALITY, any stream      (legacy cross∩equality; the
#       deleted pool was the union with one max — first-satisfied-tier
#       semantics here, equivalence-scope note in
#       sdd-v011/a4-report.md (the knife report, retirement note;
#       union-max edge corrected as provably unreachable — an
#       equality-compatible candidate's token set always equals the
#       green's, so it lands in tier [2] too: E-1 doc §9.2)
BUILTIN_ROWS = register_rows([{
    "rule": _CHAIN_RULE_ID,
    "before": {"occurrence": {"where": [
        {"field": "verdict", "op": "eq", "value": "failed"}]}},
    "after": {"occurrence": {"where": [
        {"field": "verdict", "op": "eq", "value": "passed"}]}},
    "associate": [
        {"match": "equality",
         "a_key": ["command", {"field": "check"}],
         "b_key": ["command", {"field": "check"}],
         "context": "same_stream"},
        {"match": "overlap",
         "a_key": {"tokens": BUILTIN_TARGET_TOKENS_RE, "from": "command"},
         "b_key": {"tokens": BUILTIN_TARGET_TOKENS_RE, "from": "command"},
         "context": "same_stream"},
        {"match": "overlap",
         "a_key": {"tokens": BUILTIN_TARGET_TOKENS_RE, "from": "command"},
         "b_key": {"tokens": BUILTIN_TARGET_TOKENS_RE, "from": "command"},
         "context": "any"},
        {"match": "equality", "a_key": "command", "b_key": "command",
         "context": "any"},
    ],
    "between": {"require": {"event": {
        "kind": "artifact",
        "where": [{"field": "payload.path", "op": "match",
                   "pattern": BUILTIN_CODE_PATH_RE,
                   "cite": "steps.py:399-401 _CODE_EXT_RE verbatim "
                           "(docs/markdown deliberately excluded)"}]}}},
    "cite": "steps.py:1108-1160 red->green chain law (v0.0.7.1 55d8680)"
            " — retired into this row by knife A4 (X1 no-second-engine)",
}])


# ------------------------------------------------------- observer provider
class SequenceObserver:
    """The A4 delivery through A3's observer protocol (a3-report seam
    statement): grammar rows where TableObserver's class hits live
    today, and forbid/require facts through ``contradictions()`` — zero
    signature change in deviations.py, zero A3 rework.

    ``rows``: registered sequence rule rows (the evaluation form).
    Window scoping: an endpoint counts in a window when its seq is
    inside it (window = the sole judgment coordinate, schema-spec §2);
    occurrence endpoints anchor at their call seq (C6).
    """

    def __init__(self, rows):
        self._rows = list(rows)
        self._by_id = {r["rule"]: r for r in self._rows}

    def detector(self, skill_id, row_key):
        return row_key in self._by_id

    def observe(self, skill_id, window, events):
        pool = build_pool(events, [])
        hits = {}
        for rule in self._rows:
            got = [m["ref"] for m in pool
                   if _w.in_window(window, m["seq"])
                   and _endpoint_hit(m, rule["_after"])]
            if got:
                hits[rule["rule"]] = got
        return hits

    def contradictions(self, skill_id, window, events):
        """forbid-as-abuse facts (plan §1-A4 ③): a FORBID endpoint that
        hits inside the window contradicts the rule's claim — the ONLY
        source allowed to light a Modified row; a claim alone never
        makes one (deviations consumes through the seam)."""
        out = []
        inside_pool = build_pool(events, [])
        for rule in self._rows:
            bt = rule.get("_between") or {}
            if "forbid" not in bt:
                continue
            for m in inside_pool:
                if _w.in_window(window, m["seq"]) and \
                        _endpoint_hit(m, bt["forbid"]):
                    out.append({"row": {"row_key": rule["rule"],
                                        "ordinal": 0,
                                        "text": rule["rule"]},
                                "event": m["ref"]})
        return out

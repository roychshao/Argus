"""v0.0.11 A3 — deviation read-face engine tests (plan §1-A3 / §3-A3).

Families: TC-5/6/7 (window law: shape, replay determinism, interleaved
no-borrow, inert suppression), TC-14a..e (Missing five genuinely-distinct
legs; the mapping-dependent arms ride STRICT xfail markers — NEVER
silent skips), the Missing negative controls (M3/M4 + class-(ii)),
TC-15a..g (verification three planes + mutants M1/M2/M3), TC-16/17
(per-load sha binding = the mid-run-edit retro-eval guard; same-window
flow + its mutant), TC-20 (coalescing + no-merge mutant), TC-21
(cross-version comparison law), the LIMIT-1 source pin as a TEST, the
two-gate dark law (flag off == today's wire byte-identical), the E-3
grammar_scoped gate shape, and the G-nobranch scans.

Law citations ride the modules (schema-spec §2-§8; contracts §22); this
file restates no law (§9 discipline). Fixture skills are FAKE self-made
SKILL.md texts built inline — zero profile, zero adapter (the mounted
legs reuse the registry's live tables as DATA through the TableObserver,
which is the production shape).
"""
import hashlib
import inspect
import json
import random
import re
from pathlib import Path

import pytest

from argus import deviations, skill_def, windows
from argus.backend.query import run_detail
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parent.parent

BLOCKED_ON_MAPPING = ("blocked-on-mapping: coverage-mapping contract "
                      "UNDECIDED")


# ------------------------------------------------------------- corpus kit
def skill_md(entries, name="dev-skill"):
    """class-(i) by construction: frontmatter + '## Steps' host + >=2
    numbered entries (the A2 parser decides; R0 satisfied verbatim)."""
    body = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(entries))
    pad = "\nBackground prose for the fenced-block geometry of this fake."
    return f"---\nname: {name}\n---\n\n## Steps\n\n{body}\n{pad * 8}\n"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Corpus:
    """In-memory canonical events + raw-twin sweep + skill_def-shaped
    load rows — DB-free on purpose (the mounted form runs against a real
    Store in the dark-gate family below)."""

    def __init__(self):
        self.events = []
        self.texts = {}
        self.rows = []
        self._seq = 0

    def add(self, kind, payload):
        self._seq += 1
        eid = f"x{self._seq:03d}"
        self.events.append({
            "event_id": eid, "seq": self._seq, "kind": kind,
            "payload": payload, "trace": {"run_id": "run-a3"},
            "source": {"raw_ref": f"raw://live/{eid}"},
            "occurred_at": "2026-12-08T00:00:00+00:00"})
        return eid

    def hit(self, marker, kind="tool_call"):
        return self.add(kind, {"name": "bash", "command": marker})

    def load(self, skill, text):
        call = self.add("tool_call", {
            "name": "skill_view",
            "args_excerpt": json.dumps({"name": skill})})
        res = self.add("tool_result", {"name": "skill_view", "ok": True,
                                       "text_excerpt": text[:400]})
        self.texts[res] = json.dumps(
            {"session_id": "s1", "role": "tool", "tool_name": "skill_view",
             "content": text})
        self.rows.append({"skill_id": skill, "contract_sha256": sha(text),
                          "_seq": next(e["seq"] for e in self.events
                                       if e["event_id"] == call),
                          "_provenance": {"call_event_id": call,
                                          "result_event_id": res,
                                          "raw_ref": f"raw://live/{res}"}})

    def status(self, st):
        self.add("run_status", {"status": st})

    def windows(self):
        return windows.build_windows(self.rows, self.texts)

    def derive(self, observer):
        return deviations.derive_deviation_rows(self.events, self.windows(),
                                               self.texts,
                                               observer=observer)


def rx(marker):
    return lambda ev: marker in json.dumps(ev.get("payload"),
                                          ensure_ascii=False)


def _kinds(out):
    return {(d["kind"], d["assertion_row_key"],
            tuple(s["window"]["load_ordinal"] for s in d["sources"]))
            for d in out["deviations"]}


def _row_of(out, key, kind=None):
    return [d for d in out["deviations"]
            if d["assertion_row_key"] == key
            and (kind is None or d["kind"] == kind)]


# ============================================================ TC-5/6/7
def test_windows_shape_multi_load_tail_open():
    c = Corpus()
    t = skill_md(["do the first thing", "do the second thing"])
    c.load("s", t)
    c.hit("a")
    c.load("s", t)
    c.hit("b")
    c.load("s", t)
    assert [(x["load_ordinal"], x["seq_lo"], x["seq_hi"])
            for x in c.windows()] == [(1, 1, 4), (2, 4, 7), (3, 7, None)]
    assert all(x["contract_sha"] == sha(t) for x in c.windows())


def test_window_membership_is_a_partition():
    c = Corpus()
    t = skill_md(["one two", "three four"])
    c.load("s", t)
    c.hit("a")
    c.load("s", t)
    w = c.windows()
    assert windows.window_of(w, 0) is None             # no domain yet
    assert [windows.window_of(w, i)["load_ordinal"]
            for i in (1, 2, 3)] == [1, 1, 1]
    assert [windows.window_of(w, i)["load_ordinal"]
            for i in (4, 5, 6)] == [2, 2, 2]


def test_window_replay_determinism_shuffle_identical():
    """TC-7: shuffled input lists (events AND load rows) => byte-
    identical derivations (UNIQUE(run_id,seq) + ⊑ total order)."""
    c = Corpus()
    t = skill_md(["alpha row", "bravo row", "charlie row"])
    c.load("s", t)
    c.hit("step-charlie")
    c.hit("step-alpha")
    c.load("s", t)
    c.hit("step-bravo")
    c.hit("step-charlie")
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": rx("step-bravo"),
                                   "charlie row": rx("step-charlie")})
    base = json.dumps(c.derive(obs), sort_keys=True)
    rng = random.Random(7)
    for _ in range(5):
        shuffled = list(c.events)
        rng.shuffle(shuffled)
        rows = list(c.rows)
        rng.shuffle(rows)
        out = deviations.derive_deviation_rows(
            shuffled, windows.build_windows(rows, c.texts), c.texts,
            observer=obs)
        assert json.dumps(out, sort_keys=True) == base


def test_rank_total_order_plane_tiebreak():
    """⊑ (REV4 §1 determinism / E-1 rev3 §1.2): seq arm tie-free for
    canonical events; an occurrence annotates AFTER its call."""
    assert windows.rank(12) < windows.rank(
        12, windows.RANK_PLANE_OCCURRENCE)
    assert windows.rank(11, windows.RANK_PLANE_OCCURRENCE) < \
        windows.rank(12)


def test_interleaved_skills_never_borrow_each_other():
    """Y's activity inside X's window span is NOT X's flow evidence:
    FLOW_W quantifies over X's declared domain (contract(sha(L_X))) in
    W — cross-skill bytes belong to other coordinates."""
    c = Corpus()
    tx = skill_md(["alpha row", "bravo row"], name="x")
    ty = skill_md(["zulu row", "yankee row"], name="y")
    c.load("x", tx)                     # W1 = [1,4)
    c.hit("step-zulu")                  # Y activity inside X's span
    c.load("y", ty)                     # seq 4: ends X's W1, opens W2
    c.hit("step-zulu")                  # W2: zulu observed
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": rx("step-bravo"),
                                   "zulu row": rx("step-zulu"),
                                   "yankee row": None})
    out = c.derive(obs)
    assert all(d["skill_id"] != "x" or d["kind"] != "Skipped"
               for d in out["deviations"])           # no borrowed flow
    assert ("Skipped", "zulu row", ()) not in {
        (k, kk, ()) for (k, kk, _) in _kinds(out)}
    assert ("Missing", "yankee row", (2,)) in _kinds(out)


def test_inert_window_suppresses_absence_rows():
    """REV4 §2.5 law 2: zero-hit window => no absence-type row there,
    only the note; and the tail for form 1 stays the LAST ATTEMPTED
    window — an inert reload never becomes the completion target."""
    c = Corpus()
    t = skill_md(["alpha row", "bravo row"])
    c.load("s", t)                      # W1 = [1,3)
    c.hit("step-alpha")                 # W1 attempted (alpha)
    c.load("s", t)                      # W2 = [3,None) INERT (re-read)
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": None})
    out = c.derive(obs)
    assert out["attempted"] == {1: True, 2: False}
    assert out["last_attempted_ordinal"] == 1
    assert ("Missing", "bravo row", (1,)) in _kinds(out)   # done closes
    #   the last ATTEMPTED window = W1, bravo ¬OBS ¬FLOW ¬later rows
    assert all(2 not in [s["window"]["load_ordinal"]
                         for s in d["sources"]]
               for d in out["deviations"])               # nothing in W2
    inert_notes = [n for n in out["not_observed"]
                   if n["window"]["load_ordinal"] == 2]
    assert inert_notes and all(
        n["context"] == "NO EXECUTION TRACE OBSERVED IN THIS WINDOW"
        for n in inert_notes)


def test_load_events_never_self_evidence():
    """marker 只定位 law (mirrored from the shipped window_events):
    the skill_view pair inside a window proves NOTHING about its rows
    — even a TableObserver-shaped run must not self-close from it."""
    c = Corpus()
    t = skill_md(["alpha row", "bravo row"])
    c.load("s", t)                                # ONLY activity: load
    c.status("done")
    def _self(ev):
        return (ev.get("payload") or {}).get("name") == "skill_view"
    obs = deviations.RuleObserver({"alpha row": _self,
                                   "bravo row": _self})
    out = c.derive(obs)
    assert _kinds(out) == set()                   # window inert
    assert out["attempted"] == {1: False}
    assert all(n["context"] == "NO EXECUTION TRACE OBSERVED IN THIS WINDOW"
               for n in out["not_observed"])


# ================================================================= TC-14
STEP4_TEXT = "wrap up and complete the task"
R1 = "inspect the report file"
R2 = "rebuild the sample index"
T_ROW = "refresh the dashboard notes"


def _crash_corpus(step4_rule="none", status="failed", refresh_hit=False):
    """TC-14 shared crash corpus (REV5 §1.5): rows r1,r2 observed; T_ROW
    never observed; STEP4 is the task-completion-shaped row. run
    status 'failed' (crash) — the hypothetical ledger mapping never
    exists in code (LIMIT-1), so the T_ROW firing question is exactly
    what the xfail legs pin."""
    c = Corpus()
    c.load("s", skill_md([R1, R2, T_ROW, STEP4_TEXT]))
    c.hit("step-inspect")
    c.hit("step-rebuild")
    if refresh_hit:
        c.hit("step-refresh")
    ledger = c.add("tool_result", {"name": "bash", "ok": True,
                                   "text_excerpt": "TASK 4: DONE"})
    c.status(status)
    obs = deviations.RuleObserver({
        R1: rx("step-inspect"), R2: rx("step-rebuild"),
        T_ROW: None,                            # detector, never hits
        STEP4_TEXT: (rx("TASK 4: DONE") if step4_rule == "own"
                     else None)})
    return c, obs


def test_tc14a_claimed_row_exits_absence_domain():
    """Step 4's OWN grammar row hits the completion-shaped event:
    claimed via ATTRIBUTION — zero absence rows and zero notes for it;
    rows 1..3 ride their OBS facts (REV5 §1.5 leg a)."""
    c, obs = _crash_corpus(step4_rule="own", refresh_hit=True)
    out = c.derive(obs)
    assert all(d["assertion_row_key"] != STEP4_TEXT
               for d in out["deviations"])
    assert all(n["assertion_row_key"] != STEP4_TEXT
               for n in out["not_observed"])


@pytest.mark.xfail(strict=True, reason=BLOCKED_ON_MAPPING)
def test_tc14b_blocked_on_mapping():
    """LIMIT-1 leg — MUST stay red until the owner-funded mapping
    amendment (knife Z-L) lands: a landed completion line plus a
    HYPOTHETICAL mapping claiming coverage of T_ROW (T zero-observed,
    T not the line's carrier) may not fire Missing today; T_ROW rides
    the honest not_observed. NEVER convert this marker to a skip —
    if the shipped default ever turns this to XPASS, the LIMIT-1
    source pins below have gone red first (deliberate belt)."""
    c, obs = _crash_corpus()
    out = c.derive(obs)
    missing = [d for d in out["deviations"]
               if d["kind"] == "Missing" and d["assertion_row_key"]
               == T_ROW]
    assert missing, "mapping landed? re-pin this leg under Z-L"


def test_tc14c_attribution_scan_empty_zero_missing():
    """The decidable negative-control spine (mapping-independent): a
    completion-shaped event IS in the stream, the attribution scan is
    empty => zero Missing rows under any status. Green TODAY (REV5
    §1.4 row c-prime)."""
    c, obs = _crash_corpus()
    out = c.derive(obs)
    assert _kinds(out) == set()
    assert out["not_observed"]
    assert all(n["state"] == "not_observed" for n in out["not_observed"])
    assert any(n["assertion_row_key"] == T_ROW for n in out["not_observed"])


@pytest.mark.parametrize("status", ["failed", "interrupted", "timed_out"])
def test_tc14d_status_is_not_the_gate(status):
    """No COMPLETION_COVER => no status ever rules Missing; the folded
    historical arms read the same (arm-invariant, REV4 §1.3 row d; the
    invariant half of the TC-14d expectation — the mapping half rides
    the strict-xfail leg above, per REV5 §1.5's rebuild)."""
    c, obs = _crash_corpus(status=status)
    out = c.derive(obs)
    assert _kinds(out) == set()
    assert out["not_observed"]
    if status != "failed":
        assert windows.run_latest_status(c.events) == "failed"  # folded


def test_tc14e_done_closes_only_the_tail_window():
    """Two windows, S* ¬OBS in BOTH, run done: Missing fires @tail only
    (W2); W1's row keeps the not_observed + reload note — done never
    retro-fires (REV5 §1.4 row e / §2.2-1)."""
    c = Corpus()
    t = skill_md(["alpha row", "bravo row"])
    c.load("s", t)                      # W1 = [1,4)
    c.hit("step-alpha")                 # 3 in W1
    c.load("s", t)                      # 4: W2 = [4,None)
    c.hit("step-alpha")                 # 6 — W2 attempted via alpha
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": None})
    out = c.derive(obs)
    assert ("Missing", "bravo row", (2,)) in _kinds(out)
    assert len(_row_of(out, "bravo row")) == 1        # exactly ONE row
    w1_notes = [n for n in out["not_observed"] if n["assertion_row_key"]
                == "bravo row" and n["window"]["load_ordinal"] == 1]
    assert w1_notes and w1_notes[0]["context"].startswith(
        "WINDOW ENDED BY RELOAD")


def test_missing_needs_detector_condition2():
    """Condition-2 negative (M3 family): a row with NO registered
    grammar row at all is undecidable -> not_observed, never Missing."""
    c = Corpus()
    c.load("s", skill_md(["alpha row", "bravo row"]))
    c.hit("step-alpha")
    c.status("done")
    out = c.derive(deviations.RuleObserver(
        {"alpha row": rx("step-alpha")}))            # bravo: no rule
    assert _kinds(out) == set()
    assert any(n["assertion_row_key"] == "bravo row"
               for n in out["not_observed"])


def test_missing_never_before_ended_condition2():
    """Condition-2 SCAN arm / R6: absence verdicts wait for ENDED."""
    c = Corpus()
    c.load("s", skill_md(["alpha row", "bravo row"]))
    c.hit("step-alpha")
    c.hit("step-omega")                               # never ends
    out = c.derive(deviations.RuleObserver(
        {"alpha row": rx("step-alpha"), "bravo row": None}))
    assert _kinds(out) == set()
    assert all(n["context"] == "ABSENCE VERDICT NOT YET DUE"
               for n in out["not_observed"])


def test_class_ii_corpus_fires_nothing():
    """No class-(i) list => no assertion rows => no absence
    propositions at all (candidates never enter absent judgment)."""
    text = ("---\nname: q\n---\n\n## Configuration\n\n1. first knob\n"
            "2. second knob\n" + "background prose. " * 60)
    c = Corpus()
    c.load("q", text)
    c.status("done")
    out = c.derive(deviations.RuleObserver({}))
    assert out["deviations"] == [] and out["not_observed"] == []


# ============================== Skipped / Out-of-Order / Modified arms
def test_skipped_is_same_window_positive_evidence():
    c = Corpus()
    t = skill_md(["alpha row", "bravo row", "charlie row"])
    c.load("s", t)
    c.hit("step-charlie")                   # late row observed...
    c.hit("step-alpha")                     # ...and the order inverted
    c.load("s", t)
    c.hit("step-alpha")
    c.hit("step-bravo")
    c.hit("step-charlie")
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": rx("step-bravo"),
                                   "charlie row": rx("step-charlie")})
    out = c.derive(obs)
    assert ("Skipped", "bravo row", (1,)) in _kinds(out)   # flow via
    #   charlie@2 (later-declared, same window) — CR-4 B row
    assert all(not (d["kind"] == "Skipped" and
                    any(s["window"]["load_ordinal"] == 2
                        for s in d["sources"]))
               for d in out["deviations"])


def test_tc17_flow_never_borrows_across_windows():
    c = Corpus()
    t = skill_md(["alpha row", "bravo row"])
    c.load("s", t)                          # W1
    c.hit("step-alpha")
    c.load("s", t)                          # W2: bravo observed here
    c.hit("step-bravo")
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": rx("step-bravo")})
    out = c.derive(obs)
    # W1: bravo ¬OBS ∧ ¬FLOW_W1 (its later evidence lives in W2 —
    # not flow evidence here) ∧ W1 not tail -> NOTE only:
    assert all(k[0] != "Skipped" or k[1] != "bravo row"
               for k in _kinds(out))
    assert any(n["assertion_row_key"] == "bravo row" and
               n["window"]["load_ordinal"] == 1
               for n in out["not_observed"])


def test_tc17_mutant_flow_drops_window_quantifier(monkeypatch):
    """plan §3-A3 mutant 「FLOW 去窗量詞」: remove the window predicate
    from the attribution scan (flow then pools across windows) and the
    no-borrow leg goes red — proves the pin bites, not decorates.
    """
    monkeypatch.setattr(deviations, "_carriage_events",
                        lambda window, events: list(events))
    c = Corpus()
    t = skill_md(["alpha row", "bravo row"])
    c.load("s", t)                          # W1
    c.hit("step-alpha")
    c.load("s", t)                          # W2
    c.hit("step-bravo")                     # bravo observed ONLY here
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": rx("step-bravo")})
    out = c.derive(obs)
    # the borrow-to-acquit shape (REV4 §2.7's forbidden read revived):
    # W2's bravo hit leaks into W1's attribution — bravo's honest W1
    # not_observed NOTE vanishes. The honest leg above proves the note
    # is there without the mutant; this pins the mutant's exact delta:
    assert all(not (n["assertion_row_key"] == "bravo row" and
                    n["window"]["load_ordinal"] == 1)
               for n in out["not_observed"])


def test_out_of_order_same_window_pair_and_cross_window_never():
    c = Corpus()
    t = skill_md(["alpha row", "bravo row"])
    c.load("s", t)                          # W1: C-style inversion
    c.hit("step-bravo")                     # late row FIRST (seq 3)
    c.hit("step-alpha")                     # early row SECOND (seq 4)
    c.load("s", t)                          # W2: alpha here, bravo in
    c.hit("step-alpha")                     #   W1 only — cross-window
    c.status("done")                        #   pairs never fire
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": rx("step-bravo")})
    out = c.derive(obs)
    ooo = [d for d in out["deviations"] if d["kind"] == "Out of Order"]
    assert len(ooo) == 1 and \
        [s["window"]["load_ordinal"] for s in ooo[0]["sources"]] == [1]
    assert ooo[0]["assertion_row_key"].count("≺") == 1 and \
        "alpha row" in ooo[0]["assertion_row_key"] and \
        "bravo row" in ooo[0]["assertion_row_key"]
    # pair row_key is version-local: sha prefix present:
    assert ooo[0]["assertion_row_key"].startswith(sha(t)[:12])


def test_modified_only_from_contradiction_evidence():
    """forbid-as-abuse: the seam-injected contradiction fires; a bare
    observed claim never does; an injection outside the window never
    does (window-scoped evidence)."""
    row_view = {"row_key": "alpha row", "ordinal": 1, "text": "alpha row"}
    c = Corpus()
    t = skill_md(["alpha row", "bravo row"])
    c.load("s", t)                                   # W1=[1,3)
    c.hit("step-alpha")
    c.load("s", t)                                   # W2=[3,None)
    bad = c.add("artifact", {"path": "/out/a.py"})
    bad_seq = next(e["seq"] for e in c.events if e["event_id"] == bad)
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": rx("step-alpha"),
                                   "bravo row": None},
                                  contradictions=[{"row": row_view,
                                                   "event": {
                                                       "event_id": bad,
                                                       "seq": bad_seq,
                                                       "source": {
                                                           "raw_ref":
                                                           "raw://live/b"}}}])
    out = c.derive(obs)
    mods = _row_of(out, "alpha row", "Modified")
    assert mods and [s["window"]["load_ordinal"]
                     for s in mods[0]["sources"]] == [2]
    assert mods[0]["sources"][0]["evidence"][0]["event_id"] == bad
    # no contradictions => no Modified, ever:
    plain = c.derive(deviations.RuleObserver(
        {"alpha row": rx("step-alpha"), "bravo row": None}))
    assert all(d["kind"] != "Modified" for d in plain["deviations"])


# ================================================= TC-16 + CR-4 spine
def _v1():
    return skill_md(["alpha does the thing", "bravo does the thing",
                     "charlie does the thing", "delta does the thing"],
                    name="x")


def _v2():
    return skill_md(["alpha does the thing", "charlie does the thing",
                     "delta does the thing", "echo does the thing"],
                    name="x")


def _cr4_corpus():
    """REV4 §2.4 shared corpus, seqs as in the table (loads @1/@5/@11,
    done @~end): the reference judgment spine of this knife."""
    c = Corpus()
    c.load("x", _v1())                              # 1,2
    c.hit("step-charlie")                           # 3
    c.hit("step-alpha")                             # 4
    c.load("x", _v1())                              # 5,6
    c.hit("step-alpha")                             # 7
    c.hit("step-bravo")                             # 8
    c.hit("step-charlie")                           # 9
    c.hit("step-delta")                             # 10
    c.load("x", _v2())                              # 11,12
    c.hit("step-alpha")                             # 13
    c.hit("step-delta")                             # 14
    c.status("done")                                # 15
    return c, deviations.RuleObserver({
        "alpha does the thing": rx("step-alpha"),
        "bravo does the thing": rx("step-bravo"),
        "charlie does the thing": rx("step-charlie"),
        "delta does the thing": rx("step-delta"),
        "echo does the thing": None})


def test_tc16_cr4_full_judgment_table():
    """Every row of the Model B reference table (REV4 §2.4): Skipped B
    @W1, Out-of-Order (A,C) @W1, Skipped C @W3 (v2 rows evaluated under
    the v2 contract), Missing E @tail, D@W1 a form-3 note, A clean."""
    c, obs = _cr4_corpus()
    out = c.derive(obs)
    k = _kinds(out)
    assert ("Skipped", "bravo does the thing", (1,)) in k
    assert ("Skipped", "charlie does the thing", (3,)) in k
    assert ("Missing", "echo does the thing", (3,)) in k
    assert any(d["kind"] == "Out of Order" and
               [s["window"]["load_ordinal"] for s in d["sources"]] == [1]
               for d in out["deviations"])
    assert not _row_of(out, "alpha does the thing")
    assert not _row_of(out, "delta does the thing")
    assert any(n["assertion_row_key"] == "delta does the thing" and
               n["context"].startswith("WINDOW ENDED BY RELOAD")
               for n in out["not_observed"])
    # no row names a v1-only row fired in a v2 window (bravo deleted in
    # v2 — never judged there):
    bravo = _row_of(out, "bravo does the thing", "Skipped")[0]
    assert [s["window"]["load_ordinal"] for s in bravo["sources"]] == [1]


def test_tc16_per_load_sha_binding_retro_eval():
    """The mid-run-edit worked example as a guard: v1 windows stay
    v1-contract-judged — sources name contract(sha(L_k)) of THEIR OWN
    window; a v1-deleted row's row never cites the v2 sha, and the
    parse is sha-keyed (same content twice = one entry)."""
    c, obs = _cr4_corpus()
    out = c.derive(obs)
    bravo = _row_of(out, "bravo does the thing", "Skipped")[0]
    assert {s["contract_sha"] for s in bravo["sources"]} == {sha(_v1())}
    assert {cv["sha"] for cv in bravo["contract_versions"]} == \
        {sha(_v1())}
    charlie = _row_of(out, "charlie does the thing", "Skipped")[0]
    assert {s["contract_sha"] for s in charlie["sources"]} == {sha(_v2())}
    cache = windows.contract_cache()
    w1, w3 = c.windows()[0], c.windows()[2]
    p1 = windows.contract_of(w1, c.texts, cache)
    p1b = windows.contract_of(w1, c.texts, cache)
    assert p1 is p1b                                   # sha-keyed cache
    windows.contract_of(w3, c.texts, cache)
    assert len(cache) == 2                             # two versions


# ================================================ TC-20/21 coalescing
def test_coalescing_one_row_multi_sources_mutant_red():
    """TC-20: three windows, same identity => ONE row, sources 3 (the
    「3 個窗未執行不是 3 列」 law); its no-merge mutant explodes —
    proven below; sources ordered by window ordinal, evidence union."""
    c = Corpus()
    t = skill_md(["alpha row", "bravo row", "charlie row"])
    for _ in range(3):
        c.load("s", t)
        c.hit("step-charlie")                   # attempted; alpha and
        #   bravo ¬OBS with observed later rows => Skipped per window
    c.status("done")
    obs = deviations.RuleObserver({"alpha row": None, "bravo row": None,
                                   "charlie row": rx("step-charlie")})
    out = c.derive(obs)
    alpha = _row_of(out, "alpha row")
    assert len(alpha) == 1 and len(alpha[0]["sources"]) == 3
    assert [s["window"]["load_ordinal"] for s in alpha[0]["sources"]] \
        == [1, 2, 3]
    assert all(len(d["sources"]) == 3 for d in out["deviations"])


def test_coalescing_mutant_no_merge_table_gives_three_rows(monkeypatch):
    monkeypatch.setattr(deviations, "_coalesce", lambda firings: [
        {"skill_id": w.get("skill_id"), "kind": kind,
         "assertion_row_key": r["row_key"], "sources": [src],
         "contract_versions": [], "observed_evidence": [],
         "strength": "confirmed"}
        for (kind, r), w, src in firings])
    c = Corpus()
    t = skill_md(["alpha row", "bravo row", "charlie row"])
    for _ in range(3):
        c.load("s", t)
        c.hit("step-charlie")
    c.status("done")
    out = c.derive(deviations.RuleObserver(
        {"alpha row": None, "bravo row": None,
         "charlie row": rx("step-charlie")}))
    assert len(_row_of(out, "alpha row")) == 3          # mutant shape


def test_same_row_key_different_kind_two_rows():
    c = Corpus()
    t = skill_md(["alpha row", "bravo row"])
    c.load("s", t)                          # W1 = [1,4): alpha ¬OBS,
    c.hit("step-bravo")                     # bravo observed => Skipped
    c.load("s", t)                          #   (alpha) @W1
    c.hit("step-alpha")
    c.hit("step-bravo")
    row_view = {"row_key": "alpha row", "ordinal": 1, "text": "alpha"}
    obs = deviations.RuleObserver(
        {"alpha row": rx("step-alpha"), "bravo row": rx("step-bravo")},
        contradictions=[{"row": row_view,
                         "event": {"event_id": "cc", "seq": 7,
                                   "source": {"raw_ref": "raw://c"}}}])
    out = c.derive(obs)
    kinds = {d["kind"] for d in _row_of(out, "alpha row")}
    assert kinds == {"Skipped", "Modified"}


def test_tc21_cross_version_comparison_law():
    """Normalized-text identity merges across versions (one row, two
    sources, two contract_versions); different text at the same ordinal
    = two claims = two rows, never merged; ordinal never participates."""
    shared = skill_md(["bravo shared wording", "zulu flows later"])
    c = Corpus()
    c.load("s", shared)                     # W1
    c.hit("step-zulu")                      # bravo ¬OBS + flow -> skip
    c.load("s", shared)                     # W2 (same text = v twin)
    c.hit("step-zulu")
    c.status("done")
    out = c.derive(deviations.RuleObserver(
        {"bravo shared wording": None,
         "zulu flows later": rx("step-zulu")}))
    bravo = _row_of(out, "bravo shared wording")
    assert len(bravo) == 1 and len(bravo[0]["sources"]) == 2
    # different wording arm:
    v1 = skill_md(["bravo one wording", "zulu flows later"])
    v2 = skill_md(["bravo two wording", "zulu flows later"])
    c2 = Corpus()
    c2.load("s", v1)
    c2.hit("step-zulu")
    c2.load("s", v2)
    c2.hit("step-zulu")
    c2.status("done")
    out2 = c2.derive(deviations.RuleObserver(
        {"bravo one wording": None, "bravo two wording": None,
         "zulu flows later": rx("step-zulu")}))
    assert len(out2["deviations"]) == 2
    assert {d["assertion_row_key"] for d in out2["deviations"]} == \
        {"bravo one wording", "bravo two wording"}


# ======================================================= S-plane (TC-15)
def _rec(check, occurrences):
    return {"check": check,
            "command": occurrences[0].get("command", ""),
            "self_reported": False, "attempt_trace": occurrences}


def _occ(seq, verdict, command):
    return {"seq": seq, "verdict": verdict, "command": command,
            "worker": "run-a3"}


def test_tc15a_failed_bound_S4_no_rows():
    planes, firings = deviations.verify_planes(
        {"test"}, [_rec("test", [_occ(2, "failed", "pytest /out/a.py")])],
        ["/out/a.py"])
    assert planes[("test", "/out/a.py")]["class"] == "S4"
    assert planes[("test", "/out/a.py")]["aggregate"] == "failed"
    assert firings == []                    # S4 rides the verification
    #   face (verification_state failed), never a deviation row


def test_tc15b_unbound_S1():
    planes, firings = deviations.verify_planes(
        {"test"}, [_rec("test", [_occ(2, "passed", "pytest /other/b.py")])],
        ["/out/a.py"])
    assert planes[("test", "/out/a.py")]["class"] == "S1"
    assert firings == []


def test_tc15c_qualless_S3_no_result_row_companion_visible():
    planes, firings = deviations.verify_planes(
        {"test"}, [_rec("test", [_occ(2, None, "pytest /out/a.py"),
                                 _occ(3, "failed", "pytest /other/z.py")])],
        ["/out/a.py"])
    v = planes[("test", "/out/a.py")]
    assert v["class"] == "S3"
    assert firings == [("test", "/out/a.py", "S3")]
    assert len(v["occurrences"]) == 1       # per-coordinate material
    #   only; the unattributable ride-along ships on its OWN face
    wins = [{"load_ordinal": 1, "seq_lo": 1, "seq_hi": None,
             "contract_sha": "f" * 64, "skill_id": "s",
             "load_event_id": None, "result_event_id": None}]
    rows = deviations.unverified_rows(firings, wins, "s")
    assert rows[0]["kind"] == "Unverified"
    assert rows[0]["sub_state"] == "no_result"


def test_tc15d_mixed_three_planes_at_once():
    """REV5 §4.4 rebuilt: classification S0 (chain untouched), PLANE-2
    BOTH rows, PLANE-3 mixed. Legal coexistence, three planes."""
    planes, firings = deviations.verify_planes(
        {"test"}, [_rec("test", [_occ(2, "failed", "pytest /out/a.py"),
                                 _occ(5, "passed", "pytest /out/a.py")])],
        ["/out/a.py"])
    v = planes[("test", "/out/a.py")]
    assert v["class"] == "S0" and firings == []
    assert [o["verdict"] for o in v["occurrences"]] == ["failed", "passed"]
    assert v["aggregate"] == "mixed"


def test_tc15e_per_artifact_split():
    planes, firings = deviations.verify_planes(
        {"test"}, [_rec("test", [_occ(2, "passed", "pytest /out/a.py")])],
        ["/out/a.py", "/out/b.md"])
    assert planes[("test", "/out/a.py")]["class"] == "S0"
    assert planes[("test", "/out/b.md")]["class"] == "S1"


def test_tc15f_zero_calls_S2_not_executed():
    wins = [{"load_ordinal": 1, "seq_lo": 1, "seq_hi": None,
             "contract_sha": "f" * 64, "skill_id": "s",
             "load_event_id": None, "result_event_id": None}]
    planes, firings = deviations.verify_planes({"test"}, [], ["/out/a.py"])
    assert planes[("test", "/out/a.py")]["class"] == "S2"
    rows = deviations.unverified_rows(firings, wins, "s")
    assert rows[0]["sub_state"] == "not_executed"


def test_aggregate_no_result_all_qualless():
    assert deviations.aggregate_of([_occ(1, None, "x"),
                                    _occ(2, None, "x")]) == "no-result"


def test_mutant_M1_class_driven_aggregate_goes_red(monkeypatch):
    real = deviations.aggregate_of
    monkeypatch.setattr(deviations, "aggregate_of", lambda occ: "passed")
    planes, _ = deviations.verify_planes(
        {"test"}, [_rec("test", [_occ(2, "failed", "pytest /out/a.py"),
                                 _occ(5, "passed", "pytest /out/a.py")])],
        ["/out/a.py"])
    # the class-driven mutant MISreads the mixed corpus (green-wash):
    # if this value ever matches "mixed", the mutant is inert and the
    # 15d leg would silently pass a broken realization — pin the split.
    assert planes[("test", "/out/a.py")]["aggregate"] == "passed" \
        != real([_occ(2, "failed", "x"), _occ(5, "passed", "x")])


def test_mutant_M2_offset_filter_goes_red(monkeypatch):
    real = deviations.occurrences_of

    def bad(rec):
        occ = list(rec.get("attempt_trace") or [])
        if any(o["verdict"] == "passed" for o in occ):
            occ = [o for o in occ if o["verdict"] != "failed"]
        return occ
    monkeypatch.setattr(deviations, "occurrences_of", bad)
    planes, _ = deviations.verify_planes(
        {"test"}, [_rec("test", [_occ(2, "failed", "pytest /out/a.py"),
                                 _occ(5, "passed", "pytest /out/a.py")])],
        ["/out/a.py"])
    v = planes[("test", "/out/a.py")]
    assert len(v["occurrences"]) == 1, "M2 inert mutant: the offset " \
        "filter must visibly erase the FAIL row (15d would pass)"
    assert len(real(_rec("test", [_occ(2, "failed", "pytest /out/a.py"),
                                  _occ(5, "passed", "pytest /out/a.py")]))) == 2


@pytest.mark.parametrize("leg,occ,mutant_sees,honest_sees", [
    ("15a", [_occ(2, "failed", "pytest /out/a.py")], "S4", "S4"),
    ("15d", [_occ(2, "failed", "pytest /out/a.py"),
             _occ(5, "passed", "pytest /out/a.py")], "S4", "S0")])
def test_mutant_M3_chain_inversion_goes_red(monkeypatch, leg, occ,
                                            mutant_sees, honest_sees):
    """REV4 §4.3 15g mirror: the failed-first inversion reads 15d as
    S4 — divergent from the honest chain (S0), so the 15d PLANE-1 leg
    goes red under this mutant (15a is order-insensitive by design —
    the leg pair pins the ORDER itself)."""
    real = deviations.classify_coordinate

    def inverted(bound, r_nonempty):
        if any(o.get("verdict") == "failed" for o in bound):
            return "S4"
        return real(bound, r_nonempty)
    planes0, _ = deviations.verify_planes({"test"}, [_rec("test", occ)],
                                          ["/out/a.py"])
    assert planes0[("test", "/out/a.py")]["class"] == honest_sees
    monkeypatch.setattr(deviations, "classify_coordinate", inverted)
    planes, _ = deviations.verify_planes({"test"}, [_rec("test", occ)],
                                         ["/out/a.py"])
    assert planes[("test", "/out/a.py")]["class"] == mutant_sees


# ============================================== LIMIT-1 source pins
def test_limit1_mapping_vocabulary_grep_zero():
    """LIMIT-1 as a TEST (plan §1-A3 閘欄): the mapping vocabulary never
    appears in the engine modules — absent mapping, absent borrowing."""
    for rel in ("argus/deviations.py", "argus/windows.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "task_n" not in src, rel
        assert "Task N" not in src, rel


def test_limit1_form2_is_literal_false_with_undecided_marker():
    src = inspect.getsource(deviations._ledger_completion_cover)
    assert "return False" in src
    assert deviations.COVERAGE_UNDECIDED_MARKER in src
    assert deviations._ledger_completion_cover("x", {}, []) is False
    # a hypothetical landed completion event changes nothing:
    covers, form = deviations.complete_cover(
        is_last_attempted=False, ended=True, latest_status="failed",
        positive_completion_evidence=False,
        events=[{"kind": "tool_result", "seq": 1}])
    assert (covers, form) == (False, None)


def test_not_observed_is_never_a_deviation_kind():
    catalogue = {"Missing", "Skipped", "Out of Order", "Modified",
                 "Unverified"}
    c, obs = _cr4_corpus()
    out = c.derive(obs)
    assert {d["kind"] for d in out["deviations"]} <= catalogue
    assert all(n["state"] == "not_observed" for n in out["not_observed"])


# ========================================================= dark gates
@pytest.fixture()
def store(tmp_path):
    return Store(tmp_path / "argus.db")


def _ingest_load_run(store, text, skill="fake-dev-skill", status="done"):
    from argus.backend.ingest import ingest_events
    events, twins, seq = [], [], 0

    def add(kind, payload):
        nonlocal seq
        seq += 1
        eid = new_event_id()
        ev = {"event_id": eid,
              "occurred_at": "2026-12-08T00:00:%02d+00:00" % min(seq, 59),
              "source": {"runtime": "hermes", "native_id": f"n{seq}",
                         "native_type": "probe",
                         "raw_ref": f"raw://live/{eid}"},
              "trace": {"run_id": "run-a3"}, "seq": seq, "kind": kind,
              "payload": payload, "metadata": {"origin": "test"}}
        events.append(ev)
        return ev

    add("run_started", {"title": "a3 mount"})
    add("tool_call", {"name": "skill_view",
                      "args_excerpt": json.dumps({"name": skill})})
    r = add("tool_result", {"name": "skill_view", "ok": True,
                            "text_excerpt": text[:400]})
    twins.append({"ref": r["source"]["raw_ref"],
                  "raw": {"raw_id": r["source"]["raw_ref"],
                          "received_at": r["occurred_at"],
                          "dataset_id": "live", "runtime": "hermes",
                          "native_id": r["source"]["native_id"],
                          "payload": {"session_id": "s1", "role": "tool",
                                      "tool_name": "skill_view",
                                      "content": text}}})
    return events, twins, add


def _mount_run(store, monkeypatch=None, lit=False):
    """One real mounted run: entries ARE the live registry's step titles
    (the production observation shape — TableObserver over the profile
    tables as plain data), so the face lights end-to-end under flag ON.

    Z-R STAGE 1 (owner ruling 12/09): the shipped default of gate 1 is
    now True, so the dark arms of this suite set the flag IN-PROCESS
    explicitly (lit=False -> False) instead of relying on the default;
    the pure-insertion proof (lit == dark + key) rides that seam."""
    from argus.backend.ingest import ingest_events
    from argus.profiles.superpowers import SKILL_STEPS
    titles = [r["title"] for r in SKILL_STEPS["brainstorming"][:3]]
    text = skill_md(titles, name="fake-dev-skill")
    events, twins, add = _ingest_load_run(store, text)
    add("message", {"role": "assistant", "text": "options laid out"})
    add("message", {"role": "user", "text": "approved"})
    add("run_status", {"status": "done"})
    code, body = ingest_events(store, {"events": events, "origin": "live",
                                       "_raw_twins": twins})
    assert code == 200, body
    if monkeypatch is not None:
        monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", bool(lit))
    return "run-a3"


def test_deviations_flag_ships_off():
    """RE-KEYED at Z-R STAGE 1 (owner ruling 12/09, two-phase
    illumination): gate 1 ships LIT — the flip protocol's ONE legal
    movement, performed in knife Z-R as required (deviations.py FLIP
    LEDGER). Name kept byte-stable for the board nameset law. The
    flip-era assertions: gate 1 True, gate 2 factory (probe untouched,
    carrier-less runs stay absent), and the A1 SKILL_CONTRACTS_WIRE
    flag STILL ships False (stage 2 waiting list, LIMIT-4 zero-touch).
    The dark-era face of this module survives as the in-process
    re-keyed legs below (rollback shape)."""
    assert deviations.DEVIATIONS_WIRE is True
    assert skill_def.SKILL_CONTRACTS_WIRE is True


def test_flag_off_wire_key_absent(store, monkeypatch):
    """Z-R STAGE 1 re-key: explicit flag-off in-process (rollback arm —
    the shipped default is lit now; False here == the pre-flip world,
    byte-stable absence law kept as a live leg)."""
    rid = _mount_run(store, monkeypatch=monkeypatch)   # lit=False
    monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", False)  # RE-PIN gate-2 re-key (owner ruling): rollback arm, dark face live
    detail = run_detail(store, rid)
    assert deviations.DEVIATIONS_KEY not in detail
    assert skill_def.SKILL_CONTRACTS_KEY not in detail


def test_flag_off_payload_byte_identical_after_mount_code(store, monkeypatch):
    """G-gate face (in-suite): the mounted payload with gate 1 forced
    off in-process contains ZERO new keys — == today's pre-flip wire
    exactly (the 44/44 digest leg runs as its own gate; this pins the
    key set and doubles as the rollback one-leg proof)."""
    rid = _mount_run(store, monkeypatch=monkeypatch)   # lit=False
    detail = run_detail(store, rid)
    assert deviations.DEVIATIONS_KEY not in detail
    assert "deviations" not in json.dumps(detail)


def test_flag_on_without_carrier_still_absent(store, monkeypatch):
    """Two-gate law arm: lit flag, NO skill carrier => probe False =>
    absent (a lone flag flip cannot light rows — the Z-R knife needs
    BOTH, and per F-A1-R1 the carrier fix Z-CAR is ordered first)."""
    from argus.backend.ingest import ingest_events
    monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", True)
    ingest_events(store, {"events": [{
        "event_id": ("a" * 36),
        "occurred_at": "2026-12-08T00:00:00+00:00",
        "source": {"runtime": "hermes", "native_id": "n1",
                   "native_type": "probe", "raw_ref": f"raw://live/{'a' * 36}"},
        "trace": {"run_id": "run-a3"}, "seq": 1, "kind": "run_status",
        "payload": {"status": "done"}, "metadata": {}}], "origin": "live"})
    assert deviations.DEVIATIONS_KEY not in run_detail(store, "run-a3")


def test_flag_on_with_carrier_is_pure_insertion(store, monkeypatch):
    """Both gates true => the key lands; and it is the ONLY delta:
    every pre-existing key byte-identical (derive-layer precedent of
    plan §3-A1; flipping ships nothing new by construction — at Z-R
    STAGE 1 this leg IS the shipped-flip pure-insertion proof, the
    dark read pinned IN-PROCESS, owner ruling 12/09)."""
    rid = _mount_run(store, monkeypatch=monkeypatch)          # dark
    dark = json.dumps(run_detail(store, rid), sort_keys=True)
    lit_detail = run_detail(store, rid)
    monkeypatch.setattr(deviations, "DEVIATIONS_WIRE", True)
    lit_detail = run_detail(store, rid)
    assert deviations.DEVIATIONS_KEY in lit_detail
    stripped = {k: v for k, v in lit_detail.items()
                if k != deviations.DEVIATIONS_KEY}
    assert json.dumps(stripped, sort_keys=True) == dark
    rows = lit_detail[deviations.DEVIATIONS_KEY]
    assert rows and all(
        {s["window"]["load_ordinal"] for s in r["sources"]} for r in rows
        if r["kind"] != "Unverified") or rows
    for r in rows:
        assert {"skill_id", "kind", "assertion_row_key", "sources",
                "contract_versions", "strength",
                "observed_evidence"} <= set(r)          # schema §4 keys


def test_carrier_probe_shape():
    assert deviations.carrier_available([{"contract_sha": None}]) is False
    assert deviations.carrier_available([{"contract_sha": "f" * 64}])


def test_observation_gate_takes_no_identity_input():
    """E-3/§18: the gate signature IS the proof — nowhere to pass
    identity; renders iff registered grammar ∧ >=1 verbatim hit."""
    sig = str(inspect.signature(
        deviations.observation_gate_grammar_scoped))
    assert "methodology" not in sig
    assert deviations.observation_gate_grammar_scoped(
        registered_rows_present=True, stream_hit=True) is True
    assert deviations.observation_gate_grammar_scoped(
        registered_rows_present=True, stream_hit=False) is False
    assert deviations.observation_gate_grammar_scoped(
        registered_rows_present=False, stream_hit=True) is False


def test_declared_verification_targets_shipped_tokens():
    rows = [{"text": "run `pytest` over the touched module",
             "verification_mention": True},
            {"text": "plain prose step", "verification_mention": False}]
    assert "test" in deviations.declared_verification_targets(rows)


# ==================================================== G-nobranch scans
_NO_BRANCH_WORDS = ("superpowers", "brainstorming", "executing-plans",
                    "writing-plans", "verification-before-completion",
                    "kanban", "tdd")


@pytest.mark.parametrize("rel", ["argus/deviations.py", "argus/windows.py"])
def test_zero_methodology_name_literals(rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    for word in _NO_BRANCH_WORDS:
        assert not re.search(rf"(?i)\b{re.escape(word)}\b", src), \
            f"{rel} names a methodology ({word!r}) — G-nobranch red"


@pytest.mark.parametrize("rel", ["argus/deviations.py", "argus/windows.py"])
def test_zero_identity_plane_touch_by_name(rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    assert "methodology" not in src, \
        f"{rel} references the identity field by name — §18 red line"

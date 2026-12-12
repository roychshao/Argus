"""v0.0.8.1 T1 — the SDD EVIDENCE GROUNDING blade: grammar table, query-time
derivation, RunDetail wire, contract §15.

THE LAW (design 2026-12-05-argus-v0081 §1, owner 12/05 canonical): what an
agent SAYS is not evidence; what a superpowers skill LANDS in a contract
file is. Three strengths — mechanical (registered script + green result
pairing, owner ruling 1A) > file-landed (write-tool channel + verbatim
append channel, controller ruling v0081-T1) > claim-only (prose alone —
self_reported, status not_observed, NEVER promoted, ADR-0002). Conflicts
render DUAL (ruling 4A). Attribution is PER RUN (ruling 2A).

MUTATION KNIVES this file must catch (design §5 T1: change ANY grammar
table row -> its pin goes RED):
  (a) widen the path grammar (e.g. drop `[^/]+` or add a catch-all) ->
      the off-contract counterexample tests RED;
  (b) loosen a ledger-line row (e.g. `complete` without the `\\b`/Task N
      anchor) -> that row's param-case RED (positive AND counterexample);
  (c) promote a claim (map claim-only -> file-landed anywhere) ->
      test_claim_never_promotes RED + the status matrix RED;
  (d) treat a red/unanswered script run as mechanical -> the green-
      pairing RED (owner 1A is a PAIRING law);
  (e) count another run's lines (cross-run attribution) -> impossible by
      construction: the derivation sees only the run's own stream (pinned
      by the input-surface test);
  (f) ship an empty sdd_evidence array / a null -> the absence-law wire
      tests RED (absent != empty array, iron law 2);
  (g) move vocabulary INTO the derivation (hardcode a script name or a
      `.superpowers` path in steps.py) -> the zero-vocabulary source-scan
      pin RED (R15 placement law, evidence-plane edition);
  (h) double-count a line observed on two channels -> the strongest-wins
      dedup test RED.
"""
import hashlib
import inspect
import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from argus import evidence_grammar as ev
from argus import steps
from argus.backend import ingest
from argus.backend.app import create_app
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())

TS = "2026-12-05T00:00:%02d+00:00"
LEDGER = ".superpowers/sdd/v0081/progress.md"


def validate(name, payload):
    import jsonschema
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


# ---------------------------------------------------- pure scene builder
# Same contract as derive_verifications' inputs (canonical events + the
# caller's ONE raw sweep + metadata) — the derivation must ride plain data.


def scene(run="r1"):
    return Scene(run)


class Scene:
    def __init__(self, run="r1"):
        self.run = run
        self.events = []
        self.raw = {}
        self.meta = {}

    def _add(self, seq, kind, payload, *, worker=None, ts=None, twin=None,
            metadata=None):
        eid = f"e{seq}"
        trace = {"run_id": self.run}
        if worker is not None:
            trace["worker_id"] = worker
        ev_ = {"event_id": eid, "occurred_at": ts or (TS % seq),
               "seq": seq, "kind": kind, "payload": payload, "trace": trace,
               "source": {"runtime": "hermes", "native_id": f"n{seq}",
                          "native_type": "message",
                          "raw_ref": f"raw://h/{eid}"}}
        self.raw[eid] = json.dumps(twin if twin is not None else ev_)
        if metadata is not None:
            self.meta[eid] = metadata
        self.events.append(ev_)
        return ev_

    def started(self, seq=0, title="sdd run"):
        return self._add(seq, "run_started", {"title": title})

    def ended(self, seq, status="done"):
        return self._add(seq, "run_status", {"status": status})

    def bash(self, seq, command, *, exit_code=0, result=True, name="terminal",
             metadata_status=None):
        """A command-bearing tool_call (+ its result, twin-carrier)."""
        self._add(seq, "tool_call",
                  {"name": name,
                   "args_excerpt": json.dumps({"command": command})})
        if result:
            twin = {"role": "tool", "content": json.dumps(
                {"output": "ok", "exit_code": exit_code, "error": None})}
            meta = ({"status": metadata_status}
                    if metadata_status else None)
            self._add(seq + 1, "tool_result",
                      {"name": name,
                       "ok": True if exit_code is None else bool(
                           exit_code == 0),
                       "text_excerpt": "ran"}, twin=twin, metadata=meta)
            return seq + 2
        return seq + 1

    def write(self, seq, tool, path, content):
        self._add(seq, "tool_call",
                  {"name": tool,
                   "args_excerpt": json.dumps({"path": path,
                                               "content": content})})
        self._add(seq + 1, "tool_result",
                  {"name": tool, "ok": True, "text_excerpt": "wrote"})
        return seq + 2

    def message(self, seq, text, role="assistant"):
        self._add(seq, "message", {"role": role, "text": text})
        return seq + 1

    def derive(self):
        return steps.derive_sdd_evidence(
            self.events, self.raw,
            {e["event_id"]: self.meta.get(e["event_id"], {})
             for e in self.events})


def task_records(recs):
    return {r["task_n"]: r for r in recs}


# ============================================================ the wire door
# Front-door discipline (test_v008_v1_duration pattern): the RunDetail wire
# tests seed SYNTHETIC EVENTS THROUGH /ingest — every derived instance
# must trace to its raw twin, no fixture shortcuts.


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def client(store):
    with TestClient(create_app(store, None)) as c:
        yield c


def _mk_event(run, seq, kind, payload, *, worker=None, ts=None):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {"event_id": eid,
            "occurred_at": ts or (TS % seq),
            "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                       "native_type": "message",
                       "raw_ref": f"raw://h/{eid}"},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def _twin(ref, payload):
    return {"ref": ref, "raw": {"raw_id": ref,
                                "received_at": TS % 0, "dataset_id": "h",
                                "runtime": "hermes",
                                "native_id": ref.rsplit("/", 1)[-1][:8],
                                "payload": payload}}


def seed(client, store, events, twin_overrides=None):
    twins = [_twin(e["source"]["raw_ref"], e) for e in events]
    if twin_overrides:                 # result rows: the historical arm's
        for t, e in zip(twins, events):   # structured exit_code carrier
            if e["event_id"] in twin_overrides:
                t["raw"]["payload"] = twin_overrides[e["event_id"]]
    status, body = ingest.ingest_events(
        store, {"events": events, "origin": "historical_import",
                "_raw_twins": twins})
    assert status == 200, body
    return twins


def result_twin(exit_code):
    return {"role": "tool", "content": json.dumps(
        {"output": "ran", "exit_code": exit_code, "error": None})}


def skill_marker(events_pool, run, seq):
    """A superpowers skill-load event -> the fingerprint channel resolves
    methodology == 'superpowers' at the R-J scan hook (the recognition
    the wire gate reads). No fixture shortcut: bytes go through the door."""
    events_pool.append(_mk_event(run, seq, "tool_call", {
        "name": "skill_view",
        "args_excerpt": '{"name": "superpowers:subagent-driven-development"}'}))
    return seq + 1


# ================================ 1. grammar TABLE pins (registry discipline)


def test_ledger_lines_table_shape():
    kinds = [row["kind"] for row in ev.LEDGER_LINES]
    assert kinds == ["task-complete", "fix-round", "ruling", "parked",
                     "final-review", "minor-deferred", "ledger-identity"]
    for row in ev.LEDGER_LINES:
        assert set(row) == {"kind", "pattern", "cite"}
        assert row["cite"], row["kind"]          # 逐條附出處 (design §2.1)


def test_script_registry_is_the_five_names():
    assert [row["name"] for row in ev.SDD_SCRIPTS] == [
        "task-done", "task-brief", "task-start", "review-package",
        "sdd-workspace"]


def test_contract_path_union_is_the_design_verbatim():
    """The union of SDD_CONTRACT_FILES rows must equal the design §2.1
    pattern string — mutation knife (a)/(b) anchor."""
    for row in ev.SDD_CONTRACT_FILES:
        assert row["cite"]
    assert ev.SDD_CONTRACT_PATH_RE.pattern.startswith(
        r"\.superpowers/sdd/[^/]+/(?:")


@pytest.mark.parametrize("line,kind", [
    ("Task 1: complete (commits b7760d1..050f0fd, review clean).",
     "task-complete"),
    ("Task 2: fix round 1/5 (1 addressed, 0 open).", "fix-round"),
    ("Ruling: code stands, report left as child's record.", "ruling"),
    ("Task 3: complete (review clean, 1 parked).", "parked"),
    ("Final review: self-review + dual-seat settlement.", "final-review"),
    ("Task 2: minor (deferred): jsonl parse failures silent.",
     "minor-deferred"),
    ("# SDD ledger — plan: docs/superpowers/plans/2026-11-30-argus-v001.md",
     "ledger-identity"),
])
def test_ledger_line_each_kind_positive(line, kind):
    hits = ev.matched_ledger_lines(line)
    assert kind in [h["kind"] for h in hits], hits
    # every hit carries the VERBATIM line (no excerpting anywhere)
    assert any(h["text"] == line for h in hits)


@pytest.mark.parametrize("line", [
    "Task 3 incomplete — needs a fix round.",       # no bare-complete hit
    "The task is complete.",                        # no Task N anchor
    "Task 12: completed work summarized.",          # 'completed' != law
    "I parked the car.",                            # prose word, no ledger
    "The ruling was clear.",                        # no colon form
    "# SDD ledger - plan: hyphen, not the em-dash",  # 逐字 law: 破折號
])
def test_ledger_line_counterexamples_declare_nothing(line):
    kinds = [h["kind"] for h in ev.matched_ledger_lines(line)]
    # 'completed'/'complete' without the Task N: anchor -> nothing;
    # 'parked'/'ruling' shape words outside their grammar -> nothing.
    assert kinds == [], (line, kinds)


def test_task_complete_row_matches_the_repo_own_ledger_line():
    """Ground truth: this repo's archived v0.0.1 ledger line hits the
    task-complete AND parked rows (orthogonal kinds — a line matching two
    kinds ships twice, design §2.1 逐字規則)."""
    line = ("- Task 3: complete (commits 3f10a39..76aa49e, review clean, "
            "1 parked).")
    kinds = [h["kind"] for h in ev.matched_ledger_lines(line)]
    assert "task-complete" in kinds and "parked" in kinds


@pytest.mark.parametrize("path,expected", [
    (".superpowers/sdd/v0081/progress.md", True),
    ("/repo/.superpowers/sdd/v0081/progress.md", True),
    (".superpowers/sdd/v0081/task-3-brief.md", True),
    (".superpowers/sdd/v0081/task-3-report.md", True),
    (".superpowers/sdd/v0081/t3-review.md", True),
    (".superpowers/sdd/v0081/review-package.md", True),
    (".superpowers/sdd/v0081/pkg-diff.md", True),
    (".superpowers/sdd/v0081/pytest.out", True),
    # 未列路徑＝不認 — an UNLISTED path under the same root declares nothing
    (".superpowers/sdd/v0081/notes.md", False),
    (".superpowers/sdd/progress.md", False),           # no plan segment
    ("docs/superpowers/plans/2026-12-04-ledger.md", False),
    ("README.md", False),
])
def test_contract_path_grammar(path, expected):
    assert bool(ev.SDD_CONTRACT_PATH_RE.search(path)) is expected


def test_contract_paths_returns_whole_matched_paths():
    """F-T1-R2 named pin: contract_paths() returns the WHOLE path
    occurrences in position order — the union's (brief|report) capture
    group once made findall leak fragments ([''] / ['brief']); T3
    fixtures will consume this face."""
    text = (f"cat {LEDGER} && sed -i x "
            ".superpowers/sdd/v0081/task-3-brief.md && echo .superpowers/sdd/v0081/notes.md")
    assert ev.contract_paths(text) == [
        LEDGER, ".superpowers/sdd/v0081/task-3-brief.md"]
    assert ev.contract_paths("nothing to see") == []
    assert ev.contract_paths(None) == []


@pytest.mark.parametrize("command,hit", [
    (f"cat >> {LEDGER} <<'EOF'\nTask 1: complete\nEOF", True),
    (f"printf '%s\\n' 'Task 1: complete' >> {LEDGER}", True),
    (f"echo done | tee -a {LEDGER}", True),
    (f"echo 'Task 1: complete' >> {LEDGER}", True),
    ("echo done >> notes/todo.md", False),      # NON-contract redirect
    ("cat .superpowers/sdd/v0081/progress.md", False),   # a READ, no append
    (f"sed -i 's/x/y/' {LEDGER}", False),       # not a registered verb
])
def test_append_channel_grammar(command, hit):
    got = ev.classify_append(command)
    assert (got is not None) is hit
    if hit:
        assert LEDGER in got["path"] or got["path"] in command


@pytest.mark.parametrize("command,name", [
    # ---- real INVOCATIONS (argv[0]-class position): positive pins keep
    # their verdict via the invocation grammar (F-T1-R1 fix round 1)
    ("bash /skills/superpowers/scripts/task-done 3", "task-done"),
    ("python3 scripts/task-brief --task 4 docs/plan.md", "task-brief"),
    ("scripts/task-start 4", "task-start"),
    ("review-package v0081 2", "review-package"),
    ("sdd-workspace v0081", "sdd-workspace"),
    ("./task-brief 2", "task-brief"),          # bare path lead, no interpreter
    ("pytest -q", None),                        # a normal test command
    # ---- F-T1-R1 COUNTEREXAMPLES: owner ruling 12/05 — commands
    # quoting a script name are agent words in costume, not invocations
    # (RENEWED pin: this asserted the substring-wins wrong behavior,
    # ("git commit -m 'task-done follow-up'", "task-done"); flipped per
    # the reviewer's required fix 2)
    ("git commit -m 'task-done follow-up'", None),   # name inside -m message
    ("grep -rn task-done .", None),                   # name is the SEARCH TARGET
    ("cat scripts/task-done.sh", None),               # name is the READ TARGET (cat is not an interpreter)
    ("git commit -m 'follow-up on task-done 2 leftovers'", None),  # + task_n leak via quoted message
    ("bash scripts/task-donework 1", None),           # lookalike: the trailing \b carries the boundary (K10-class)
])
def test_script_command_grammar(command, name):
    assert ev.script_of_command(command) == name


def test_script_task_attribution_grammar():
    assert ev.script_task_n("task-done 3", "task-done") == 3
    assert ev.script_task_n("task-done --task 4", "task-done") == 4
    assert ev.script_task_n("task-done", "task-done") is None   # never 0
    assert ev.script_task_n("sdd-workspace v0081", "sdd-workspace") is None


def test_command_costume_never_promotes_to_mechanical():
    """F-T1-R1 acceptance-law probe (無承載處必標, owner ruling 12/05):
    a GREEN `git commit -m 'follow-up on task-done 2 leftovers'` is the
    agent's own words wearing a command costume — no mechanical record,
    and the prose claim for Task 2 stays not_observed. Under the old
    substring grammar this shipped Task 2 status=mechanical with
    task_n=2 leaked out of the quoted message."""
    s = scene()
    s.started()
    nxt = s.bash(1, "git commit -m 'follow-up on task-done 2 leftovers'",
                 exit_code=0)
    nxt = s.message(nxt, "Task 2 complete, committed the leftovers.")
    s.ended(nxt)
    r = task_records(s.derive())[2]
    assert r["script_runs"] == []
    assert r["status"] == "not_observed"
    assert [l["strength"] for l in r["lines"]] == ["claim-only"]


@pytest.mark.parametrize("command", [
    "grep -rn task-done . | wc -l",     # the name is a search target (run-level under old grammar)
    "cat scripts/task-done.sh",         # the name is a read target
])
def test_search_and_read_commands_declare_nothing(command):
    """F-T1-R1 counterexample at the derivation face: a green result
    WITHOUT a script invocation carries no mechanical evidence — the
    whole run derives NOTHING (no ledger line anywhere)."""
    s = scene()
    s.started()
    nxt = s.bash(1, command, exit_code=0)
    s.ended(nxt)
    assert s.derive() == []


# ============================== 2. three-tier derivation matrix (pure face)


def test_mechanical_green_pairing_is_the_carrier():
    s = scene()
    s.started()
    s.bash(1, "bash scripts/task-done 1", exit_code=0)
    s.ended(4)
    recs = task_records(s.derive())
    assert recs[1]["status"] == "mechanical"
    run = recs[1]["script_runs"][0]
    assert run["script"] == "task-done" and run["green"] is True
    assert run["exit_code"] == 0 and run["event_id"] == "e1"
    assert run["result_event_id"] == "e2"       # the PAIRING, owner 1A


@pytest.mark.parametrize("kwargs", [
    {"exit_code": 1},           # answered NOT-green: single direction, R9
    {"result": False},          # unanswered call: absence, never a default
])
def test_mechanical_requires_green(kwargs):
    s = scene()
    s.started()
    nxt = s.bash(1, "bash scripts/task-done 1", **kwargs)
    s.ended(nxt)
    recs = task_records(s.derive())
    r = recs[1]
    assert r["status"] == "not_observed"
    assert r["script_runs"][0]["green"] is (
        False if "exit_code" in kwargs else None)


def test_mechanical_live_arm_status_ok_carrier():
    """No structured exit_code (pure live arm): the hook status "ok"
    answers — mirroring the R14' tier-2 vocabulary."""
    s = scene()
    s.started()
    s.bash(1, "scripts/task-start 2", exit_code=None, metadata_status="ok")
    s.ended(4)
    # exit_code=None twin: {"exit_code": null} -> probe sees NO code
    recs = task_records(s.derive())
    assert recs[2]["script_runs"][0]["green"] is True
    assert recs[2]["status"] == "mechanical"


def test_file_landed_channel1_write_tool_on_contract_path():
    s = scene()
    s.started()
    nxt = s.write(1, "write_file", ".superpowers/sdd/v0081/task-2-report.md",
                  "# Report\nTask 2: complete (commits a..b, review clean).\n")
    s.ended(nxt)
    r = task_records(s.derive())[2]
    assert r["status"] == "file-landed"
    line = r["lines"][0]
    assert line["kind"] == "task-complete" and line["strength"] == "file-landed"
    assert line["path"] == ".superpowers/sdd/v0081/task-2-report.md"
    assert line["event_id"] == "e1" and line["raw_ref"] == "raw://h/e1"
    assert line["text_digest"] == hashlib.sha256(
        line["text"].encode()).hexdigest()


def test_file_landed_channel2_verbatim_append_bytes():
    s = scene()
    s.started()
    nxt = s.bash(1, f"cat >> {LEDGER} <<'EOF'\n"
                    "Task 3: complete (commits 3f10a39..76aa49e, "
                    "review clean).\nEOF", exit_code=0)
    s.ended(nxt)
    r = task_records(s.derive())[3]
    # mechanical AND file-landed: task-done-style command here is NOT a
    # registered script (cat), so the carrier is the verbatim append
    assert r["status"] == "file-landed"
    assert r["lines"][0]["text"].startswith("Task 3: complete")
    assert r["lines"][0]["path"] == LEDGER


def test_off_contract_redirect_declares_nothing():
    """Pinned counterexample (controller ruling): echo ... >> notes.md
    with a ledger-shaped line in it declares NOTHING."""
    s = scene()
    s.started()
    nxt = s.bash(1, "echo 'Task 9: complete (x)' >> notes/todo.md")
    s.ended(nxt)
    assert s.derive() == []


def test_write_off_contract_path_declares_nothing():
    s = scene()
    s.started()
    nxt = s.write(1, "write_file", "docs/notes.md",
                  "Task 2: complete (not a carrier path)")
    s.ended(nxt)
    assert s.derive() == []


def test_execute_code_is_a_documented_negative():
    """v0.0.7 law rides: python bytes are not a write fact. A
    non-command-keyed call declares nothing through the write face."""
    s = scene()
    s.started()
    s._add(1, "tool_call", {"name": "execute_code",
                            "args_excerpt": json.dumps(
                                {"code": f"open('{LEDGER}','a').write("
                                        "'Task 1: complete (x)\\n')"})})
    s._add(2, "tool_result", {"name": "execute_code", "ok": True,
                              "text_excerpt": "done"})
    s.ended(3)
    assert s.derive() == []


def test_claim_only_prose_never_promotes():
    s = scene()
    s.started()
    s.message(1, "Task 3 done — moving on.")
    s.ended(2)
    recs = task_records(s.derive())
    r = recs[3]
    assert r["status"] == "not_observed"           # ADR-0002, 恆不升格
    assert r["lines"][0]["strength"] == "claim-only"
    assert r["lines"][0]["path"] is None


def test_claim_quoting_a_landed_line_is_not_file_landed():
    """Pinned counterexample (controller ruling): prose quoting a ledger
    line is claim-only; but the SAME bytes carried by a write event stay
    file-landed. Here only the quote exists -> nothing promotes."""
    s = scene()
    s.started()
    line = "Task 1: complete (commits a..b, review clean)."
    s.message(1, f"The ledger says:\n> {line}\nNice.")
    s.ended(2)
    r = task_records(s.derive())[1]
    assert r["status"] == "not_observed"
    assert r["lines"][0]["strength"] == "claim-only"


def test_conflict_renders_dual_ruling_4A():
    """prose claims Task 3 complete; the ledger (observed write) carries
    ONLY a fix-round row -> both ship, graded, no cause attribution; the
    task's status is the strongest CARRIER (file-landed), the claim is
    NOT silenced."""
    s = scene()
    s.started()
    nxt = s.message(1, "Task 3 is complete, moving to review.")
    nxt = s.write(nxt, "write_file", LEDGER,
                  "- Task 3: fix round 1/5 (1 addressed, 0 open).\n")
    s.ended(nxt)
    r = task_records(s.derive())[3]
    kinds = {(l["kind"], l["strength"]) for l in r["lines"]}
    assert ("task-complete", "claim-only") in kinds
    assert ("fix-round", "file-landed") in kinds
    assert r["status"] == "file-landed"


def test_same_line_two_channels_dedups_strongest_wins():
    """knife (h): the identical VERBATIM line as both a file carrier and a
    bare prose echo -> ONE entry, file-landed (digest identity). A prose
    line quoting the ledger INSIDE a sentence is NOT the same line text —
    it stays claim-only (see test_conflict_renders_dual_ruling_4A)."""
    s = scene()
    s.started()
    line = "- Task 5: complete (commits x..y, review clean)."
    nxt = s.write(1, "write_file", LEDGER, line + "\n")
    nxt = s.message(nxt, line)                    # exact same line text
    s.ended(nxt)
    r = task_records(s.derive())[5]
    tc = [l for l in r["lines"] if l["kind"] == "task-complete"]
    assert len(tc) == 1 and tc[0]["strength"] == "file-landed"


def test_run_level_record_carries_identity_and_rulings_none_first():
    s = scene()
    s.started()
    nxt = s.write(1, "write_file", LEDGER,
                  "# SDD ledger — plan: docs/superpowers/plans/v0081.md\n"
                  "Ruling: the append channel is real (controller 12/05).\n"
                  "- Task 1: complete (commits a..b, review clean).\n")
    s.ended(nxt)
    recs = s.derive()
    assert recs[0]["task_n"] is None                 # run-level FIRST
    assert {l["kind"] for l in recs[0]["lines"]} == {
        "ledger-identity", "ruling"}
    assert recs[0]["status"] == "file-landed"
    assert recs[1]["task_n"] == 1                    # then ascending


def test_attribution_per_run_ruling_2A():
    """Worker streams: a spawned child's write counts in ITS OWN stream's
    run (same run_id here — worker_id only segments pairing); a worker's
    command never leaks attribution onto the root's records."""
    s = scene()
    s.started()
    s._add(1, "tool_call", {"name": "terminal",
                            "args_excerpt": json.dumps(
                                {"command": f"cat >> {LEDGER} <<'EOF'\n"
                                           "Task 2: complete (child writes).\n"
                                           "EOF"})},
           worker="w1")
    s._add(2, "tool_result", {"name": "terminal", "ok": True,
                              "text_excerpt": "x"}, worker="w1")
    s.ended(3)
    recs = task_records(s.derive())
    assert recs[2]["lines"][0]["event_id"] == "e1"   # the write's OWN event


def test_derivation_sees_only_the_run_stream_input_surface():
    """knife (e) by construction: the function signature consumes plain
    data (events, raw sweep, metadata) — the stream handed in IS the run's.
    Empty events -> []."""
    assert steps.derive_sdd_evidence([], {}, {}) == []


# ==================================== 3. R15 placement law (evidence plane)


def test_derivation_code_carries_zero_methodology_vocabulary():
    """The R15 law, evidence edition: every tool/script/path word lives
    in evidence_grammar.py; the derivation source shows NONE."""
    src = "".join(inspect.getsource(f) for f in (
        steps.derive_sdd_evidence, steps._message_text, steps._call_args_full,
        steps._green_of, steps._task_of))
    for vocab in ("task-done", "task-brief", "task-start", "review-package",
                  "sdd-workspace", ".superpowers", "progress.md",
                  "write_file", "execute_code", "superpowers", "pytest"):
        assert vocab not in src, vocab


def test_grammar_module_is_pure_stdlib():
    src = (ROOT / "argus" / "evidence_grammar.py").read_text()
    import ast
    tree = ast.parse(src)
    imports = [n for n in ast.walk(tree)
               if isinstance(n, (ast.Import, ast.ImportFrom))]
    # v0.0.10 M7 (DEBT.md pool 1): ONE scoped exception — the DERIVED
    # compat face (module __getattr__ answering EVIDENCE_METHODOLOGIES
    # from the live profile table) carries exactly ONE deferred
    # in-package import of the PURE-LEAF package argus.profiles. The
    # §15 stdlib-only law HOLDS TRANSITIVELY and is proven right here:
    # the leaf package's own imports are scanned below and are stdlib-
    # only, zero I/O, zero relative edges (no cycle: the profile MODULE
    # imports this file, never the other way at module level).
    exceptions = [n for n in imports
                  if isinstance(n, ast.ImportFrom) and n.level == 1
                  and n.module is None
                  and [a.name for a in n.names] == ["profiles"]]
    assert len(exceptions) == 1, exceptions
    assert any(isinstance(n, ast.FunctionDef) and n.name == "__getattr__"
               for n in ast.walk(tree)), "derived face missing"
    for node in imports:
        if node in exceptions:
            continue
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module in ("hashlib", "re"), \
                node.module
        else:
            for alias in node.names:
                assert alias.name in ("hashlib", "re"), alias.name
    leaf = ast.parse((ROOT / "argus" / "profiles" / "__init__.py")
                     .read_text(encoding="utf-8"))
    # K2 (Profile-Spec §6.1 single-source law, recorded gap): the leaf's
    # validate() reads FIELD_DOMAINS from the sibling leaf domains.py — the
    # v0.0.8-era pin below predated domains.py and forbade the in-package
    # edge the spec's generation chain REQUIRES ("lint reads THIS table").
    # Resolution = the M7 scoped exception one screen up: exactly ONE
    # relative import of a stdlib-only target (domains.py imports nothing but
    # re/types/__future__), zero I/O, zero backend edge, no cycle (domains
    # imports nothing from the package). The stdlib-only law HOLDS
    # TRANSITIVELY — domains.py itself is scanned right below.
    domains_edges = 0
    for node in ast.walk(leaf):
        if isinstance(node, ast.ImportFrom):
            if node.level == 1 and node.module == "domains":
                domains_edges += 1
                continue
            assert node.level == 0 and node.module in ("dataclasses",
                                                       "types", "re"), \
                node.module
        elif isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name in ("re",), alias.name
    assert domains_edges == 1, (
        "the leaf must import the domains value-table exactly once "
        "(single-source law, Profile-Spec §6.1) — got "
        f"{domains_edges}")
    dom = ast.parse((ROOT / "argus" / "profiles" / "domains.py")
                    .read_text(encoding="utf-8"))
    for node in ast.walk(dom):
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module in ("__future__", "re",
                                                       "types"), \
                node.module
        elif isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name in ("re",), alias.name


# ==================================================== 4. the wire (front door)


def detail_of(client, run):
    res = client.get(f"/api/v1/runs/{run}")
    assert res.status_code == 200
    d = res.json()
    validate("RunDetail", d)
    return d


def test_run_detail_sdd_evidence_full_matrix(client, store):
    """ONE corpus, three tiers + the dual-render conflict, end to end:
    /ingest (raw twins included) -> R-J interpretation scan resolves
    methodology superpowers -> run_detail emits sdd_evidence."""
    run = "sdwire"
    evs = [_mk_event(run, 0, "run_started", {"title": "SDD wire run"})]
    seq = skill_marker(evs, run, 1)               # -> methodology resolves
    seq = _bash_door(evs, run, seq, "bash scripts/task-done 1", 0)
    result_id = evs[-1]["event_id"]               # the mechanical twin
    seq = _write_door(evs, run, seq, LEDGER,
                      "- Task 3: fix round 1/5 (0 addressed, 1 open).\n")
    evs.append(_mk_event(run, seq, "message",
                         {"role": "assistant",
                          "text": "Task 3 is complete — shipped."}))
    seq += 1
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs, twin_overrides={result_id: result_twin(0)})

    d = detail_of(client, run)
    assert d["methodology"] == "superpowers"
    recs = task_records(d["sdd_evidence"])
    assert recs[1]["status"] == "mechanical"
    assert recs[3]["status"] == "file-landed"
    kinds = {(l["kind"], l["strength"]) for l in recs[3]["lines"]}
    assert ("fix-round", "file-landed") in kinds         # carrier wins...
    assert ("task-complete", "claim-only") in kinds      # ...claim DUALs
    # every observation traces to an event of THIS run (jump anchor)
    ids = {e["event_id"] for e in evs}
    for r in d["sdd_evidence"]:
        for l in r["lines"]:
            assert l["event_id"] in ids
            assert l["raw_ref"].startswith("raw://")


def _bash_door(pool, run, seq, command, exit_code):
    pool.append(_mk_event(run, seq, "tool_call", {
        "name": "terminal",
        "args_excerpt": json.dumps({"command": command})}))
    pool.append(_mk_event(run, seq + 1, "tool_result", {
        "name": "terminal", "ok": True, "text_excerpt": "ran"}))
    return seq + 2


def _write_door(pool, run, seq, path, content):
    pool.append(_mk_event(run, seq, "tool_call", {
        "name": "write_file",
        "args_excerpt": json.dumps({"path": path, "content": content})}))
    pool.append(_mk_event(run, seq + 1, "tool_result", {
        "name": "write_file", "ok": True, "text_excerpt": "wrote"}))
    return seq + 2


def test_wire_absent_for_non_superpowers_run(client, store):
    """spec §2.3: the key appears ONLY for superpowers-recognized runs.
    An ordinary run — even one whose chat says 'Task 1 done' — carries
    NO sdd_evidence key at all (absent, not empty)."""
    run = "plain"
    evs = [_mk_event(run, 0, "run_started", {"title": "plain"}),
           _mk_event(run, 1, "message",
                     {"role": "assistant", "text": "Task 1 done."}),
           _mk_event(run, 2, "run_status", {"status": "done"})]
    seed(client, store, evs)
    d = detail_of(client, run)
    assert d["methodology"] == "unrecognized"
    sentinel = object()
    assert d.get("sdd_evidence", sentinel) is sentinel
    assert "sdd_evidence" not in json.dumps(d)     # never null, never []


def test_wire_absent_for_superpowers_run_without_carriers(client, store):
    """Recognized run, ZERO evidence observations -> key ABSENT
    (absent == 未觀察到方法論承載, never an empty array — iron law 2)."""
    run = "nocarrier"
    evs = [_mk_event(run, 0, "run_started", {"title": "rail only"})]
    seq = skill_marker(evs, run, 1)
    evs.append(_mk_event(run, seq, "message",
                         {"role": "user", "text": "hello"}))
    seq += 1
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs)
    d = detail_of(client, run)
    assert d["methodology"] == "superpowers"
    assert "sdd_evidence" not in d          # nothing observed: silence


def test_superpowers_run_prose_claim_only_still_ships(client, store):
    """Acceptance law 「無承載處必標 not_observed」: inside a RECOGNIZED
    run a completion claim with no carrier must be VISIBLE as
    claim-only/not_observed — silence would hide the divergence."""
    run = "claimrun"
    evs = [_mk_event(run, 0, "run_started", {"title": "claims"})]
    seq = skill_marker(evs, run, 1)
    evs.append(_mk_event(run, seq, "message",
                         {"role": "assistant",
                          "text": "Task 7 complete, review clean."}))
    seq += 1
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs)
    d = detail_of(client, run)
    r = task_records(d["sdd_evidence"])[7]
    assert r["status"] == "not_observed"
    assert r["lines"][0]["strength"] == "claim-only"


def test_wire_lines_trace_to_raw_twins(client, store):
    """E-gate discipline: every shipped line's event_id/raw_ref resolves
    to a RAW row the door actually stored — derivation instances are
    traceable twins, not fixture inventions."""
    run = "trace"
    evs = [_mk_event(run, 0, "run_started", {"title": "t"})]
    seq = skill_marker(evs, run, 1)
    seq = _write_door(evs, run, seq, LEDGER,
                      "- Task 1: complete (commits a..b, review clean).\n")
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs)
    d = detail_of(client, run)
    line = task_records(d["sdd_evidence"])[1]["lines"][0]
    raw = store.get_raw(line["event_id"])
    assert raw is not None
    assert line["text"] in json.dumps(raw["payload"])   # verbatim twin bytes


def test_replay_stability(client, store):
    """Pure derivation = deterministic replay: two identical doors
    ingests... re-running run_detail on the SAME store never drifts
    (no wall-clock, no store mutation — builder-check #6)."""
    run = "replay"
    evs = [_mk_event(run, 0, "run_started", {"title": "t"})]
    seq = skill_marker(evs, run, 1)
    seq = _bash_door(evs, run, seq, "bash scripts/task-done 1", 0)
    result_id = evs[-1]["event_id"]
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs, twin_overrides={result_id: result_twin(0)})
    first = json.dumps(detail_of(client, run)["sdd_evidence"], sort_keys=True)
    second = json.dumps(detail_of(client, run)["sdd_evidence"], sort_keys=True)
    assert first == second


def test_run_detail_zero_new_raw_reads_beyond_the_single_sweep(client, store,
                                                               monkeypatch):
    """C7 discipline rides the new face: get_raw fires EXACTLY once per
    event per RunDetail request — sdd_evidence must NOT add a sweep."""
    run = "sweep"
    evs = [_mk_event(run, 0, "run_started", {"title": "t"})]
    seq = skill_marker(evs, run, 1)
    seq = _write_door(evs, run, seq, LEDGER, "- Task 1: complete (x).\n")
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs)
    seen = []
    real = store.get_raw

    def spy(eid):
        seen.append(eid)
        return real(eid)

    monkeypatch.setattr(store, "get_raw", spy)
    client.get(f"/api/v1/runs/{run}")
    n = len(store.canonical_by_run(run, limit=10_000))
    assert len(seen) == n, f"raw swept {len(seen)} != {n} events"


# ============================================ 5. contract-side pins (§15)


def test_openapi_sdd_components_shape():
    schemas = DOC["components"]["schemas"]
    for name in ("SddTaskEvidence", "SddEvidenceLine", "SddScriptRun"):
        assert schemas[name]["additionalProperties"] is False
    assert schemas["SddTaskEvidence"]["required"] == \
        ["task_n", "status", "lines", "script_runs"]
    assert schemas["SddTaskEvidence"]["properties"]["status"]["enum"] == \
        ["mechanical", "file-landed", "not_observed"]
    assert set(schemas["SddEvidenceLine"]["properties"]["kind"]["enum"]) == \
        {row["kind"] for row in ev.LEDGER_LINES}
    assert set(schemas["SddScriptRun"]["properties"]["script"]["enum"]) == \
        {row["name"] for row in ev.SDD_SCRIPTS}
    rd = schemas["RunDetail"]
    assert "sdd_evidence" not in rd["required"]          # additive (R7)
    assert rd["properties"]["sdd_evidence"]["items"][
        "$ref"] == "#/components/schemas/SddTaskEvidence"


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2: git-history sentinel needs a .git "
                    "checkout; in git-less copies (sdist/tarball) SKIP "
                    "cleanly — the law stays ENFORCED wherever git exists")
def test_semantic_pipeline_15_is_additive_only():
    """§1–§14 verbatim vs BASE + §15 exists with its law words — the
    addition convention (contract §14's own discipline restated)."""
    text = (ROOT / "contracts" / "semantic-pipeline.md").read_text()
    assert "## 15. §Evidence-Grounding" in text
    for word in ("mechanical", "file-landed", "claim-only", "not_observed",
                 "DUAL", "EVIDENCE_METHODOLOGIES"):
        assert word in text
    head = text.split("## 10.")[0]
    base = _git_show(BASE_REF, "contracts/semantic-pipeline.md")
    assert head in base            # §1–§9 byte-verbatim anchor


BASE_REF = "ea8ec66"


def _git_show(ref, rel):
    import subprocess
    return subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{rel}"],
                          capture_output=True, text=True,
                          check=True).stdout


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2: git-history sentinel needs a .git "
                    "checkout; in git-less copies (sdist/tarball) SKIP "
                    "cleanly — the law stays ENFORCED wherever git exists")
def test_redline_files_zero_diff_vs_base():
    """spec §2.6: events / collector / storage / ingest / normalizer are
    byte-zero against the blade BASE — the pure-read-plane selling point.

    v0.0.11 K1 scope note (design §2.2-O3, owner Q1 ruling 12/07): the
    byte-zero law governs the pure-read-plane CODE. ``normalizers/maps/``
    is runtime DICTIONARY DATA ("data file, not code" — hermes.toml
    header; activity-taxonomy §Version REQUIRES mapping_version to bump
    when rows change, so a map that could never change could never add
    a tool). The C8 kanban_* activity rows + hermes-v2 stamp are exactly
    the owner-ratified runtime-plane addition; every .py under
    normalizers/ (and events/collector/storage/ingest) stays byte-zero
    here, unchanged law, unchanged sweep."""
    import subprocess
    changed = subprocess.run(
        ["git", "-C", str(ROOT), "diff", "--name-only", BASE_REF, "HEAD", "--",
         "argus/events.py", "collector/", "argus/backend/storage.py",
         # DECLARED AMENDMENT v0.0.10.2 Knife-2 (owner「a」12/10, plan
         # 2026-12-10-v00102-honesty.md): collector/skeleton.py loud
         # fail-open (H3), wire-zero — keeper legs in
         # tests/test_v0102_honesty.py; everything else stays ZERO diff.
         ":(" + "exclude" + ")collector/skeleton.py",
        # DECLARED AMENDMENT v0.0.10.2 Knife-3 (owner「H4做」12/10, plan
        # 2026-12-10-v00102-h4-tristate.md): ok TRI-STATE write faces in
        # collector/mapper.py + normalizers/hermes.py — readable rows byte-
        # identical (keeper legs tests/test_v0102_h4_tristate.py).
        ":(" + "exclude)collector/mapper.py",
        # DECLARED AMENDMENT v0.0.10.3 knife-2 (owner「先進倉好了」12/11,
        # plan 2026-12-11-v00103-progress.md): collector/ gains plugin.yaml
        # (native manifest) + __init__ register re-export (U0 seam fix) —
        # zero RUNTIME behaviour change: mapper/spool/config untouched, the
        # re-export imports the same object. Keeper legs in
        # tests/test_v0103_collector_manifest.py (byte-pins both files).
        ":(" + "exclude" + ")collector/plugin.yaml",
        ":(" + "exclude" + ")collector/__init__.py",
        ":(" + "exclude)argus/backend/normalizers/hermes.py",
         "argus/backend/ingest.py", "argus/backend/normalizers/",
         ":(exclude)argus/backend/normalizers/maps/"],
        capture_output=True, text=True).stdout.split()
    assert changed == [], f"red-line drift: {changed}"

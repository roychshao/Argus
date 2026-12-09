#!/usr/bin/env python3
"""A4f BEFORE/AFTER tdd-wire-face probe (read-only evidence).

Dumps the exact wire JSON of the legacy tdd field (and full verification
records) over: (a) the shipped D1 flaky counterexample corpus, (b) the
synthetic multi-green leg from tests/test_v011_e1_sequences.py, (c) the
four v0071 chain table shapes. Byte-comparing this file's output on the
pre-A4f tip vs the post-A4f tree proves the projection face moved zero
bytes (X7-A acceptance criterion).
"""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from argus import steps  # noqa: E402


def ev(seq, kind, payload, *, worker=None, run="r1", eid=None):
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {"event_id": eid or f"e{seq}",
            "occurred_at": f"2026-12-08T00:00:{seq % 60:02d}+00:00",
            "source": {"runtime": "hermes", "native_id": f"n{seq}",
                       "native_type": "message",
                       "raw_ref": f"raw://h/{eid or f'e{seq}'}"},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def call(seq, command, **kw):
    return ev(seq, "tool_call",
              {"name": "terminal",
               "args_excerpt": json.dumps({"command": command})}, **kw)


def res(seq, *, ok=True, ec=0, out="", **kw):
    return ev(seq, "tool_result", {"name": "terminal", "ok": bool(ok),
                                   "exit_code": ec, "text_excerpt": out},
              **kw)


def art(seq, path, **kw):
    return ev(seq, "artifact", {"path": path, "artifact_kind": "file"}, **kw)


def dump(events, tag):
    raw = {e["event_id"]: json.dumps(e) for e in events}
    meta = {e["event_id"]: e.get("metadata") or {} for e in events}
    sink = {}
    recs = steps.derive_verifications(events, raw, meta, sequence_sink=sink)
    print(f"## {tag}")
    print(json.dumps({"records": recs, "observations": sink.get(
        "observations", [])}, sort_keys=True, ensure_ascii=False))


# (a) shipped D1 flaky corpus (events f<seq>, same construction as the
# pytest leg test_flaky_counterexample_corpus_is_outside_the_decision_path)
corpus = json.loads((ROOT / "tests" / "fixtures" / "sequences" /
                     "a4_flaky_corpus.json").read_text())
events = []
for e in corpus["events"]:
    eid = f"f{e['seq']}"
    events.append(dict(e, event_id=eid, trace={"run_id": "a4-flaky"},
                       source={"runtime": "hermes", "native_id": eid,
                               "native_type": "message",
                               "raw_ref": f"raw://h/{eid}"},
                       occurred_at="2026-12-08T00:00:00+00:00"))
dump(events, "d1-flaky-corpus")

# (b) synthetic multi-green leg (the pin's corpus)
events = [ev(0, "run_started", {}),
          call(1, "pytest t/x.py", worker="w"),
          res(2, ok=False, ec=1, out="1 failed", worker="w"),
          art(3, "src/x.py", worker="w"),
          call(4, "pytest t/x.py", worker="w"),
          res(5, ok=True, ec=0, out="1 passed", worker="w"),
          call(6, "pytest t/x.py", worker="w"),
          res(7, ok=False, ec=1, out="1 failed", worker="w"),
          art(8, "src/x.py", worker="w"),
          call(9, "pytest t/x.py", worker="w"),
          res(10, ok=True, ec=0, out="1 passed", worker="w"),
          ev(11, "run_status", {"status": "done"})]
dump(events, "synthetic-multigreen")

# (c) the four v0071 table shapes
dump([ev(0, "run_started", {"title": "t"}), call(1, "pytest t/a.py", worker="w"),
      res(2, ok=True, ec=0, out="1 passed", worker="w")], "shape-green-only")
dump([ev(0, "run_started", {"title": "t"}), call(1, "pytest t/a.py", worker="w"),
      res(2, ok=False, ec=1, out="1 failed", worker="w"),
      art(3, "src/a.py", worker="w"),
      call(4, "pytest t/a.py", worker="w"),
      res(5, ok=True, ec=0, out="1 passed", worker="w")], "shape-red-green")
dump([ev(0, "run_started", {"title": "t"}), call(1, "pytest t/a.py", worker="w"),
      res(2, ok=False, ec=1, out="1 failed", worker="w"),
      call(3, "pytest t/a.py", worker="w2"),
      res(4, ok=True, ec=0, out="1 passed", worker="w2")], "shape-cross-incomplete")
dump([ev(0, "run_started", {"title": "t"}), call(1, "pytest tests/a.py", worker="w"),
      res(2, ok=False, ec=1, out="1 failed", worker="w"),
      call(3, "pytest t/b_test.py", worker="w"),
      res(4, ok=True, ec=0, out="1 passed", worker="w")], "shape-similar")

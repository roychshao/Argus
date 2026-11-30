#!/usr/bin/env python3
"""Materialize the canonical synthetic superpowers session as a REAL-FORMAT home.

Single source of truth is sessions.json in this directory, written in the
VERIFIED real persistence format (state.db `sessions` + `messages` tables —
hermes main @ git.14c58b5 probe, v0.0.1.1).  There are no per-session jsonl
transcripts anymore (real homes keep only the gateway routing mirror and
request dumps under sessions/, and sources reads neither).

Usage:
  python3 fixtures/synthetic/superpowers_run/build.py [dest_home]

With dest_home: build a browsable home there.  Without: rebuild nothing,
just smoke-test that the same data builds a readable home.  Tests do NOT use
this script: they call tests/conftest.make_real_format_home(sessions=json.load(sessions.json))
so the fixture home is always built through the shared, regression-tested
builder.
"""

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_ROOT = HERE.parents[2]
sys.path.insert(0, str(_ROOT / "tests"))
sys.path.insert(0, str(_ROOT))  # so `import argus` works from any cwd

import conftest  # noqa: E402  (make_real_format_home)


def main(argv):
    sessions = json.loads((HERE / "sessions.json").read_text(encoding="utf-8"))
    if len(argv) > 1:
        home = conftest.make_real_format_home(Path(argv[1]), sessions=sessions)
        print(f"built home: {home}")
        return 0
    # prove the same data builds a readable home
    with tempfile.TemporaryDirectory() as td:
        home = conftest.make_real_format_home(Path(td) / "h", sessions=sessions)
        from argus import sources

        runs = sources.list_runs(home)
        assert len(runs) == 1 and runs[0].session_id == "sp-parent", runs
        detail = sources.get_run_detail(home, "sp-parent")
        assert len(detail.stages) == 4, detail.stages
    print(f"smoke-tested {len(sessions)} sessions (real format) OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

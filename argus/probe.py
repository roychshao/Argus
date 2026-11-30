"""Argus home probe: read-only survey of a Hermes home.

Usage: python3 -m argus.probe <hermes_home> [--json]

Hard rules (plan constraints):
- The state.db file itself is never written: sqlite is opened with a mode=ro URI,
  and a state.db that does not exist is reported as absent -- never created.
  Known side effect: reading a WAL-mode state.db whose -wal/-shm sidecars are
  absent can make sqlite create those sidecar files next to the db (the db bytes
  are untouched). Mitigation: copy fixtures as `state.db*` (sidecars included)
  -- see fixtures/README.md, real-data acquisition.
- Stdlib only.
- Session jsonl files are streamed line-by-line and capped at MAX_LINES per file.
"""

import argparse
import json
import os
import sqlite3
from pathlib import Path

MAX_LINES = 200_000  # per-file streaming cap (plan constraint)
_DELEGATE_MARKER = "delegate_task"


def default_home() -> Path:
    """HERMES_HOME env var, else ~/.hermes."""
    return Path(os.environ.get("HERMES_HOME") or "~/.hermes").expanduser()


def probe_home(path) -> dict:
    """Survey a Hermes home; returns a plain dict, prints nothing, raises nothing.

    Payload shape:
    {
      state_db: {exists, tables, sessions_columns},
      session_files: [{name, lines, delegate_markers, sample_gpt_turn_keys}],
      errors: [...],
    }
    """
    home = Path(path).expanduser()
    errors: list[str] = []

    if not home.is_dir():
        errors.append(f"home not found: {home}")
        return {
            "state_db": {"exists": False, "tables": [], "sessions_columns": []},
            "session_files": [],
            "errors": errors,
        }

    return {
        "state_db": _probe_state_db(home / "state.db", errors),
        "session_files": _probe_session_files(home / "sessions", errors),
        "errors": errors,
    }


def _probe_state_db(db_path: Path, errors: list[str]) -> dict:
    out = {"exists": False, "tables": [], "sessions_columns": []}
    if not db_path.is_file():
        return out  # absent is normal, not an error
    out["exists"] = True
    try:
        # as_uri() percent-encodes; plain f-string breaks on spaces/special chars.
        con = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
    except sqlite3.Error as exc:
        errors.append(f"state.db: cannot open read-only: {exc}")
        return out
    try:
        try:
            rows = con.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name"
            ).fetchall()
            out["tables"] = [r[0] for r in rows]
        except sqlite3.Error as exc:
            errors.append(f"state.db: cannot list tables: {exc}")
            return out
        if "sessions" in out["tables"]:
            try:
                cols = con.execute("PRAGMA table_info(sessions)").fetchall()
                out["sessions_columns"] = [c[1] for c in cols]
            except sqlite3.Error as exc:
                errors.append(f"state.db: cannot read sessions columns: {exc}")
    finally:
        con.close()
    return out


def _probe_session_files(sessions_dir: Path, errors: list[str]) -> list[dict]:
    files: list[dict] = []
    if not sessions_dir.is_dir():
        return files
    for f in sorted(sessions_dir.glob("*.jsonl")):
        entry = {
            "name": f.name,
            "lines": 0,
            "delegate_markers": 0,
            "sample_gpt_turn_keys": [],
        }
        try:
            _scan_jsonl(f, entry, errors)
        except OSError as exc:
            errors.append(f"{f.name}: unreadable: {exc}")
        files.append(entry)
    return files


def _scan_jsonl(path: Path, entry: dict, errors: list[str]) -> None:
    """Stream one jsonl file; never load it whole. Keys sampled from the first gpt turn."""
    seen_keys: list[str] = []
    truncated = False
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for i, line in enumerate(fh):
            if i >= MAX_LINES:
                truncated = True
                break
            entry["lines"] = i + 1
            if _DELEGATE_MARKER in line:
                entry["delegate_markers"] += 1
            try:
                obj = json.loads(line)
            except (json.JSONDecodeError, ValueError):
                continue
            if not isinstance(obj, dict):
                continue
            if obj.get("role") in ("gpt", "assistant") and not entry["sample_gpt_turn_keys"]:
                for k in obj.keys():
                    if k not in seen_keys:
                        seen_keys.append(k)
                entry["sample_gpt_turn_keys"] = seen_keys
    if truncated:
        errors.append(f"{path.name}: truncated at {MAX_LINES} lines")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="argus.probe", description="Survey a Hermes home (read-only).")
    parser.add_argument("hermes_home", nargs="?", default=None, help="path to HERMES_HOME (default: env or ~/.hermes)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args(argv)

    home = Path(args.hermes_home).expanduser() if args.hermes_home else default_home()
    report = probe_home(home)

    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        sd = report["state_db"]
        print(f"home: {home}")
        print(f"state.db: exists={sd['exists']} tables={sd['tables']} sessions_columns={sd['sessions_columns']}")
        for sf in report["session_files"]:
            print(f"session: {sf['name']} lines={sf['lines']} delegate_markers={sf['delegate_markers']} gpt_turn_keys={sf['sample_gpt_turn_keys']}")
        print(f"session_files: {len(report['session_files'])} total")
        for e in report["errors"]:
            print(f"error: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

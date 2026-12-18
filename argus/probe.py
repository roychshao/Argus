"""Argus home probe: read-only survey of a Hermes home.

Usage: python3 -m argus.probe <hermes_home> [--json]

Hard rules (plan constraints):
- The state.db file itself is never written, and NEITHER is the Argus store
  (argus.db): both are opened with a mode=ro URI, and a file that does not
  exist is reported as absent -- never created.
  Known side effect: reading a WAL-mode state.db whose -wal/-shm sidecars are
  absent can make sqlite create those sidecar files next to the db (the db
  bytes are untouched). Mitigation: copy fixtures as `state.db*` (sidecars
  included) -- see fixtures/README.md, real-data acquisition.
- Stdlib only.
- Session jsonl files are streamed line-by-line and capped at MAX_LINES per file.
"""

import argparse
import json
import os
import re
import sqlite3
from pathlib import Path

MAX_LINES = 200_000  # per-file streaming cap (plan constraint)
_DELEGATE_MARKER = "delegate_task"

# ---- F6: deferred-bind path extraction --------------------------------------
# The collector's deferred-bind state (_pending_bind) is IN-MEMORY; the only
# on-disk trace of a deferred import is the minting tool_call's args_excerpt
# in the store. These patterns mirror the collector's F3 capture forms
# (double-quoted / single-quoted / bare .toml). HEURISTIC by design: probe is
# a survey tool — the collector's _IMPORT_PROFILE_RE stays the enforcement
# door; a wrong extraction here mislabels a diagnostic line, never a run.
_DEFERRED_IMPORT_RE = re.compile(
    r"import-profile\s+(?:\"([^\"]+?\.toml)\"|'([^']+?\.toml)'|([^\s\"']+\.toml))")
# Fallback for the `python -m argus.backend.profile_files <f>` head (no
# `import-profile` token): the first .toml token of the excerpt.
_TOML_TOKEN_RE = re.compile(
    r"\"([^\"]+?\.toml)\"|'([^']+?\.toml)'|([^\s\"']+\.toml)")


def default_home() -> Path:
    """HERMES_HOME env var, else ~/.hermes."""
    return Path(os.environ.get("HERMES_HOME") or "~/.hermes").expanduser()


def probe_home(path) -> dict:
    """Survey a Hermes home; returns a plain dict, prints nothing, raises nothing.

    Payload shape:
    {
      state_db: {exists, tables, sessions_columns},
      session_files: [{name, lines, delegate_markers, sample_gpt_turn_keys}],
      declaration_health: {store_path, store_exists, minted_unbound_runs,
                           unbound_run_ids, profiles_dir, profiles_dir_exists,
                           profile_files, last_deferred_bind_path},
      errors: [...],
    }
    """
    home = Path(path).expanduser()
    errors: list[str] = []
    # F6: declaration health is env-resolved (ARGUS_DB/ARGUS_DATA, else
    # ~/.argus) and independent of the hermes home -- it rides EVERY path.
    health = _probe_declaration_health(errors)

    if not home.is_dir():
        errors.append(f"home not found: {home}")
        return {
            "state_db": {"exists": False, "tables": [], "sessions_columns": []},
            "session_files": [],
            "declaration_health": health,
            "errors": errors,
        }

    return {
        "state_db": _probe_state_db(home / "state.db", errors),
        "session_files": _probe_session_files(home / "sessions", errors),
        "declaration_health": health,
        "errors": errors,
    }


def _declaration_paths() -> tuple[Path, Path]:
    """Resolve the Argus store + profiles dir EXACTLY like the backend:
    ARGUS_DB / ARGUS_DATA env, else ~/.argus (the F5/RC5 defaults). A probe
    that resolved differently would survey a different home than the one the
    backend serves -- the split-store trap."""
    store = Path(os.environ.get("ARGUS_DB")
                 or str(Path.home() / ".argus" / "argus.db")).expanduser()
    data = Path(os.environ.get("ARGUS_DATA")
                or str(Path.home() / ".argus")).expanduser()
    return store, data / "profiles"


def _probe_declaration_health(errors: list[str]) -> dict:
    """F6: Argus declaration health, derived read-only from the on-disk store.

    The collector's deferred-bind state is in-memory, so the same facts are
    DERIVED here: a run that minted (canonical events exist) but never bound
    (no run_profile_bind row) IS the F1 deferred state -- the run's events
    flow, the dashboard cannot show it. The minting tool_call's args_excerpt
    is the only on-disk trace of the deferred import path (F4's signal).
    Hard rules inherited: mode=ro open; an absent store is reported as
    absent, never created.
    """
    store_path, profiles_dir = _declaration_paths()
    out = {
        "store_path": str(store_path),
        "store_exists": False,
        "minted_unbound_runs": 0,
        "unbound_run_ids": [],
        "profiles_dir": str(profiles_dir),
        "profiles_dir_exists": profiles_dir.is_dir(),
        "profile_files": 0,
        "last_deferred_bind_path": None,
    }
    if out["profiles_dir_exists"]:
        out["profile_files"] = sum(1 for _ in profiles_dir.glob("*.toml"))
    if not store_path.is_file():
        return out  # absent store = nothing declared yet; not an error
    out["store_exists"] = True
    try:
        # as_uri() percent-encodes; plain f-string breaks on spaces/special chars.
        con = sqlite3.connect(store_path.resolve().as_uri() + "?mode=ro", uri=True)
    except sqlite3.Error as exc:
        errors.append(f"argus store: cannot open read-only: {exc}")
        return out
    try:
        try:
            # Minted-but-unbound = run_ids with canonical events and no bind
            # row; newest first (the LAST deferred bind is the one to report).
            rows = con.execute(
                "SELECT run_id FROM canonical "
                "WHERE run_id NOT IN (SELECT run_id FROM run_profile_bind) "
                "GROUP BY run_id ORDER BY MAX(occurred_at) DESC"
            ).fetchall()
        except sqlite3.Error as exc:
            errors.append(f"argus store: cannot query unbound runs: {exc}")
            return out
        out["unbound_run_ids"] = [r[0] for r in rows]
        out["minted_unbound_runs"] = len(rows)
        if rows:
            out["last_deferred_bind_path"] = _deferred_bind_path(
                con, rows[0][0], errors)
    finally:
        con.close()
    return out


def _deferred_bind_path(con, run_id: str, errors: list[str]):
    """The deferred import path of ONE unbound run, derived from its minting
    tool_call's args_excerpt (the collector stores the parsed args' string
    form there). None when no excerpt / no .toml path is stored -- never
    fabricated (the iron law's survey-side mirror)."""
    try:
        row = con.execute(
            "SELECT event FROM canonical WHERE run_id = ? "
            "AND kind = 'tool_call' ORDER BY seq ASC LIMIT 1",
            (run_id,)).fetchone()
    except sqlite3.Error as exc:
        errors.append(f"argus store: cannot read mint tool_call: {exc}")
        return None
    if row is None:
        return None
    try:
        ev = json.loads(row[0])
    except (json.JSONDecodeError, ValueError):
        return None
    excerpt = (ev.get("payload") or {}).get("args_excerpt")
    if not isinstance(excerpt, str) or not excerpt:
        return None
    m = _DEFERRED_IMPORT_RE.search(excerpt) or _TOML_TOKEN_RE.search(excerpt)
    if m is None:
        return None
    return next(g for g in m.groups() if g is not None)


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
        dh = report["declaration_health"]
        print(f"home: {home}")
        print(f"state.db: exists={sd['exists']} tables={sd['tables']} sessions_columns={sd['sessions_columns']}")
        for sf in report["session_files"]:
            print(f"session: {sf['name']} lines={sf['lines']} delegate_markers={sf['delegate_markers']} gpt_turn_keys={sf['sample_gpt_turn_keys']}")
        print(f"session_files: {len(report['session_files'])} total")
        print(f"declaration: store={dh['store_path']} exists={dh['store_exists']} "
              f"minted_unbound={dh['minted_unbound_runs']} unbound_ids={dh['unbound_run_ids']}")
        print(f"declaration: profiles_dir={dh['profiles_dir']} files={dh['profile_files']} "
              f"last_deferred_bind={dh['last_deferred_bind_path'] or '(none)'}")
        for e in report["errors"]:
            print(f"error: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

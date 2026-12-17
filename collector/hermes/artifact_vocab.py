"""Vendored artifact-declaration vocabulary — stdlib-only, host-standalone.

VENDORED from argus/artifacts_grammar.py — keep in sync (pinned): the
SYNC pin in tests/test_collector_rebuild.py
(ARTIFACT_TOOLS == argus.artifacts_grammar.ARTIFACT_TOOLS) is the drift
guard. The collector installs into ``~/.hermes/plugins/`` where the
``argus`` package is NOT importable, so the vocabulary table + extractor
are vendored here — same convention as u7.py (the event-id minter).

The laws live in the SOURCE module's docstring (pure stdlib, never extract, never guess —
read-class/terminal/execute_code declare NOTHING, verbatim paths, a
candidate is the source's CLAIM never a success verdict); the code below
is a verbatim copy.
"""
import json

__all__ = ["ARTIFACT_TOOLS", "ARTIFACT_KIND_FILE", "artifact_candidates"]

#: the one generic kind (ADR-0001: event fields carry zero methodology words)
ARTIFACT_KIND_FILE = "file"

#: tool -> argument keys scanned for path declarations, in table order.
#: Keys are exact source tool names (no name-similarity guessing — the
#: activity-taxonomy UNKNOWN iron rule applies to the grammar too: tools
#: outside this table declare nothing). A tool WITH an empty key tuple is
#: a documented negative (write-adjacent but fileless), see docstring.
ARTIFACT_TOOLS: dict[str, tuple[str, ...]] = {
    "write_file": ("path",),
    "patch": ("path",),
    "write": ("path", "file_path"),
    "edit": ("path", "file_path"),
    "execute_code": (),
    "terminal": (),
}


def _parse_args(args):
    """Lenient JSON -> dict | None. dict passes through; str / bytes get
    json.loads, guarded (ValueError/TypeError/RecursionError -> None).
    Amendment (observation-face REV2): the old ``__bytes_b64__`` envelope
    branch is DROPPED — hook args never carry a storage envelope (recorded,
    not guessed); one parse, never a nesting guess."""
    if isinstance(args, dict):
        return args
    if isinstance(args, (bytes, bytearray, memoryview)):
        try:
            args = bytes(args).decode("utf-8")
        except UnicodeDecodeError:
            return None
    if not isinstance(args, str) or not args:
        return None
    try:
        obj = json.loads(args)
    except (ValueError, TypeError, RecursionError):
        return None
    return obj if isinstance(obj, dict) else None


def artifact_candidates(tool_name, args) -> list[dict]:
    """One tool call -> the file artifacts its FULL args declare.

    ``tool_name``: exact source tool name (any type — non-strings miss).
    ``args``: the COMPLETE arguments object — dict, JSON string, or bytes
    (the caller hands it BEFORE any 200-char excerpting, Review Focus 2).
    Returns 0..n dicts ``{"path": str, "artifact_kind": "file"}``; a path
    is collected only when it is a non-empty string (iron law 2: nothing
    is defaulted or coerced), verbatim, deduped within the call in table
    order (the same path under two keys is one declared artifact).
    """
    keys = ARTIFACT_TOOLS.get(tool_name) if isinstance(tool_name, str) else None
    if not keys:
        return []
    parsed = _parse_args(args)
    if parsed is None:
        return []
    out: list[dict] = []
    seen: set[str] = set()
    for key in keys:
        value = parsed.get(key)
        if isinstance(value, str) and value and value not in seen:
            seen.add(value)
            out.append({"path": value, "artifact_kind": ARTIFACT_KIND_FILE})
    return out

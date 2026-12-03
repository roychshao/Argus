"""argus/artifacts_grammar.py — pure artifact-declaration grammar (v0.0.7 T1).

Mirrors argus/steps.py discipline: a PURE module — stdlib only, zero I/O,
zero imports from normalizer/collector/backend modules. It is the single
truth source for "which tool args declare a file artifact", shared verbatim
by both arms (``argus/backend/normalizers/hermes.py`` historical fan-out and
``collector/mapper.py`` live fan-out), so the artifact multiset is
arm-identical by construction (design §3.1, Review Focus 5).

Honesty rules baked into the table (design §2 Anti-goals — 不抽不猜):
  * ONLY write-semantic tools declare artifacts. Read-class tools
    (read_file/search_files/...) are NOT in the table — a read is not a
    production fact.
  * ``execute_code`` (and terminal-style command tools) declare NOTHING:
    guessing files from redirect strings ("echo hi > f") is forbidden —
    the empty key tuple keeps the negative decision IN the table, visible
    to tests, instead of an accidental absence.
  * A candidate is the source's CLAIM that the call operated on that path
    — never a claim the file was created successfully (the success verdict
    is a read-side tool_result pairing, T2).
  * Paths stay VERBATIM (absolute or relative): normalization would lie
    about the bytes the source carried.

Methodology neutrality (ADR-0001): ``artifact_kind`` is always the generic
``"file"`` — no plan/report classification is invented (builder-check #7).
"""
import base64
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
}

#: storage.json_bytes_default's marker name, mirrored verbatim with the
#: cite (this module is stdlib-only — importing storage would break the
#: steps.py purity discipline the plan pins for T1).
_BYTES_KEY = "__bytes_b64__"


def _parse_args(args):
    """Lenient JSON -> dict | None. dict passes through; str / bytes get
    json.loads. A bytes/str value that decodes to the ``__bytes_b64__``
    envelope follows the existing json_bytes_default discipline: the REAL
    payload is the base64 interior, decoded once (one level only — never a
    recursion guess)."""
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
    if isinstance(obj, dict) and set(obj) == {_BYTES_KEY} \
            and isinstance(obj[_BYTES_KEY], str):
        try:
            obj = json.loads(base64.b64decode(obj[_BYTES_KEY],
                                              validate=True).decode("utf-8"))
        except (ValueError, TypeError):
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

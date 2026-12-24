"""Collector-side capture model — v0.0.19 worker/run artifacts (Task 1).

STANDALONE + stdlib-only (repo law): this module imports NOTHING from the
``argus`` package. The ONE non-stdlib import is the vendored sibling
``.artifact_vocab`` — itself stdlib-only and SYNC-pinned against
``argus.artifacts_grammar`` (tests/test_collector_rebuild.py) — reused as
the single source of truth for "which tools declare a file path", so the
capture model carries no second vocabulary table and cannot drift.

The model reads files from disk at write time: the PRE-state is captured
BEFORE the tool call (``pre_tool_call``), the final state is read from
disk AFTER it (``post_tool_call``), and a NO-CHANGE GATE suppresses
observations whose disk state never differed from the pre-state. It NEVER
parses command strings (owner ruling: deletion detection = disk-existence
checks, not shell grammar) — ``terminal``/``execute_code`` calls declare
no path in the vocabulary and are therefore never captured.

Content law: a file over ``CONTENT_CAP_BYTES`` is marked ``truncated``
and its content is NOT stored; a binary file (NUL in the first
``TEXT_PROBE_BYTES``, or a strict UTF-8 re-encode failure) is marked
``is_text: False`` and its content is NOT stored. Absence is honest: an
unresolvable path, an unreadable file, or a missing pre-state yields no
observation — never a fabricated one.

Threading: no internal lock. Callers serialize (the mapper calls every
method under ``map_hook``'s lock, same law as ``_buffer_decls``).
"""
import os

from .artifact_vocab import artifact_candidates

__all__ = [
    "CONTENT_CAP_BYTES",
    "TEXT_PROBE_BYTES",
    "read_capped",
    "is_text",
    "is_secret_path",
    "ArtifactCapture",
]

#: content cap (256 KB): a file over this size is truncated — content is
#: NOT stored, the observation only carries the flag.
CONTENT_CAP_BYTES = 262_144

#: text-probe window (first 8 KB): the NUL scan runs over this prefix.
TEXT_PROBE_BYTES = 8192

# Secret denylist (review point 2): files whose content must NEVER enter the
# store. Matched on the exact basename or suffix — never a substring — so an
# ordinary file that merely contains "env" (environment.yml, myenv.py) is not
# over-blocked.
_SECRET_BASENAMES = frozenset({
    ".netrc", "_netrc", ".pgpass", ".htpasswd", "credentials", ".credentials",
    "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519",
})
_SECRET_SUFFIXES = frozenset({
    ".pem", ".key", ".p12", ".pfx", ".jks", ".keystore",
})


def is_secret_path(path) -> bool:
    """True iff ``path`` names a secret/credential file that must never be
    captured: the .env family, key/cert stores, SSH private keys, and
    credential files. The collector checks this BEFORE any disk read so the
    bytes never enter the store — a secret path yields no observation
    (honest absence)."""
    base = os.path.basename(str(path).rstrip("/")).lower()
    if base == ".env" or base.startswith(".env."):
        return True
    if base in _SECRET_BASENAMES:
        return True
    _, ext = os.path.splitext(base)
    return ext in _SECRET_SUFFIXES


def read_capped(path) -> tuple[str | None, bool]:
    """Read ``path`` as text, capped. Returns ``(text, truncated)``.

    - over the cap (more than ``CONTENT_CAP_BYTES`` bytes) ->
      ``(None, True)`` — the content is NOT stored;
    - unreadable (missing, permission, not a file) -> ``(None, False)``;
    - otherwise -> ``(text, False)`` with the bytes decoded via
      ``surrogateescape`` so invalid UTF-8 survives as lone surrogates
      (``is_text`` then fails the strict re-encode and marks binary —
      a strict decode here would conflate "binary" with "unreadable").

    Only ``os`` + the builtin ``open`` are used; the read is bounded at
    ``CONTENT_CAP_BYTES + 1`` bytes so an arbitrarily large file never
    enters memory.
    """
    try:
        with open(path, "rb") as fh:
            data = fh.read(CONTENT_CAP_BYTES + 1)
    except OSError:
        return None, False
    if len(data) > CONTENT_CAP_BYTES:
        return None, True
    return data.decode("utf-8", errors="surrogateescape"), False


def is_text(data: str) -> bool:
    """True iff ``data`` looks like text: no NUL in the first
    ``TEXT_PROBE_BYTES`` characters AND a strict UTF-8 re-encode of the
    whole string succeeds (a lone surrogate — produced by
    ``surrogateescape`` on invalid bytes — makes the re-encode fail)."""
    if "\x00" in data[:TEXT_PROBE_BYTES]:
        return False
    try:
        data.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


class ArtifactCapture:
    """Stateful per-session artifact tracker (disk-read capture model).

    ``resolver(raw_path, cd_dir) -> str | None`` is the candidate-chain
    resolver the mapper injects (built on ``_profile_path_candidates``:
    the first existing candidate wins, None when unresolvable). The
    pending map is keyed by the RAW path as declared in the tool args —
    observations carry the raw path too, because the declaration join is
    verbatim (no normalization, same law as the replay join).

    Pending entry per raw path::

        {"pre_existed": bool,      # existed on disk at pre_tool_call time
         "original": str | None,   # pre-state content (None when absent /
                                   # unreadable / over cap / binary —
                                   # content is NEVER stored for those)
         "last_known": str | None, # last-known content, refreshed by
                                   # post_tool_call (R6: retained so a
                                   # deletion observation can carry it)
         "truncated": bool,        # the last read's over-cap flag
         "emitted": str | None}    # emission state (None, "added",
                                   # "modified", "deleted") — set at each
                                   # emission site for R7 dedup and R8
                                   # retraction derivation

    Every method is a pure disk read — nothing is cached about what a
    command SAID; only what the disk IS.
    """

    def __init__(self, resolver):
        self._resolver = resolver
        self._pending: dict = {}

    # ------------------------------------------------------------ pre face
    def pre_tool_call(self, name, args, cd_dir):
        """Record the pre-state for every path this vocab tool declares.

        A tool OUTSIDE the vocabulary (``terminal``, ``execute_code``, ...)
        declares nothing and is never tracked — command strings are never
        parsed. A declared path the resolver cannot resolve is skipped
        (honest absence: the disk cannot be checked, nothing is claimed).
        """
        for cand in artifact_candidates(name, args):
            raw = cand["path"]
            if is_secret_path(raw):
                continue  # secret file: never read, never tracked
            resolved = self._resolve(raw, cd_dir)
            if resolved is None:
                continue
            exists = os.path.exists(resolved)
            text, truncated = read_capped(resolved) if exists else (None, False)
            storable = self._storable(text, truncated)
            self._pending[raw] = {
                "pre_existed": exists,
                "original": text if storable else None,
                "last_known": text if storable else None,
                "truncated": truncated,
                "emitted": None,
            }

    # ----------------------------------------------------------- post face
    def post_tool_call(self, name, args, tool_call_event_id,
                       cd_dir) -> dict | None:
        """Read the final state from disk; emit ONLY on a real change.

        No-change gate: emit only when the disk state differs from the
        pre-state (added / modified / deleted). Identical content -> None;
        pre-state None + final None -> None (e.g. a write the host
        blocked, or a path that was never there). A path with NO pending
        entry (the pre-state was never observed) yields None — the
        pre-state is never fabricated.

        Returns the observation dict or None (a tool call names at most
        one path in practice; with several declared, the first emitted
        observation wins).
        """
        for cand in artifact_candidates(name, args):
            raw = cand["path"]
            if is_secret_path(raw):
                continue  # secret file: never read (defensive; pre skips it)
            entry = self._pending.get(raw)
            if entry is None:
                continue  # pre-state never observed -> nothing to compare
            resolved = self._resolve(raw, cd_dir)
            if resolved is None:
                continue
            exists = os.path.exists(resolved)
            text, truncated = read_capped(resolved) if exists else (None, False)
            storable = self._storable(text, truncated)
            if exists:
                # refresh the last-known state for later deletion scans
                entry["last_known"] = text if storable else None
                entry["truncated"] = truncated
                if entry["pre_existed"]:
                    # no-change gate for a pre-existing file: identical
                    # content -> nothing; pre-state None + final None ->
                    # nothing.
                    if storable and entry["original"] == text:
                        return None
                    if not storable and entry["original"] is None:
                        return None
                # ADDED (pre_existed False) or MODIFIED (the disk state
                # differs from the pre-state) — mark as emitted (R8)
                entry["emitted"] = "modified" if entry["pre_existed"] else "added"
                return self._observation(
                    tool_call_event_id, raw, entry["pre_existed"], True,
                    storable, truncated,
                    original=entry["original"],
                    final=text if storable else None)
            # file GONE on disk
            if entry["pre_existed"]:
                # DELETED: the last-known content serves as the
                # pre-deletion content
                last = entry["last_known"]
                obs = self._observation(
                    tool_call_event_id, raw, entry["pre_existed"], False,
                    is_text(last) if last is not None else False,
                    entry["truncated"], original=last)
                # R7: remove entry after deletion emission (resolved-deleted)
                del self._pending[raw]
                return obs
            return None  # pre absent + final absent -> net nothing
        return None

    # ---------------------------------------------------------- scan face
    def post_scan(self, event_id, cd_dir) -> list[dict]:
        """Deletion scan over ALL pending paths (R6 amendment).

        For every tracked path (files written by earlier calls in this
        session) that is now GONE on disk, emit an observation with
        ``exists: False`` and content = the last-known version
        (pre-deletion). The no-change gate still applies: a tracked path
        whose disk state never changed (pre absent AND now absent) emits
        nothing. Paths still on disk emit nothing here — their fate is
        ``post_tool_call``'s gate.
        """
        out = []
        for raw, entry in list(self._pending.items()):
            resolved = self._resolve(raw, cd_dir)
            if resolved is None:
                continue
            if os.path.exists(resolved):
                continue  # still there -> not a deletion
            # file is GONE on disk
            if entry["pre_existed"]:
                # DELETED (R7): emit and resolve (remove entry)
                last = entry["last_known"]
                out.append(self._observation(
                    event_id, raw, True, False,
                    is_text(last) if last is not None else False,
                    entry["truncated"], original=last))
                del self._pending[raw]  # R7: resolved-deleted
            elif entry["emitted"] in ("added", "modified"):
                # RETRACTION (R8): previously emitted, now GONE —
                # the net-absent fact (pre_existed=False, exists=False)
                # makes design §9 matrix row reachable for Task 5
                out.append(self._observation(
                    event_id, raw, False, False, False, False))
                del self._pending[raw]  # R7/R8: resolved-deleted
            # else: pre_existed=False AND emitted is None -> skip
            # (nothing happened — the existing no-change gate is UNCHANGED)
        return out

    # --------------------------------------------------------- replay face
    def replay_added(self, path, tool_call_event_id) -> dict | None:
        """Pre-import replay: the content at REPLAY time, typed Added.

        The pre-state was never observed (the write happened before the
        run was declared), so the observation is typed ``pre_existed:
        False`` — an Addition, never a fabricated pre-state. ``path`` is
        read as-is (resolved through the injected chain when the resolver
        can; the raw path otherwise), and the observation carries the
        raw path verbatim (the declaration join is byte-equality).

        Returns None for a secret path (review point 2) — the replay never
        reads a secret file's content into the store.
        """
        if is_secret_path(path):
            return None
        resolved = self._resolve(path, None)
        if resolved is None:
            resolved = path
        exists = os.path.exists(resolved)
        text, truncated = read_capped(resolved) if exists else (None, False)
        storable = self._storable(text, truncated)
        return self._observation(
            tool_call_event_id, path, False, exists,
            storable, truncated, final=text if storable else None)

    # -------------------------------------------------------------- helpers
    def _resolve(self, raw, cd_dir):
        """The resolver's answer, normalized to ``str | None`` (a
        non-string or empty answer is treated as unresolvable)."""
        resolved = self._resolver(raw, cd_dir)
        return resolved if isinstance(resolved, str) and resolved else None

    @staticmethod
    def _storable(text, truncated):
        """Content is storable iff it was read, is under the cap, and
        passes the text probe (binary content is NEVER stored)."""
        return text is not None and not truncated and is_text(text)

    @staticmethod
    def _observation(event_id, path, pre_existed, exists, is_t, truncated,
                     original=None, final=None):
        """The observation dict. ``original``/``final`` are present ONLY
        when a content string was captured — never a placeholder, never
        a fabricated None (absence law)."""
        obs = {
            "event_id": event_id,
            "path": path,
            "pre_existed": pre_existed,
            "exists": exists,
            "is_text": is_t,
            "truncated": truncated,
        }
        if original is not None:
            obs["original"] = original
        if final is not None:
            obs["final"] = final
        return obs
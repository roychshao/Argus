"""Append-only JSONL spool — the collector's local buffer (v0.0.5 T1
MINIMAL implementation; T2 hardens it against reliability-spec §5).

T1 contract (plan Task 1 Step BUILD-4):
- append(record) is crash-safe enough for a skeleton: one JSON object per
  line, opened in append mode, flushed to disk.
- read_all() is forgiving: a corrupt tail line (half-written record) is
  skipped with one warning — the T3 gap marker will report it honestly.
- rewrite(records) replaces the file atomically (tmp + os.replace); only
  the drain path uses it.
Deferred to T2 (design §3): flush policy, exponential backoff 1s/60s full
jitter, size caps -> gap marking, restart-resume ordering (occurred_at,
event_id), dead-letter for 4xx.

The path lives entirely under the collector's control (§5: the backend
MUST NOT know the buffer exists — nothing above this module references
it in any wire field).
"""
import json
import logging
import os
from pathlib import Path

_logger = logging.getLogger("argus.collector.spool")

#: records that are not canonical events (fail-open hook traces) carry this
#: key; the push path replays ONLY canonical events and preserves these
#: verbatim across rewrites (T2 gives them a dead-letter home).
UNDELIVERED_KEY = "_undelivered_hook"


def _json_default(value):
    # never drop a line to a type error: source-native payloads stay
    # lossless in the raw twin; the buffer keeps a faithful string form.
    return str(value)


class Spool:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------- write

    def append(self, record: dict) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=_json_default) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def append_many(self, records) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            for rec in records:
                fh.write(json.dumps(rec, default=_json_default) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def rewrite(self, records) -> None:
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            for rec in records:
                fh.write(json.dumps(rec, default=_json_default) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)

    # -------------------------------------------------------------- read

    def read_all(self) -> list[dict]:
        if not self.path.is_file():
            return []
        out = []
        with self.path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    _logger.warning("spool: skipping corrupt line (tail of an "
                                    "interrupted write); gap marking is T3 scope")
                    continue
                if isinstance(rec, dict):
                    out.append(rec)
        return out

    def events(self) -> list[dict]:
        """Canonical events held for delivery, in append (== occurred_at)
        order — §5 drain order, minimal version."""
        return [r for r in self.read_all() if UNDELIVERED_KEY not in r]

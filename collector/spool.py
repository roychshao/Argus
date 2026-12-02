"""Append-only JSONL spool — the collector's local buffer (v0.0.5 T2).

T1 contract (kept): one JSON object per line, append mode, flush+fsync;
``rewrite(records)`` is the atomic (tmp + os.replace) drain path; records
that are not canonical events (fail-open hook traces) carry UNDELIVERED_KEY
and are preserved verbatim across rewrites.

T2 hardening, obligation by obligation:

* reliability-spec §5 bullet 1 (append-only local buffer, backend MUST NOT
  know it exists): every wire-visible behaviour stays unchanged; nothing
  above this module references the dead-letter file in any field.
* Review F-2 (torn tail poisons the NEXT record): repair-on-open. The
  first physical open of a run checks the final byte; an unterminated
  fragment is truncated at the last newline (whole-file fragment -> empty)
  with exactly ONE warning per Spool instance. A record can therefore
  never merge into the corpse of an interrupted write.
* reliability-spec §5 bullet 2 (drain order (occurred_at, event_id)
  ascending): ``events()`` sorts; append order already equals occurred_at
  order for a live mapper (UUIDv7 ids are time-ordered), the sort is what
  the contract demands and is stable for equal keys (§Ordering tie rule).
* reliability-spec §Retry bullet 2 + §Idempotency bullet 3 (rejected
  records MUST land in a dead-letter, integrator MUST stop re-sending):
  ``dead_letter(record, reason)`` appends {captured_at, reason, payload}
  JSONL lines; the pump path calls it for every non-retryable outcome.
* Overflow: the spec is silent on a buffer size cap, so T2 chose
  fail-fast-on-newest + counter + dead-letter ``spool-cap`` honest gap
  marking (task-2-report documents the ruling). Records that cannot be
  buffered are NEVER silently gone: payload preserved in dead-letter,
  dropped_count incremented, visible via Collector.status().

disk-full discipline: append/rewrite raise OSError like any file write —
callers (plugin_entry) own the fail-open handling and log body-free.
"""
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

_logger = logging.getLogger("argus.collector.spool")

#: records that are not canonical events (fail-open hook traces) carry this
#: key; the push path replays ONLY canonical events and preserves these
#: verbatim across rewrites.
UNDELIVERED_KEY = "_undelivered_hook"

#: §5 size guard default — generous (the on-host spool should never hit it;
#: hitting it is an incident, marked honestly, never silent).
DEFAULT_MAX_BYTES = 64 * 1024 * 1024


def _json_default(value):
    # never drop a line to a type error: source-native payloads stay
    # lossless in the raw twin; the buffer keeps a faithful string form.
    return str(value)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Spool:
    def __init__(self, path: Path | str, *, dead_letter_path: Path | str | None = None,
                 max_bytes: int = DEFAULT_MAX_BYTES):
        self.path = Path(path)
        self.dead_letter_path = (Path(dead_letter_path) if dead_letter_path is not None
                                 else self.path.with_name("dead_letter.jsonl"))
        self.max_bytes = int(max_bytes)
        self.dropped_count = 0        # overflow discards (counter for T3 gap marking)
        self._tail_checked = False    # repair-on-open runs at most once per instance
        self.last_batch_buffered = 0  # F-T2-3: records durably fsynced by the
        #                               last append_many (read on its OSError exit)

    # --------------------------------------------------- repair-on-open (F-2)

    def _repair_tail(self) -> None:
        """Truncate an unterminated final fragment (no trailing newline) at
        the last newline. Runs on the FIRST physical open of the buffer in
        this process — that IS 'on open' for restart semantics.
        Limits (review F-T2-4, inside the single-writer crash model): a final
        record that lost only its newline byte truncates too (indistinguish-
        able, warned + gap-counted); a fragment introduced AFTER this
        instance's first touch is not healed — impossible in the shipped
        single-Collector deployment."""
        if self._tail_checked:
            return
        self._tail_checked = True
        try:
            size = self.path.stat().st_size
        except OSError:
            return
        if size == 0:
            return
        with self.path.open("rb+") as fh:
            fh.seek(-1, os.SEEK_END)
            if fh.read(1) == b"\n":
                return                     # clean chain, nothing to repair
            fh.seek(0)
            data = fh.read()
            cut = data.rfind(b"\n") + 1    # 0 when the whole file is a fragment
            fh.truncate(cut)
        _logger.warning("argus-collector spool: repaired torn tail (%d byte(s) "
                        "of an unterminated record truncated at the last "
                        "newline); lost records count as a gap (T3 marking)",
                        size - cut)

    # ------------------------------------------------------------- write

    def _size(self) -> int:
        try:
            return self.path.stat().st_size
        except OSError:
            return 0

    def append(self, record: dict) -> bool:
        """Append one record; returns False (and counts the drop) when the
        size cap is exhausted. Raises OSError on real disk failures —
        plugin_entry handles those fail-open, body-free."""
        blob = json.dumps(record, default=_json_default) + "\n"
        self._repair_tail()
        with_bytes = len(blob.encode("utf-8"))
        if self._size() + with_bytes > self.max_bytes:
            self.dropped_count += 1
            self.dead_letter(record, "spool-cap")
            _logger.warning("argus-collector spool: at size cap — newest "
                            "record NOT buffered (dropped_count=%d, payload "
                            "dead-lettered; honest gap for T3)",
                            self.dropped_count)
            return False
        before = self._size()
        try:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(blob)
                fh.flush()
                os.fsync(fh.fileno())
        except OSError:
            # disk full mid-write: roll the uncommitted bytes back so the
            # append-only chain stays clean (the caller re-queues or the
            # next open's repair covers it — no half-line poison, F-2).
            try:
                with self.path.open("r+b", encoding=None) as fh:
                    fh.truncate(before)
            except OSError:
                pass
            raise
        return True

    def append_many(self, records) -> int:
        """Append all records; returns the count actually buffered (the
        newest ones past the cap are dead-lettered + counted, never
        silently gone). Review F-T2-3: on a disk failure MID-BATCH the
        per-record counter ``last_batch_buffered`` says exactly how many
        records are ALREADY durably fsynced; the error propagates and the
        caller re-queues records[last_batch_buffered:] — never the whole
        batch, which would re-append the already-durable head (the
        double-append window: 31 submissions for 30 events)."""
        self.last_batch_buffered = 0
        for rec in records:
            if self.append(rec):
                self.last_batch_buffered += 1
        return self.last_batch_buffered

    def rewrite(self, records) -> None:
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        self._repair_tail()
        with tmp.open("w", encoding="utf-8") as fh:
            for rec in records:
                fh.write(json.dumps(rec, default=_json_default) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)

    # -------------------------------------------------- dead-letter (F-1)

    def dead_letter(self, record: dict, reason: str) -> bool:
        """One JSONL line {captured_at, reason, payload} (§Retry bullet 2 /
        §Idempotency bullet 3: rejected facts await a human, and the pump
        stops re-sending them). A dead-letter write failure degrades to
        the drop counter — the COUNT is the honest floor, body-free log."""
        line = json.dumps({"captured_at": _now_iso(), "reason": str(reason),
                           "payload": record}, default=_json_default) + "\n"
        try:
            self.dead_letter_path.parent.mkdir(parents=True, exist_ok=True)
            with self.dead_letter_path.open("a", encoding="utf-8") as fh:
                fh.write(line)
                fh.flush()
                os.fsync(fh.fileno())
            return True
        except OSError as exc:
            self.dropped_count += 1
            _logger.warning("argus-collector spool: dead-letter write failed "
                            "(%s) — counted as dropped (count=%d), no payload "
                            "logged", type(exc).__name__, self.dropped_count)
            return False

    def dead_letter_count(self) -> int:
        """Simple getter for Collector.status() / the T3 reconciler: how
        many dead-letter records exist (lines in the file)."""
        try:
            with self.dead_letter_path.open(encoding="utf-8") as fh:
                return sum(1 for line in fh if line.strip())
        except OSError:
            return 0

    # -------------------------------------------------------------- read

    def read_all(self) -> list[dict]:
        if not self.path.is_file():
            return []
        self._repair_tail()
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
        """Canonical events held for delivery, in §5 drain order —
        (occurred_at, event_id) ascending, equal to append order for a
        live mapper and restored across restarts."""
        return sorted(
            (r for r in self.read_all() if UNDELIVERED_KEY not in r),
            key=lambda r: (str(r.get("occurred_at", "")), str(r.get("event_id", ""))))

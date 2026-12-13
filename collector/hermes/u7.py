"""Vendored UUIDv7 event-id minter — stdlib-only, host-standalone.

The collector installs into ``~/.hermes/plugins/`` where the ``argus``
package is NOT importable, so the event-id minter is vendored here. It is
byte-compatible with ``argus.events.new_event_id`` (RFC 9562 UUIDv7 layout:
48-bit unix_ts_ms | 4-bit ver=7 | 12-bit rand_a sub-sequence | 2-bit var=10 |
62-bit rand_b), so ids stay lexicographically monotonic within a process and
the /ingest door's UUIDv7 pattern accepts them.
"""
import os
import threading
import time
import uuid

_U7_LAST_MS = 0
_U7_SEQ = 0
_U7_LOCK = threading.Lock()


def new_event_id() -> str:
    """Mint one UUIDv7 (monotonic per process, like argus.events)."""
    global _U7_LAST_MS, _U7_SEQ
    with _U7_LOCK:
        ms = time.time_ns() // 1_000_000
        if ms <= _U7_LAST_MS:  # same ms (or clock back): bump sub-sequence
            _U7_SEQ += 1
            if _U7_SEQ > 0xFFF:  # sub-sequence exhausted inside one ms
                _U7_LAST_MS += 1
                _U7_SEQ = 0
            ms = _U7_LAST_MS
        else:
            _U7_LAST_MS = ms
            _U7_SEQ = 0
        rand_a = _U7_SEQ
    rand_b = int.from_bytes(os.urandom(8), "big") >> 2  # 62 random bits
    value = (ms << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=value))
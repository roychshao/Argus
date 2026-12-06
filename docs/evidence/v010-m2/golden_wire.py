#!/usr/bin/env python3
"""Argus v0.0.10 M2 — the WIRE GOLDEN harness (knife M2 acceptance, §4.3).

Runs the FULL read API over one fixed corpus through the REAL doors
(/ingest origin=live + a registered fakeflow carrier), dumps every
response's exact wire bytes per request, and writes a SHA-256 manifest.
The golden acceptance = the BEFORE tree (pre-port branch tip) and the
AFTER tree (port tip) produce a byte-equal manifest over the SAME corpus
fixtures (migration doc §3 M-1; owner ruling 12/07 "把 superpowers 做出來
再跟原版對照"). No shadow dual mechanism is invented: this harness is
evidence, not shipped code.

Determinism law:
  * all corpus events arrive through the live door with FIXED event_ids
    (the sdd_home fixture streams + the inlined trap stream below), so no
    uuid7 ids ride the wire;
  * the ONE volatile field on the read plane is an interpretation
    revision's ``created_at`` (wall clock at scan time): scrubbed to a
    constant placeholder on BOTH sides, identically.

Usage:
  python3 golden_wire.py --root <repo-root> --out <dir>
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

SCRUB = "<SCRUBBED-CREATED-AT>"
SCRUB_ID = "<SCRUBBED-INTERPRETATION-ID>"


def _scrub(x):
    if isinstance(x, dict):
        return {k: (SCRUB if k == "created_at"
                    else SCRUB_ID if k == "interpretation_id"
                    else _scrub(v))
                for k, v in x.items()}
    if isinstance(x, list):
        return [_scrub(v) for v in x]
    return x


def _fixed_ids(n, seed):
    """Deterministic UUIDv7-shaped constants (fixed ms + keyed hash, never
    uuid-at-call-time)."""
    ts = format(1764460800000, "012x")          # fixed instant
    out = []
    for i in range(n):
        h = hashlib.sha256(f"{seed}:{i}".encode()).hexdigest()
        out.append(f"{ts[:8]}-{ts[8:12]}-7{h[:3]}-a{h[3:6]}-{h[6:18]}")
    return out


def build_client(root):
    sys.path.insert(0, str(root))
    from fastapi.testclient import TestClient
    from argus.backend.app import create_app
    from argus.backend.storage import Store
    from argus.backend.sse import EventBus
    db = Path(tempfile.mkdtemp(prefix="argus-golden-")) / "argus.db"
    store = Store(db)
    app = create_app(store, EventBus())
    return TestClient(app), store


def register_fakeflow(root):
    """The fakeflow carrier, registered EXACTLY as
    tests/fixtures/fakemethodology does (live-only runtime, fingerprint
    slice only — NO profile: the no-grammar-inheritance default)."""
    import re
    from argus.backend import runtimes_registry
    from pathlib import Path as _P
    spec = runtimes_registry.RuntimeSpec(
        runtime_id="fakemethodsource",
        canonicalize=lambda raw: [],
        read=None,
        row_order=lambda raw: (0, 0.0, ""),
        warn=lambda m: None,
        maps_dir=_P(root) / "tests" / "fixtures" / "fakemethodology" / "maps",
        mapping_version="fakeflow-v1",
        fingerprints={"fakeflow": re.compile(r"fakeflow:[a-z]+")},
        reader_hint="golden_wire.py (synthetic, evidence-only)",
    )
    runtimes_registry.register(spec)


def seed(root, client):
    streams = json.loads((Path(root) / "fixtures" / "synthetic"
                          / "sdd_home" / "streams.json").read_text())[
        "streams"]
    for fam in sorted(streams):                      # deterministic order
        r = client.post("/ingest", json={"events": streams[fam],
                                         "origin": "live"})
        assert r.status_code == 200, (fam, r.text)
    # ---- the trap corpus (fakeflow-tagged run carrying superpowers
    # ---- contract bytes): fixed ids, live door, no superpowers marker.
    ids = _fixed_ids(4, "argus-v010-m2-golden-trap")
    trap = [
        {"event_id": ids[0], "occurred_at": "2026-11-30T02:00:00+00:00",
         "source": {"runtime": "fakemethodsource", "native_id": "g01",
                    "native_type": "message",
                    "raw_ref": f"raw://live/{ids[0]}"},
         "trace": {"run_id": "golden-trap"}, "seq": 0, "kind": "run_started",
         "payload": {"title": "golden trap — foreign tag, sp bytes"}},
        {"event_id": ids[1], "occurred_at": "2026-11-30T02:00:01+00:00",
         "source": {"runtime": "fakemethodsource", "native_id": "g02",
                    "native_type": "message",
                    "raw_ref": f"raw://live/{ids[1]}"},
         "trace": {"run_id": "golden-trap"}, "seq": 1, "kind": "tool_call",
         "payload": {"name": "skill_view",
                     "args_excerpt": '{"name": "fakeflow:plan"}'}},
        {"event_id": ids[2], "occurred_at": "2026-11-30T02:00:02+00:00",
         "source": {"runtime": "fakemethodsource", "native_id": "g03",
                    "native_type": "message",
                    "raw_ref": f"raw://live/{ids[2]}"},
         "trace": {"run_id": "golden-trap"}, "seq": 2, "kind": "tool_call",
         "payload": {"name": "write_file",
                     "args_excerpt": json.dumps(
                         {"path": ".superpowers/sdd/t1/progress.md",
                          "content": "Task 1: complete (commits a..b, "
                                     "review clean)."})}},
        {"event_id": ids[3], "occurred_at": "2026-11-30T02:00:03+00:00",
         "source": {"runtime": "fakemethodsource", "native_id": "g04",
                    "native_type": "message",
                    "raw_ref": f"raw://live/{ids[3]}"},
         "trace": {"run_id": "golden-trap"}, "seq": 3, "kind": "run_status",
         "payload": {"status": "done"}},
    ]
    r = client.post("/ingest", json={"events": trap, "origin": "live"})
    assert r.status_code == 200, r.text


def requests_seq(root, client):
    """The endpoint sweep: (label, path) in deterministic order, covering
    EVERY wire face the corpus can produce (runs list + filters + keyset
    paging, per-run detail/events/interpretation, stats, instance)."""
    calls = [("instance", "/api/v1/instance"),
             ("runs", "/api/v1/runs"),
             ("runs-methodology-superpowers",
              "/api/v1/runs?methodology=superpowers"),
             ("runs-methodology-fakeflow", "/api/v1/runs?methodology=fakeflow"),
             ("runs-status-done", "/api/v1/runs?status=done"),
             ("stats", "/api/v1/stats")]
    # full runs roster via keyset paging (limit=1), deterministic order
    all_runs, body = [], client.get("/api/v1/runs?limit=1").json()
    while True:
        all_runs += [r["run_id"] for r in body.get("items", [])]
        cur = body.get("next_cursor")
        if not cur:
            break
        body = client.get(f"/api/v1/runs?limit=1&cursor={cur}").json()
    for i, (label, path) in enumerate(_paged_walk(
            client, "/api/v1/runs?limit=1", "listpage")):
        calls.append((label, path))
    for run_id in sorted(all_runs):
        calls.append((f"run-{run_id}", f"/api/v1/runs/{run_id}"))
        calls.append((f"interp-{run_id}",
                      f"/api/v1/runs/{run_id}/interpretation"))
        for i, (label, path) in enumerate(_paged_walk(
                client, f"/api/v1/runs/{run_id}/events?limit=5", "ev")):
            calls.append((f"evts-{run_id}-{i:02d}", path))
    return calls


def _paged_walk(client, first, tag):
    """Yield (label, url) walking one page chain (keyset next_cursor or
    events next_after_seq) until exhaustion — every page is recorded."""
    url, i = first, 0
    while url is not None and i < 200:
        body = client.get(url).json()
        yield f"{tag}-{i:02d}", url
        i += 1
        if body.get("next_cursor"):
            url = f"{first}&cursor={body['next_cursor']}"
        elif body.get("next_after_seq") is not None:
            url = f"{first}&after_seq={body['next_after_seq']}"
        else:
            url = None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = Path(a.root).resolve()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    client, store = build_client(root)
    register_fakeflow(root)
    seed(root, client)
    manifest = {}
    for label, path in requests_seq(root, client):
        r = client.get(path)
        assert r.status_code == 200, (path, r.status_code)
        body = json.dumps(_scrub(r.json()), sort_keys=True,
                          ensure_ascii=False).encode("utf-8")
        (out / f"{label}.json").write_bytes(body)
        manifest[label] = hashlib.sha256(body).hexdigest()
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    agg = hashlib.sha256("".join(manifest[k] for k in sorted(manifest))
                        .encode()).hexdigest()
    (out / "GOLDEN.sha256").write_text(agg + "\n")
    print(f"golden ok: {len(manifest)} responses -> {out}")
    print("GOLDEN-SHA256", agg)


if __name__ == "__main__":
    main()

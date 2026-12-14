#!/usr/bin/env python3
"""Argus v0.0.11 — the WIRE GOLDEN harness (12/12 full-cut REGENERATION).

Runs the FULL read API over the fixed synthetic corpus through the REAL
door (/ingest origin=live), dumps every response's exact wire bytes per
request, and writes a SHA-256 manifest.

12/12 full-cut (Roy ruling): the wire CHANGED — the methodology/recognition/
interpretation faces are CUT (no registry, no fingerprints, no
/interpretation endpoint, no methodology filter). The committed golden
pin (docs/evidence/v0104-profilespec/golden-run/GOLDEN.sha256) is
RE-PINNED with this harness's run; the old 1f41b393… digest is dead.

Determinism law:
  * all corpus events arrive through the live door with FIXED event_ids
    (the sdd_home fixture streams), so no uuid7 ids ride the wire;
  * the read plane has NO volatile field anymore (the interpretation
    revision's wall-clock created_at left with the cut) — no scrubbing.

Usage:
  python3 golden_wire.py --root <repo-root> --out <dir>
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path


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


def seed(root, client):
    """The fixed corpus: the sdd_home synthetic streams (fixed event_ids,
    deterministic ingest order). 12/12 full-cut: the fakeflow trap corpus is
    CUT with the identification plane — the trap pinned methodology
    NON-inheritance, a concept that no longer exists."""
    streams = json.loads((Path(root) / "fixtures" / "synthetic"
                          / "sdd_home" / "streams.json").read_text())[
        "streams"]
    for fam in sorted(streams):                      # deterministic order
        r = client.post("/ingest", json={"events": streams[fam],
                                         "origin": "live"})
        assert r.status_code == 200, (fam, r.text)


def requests_seq(root, client):
    """The endpoint sweep: (label, path) in deterministic order, covering
    EVERY surviving wire face (runs list + status filter + keyset paging,
    per-run detail/events, stats, instance). 12/12 full-cut: the methodology
    filters and the /interpretation leg are CUT with the read-plane
    identification faces."""
    calls = [("instance", "/api/v1/instance"),
             ("runs", "/api/v1/runs"),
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
    seed(root, client)
    manifest = {}
    for label, path in requests_seq(root, client):
        r = client.get(path)
        assert r.status_code == 200, (path, r.status_code)
        body = json.dumps(r.json(), sort_keys=True,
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

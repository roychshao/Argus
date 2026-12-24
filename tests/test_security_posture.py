"""v0.0.19 security blade — /ingest write-door hardening.

The review's point 1: a cross-site ``text/plain`` POST is a *simple*
request (no preflight), so it reaches /ingest from any origin and the
``ACAO: *`` response is readable; the JSON body is parsed regardless of
Content-Type. Two guards close that without touching the read path:

* Content-Type must be ``application/json`` -> else 415 (the collector
  already sends it; a browser form / text/plain fetch does not);
* Host must be a known-good host -> else 400 (DNS-rebind defense: a
  rebound evil.example resolving to 127.0.0.1 still carries its own Host).

Scoped to /ingest on purpose: a global Host allowlist would 400 every
TestClient file (they send ``Host: testserver``). GET read faces keep
their existing CORS-gated behavior.
"""
from contextlib import contextmanager

from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.storage import Store

JSON = {"Content-Type": "application/json"}


@contextmanager
def _client(tmp_path):
    store = Store(tmp_path / "sec.db")
    try:
        yield TestClient(create_app(store))
    finally:
        store.close()


def _valid_batch():
    return {"events": [], "origin": "live"}


def test_ingest_rejects_non_json_content_type(tmp_path):
    """A text/plain POST (the cross-site simple-request shape) is refused
    with 415 before any body is parsed — the fake-data door is shut."""
    with _client(tmp_path) as client:
        resp = client.post("/ingest", content=b'{"events": []}',
                           headers={"Content-Type": "text/plain"})
        assert resp.status_code == 415, resp.text
        assert resp.json()["error"]["code"] == "invalid-request"


def test_ingest_accepts_json_content_type(tmp_path):
    """The collector's actual shape (application/json) still reaches the
    ingest door unchanged — no regression for the real writer."""
    with _client(tmp_path) as client:
        resp = client.post("/ingest", json=_valid_batch(), headers=JSON)
        # 200/400 both prove the Content-Type gate passed; 415 must NOT appear
        assert resp.status_code != 415, resp.text


def test_ingest_rejects_foreign_host(tmp_path):
    """A DNS-rebind request (evil Host pointing at a local bind) is refused
    with 400 + a Host-specific code — the write door only answers known-good
    hosts. The distinct code keeps it separable from body-validation 400s."""
    with _client(tmp_path) as client:
        resp = client.post("/ingest", json=_valid_batch(),
                           headers={**JSON, "Host": "evil.example"})
        assert resp.status_code == 400, resp.text
        assert resp.json()["error"]["code"] == "invalid-host"


def test_ingest_allows_localhost_host(tmp_path):
    """The legitimate local writer (127.0.0.1, the collector default) is never
    blocked by the Host guard — it passes the gate and reaches body validation
    (which may 400 on an empty batch, but never with invalid-host)."""
    with _client(tmp_path) as client:
        resp = client.post("/ingest", json=_valid_batch(),
                           headers={**JSON, "Host": "127.0.0.1:8230"})
        assert resp.status_code != 415, resp.text
        body = resp.json()
        assert body.get("error", {}).get("code") != "invalid-host", body


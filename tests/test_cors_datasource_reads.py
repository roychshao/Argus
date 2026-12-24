"""v0.0.19 security blade — CORS allowlist replaces the wildcard.

The review's point 1: ``allow_origins=["*"]`` lets ANY open web page read
/api/v1/* (and the artifacts behind it). Option C (owner ruling): the
wildcard is replaced by a configured allowlist —

* ``allow_origins`` comes from ARGUS_CORS_ORIGINS (comma-separated), the
  explicit per-instance list that keeps the cross-origin datasource-read
  feature (ROADMAP principle 5) alive — a Dashboard on origin A must be
  named on instance B for B's GETs to be readable;
* ``allow_origin_regex`` admits localhost on any port, so the local-first
  single-machine Dashboard and the vite dev server keep working with zero
  config;
* everything else gets NO Access-Control-Allow-Origin, so a browser blocks
  the script from reading the response — the wildcard read surface is gone.

POST stays out of allow_methods, so a cross-origin JSON POST to /ingest
still preflights and is denied (unchanged). The /ingest write door gains
its own Content-Type + Host guards in test_security_posture.py.
"""
from contextlib import contextmanager

from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.storage import Store

DASHBOARD = "http://dashboard.example"
LOCALHOST = "http://localhost:5173"
EVIL = "http://evil.example"


@contextmanager
def _client(tmp_path, monkeypatch, cors_origins=None):
    if cors_origins is not None:
        monkeypatch.setenv("ARGUS_CORS_ORIGINS", ",".join(cors_origins))
    store = Store(tmp_path / "cors.db")
    try:
        yield TestClient(create_app(store))
    finally:
        store.close()


def _acao(resp):
    return resp.headers.get("access-control-allow-origin")


def _methods(resp):
    return {m.strip().upper()
            for m in resp.headers.get("access-control-allow-methods",
                                       "").split(",") if m.strip()}


def test_configured_origin_get_is_readable(tmp_path, monkeypatch):
    """(i) the datasource-read feature survives: a Dashboard origin named in
    ARGUS_CORS_ORIGINS gets its own origin echoed back (not a wildcard), so
    the browser lets the cross-origin GET through."""
    with _client(tmp_path, monkeypatch, [DASHBOARD]) as client:
        resp = client.get("/api/v1/runs", headers={"Origin": DASHBOARD})
        assert resp.status_code == 200
        assert _acao(resp) == DASHBOARD


def test_localhost_origin_is_readable_with_zero_config(tmp_path, monkeypatch):
    """(ii) the local-first default: localhost on any port is admitted by the
    allow_origin_regex even when ARGUS_CORS_ORIGINS is unset — the single-
    machine Dashboard and dev server need no configuration."""
    with _client(tmp_path, monkeypatch) as client:
        resp = client.get("/api/v1/runs", headers={"Origin": LOCALHOST})
        assert resp.status_code == 200
        assert _acao(resp) == LOCALHOST


def test_unconfigured_origin_gets_no_acao(tmp_path, monkeypatch):
    """(iii) the fix: an origin that is neither configured nor localhost gets
    NO Access-Control-Allow-Origin, so the browser blocks the read — the
    wildcard surface the review flagged is gone."""
    with _client(tmp_path, monkeypatch, [DASHBOARD]) as client:
        resp = client.get("/api/v1/runs", headers={"Origin": EVIL})
        assert _acao(resp) is None, (
            f"unconfigured origin must not be granted CORS, got {_acao(resp)}")


def test_ingest_post_preflight_still_denied(tmp_path, monkeypatch):
    """POST never enters allow_methods, so the cross-origin JSON preflight to
    /ingest is still refused (the read-only window is unchanged)."""
    with _client(tmp_path, monkeypatch, [DASHBOARD]) as client:
        resp = client.options("/ingest", headers={
            "Origin": DASHBOARD,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type"})
        assert "POST" not in _methods(resp), resp.headers
        assert resp.status_code == 400, resp.text


def test_same_origin_responses_unchanged(tmp_path, monkeypatch):
    """Zero-degradation pin: a request with no Origin header (same-origin
    deploys, every existing test) sees no CORS headers at all."""
    with _client(tmp_path, monkeypatch) as client:
        resp = client.get("/api/v1/runs")
        assert resp.status_code == 200
        assert not any(k.lower().startswith("access-control")
                       for k in resp.headers)

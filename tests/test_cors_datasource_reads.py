"""v0.0.6.1 fix — product CORS for cross-origin datasource READS only.

ROADMAP principle 5 (Datasource-driven Dashboard): one Dashboard connects
multiple Argus instances, so the browser cross-origin GET is THE read path
when the quick-switcher selects a second datasource. These pins hold the
window open for reads and shut for everything else:

* GET preflight from any origin -> granted, but ONLY within GET/HEAD
  (OPTIONS is the preflight mechanism itself, never a data verb);
* POST preflight for /ingest -> DENIED (JSON bodies are not simple
  requests, so a cross-origin POST always preflights and asks for POST);
* no Access-Control-Allow-Credentials on any face (auth stays the v1.0.0
  item — nothing here pretends to be a credential channel).

If app.py's CORSMiddleware config drifts wider than "GET/HEAD read-only"
(e.g. someone adds POST), the ingest-preflight pin below goes RED —
mutation-proven in the fix round's report.
"""
from contextlib import contextmanager

from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.storage import Store

ORIGIN = "http://other.example"


@contextmanager
def _client(tmp_path):
    store = Store(tmp_path / "cors.db")
    try:
        yield create_app(store)
    finally:
        store.close()


def _methods(resp):
    return {m.strip().upper()
            for m in resp.headers.get("access-control-allow-methods",
                                       "").split(",") if m.strip()}


def test_get_preflight_granted_read_only_methods(tmp_path):
    """(i) OPTIONS /api/v1/runs from another origin: 200 + allowed methods
    stay inside {GET, HEAD} (OPTIONS rides along only as the preflight
    verb itself — never POST/PUT/DELETE)."""
    with _client(tmp_path) as app:
        client = TestClient(app)
        resp = client.options("/api/v1/runs", headers={
            "Origin": ORIGIN, "Access-Control-Request-Method": "GET"})
        assert resp.status_code == 200, resp.text
        assert resp.headers.get("access-control-allow-origin") == "*"
        allowed = _methods(resp)
        assert allowed, "preflight must name the allowed methods"
        assert allowed - {"OPTIONS"} <= {"GET", "HEAD"}, allowed
        assert "POST" not in allowed


def test_ingest_post_preflight_denied(tmp_path):
    """(ii) the cross-origin POST /ingest door stays shut: the JSON
    preflight asks for POST and gets a denial (400 'Disallowed CORS
    method'), and even the (echoed) allow-methods list never names POST."""
    with _client(tmp_path) as app:
        client = TestClient(app)
        resp = client.options("/ingest", headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type"})
        assert "POST" not in _methods(resp), resp.headers
        assert resp.status_code == 400, (
            f"POST /ingest preflight must be denied, got {resp.status_code}")


def test_simple_cross_origin_get_carries_acao(tmp_path):
    """The read path the Dashboard actually uses (simple GET, no custom
    headers): the browser needs Access-Control-Allow-Origin on the
    response itself, plus credentials stay off."""
    with _client(tmp_path) as app:
        client = TestClient(app)
        resp = client.get("/api/v1/runs", headers={"Origin": ORIGIN})
        assert resp.status_code == 200
        assert resp.headers.get("access-control-allow-origin") == "*"
        assert "access-control-allow-credentials" not in resp.headers


def test_same_origin_responses_unchanged(tmp_path):
    """Zero-degradation pin: requests without an Origin header (every
    existing test, and same-origin deploys) see no CORS headers at all —
    the middleware is purely additive for cross-origin callers."""
    with _client(tmp_path) as app:
        client = TestClient(app)
        resp = client.get("/api/v1/runs")
        assert resp.status_code == 200
        assert not any(k.lower().startswith("access-control")
                       for k in resp.headers)

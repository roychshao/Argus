"""create_app — the v0.0.4 standalone HTTP surface (born in v0.0.3 blade
4/8, Task 5; v0.0.4 adds the GET /api/v1/stats route — see query.stats_view).

Routes == the pinned openapi roster (tests/test_contracts.py): POST /ingest,
GET /api/v1/instance, GET /api/v1/runs, GET /api/v1/projects (v0.0.13 Run
Project Grouping, Task 2 — additive), GET /api/v1/runs/{run_id}, GET
/api/v1/runs/{run_id}/events, GET /api/v1/runs/{run_id}/artifacts + GET
/api/v1/runs/{run_id}/workers/{worker_id}/artifacts (v0.0.19 worker/run
artifacts, Task 5 — additive), GET /api/v1/stream, GET /api/v1/stats (v0.0.4 T3 additive
contract amendment, OWNER approved 12/01) — nothing else is added (12/12
full-cut: the /interpretation route is CUT with the interpretation module; the
Datasource Registry is Dashboard-side state, integration-contract §3, hence
no /import endpoint: home imports stay CLI-side and enter through the same
ingest door, ruling R-G).

Error discipline: 4xx/5xx is always an ErrorEnvelope (kickoff knife-2 pin) —
FastAPI's default 422 is re-mapped to 400 invalid-request, query params are
validated by hand for the same reason, and any unexpected exception answers
500 internal-error, never a bare traceback. Run lookups 404 with
error.code "run-not-found".

Lifespan binds the asyncio loop into the EventBus so threadpool route
handlers can publish from their worker threads (sse.py).

v0.0.3 blade 8 (CT1): ``build_app()`` is the zero-arg uvicorn factory —
``uvicorn argus.backend.app:build_app --factory``. It reads ARGUS_DB
(default ``~/.argus/argus.db``, parents created) and ARGUS_DATA (the dir
holding the declared profile TOMLs; consumed at read time by
query._declared_profiles),
assembles the SAME routes as create_app (one shared assembly function, no
fork), and serves the built web dashboard (web/dist) from the same origin.
create_app(store, bus) is untouched for tests.
"""
import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from .artifacts import derive_artifacts
from .ingest import MAX_BODY_BYTES, ingest_events
from .query import (decode_cursor, instance_info,
                    list_projects, list_runs_page, run_detail,
                    run_events_page, run_exists, stats_view)
from .sse import RECONNECT_TOO_OLD, EventBus
from .storage import Store, json_bytes_default

__all__ = ["create_app", "build_app", "web_dist"]

_logger = logging.getLogger("argus.backend.app")

# CORS allowlist (review point 1, option C). The old allow_origins=["*"] let
# any open web page read /api/v1/*; it is replaced by a configured list plus a
# localhost regex so the local-first Dashboard needs zero config.
_LOCALHOST_ORIGIN_RE = r"^http://(localhost|127\.0\.0\.1)(:\d+)?$"
# Hosts the /ingest write door answers (DNS-rebind defense). localhost binds +
# httpx TestClient's "testserver" (test-only, never a real DNS name); remote
# writers are added via ARGUS_ALLOWED_HOSTS.
_DEFAULT_ALLOWED_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "testserver"})


def _cors_origins() -> list[str]:
    """Configured CORS origins (ARGUS_CORS_ORIGINS, comma-separated). Keeps
    the cross-origin datasource-read feature alive by naming each Dashboard
    origin per instance; localhost rides the regex, so the default is empty."""
    raw = os.environ.get("ARGUS_CORS_ORIGINS", "")
    return [o.strip() for o in raw.split(",") if o.strip()]


def _allowed_hosts() -> frozenset[str]:
    """Hosts /ingest answers; ARGUS_ALLOWED_HOSTS adds remote writers."""
    hosts = set(_DEFAULT_ALLOWED_HOSTS)
    hosts.update(h.strip() for h in
                 os.environ.get("ARGUS_ALLOWED_HOSTS", "").split(",") if h.strip())
    return frozenset(hosts)


def _envelope(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def _bad_param(name: str, reason: str) -> JSONResponse:
    return JSONResponse(
        _envelope("invalid-request", f"query parameter {name!r}: {reason}"),
        status_code=400)


def _parse_int(raw: str | None, name: str, lo: int, hi: int,
               default: int) -> tuple[int | None, JSONResponse | None]:
    if raw is None:
        return default, None
    if not raw.lstrip("-").isdigit():
        return None, _bad_param(name, "must be an integer")
    value = int(raw)
    if not lo <= value <= hi:
        return None, _bad_param(name, f"must be between {lo} and {hi}")
    return value, None


def create_app(store: Store, bus: EventBus | None = None) -> FastAPI:
    """Wire one Store (and its process-wide EventBus) into the contract."""
    if bus is None:
        bus = EventBus()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        bus.bind_loop(asyncio.get_running_loop())
        yield

    # 12/20 release-label bump to v0.0.18 (Roy approved) — trio
    # (query.RELEASE_VERSION + here + the relational consistency pin in
    # test_contracts.py). The mark-stage + inner-profile blades ride this label.
    app = FastAPI(title="Argus backend", version="0.0.18", lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)
    # CORS allowlist (review point 1, option C) — replaces the former
    # allow_origins=["*"]. Cross-origin datasource reads (ROADMAP principle 5:
    # one Dashboard connecting to multiple Argus instances) stay possible, but
    # each instance must name the Dashboard origin in ARGUS_CORS_ORIGINS;
    # localhost on any port is always allowed (allow_origin_regex) so the
    # local-first Dashboard + vite dev server need no config. Any other origin
    # gets no ACAO header -> the browser blocks the read. POST stays out of
    # allow_methods (a cross-origin JSON preflight to /ingest is denied); the
    # /ingest write door adds its own Content-Type + Host guards below.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_origin_regex=_LOCALHOST_ORIGIN_RE,
        allow_methods=["GET", "HEAD", "OPTIONS"],
        allow_headers=[],          # simple requests only — no custom headers
        allow_credentials=False,
    )
    app.state.store = store
    app.state.bus = bus

    @app.exception_handler(RequestValidationError)
    async def _validation(request, exc):     # contract has no 422: 400
        # S1: fixed text + field NAMES only — FastAPI's str(exc) embeds
        # input fragments (payload content); that goes to the debug log.
        fields = sorted({"".join(f".{p}" for p in err.get("loc", ())[1:])
                         for err in exc.errors() if err.get("loc")})
        detail = f" — field(s){', '.join(fields)} rejected" if fields else ""
        _logger.debug("request validation failed: %s", exc)
        return JSONResponse(_envelope("invalid-request",
                                      "request body did not validate" + detail),
                            status_code=400)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request, exc):
        # B: honest status -> error.code mapping (ErrorEnvelope.code is an
        # open string — zero contract change). Messages are fixed text; the
        # 405 message may name method/path, never the request body.
        code = {404: "not-found", 405: "method-not-allowed"}.get(
            exc.status_code)
        if code is None:
            code = ("invalid-request" if 400 <= exc.status_code < 500
                    else "internal-error")
        if exc.status_code == 405:
            message = (f"method {request.method} not allowed on "
                       f"{request.url.path}")
        elif code == "not-found":
            message = "no such route"
        elif code == "invalid-request":
            message = f"bad request (HTTP {exc.status_code})"
        else:
            message = "internal error"
        return JSONResponse(_envelope(code, message),
                            status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def _crash(request, exc):          # transport-level, retriable
        # S1: the exception text (may quote input) is server-side debug
        # only — the wire body carries fixed text.
        _logger.debug("unhandled error on %s %s", request.method,
                      request.url.path, exc_info=exc)
        return JSONResponse(_envelope(
            "internal-error",
            "internal error — the request failed server-side; the detail "
            "is in the server log"), status_code=500)

    # ------------------------------------------------------------- /ingest

    @app.post("/ingest")
    async def ingest(request: Request):
        # Write-door guards (review point 1): a cross-site text/plain POST is a
        # simple request (no preflight) that used to reach here and get a
        # readable ack. Require a JSON content-type + a known-good Host so the
        # door answers only the local collector — not a browser form, not a
        # DNS-rebind. Scoped to /ingest; the GET read faces keep their
        # CORS-gated behavior.
        if (request.headers.get("content-type", "")
                .split(";")[0].strip().lower() != "application/json"):
            return JSONResponse(
                _envelope("invalid-request",
                          "Content-Type must be application/json"),
                status_code=415)
        if (request.url.hostname or "") not in _allowed_hosts():
            return JSONResponse(
                _envelope("invalid-host",
                          "Host is not an allowed ingest host"),
                status_code=400)
        body_bytes = await request.body()
        if len(body_bytes) > MAX_BODY_BYTES:  # wire-body cap, zero reads
            # R-DUAL-4MB face 1 (audit C): guards the PARSE layer against
            # oversized wire bytes. The door re-checks the canonical
            # serialization (ingest_events, ingest.py). 'exceeds' semantics:
            # an EXACTLY-at-cap body passes on both faces.
            return JSONResponse(
                _envelope("batch-too-large",
                    "wire body exceeds the 4 MB batch cap — "
                    "split and resend"), status_code=413)
        try:
            batch = json.loads(body_bytes)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            _logger.debug("body rejected by JSON parser: %s", exc)
            return JSONResponse(
                _envelope("invalid-request", "body is not valid JSON"),
                status_code=400)
        if isinstance(batch, dict) and set(batch) - {
                "events", "origin", "artifact_declarations",
                "artifact_observations"}:
            # IngestRequest additionalProperties:false — the door's private
            # key (_raw_twins) is NOT a wire field (R-G). R10 (Task 6):
            # `artifact_declarations` IS a DECLARED wire field now (the
            # owner-signed additive optional key — openapi IngestRequest);
            # v0.0.19 Task 3 (wire door): `artifact_observations` joins
            # the DECLARED set (the capture layer's additive optional
            # key — openapi IngestRequest). The gate keeps its
            # strictness for truly unknown keys.
            # S1: the offending key NAMES are input — withheld from the
            # wire body, logged server-side only.
            _logger.debug("unknown top-level key(s): %s",
                          sorted(set(batch) - {
                              "events", "origin", "artifact_declarations",
                              "artifact_observations"}))
            return JSONResponse(
                _envelope("invalid-request",
                          "unknown top-level key(s) in the request body — "
                          "only 'events', 'origin', "
                          "'artifact_declarations' and "
                          "'artifact_observations' are defined "
                          "(names logged server-side)"),
                status_code=400)
        status, payload = await run_in_threadpool(
            lambda: ingest_events(store, batch, bus=bus))
        return JSONResponse(payload, status_code=status)

    # ---------------------------------------------------------- /api/v1/*

    @app.get("/api/v1/instance")
    def get_instance():
        return instance_info(store)

    @app.get("/api/v1/runs")
    def list_runs(request: Request):
        qp = request.query_params
        limit, err = _parse_int(qp.get("limit"), "limit", 1, 100, 25)
        if err:
            return err
        status = qp.get("status")
        if status is not None and status not in ("done", "failed", "running",
                                                 "unknown"):
            return _bad_param("status", "enum done|failed|running|unknown")
        cursor = qp.get("cursor")
        cur = None
        if cursor is not None:
            try:
                cur = decode_cursor(cursor)   # keyset, or legacy offset dict
            except Exception:
                return _bad_param("cursor", "opaque strings only")
        return list_runs_page(
            store,
            runtime=qp.get("runtime"),
            status=qp.get("status"),
            # v0.0.13 (Run Project Grouping, Task 2, additive): filter by
            # the run's DERIVED project (run_profile_bind → the bound
            # declaration's meta.project). Hand-validated like every
            # other face: a plain string passes (a value no run carries
            # answers an empty page — the plan Review Focus, never an
            # error); no hand-rolled rejection rules to drift.
            project=qp.get("project"),
            limit=limit, cursor=cur)

    @app.get("/api/v1/projects")
    def get_projects():
        # v0.0.13 (Run Project Grouping, Task 2, additive): the distinct
        # sorted project names of the BOUND runs (the UI dropdown's data
        # source). No query parameters — unknown params would be ignored
        # here exactly like /api/v1/instance (the roster pin governs).
        return list_projects(store)

    @app.get("/api/v1/runs/{run_id}")
    def get_run(run_id: str):
        if not run_exists(store, run_id):
            return JSONResponse(_envelope("run-not-found", run_id),
                                    status_code=404)
        return run_detail(store, run_id)

    @app.get("/api/v1/runs/{run_id}/events")
    def get_run_events(run_id: str, request: Request):
        after_seq, err = _parse_int(request.query_params.get("after_seq"),
                                    "after_seq", 0, 2**63 - 1, None)
        if err:
            return err
        limit, err = _parse_int(request.query_params.get("limit"), "limit",
                                1, 500, 500)
        if err:
            return err
        if not run_exists(store, run_id):
            return JSONResponse(_envelope("run-not-found", run_id),
                                    status_code=404)
        return run_events_page(store, run_id, after_seq=after_seq, limit=limit)

    @app.get("/api/v1/runs/{run_id}/workers/{worker_id}/artifacts")
    def get_worker_artifacts(run_id: str, worker_id: str):
        # v0.0.19 (worker/run artifacts, Task 5, additive): the WORKER's
        # artifact face — query-time derivation (argus/backend/
        # artifacts.py) over Task 4's side tables, filtered to the
        # events WITH trace.worker_id == worker_id (the EVIDENCE LAW:
        # attribution is the explicit trace fact, never an inference).
        # Unknown run -> 404 run-not-found (the standing run-route
        # discipline); a known run whose worker stated nothing answers
        # an honest empty files list (the absence law — the UI never
        # links there because the entry count is absent).
        if not run_exists(store, run_id):
            return JSONResponse(_envelope("run-not-found", run_id),
                                    status_code=404)
        return derive_artifacts(store, run_id, worker_id)

    @app.get("/api/v1/runs/{run_id}/artifacts")
    def get_run_artifacts(run_id: str):
        # v0.0.19 (Task 5, additive): the MAIN agent's artifact face —
        # the canonical events WITHOUT trace.worker_id (a fact the
        # source stated; a worker's files never surface here). Same
        # 404 discipline + absence law as the worker route.
        if not run_exists(store, run_id):
            return JSONResponse(_envelope("run-not-found", run_id),
                                    status_code=404)
        return derive_artifacts(store, run_id, None)

    @app.get("/api/v1/stats")
    def get_stats(request: Request):
        # v0.0.4 T3 contract amendment (OWNER approved 12/01, additive-only).
        # The endpoint accepts NO query parameters this version (design §3:
        # window filters are future) — hand-validated like every other face,
        # unknown params answer 400 invalid-request (names only on the wire,
        # S1 discipline).
        extra = sorted(set(request.query_params))
        if extra:
            return JSONResponse(
                _envelope("invalid-request",
                          "GET /api/v1/stats accepts no query parameters"
                          " — got: " + ", ".join(repr(n) for n in extra)),
                status_code=400)
        return stats_view(store)

    # ----------------------------------------------------------- the stream

    @app.get("/api/v1/stream")
    async def stream(request: Request):
        last_event_id = request.headers.get("last-event-id")

        async def frames():
            if (last_event_id is not None and not bus.contains(last_event_id)):
                # R-K fallback: ignorable SSE comment, no schema invented —
                # the client refetches the backlog via /events (see sse.py).
                yield ": reconnect-too-old\n\n"
            async for ev in bus.subscribe(last_event_id):
                if ev is RECONNECT_TOO_OLD:
                    # F1: this subscriber's bounded queue overflowed while it
                    # stalled — same honest signal as the resume fallback:
                    # ignorable comment, client refetches via /events.
                    yield ": reconnect-too-old\n\n"
                    continue
                data = json.dumps(ev, sort_keys=True, separators=(",", ":"),
                                default=json_bytes_default)
                yield f"id: {ev['event_id']}\ndata: {data}\n\n"

        return StreamingResponse(frames(), media_type="text/event-stream")

    return app


# ------------------------------------------------- deployment factory (CT1)

#: Repo-layout default for the built dashboard; tests monkeypatch this seam
#: (build_app calls web_dist() at request time through the closure below).
WEB_DIST = Path(__file__).resolve().parents[2] / "web" / "dist"

NOT_BUILT_NOTE = ("web not built — run `npm ci && npm run build` in web/ "
                  "(the JSON API surface is unaffected)")


def web_dist() -> Path:
    """Where the built dashboard lives. ARGUS_WEB_DIST overrides the repo-
    layout default (deployments with a different tree, e.g. docker where the
    package lands in site-packages); tests monkeypatch WEB_DIST directly."""
    env = os.environ.get("ARGUS_WEB_DIST")
    return Path(env) if env else WEB_DIST


def build_app() -> FastAPI:
    """Zero-arg uvicorn factory: `uvicorn argus.backend.app:build_app --factory`.

    ENV: ARGUS_DB (store path, default ~/.argus/argus.db, parents created);
    ARGUS_DATA (dir holding the declared profile TOMLs under profiles/ —
    read at query time by query._declared_profiles; defaulted to ~/.argus
    here). Assembles the
    SAME routes as create_app (one assembly function, ruling R-G spirit) and
    additionally serves web/dist from the same origin.
    """
    db_path = Path(os.environ.get("ARGUS_DB")
                   or (Path.home() / ".argus" / "argus.db")).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("ARGUS_DATA", str(Path.home() / ".argus"))
    store = Store(db_path)
    app = create_app(store)

    inner_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def _lifespan(_app: FastAPI):
        async with inner_lifespan(_app):
            yield
        store.close()              # deployments: release the sqlite handle

    app.router.lifespan_context = _lifespan
    _mount_web(app)
    return app


def _mount_web(app: FastAPI) -> None:
    """Serve the built dashboard from the API's own origin (blade 8: the
    blade-7 /tmp dist proxy dies with CT1). Registered AFTER every API route,
    so /api/v1/* and /ingest keep matching their own handlers first; the only
    API-surface overlap left is a GET on the POST-only /ingest, which is
    re-raised as 405 through the standard handler (zero behaviour change vs
    create_app) — a contract-missing api/* GET answers via the ErrorEnvelope.
    """
    built = web_dist().is_dir() and (web_dist() / "index.html").is_file()
    base = web_dist().resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    async def web(full_path: str):
        if full_path == "ingest":
            raise StarletteHTTPException(status_code=405)
        if full_path == "api" or full_path.startswith("api/"):
            return JSONResponse(_envelope("not-found", "no such route"),
                                status_code=404)
        if not built:
            return JSONResponse({"web": NOT_BUILT_NOTE})
        candidate = (base / full_path) if full_path else base / "index.html"
        try:
            candidate = candidate.resolve()
        except OSError:
            candidate = base  # unroutable path -> treated as missing below
        if candidate.is_dir():
            candidate = candidate / "index.html"
        if candidate.is_relative_to(base) and candidate.is_file():
            return FileResponse(candidate)
        return JSONResponse(_envelope("not-found",
                                      f"no such path: /{full_path}"),
                            status_code=404)

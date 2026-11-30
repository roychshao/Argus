"""create_app — the v0.0.3 standalone HTTP surface (blade 4/8, Task 5).

Routes == the pinned openapi roster (tests/test_contracts.py): POST /ingest,
GET /api/v1/instance, GET /api/v1/runs, GET /api/v1/runs/{run_id},
GET /api/v1/runs/{run_id}/events, GET /api/v1/stream, GET
/api/v1/runs/{run_id}/interpretation — nothing else is added (the Datasource
Registry is Dashboard-side state, integration-contract §3, hence no /import
endpoint: home imports stay CLI/importer-side and enter through the same
ingest door, ruling R-G).

Error discipline: 4xx/5xx is always an ErrorEnvelope (kickoff knife-2 pin) —
FastAPI's default 422 is re-mapped to 400 invalid-request, query params are
validated by hand for the same reason, and any unexpected exception answers
500 internal-error, never a bare traceback. Run lookups 404 with
error.code "run-not-found".

Lifespan binds the asyncio loop into the EventBus so threadpool route
handlers can publish from their worker threads (sse.py).
"""
import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from .ingest import MAX_BODY_BYTES, ingest_events
from .query import (decode_cursor, interpretation_view, instance_info,
                    list_runs_page, run_detail, run_events_page, run_exists)
from .sse import EventBus
from .storage import Store, json_bytes_default

__all__ = ["create_app"]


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

    app = FastAPI(title="Argus backend", version="0.0.3", lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store = store
    app.state.bus = bus

    @app.exception_handler(RequestValidationError)
    async def _validation(_req, exc):        # contract has no 422: 400
        return JSONResponse(_envelope("invalid-request", str(exc)),
                            status_code=400)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_req, exc):
        if exc.status_code == 404:
            return JSONResponse(_envelope("not-found", "no such route"),
                                  status_code=404)
        return JSONResponse(_envelope("internal-error", str(exc.detail)),
                            status_code=exc.status_code)

    @app.exception_handler(Exception)
    async def _crash(_req, exc):             # transport-level, retriable
        return JSONResponse(_envelope("internal-error", str(exc)),
                            status_code=500)

    # ------------------------------------------------------------- /ingest

    @app.post("/ingest")
    async def ingest(request: Request):
        body_bytes = await request.body()
        if len(body_bytes) > MAX_BODY_BYTES:  # wire-body cap, zero reads
            return JSONResponse(
                _envelope("batch-too-large",
                    "wire body exceeds the 4 MB batch cap — "
                    "split and resend"), status_code=413)
        try:
            batch = json.loads(body_bytes)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            return JSONResponse(
                _envelope("invalid-request", f"body is not JSON: {exc}"),
                status_code=400)
        if isinstance(batch, dict) and set(batch) - {"events", "origin"}:
            # IngestRequest additionalProperties:false — the door's private
            # keys (_raw_twins/_declared) are NOT wire fields (R-G).
            return JSONResponse(
                _envelope("invalid-request",
                          "unknown top-level key(s): "
                          f"{sorted(set(batch) - {'events', 'origin'})}"),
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
        offset = 0
        if cursor is not None:
            try:
                offset = decode_cursor(cursor)
            except Exception:
                return _bad_param("cursor", "opaque strings only")
        return list_runs_page(
            store,
            runtime=request.query_params.get("runtime"),
            methodology=request.query_params.get("methodology"),
            status=request.query_params.get("status"),
            limit=limit, offset=offset)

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

    @app.get("/api/v1/runs/{run_id}/interpretation")
    def get_run_interpretation(run_id: str):
        if not run_exists(store, run_id):
            return JSONResponse(_envelope("run-not-found", run_id),
                                    status_code=404)
        return interpretation_view(store, run_id)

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
                data = json.dumps(ev, sort_keys=True, separators=(",", ":"),
                                default=json_bytes_default)
                yield f"id: {ev['event_id']}\ndata: {data}\n\n"

        return StreamingResponse(frames(), media_type="text/event-stream")

    return app

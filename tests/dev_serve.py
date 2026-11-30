#!/usr/bin/env python3
"""DEV-ONLY harness server for the Argus dashboard tab (Task 6 verification).

Not shipped with the plugin. Boots Task 5's real `plugin_api.router` at
/api/plugins/argus, serves the product statics (dashboard/) at
/dashboard-plugins/argus/ exactly like the Hermes host would, and serves the
harness page (tests/harness/) at /harness/. Binds 127.0.0.1:0 and prints the
URL on stdout once listening (tests/test_frontend_render.py parses it).

HERMES_HOME selects the fixture home; unset -> builds a throwaway home from
fixtures/synthetic/superpowers_run/sessions.json via the shared conftest
real-format builder (family fixture also available by pointing HERMES_HOME at one).
"""

import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # so `import argus` works from any cwd


def _ensure_home() -> None:
    if os.environ.get("HERMES_HOME"):
        return
    sys.path.insert(0, str(ROOT / "tests"))
    import conftest

    sessions = json.loads(
        (ROOT / "fixtures" / "synthetic" / "superpowers_run" / "sessions.json")
        .read_text(encoding="utf-8")
    )
    home = conftest.make_real_format_home(Path(tempfile.mkdtemp()) / "h", sessions=sessions)
    os.environ["HERMES_HOME"] = str(home)


_ensure_home()

_spec = importlib.util.spec_from_file_location(
    "plugin_api", ROOT / "dashboard" / "plugin_api.py"
)
plugin_api = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(plugin_api)

import uvicorn  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

app = FastAPI(title="argus dev harness")
app.include_router(plugin_api.router, prefix="/api/plugins/argus")
app.mount(
    "/dashboard-plugins/argus",
    StaticFiles(directory=str(ROOT / "dashboard")),
    name="argus-statics",
)
app.mount("/harness", StaticFiles(directory=str(ROOT / "tests" / "harness"), html=True))

_server = None
_sock = None


def _announce() -> None:
    print(f"http://127.0.0.1:{_sock.getsockname()[1]}", flush=True)


@app.on_event("startup")
def _startup() -> None:
    _announce()


def main() -> int:
    global _server, _sock
    import socket

    _sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    _sock.bind(("127.0.0.1", 0))  # true port-0 bind; handed to uvicorn, no race
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    _server = uvicorn.Server(config)
    _server.run(sockets=[_sock])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

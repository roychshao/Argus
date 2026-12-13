"""Argus runtime collectors — one standalone plugin package per runtime.

Each subdirectory (``hermes/`` today; more runtimes land later as siblings)
is a self-contained Hermes native plugin: ``plugin.yaml`` + ``__init__``
exposing ``register(ctx)`` + stdlib-only modules that map that runtime's
observer hooks to Argus CanonicalEvents and POST them to the backend
``/ingest``. This top-level package is only a namespace marker — the
installable plugin is the runtime subdirectory you copy into
``~/.hermes/plugins/`` (see README → Installing a runtime collector).
"""
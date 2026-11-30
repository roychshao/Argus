"""Argus v0.0.2 structural interfaces (typing.Protocol, zero logic).

One place where the seams of the product are declared: runtime sources,
event normalizers, and methodology adapters.  Every Protocol here is
``@runtime_checkable`` and is satisfied STRUCTURALLY — the house idiom is
``isinstance(module, Protocol)``, so conforming implementations are plain
modules (argus.runtimes.hermes, argus.adapters.superpowers), not classes.
Adding a method to a Protocol therefore breaks the pin tests, not callers.

Concurrency note (v0.0.2 reality, stated so nobody discovers it as a bug):
an ArgusSource implementation must treat the module-level ``WARNINGS``
ledger as PROCESS-GLOBAL today — list_runs/get_run_detail clear and append
to one shared list.  Per-request warning ownership is a contracts/ docs
concern that lands later; do not assume warnings are scoped per call.

Type references are forward-looking contracts, not imports of behavior:
``RawEvent``/``CanonicalEvent`` come from Task 2's argus.events (dataclass
mirror of contracts/argus.openapi.yaml); ``Run`` from argus.trace.
"""

from pathlib import Path
from typing import Protocol, runtime_checkable

from .events import CanonicalEvent, RawEvent
from .trace import Run


@runtime_checkable
class ArgusSource(Protocol):
    """A runtime reader: neutral Runs from some agent's on-disk state.

    ``argus.runtimes.hermes`` (facaded as ``argus.sources``) is the only
    implementation in v0.0.2; the point of the seam is that the dashboard
    and adapters never import a runtime module directly.
    """

    runtime_id: str

    def list_runs(self, home: Path | None = None) -> list[Run]: ...

    def get_run_detail(self, home: Path | None = None,
                       session_id: str | None = None) -> Run: ...


@runtime_checkable
class CanonicalEventNormalizer(Protocol):
    """raw event -> canonical event, or None when nothing canonical maps.

    Contract only in v0.0.2 (the live path lands in v0.0.3): a None return
    means "no canonical twin", never a fabricated event — the iron laws of
    argus.events apply.
    """

    runtime_id: str

    def canonicalize(self, raw: RawEvent) -> CanonicalEvent | None: ...


@runtime_checkable
class MethodologyAdapter(Protocol):
    """A pure neutral-Run -> methodology-shaped-Run rewriter.

    Same pass-through discipline as argus.adapters.superpowers: a run that
    does not match returns the IDENTICAL object; adapters never do I/O.
    """

    methodology_id: str

    def classify(self, run: Run, children: dict | None = None) -> Run: ...

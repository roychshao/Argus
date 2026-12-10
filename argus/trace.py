"""Neutral trace model: pure dataclasses, no I/O.

Every later Argus layer (sources, parser, server, dashboard) consumes these
shapes; they must stay free of filesystem/sqlite/network access.
"""

import dataclasses
from dataclasses import dataclass, field
from typing import Literal


@dataclass
class ToolCall:
    name: str
    ok: bool | None      # v0.0.10.2 Knife-3 (H4): tri-state — None == the
                         # result existed but said NOTHING readable
                         # (absence, never a claim); True/False as before.
    ts: str | None = None
    # v0.0.1.1: first 200 chars of the call's JSON `arguments` string as
    # stored on the assistant row (verified real format) — methodology-
    # neutral context for adapters (skill markers live here). None = absent.
    args: str | None = None

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)


@dataclass
class Worker:
    session_id: str | None = None
    model: str | None = None
    goal: str | None = None
    summary: str | None = None
    tools: list[ToolCall] = field(default_factory=list)
    status: Literal["done", "failed", "running", "unknown"] = "unknown"
    # Real tool-call count BEFORE sources' max_tools_per_worker cap (plan
    # Review-Focus line 2: "caps tool rows at 500 with '+N more'").  -1 means
    # "not supplied" and resolves to len(tools) in __post_init__, so every
    # existing construction site keeps honest semantics untouched.
    tools_total: int = -1

    def __post_init__(self) -> None:
        if self.tools_total < 0:
            self.tools_total = len(self.tools)

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)


@dataclass
class Stage:
    name: str = ""
    kind: Literal["plan_task", "review", "gate", "other"] = "other"
    status: Literal["done", "failed", "running", "unknown"] = "unknown"
    started: str | None = None
    ended: str | None = None
    worker: Worker | None = None

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)


@dataclass
class Run:
    session_id: str
    title: str | None = None
    started: str | None = None
    # v0.0.10 M7 (DEBT.md pool 3): WIDENED from
    # Literal["superpowers", "unrecognized"] to the OPEN str space.
    # The Literal was a type-lock lie against the shipped contract:
    # ADR-0003 §1 declares the methodology value space OPEN, the wire
    # mirrors that openness verbatim (contracts/argus.openapi.yaml
    # RunSummary/RunDetail.methodology is `type: string`, NO enum —
    # verified at this tip, so the widening has ZERO wire impact and
    # needs no RE-PIN), and interpretation.py:217 already projects any
    # registered adapter id into this field at runtime (the dataclass
    # never validated, so the Literal only reddened a type checker the
    # repo does not run, while the second methodology id of P-091
    # would have forced an edit to this pure leaf). Boundary law:
    # validation of WHO may claim a name lives at the registration
    # doors (profiles/runtimes_registry, §19) — this model is pure
    # data and stays judgment-free (module top). "unrecognized" keeps
    # its meaning as the no-attribution default.
    methodology: str = "unrecognized"
    stages: list[Stage] = field(default_factory=list)

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)

    def summary_row(self) -> dict:
        statuses = [stage.status for stage in self.stages]
        if "failed" in statuses:
            status = "failed"
        elif "running" in statuses:
            status = "running"
        elif statuses and all(s == "done" for s in statuses):
            status = "done"
        else:
            status = "unknown"
        return {
            "session_id": self.session_id,
            "title": self.title,
            "started": self.started,
            "methodology": self.methodology,
            "stages_done": sum(1 for s in statuses if s == "done"),
            "stages_total": len(statuses),
            "status": status,
        }

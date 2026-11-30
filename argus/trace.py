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
    ok: bool
    ts: str | None = None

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
    methodology: Literal["superpowers", "unrecognized"] = "unrecognized"
    stages: list[Stage] = field(default_factory=list)

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)

    def summary_row(self) -> dict:
        statuses = [stage.status for stage in self.stages]
        if "failed" in statuses:
            status = "failed"
        elif "running" in statuses:
            status = "running"
        elif all(s == "done" for s in statuses):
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

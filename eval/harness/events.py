"""Harness structural event model."""
from __future__ import annotations
import json
import time
from dataclasses import dataclass, asdict, field
from enum import Enum
from typing import Any, Optional

class EventStage(Enum):
    GATE = "gate"
    LOCATE = "locate"
    GENERATE = "generate"
    VERIFY = "verify"
    PIPELINE = "pipeline"

class EventAction(Enum):
    START = "start"
    STEP = "step"
    END = "end"
    FALLBACK = "fallback"

@dataclass
class HarnessEvent:
    stage: str
    action: str
    timestamp: float
    data: dict = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @staticmethod
    def from_json(line: str) -> Optional["HarnessEvent"]:
        try:
            data = json.loads(line)
            return HarnessEvent(
                stage=data.get("stage", ""),
                action=data.get("action", ""),
                timestamp=data.get("timestamp", 0.0),
                data=data.get("data", {}),
            )
        except:
            return None

    @property
    def is_ok(self) -> bool:
        status = self.data.get("status")
        if isinstance(status, bool):
            return status
        if isinstance(status, str):
            return status.lower() in ("ok", "pass", "success")
        return False

    @property
    def is_fail(self) -> bool:
        status = self.data.get("status")
        if isinstance(status, bool):
            return not status
        if isinstance(status, str):
            return status.lower() in ("fail", "error", "failed")
        return False

    def __repr__(self) -> str:
        msg = "HarnessEvent(stage={}, action={})".format(self.stage, self.action)
        return msg

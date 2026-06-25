"""Harness event parser."""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO, Optional
from eval.harness.events import HarnessEvent

@dataclass
class ParseResult:
    events: list[HarnessEvent] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def gate_event(self) -> Optional[HarnessEvent]:
        for e in self.events:
            if e.stage == "gate": return e
        return None

    @property
    def locate_events(self) -> list[HarnessEvent]:
        return [e for e in self.events if e.stage == "locate"]

    @property
    def generate_events(self) -> list[HarnessEvent]:
        return [e for e in self.events if e.stage == "generate"]

    @property
    def verify_event(self) -> Optional[HarnessEvent]:
        for e in self.events:
            if e.stage == "verify": return e
        return None

    @property
    def pipeline_ok(self) -> Optional[bool]:
        for e in reversed(self.events):
            if e.stage == "pipeline": return e.is_ok
        return None

    @property
    def fallback_open(self) -> bool:
        for e in self.events:
            if e.stage == "pipeline" and e.data.get("reason") == "fallback_open":
                return True
        return False

def parse_events(source):
    if hasattr(source, "read"):
        text = source.read()
    else:
        text = str(source)
    events, errors = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line: continue
        if event := HarnessEvent.from_json(line):
            events.append(event)
        elif "{" in line:
            errors.append(f"Failed to parse: {line[:100]}")
    return ParseResult(events=events, errors=errors)

def parse_harness_steps_from_events(events):
    steps = []
    for e in events:
        step = {"step": e.stage, "status": "ok" if e.is_ok else "fail", "detail": str(e.data)}
        if e.stage == "gate":
            step["detail"] = f"intent_id={e.data.get("intent_id")} confidence={e.data.get("confidence")} route={e.data.get("route")}"
        elif e.stage == "locate" and e.action == "step":
            step["step"] = "locate"
            step["detail"] = f"[{e.data.get("index")}/{e.data.get("total")}] locate"
        steps.append(step)
    return steps

def smart_parse(source):
    from eval.harness.fallback_parser import parse_fallback
    result = parse_events(source)
    if len(result.events) < 3:
        fallback = parse_fallback(source)
        if len(fallback.events) > len(result.events):
            return fallback
    return result
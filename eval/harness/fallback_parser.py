"""Fallback parser using regex for backward compatibility."""
from __future__ import annotations
import re
from eval.harness.events import HarnessEvent
from eval.harness.parser import ParseResult

_GATE_LINE = re.compile(
    r"\[gate\]\s+intent_id=(\S+)\s+confidence=(\S+)\s+route=(\S+)", re.IGNORECASE)
_HARNESS_STEP = re.compile(
    r"\[harness\]\s+(\S+)\s+(\d+)/(\d+)\s+(ok|fail)", re.IGNORECASE)

def parse_fallback(source):
    if hasattr(source, "read"): text = source.read()
    else: text = str(source)
    events, errors = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line: continue
        if gate_match := _GATE_LINE.search(line):
            intent_id, confidence, route = gate_match.groups()
            events.append(HarnessEvent(
                stage="gate", action="end", timestamp=0.0,
                data={"intent_id": intent_id, "confidence": confidence,
                     "route": route, "status": "ok" if route == "harness_pipeline" else "fail"}))
        if step_match := _HARNESS_STEP.search(line):
            stage_name, index, total, status = step_match.groups()
            events.append(HarnessEvent(
                stage=stage_name.lower(), action="step", timestamp=0.0,
                data={"index": int(index), "total": int(total), "status": status.lower()}))
    return ParseResult(events=events, errors=errors)
"""Harness structured events for eval."""
from __future__ import annotations
import json
import sys
from typing import Any

EVENT_PREFIX = "[harness-event] "
EVENT_PREFIX_NEW = "[harness-event-json] "

def emit_harness_event(payload) -> None:
    print(EVENT_PREFIX + json.dumps(payload, ensure_ascii=False), file=sys.stderr, flush=True)

def emit_structured_event(event_type, data) -> None:
    payload = {"type": event_type, **data}
    print(EVENT_PREFIX_NEW + json.dumps(payload, ensure_ascii=False), file=sys.stderr, flush=True)

def parse_harness_events(text) -> list:
    events = []
    for line in (text or "").splitlines():
        if not line.startswith(EVENT_PREFIX) and not line.startswith(EVENT_PREFIX_NEW):
            continue
        try:
            payload = json.loads(line[len(EVENT_PREFIX):])
        except:
            try:
                payload = json.loads(line[len(EVENT_PREFIX_NEW):])
            except:
                continue
        if isinstance(payload, dict):
            events.append(payload)
    return events

def latest_harness_event(text, event_type):
    for event in reversed(parse_harness_events(text)):
        if event.get("type") == event_type:
            return event
    return None

def has_harness_event(text, event_type) -> bool:
    return latest_harness_event(text, event_type) is not None

def infer_node_failure_code(node_type, message):
    node = (node_type or "").lower()
    msg = message or ""
    if node == "generate":
        if "must return tool" in msg: return "generate_protocol"
        if "actual appear" in msg: return "generate_patch_match"
        if "approval" in msg: return "generate_governance"
    elif node == "locate":
        if "no valid source" in msg or "locate fail" in msg.lower(): return "locate_no_snippet"
    elif node == "verify":
        if "test" in msg: return "verify_lock_tests"
        if "pytest" in msg: return "verify_pytest"
        if "py_compile" in msg: return "verify_py_compile"
    return None

def failure_type_from_events(events) -> str | None:
    for event in reversed(events):
        event_type = event.get("type")
        if event_type == "fallback_open": return "fallback_open"
        if event_type == "node_fail":
            code = event.get("code")
            if isinstance(code, str) and code: return code
    return None
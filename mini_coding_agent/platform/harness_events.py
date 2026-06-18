"""Harness 结构化 stderr 事件（eval taxonomy 与 agent 共用，语言无关 code）。"""

from __future__ import annotations

import json
import sys
from typing import Any

EVENT_PREFIX = "[harness-event] "


def emit_harness_event(payload: dict[str, Any]) -> None:
    """写入单行 JSON 事件到 stderr（与人类可读日志并存）。"""
    print(EVENT_PREFIX + json.dumps(payload, ensure_ascii=False), file=sys.stderr, flush=True)


def parse_harness_events(text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for line in (text or "").splitlines():
        if not line.startswith(EVENT_PREFIX):
            continue
        try:
            payload = json.loads(line[len(EVENT_PREFIX) :])
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            events.append(payload)
    return events


def latest_harness_event(text: str, event_type: str) -> dict[str, Any] | None:
    for event in reversed(parse_harness_events(text)):
        if event.get("type") == event_type:
            return event
    return None


def has_harness_event(text: str, event_type: str) -> bool:
    return latest_harness_event(text, event_type) is not None


def infer_node_failure_code(node_type: str, message: str) -> str | None:
    """从节点失败 message 推断 failure_type code（emit 时调用，集中中文匹配）。"""
    node = (node_type or "").lower()
    msg = message or ""

    if node == "generate":
        if "须返回 tool" in msg:
            return "generate_protocol"
        if "old_text" in msg and "实际出现" in msg:
            return "generate_patch_match"
        if any(kw in msg for kw in ("治理", "checkpoint", "approval")) and "拒绝" in msg:
            return "generate_governance"
    elif node == "locate":
        if "无有效源码 snippet" in msg or "locate fail" in msg.lower():
            return "locate_no_snippet"
    elif node == "verify":
        if "测试文件" in msg or "测试目录" in msg or "禁止修改测试" in msg:
            return "verify_lock_tests"
        if "pytest" in msg:
            return "verify_pytest"
        if "py_compile" in msg:
            return "verify_py_compile"

    return None


def failure_type_from_events(events: list[dict[str, Any]]) -> str | None:
    """按文档优先级从结构化事件推断 failure_type（不含 gate/grading/exception）。"""
    for event in reversed(events):
        event_type = event.get("type")
        if event_type == "fallback_open":
            return "fallback_open"
        if event_type == "node_fail":
            code = event.get("code")
            if isinstance(code, str) and code:
                return code
    return None

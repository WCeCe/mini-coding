"""失败归因与 harness 日志解析。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from eval.harness.pipeline import count_generate_attempts
from eval.oracle.files import diff_changed_files
from mini_coding_agent.platform.harness_events import (
    EVENT_PREFIX,
    failure_type_from_events,
    has_harness_event,
    latest_harness_event,
    parse_harness_events,
)

_HARNESS_STEP = re.compile(
    r"\[harness\]\s+\S+\s+\d+/\d+\s+(\w+)\s+(ok|fail)",
    re.IGNORECASE,
)
_GATE_LINE = re.compile(
    r"\[gate\]\s+intent_id=(\S+)\s+confidence=(\S+)\s+route=(\S+)",
)

FAILURE_TYPE_FIX_HINTS: dict[str, str] = {
    "gate_low": "mini_coding_agent/modes/graph/gate.py",
    "gate_wrong_intent": "mini_coding_agent/modes/graph/gate.py",
    "locate_no_snippet": "mini_coding_agent/modes/graph/nodes/locate.py",
    "locate_wrong_file": "mini_coding_agent/modes/graph/nodes/locate.py",
    "generate_protocol": "mini_coding_agent/platform/protocol.py",
    "generate_patch_match": "mini_coding_agent/modes/graph/nodes/generate.py",
    "generate_governance": "mini_coding_agent/platform/governance.py",
    "verify_lock_tests": "mini_coding_agent/platform/test_lock.py",
    "fallback_open": "mini_coding_agent/modes/graph/runner.py + 上游节点",
    "verify_py_compile": "nodes/generate.py / nodes/verify.py",
    "verify_pytest": "nodes/generate.py / nodes/verify.py",
    "expect_files": "任务设计 / generate",
    "exception": "调用栈",
}


def parse_harness_steps(stderr: str) -> list[dict]:
    steps: list[dict] = []
    for line in (stderr or "").splitlines():
        gate = _GATE_LINE.search(line)
        if gate:
            steps.append(
                {
                    "step": "gate",
                    "status": "ok" if gate.group(3) == "harness_pipeline" else "fail",
                    "detail": (
                        f"intent_id={gate.group(1)} "
                        f"confidence={gate.group(2)} route={gate.group(3)}"
                    ),
                },
            )
            continue
        match = _HARNESS_STEP.search(line)
        if match:
            steps.append(
                {
                    "step": match.group(1).lower(),
                    "status": match.group(2).lower(),
                    "detail": line.strip(),
                },
            )
    return steps


def build_observability(agent: Any, stderr: str) -> dict:
    session = agent.session
    trace = session.get("harness_trace")
    events = parse_harness_events(stderr)
    return {
        "gate": session.get("last_gate"),
        "last_verify": session.get("last_verify"),
        "harness_last_node": session.get("harness_last_node"),
        "files_touched": list(session.get("last_files_touched") or []),
        "open_fallback": has_harness_event(stderr, "fallback_open") or "降级 open" in (stderr or ""),
        "generate_attempts": count_generate_attempts(stderr),
        "stage_trace": list(trace) if isinstance(trace, list) else [],
        "harness_events": events,
    }


def compute_passed(
    outcome_ok: bool,
    pipeline_ok: bool | None,
    open_fallback: bool,
    *,
    strict_pipeline: bool = False,
) -> bool:
    if open_fallback:
        return False
    if strict_pipeline and pipeline_ok is not None:
        return outcome_ok and pipeline_ok
    return outcome_ok


def infer_failure_type(
    session: dict,
    stderr: str,
    grading_err: str | None,
    task: dict,
    *,
    outcome_ok: bool = False,
    pipeline_ok: bool | None = None,
    workspace: Path | None = None,
    exception_occurred: bool = False,
) -> str:
    if exception_occurred:
        return "exception"

    gate = session.get("last_gate") or {}
    arch = task.get("architecture") or {}
    arch_gate = arch.get("gate")
    text = stderr or ""
    events = parse_harness_events(text)

    if arch_gate:
        if gate.get("route") == "open" or gate.get("confidence") == "low":
            return "gate_low"
        if arch_gate.get("intent_id") and gate.get("intent_id") != arch_gate["intent_id"]:
            return "gate_wrong_intent"
    elif "route=open" in text and "fix_bug" in str(task.get("message", "")):
        return "gate_low"

    if has_harness_event(text, "fallback_open") or "降级 open" in text:
        return "fallback_open"

    if grading_err:
        if "内容与期望不符" in grading_err or "缺少期望文件" in grading_err:
            return "expect_files"
        if "测试文件" in grading_err or "测试目录" in grading_err or "禁止修改测试" in grading_err:
            return "verify_lock_tests"
        if "pytest" in grading_err:
            return "verify_pytest"
        if "py_compile" in grading_err:
            return "verify_py_compile"

    event_type = failure_type_from_events(events)
    if event_type:
        return event_type

    legacy_text = _stderr_without_events(text)
    if "generate 须返回 tool" in legacy_text:
        return "generate_protocol"
    if "old_text 恰好出现" in legacy_text and "实际出现 0" in legacy_text:
        return "generate_patch_match"
    if "old_text 恰好出现" in legacy_text and re.search(r"实际出现 [2-9]", legacy_text):
        return "generate_patch_match"
    if any(kw in legacy_text for kw in ("治理", "checkpoint", "approval")) and "拒绝" in legacy_text:
        return "generate_governance"
    if "locate：无有效源码 snippet" in legacy_text or "locate fail" in legacy_text:
        return "locate_no_snippet"
    if "verify fail" in legacy_text and "pytest" in legacy_text:
        return "verify_pytest"
    if "verify fail" in legacy_text and "py_compile" in legacy_text:
        return "verify_py_compile"

    if arch.get("must_modify") and workspace is not None:
        changed = diff_changed_files(workspace, task.get("setup_files") or {})
        if not all(f in changed for f in arch["must_modify"]):
            return "locate_wrong_file"

    if outcome_ok and pipeline_ok:
        return "pipeline_ok"
    if outcome_ok:
        return "outcome_ok"

    return "unknown"


def open_fallback_blocks_pass(answer: str, open_fallback: bool) -> bool:
    """降级 open 且回答未声明修复成功 → 视为未通过。"""
    return open_fallback and not (answer and "已修复并通过验证" in answer)


def pipeline_failure_reported(stderr: str, answer: str) -> bool:
    return has_harness_event(stderr, "pipeline_fail") or answer.startswith("流水线失败：")


@dataclass
class FailureOutcome:
    """跑题结束后的失败归因与通过判定（单一出口）。"""

    failure_type: str | None
    failure_step: str | None
    reason: str | None
    extra_steps: list[dict] = field(default_factory=list)
    passed: bool = False


def resolve_failure_outcome(
    *,
    session: dict,
    stderr: str,
    task: dict,
    root: Path,
    grading_err: str | None,
    step_hint: str | None,
    outcome_ok: bool,
    pipeline_ok: bool | None,
    open_fallback: bool,
    answer: str,
    exception_occurred: bool,
    exception_msg: str | None,
    strict_pipeline: bool,
) -> FailureOutcome:
    """按固定优先级汇总 failure_type / step / reason / steps / passed。"""
    failure_type = infer_failure_type(
        session,
        stderr,
        grading_err,
        task,
        outcome_ok=outcome_ok,
        pipeline_ok=pipeline_ok,
        workspace=root,
        exception_occurred=exception_occurred,
    )

    extra_steps: list[dict] = []
    failure_step: str | None
    reason: str | None

    if exception_occurred:
        failure_step = "exception"
        reason = exception_msg
        extra_steps.append(
            {"step": "exception", "status": "fail", "detail": exception_msg or ""},
        )
    elif grading_err:
        failure_step = step_hint or infer_failure_step(stderr, expect_error=grading_err)
        reason = grading_err
        extra_steps.append(
            {"step": failure_step, "status": "fail", "detail": grading_err[:300]},
        )
    elif open_fallback_blocks_pass(answer, open_fallback):
        failure_step = infer_failure_step(stderr)
        reason = f"流水线降级 open；回答：{answer[:200]}"
        extra_steps.append({"step": failure_step, "status": "fail", "detail": reason})
    elif pipeline_failure_reported(stderr, answer):
        failure_step = infer_failure_step(stderr) or "pipeline"
        reason = answer if answer.startswith("流水线失败：") else (
            latest_harness_event(stderr, "pipeline_fail") or {}
        ).get("reason", answer)
        if not answer.startswith("流水线失败："):
            reason = f"流水线失败：{reason}"
        extra_steps.append(
            {"step": failure_step, "status": "fail", "detail": str(reason)[:300]},
        )
    else:
        failure_step = None
        reason = None
        if outcome_ok:
            extra_steps.append({"step": "post_check", "status": "ok", "detail": "终判通过"})

    passed = compute_passed(
        outcome_ok,
        pipeline_ok,
        open_fallback_blocks_pass(answer, open_fallback),
        strict_pipeline=strict_pipeline,
    )

    return FailureOutcome(
        failure_type=failure_type,
        failure_step=failure_step,
        reason=reason,
        extra_steps=extra_steps,
        passed=passed,
    )


def _stderr_without_events(text: str) -> str:
    """去掉结构化事件行，避免 JSON 字段触发中文/关键词误判。"""
    return "\n".join(
        line for line in (text or "").splitlines() if not line.startswith(EVENT_PREFIX)
    )


def infer_failure_step(stderr: str, *, expect_error: str | None = None) -> str:
    if expect_error:
        if "内容与期望不符" in expect_error or "缺少期望文件" in expect_error:
            return "expect_files"
        if "测试文件" in expect_error or "测试目录" in expect_error or "禁止修改测试" in expect_error:
            return "lock_tests"
        if "py_compile" in expect_error or "pytest" in expect_error:
            return "verify"
        return "post_check"

    text = _stderr_without_events(stderr)
    if "confidence=low" in text or "[gate]" in text and "route=open" in text:
        return "gate"
    if "locate fail" in text or "1/3 locate" in text:
        return "locate"
    if "generate 须返回 tool" in text or "generate 仅允许" in text:
        return "generate"
    if "verify fail" in text or " verify fail" in text or "/3 verify" in text:
        return "verify"
    if "py_compile 失败" in text:
        return "verify"
    if has_harness_event(stderr, "pipeline_fail") or "流水线失败" in text or "降级 open" in text:
        return "pipeline"
    return "unknown"

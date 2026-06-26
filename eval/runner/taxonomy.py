"""失败类型推断：日志解析和归因。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


FAILURE_TYPE_FIX_HINTS: dict[str, str] = {
    "gate_low": "Gate 路由问题 - 检查 intent 识别",
    "verify_pytest": "pytest 失败 - 检查代码修复是否正确",
    "verify_lock_tests": "测试文件被修改 - 不应修改 tests/",
    "exception": "执行异常 - 检查代码错误",
}


def parse_harness_steps(stderr: str) -> list[dict]:
    """解析 harness 执行步骤。"""
    steps: list[dict] = []
    for line in (stderr or "").splitlines():
        if "[harness]" in line.lower():
            parts = line.split()
            if len(parts) >= 4:
                steps.append({
                    "step": parts[2] if len(parts) > 2 else "unknown",
                    "status": "ok" if "ok" in line.lower() else "fail",
                    "detail": line.strip(),
                })
    return steps


def build_observability(agent, stderr: str) -> dict:
    """构建可观测性数据。"""
    session = agent.session
    return {
        "gate": session.get("last_gate"),
        "last_verify": session.get("last_verify"),
        "files_touched": list(session.get("last_files_touched") or []),
        "open_fallback": "降级 open" in (stderr or ""),
    }


def compute_passed(
    outcome_ok: bool,
    pipeline_ok: bool | None,
    open_fallback: bool,
    *,
    strict_pipeline: bool = False,
) -> bool:
    """计算是否通过。"""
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
    """从日志推断失败类型。"""
    if exception_occurred:
        return "exception"

    if grading_err:
        if "测试文件" in grading_err or "lock_tests" in grading_err:
            return "verify_lock_tests"
        if "pytest" in grading_err:
            return "verify_pytest"

    gate = session.get("last_gate") or {}
    if gate.get("route") == "open" or gate.get("confidence") == "low":
        return "gate_low"

    if "降级 open" in (stderr or ""):
        return "fallback_open"

    if outcome_ok:
        return "outcome_ok"

    return "unknown"


def open_fallback_blocks_pass(answer: str, open_fallback: bool) -> bool:
    """降级 open 且返回未声明修复成功 -> 视为未通过。"""
    return open_fallback and not (answer and "已修复并通过验证" in answer)


@dataclass
class FailureOutcome:
    """失败归因结果。"""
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
    """归因失败类型并确定是否通过。"""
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
        extra_steps.append({"step": "exception", "status": "fail", "detail": exception_msg or ""})
    elif grading_err:
        failure_step = step_hint or "verify"
        reason = grading_err
        extra_steps.append({"step": failure_step, "status": "fail", "detail": grading_err[:300]})
    elif open_fallback_blocks_pass(answer, open_fallback):
        failure_step = "gate"
        reason = f"流水线降级 open"
        extra_steps.append({"step": failure_step, "status": "fail", "detail": reason})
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


def infer_failure_step(stderr: str, *, expect_error: str | None = None) -> str:
    """从 stderr 推断失败发生在哪一步。"""
    if expect_error:
        if "测试文件" in expect_error or "lock_tests" in expect_error:
            return "lock_tests"
        if "pytest" in expect_error:
            return "verify"
        return "post_check"

    if "locate fail" in (stderr or "").lower():
        return "locate"
    if "generate" in (stderr or "").lower():
        return "generate"
    if "verify" in (stderr or "").lower():
        return "verify"
    if "降级 open" in (stderr or ""):
        return "gate"
    return "unknown"
"""任务结果终结器。"""

from __future__ import annotations

import time

from eval.catalog.schema import resolve_task_grading
from eval.oracle.gap_detector import detect_gaps
from eval.oracle.grading import grading_error
from eval.runner.taxonomy import (
    build_observability,
    parse_harness_steps,
    resolve_failure_outcome,
)
from eval.runner.types import TaskResult


def finalize_task_result(
    *,
    task: dict,
    task_id: str,
    agent,
    root,
    stderr_text: str,
    answer: str,
    t0: float,
    exception_occurred: bool = False,
    exception_msg: str | None = None,
    strict_pipeline: bool = False,
) -> TaskResult:
    """
    收集所有评估结果，生成 TaskResult。
    
    流程：
    1. 解析 harness 步骤
    2. Oracle 终判
    3. Gap 检测
    4. 失败归因
    """
    # 解析步骤和可观测数据
    steps = parse_harness_steps(stderr_text)
    observability = build_observability(agent, stderr_text)
    open_fallback = observability.get("open_fallback", False)

    # Oracle 终判
    grading_err: str | None = None
    step_hint: str | None = None
    if not exception_occurred:
        grading_err, step_hint = grading_error(root, task)
    
    outcome_ok = grading_err is None and not exception_occurred

    # Pipeline 契约（如果有 architecture）
    pipeline_ok: bool | None = None
    if task.get("architecture") and not exception_occurred:
        # 简化版：不检查契约，只检查 outcome_ok
        pipeline_ok = outcome_ok

    # Gap 检测
    gap_result = detect_gaps(
        task=task,
        session=agent.session,
        stderr=stderr_text,
        root=root,
        outcome_ok=outcome_ok,
        pipeline_ok=pipeline_ok,
    )

    # 失败归因
    outcome = resolve_failure_outcome(
        session=agent.session,
        stderr=stderr_text,
        task=task,
        root=root,
        grading_err=grading_err,
        step_hint=step_hint,
        outcome_ok=outcome_ok,
        pipeline_ok=pipeline_ok,
        open_fallback=open_fallback,
        answer=answer,
        exception_occurred=exception_occurred,
        exception_msg=exception_msg,
        strict_pipeline=strict_pipeline,
    )
    steps.extend(outcome.extra_steps)

    # Gap 合并到 observability
    if gap_result.gap_types:
        observability = {**observability, "gap_types": gap_result.gap_types}

    return TaskResult(
        task_id=task_id,
        passed=outcome.passed,
        pipeline_ok=pipeline_ok,
        outcome_ok=outcome_ok,
        failure_type=outcome.failure_type,
        observability=observability,
        gap_types=gap_result.gap_types,
        failure_step=outcome.failure_step,
        reason=outcome.reason,
        elapsed_ms=(time.perf_counter() - t0) * 1000,
        harness_stderr=stderr_text,
        steps=steps,
        tier=task.get("tier"),
        grading=resolve_task_grading(task),
    )
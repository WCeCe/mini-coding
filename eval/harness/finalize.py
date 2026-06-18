"""跑题结束后汇总 TaskResult（pipeline / live 共用）。"""

from __future__ import annotations

import time
from pathlib import Path

from eval.catalog.schema import resolve_task_grading
from eval.harness.pipeline import assert_pipeline_contract, node_outputs_from_session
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
    root: Path,
    stderr_text: str,
    answer: str,
    t0: float,
    exception_occurred: bool = False,
    exception_msg: str | None = None,
    strict_pipeline: bool = False,
) -> TaskResult:
    steps = parse_harness_steps(stderr_text)
    observability = build_observability(agent, stderr_text)
    open_fallback = observability.get("open_fallback", False)

    grading_err: str | None = None
    step_hint: str | None = None
    if not exception_occurred:
        grading_err, step_hint = grading_error(root, task)
    outcome_ok = grading_err is None and not exception_occurred
    arch = task.get("architecture") or {}
    if arch.get("expect_outcome_ok") is False:
        outcome_ok = False

    pipeline_ok: bool | None = None
    if task.get("architecture") and not exception_occurred:
        contract = assert_pipeline_contract(
            task,
            agent,
            stderr_text,
            root,
            node_outputs=node_outputs_from_session(agent.session),
        )
        pipeline_ok = contract.pipeline_ok

    gap_result = detect_gaps(
        task=task,
        session=agent.session,
        stderr=stderr_text,
        root=root,
        node_outputs=node_outputs_from_session(agent.session),
        outcome_ok=outcome_ok,
        pipeline_ok=pipeline_ok,
    )
    if gap_result.gap_types:
        observability = {**observability, "gap_types": gap_result.gap_types}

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

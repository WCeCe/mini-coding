"""Task result finalization with Phase 9 structured events."""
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

# Phase 9: Import smart_parse for structured events
try:
    from eval.harness.parser import smart_parse, parse_harness_steps_from_events
    HAS_STRUCTURED_EVENTS = True
except ImportError:
    HAS_STRUCTURED_EVENTS = False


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
    # Phase 9: Try to use structured events first
    if HAS_STRUCTURED_EVENTS and stderr_text:
        parse_result = smart_parse(stderr_text)
        if parse_result.events:
            steps = parse_harness_steps_from_events(parse_result.events)
            observability = build_observability(agent, stderr_text)
            observability["events"] = [e.to_json() for e in parse_result.events]
            observability["parse_errors"] = parse_result.errors
            if parse_result.pipeline_ok is not None:
                observability["pipeline_ok_from_events"] = parse_result.pipeline_ok
            if parse_result.fallback_open:
                observability["fallback_open"] = True
        else:
            steps = parse_harness_steps(stderr_text)
            observability = build_observability(agent, stderr_text)
    else:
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

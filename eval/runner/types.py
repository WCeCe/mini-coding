"""Eval 跑题结果类型。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

TASK_RESULT_SCHEMA = "eval.task_result"
TASK_RESULT_SCHEMA_VERSION = 1

REPORT_SCHEMA = "eval.report"
REPORT_SCHEMA_VERSION = 1


@dataclass
class TaskResult:
    task_id: str
    passed: bool
    pipeline_ok: bool | None = None
    outcome_ok: bool = False
    failure_type: str | None = None
    observability: dict = field(default_factory=dict)
    gap_types: list[str] = field(default_factory=list)
    failure_step: str | None = None
    reason: str | None = None
    elapsed_ms: float = 0.0
    harness_stderr: str = field(default="", repr=False)
    steps: list[dict] = field(default_factory=list)
    tier: str | None = None
    grading: str | None = None


@dataclass
class TaskRun:
    """单次跑题完整产物（pipeline / live 统一返回）。"""

    task_result: TaskResult
    root: Path
    agent: object
    stderr: str
    answer: str = ""


def task_result_to_dict(result: TaskResult) -> dict:
    return {
        "schema": TASK_RESULT_SCHEMA,
        "schema_version": TASK_RESULT_SCHEMA_VERSION,
        "task_id": result.task_id,
        "passed": result.passed,
        "pipeline_ok": result.pipeline_ok,
        "outcome_ok": result.outcome_ok,
        "failure_type": result.failure_type,
        "observability": result.observability,
        "gap_types": result.gap_types,
        "failure_step": result.failure_step,
        "reason": result.reason,
        "elapsed_ms": round(result.elapsed_ms, 1),
        "steps": result.steps,
        "tier": result.tier,
        "grading": result.grading,
    }


def report_envelope(*, summary: dict, tasks: list[dict]) -> dict:
    """JSON 报告 / 基线文件的顶层 envelope（含 schema 版本）。"""
    return {
        "schema": REPORT_SCHEMA,
        "schema_version": REPORT_SCHEMA_VERSION,
        "summary": summary,
        "tasks": tasks,
    }

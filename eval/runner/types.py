"""TaskResult 类型定义。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TaskResult:
    """单个任务的评估结果。"""
    task_id: str
    passed: bool                          # 是否通过
    pipeline_ok: bool | None = None      # pipeline 是否成功
    outcome_ok: bool = False              # 结果是否正确
    failure_type: str | None = None       # 失败类型
    observability: dict = field(default_factory=dict)  # 可观测数据
    gap_types: list[str] = field(default_factory=list) # 架构 gap
    failure_step: str | None = None       # 失败步骤
    reason: str | None = None            # 失败原因
    elapsed_ms: float = 0.0             # 耗时
    harness_stderr: str = ""             # harness 输出
    steps: list[dict] = field(default_factory=list)  # 执行步骤
    tier: str | None = None             # 难度等级
    grading: str | None = None           # grading 方式


@dataclass
class TaskRun:
    """单次任务运行。"""
    task_result: TaskResult
    root: object                        # 工作区路径
    agent: object                       # Agent 实例
    stderr: str                         # stderr 输出
    answer: str = ""                    # Agent 回答


def task_result_to_dict(result: TaskResult) -> dict:
    """TaskResult 转 dict。"""
    return {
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
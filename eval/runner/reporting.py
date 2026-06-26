"""评估报告生成器。"""

from __future__ import annotations

import json

from eval.runner.types import TaskResult


def format_report_markdown(results: list[TaskResult]) -> str:
    """生成 Markdown 格式报告。"""
    lines = [
        "# Eval 报告",
        "",
        "| 任务 | 结果 | failure_type | 失败步骤 | 耗时(ms) |",
        "|------|------|--------------|----------|----------|",
    ]
    
    for r in results:
        status = "pass" if r.passed else "fail"
        ft = r.failure_type or ""
        step = r.failure_step or ""
        lines.append(f"| {r.task_id} | {status} | {ft} | {step} | {r.elapsed_ms:.0f} |")
    
    # 统计
    passed = sum(1 for r in results if r.passed)
    lines.extend(["", f"**通过：{passed}/{len(results)}**"])
    
    return "\n".join(lines) + "\n"


def format_report_json(results: list[TaskResult]) -> str:
    """生成 JSON 格式报告。"""
    payload = {
        "summary": {
            "passed": sum(1 for r in results if r.passed),
            "total": len(results),
        },
        "tasks": [task_result_to_dict(r) for r in results],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def format_report_csv(results: list[TaskResult]) -> str:
    """生成 CSV 格式报告。"""
    lines = ["task_id,passed,failure_step,reason,elapsed_ms"]
    for r in results:
        reason = (r.reason or "").replace('"', '""')
        lines.append(f'{r.task_id},{r.passed},{r.failure_step or ""},"{reason}",{r.elapsed_ms:.0f}')
    return "\n".join(lines) + "\n"


def task_result_to_dict(result: TaskResult) -> dict:
    """TaskResult 转 dict。"""
    return {
        "task_id": result.task_id,
        "passed": result.passed,
        "failure_type": result.failure_type,
        "failure_step": result.failure_step,
        "reason": result.reason,
        "elapsed_ms": round(result.elapsed_ms, 1),
    }
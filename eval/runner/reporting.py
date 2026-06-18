"""Live eval 报告与基线。"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from eval.runner.taxonomy import FAILURE_TYPE_FIX_HINTS
from eval.runner.types import REPORT_SCHEMA, TaskResult, report_envelope, task_result_to_dict


def save_baseline(path: Path, results: list[TaskResult], *, model: str, mode: str = "live") -> None:
    payload = report_envelope(
        summary={
            "passed": sum(1 for r in results if r.passed),
            "total": len(results),
        },
        tasks=[task_result_to_dict(r) for r in results],
    )
    payload["saved_at"] = datetime.now(timezone.utc).isoformat()
    payload["mode"] = mode
    payload["model"] = model
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_baseline(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "tasks" not in data:
        raise ValueError(f"基线格式无效：{path}")
    if data.get("schema") and data.get("schema") != REPORT_SCHEMA:
        raise ValueError(f"基线 schema 不支持：{data.get('schema')!r}")
    return data


def format_compare_report(current: list[TaskResult], baseline_path: Path) -> str:
    baseline = load_baseline(baseline_path)
    base_by_id = {t["task_id"]: t for t in baseline.get("tasks", [])}
    cur_by_id = {r.task_id: r for r in current}

    new_fail: list[str] = []
    recovered: list[str] = []
    still_fail: list[str] = []
    new_tasks: list[str] = []
    removed: list[str] = []

    for tid, cur in cur_by_id.items():
        base = base_by_id.get(tid)
        if base is None:
            new_tasks.append(tid)
            continue
        if base.get("passed") and not cur.passed:
            new_fail.append(tid)
        elif not base.get("passed") and cur.passed:
            recovered.append(tid)
        elif not base.get("passed") and not cur.passed:
            still_fail.append(tid)

    for tid in base_by_id:
        if tid not in cur_by_id:
            removed.append(tid)

    lines = [
        "# Eval 基线对比",
        "",
        f"**基线文件**：`{baseline_path}`",
        f"**基线时间**：{baseline.get('saved_at', '—')}",
        f"**基线模型**：{baseline.get('model', '—')}",
        f"**基线通过率**：{baseline.get('summary', {}).get('passed', '?')}"
        f"/{baseline.get('summary', {}).get('total', '?')}",
        f"**当前通过率**：{sum(1 for r in current if r.passed)}/{len(current)}",
        "",
    ]
    if new_fail:
        lines.extend(["## 新增失败（回归）", ""] + [f"- `{t}`" for t in new_fail] + [""])
    if recovered:
        lines.extend(["## 恢复通过", ""] + [f"- `{t}`" for t in recovered] + [""])
    if still_fail:
        lines.extend(["## 仍失败", ""] + [f"- `{t}`" for t in still_fail] + [""])
    if new_tasks:
        lines.extend(["## 基线中无（新任务）", ""] + [f"- `{t}`" for t in new_tasks] + [""])
    if removed:
        lines.extend(["## 当前未跑（基线有）", ""] + [f"- `{t}`" for t in removed] + [""])
    if not any((new_fail, recovered, still_fail, new_tasks, removed)):
        lines.append("**无差异**（任务集与通过情况一致）。")
    return "\n".join(lines) + "\n"


def _stderr_excerpt(stderr: str, limit: int = 600) -> str:
    text = (stderr or "").strip()
    if len(text) <= limit:
        return text
    return text[-limit:]


def _aggregate_failure_types(results: list[TaskResult]) -> dict[str, list[str]]:
    agg: dict[str, list[str]] = {}
    for r in results:
        ft = r.failure_type
        if not ft or ft in ("pipeline_ok", "outcome_ok"):
            continue
        agg.setdefault(ft, []).append(r.task_id)
    return agg


def _format_fix_suggestions(agg: dict[str, list[str]]) -> list[str]:
    ranked = sorted(agg.items(), key=lambda x: len(x[1]), reverse=True)
    lines: list[str] = []
    for i, (ft, tasks) in enumerate(ranked[:5], start=1):
        hint = FAILURE_TYPE_FIX_HINTS.get(ft, "补 taxonomy / 日志")
        lines.append(f"{i}. `{hint}` — {len(tasks)} 条 {ft}")
    return lines


def _stage_trace_markdown(trace: list[dict]) -> list[str]:
    if not trace:
        return []
    lines = ["", "## 阶段追踪（input / output）", ""]
    for entry in trace:
        stage = entry.get("stage", "?")
        lines.append(f"### {stage}")
        if entry.get("meta"):
            lines.append(f"- meta: `{json.dumps(entry['meta'], ensure_ascii=False)}`")
        inp = entry.get("input")
        if inp is not None:
            lines.extend(["", "**input**", "```", json.dumps(inp, ensure_ascii=False, indent=2), "```"])
        out = entry.get("output")
        if out is not None:
            lines.extend(["", "**output**", "```", json.dumps(out, ensure_ascii=False, indent=2), "```"])
        lines.append("")
    return lines


def format_report_markdown(results: list[TaskResult]) -> str:
    lines = [
        "# Eval 报告",
        "",
        "| 任务 | 结果 | failure_type | 失败环节 | 原因 | 耗时(ms) |",
        "|------|------|--------------|----------|------|----------|",
    ]
    for r in results:
        status = "pass" if r.passed else "fail"
        step = r.failure_step or "—"
        ft = r.failure_type or "—"
        reason = (r.reason or "—").replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {r.task_id} | {status} | {ft} | {step} | {reason} | {r.elapsed_ms:.0f} |")

    passed = sum(1 for r in results if r.passed)
    outcome_ok_count = sum(1 for r in results if r.outcome_ok)
    contract_results = [r for r in results if r.pipeline_ok is not None]
    pipeline_ok_count = sum(1 for r in contract_results if r.pipeline_ok)
    lines.extend(
        [
            "",
            "## Summary",
            "",
            "| 指标 | 值 |",
            "|------|-----|",
            f"| passed | {passed}/{len(results)} |",
            f"| outcome_ok | {outcome_ok_count}/{len(results)} |",
        ],
    )
    if contract_results:
        lines.append(f"| pipeline_ok（有契约任务） | {pipeline_ok_count}/{len(contract_results)} |")

    failed = [r for r in results if not r.passed]
    if failed:
        lines.extend(["", "## 分步结果（失败任务）", ""])
        for r in failed:
            if r.steps:
                step_text = " → ".join(f"{s['step']}:{s['status']}" for s in r.steps)
                lines.append(f"- **{r.task_id}**：{step_text}")
            elif r.harness_stderr:
                excerpt = _stderr_excerpt(r.harness_stderr).replace("\n", " ")
                lines.append(f"- **{r.task_id}**（{r.failure_step}）：`{excerpt[:400]}`")

    agg = _aggregate_failure_types(results)
    if agg:
        lines.extend(["", "## 架构痛点聚合（failure_type）", ""])
        lines.append("| failure_type | 数量 | 任务 |")
        lines.append("|--------------|------|------|")
        for ft, tasks in sorted(agg.items(), key=lambda x: len(x[1]), reverse=True):
            task_list = ", ".join(f"`{t}`" for t in tasks)
            lines.append(f"| {ft} | {len(tasks)} | {task_list} |")
        suggestions = _format_fix_suggestions(agg)
        if suggestions:
            lines.extend(["", "## 建议优先改动", ""] + suggestions)

    for r in results:
        trace = (r.observability or {}).get("stage_trace") or []
        if trace:
            lines.append(f"\n---\n\n## 任务 `{r.task_id}` 阶段追踪")
            lines.extend(_stage_trace_markdown(trace)[3:])

    return "\n".join(lines) + "\n"


def format_report_json(results: list[TaskResult]) -> str:
    contract_results = [r for r in results if r.pipeline_ok is not None]
    failure_types: dict[str, int] = {}
    for r in results:
        ft = r.failure_type
        if ft and ft not in ("pipeline_ok", "outcome_ok"):
            failure_types[ft] = failure_types.get(ft, 0) + 1
    payload = report_envelope(
        summary={
            "passed": sum(1 for r in results if r.passed),
            "total": len(results),
            "outcome_ok": sum(1 for r in results if r.outcome_ok),
            "pipeline_ok": sum(1 for r in contract_results if r.pipeline_ok),
            "pipeline_ok_total": len(contract_results),
            "failure_types": failure_types,
        },
        tasks=[task_result_to_dict(r) for r in results],
    )
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def format_report_csv(results: list[TaskResult]) -> str:
    lines = ["task_id,passed,failure_step,reason,elapsed_ms"]
    for r in results:
        reason = (r.reason or "").replace('"', '""')
        lines.append(f'{r.task_id},{r.passed},{r.failure_step or ""},"{reason}",{r.elapsed_ms:.0f}')
    return "\n".join(lines) + "\n"

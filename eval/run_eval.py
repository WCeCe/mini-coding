#!/usr/bin/env python3
"""向后兼容入口：默认 live 模式。新代码请用 eval.runner.cli。"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from eval.catalog.schema import resolve_task_grading  # noqa: E402
from eval.catalog.loaders import load_live_tasks, load_pipeline_tasks, load_tasks  # noqa: E402
from eval.catalog.paths import TASKS_PATH  # noqa: E402
from eval.harness.agent_env import build_eval_agent, ensure_eval_lock_tests_env  # noqa: E402
from eval.harness.live_runner import run_live_task  # noqa: E402
from eval.oracle.grading import grading_error, lock_tests_error  # noqa: E402
from eval.oracle.workspace import setup_task_workspace  # noqa: E402
from eval.runner.cli import check_ollama_available, main as cli_main  # noqa: E402
from eval.runner.reporting import (  # noqa: E402
    format_compare_report,
    format_report_csv,
    format_report_json,
    format_report_markdown,
    load_baseline,
    save_baseline,
)
from eval.runner.taxonomy import (
    build_observability,
    compute_passed,
    infer_failure_step,
    infer_failure_type,
    parse_harness_steps,
    resolve_failure_outcome,
)
from eval.runner.types import TaskResult, task_result_to_dict  # noqa: E402

DEFAULT_TASKS_PATH = TASKS_PATH

__all__ = [
    "TaskResult",
    "build_eval_agent",
    "build_observability",
    "check_expect_files",
    "check_lock_tests",
    "check_ollama_available",
    "check_task_grading",
    "compute_passed",
    "ensure_eval_lock_tests_env",
    "format_compare_report",
    "format_report_csv",
    "format_report_json",
    "format_report_markdown",
    "infer_failure_step",
    "infer_failure_type",
    "load_baseline",
    "load_live_tasks",
    "load_pipeline_tasks",
    "load_tasks",
    "main",
    "parse_harness_steps",
    "resolve_task_grading",
    "resolve_failure_outcome",
    "run_eval",
    "run_single_task",
    "save_baseline",
    "setup_task_workspace",
    "task_result_to_dict",
]


def check_expect_files(root: Path, expect_files: dict) -> str | None:
    from eval.oracle.integrity import check_expect_files as _check

    result = _check(root, expect_files or {})
    return result.detail if not result.passed else None


def check_lock_tests(root: Path, task: dict) -> str | None:
    return lock_tests_error(root, task)


def check_task_grading(root: Path, task: dict) -> tuple[str | None, str | None]:
    return grading_error(root, task)


def run_single_task(
    task: dict,
    *,
    model_client,
    max_new_tokens: int = 512,
    strict_pipeline: bool = False,
) -> TaskResult:
    return run_live_task(
        task,
        model_client=model_client,
        max_new_tokens=max_new_tokens,
        strict_pipeline=strict_pipeline,
    ).task_result


def run_eval(
    tasks: list[dict],
    *,
    task_filter: str | None = None,
    model_client,
    max_new_tokens: int = 512,
    strict_pipeline: bool = False,
) -> list[TaskResult]:
    selected = tasks
    if task_filter:
        selected = [t for t in tasks if t.get("id") == task_filter]
        if not selected:
            raise ValueError(f"未找到任务 id={task_filter!r}")
    return [
        run_live_task(
            task,
            model_client=model_client,
            max_new_tokens=max_new_tokens,
            strict_pipeline=strict_pipeline,
        ).task_result
        for task in selected
    ]


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if not any(a.startswith("--mode") for a in argv):
        argv = ["--mode", "live", *argv]
    return cli_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())

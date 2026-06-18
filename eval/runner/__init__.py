"""Live eval 执行器：Ollama 跑题、报告、基线。"""

from eval.runner.reporting import (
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
from eval.runner.types import TaskResult, task_result_to_dict

__all__ = [
    "TaskResult",
    "build_observability",
    "compute_passed",
    "format_compare_report",
    "format_report_csv",
    "format_report_json",
    "format_report_markdown",
    "infer_failure_step",
    "infer_failure_type",
    "load_baseline",
    "parse_harness_steps",
    "resolve_failure_outcome",
    "save_baseline",
    "task_result_to_dict",
]

"""Runner - 运行评估任务。"""

from eval.runner.cli import main
from eval.runner.types import TaskResult, TaskRun, task_result_to_dict
from eval.runner.reporting import format_report_markdown, format_report_json, format_report_csv

__all__ = [
    "main",
    "TaskResult",
    "TaskRun",
    "task_result_to_dict",
    "format_report_markdown",
    "format_report_json",
    "format_report_csv",
]
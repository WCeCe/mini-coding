"""任务验证器。"""

from __future__ import annotations

from eval.catalog.schema import validate_task


def validate_task_entry(task: dict) -> list[str]:
    """
    验证任务是否合法。
    
    基础 schema 校验由 validate_task() 完成。
    """
    return validate_task(task)
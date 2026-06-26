"""任务加载器 - 从 tasks.json 加载任务列表。"""

from __future__ import annotations

import json
from pathlib import Path

from eval.catalog.paths import TASKS_PATH
from eval.catalog.validators import validate_task_entry


def load_tasks(path: Path | None = None) -> list[dict]:
    """加载所有任务。"""
    path = path or TASKS_PATH
    tasks = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(tasks, list):
        raise ValueError(f"任务清单须为数组：{path}")
    
    # 验证每个任务
    for task in tasks:
        errors = validate_task_entry(task)
        if errors:
            raise ValueError(f"task {task.get('id')}: {errors}")
    
    return tasks


def task_by_id(tasks: list[dict], task_id: str) -> dict:
    """根据 id 查找任务。"""
    for task in tasks:
        if task.get("id") == task_id:
            return task
    raise KeyError(f"未找到任务 id={task_id!r}")


def load_tasks_by_suite(suite: str, path: Path | None = None) -> list[dict]:
    """按 suite 筛选任务。
    
    suite 选项:
    - contract: 契约测试（FakeModel）
    - live-cap: 能力测试（真实模型）
    - live-arch: 架构测试
    - live-all: 所有 live 任务
    """
    all_tasks = load_tasks(path)
    
    if suite == "live-all":
        return [t for t in all_tasks if "live" in (t.get("suites") or [])]
    
    return [t for t in all_tasks if suite in (t.get("suites") or [])]

#两种加载方式，一个是live，一个是contract
def load_live_tasks(path: Path | None = None) -> list[dict]:
    """加载所有 live 任务。"""
    return load_tasks_by_suite("live-all", path)


def load_pipeline_tasks(path: Path | None = None) -> list[dict]:
    """加载 contract 任务。"""
    return load_tasks_by_suite("contract", path)
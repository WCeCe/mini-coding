"""按 tag / suite / 能力加载统一任务清单。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from eval.catalog.paths import TASKS_PATH
from eval.catalog.suites import normalize_suite_name, resolve_task_suites, task_in_suite
from eval.catalog.validators import validate_task_entry


def _load_tasks_file(path: Path, *, validate: Callable[[dict], list[str]]) -> list[dict]:
    tasks = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(tasks, list):
        raise ValueError(f"任务清单须为数组：{path}")
    for task in tasks:
        errs = validate(task)
        if errs:
            raise ValueError(f"task {task.get('id')}: {errs}")
    return tasks


def load_tasks(path: Path | None = None) -> list[dict]:
    """加载统一题库（默认 eval/tasks/tasks.json）。"""
    return _load_tasks_file(path or TASKS_PATH, validate=validate_task_entry)


def task_by_id(tasks: list[dict], task_id: str) -> dict:
    for task in tasks:
        if task.get("id") == task_id:
            return task
    raise KeyError(f"未找到任务 id={task_id!r}")


def tasks_with_tag(tasks: list[dict], tag: str) -> list[dict]:
    return [t for t in tasks if tag in (t.get("tags") or [])]


def tasks_with_fake_script(tasks: list[dict]) -> list[dict]:
    return [t for t in tasks if t.get("fake_script")]


def tasks_with_suite(tasks: list[dict], suite: str) -> list[dict]:
    """按 suite 筛选（支持 live-all / all 别名）。"""
    normalized = normalize_suite_name(suite)
    return [t for t in tasks if task_in_suite(t, normalized)]


def load_tasks_by_suite(suite: str, path: Path | None = None) -> list[dict]:
    """波次 E：contract | live-arch | live-cap | live-all | comparative | all。"""
    return tasks_with_suite(load_tasks(path), suite)


def load_pipeline_tasks(path: Path | None = None) -> list[dict]:
    """L2/L3：contract suite（含 fake_script）。"""
    return load_tasks_by_suite("contract", path)


def load_live_arch_tasks(path: Path | None = None) -> list[dict]:
    """L4-arch：须 architecture，真模型架构门禁。"""
    return load_tasks_by_suite("live-arch", path)


def load_live_cap_tasks(path: Path | None = None) -> list[dict]:
    """L4-cap：smoke，非架构门禁。"""
    return load_tasks_by_suite("live-cap", path)


def load_live_tasks(path: Path | None = None) -> list[dict]:
    """L4 全量：live-arch ∪ live-cap。"""
    return load_tasks_by_suite("live-all", path)


def load_comparative_tasks(path: Path | None = None) -> list[dict]:
    """L6：comparative 标记题。"""
    return load_tasks_by_suite("comparative", path)


def load_l4_tasks(path: Path | None = None) -> list[dict]:
    """向后兼容：原 L4-only 12 条 smoke → live-cap。"""
    return load_live_cap_tasks(path)


def load_contract_tasks(path: Path | None = None) -> list[dict]:
    """向后兼容 alias → load_pipeline_tasks。"""
    return load_pipeline_tasks(path)


def suite_summary(tasks: list[dict] | None = None) -> dict[str, int]:
    """各 suite 任务计数（一题可计多个 suite）。"""
    tasks = tasks or load_tasks()
    counts = {s: 0 for s in sorted({"contract", "live-arch", "live-cap", "comparative"})}
    for task in tasks:
        for s in resolve_task_suites(task):
            if s in counts:
                counts[s] += 1
    return counts

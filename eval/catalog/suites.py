"""Eval 任务 suite 定义与解析（波次 E）。"""

from __future__ import annotations

VALID_SUITES = frozenset({"contract", "live-arch", "live-cap", "comparative"})

# CLI / loader 别名
SUITE_ALIASES: dict[str, str] = {
    "pipeline": "contract",
    "live": "live-all",
    "live-all": "live-all",
    "all": "all",
}


def normalize_suite_name(name: str) -> str:
    """解析 CLI suite 名称（含别名）。"""
    key = name.strip().lower()
    if key in SUITE_ALIASES:
        return SUITE_ALIASES[key]
    if key not in VALID_SUITES and key not in ("live-all", "all"):
        raise ValueError(
            f"未知 suite {name!r}；可选：{', '.join(sorted(VALID_SUITES))}, live-all, all",
        )
    return key


def resolve_task_suites(task: dict) -> list[str]:
    """任务所属 suite；显式 suites 优先，否则从 legacy tags 推断。"""
    explicit = task.get("suites")
    if explicit is not None:
        if not isinstance(explicit, list):
            return []
        return [str(s) for s in explicit]

    tags = task.get("tags") or []
    suites: list[str] = []
    if "pipeline" in tags:
        suites.append("contract")
    if "live" in tags:
        suites.append("live-cap")
    return suites


def task_in_suite(task: dict, suite: str) -> bool:
    """任务是否属于给定 suite（含 live-all / all）。"""
    normalized = normalize_suite_name(suite)
    task_suites = resolve_task_suites(task)

    if normalized == "all":
        return bool(task_suites)
    if normalized == "live-all":
        return "live-arch" in task_suites or "live-cap" in task_suites
    return normalized in task_suites


def default_strict_pipeline_for_task(task: dict) -> bool:
    """live-arch 或含 architecture 的 live 题默认 strict。"""
    suites = resolve_task_suites(task)
    if "live-arch" in suites:
        return True
    return bool(task.get("architecture")) and "live-cap" not in suites

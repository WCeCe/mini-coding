"""Suite 工具函数。"""

from __future__ import annotations

VALID_SUITES = frozenset({"contract", "live-cap", "live-arch", "live-all"})


def normalize_suite_name(suite: str) -> str:
    """规范化 suite 名称。"""
    aliases = {
        "all": "live-all",
        "live": "live-cap",
        "pipeline": "contract",
    }
    return aliases.get(suite, suite)


def resolve_task_suites(task: dict) -> set[str]:
    """获取任务的所有 suites。"""
    explicit = task.get("suites") or []
    
    # 处理 tags 兼容（旧格式）
    tags = task.get("tags") or []
    from_tags: set[str] = set()
    if "pipeline" in tags:
        from_tags.add("contract")
    if "live" in tags:
        from_tags.add("live-cap")
    
    return set(explicit) | from_tags


def task_in_suite(task: dict, suite: str) -> bool:
    """检查任务是否在指定 suite 中。"""
    suites = resolve_task_suites(task)
    return suite in suites
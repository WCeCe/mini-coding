"""任务 Schema 验证。"""

from __future__ import annotations

# 有效的值定义
VALID_TIERS = frozenset({"easy", "medium", "hard"})
VALID_SUITES = frozenset({"contract", "live-cap", "live-arch", "live-all"})


def resolve_task_grading(task: dict) -> str:
    """返回 grading 方式（固定为 tests_only）。"""
    return "tests_only"


def validate_task(task: dict) -> list[str]:
    """
    验证任务 JSON 是否合法。
    
    必须字段: id, tier, message, setup_files
    oracle.fail_to_pass / oracle.pass_to_pass 至少有一个
    """
    errors: list[str] = []
    task_id = task.get("id", "<unknown>")

    # 必须字段
    for key in ("id", "tier", "message", "setup_files"):
        if key not in task:
            errors.append(f"缺少必须字段 {key!r}")

    # tier 校验
    tier = task.get("tier")
    if tier is not None and tier not in VALID_TIERS:
        errors.append(f"tier 无效：{tier!r}")

    # oracle 校验
    oracle = task.get("oracle")
    if oracle is not None:
        if not isinstance(oracle, dict):
            errors.append("oracle 字段必须为 object")
        else:
            if not oracle.get("fail_to_pass") and not oracle.get("pass_to_pass"):
                errors.append("oracle 缺少 fail_to_pass 或 pass_to_pass")

    # suites 校验
    suites = task.get("suites")
    if suites is not None:
        if not isinstance(suites, list):
            errors.append("suites 字段必须为数组")
        else:
            for s in suites:
                if s not in VALID_SUITES:
                    errors.append(f"无效 suite：{s!r}")

    return errors
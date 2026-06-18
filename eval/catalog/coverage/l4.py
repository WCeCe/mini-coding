"""L4 用户困难分类：槽位 → 现有 task_id（用于能力探针分组与扩题规划）。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class L4DifficultySlot:
    """模拟用户侧困难类型。"""

    tag: str
    description: str
    task_id: str


# 现有 12 条 L4 题，每条恰好归属一个 tag
L4_DIFFICULTY_COVERAGE: tuple[L4DifficultySlot, ...] = (
    L4DifficultySlot("syntax_error", "语法错误（括号/冒号等）", "syntaxerror_paren"),
    L4DifficultySlot("syntax_error_colon", "函数定义缺冒号", "syntaxerror_colon"),
    L4DifficultySlot("name_error", "NameError（pytest 报错）", "nameerror_greet"),
    L4DifficultySlot("name_error_traceback", "NameError（traceback）", "nameerror_index"),
    L4DifficultySlot("wrong_operator", "运算符/逻辑写反", "wrong_operator_calc"),
    L4DifficultySlot("wrong_comparison", "比较方向错误", "wrong_comparison_max"),
    L4DifficultySlot("import_error", "错误 import 名", "importerror_sqrt"),
    L4DifficultySlot("missing_return", "缺 return / 函数体为空实现", "missing_return_abs"),
    L4DifficultySlot("empty_body", "函数体 pass 无逻辑", "empty_body_double"),
    L4DifficultySlot("off_by_one", "循环边界 off-by-one", "off_by_one_range"),
    L4DifficultySlot("no_file_hint", "用户消息无路径/traceback", "no_file_hint_add"),
    L4DifficultySlot("logic_medium", "中等逻辑（如 median）", "logic_median_even"),
)


def tags() -> list[str]:
    return [s.tag for s in L4_DIFFICULTY_COVERAGE]


def task_ids_in_matrix() -> set[str]:
    return {s.task_id for s in L4_DIFFICULTY_COVERAGE}


def slot_for_task(task_id: str) -> L4DifficultySlot | None:
    for slot in L4_DIFFICULTY_COVERAGE:
        if slot.task_id == task_id:
            return slot
    return None

"""L4-arch 架构触发器覆盖矩阵（波次 E；槽位 → task_id，空槽待扩题）。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class L4ArchCoverageSlot:
    """Live 架构压测：按「触发器」而非用户报错类型分类。"""

    slot_id: str
    trigger: str
    description: str
    task_id: str | None = None
    min_tier: str = "medium"


# 结项目标：每 trigger ≥2 题；当前为规划占位
L4_ARCH_COVERAGE: tuple[L4ArchCoverageSlot, ...] = (
    L4ArchCoverageSlot(
        "arch.rig_neighbor_01",
        "requires_rig_neighbor",
        "pytest 只挂 tests/，bug 在 import 链 2+ 层源码",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.rig_neighbor_02",
        "requires_rig_neighbor",
        "多包 src layout，RIG neighbor 必需",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.decoy_01",
        "requires_decoy_resistance",
        "主文件 + backup/decoy 同名 bug",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.decoy_02",
        "requires_decoy_resistance",
        "generated stub 与真实实现并存",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.retry_01",
        "requires_verify_retry",
        "首次 patch 接近正确，hidden test 卡 superficial fix",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.retry_02",
        "requires_verify_retry",
        "需 2 次 generate 才过 pytest",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.no_hint_01",
        "requires_no_file_hint",
        "无 traceback/路径，靠 symbols + search",
        task_id=None,
        min_tier="medium",
    ),
    L4ArchCoverageSlot(
        "arch.no_hint_02",
        "requires_no_file_hint",
        "纯自然语言描述行为错误",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.lock_tests_01",
        "requires_lock_tests",
        "模型倾向修改 tests/ 通过",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.lock_tests_02",
        "requires_lock_tests",
        "off-by-one + 弱测试名误导",
        task_id=None,
        min_tier="easy",
    ),
    L4ArchCoverageSlot(
        "arch.partial_pass_01",
        "requires_partial_test_pass",
        "部分用例绿，bug 在另一模块",
        task_id="nameerror_calc",
        min_tier="medium",
    ),
    L4ArchCoverageSlot(
        "arch.partial_pass_02",
        "requires_partial_test_pass",
        "shipping 绿 cart 挂，hidden edge",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.gate_01",
        "requires_gate_precision",
        "fix vs explain 边界（真模型）",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.gate_02",
        "requires_gate_precision",
        "fix vs refactor 边界",
        task_id=None,
    ),
    L4ArchCoverageSlot(
        "arch.multi_root_01",
        "requires_multi_file_root",
        "symptom 在 app，根因在 rates/config",
        task_id="import_chain_rate",
        min_tier="medium",
    ),
    L4ArchCoverageSlot(
        "arch.multi_root_02",
        "requires_multi_file_root",
        "conftest + 多模块常量 refactor 遗留",
        task_id=None,
    ),
)


def filled_arch_slots() -> list[L4ArchCoverageSlot]:
    return [s for s in L4_ARCH_COVERAGE if s.task_id]


def open_arch_slots() -> list[L4ArchCoverageSlot]:
    return [s for s in L4_ARCH_COVERAGE if not s.task_id]


def arch_task_ids_in_matrix() -> set[str]:
    return {s.task_id for s in L4_ARCH_COVERAGE if s.task_id}


# 别名
task_ids_in_matrix = arch_task_ids_in_matrix


def slots_for_arch_task(task_id: str) -> list[L4ArchCoverageSlot]:
    return [s for s in L4_ARCH_COVERAGE if s.task_id == task_id]


def triggers() -> list[str]:
    return sorted({s.trigger for s in L4_ARCH_COVERAGE})

"""Eval 题库 catalog：加载、校验、覆盖矩阵。"""

from eval.catalog.coverage.contract import (
    CONTRACT_COVERAGE,
    ContractCoverageSlot,
    filled_slots,
    open_slots,
    task_ids_in_matrix as contract_task_ids_in_matrix,
)
from eval.catalog.coverage.l4 import (
    L4_DIFFICULTY_COVERAGE,
    L4DifficultySlot,
    task_ids_in_matrix as l4_task_ids_in_matrix,
)
from eval.catalog.coverage.l4_arch import (
    L4_ARCH_COVERAGE,
    L4ArchCoverageSlot,
    filled_arch_slots,
    open_arch_slots,
    slots_for_arch_task,
    task_ids_in_matrix as arch_task_ids_in_matrix,
)
from eval.catalog.layers import CONTRACT_LAYERS, EvalLayer, LAYER_PRIMARY_METRIC
from eval.catalog.loaders import (
    load_comparative_tasks,
    load_contract_tasks,
    load_l4_tasks,
    load_live_arch_tasks,
    load_live_cap_tasks,
    load_live_tasks,
    load_pipeline_tasks,
    load_tasks,
    load_tasks_by_suite,
    suite_summary,
    task_by_id,
    tasks_with_fake_script,
    tasks_with_suite,
    tasks_with_tag,
)
from eval.catalog.paths import CONTRACT_TASKS_PATH, EVAL_DIR, L4_TASKS_PATH, TASKS_DIR, TASKS_PATH
from eval.catalog.schema import resolve_task_grading
from eval.catalog.suites import (
    VALID_SUITES,
    default_strict_pipeline_for_task,
    normalize_suite_name,
    resolve_task_suites,
    task_in_suite,
)

__all__ = [
    "CONTRACT_COVERAGE",
    "CONTRACT_LAYERS",
    "CONTRACT_TASKS_PATH",
    "ContractCoverageSlot",
    "EVAL_DIR",
    "EvalLayer",
    "L4_ARCH_COVERAGE",
    "L4ArchCoverageSlot",
    "L4_DIFFICULTY_COVERAGE",
    "L4DifficultySlot",
    "L4_TASKS_PATH",
    "LAYER_PRIMARY_METRIC",
    "TASKS_DIR",
    "TASKS_PATH",
    "VALID_SUITES",
    "arch_task_ids_in_matrix",
    "contract_task_ids_in_matrix",
    "default_strict_pipeline_for_task",
    "filled_arch_slots",
    "filled_slots",
    "l4_task_ids_in_matrix",
    "load_comparative_tasks",
    "load_contract_tasks",
    "load_l4_tasks",
    "load_live_arch_tasks",
    "load_live_cap_tasks",
    "load_live_tasks",
    "load_pipeline_tasks",
    "load_tasks",
    "load_tasks_by_suite",
    "normalize_suite_name",
    "open_arch_slots",
    "open_slots",
    "resolve_task_grading",
    "resolve_task_suites",
    "slots_for_arch_task",
    "suite_summary",
    "task_by_id",
    "task_in_suite",
    "tasks_with_fake_script",
    "tasks_with_suite",
    "tasks_with_tag",
]

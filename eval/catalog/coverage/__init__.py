"""契约覆盖矩阵。"""

from eval.catalog.coverage.contract import (
    CONTRACT_COVERAGE,
    ContractCoverageSlot,
    filled_slots,
    open_slots,
    slots_for_task,
    task_ids_in_matrix,
)

__all__ = [
    "CONTRACT_COVERAGE",
    "ContractCoverageSlot",
    "filled_slots",
    "open_slots",
    "slots_for_task",
    "task_ids_in_matrix",
]

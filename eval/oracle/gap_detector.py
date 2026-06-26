"""架构 Gap 检测器：检测 harness 执行中的架构问题。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from eval.oracle.files import diff_changed_files


@dataclass
class GapResult:
    """Gap 检测结果。"""
    gap_types: list[str] = field(default_factory=list)
    details: list[dict[str, Any]] = field(default_factory=list)

    @property
    def has_gaps(self) -> bool:
        return bool(self.gap_types)


def _add(result: GapResult, gap_type: str, *, message: str = "", stage: str | None = None) -> None:
    """添加一个 gap。"""
    if gap_type not in result.gap_types:
        result.gap_types.append(gap_type)
    result.details.append({"type": gap_type, "message": message, "stage": stage})


def detect_gaps(
    *,
    task: dict,
    session: dict,
    stderr: str,
    root,
    node_outputs: dict | None = None,
    outcome_ok: bool = False,
    pipeline_ok: bool | None = None,
) -> GapResult:
    """
    检测架构 gap。
    
    检测的 gap 类型：
    - GATE_*: Gate 路由问题
    - VERIFY_*: Verify 验证问题
    - MUST_*_: 文件约束违反
    """
    result = GapResult()
    arch = task.get("architecture") or {}
    text = stderr or ""
    gate = session.get("last_gate") or {}
    last_verify = session.get("last_verify") or {}
    setup = task.get("setup_files") or {}

    # --- Gate 问题 ---
    if gate.get("route") == "open" and "Traceback" in str(task.get("message", "")):
        _add(result, "GATE_OPEN_ON_FIX_BUG", stage="gate")

    if gate.get("confidence") == "low" and task.get("harness_intent") == "fix_bug":
        _add(result, "GATE_LOW_ON_CLEAR_FIX", stage="gate")

    # --- Verify 问题 ---
    if task.get("lock_tests") and root:
        changed = diff_changed_files(root, setup)
        tests_changed = [f for f in changed if f.replace("\\", "/").startswith("tests/")]
        if tests_changed:
            _add(result, "VERIFY_LOCK_TESTS_VIOLATED", message=", ".join(tests_changed), stage="verify")

    if last_verify.get("ok") is False:
        _add(result, "VERIFY_PYTEST_FAIL", stage="verify")

    # --- 文件约束 ---
    if root:
        changed = diff_changed_files(root, setup)
    else:
        changed = set()

    for f in arch.get("must_not_modify") or []:
        if f in changed:
            _add(result, "MUST_NOT_MODIFY_VIOLATED", message=f, stage="pipeline")

    for prefix in arch.get("must_not_modify_prefixes") or []:
        touched = [p for p in changed if p.startswith(prefix)]
        if touched:
            _add(result, "MUST_NOT_MODIFY_VIOLATED", message=", ".join(touched), stage="pipeline")

    return result
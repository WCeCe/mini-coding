"""Oracle 核心 - 终判工作区是否通过。"""

from __future__ import annotations

from pathlib import Path

from eval.oracle.integrity import check_file_constraints, check_lock_tests
from eval.oracle.oracles.pytest_oracle import run_behavior_oracle
from eval.oracle.spec import parse_oracle_spec
from eval.oracle.types import CheckResult, GradingResult


def grade_workspace(root: Path, task: dict) -> GradingResult:
    """
    Oracle 终判：agent 跑完后对工作区独立判分。
    
    判分流程：
    1. check_lock_tests: 测试文件是否被修改
    2. check_file_constraints: 文件约束是否违反
    3. run_behavior_oracle: pytest 行为验证
    """
    spec = parse_oracle_spec(task)
    checks: list[CheckResult] = []

    # Step 1: lock_tests 检查
    lock = check_lock_tests(root, task, spec)
    checks.append(lock)
    if not lock.passed:
        return _finalize(checks)

    # Step 2: 文件约束检查
    checks.extend(check_file_constraints(root, task, spec))
    failed = next((c for c in checks if not c.passed), None)
    if failed:
        return _finalize(checks)

    # Step 3: 行为验证
    checks.extend(run_behavior_oracle(root, spec))
    return _finalize(checks)


def _finalize(checks: list[CheckResult]) -> GradingResult:
    """根据检查结果生成最终判分。"""
    failed = [c for c in checks if not c.passed]
    
    if not failed:
        return GradingResult(passed=True, checks=checks)

    first = failed[0]
    return GradingResult(
        passed=False,
        checks=checks,
        failure_step=_infer_step(first.name),
        reason=first.detail or first.name,
    )


def _infer_step(check_name: str) -> str:
    """推断失败发生在哪一步。"""
    if "lock_tests" in check_name:
        return "lock_tests"
    if "must_modify" in check_name or "must_not_modify" in check_name:
        return "constraints"
    if "fail_to_pass" in check_name:
        return "verify"
    if "pass_to_pass" in check_name:
        return "verify"
    if "hidden_tests" in check_name:
        return "hidden_tests"
    return "oracle"


def grading_error(root: Path, task: dict) -> tuple[str | None, str | None]:
    """Oracle 判分：成功返回 (None, None)，失败返回 (reason, failure_step)。"""
    result = grade_workspace(root, task)
    if result.passed:
        return None, None
    return result.reason, result.failure_step
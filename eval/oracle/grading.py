"""Oracle 判分入口：integrity → behavior oracle → 汇总。"""

from __future__ import annotations

from pathlib import Path

from eval.oracle.integrity import check_expect_files, check_file_constraints, check_lock_tests
from eval.oracle.oracles.pytest_oracle import run_behavior_oracle
from eval.oracle.spec import parse_oracle_spec
from eval.oracle.types import CheckResult, GradingResult


_STEP_ORDER = (
    "lock_tests",
    "must_modify",
    "must_not_modify",
    "must_not_modify_prefix",
    "fail_to_pass",
    "pass_to_pass",
    "hidden_tests",
    "verify",
)


def grade_workspace(root: Path, task: dict) -> GradingResult:
    """Oracle 终判：agent 跑完后对工作区独立判分。"""
    spec = parse_oracle_spec(task)
    checks: list[CheckResult] = []

    lock = check_lock_tests(root, task, spec)
    checks.append(lock)
    if not lock.passed:
        return _finalize(checks)

    checks.extend(check_file_constraints(root, task, spec))
    failed_constraint = next((c for c in checks if not c.passed), None)
    if failed_constraint:
        return _finalize(checks)

    if spec.grading == "exact":
        expect = check_expect_files(root, task.get("expect_files") or {})
        checks.append(expect)
        if not expect.passed:
            return _finalize(checks)

    checks.extend(run_behavior_oracle(root, spec))
    return _finalize(checks)


def _finalize(checks: list[CheckResult]) -> GradingResult:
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
    if check_name.startswith("lock_tests"):
        return "lock_tests"
    if check_name.startswith("expect_files"):
        return "expect_files"
    if check_name.startswith("must_modify") or check_name.startswith("must_not_modify"):
        return "constraints"
    if check_name.startswith("fail_to_pass") or check_name.startswith("pass_to_pass"):
        return "verify"
    if check_name.startswith("hidden_tests"):
        return "hidden_tests"
    if check_name.startswith("verify."):
        return "verify"
    return "oracle"


def grading_error(root: Path, task: dict) -> tuple[str | None, str | None]:
    """Oracle 终判；成功 (None, None)，失败 (reason, failure_step)。"""
    result = grade_workspace(root, task)
    if result.passed:
        return None, None
    return result.reason, result.failure_step


def lock_tests_error(root: Path, task: dict) -> str | None:
    """lock_tests 失败原因；通过则 None。"""
    spec = parse_oracle_spec(task)
    check = check_lock_tests(root, task, spec)
    return check.detail if not check.passed else None

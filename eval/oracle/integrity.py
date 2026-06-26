"""完整性检查 - 测试文件锁定和文件约束验证。"""

from __future__ import annotations

from pathlib import Path

from eval.oracle.files import meaningful_changes
from eval.oracle.types import CheckResult, OracleSpec
from mini_coding_agent.platform.test_lock import check_lock_tests_from_setup, is_under_tests


def check_lock_tests(root: Path, task: dict, spec: OracleSpec) -> CheckResult:
    """检查测试文件是否被修改。"""
    if not spec.lock_tests:
        return CheckResult("lock_tests", True)
    
    setup = task.get("setup_files") or {}
    if not any(is_under_tests(str(p)) for p in setup):
        return CheckResult("lock_tests", True)
    
    err = check_lock_tests_from_setup(root, setup)
    return CheckResult("lock_tests", err is None, err)


def check_file_constraints(root: Path, task: dict, spec: OracleSpec) -> list[CheckResult]:
    """检查 must_modify / must_not_modify 约束。"""
    results: list[CheckResult] = []
    
    setup = task.get("setup_files") or {}
    changed = meaningful_changes(root, setup)

    # must_modify: 必须修改的文件
    for rel in spec.must_modify:
        ok = rel in changed
        results.append(CheckResult(
            f"must_modify.{rel}", ok,
            None if ok else f"必须修改的文件未被修改：{rel}"
        ))

    # must_not_modify: 禁止修改的文件
    for rel in spec.must_not_modify:
        ok = rel not in changed
        results.append(CheckResult(
            f"must_not_modify.{rel}", ok,
            None if ok else f"禁止修改的文件被修改：{rel}"
        ))

    # must_not_modify_prefixes: 禁止修改的前缀
    normalized_setup = {str(k).replace("\\", "/"): v for k, v in setup.items()}
    for prefix in spec.must_not_modify_prefixes:
        setup_under = [p for p in normalized_setup if p.startswith(prefix)]
        touched = [p for p in changed if p in setup_under]
        ok = len(touched) == 0
        results.append(CheckResult(
            f"must_not_modify.{prefix}", ok,
            None if ok else f"禁止修改的前缀下文件被修改：{touched}"
        ))

    return results
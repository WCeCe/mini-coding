"""完整性检查：防改测试、约束修改范围。"""

from __future__ import annotations

from pathlib import Path

from eval.oracle.files import meaningful_changes
from eval.oracle.types import CheckResult, OracleSpec
from mini_coding_agent.platform.test_lock import check_lock_tests_from_setup, is_under_tests


def check_lock_tests(root: Path, task: dict, spec: OracleSpec) -> CheckResult:
    if not spec.lock_tests:
        return CheckResult("lock_tests", True, "skipped")
    setup = task.get("setup_files") or {}
    if not any(is_under_tests(str(p)) for p in setup):
        return CheckResult("lock_tests", True, "no tests in setup")
    err = check_lock_tests_from_setup(root, setup)
    if err:
        return CheckResult("lock_tests", False, err)
    return CheckResult("lock_tests", True)


def check_file_constraints(root: Path, task: dict, spec: OracleSpec) -> list[CheckResult]:
    must_modify = getattr(spec, "must_modify", None) or []
    must_not_modify = getattr(spec, "must_not_modify", None) or []
    must_not_modify_prefixes = getattr(spec, "must_not_modify_prefixes", None) or []
    
    if not (must_modify or must_not_modify or must_not_modify_prefixes):
        return []

    setup = task.get("setup_files") or {}
    changed = meaningful_changes(root, setup)
    results: list[CheckResult] = []

    for rel in must_modify:
        ok = rel in changed
        results.append(
            CheckResult(
                f"must_modify.{rel}",
                ok,
                None if ok else f"未修改期望文件：{rel}",
            ),
        )

    for rel in must_not_modify:
        ok = rel not in changed
        results.append(
            CheckResult(
                f"must_not_modify.{rel}",
                ok,
                None if ok else f"不应修改的文件被改动：{rel}",
            ),
        )

    normalized_setup = {str(k).replace("\\", "/"): v for k, v in setup.items()}
    for prefix in must_not_modify_prefixes:
        setup_under = [p for p in normalized_setup if p.startswith(prefix)]
        touched = [p for p in changed if p in setup_under]
        ok = len(touched) == 0
        results.append(
            CheckResult(
                f"must_not_modify_prefix.{prefix}",
                ok,
                None if ok else f"禁止修改前缀 {prefix!r} 下文件：{touched}",
            ),
        )

    return results

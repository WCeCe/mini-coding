"""从 task JSON 解析 OracleSpec规则输入。"""

from __future__ import annotations

from eval.catalog.schema import resolve_task_grading
from eval.oracle.types import OracleSpec


def _as_str_tuple(value) -> tuple[str, ...]:
    if not value:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(x) for x in value)


def parse_oracle_spec(task: dict) -> OracleSpec:
    """合并 task.oracle 与顶层/legacy 字段，得到统一判分规格。"""
    oracle = task.get("oracle") or {}
    setup = task.get("setup_files") or {}
    has_tests = any(str(p).replace("\\", "/").startswith("tests/") for p in setup)

    lock_tests = oracle.get("lock_tests", task.get("lock_tests"))
    if lock_tests is None:
        lock_tests = has_tests

    fail_to_pass = _as_str_tuple(oracle.get("fail_to_pass"))
    pass_to_pass = _as_str_tuple(oracle.get("pass_to_pass"))

    arch = task.get("architecture") or {}
    must_modify = _as_str_tuple(oracle.get("must_modify") or arch.get("must_modify"))
    must_not_modify = _as_str_tuple(oracle.get("must_not_modify") or arch.get("must_not_modify"))
    prefixes = oracle.get("must_not_modify_prefixes") or arch.get("must_not_modify_prefixes") or []
    must_not_modify_prefixes = _as_str_tuple(prefixes)

    verify_fallback = oracle.get("verify_fallback") or task.get("verify") or "pytest"
    if verify_fallback not in ("pytest", "py_compile", "none"):
        verify_fallback = "pytest"

    run_hidden = bool(oracle.get("run_hidden_tests", True))

    return OracleSpec(
        lock_tests=bool(lock_tests),
        fail_to_pass=fail_to_pass,
        pass_to_pass=pass_to_pass,
        must_modify=must_modify,
        must_not_modify=must_not_modify,
        must_not_modify_prefixes=must_not_modify_prefixes,
        verify_fallback=verify_fallback,
        run_hidden_tests=run_hidden,
        grading=resolve_task_grading(task),
    )


def validate_oracle_spec(spec: OracleSpec, task_id: str = "") -> list[str]:
    """出题时校验 oracle 配置是否合理。"""
    errors: list[str] = []
    prefix = f"task {task_id}: " if task_id else ""

    if spec.verify_fallback == "none" and not spec.fail_to_pass and not spec.pass_to_pass:
        errors.append(f"{prefix}oracle 无 fail_to_pass/pass_to_pass 且 verify=none，无法判分")

    if spec.fail_to_pass and spec.pass_to_pass:
        overlap = set(spec.fail_to_pass) & set(spec.pass_to_pass)
        if overlap:
            errors.append(f"{prefix}fail_to_pass 与 pass_to_pass 重叠：{sorted(overlap)}")

    return errors

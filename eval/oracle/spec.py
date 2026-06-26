"""OracleSpec 解析 - 从 task JSON 解析验证规则。"""

from __future__ import annotations

from eval.oracle.types import OracleSpec


def _as_tuple(value) -> tuple[str, ...]:
    """统一转换为 tuple。"""
    if not value:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(x) for x in value)


def parse_oracle_spec(task: dict) -> OracleSpec:
    """
    解析 task 中的 oracle 配置。
    
    配置项：
    - fail_to_pass: 修复前失败，修复后应通过
    - pass_to_pass: 回归测试，修复前后都应通过
    - lock_tests: 锁定测试文件不被修改
    - hidden_tests: 是否运行隐藏测试
    """
    oracle = task.get("oracle") or {}
    setup = task.get("setup_files") or {}
    
    # 自动检测是否有测试文件
    has_tests = any(str(p).replace("\\", "/").startswith("tests/") for p in setup)
    
    # lock_tests 默认启用
    lock_tests = oracle.get("lock_tests", task.get("lock_tests"))
    if lock_tests is None:
        lock_tests = has_tests

    # 核心验证
    fail_to_pass = _as_tuple(oracle.get("fail_to_pass"))
    pass_to_pass = _as_tuple(oracle.get("pass_to_pass"))

    # 文件约束
    arch = task.get("architecture") or {}
    must_modify = _as_tuple(oracle.get("must_modify") or arch.get("must_modify"))
    must_not_modify = _as_tuple(oracle.get("must_not_modify") or arch.get("must_not_modify"))
    prefixes = oracle.get("must_not_modify_prefixes") or arch.get("must_not_modify_prefixes") or []
    must_not_modify_prefixes = _as_tuple(prefixes)

    # 隐藏测试
    hidden_dir = oracle.get("hidden_dir", "tests/hidden/")
    run_hidden = bool(hidden_dir and oracle.get("run_hidden_tests", False))

    return OracleSpec(
        lock_tests=bool(lock_tests),
        fail_to_pass=fail_to_pass,
        pass_to_pass=pass_to_pass,
        must_modify=must_modify,
        must_not_modify=must_not_modify,
        must_not_modify_prefixes=must_not_modify_prefixes,
        hidden_dir=hidden_dir,
        run_hidden_tests=run_hidden,
    )
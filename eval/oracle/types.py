"""Oracle 判分结果类型：OracleSpec / CheckResult / GradingResult。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class OracleSpec:
    """单题判分规格：从 task JSON 解析，与 agent 实现解耦。"""

    lock_tests: bool
    fail_to_pass: tuple[str, ...]
    pass_to_pass: tuple[str, ...]
    must_modify: tuple[str, ...]
    must_not_modify: tuple[str, ...]
    must_not_modify_prefixes: tuple[str, ...]
    # legacy 回退：无显式 fail_to_pass 时用 verify 字段
    verify_fallback: str  # pytest | py_compile | none
    run_hidden_tests: bool
    grading: str  # exact | tests_only


@dataclass
class CheckResult:
    """单项检查 outcome。"""

    name: str
    passed: bool
    detail: str | None = None


@dataclass
class GradingResult:
    """Oracle 终判：passed 仅当全部检查通过。"""

    passed: bool
    checks: list[CheckResult] = field(default_factory=list)
    failure_step: str | None = None
    reason: str | None = None

    @property
    def outcome_ok(self) -> bool:
        return self.passed

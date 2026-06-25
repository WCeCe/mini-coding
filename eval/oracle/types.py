"""Oracle 判分结果类型：OracleSpec / CheckResult / GradingResult。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class OracleSpec:
    lock_tests: bool
    fail_to_pass: tuple[str, ...]
    pass_to_pass: tuple[str, ...]
    must_modify: tuple[str, ...]
    must_not_modify: tuple[str, ...]
    must_not_modify_prefixes: tuple[str, ...]
    verify_fallback: str
    run_hidden_tests: bool


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str | None = None


@dataclass
class GradingResult:
    passed: bool
    checks: list[CheckResult] = field(default_factory=list)
    failure_step: str | None = None
    reason: str | None = None

    @property
    def outcome_ok(self) -> bool:
        return self.passed

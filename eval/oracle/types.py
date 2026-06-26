"""Oracle 数据类型定义。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class OracleSpec:
    """Oracle 验证规范。"""
    
    lock_tests: bool              # 锁定测试文件
    fail_to_pass: tuple[str, ...] # 修复前失败，修复后应通过
    pass_to_pass: tuple[str, ...] # 回归测试
    must_modify: tuple[str, ...] # 必须修改的文件
    must_not_modify: tuple[str, ...]  # 禁止修改的文件
    must_not_modify_prefixes: tuple[str, ...]  # 禁止修改的前缀
    hidden_dir: str               # 隐藏测试目录
    run_hidden_tests: bool        # 是否运行隐藏测试


@dataclass
class CheckResult:
    """单个检查项的结果。"""
    name: str
    passed: bool
    detail: str | None = None


@dataclass
class GradingResult:
    """最终判分结果。"""
    passed: bool
    checks: list[CheckResult] = field(default_factory=list)
    failure_step: str | None = None
    reason: str | None = None

    @property
    def outcome_ok(self) -> bool:
        return self.passed
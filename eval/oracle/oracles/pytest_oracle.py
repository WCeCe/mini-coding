"""pytest 验证器 - 运行 fail_to_pass / pass_to_pass / hidden_tests 测试。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from eval.oracle.types import CheckResult, OracleSpec


def run_behavior_oracle(root: Path, spec: OracleSpec) -> list[CheckResult]:
    """
    行为验证：运行 pytest 测试验证代码行为是否正确。
    
    验证流程：
    1. fail_to_pass: 修复前应失败，修复后应通过
    2. pass_to_pass: 修复前后都应通过（回归测试）
    3. hidden_tests: 可选的隐藏测试
    """
    results: list[CheckResult] = []

    # 1. fail_to_pass 验证
    for test_path in spec.fail_to_pass:
        ok, detail = _run_pytest(root, test_path)
        results.append(CheckResult(f"fail_to_pass.{test_path}", ok, detail if not ok else None))

    # 2. pass_to_pass 验证
    for test_path in spec.pass_to_pass:
        ok, detail = _run_pytest(root, test_path)
        results.append(CheckResult(f"pass_to_pass.{test_path}", ok, detail if not ok else None))

    # 3. 隐藏测试（可选）
    if spec.run_hidden_tests and spec.hidden_dir:
        hidden_path = root / spec.hidden_dir
        if hidden_path.is_dir():
            ok, detail = _run_pytest(root, spec.hidden_dir)
            results.append(CheckResult("hidden_tests", ok, detail if not ok else None))

    return results


def _run_pytest(root: Path, test_path: str, *, timeout: int = 60) -> tuple[bool, str | None]:
    """运行单个 pytest 测试。"""
    args = [sys.executable, "-m", "pytest", "-q", "--tb=short", test_path]
    proc = subprocess.run(args, cwd=root, capture_output=True, text=True, 
                         encoding="utf-8", errors="replace", timeout=timeout)
    
    if proc.returncode == 0:
        return True, None
    
    output = (proc.stderr or proc.stdout or "").strip()
    if len(output) > 500:
        output = output[:500] + "..."
    
    return False, f"pytest 失败 [{test_path}]：{output}"
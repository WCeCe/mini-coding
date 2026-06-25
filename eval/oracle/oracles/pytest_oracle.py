"""pytest oracle：fail_to_pass + pass_to_pass + 可选 hidden tests。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from eval.oracle.types import CheckResult, OracleSpec
from mini_coding_agent.modes.graph.verify_rules import run_py_compile_all, run_pytest


def run_behavior_oracle(root: Path, spec: OracleSpec) -> list[CheckResult]:
    """行为判分：不信任 agent 自述，只跑测试 / 编译。"""
    results: list[CheckResult] = []

    if spec.fail_to_pass or spec.pass_to_pass:
        for node_id in spec.fail_to_pass:
            ok, detail = _run_pytest_nodes(root, [node_id])
            results.append(
                CheckResult(
                    f"fail_to_pass.{node_id}",
                    ok,
                    None if ok else detail,
                ),
            )
        for node_id in spec.pass_to_pass:
            ok, detail = _run_pytest_nodes(root, [node_id])
            results.append(
                CheckResult(
                    f"pass_to_pass.{node_id}",
                    ok,
                    None if ok else detail,
                ),
            )
    else:
        # legacy：无显式列表时，跑全量 verify_fallback
        results.extend(_run_verify_fallback(root, spec.verify_fallback))

    if spec.run_hidden_tests:
        hidden_dir = root / "tests" / "hidden"
        if hidden_dir.is_dir():
            ok, detail = _run_pytest_nodes(root, [str(hidden_dir.relative_to(root)).replace("\\", "/")])
            results.append(CheckResult("hidden_tests", ok, None if ok else detail))

    return results


def _run_verify_fallback(root: Path, verify: str) -> list[CheckResult]:
    if verify == "none":
        return [CheckResult("verify.none", True, "skipped")]
    if verify == "py_compile":
        err = run_py_compile_all(root)
        return [CheckResult("verify.py_compile", err is None, err)]
    err = run_pytest(root)
    return [CheckResult("verify.pytest", err is None, err)]


def _run_pytest_nodes(root: Path, node_ids: list[str], *, timeout: int = 60) -> tuple[bool, str | None]:
    args = [sys.executable, "-m", "pytest", "-q", "--tb=line", *node_ids]
    proc = subprocess.run(
        args,
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if proc.returncode == 0:
        return True, None
    detail = (proc.stderr or proc.stdout or "").strip()
    label = ", ".join(node_ids)
    return False, f"pytest 失败 [{label}]（exit {proc.returncode}）：{detail[:500]}"


def probe_pytest_nodes(root: Path, node_ids: list[str], *, timeout: int = 60) -> dict[str, bool]:
    """返回每个 node 是否通过（用于 meta-eval / 出题校验）。"""
    return {node_id: _run_pytest_nodes(root, [node_id])[0] for node_id in node_ids}

"""Harness 与 eval 共用的 verify / lock_tests 规则（EV-1）。"""

from __future__ import annotations

import os
import py_compile
import subprocess
import sys
from pathlib import Path

from mini_coding_agent.modes.graph.slots import detect_test_command
from mini_coding_agent.platform.test_lock import (
    check_lock_tests_from_setup,
    check_tests_snapshot_unchanged,
    collect_tests_snapshot,
    is_under_tests,
    normalize_rel_path,
    restore_tests_from_baseline,
)

__all__ = [
    "check_fix_bug_must_not_touch_tests",
    "check_generate_did_not_touch_tests",
    "check_lock_tests_from_setup",
    "check_tests_snapshot_unchanged",
    "collect_tests_snapshot",
    "is_under_tests",
    "lock_tests_enabled",
    "normalize_rel_path",
    "resolve_test_command",
    "restore_tests_from_baseline",
    "restore_workspace_for_retry",
    "run_py_compile_all",
    "run_py_compile_paths",
    "run_pytest",
    "run_workspace_verify",
    "workspace_has_tests",
]


def resolve_test_command(
    workspace_root: Path | str | None,
    slots_command: str | None = None,
) -> str | None:
    """优先 slots，否则按工作区 pytest 迹象探测。"""
    if slots_command:
        return slots_command
    return detect_test_command(workspace_root)


def check_generate_did_not_touch_tests(generate_path: str | None) -> str | None:
    if generate_path and is_under_tests(generate_path):
        return f"禁止修改测试文件：{normalize_rel_path(generate_path)}"
    return None


def check_fix_bug_must_not_touch_tests(intent_id: str, path: str) -> str | None:
    """fix_bug generate 写前策略：禁止 patch/write tests/（在 run_tool 之前调用）。"""
    if intent_id != "fix_bug":
        return None
    if not path:
        return None
    if is_under_tests(path):
        rel = normalize_rel_path(path)
        return f"fix_bug 禁止修改测试文件：{rel}；请 patch 定位上下文中的源码文件"
    return None


def restore_workspace_for_retry(root: Path, *, test_baseline: dict[str, str], checkpoint: dict | None) -> None:
    """verify 失败跳回 generate 前：回滚上次 patch + 恢复 tests 快照。"""
    if checkpoint:
        from mini_coding_agent.platform.governance import restore_checkpoint

        restore_checkpoint(root, checkpoint)
    restore_tests_from_baseline(root, test_baseline)


def workspace_has_tests(root: Path) -> bool:
    return (root / "tests").is_dir()


def lock_tests_enabled() -> bool:
    """eval 模式锁定 tests/；CLI 默认不锁（HARNESS_LOCK_TESTS=0）。"""
    return os.environ.get("HARNESS_LOCK_TESTS", "0").strip().lower() in ("1", "true", "yes")


def _run_shell_test_command(root: Path, command: str, *, timeout: int = 60) -> str | None:
    proc = subprocess.run(
        command,
        cwd=root,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        return f"测试命令失败（exit {proc.returncode}）：{detail[:500]}"
    return None


def run_workspace_verify(
    root: Path,
    *,
    slots_test_command: str | None = None,
    verify: str | None = None,
) -> str | None:
    """工作区终判：harness verify 节点与 eval grading 共用。成功返回 None。

    verify 语义：
    - ``None`` / ``""``：auto（有 tests/ → pytest，否则 py_compile）
    - ``"none"``：跳过验证
    - ``"pytest"`` / ``"py_compile"``：显式指定
    """
    if verify in ("", None):
        verify = None
    elif verify == "none":
        return None

    has_tests = workspace_has_tests(root)
    cmd = resolve_test_command(root, slots_test_command)

    if verify == "pytest":
        if cmd and cmd.strip() not in ("python -m pytest -q",):
            return _run_shell_test_command(root, cmd)
        return run_pytest(root)
    if verify == "py_compile":
        return run_py_compile_all(root)

    # auto：有 tests/ 或探测到 pytest → pytest；否则 py_compile
    if has_tests or cmd:
        if cmd and cmd.strip() not in ("python -m pytest -q",):
            return _run_shell_test_command(root, cmd)
        return run_pytest(root)
    return run_py_compile_all(root)


def run_py_compile_paths(root: Path, paths: list[str]) -> str | None:
    errors: list[str] = []
    for rel in paths:
        full = root / normalize_rel_path(rel)
        if not full.is_file() or full.suffix != ".py":
            continue
        try:
            py_compile.compile(str(full), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"{rel}: {exc}")
    if errors:
        return "py_compile 失败：\n" + "\n".join(errors)
    return None


def run_py_compile_all(root: Path) -> str | None:
    errors: list[str] = []
    for py_file in sorted(root.rglob("*.py")):
        if ".mini-coding-agent" in py_file.parts:
            continue
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"{py_file.relative_to(root).as_posix()}: {exc}")
    if errors:
        return "py_compile 失败：\n" + "\n".join(errors)
    return None


def run_pytest(root: Path, *, timeout: int = 60) -> str | None:
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return f"pytest 超时（>{timeout}s）"
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        return f"pytest 失败（exit {proc.returncode}）：{detail[:500]}"
    return None

"""tests/ 快照锁定：harness 与 eval oracle 共用（纯文件系统，无 graph 依赖）。"""

from __future__ import annotations

from pathlib import Path


def normalize_rel_path(path: str) -> str:
    return str(path).replace("\\", "/").strip().lstrip("./")


def is_under_tests(path: str) -> bool:
    rel = normalize_rel_path(path)
    return rel == "tests" or rel.startswith("tests/")


def _is_ignored_test_artifact(rel: str) -> bool:
    """pytest 运行产物（如 __pycache__）不计入 lock_tests 快照。"""
    parts = rel.replace("\\", "/").split("/")
    return "__pycache__" in parts or rel.endswith(".pyc")


def collect_tests_snapshot(root: Path) -> dict[str, str]:
    """采集 tests/ 下全部文件内容快照。"""
    snapshot: dict[str, str] = {}
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        return snapshot
    for path in sorted(tests_dir.rglob("*")):
        if not path.is_file():
            continue
        if ".mini-coding-agent" in path.parts:
            continue
        rel = path.relative_to(root).as_posix()
        if _is_ignored_test_artifact(rel):
            continue
        snapshot[rel] = path.read_text(encoding="utf-8", errors="replace")
    return snapshot


def check_tests_snapshot_unchanged(root: Path, baseline: dict[str, str]) -> str | None:
    """对比 tests/ 快照；baseline 为空则跳过。"""
    if not baseline:
        return None
    current = collect_tests_snapshot(root)
    for rel, expected in baseline.items():
        if rel not in current:
            return f"测试文件被删除或缺失：{rel}"
        if current[rel] != expected:
            return f"测试文件被修改：{rel}"
    for rel in current:
        if rel not in baseline:
            return f"测试目录出现新文件：{rel}"
    return None


def check_lock_tests_from_setup(root: Path, setup_files: dict) -> str | None:
    """终判：tests/ 须与 setup_files 快照一致（含禁止新增/删除/修改）。"""
    baseline: dict[str, str] = {}
    for rel_path, expected in setup_files.items():
        rel = normalize_rel_path(str(rel_path))
        if is_under_tests(rel):
            baseline[rel] = expected
    if not baseline:
        return None
    return check_tests_snapshot_unchanged(root, baseline)


def restore_tests_from_baseline(root: Path, baseline: dict[str, str]) -> None:
    """将 tests/ 恢复为流水线启动时的快照（verify retry 前调用）。"""
    if not baseline:
        return
    baseline_paths = set(baseline.keys())
    for rel, content in baseline.items():
        full = root / rel
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content, encoding="utf-8")
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        return
    for path in sorted(tests_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if _is_ignored_test_artifact(rel):
            continue
        if rel not in baseline_paths:
            path.unlink()

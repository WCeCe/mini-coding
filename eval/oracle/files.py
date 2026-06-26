"""文件 diff 工具 - 比较工作区与初始状态。"""

from __future__ import annotations

from pathlib import Path

# Agent 会话产物，不计入变更
_IGNORED_FILES = frozenset({"README.md"})
_IGNORED_PREFIXES = (".mini-coding-agent/",)


def diff_changed_files(root: Path, setup_files: dict) -> set[str]:
    """返回与 setup_files 相比有变更的文件路径。"""
    changed: set[str] = set()
    normalized_setup = {str(k).replace("\\", "/"): v for k, v in (setup_files or {}).items()}
    
    # 检查已有文件是否被修改
    for rel, expected in normalized_setup.items():
        path = root / rel
        if path.is_file() and path.read_text(encoding="utf-8") != expected:
            changed.add(rel)
    
    # 检查是否新增了文件
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = str(path.relative_to(root)).replace("\\", "/")
        if rel not in normalized_setup:
            changed.add(rel)
    
    return changed


def meaningful_changes(root: Path, setup_files: dict) -> set[str]:
    """返回有意义的变更（排除会话产物）。"""
    return {
        p for p in diff_changed_files(root, setup_files)
        if p not in _IGNORED_FILES
        and not any(p.startswith(prefix) for prefix in _IGNORED_PREFIXES)
    }
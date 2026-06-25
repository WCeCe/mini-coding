"""工作区文件 diff 工具（oracle 与 pipeline 契约共用）。"""

from __future__ import annotations

from pathlib import Path

_IGNORED_CHANGE_PREFIXES = (".mini-coding-agent/",)
_IGNORED_CHANGE_FILES = frozenset({"README.md"})


def diff_changed_files(root: Path, setup_files: dict) -> set[str]:
    """相对 setup_files 有内容变更或新增的文件路径集合。"""
    changed: set[str] = set()
    normalized_setup = {str(k).replace("\\", "/"): v for k, v in (setup_files or {}).items()}
    for rel, expected in normalized_setup.items():
        path = root / rel
        if path.is_file() and path.read_text(encoding="utf-8") != expected:
            changed.add(rel)
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = str(path.relative_to(root)).replace("\\", "/")
        if rel not in normalized_setup:
            changed.add(rel)
    return changed


def meaningful_changes(root: Path, setup_files: dict) -> set[str]:
    """相对 setup 的变更，排除 agent 会话产物。"""
    return {
        p
        for p in diff_changed_files(root, setup_files)
        if p not in _IGNORED_CHANGE_FILES
        and not any(p.startswith(prefix) for prefix in _IGNORED_CHANGE_PREFIXES)
    }

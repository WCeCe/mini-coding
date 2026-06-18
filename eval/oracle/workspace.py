"""Eval 工作区搭建，搭建好项目。"""

from __future__ import annotations

from pathlib import Path


def setup_task_workspace(root: Path, task: dict) -> None:
    """写入 setup_files 与 Workspace 所需 README。"""
    (root / "README.md").write_text("eval workspace\n", encoding="utf-8")
    for rel_path, content in (task.get("setup_files") or {}).items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

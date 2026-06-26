"""工作区搭建 - 准备任务所需的初始文件。"""

from __future__ import annotations

from pathlib import Path


def setup_task_workspace(root: Path, task: dict) -> None:
    """
    将 setup_files 写入工作区。
    
    结构：
        root/
        ├── README.md
        ├── stats.py
        └── tests/
            ├── test_median.py
            └── test_mean.py
    """
    # 写入 README
    (root / "README.md").write_text("eval workspace\n", encoding="utf-8")
    
    # 写入 setup_files
    for rel_path, content in (task.get("setup_files") or {}).items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
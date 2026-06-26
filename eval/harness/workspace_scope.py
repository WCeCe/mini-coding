"""临时工作区管理器。"""

from __future__ import annotations

import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def task_workspace(task_id: str, root: Path | None = None):
    """
    创建临时工作区。
    
    用法：
        with task_workspace("median_bug") as ws:
            # ws 是临时目录路径
            pass
    """
    if root is None:
        # 在系统临时目录创建
        with tempfile.TemporaryDirectory(prefix=f"eval-{task_id}-") as td:
            yield Path(td)
    else:
        # 使用指定目录
        root.mkdir(parents=True, exist_ok=True)
        yield root
"""Pipeline / live runner 共用的隔离工作区。"""

from __future__ import annotations

import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def task_workspace(task_id: str, root: Path | None = None) -> Iterator[Path]:
    """复用外部 root，或在临时目录中跑题。"""
    if root is not None:
        yield root
        return
    with tempfile.TemporaryDirectory(prefix=f"eval-{task_id}-") as tmp:
        yield Path(tmp)

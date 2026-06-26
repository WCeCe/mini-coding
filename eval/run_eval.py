"""Eval 统一 CLI 入口。"""

from __future__ import annotations

import sys
from pathlib import Path

# 确保可以导入 mini_coding_agent
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from eval.runner.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
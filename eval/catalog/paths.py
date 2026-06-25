"""Eval 任务清单路径（单一真相源）。"""

from __future__ import annotations

from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent.parent
TASKS_DIR = EVAL_DIR / "tasks"
TASKS_PATH = TASKS_DIR / "tasks.json"

# 向后兼容：均指向统一题库
L4_TASKS_PATH = TASKS_PATH
CONTRACT_TASKS_PATH = TASKS_PATH

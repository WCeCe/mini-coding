"""Agent 环境构建器。"""

from __future__ import annotations

import os

from mini_coding_agent import MiniAgent, SessionStore, WorkspaceContext


def ensure_eval_lock_tests_env() -> None:
    """确保 lock_tests 环境变量已设置。"""
    os.environ.setdefault("HARNESS_LOCK_TESTS", "1")


def build_eval_agent(root, *, model_client, max_new_tokens: int = 512, max_steps: int = 50) -> MiniAgent:
    """
    构建 Eval 专用的 Agent。
    
    配置：
    - approval_policy="auto": 自动批准工具调用
    - enable_trace_hook=False: 禁用 trace hook
    """
    workspace = WorkspaceContext.build(root)
    store = SessionStore(root / ".mini-coding-agent" / "sessions")
    return MiniAgent(
        model_client=model_client,
        workspace=workspace,
        session_store=store,
        approval_policy="auto",
        enable_trace_hook=False,
        max_new_tokens=max_new_tokens,
        max_steps=max_steps,
    )
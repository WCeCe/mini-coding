"""Eval 跑题前 Agent 环境准备。"""

from __future__ import annotations

import os

from mini_coding_agent import MiniAgent, SessionStore, WorkspaceContext


def ensure_eval_lock_tests_env() -> None:
    os.environ.setdefault("HARNESS_LOCK_TESTS", "1")


def build_eval_agent(
    root,
    *,
    model_client,
    max_new_tokens: int = 512,
) -> MiniAgent:
    workspace = WorkspaceContext.build(root)
    store = SessionStore(root / ".mini-coding-agent" / "sessions")
    return MiniAgent(
        model_client=model_client,
        workspace=workspace,
        session_store=store,
        approval_policy="auto",
        enable_trace_hook=False,
        max_new_tokens=max_new_tokens,
    )

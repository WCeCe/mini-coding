"""Live 运行器 - 使用真实模型运行任务。"""

from __future__ import annotations

import contextlib
import io
import time

from eval.harness.agent_env import build_eval_agent, ensure_eval_lock_tests_env
from eval.harness.finalize import finalize_task_result
from eval.harness.workspace_scope import task_workspace
from eval.oracle.workspace import setup_task_workspace
from eval.runner.types import TaskRun
from mini_coding_agent.modes.graph.runner import handle_ask


def run_live_task(
    task: dict,
    *,
    model_client,
    root=None,
    max_new_tokens: int = 512,
) -> TaskRun:
    """
    使用真实模型运行单个任务。
    
    流程：
    1. 创建临时工作区
    2. Agent 执行
    3. Oracle 终判
    """
    ensure_eval_lock_tests_env()
    task_id = str(task.get("id", "unknown"))
    t0 = time.perf_counter()

    with task_workspace(task_id, root) as ws:
        return _run_in_root(
            task, ws, task_id=task_id,
            model_client=model_client,
            max_new_tokens=max_new_tokens,
            t0=t0,
        )


def _run_in_root(
    task: dict,
    root,
    *,
    task_id: str,
    model_client,
    max_new_tokens: int,
    t0: float,
) -> TaskRun:
    # 1. 搭建工作区
    setup_task_workspace(root, task)
    
    # 2. 构建 Agent
    agent = build_eval_agent(root, model_client=model_client, max_new_tokens=max_new_tokens)
    
    # 3. 执行
    stderr_buf = io.StringIO()
    answer = ""
    exception_occurred = False
    exception_msg: str | None = None
    
    try:
        with contextlib.redirect_stderr(stderr_buf):
            answer = handle_ask(agent, str(task.get("message", "")), harness_enabled=True)
    except Exception as exc:
        exception_occurred = True
        exception_msg = str(exc)

    stderr = stderr_buf.getvalue()
    
    # 4. 终结结果
    task_result = finalize_task_result(
        task=task,
        task_id=task_id,
        agent=agent,
        root=root,
        stderr_text=stderr,
        answer=answer,
        t0=t0,
        exception_occurred=exception_occurred,
        exception_msg=exception_msg,
    )
    
    return TaskRun(
        task_result=task_result,
        root=root,
        agent=agent,
        stderr=stderr,
        answer=answer,
    )
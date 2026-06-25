"""L2/L3：FakeModel 管道跑题。"""

from __future__ import annotations

import contextlib
import io
import time
from pathlib import Path

from mini_coding_agent import FakeModelClient
from mini_coding_agent.modes.graph.runner import handle_ask

from eval.harness.agent_env import build_eval_agent, ensure_eval_lock_tests_env
from eval.harness.finalize import finalize_task_result
from eval.harness.pipeline import apply_harness_contract_hints, fake_script_to_outputs
from eval.harness.workspace_scope import task_workspace
from eval.oracle.workspace import setup_task_workspace
from eval.runner.types import TaskRun

# 向后兼容 alias
PipelineRunResult = TaskRun


def run_pipeline_task(
    task: dict,
    root: Path | None = None,
    *,
    max_new_tokens: int = 512,
    strict_pipeline: bool = False,
) -> TaskRun:
    """FakeModel + fake_script 跑整链；root 省略时自动创建临时工作区。"""
    ensure_eval_lock_tests_env()
    task_id = str(task.get("id", "unknown"))
    with task_workspace(task_id, root) as ws:
        return _run_pipeline_in_root(
            task,
            ws,
            max_new_tokens=max_new_tokens,
            strict_pipeline=strict_pipeline,
        )


def _run_pipeline_in_root(
    task: dict,
    root: Path,
    *,
    max_new_tokens: int,
    strict_pipeline: bool,
) -> TaskRun:
    task_id = str(task.get("id", "unknown"))
    t0 = time.perf_counter()

    fake_script = task.get("fake_script")
    if not fake_script:
        raise ValueError(f"pipeline 模式任务 {task_id} 缺少 fake_script")

    setup_task_workspace(root, task)
    outputs = fake_script_to_outputs(fake_script)
    agent = build_eval_agent(root, model_client=FakeModelClient(outputs), max_new_tokens=max_new_tokens)
    apply_harness_contract_hints(agent, task)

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
        strict_pipeline=strict_pipeline,
    )
    return TaskRun(
        task_result=task_result,
        root=root,
        agent=agent,
        stderr=stderr,
        answer=answer,
    )

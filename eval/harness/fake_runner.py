"""Contract 运行器 - 使用 FakeModel 运行任务（契约测试）。"""

from __future__ import annotations

import contextlib
import io
import json
import time

from eval.harness.agent_env import build_eval_agent, ensure_eval_lock_tests_env
from eval.harness.finalize import finalize_task_result
from eval.harness.workspace_scope import task_workspace
from eval.oracle.workspace import setup_task_workspace
from eval.runner.types import TaskRun
from mini_coding_agent import FakeModelClient
from mini_coding_agent.modes.graph.runner import handle_ask


def run_pipeline_task(task: dict, root=None) -> TaskRun:
    """
    使用 FakeModel 运行单个任务（契约测试）。
    
    fake_script 定义了 Agent 的预期输出序列，
    用于验证 harness pipeline 是否按预期工作。
    """
    ensure_eval_lock_tests_env()
    task_id = str(task.get("id", "unknown"))
    t0 = time.perf_counter()

    with task_workspace(task_id, root) as ws:
        return _run_pipeline_in_root(task, ws, task_id=task_id, t0=t0)


def _run_pipeline_in_root(task: dict, root, *, task_id: str, t0: float) -> TaskRun:
    fake_script = task.get("fake_script")
    if not fake_script:
        raise ValueError(f"pipeline 任务 {task_id} 缺少 fake_script")

    # 1. 搭建工作区
    setup_task_workspace(root, task)
    
    # 2. 构建 FakeModel 输出序列
    outputs = _fake_script_to_outputs(fake_script)
    agent = build_eval_agent(root, model_client=FakeModelClient(outputs))
    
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


def _fake_script_to_outputs(fake_script: list[dict]) -> list[str]:
    """将 fake_script 转换为 FakeModel 输出列表。"""
    outputs: list[str] = []
    for step in fake_script:
        if "gate" in step:
            g = step["gate"]
            payload = {
                "intent_id": g.get("intent_id", "fix_bug"),
                "confidence": g.get("confidence", "high"),
            }
            outputs.append(json.dumps(payload))
        elif "patch" in step:
            p = step["patch"]
            args = json.dumps({"path": p["path"], "new_text": p["new_text"]})
            outputs.append(f'<tool>{{"name":"patch_file","args":{args}}}</tool>')
        elif "final" in step:
            outputs.append(f"<final>{step['final']}</final>")
    return outputs
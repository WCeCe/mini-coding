"""L3：管道边角场景专项断言（与 L2 共用 fake_runner）。"""

import pytest

from eval.catalog import load_pipeline_tasks
from eval.harness.pipeline import fake_script_to_outputs
from mini_coding_agent import FakeModelClient, MiniAgent, SessionStore, WorkspaceContext
from mini_coding_agent.modes.graph.nodes.locate import run_locate
from mini_coding_agent.modes.graph.planner import plan
from mini_coding_agent.modes.graph.types import HarnessContext
from mini_coding_agent.platform.wait_display import set_wait_display_enabled


@pytest.fixture(autouse=True)
def _disable_wait_display():
    set_wait_display_enabled(False)
    yield
    set_wait_display_enabled(True)


def test_architecture_locate_fails_without_valid_snippet(tmp_path):
    """无 hint 且契约要求 min_snippets 时，locate 应 fail。"""
    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
    workspace = WorkspaceContext.build(tmp_path)
    store = SessionStore(tmp_path / ".mini-coding-agent" / "sessions")
    agent = MiniAgent(
        model_client=FakeModelClient([]),
        workspace=workspace,
        session_store=store,
        approval_policy="auto",
        enable_trace_hook=False,
    )
    dag = plan("fix_bug", user_message="请修复项目中的 bug", workspace_root=tmp_path)
    ctx = HarnessContext(
        agent=agent,
        dag=dag,
        user_message="请修复项目中的 bug",
        locate_min_snippets_with_source_lines=1,
    )
    result = run_locate(ctx)
    assert result.ok is False
    assert result.message == "locate：无有效源码 snippet"


def test_bench_retry_fake_script_has_retry_buffer_outputs():
    task = next(t for t in load_pipeline_tasks() if t["id"] == "bench_retry_off_by_one")
    outputs = fake_script_to_outputs(task["fake_script"])
    assert len(outputs) >= 4


def test_bench_tasks_have_dimension_tag():
    bench = [t for t in load_pipeline_tasks() if t.get("dimension")]
    assert len(bench) >= 5

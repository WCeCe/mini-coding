"""L2：管道打通（FakeModel + Oracle，全部 pipeline 题）。"""

from pathlib import Path

import pytest

from eval.catalog import TASKS_PATH, load_pipeline_tasks, load_tasks, tasks_with_fake_script
from eval.harness.agent_env import ensure_eval_lock_tests_env
from eval.harness.fake_runner import run_pipeline_task
from eval.harness.pipeline import assert_pipeline_contract
from eval.oracle.grading import grading_error
from mini_coding_agent.index import default_db_path
from mini_coding_agent.platform.wait_display import set_wait_display_enabled

PIPELINE_TASK_IDS = tuple(t["id"] for t in load_pipeline_tasks())


def _expect_outcome_ok(task: dict) -> bool:
    arch = task.get("architecture") or {}
    if arch.get("expect_outcome_ok") is False:
        return False
    if arch.get("pipeline_must_succeed") is False and task.get("verify") == "none":
        return True
    return True


@pytest.fixture(autouse=True)
def _disable_wait_display():
    set_wait_display_enabled(False)
    yield
    set_wait_display_enabled(True)


@pytest.fixture(autouse=True)
def _eval_lock_tests_like_live():
    ensure_eval_lock_tests_env()


def test_unified_tasks_file_exists():
    assert TASKS_PATH.is_file()


@pytest.mark.parametrize("task_id", PIPELINE_TASK_IDS)
def test_pipeline_contract_and_grading(task_id: str, tmp_path: Path):
    task = next(t for t in load_pipeline_tasks() if t["id"] == task_id)
    assert task.get("fake_script"), f"{task_id} 缺少 fake_script"
    assert task.get("architecture"), f"{task_id} 缺少 architecture"

    if task_id == "bench_no_rig_search":
        (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
        assert not default_db_path(tmp_path).exists()

    run = run_pipeline_task(task, tmp_path)
    contract = assert_pipeline_contract(task, run.agent, run.stderr, tmp_path)
    assert contract.pipeline_ok, "\n".join(contract.failures)

    expect_outcome = _expect_outcome_ok(task)
    if expect_outcome:
        grading_err, _ = grading_error(tmp_path, task)
        assert grading_err is None, grading_err
        assert run.task_result.outcome_ok, run.task_result.reason
    else:
        assert not run.task_result.outcome_ok, f"{task_id} 负路径应 outcome fail"


def test_pipeline_suite_covers_all_fake_script_tasks():
    ids = {t["id"] for t in tasks_with_fake_script(load_tasks())}
    assert len(ids) == 20

"""L1 harness：契约负路径（FakeModel，无 LLM）。"""

from pathlib import Path

import pytest

from eval.catalog import load_pipeline_tasks
from eval.harness.fake_runner import run_pipeline_task
from eval.harness.pipeline import assert_pipeline_contract
from eval.harness.agent_env import ensure_eval_lock_tests_env
from mini_coding_agent.platform.wait_display import set_wait_display_enabled

NEGATIVE_CASES = {
    "bench_gate_low_confidence": {"expect_pipeline_ok": True},
    "bench_locate_no_snippet_fail": {"expect_pipeline_ok": True},
    "bench_generate_protocol_reject": {"expect_pipeline_ok": True, "expect_outcome_ok": False},
    "bench_generate_policy_block": {"expect_pipeline_ok": True, "expect_outcome_ok": False},
    "bench_retry_exhausted": {"expect_pipeline_ok": True, "expect_outcome_ok": False},
    "bench_gate_malformed_json": {"expect_pipeline_ok": True},
    "bench_gate_wrong_intent_ops": {"expect_pipeline_ok": True},
}


@pytest.fixture(autouse=True)
def _disable_wait_display():
    set_wait_display_enabled(False)
    yield
    set_wait_display_enabled(True)


@pytest.fixture(autouse=True)
def _eval_lock_tests_like_live():
    ensure_eval_lock_tests_env()


@pytest.mark.parametrize("task_id", sorted(NEGATIVE_CASES))
def test_negative_contract_pipeline(task_id: str, tmp_path: Path):
    task = next(t for t in load_pipeline_tasks() if t["id"] == task_id)
    expected = NEGATIVE_CASES[task_id]
    run = run_pipeline_task(task, tmp_path)
    contract = assert_pipeline_contract(task, run.agent, run.stderr, tmp_path)
    assert contract.pipeline_ok == expected["expect_pipeline_ok"], "\n".join(contract.failures)
    if "expect_outcome_ok" in expected:
        assert run.task_result.outcome_ok == expected["expect_outcome_ok"], run.task_result.reason

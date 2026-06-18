"""L1：结构化 harness-event 解析与 taxonomy 集成。"""

import json

from eval.runner.taxonomy import (
    build_observability,
    infer_failure_type,
    parse_harness_steps,
    pipeline_failure_reported,
    resolve_failure_outcome,
)
from mini_coding_agent.platform.harness_events import (
    EVENT_PREFIX,
    emit_harness_event,
    failure_type_from_events,
    infer_node_failure_code,
    parse_harness_events,
)


def test_parse_harness_events_ignores_other_lines(capsys):
    emit_harness_event({"type": "node_fail", "node": "generate", "code": "generate_protocol"})
    stderr = capsys.readouterr().err
    assert parse_harness_events(stderr)[0]["code"] == "generate_protocol"
    assert parse_harness_events("[gate] route=open\n" + stderr)


def test_infer_node_failure_code_generate_protocol():
    assert infer_node_failure_code("generate", "generate 须返回 tool 调用") == "generate_protocol"


def test_infer_failure_type_prefers_structured_event():
    stderr = EVENT_PREFIX + json.dumps(
        {"type": "node_fail", "node": "generate", "code": "generate_patch_match"},
        ensure_ascii=False,
    )
    assert infer_failure_type({}, stderr, None, {}) == "generate_patch_match"


def test_infer_failure_type_fallback_open_event():
    stderr = EVENT_PREFIX + json.dumps({"type": "fallback_open"}, ensure_ascii=False)
    assert infer_failure_type({}, stderr, None, {}) == "fallback_open"


def test_infer_failure_type_legacy_chinese_still_works():
    stderr = "old_text 恰好出现 1 次，实际出现 0 次"
    assert infer_failure_type({}, stderr, None, {}) == "generate_patch_match"


def test_pipeline_failure_reported_from_event():
    stderr = EVENT_PREFIX + json.dumps({"type": "pipeline_fail", "reason": "locate fail"}, ensure_ascii=False)
    assert pipeline_failure_reported(stderr, "其他回答")


def test_resolve_failure_outcome_pipeline_event(capsys):
    emit_harness_event({"type": "pipeline_fail", "reason": "verify fail"})
    stderr = capsys.readouterr().err
    outcome = resolve_failure_outcome(
        session={},
        stderr=stderr,
        task={},
        root=__import__("pathlib").Path("."),
        grading_err=None,
        step_hint=None,
        outcome_ok=False,
        pipeline_ok=None,
        open_fallback=False,
        answer="模型回答",
        exception_occurred=False,
        exception_msg=None,
        strict_pipeline=False,
    )
    assert outcome.failure_step == "pipeline"
    assert "流水线失败" in (outcome.reason or "")


def test_build_observability_includes_events(capsys):
    emit_harness_event({"type": "node_fail", "node": "verify", "code": "verify_pytest"})
    stderr = capsys.readouterr().err

    class _Agent:
        session = {"harness_trace": []}

    obs = build_observability(_Agent(), stderr)
    assert obs["harness_events"][0]["code"] == "verify_pytest"
    assert parse_harness_steps(stderr) == []

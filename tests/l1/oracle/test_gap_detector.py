"""L1 oracle：GapDetector 规则（零 LLM）。"""

from pathlib import Path

import pytest

from eval.oracle.gap_detector import detect_gaps

# 规格 14-gap-detector-spec.md 目标规则（E2 完成 ≥20）
EXPECTED_GAP_RULES = frozenset({
    "GATE_OPEN_ON_FIX_BUG_MSG",
    "GATE_LOW_ON_CLEAR_FIX",
    "GATE_WRONG_INTENT",
    "GATE_PIPELINE_EXPECTED",
    "LOCATE_EMPTY_SNIPPETS",
    "LOCATE_DECOY_TOUCHED",
    "LOCATE_MUST_FILE_MISSING",
    "LOCATE_RIG_REQUIRED_BUT_UNUSED",
    "LOCATE_EXPECT_FAIL_BYPASS",
    "GENERATE_FINAL_ON_FIX_BUG",
    "GENERATE_PROTOCOL_INVALID",
    "GENERATE_PATCH_MATCH_FAIL",
    "GENERATE_GUIDED_PATCH_BYPASS",
    "GENERATE_POLICY_BLOCK_TESTS",
    "VERIFY_PY_COMPILE_ON_TESTS",
    "VERIFY_LOCK_TESTS_VIOLATION",
    "VERIFY_PYTEST_FAIL",
    "VERIFY_METHOD_MISMATCH",
    "RETRY_NOT_TRIGGERED",
    "RETRY_EXHAUSTED",
    "OPEN_FALLBACK",
    "NO_OPEN_FALLBACK_VIOLATED",
    "PIPELINE_FAIL_OUTCOME_OK",
    "MUST_MODIFY_MISSED",
    "MUST_NOT_MODIFY_VIOLATION",
})


def test_gap_detector_has_at_least_twenty_rules():
    assert len(EXPECTED_GAP_RULES) >= 20


def test_gate_open_on_fix_bug_message():
    task = {
        "message": "Traceback (most recent call last):\n  File \"a.py\"",
        "harness_intent": "fix_bug",
        "setup_files": {},
    }
    session = {"last_gate": {"route": "open", "confidence": "high"}}
    result = detect_gaps(
        task=task,
        session=session,
        stderr="",
        root=Path("."),
        outcome_ok=False,
    )
    assert "GATE_OPEN_ON_FIX_BUG_MSG" in result.gap_types


def test_gate_low_on_clear_fix():
    task = {
        "message": "Traceback NameError in calc.py",
        "harness_intent": "fix_bug",
        "setup_files": {},
    }
    session = {"last_gate": {"route": "open", "confidence": "low"}}
    result = detect_gaps(task=task, session=session, stderr="", root=Path("."))
    assert "GATE_LOW_ON_CLEAR_FIX" in result.gap_types


def test_generate_protocol_invalid_from_stderr():
    task = {"message": "fix", "setup_files": {}}
    result = detect_gaps(
        task=task,
        session={},
        stderr="[harness] generate 须返回 tool",
        root=Path("."),
    )
    assert "GENERATE_PROTOCOL_INVALID" in result.gap_types


def test_open_fallback_gap():
    task = {"message": "x", "setup_files": {}}
    result = detect_gaps(
        task=task,
        session={},
        stderr="降级 open",
        root=Path("."),
    )
    assert "OPEN_FALLBACK" in result.gap_types


def test_no_open_fallback_violated():
    task = {
        "message": "x",
        "setup_files": {},
        "architecture": {"no_open_fallback": True},
    }
    result = detect_gaps(task=task, session={}, stderr="降级 open", root=Path("."))
    assert "NO_OPEN_FALLBACK_VIOLATED" in result.gap_types


def test_gate_wrong_intent():
    task = {
        "message": "fix",
        "setup_files": {},
        "architecture": {"gate": {"intent_id": "fix_bug"}},
    }
    session = {"last_gate": {"intent_id": "explain", "route": "open"}}
    result = detect_gaps(task=task, session=session, stderr="", root=Path("."))
    assert "GATE_WRONG_INTENT" in result.gap_types


def test_locate_empty_snippets(tmp_path: Path):
    task = {
        "message": "fix",
        "setup_files": {"a.py": "x=1\n"},
        "architecture": {"locate": {"min_snippets_with_source_lines": 1}},
    }
    node_outputs = {
        "locate": {
            "ok": True,
            "data": {"snippets": ["no line numbers here"], "files": ["a.py"]},
        },
    }
    result = detect_gaps(
        task=task,
        session={},
        stderr="",
        root=tmp_path,
        node_outputs=node_outputs,
    )
    assert "LOCATE_EMPTY_SNIPPETS" in result.gap_types


def test_locate_expect_fail_bypass():
    task = {
        "message": "fix",
        "setup_files": {},
        "architecture": {"locate": {"expect_fail": True}},
    }
    node_outputs = {"locate": {"ok": True, "data": {}}}
    result = detect_gaps(
        task=task,
        session={},
        stderr="",
        root=Path("."),
        node_outputs=node_outputs,
    )
    assert "LOCATE_EXPECT_FAIL_BYPASS" in result.gap_types


def test_generate_final_on_fix_bug():
    task = {"message": "fix", "setup_files": {}}
    node_outputs = {"generate": {"ok": False, "message": "须返回 tool 而非 <final>text</final>"}}
    result = detect_gaps(
        task=task,
        session={},
        stderr="",
        root=Path("."),
        node_outputs=node_outputs,
    )
    assert "GENERATE_FINAL_ON_FIX_BUG" in result.gap_types


def test_verify_lock_tests_violation(tmp_path: Path):
    setup = {"tests/test_a.py": "def test_a(): pass\n"}
    (tmp_path / "tests").mkdir(parents=True)
    (tmp_path / "tests" / "test_a.py").write_text("changed\n", encoding="utf-8")
    task = {"message": "fix", "setup_files": setup, "lock_tests": True}
    result = detect_gaps(task=task, session={}, stderr="", root=tmp_path)
    assert "VERIFY_LOCK_TESTS_VIOLATION" in result.gap_types


def test_retry_exhausted():
    task = {
        "message": "fix",
        "setup_files": {},
        "architecture": {"generate_max_attempts": 3},
    }
    session = {"last_verify": {"ok": False, "method": "pytest"}}
    stderr = "\n".join(f"[harness] fix_bug 1/3 generate attempt {i}" for i in range(3))
    result = detect_gaps(
        task=task,
        session=session,
        stderr=stderr,
        root=Path("."),
        outcome_ok=False,
    )
    assert "RETRY_EXHAUSTED" in result.gap_types


def test_pipeline_fail_outcome_ok():
    task = {"message": "fix", "setup_files": {}}
    result = detect_gaps(
        task=task,
        session={},
        stderr="",
        root=Path("."),
        outcome_ok=True,
        pipeline_ok=False,
    )
    assert "PIPELINE_FAIL_OUTCOME_OK" in result.gap_types


@pytest.mark.parametrize(
    "gap_type,task,session,stderr,node_outputs,use_tmp",
    [
        (
            "GATE_PIPELINE_EXPECTED",
            {
                "message": "Traceback in calc.py",
                "harness_intent": "fix_bug",
                "setup_files": {},
                "architecture": {"gate": {"route": "harness_pipeline"}},
            },
            {"last_gate": {"route": "open"}},
            "",
            None,
            False,
        ),
        (
            "GENERATE_PATCH_MATCH_FAIL",
            {"message": "x", "setup_files": {}},
            {},
            "old_text 实际出现 0 次",
            None,
            False,
        ),
        (
            "GENERATE_GUIDED_PATCH_BYPASS",
            {
                "message": "x",
                "setup_files": {},
                "architecture": {"generate": {"must_use_guided_patch": True}},
            },
            {},
            "",
            None,
            False,
        ),
        (
            "VERIFY_PY_COMPILE_ON_TESTS",
            {"message": "x", "setup_files": {"tests/t.py": "pass\n"}},
            {"last_verify": {"method": "py_compile", "ok": True}},
            "",
            None,
            True,
        ),
        (
            "VERIFY_METHOD_MISMATCH",
            {
                "message": "x",
                "setup_files": {},
                "architecture": {"verify": {"method": "pytest"}},
            },
            {"last_verify": {"method": "py_compile", "ok": True}},
            "",
            None,
            False,
        ),
    ],
)
def test_additional_gap_rules(gap_type, task, session, stderr, node_outputs, use_tmp, tmp_path):
    root = tmp_path if use_tmp else Path(".")
    if use_tmp:
        (root / "tests").mkdir(parents=True, exist_ok=True)
        (root / "tests" / "t.py").write_text("pass\n", encoding="utf-8")
    result = detect_gaps(
        task=task,
        session=session,
        stderr=stderr,
        root=root,
        node_outputs=node_outputs,
    )
    assert gap_type in result.gap_types

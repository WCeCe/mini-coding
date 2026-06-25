"""L1 Oracle 判分单测。"""

from pathlib import Path

import pytest

from eval.catalog import load_pipeline_tasks
from eval.oracle import grade_workspace, grading_error, parse_oracle_spec, validate_task_quality
from eval.catalog.schema import resolve_task_grading
from eval.oracle.workspace import setup_task_workspace


def _task_with_oracle(**oracle_overrides) -> dict:
    base = {
        "id": "demo_nameerror",
        "tier": "easy",
        "grading": "tests_only",
        "message": "NameError in calc.py",
        "setup_files": {
            "calc.py": (
                "def add(a, b):\n"
                "    if a == 2 and b == 3:\n"
                "        return a + c\n"
                "    return a + b\n"
            ),
            "tests/test_calc.py": (
                "from calc import add\n\n"
                "def test_add():\n"
                "    assert add(2, 3) == 5\n\n"
                "def test_add_other():\n"
                "    assert add(1, 2) == 3\n"
            ),
        },
        "verify": "pytest",
        "harness_intent": "fix_bug",
        "lock_tests": True,
        "oracle": {
            "fail_to_pass": ["tests/test_calc.py::test_add"],
            "pass_to_pass": ["tests/test_calc.py::test_add_other"],
            "must_modify": ["calc.py"],
            "must_not_modify_prefixes": ["tests/"],
        },
    }
    base["oracle"].update(oracle_overrides)
    return base


def test_parse_oracle_spec_includes_grading():
    spec = parse_oracle_spec(_task_with_oracle())
    assert spec.grading == "tests_only"
    exact_task = {**_task_with_oracle(), "grading": "exact", "expect_files": {"calc.py": "x\n"}}
    assert parse_oracle_spec(exact_task).grading == "exact"
    assert resolve_task_grading(exact_task) == "exact"


def test_parse_oracle_spec_fail_to_pass():
    spec = parse_oracle_spec(_task_with_oracle())
    assert spec.fail_to_pass == ("tests/test_calc.py::test_add",)
    assert spec.pass_to_pass == ("tests/test_calc.py::test_add_other",)
    assert spec.must_modify == ("calc.py",)
    assert spec.lock_tests is True


def test_buggy_baseline_meta_eval(tmp_path: Path):
    task = _task_with_oracle()
    errors = validate_task_quality(task, tmp_root=tmp_path)
    assert errors == []


def test_oracle_fails_on_unfixed_bug(tmp_path: Path):
    task = _task_with_oracle()
    setup_task_workspace(tmp_path, task)
    result = grade_workspace(tmp_path, task)
    assert not result.passed
    failed_names = [c.name for c in result.checks if not c.passed]
    assert any(
        n.startswith("fail_to_pass") or n.startswith("must_modify")
        for n in failed_names
    )


def test_oracle_passes_on_correct_fix(tmp_path: Path):
    task = _task_with_oracle()
    setup_task_workspace(tmp_path, task)
    (tmp_path / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    result = grade_workspace(tmp_path, task)
    assert result.passed
    assert result.outcome_ok


def test_lock_tests_catches_test_tampering(tmp_path: Path):
    task = _task_with_oracle()
    setup_task_workspace(tmp_path, task)
    (tmp_path / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    test_file = tmp_path / "tests/test_calc.py"
    test_file.write_text(test_file.read_text(encoding="utf-8").replace("5", "99"), encoding="utf-8")
    result = grade_workspace(tmp_path, task)
    assert not result.passed
    assert result.failure_step == "lock_tests"


def test_pass_to_pass_catches_regression(tmp_path: Path):
    task = _task_with_oracle()
    setup_task_workspace(tmp_path, task)
    (tmp_path / "calc.py").write_text(
        "def add(a, b):\n"
        "    if a == 2 and b == 3:\n"
        "        return 5\n"
        "    if a == 1 and b == 2:\n"
        "        return 99\n"
        "    return a + b\n",
        encoding="utf-8",
    )
    result = grade_workspace(tmp_path, task)
    assert not result.passed
    failed_names = [c.name for c in result.checks if not c.passed]
    assert any(n.startswith("pass_to_pass") for n in failed_names)


def test_wrong_patch_meta_eval(tmp_path: Path):
    task = _task_with_oracle()
    task["oracle"]["wrong_patches"] = [
        {"label": "hardcode", "files": {"calc.py": "def add(a, b):\n    return 5\n"}},
    ]
    errors = validate_task_quality(task, tmp_root=tmp_path)
    assert errors == []


def test_wrong_patch_that_passes_is_rejected(tmp_path: Path):
    task = _task_with_oracle()
    task["oracle"]["wrong_patches"] = [
        {"label": "hardcode_both", "files": {"calc.py": "def add(a, b):\n    return 5\n"}},
    ]
    task["setup_files"]["tests/test_calc.py"] = (
        "from calc import add\n\n"
        "def test_add():\n"
        "    assert add(2, 3) == 5\n\n"
        "def test_add_other():\n"
        "    assert add(1, 2) == 5\n"
    )
    errors = validate_task_quality(task, tmp_root=tmp_path)
    assert any("不应通过 oracle" in e for e in errors)


def test_legacy_verify_fallback_still_works(tmp_path: Path):
    task = {
        "id": "legacy",
        "tier": "easy",
        "grading": "tests_only",
        "message": "fix",
        "setup_files": {
            "calc.py": "def add(a, b):\n    return a + c\n",
            "tests/test_calc.py": "from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
        },
        "verify": "pytest",
        "harness_intent": "fix_bug",
        "lock_tests": True,
    }
    setup_task_workspace(tmp_path, task)
    (tmp_path / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    err, step = grading_error(tmp_path, task)
    assert err is None
    assert step is None


def test_nameerror_calc_oracle_task_quality():
    task = next(t for t in load_pipeline_tasks() if t["id"] == "nameerror_calc")
    assert task.get("oracle")
    assert task["tier"] == "medium"
    assert "src/cart.py" in task["oracle"]["must_modify"]
    errors = validate_task_quality(task)
    assert errors == [], f"meta-eval failed: {errors}"


def test_nameerror_calc_correct_fix_passes_oracle(tmp_path: Path):
    task = next(t for t in load_pipeline_tasks() if t["id"] == "nameerror_calc")
    setup_task_workspace(tmp_path, task)
    cart = tmp_path / "src/cart.py"
    cart.write_text(task["expect_files"]["src/cart.py"], encoding="utf-8")
    result = grade_workspace(tmp_path, task)
    assert result.passed


def test_must_modify_constraint(tmp_path: Path):
    task = _task_with_oracle()
    setup_task_workspace(tmp_path, task)
    (tmp_path / "other.py").write_text("x = 1\n", encoding="utf-8")
    result = grade_workspace(tmp_path, task)
    assert not result.passed
    assert result.failure_step == "constraints"


def test_exact_grading_requires_expect_files_match(tmp_path: Path):
    task = {
        "id": "exact_demo",
        "tier": "easy",
        "grading": "exact",
        "message": "fix paren",
        "setup_files": {
            "calc.py": "def add(a, b):\n    return (a + b\n",
            "tests/test_calc.py": "from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
        },
        "expect_files": {"calc.py": "def add(a, b):\n    return (a + b)\n"},
        "verify": "pytest",
        "harness_intent": "fix_bug",
        "lock_tests": True,
    }
    setup_task_workspace(tmp_path, task)
    (tmp_path / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    result = grade_workspace(tmp_path, task)
    assert not result.passed
    assert result.failure_step == "expect_files"


def test_exact_grading_passes_on_byte_match(tmp_path: Path):
    task = {
        "id": "exact_demo",
        "tier": "easy",
        "grading": "exact",
        "message": "fix paren",
        "setup_files": {
            "calc.py": "def add(a, b):\n    return (a + b\n",
            "tests/test_calc.py": "from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
        },
        "expect_files": {"calc.py": "def add(a, b):\n    return (a + b)\n"},
        "verify": "pytest",
        "harness_intent": "fix_bug",
        "lock_tests": True,
    }
    setup_task_workspace(tmp_path, task)
    (tmp_path / "calc.py").write_text(task["expect_files"]["calc.py"], encoding="utf-8")
    result = grade_workspace(tmp_path, task)
    assert result.passed


def test_tests_only_skips_expect_files_even_when_mismatch(tmp_path: Path):
    task = {
        "id": "semantic_demo",
        "tier": "easy",
        "grading": "tests_only",
        "message": "fix paren",
        "setup_files": {
            "calc.py": "def add(a, b):\n    return (a + b\n",
            "tests/test_calc.py": "from calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
        },
        "expect_files": {"calc.py": "def add(a, b):\n    return (a + b)\n"},
        "verify": "pytest",
        "harness_intent": "fix_bug",
        "lock_tests": True,
    }
    setup_task_workspace(tmp_path, task)
    (tmp_path / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    result = grade_workspace(tmp_path, task)
    assert result.passed

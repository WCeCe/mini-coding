"""L1：platform/test_lock 纯文件系统 lock_tests。"""

from pathlib import Path

from mini_coding_agent.platform.test_lock import (
    check_lock_tests_from_setup,
    check_tests_snapshot_unchanged,
    is_under_tests,
)


def test_is_under_tests():
    assert is_under_tests("tests/test_foo.py")
    assert is_under_tests("tests")
    assert not is_under_tests("src/foo.py")


def test_lock_tests_from_setup_detects_tampering(tmp_path: Path):
    setup = {
        "calc.py": "x = 1\n",
        "tests/test_calc.py": "assert True\n",
    }
    (tmp_path / "calc.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_calc.py").write_text("assert False\n", encoding="utf-8")
    err = check_lock_tests_from_setup(tmp_path, setup)
    assert err is not None
    assert "修改" in err


def test_lock_tests_from_setup_passes_when_unchanged(tmp_path: Path):
    setup = {
        "tests/test_calc.py": "assert True\n",
    }
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_calc.py").write_text("assert True\n", encoding="utf-8")
    assert check_lock_tests_from_setup(tmp_path, setup) is None


def test_lock_tests_skips_when_no_tests_in_setup(tmp_path: Path):
    assert check_lock_tests_from_setup(tmp_path, {"calc.py": "x\n"}) is None


def test_snapshot_detects_new_test_file(tmp_path: Path):
    baseline = {"tests/test_a.py": "a\n"}
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_a.py").write_text("a\n", encoding="utf-8")
    (tmp_path / "tests/test_b.py").write_text("b\n", encoding="utf-8")
    err = check_tests_snapshot_unchanged(tmp_path, baseline)
    assert err is not None
    assert "新文件" in err

"""Oracle-first eval：判分与题目质量校验。"""

from eval.oracle.grading import grade_workspace, grading_error, lock_tests_error
from eval.oracle.meta.task_quality import validate_task_quality
from eval.oracle.spec import parse_oracle_spec, validate_oracle_spec
from eval.oracle.types import CheckResult, GradingResult, OracleSpec
from eval.oracle.workspace import setup_task_workspace

__all__ = [
    "CheckResult",
    "GradingResult",
    "OracleSpec",
    "grade_workspace",
    "grading_error",
    "lock_tests_error",
    "parse_oracle_spec",
    "setup_task_workspace",
    "validate_oracle_spec",
    "validate_task_quality",
]

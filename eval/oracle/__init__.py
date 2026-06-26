"""Oracle - 终判工作区是否通过。"""

from eval.oracle.grading import grade_workspace, grading_error
from eval.oracle.spec import parse_oracle_spec
from eval.oracle.types import CheckResult, GradingResult, OracleSpec

__all__ = [
    "grade_workspace",
    "grading_error",
    "parse_oracle_spec",
    "CheckResult",
    "GradingResult",
    "OracleSpec",
]
"""出题阶段 meta-eval：buggy 基线 + 错误 patch 必须 fail。"""

from __future__ import annotations

from pathlib import Path

from eval.oracle.oracles.pytest_oracle import probe_pytest_nodes
from eval.oracle.spec import parse_oracle_spec, validate_oracle_spec
from eval.oracle.types import OracleSpec
from eval.oracle.workspace import setup_task_workspace


def validate_task_quality(task: dict, *, tmp_root: Path | None = None) -> list[str]:
    """校验题目 oracle 是否有判别力。返回错误列表，空 = 合格。"""
    errors: list[str] = []
    task_id = task.get("id", "<unknown>")
    spec = parse_oracle_spec(task)
    errors.extend(validate_oracle_spec(spec, task_id))

    if spec.fail_to_pass or spec.pass_to_pass:
        errors.extend(_validate_buggy_baseline(task, spec, task_id, tmp_root))

    wrong_patches = task.get("oracle", {}).get("wrong_patches") or task.get("wrong_patches") or []
    if wrong_patches:
        errors.extend(_validate_wrong_patches(task, wrong_patches, task_id, tmp_root))

    return errors


def _validate_buggy_baseline(
    task: dict,
    spec: OracleSpec,
    task_id: str,
    tmp_root: Path | None,
) -> list[str]:
    """有 bug 的初始工作区：fail_to_pass 应挂，pass_to_pass 应过。"""
    from tempfile import TemporaryDirectory

    errors: list[str] = []
    ctx = TemporaryDirectory() if tmp_root is None else None
    root = tmp_root or Path(ctx.__enter__())  # type: ignore[union-attr]

    try:
        setup_task_workspace(root, task)
        if spec.fail_to_pass:
            probe = probe_pytest_nodes(root, list(spec.fail_to_pass))
            still_pass = [nid for nid, ok in probe.items() if ok]
            if still_pass:
                errors.append(
                    f"task {task_id}: buggy 基线上 fail_to_pass 不应通过：{still_pass}",
                )
        if spec.pass_to_pass:
            probe = probe_pytest_nodes(root, list(spec.pass_to_pass))
            failed = [nid for nid, ok in probe.items() if not ok]
            if failed:
                errors.append(
                    f"task {task_id}: buggy 基线上 pass_to_pass 应通过：{failed}",
                )
    finally:
        if ctx is not None:
            ctx.__exit__(None, None, None)

    return errors


def _validate_wrong_patches(
    task: dict,
    wrong_patches: list[dict],
    task_id: str,
    tmp_root: Path | None,
) -> list[str]:
    """已知错误修法应用后，oracle 必须 fail。"""
    from tempfile import TemporaryDirectory

    from eval.oracle.grading import grade_workspace

    errors: list[str] = []
    for i, wp in enumerate(wrong_patches):
        ctx = TemporaryDirectory() if tmp_root is None else None
        root = tmp_root or Path(ctx.__enter__())  # type: ignore[union-attr]
        try:
            setup_task_workspace(root, task)
            for rel, content in (wp.get("files") or {}).items():
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            result = grade_workspace(root, task)
            if result.passed:
                label = wp.get("label", f"wrong_patch[{i}]")
                errors.append(f"task {task_id}: 错误 patch {label!r} 不应通过 oracle")
        finally:
            if ctx is not None:
                ctx.__exit__(None, None, None)
    return errors

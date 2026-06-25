"""Eval 任务 JSON 基础 schema 校验（与层无关的公共字段）。"""

from __future__ import annotations

VALID_TIERS = frozenset({"easy", "medium", "hard"})
VALID_GRADINGS = frozenset({"exact", "tests_only"})
VALID_DIMENSIONS = frozenset({
    "retry", "decoy", "gate_boundary", "no_rig", "multi_file",
    "explain_path", "refactor_plan", "ops_allowlist", "generate_new_file",
    # 波次 E2 契约 bench
    "gate_low", "locate_fail", "protocol_reject", "py_compile_only",
    "gate_malformed", "policy_block", "guided_patch", "rig_required",
    "retry_exhausted", "gate_wrong_intent", "write_file", "symptom_guard",
    "slots_hint",
})
VALID_SUITES = frozenset({"contract", "live-arch", "live-cap", "comparative"})
VALID_STRESS = frozenset({
    "requires_verify_retry",
    "requires_rig_neighbor",
    "requires_decoy_resistance",
    "requires_no_file_hint",
    "requires_lock_tests",
    "requires_partial_test_pass",
    "requires_gate_precision",
    "requires_multi_file_root",
})
VALID_VERIFY_METHODS = frozenset({"pytest", "py_compile", "lock_tests", "none"})
VALID_ARCH_VERIFY_METHODS = frozenset({"pytest", "py_compile", "lock_tests"})


def resolve_task_grading(task: dict) -> str:
    """终判模式：显式 grading 优先；缺省时 expect_files → exact，否则 tests_only。"""
    explicit = task.get("grading")
    if explicit in VALID_GRADINGS:
        return explicit
    if task.get("expect_files"):
        return "exact"
    return "tests_only"


def validate_task(task: dict) -> list[str]:
    """返回校验错误列表；空列表表示合法。"""
    errors: list[str] = []
    task_id = task.get("id", "<unknown>")

    for key in ("id", "tier", "grading", "message", "setup_files", "verify", "harness_intent"):
        if key not in task:
            errors.append(f"缺少必填字段 {key!r}")

    tier = task.get("tier")
    if tier is not None and tier not in VALID_TIERS:
        errors.append(f"tier 无效：{tier!r}")

    grading = task.get("grading")
    if grading is not None and grading not in VALID_GRADINGS:
        errors.append(f"grading 无效：{grading!r}")

    verify = task.get("verify")
    if verify is not None and verify not in VALID_VERIFY_METHODS:
        errors.append(f"verify 无效：{verify!r}")

    dimension = task.get("dimension")
    if dimension is not None and dimension not in VALID_DIMENSIONS:
        errors.append(f"dimension 无效：{dimension!r}")

    suites = task.get("suites")
    if suites is not None:
        if not isinstance(suites, list):
            errors.append("suites 须为数组")
        else:
            for s in suites:
                if s not in VALID_SUITES:
                    errors.append(f"suites 含无效值：{s!r}")

    stress = task.get("stress")
    if stress is not None:
        if not isinstance(stress, list):
            errors.append("stress 须为数组")
        else:
            for s in stress:
                if s not in VALID_STRESS:
                    errors.append(f"stress 含无效值：{s!r}")

    if grading == "exact" and not task.get("expect_files"):
        errors.append("grading=exact 须含 expect_files")

    arch = task.get("architecture")
    if arch is not None:
        if not isinstance(arch, dict):
            errors.append("architecture 须为 object")
        else:
            errors.extend(_validate_architecture(arch, task_id))

    fake_script = task.get("fake_script")
    if fake_script is not None:
        if not isinstance(fake_script, list):
            errors.append("fake_script 须为数组")
        else:
            for i, step in enumerate(fake_script):
                if not isinstance(step, dict) or len(step) != 1:
                    errors.append(f"fake_script[{i}] 须为单键步骤对象")

    return errors


def _validate_architecture(arch: dict, task_id: str) -> list[str]:
    errors: list[str] = []
    gate = arch.get("gate")
    if gate is not None and not isinstance(gate, dict):
        errors.append("architecture.gate 须为 object")

    locate = arch.get("locate")
    if locate is not None:
        if not isinstance(locate, dict):
            errors.append("architecture.locate 须为 object")
        elif "must_include_files" in locate and not isinstance(locate["must_include_files"], list):
            errors.append("architecture.locate.must_include_files 须为数组")

    verify_arch = arch.get("verify")
    if verify_arch is not None:
        if not isinstance(verify_arch, dict):
            errors.append("architecture.verify 须为 object")
        else:
            method = verify_arch.get("method")
            if method is not None and method not in VALID_ARCH_VERIFY_METHODS:
                errors.append(f"architecture.verify.method 无效：{method!r}")

    for list_key in ("must_modify", "must_not_modify", "must_not_modify_prefixes"):
        val = arch.get(list_key)
        if val is not None and not isinstance(val, list):
            errors.append(f"architecture.{list_key} 须为数组")

    return errors

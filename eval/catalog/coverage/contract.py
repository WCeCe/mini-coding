"""契约侧路径覆盖矩阵：槽位 → 现有 task_id（波次 E2 全满）。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ContractCoverageSlot:
    """Harness 单条路径/维度的契约覆盖槽。"""

    slot_id: str
    stage: str
    description: str
    task_id: str | None = None
    dimension: str | None = None


CONTRACT_COVERAGE: tuple[ContractCoverageSlot, ...] = (
    ContractCoverageSlot(
        "gate.fix_bug_high",
        "gate",
        "fix_bug + high confidence → harness_pipeline",
        task_id="nameerror_calc",
    ),
    ContractCoverageSlot(
        "gate.explain_boundary",
        "gate",
        "explain 问句不误入 fix_bug",
        task_id="bench_gate_explain_boundary",
        dimension="gate_boundary",
    ),
    ContractCoverageSlot(
        "gate.low_confidence",
        "gate",
        "confidence=low 时不应走 pipeline",
        task_id="bench_gate_low_confidence",
        dimension="gate_low",
    ),
    ContractCoverageSlot(
        "locate.traceback_path",
        "locate",
        "traceback 路径 → slots 文件 hint",
        task_id="bench_off_by_one_slots_hint",
        dimension="slots_hint",
    ),
    ContractCoverageSlot(
        "locate.min_snippets",
        "locate",
        "snippet 须含源码行",
        task_id="nameerror_calc",
    ),
    ContractCoverageSlot(
        "locate.decoy_file",
        "locate",
        "不被相似 decoy 文件误导",
        task_id="bench_decoy_calc_backup",
        dimension="decoy",
    ),
    ContractCoverageSlot(
        "locate.no_rig_fallback",
        "locate",
        "无 RIG index 时 search/路径回退",
        task_id="bench_no_rig_search",
        dimension="no_rig",
    ),
    ContractCoverageSlot(
        "locate.no_valid_snippet_fail",
        "locate",
        "无有效 snippet 时节点 fail",
        task_id="bench_locate_no_snippet_fail",
        dimension="locate_fail",
    ),
    ContractCoverageSlot(
        "generate.guided_patch",
        "generate",
        "patch_file 成功写入（7.2 guided）",
        task_id="bench_generate_guided_patch",
        dimension="guided_patch",
    ),
    ContractCoverageSlot(
        "generate.retry_after_verify",
        "generate",
        "verify fail → 回退 generate 重试",
        task_id="bench_retry_off_by_one",
        dimension="retry",
    ),
    ContractCoverageSlot(
        "generate.protocol_reject",
        "generate",
        "非法 protocol 输出被拒绝",
        task_id="bench_generate_protocol_reject",
        dimension="protocol_reject",
    ),
    ContractCoverageSlot(
        "verify.pytest",
        "verify",
        "pytest 终判",
        task_id="off_by_one_sum",
    ),
    ContractCoverageSlot(
        "verify.lock_tests",
        "verify",
        "tests/ 不可被修改",
        task_id="off_by_one_sum",
    ),
    ContractCoverageSlot(
        "verify.py_compile",
        "verify",
        "py_compile 终判路径",
        task_id="bench_verify_py_compile",
        dimension="py_compile_only",
    ),
    ContractCoverageSlot(
        "pipeline.no_open_fallback",
        "pipeline",
        "禁止降级 open",
        task_id="nameerror_calc",
    ),
    ContractCoverageSlot(
        "multi_file.root_cause",
        "locate",
        "改根因文件而非 symptom",
        task_id="import_chain_rate",
        dimension="multi_file",
    ),
    ContractCoverageSlot(
        "gate.malformed_json",
        "gate",
        "Gate 非 JSON 降级 open",
        task_id="bench_gate_malformed_json",
        dimension="gate_malformed",
    ),
    ContractCoverageSlot(
        "gate.wrong_intent",
        "gate",
        "fix_bug 消息误判为 project_ops",
        task_id="bench_gate_wrong_intent_ops",
        dimension="gate_wrong_intent",
    ),
    ContractCoverageSlot(
        "generate.policy_block",
        "generate",
        "patch tests/ 被 policy 拒绝",
        task_id="bench_generate_policy_block",
        dimension="policy_block",
    ),
    ContractCoverageSlot(
        "generate.write_file",
        "generate",
        "write_file 整文件修复",
        task_id="bench_write_file_generate",
        dimension="write_file",
    ),
    ContractCoverageSlot(
        "locate.rig_required",
        "locate",
        "pytest 报错但须用 RIG 定位 utils",
        task_id="bench_locate_must_use_rig",
        dimension="rig_required",
    ),
    ContractCoverageSlot(
        "generate.retry_exhausted",
        "generate",
        "retry 耗尽后 pipeline fail",
        task_id="bench_retry_exhausted",
        dimension="retry_exhausted",
    ),
    ContractCoverageSlot(
        "locate.symptom_guard",
        "locate",
        "只改根因 config 不改 display",
        task_id="bench_symptom_file_untouched",
        dimension="symptom_guard",
    ),
)


def filled_slots() -> list[ContractCoverageSlot]:
    return [s for s in CONTRACT_COVERAGE if s.task_id]


def open_slots() -> list[ContractCoverageSlot]:
    return [s for s in CONTRACT_COVERAGE if not s.task_id]


def task_ids_in_matrix() -> set[str]:
    return {s.task_id for s in CONTRACT_COVERAGE if s.task_id}


def slots_for_task(task_id: str) -> list[ContractCoverageSlot]:
    return [s for s in CONTRACT_COVERAGE if s.task_id == task_id]

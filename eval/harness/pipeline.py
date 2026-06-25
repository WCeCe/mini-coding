"""L2/L3 管道过程契约：FakeModel 脚本与 architecture 断言。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mini_coding_agent.modes.graph.snippet import has_source_lines

from eval.oracle.files import diff_changed_files

_GENERATE_ATTEMPT = re.compile(r"\[harness\]\s+\S+\s+\d+/\d+\s+generate\s+", re.IGNORECASE)
_HARNESS_FAIL = re.compile(r"\[harness\].+ (fail)\b", re.IGNORECASE)


@dataclass
class ContractCheck:
    name: str
    passed: bool
    expected: Any
    actual: Any
    message: str = ""


@dataclass
class ContractResult:
    checks: list[ContractCheck] = field(default_factory=list)

    @property
    def pipeline_ok(self) -> bool:
        return all(c.passed for c in self.checks)

    @property
    def failures(self) -> list[str]:
        return [
            f"{c.name}: expected {c.expected!r}, got {c.actual!r}"
            for c in self.checks
            if not c.passed
        ]


def count_generate_attempts(stderr: str) -> int:
    return len(_GENERATE_ATTEMPT.findall(stderr or ""))


def _check(name: str, actual: Any, expected: Any) -> ContractCheck:
    return ContractCheck(name=name, passed=actual == expected, expected=expected, actual=actual)


def _files_from_locate_output(node_outputs: dict | None) -> list[str]:
    if not node_outputs:
        return []
    locate = node_outputs.get("locate") or {}
    data = locate.get("data") or {}
    return list(data.get("files") or [])


def _count_snippets_with_source_lines(node_outputs: dict | None) -> int:
    if not node_outputs:
        return 0
    locate = node_outputs.get("locate") or {}
    snippets = (locate.get("data") or {}).get("snippets") or []
    return sum(1 for s in snippets if has_source_lines(str(s)))


def node_outputs_from_session(session: dict) -> dict | None:
    raw = session.get("harness_node_outputs")
    return raw if raw else None


def assert_pipeline_contract(
    task: dict,
    agent: Any,
    stderr: str,
    root: Path,
    *,
    node_outputs: dict | None = None,
) -> ContractResult:
    arch = task.get("architecture") or {}
    checks: list[ContractCheck] = []

    if not arch:
        return ContractResult(checks=[ContractCheck("architecture", True, None, None, "skipped")])

    session = agent.session
    gate = session.get("last_gate") or {}
    last_verify = session.get("last_verify") or {}
    files_touched = session.get("last_files_touched") or []

    if node_outputs is None:
        node_outputs = node_outputs_from_session(session)

    if expected_gate := arch.get("gate"):
        checks.append(_check("gate.route", gate.get("route"), expected_gate.get("route")))
        checks.append(_check("gate.confidence", gate.get("confidence"), expected_gate.get("confidence")))
        if iid := expected_gate.get("intent_id"):
            checks.append(_check("gate.intent_id", gate.get("intent_id"), iid))

    if arch.get("no_open_fallback"):
        checks.append(_check("no_open_fallback", "降级 open" not in (stderr or ""), True))

    if arch.get("pipeline_must_succeed") is True:
        if task.get("dimension") == "retry":
            checks.append(_check("pipeline_must_succeed", "流水线失败" not in (stderr or ""), True))
        else:
            failed_nodes = _HARNESS_FAIL.findall(stderr or "")
            checks.append(_check("pipeline_must_succeed", len(failed_nodes) == 0, True))
    if arch.get("pipeline_must_succeed") is False:
        exp_gate = arch.get("gate") or {}
        skipped_at_gate = gate.get("route") == "open" and (
            exp_gate.get("route") == "open" or exp_gate.get("confidence") in ("low", None)
        )
        failed_nodes = _HARNESS_FAIL.findall(stderr or "")
        pipeline_failed = (
            len(failed_nodes) > 0
            or "流水线失败" in (stderr or "")
            or "pipeline_fail" in (stderr or "")
        )
        if skipped_at_gate:
            checks.append(_check("pipeline_skipped_at_gate", True, True))
        elif task.get("dimension") == "retry_exhausted":
            attempts = count_generate_attempts(stderr)
            max_attempts = int(arch.get("generate_max_attempts") or 0)
            exhausted = max_attempts > 0 and attempts >= max_attempts and pipeline_failed
            checks.append(_check("pipeline_must_fail", pipeline_failed or exhausted, True))
        else:
            checks.append(_check("pipeline_must_fail", pipeline_failed, True))

    if locate_arch := arch.get("locate"):
        must_files = locate_arch.get("must_include_files") or []
        locate_files = _files_from_locate_output(node_outputs) + list(files_touched)
        for f in must_files:
            checks.append(_check(f"locate.must_include.{f}", f in locate_files, True))
        min_snip = locate_arch.get("min_snippets_with_source_lines", 0)
        if min_snip > 0 and not locate_arch.get("expect_fail"):
            count = _count_snippets_with_source_lines(node_outputs)
            checks.append(_check("locate.min_snippets", count >= min_snip, True))
        if locate_arch.get("expect_fail"):
            locate_out = (node_outputs or {}).get("locate") or {}
            failed_in_stderr = bool(re.search(r"\[harness\].*\slocate\s+fail", stderr or "", re.IGNORECASE))
            checks.append(
                _check(
                    "locate.expect_fail",
                    locate_out.get("ok") is False or failed_in_stderr,
                    True,
                ),
            )
        if locate_arch.get("must_use_rig"):
            locate_out = (node_outputs or {}).get("locate") or {}
            used = (locate_out.get("data") or {}).get("used_rig") or session.get("locate_used_rig")
            checks.append(_check("locate.must_use_rig", bool(used), True))

    if gen_arch := arch.get("generate"):
        if gen_arch.get("must_use_guided_patch"):
            checks.append(
                _check(
                    "generate.must_use_guided_patch",
                    bool(session.get("generate_used_guided_patch")),
                    True,
                ),
            )

    if verify_arch := arch.get("verify"):
        expected_method = verify_arch.get("method")
        actual_method = last_verify.get("method")
        if expected_method == "pytest":
            checks.append(_check("verify.method", actual_method, "pytest"))
        elif expected_method == "py_compile":
            checks.append(_check("verify.method", actual_method, "py_compile"))

    if max_attempts := arch.get("generate_max_attempts"):
        attempts = count_generate_attempts(stderr)
        checks.append(_check("generate_max_attempts", attempts <= max_attempts, True))

    setup_files = task.get("setup_files") or {}
    normalized_setup = {str(k).replace("\\", "/"): v for k, v in setup_files.items()}
    changed = diff_changed_files(root, setup_files)
    for f in arch.get("must_modify") or []:
        checks.append(_check(f"must_modify.{f}", f in changed, True))
    for f in arch.get("must_not_modify") or []:
        checks.append(_check(f"must_not_modify.{f}", f not in changed, True))
    for prefix in arch.get("must_not_modify_prefixes") or []:
        setup_under = [p for p in normalized_setup if p.startswith(prefix)]
        touched_under = [p for p in changed if p in setup_under]
        checks.append(_check(f"must_not_modify_prefix.{prefix}", len(touched_under) == 0, True))

    return ContractResult(checks=checks)


def apply_harness_contract_hints(agent, task: dict) -> None:
    arch = task.get("architecture") or {}
    locate_arch = arch.get("locate") or {}
    agent._harness_locate_min_snippets = locate_arch.get("min_snippets_with_source_lines", 0)


def _guided_patch_tool_output(path: str, new_text: str) -> str:
    return (
        '<tool>{"name":"patch_file","args":'
        f'{{"path":{json.dumps(path)},"new_text":{json.dumps(new_text)}}}'
        "}</tool>"
    )


def _write_tool_output(path: str, content: str) -> str:
    return (
        '<tool>{"name":"write_file","args":'
        f'{{"path":{json.dumps(path)},"content":{json.dumps(content)}}}'
        "}</tool>"
    )


def fake_script_to_outputs(fake_script: list[dict]) -> list[str]:
    outputs: list[str] = []
    for step in fake_script:
        if "gate" in step:
            g = step["gate"]
            payload: dict[str, Any] = {
                "intent_id": g.get("intent_id", "fix_bug"),
                "confidence": g.get("confidence", "high"),
            }
            if g.get("skill"):
                payload["skill"] = g["skill"]
            outputs.append(json.dumps(payload))
        elif "patch" in step:
            p = step["patch"]
            outputs.append(_guided_patch_tool_output(p["path"], p["new_text"]))
        elif "write" in step:
            w = step["write"]
            outputs.append(_write_tool_output(w["path"], w["content"]))
        elif "final" in step:
            outputs.append(f"<final>{step['final']}</final>")
        elif "raw" in step:
            outputs.append(step["raw"])
    return outputs

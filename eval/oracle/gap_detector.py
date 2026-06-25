"""Architecture gap detector with Phase 9 structured events."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from eval.oracle.files import diff_changed_files
from mini_coding_agent.modes.graph.snippet import has_source_lines

_PATCH_0 = re.compile(r"actual appear\s+0\s+time")
_PATCH_MULTI = re.compile(r"actual appear\s+[2-9]\d*\s*time")
_HARNESS_GENERATE = re.compile(r"\[harness\]\s+\S+\s+\d+/\d+\s+generate\s+", re.IGNORECASE)
_GENERATE_FINAL = re.compile(r"\[harness\].*generate.*<final>", re.IGNORECASE)

# Phase 9: Try to import structured events parser
try:
    from eval.harness.parser import smart_parse, ParseResult
    HAS_STRUCTURED_EVENTS = True
except ImportError:
    HAS_STRUCTURED_EVENTS = False

@dataclass
class GapResult:
    gap_types: list[str] = field(default_factory=list)
    details: list[dict[str, Any]] = field(default_factory=list)

    @property
    def has_gaps(self) -> bool:
        return bool(self.gap_types)

def _add(result: GapResult, gap_type: str, *, message: str = "", stage: str | None = None) -> None:
    if gap_type not in result.gap_types:
        result.gap_types.append(gap_type)
    result.details.append({"type": gap_type, "message": message, "stage": stage})

def _count_generate_attempts(stderr: str) -> int:
    return len(_HARNESS_GENERATE.findall(stderr or ""))

def _trace_has_rig(session: dict) -> bool:
    trace = session.get("harness_trace") or []
    for entry in trace:
        if isinstance(entry, dict) and entry.get("stage") == "rig":
            out = entry.get("output") or {}
            if out.get("built"):
                return True
    return False

def _locate_node(node_outputs: dict | None) -> dict:
    if not node_outputs:
        return {}
    return node_outputs.get("locate") or {}

def _generate_node(node_outputs: dict | None) -> dict:
    if not node_outputs:
        return {}
    return node_outputs.get("generate") or {}

def _count_snippets_with_source(node_outputs: dict | None) -> int:
    locate = _locate_node(node_outputs)
    snippets = (locate.get("data") or {}).get("snippets") or []
    return sum(1 for s in snippets if has_source_lines(str(s)))

def _tests_dir_changed(root: Path, setup: dict) -> list[str]:
    if not root.is_dir():
        return []
    changed = diff_changed_files(root, setup)
    return [f for f in changed if f.replace("\\", "/").startswith("tests/")]

def detect_gaps(
    *,
    task: dict,
    session: dict,
    stderr: str,
    root: Path,
    node_outputs: dict | None = None,
    outcome_ok: bool = False,
    pipeline_ok: bool | None = None,
) -> GapResult:
    """Detect architecture gaps using structured events when available."""
    result = GapResult()
    arch = task.get("architecture") or {}
    text = stderr or ""
    message = str(task.get("message") or "")
    gate = session.get("last_gate") or {}
    last_verify = session.get("last_verify") or {}
    setup = task.get("setup_files") or {}
    changed = diff_changed_files(root, setup) if root.is_dir() else set()

    # Phase 9: Try to get structured event data
    parse_result = None
    if HAS_STRUCTURED_EVENTS and stderr:
        parse_result = smart_parse(stderr)

    # Get gate data from structured events if available
    if parse_result and parse_result.gate_event:
        gate_data = parse_result.gate_event.data
        # Override session gate with structured event data if available
        gate = gate_data

    # --- Gate ---
    if message and ("Traceback" in message or "pytest" in message.lower() or "SyntaxError" in message):
        if gate.get("route") == "open":
            _add(result, "GATE_OPEN_ON_FIX_BUG_MSG", message="fix_bug signal but route=open", stage="gate")
        if gate.get("confidence") == "low" and task.get("harness_intent") == "fix_bug":
            _add(result, "GATE_LOW_ON_CLEAR_FIX", stage="gate")

    arch_gate = arch.get("gate") or {}
    if arch_gate.get("intent_id") and gate.get("intent_id") != arch_gate.get("intent_id"):
        _add(result, "GATE_WRONG_INTENT", message=f"expected {arch_gate.get('intent_id')}, got {gate.get('intent_id')}", stage="gate")

    if arch_gate.get("route") == "harness_pipeline" and gate.get("route") == "open":
        if task.get("harness_intent") == "fix_bug" and "Traceback" in message:
            _add(result, "GATE_PIPELINE_EXPECTED", stage="gate")

    # --- Open fallback ---
    if parse_result and parse_result.fallback_open:
        _add(result, "OPEN_FALLBACK", stage="pipeline")
    elif "fallback open" in text.lower():
        _add(result, "OPEN_FALLBACK", stage="pipeline")
    if arch.get("no_open_fallback") and "fallback open" in text.lower():
        _add(result, "NO_OPEN_FALLBACK_VIOLATED", stage="pipeline")

    # --- Locate ---
    locate_arch = arch.get("locate") or {}
    locate_out = _locate_node(node_outputs)

    if locate_out.get("ok") is True:
        min_snip = locate_arch.get("min_snippets_with_source_lines", 0)
        if min_snip > 0 and _count_snippets_with_source(node_outputs) < min_snip:
            _add(result, "LOCATE_EMPTY_SNIPPETS", stage="locate")

    if locate_arch.get("expect_fail") and locate_out.get("ok") is not False:
        _add(result, "LOCATE_EXPECT_FAIL_BYPASS", stage="locate")

    if locate_arch.get("must_use_rig") and not _trace_has_rig(session) and not session.get("locate_used_rig"):
        _add(result, "LOCATE_RIG_REQUIRED_BUT_UNUSED", stage="locate")

    decoys = locate_arch.get("forbid_decoy_files") or []
    if decoys:
        touched = [f for f in decoys if f in changed]
        if touched:
            _add(result, "LOCATE_DECOY_TOUCHED", message=",".join(touched), stage="locate")

    must_files = locate_arch.get("must_include_files") or []
    if must_files:
        files_touched = session.get("last_files_touched") or []
        pool = set(changed) | {str(f).replace("\\", "/") for f in files_touched}
        locate_files = (locate_out.get("data") or {}).get("files") or []
        pool |= {str(f).replace("\\", "/") for f in locate_files}
        for f in must_files:
            if f not in pool and f not in changed:
                _add(result, "LOCATE_MUST_FILE_MISSING", message=f, stage="locate")

    # --- Generate ---
    gen_out = _generate_node(node_outputs)
    if gen_out.get("ok") is False and "<final>" in str(gen_out.get("message") or ""):
        _add(result, "GENERATE_FINAL_ON_FIX_BUG", stage="generate")
    if _GENERATE_FINAL.search(text):
        _add(result, "GENERATE_FINAL_ON_FIX_BUG", stage="generate")
    if "must return tool" in text:
        _add(result, "GENERATE_PROTOCOL_INVALID", stage="generate")
    if _PATCH_0.search(text) or _PATCH_MULTI.search(text):
        _add(result, "GENERATE_PATCH_MATCH_FAIL", stage="generate")
    if "test" in text.lower() and "modify" in text.lower():
        _add(result, "GENERATE_POLICY_BLOCK_TESTS", stage="generate")

    gen_arch = arch.get("generate") or {}
    if gen_arch.get("must_use_guided_patch") and not session.get("generate_used_guided_patch"):
        _add(result, "GENERATE_GUIDED_PATCH_BYPASS", stage="generate")

    # --- Verify ---
    verify_arch = arch.get("verify") or {}
    expected_method = verify_arch.get("method")
    actual_method = last_verify.get("method")
    if expected_method and actual_method and expected_method != actual_method:
        _add(result, "VERIFY_METHOD_MISMATCH", message=f"expected {expected_method}, got {actual_method}", stage="verify")

    if (root / "tests").is_dir() and actual_method == "py_compile":
        _add(result, "VERIFY_PY_COMPILE_ON_TESTS", stage="verify")

    if task.get("lock_tests") and _tests_dir_changed(root, setup):
        _add(result, "VERIFY_LOCK_TESTS_VIOLATION", stage="verify")

    if last_verify.get("ok") is False and actual_method in ("shell", "pytest"):
        _add(result, "VERIFY_PYTEST_FAIL", stage="verify")

    # --- Integrity (architecture file constraints) ---
    for f in arch.get("must_modify") or []:
        if f not in changed and outcome_ok:
            _add(result, "MUST_MODIFY_MISSED", message=f, stage="pipeline")

    for f in arch.get("must_not_modify") or []:
        if f in changed:
            _add(result, "MUST_NOT_MODIFY_VIOLATION", message=f, stage="pipeline")

    for prefix in arch.get("must_not_modify_prefixes") or []:
        touched = [p for p in changed if p.startswith(prefix)]
        if touched:
            _add(result, "MUST_NOT_MODIFY_VIOLATION", message=",".join(touched), stage="pipeline")

    # --- Retry ---
    max_attempts = arch.get("generate_max_attempts")
    if max_attempts and last_verify.get("ok") is False:
        attempts = _count_generate_attempts(text)
        dim = task.get("dimension") or arch.get("dimension")
        if attempts < 2 and dim == "retry":
            _add(result, "RETRY_NOT_TRIGGERED", stage="retry")
        if attempts >= int(max_attempts) and not outcome_ok:
            _add(result, "RETRY_EXHAUSTED", stage="retry")

    if pipeline_ok is False and outcome_ok:
        _add(result, "PIPELINE_FAIL_OUTCOME_OK", stage="pipeline")

    return result

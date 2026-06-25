"""Graph Harness runner."""
import sys

from mini_coding_agent.modes.graph.gate import classify_gate
from mini_coding_agent.modes.graph.gate_prompt import build_gate_prompt
from mini_coding_agent.modes.graph.harness_trace import clear_trace, record_stage
from mini_coding_agent.modes.graph.pipeline import run_pipeline
from mini_coding_agent.modes.graph.session_ctx import persist_last_gate
from mini_coding_agent.modes.graph.types import PIPELINE_INTENTS_V1, GateResult
from mini_coding_agent.platform.harness_events import emit_harness_event, emit_structured_event

def format_gate_log_line(result: GateResult) -> str:
    skill_part = result.skill if result.skill else "none"
    return (
        f"[gate] intent_id={result.intent_id or "empty"} "
        f"confidence={result.confidence} route={result.route} skill={skill_part}"
    )

def _emit_gate_event(result: GateResult) -> None:
    print(format_gate_log_line(result), file=sys.stderr, flush=True)
    emit_structured_event("gate", {
        "intent_id": result.intent_id or "",
        "confidence": result.confidence,
        "route": result.route,
        "skill": result.skill,
    })

def _persist_last_gate(agent, result: GateResult) -> None:
    persist_last_gate(agent, result.to_session_dict())

def handle_ask(agent, message: str, *, harness_enabled: bool = False, gate_log: bool = False) -> str:
    if not harness_enabled and not gate_log:
        return agent.ask(message)

    clear_trace(agent)
    gate_prompt = build_gate_prompt(message)
    result = classify_gate(agent.model_client, message)
    record_stage(
        agent,
        "gate",
        input={"user_message": message, "prompt": gate_prompt},
        output={
            **result.to_session_dict(),
            "raw": result.raw,
        },
    )
    _persist_last_gate(agent, result)
    _emit_gate_event(result)

    if harness_enabled and result.route == "harness_pipeline":
        if result.intent_id in PIPELINE_INTENTS_V1:
            pipeline_result = run_pipeline(
                agent,
                result.intent_id,
                message,
                skill_name=result.skill,
            )
            if pipeline_result.ok:
                return pipeline_result.final_text
            reason = pipeline_result.reason or "unknown"
            emit_harness_event({"type": "pipeline_fail", "reason": reason})
            emit_structured_event("pipeline", {"ok": False, "reason": reason})
            print(f"[harness] pipeline fail: {reason}", file=sys.stderr, flush=True)
            return f"pipeline fail: {reason}"

    return agent.ask(message)
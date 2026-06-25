"""DAG Executor with Phase 9 structured events."""
import json
import sys
from pathlib import Path
from mini_coding_agent.modes.graph.error_format import format_error_for_model
from mini_coding_agent.modes.graph.nodes import NODE_RUNNERS
from mini_coding_agent.modes.graph.nodes.verify import _modified_python_paths
from mini_coding_agent.modes.graph.harness_trace import record_node_stage
from mini_coding_agent.modes.graph.session_ctx import observe_post_node, persist_pipeline_session
from mini_coding_agent.modes.graph.verify_rules import (
    collect_tests_snapshot,
    lock_tests_enabled,
    restore_workspace_for_retry,
)
from mini_coding_agent.modes.graph.types import (
    DagInstance,
    DagNode,
    HarnessContext,
    NodeResult,
    PipelineResult,
)
from mini_coding_agent.platform.harness_events import emit_harness_event, emit_structured_event, infer_node_failure_code

def execute_dag(agent, dag: DagInstance, user_message: str) -> PipelineResult:
    locate_min = getattr(agent, "_harness_locate_min_snippets", 0) or 0
    ctx = HarnessContext(
        agent=agent,
        dag=dag,
        user_message=user_message,
        test_baseline=collect_tests_snapshot(Path(agent.root)) if lock_tests_enabled() else {},
        locate_min_snippets_with_source_lines=locate_min,
    )
    order = topological_sort(dag.nodes)
    verify_policy = dag.retry.get("verify")
    verify_retries = 0
    policy_block_retries = 0
    generate_invoke = 0
    step = 0
    index = 0

    while index < len(order):
        node = order[index]
        step += 1
        runner = NODE_RUNNERS.get(node.type)
        if runner is None:
            return _finish(agent, ctx, PipelineResult(ok=False, reason=f"Node type={node.type!r} not implemented"))

        if node.type == "generate":
            ctx.generate_attempt = generate_invoke
            generate_invoke += 1

        result = runner(ctx)
        ctx.node_outputs[node.id] = result
        _log_node(dag, step, len(order), node, result)
        record_node_stage(agent, node.type, ctx, result)
        observe_post_node(agent, dag, node, result)

        if node.type == "generate" and result.ok:
            ctx.last_generate_checkpoint = _load_generate_checkpoint(agent)

        if node.type == "generate" and not result.ok and result.data.get("policy_block"):
            ctx.last_verify_error = result.message
            max_policy = verify_policy.max if verify_policy else 0
            if max_policy and policy_block_retries < max_policy:
                policy_block_retries += 1
                retry_index = _node_index(order, node.id)
                if retry_index is None:
                    return _finish(agent, ctx, PipelineResult(ok=False, reason=result.message))
                index = retry_index
                continue
            return _finish(agent, ctx, PipelineResult(ok=False, reason=result.message))

        if node.id == "verify" and not result.ok:
            ctx.last_verify_error = format_error_for_model(result.message)
            if verify_policy and verify_retries < verify_policy.max:
                restore_workspace_for_retry(Path(agent.root), test_baseline=ctx.test_baseline, checkpoint=ctx.last_generate_checkpoint)
                verify_retries += 1
                retry_index = _node_index(order, verify_policy.on_fail)
                if retry_index is None:
                    return _finish(agent, ctx, PipelineResult(ok=False, reason=result.message))
                index = retry_index
                continue
            return _finish(agent, ctx, PipelineResult(ok=False, reason=result.message))

        if not result.ok:
            return _finish(agent, ctx, PipelineResult(ok=False, reason=result.message))

        index += 1

    return _finish(agent, ctx, PipelineResult(ok=True, final_text=_resolve_final(ctx)))

def _finish(agent, ctx: HarnessContext, result: PipelineResult) -> PipelineResult:
    persist_pipeline_session(agent, ctx, result)
    return result

def _resolve_final(ctx: HarnessContext) -> str:
    review = ctx.node_outputs.get("review")
    if review and review.ok:
        return str(review.data.get("final", review.message))
    explain = ctx.node_outputs.get("explain")
    if explain and explain.ok:
        return str(explain.data.get("final", explain.message))
    verify = ctx.node_outputs.get("verify")
    if verify and verify.ok:
        paths = verify.data.get("paths") or _modified_python_paths(ctx)
        if paths:
            return f"Fixed and verified: {', '.join(paths)}"
        return "Fixed and verified"
    return "Pipeline complete"

def topological_sort(nodes: list[DagNode]) -> list[DagNode]:
    node_map = {node.id: node for node in nodes}
    visited: set[str] = set()
    result: list[DagNode] = []

    def visit(node_id: str) -> None:
        if node_id in visited:
            return
        visited.add(node_id)
        for dep in node_map[node_id].deps:
            visit(dep)
        result.append(node_map[node_id])

    for node in nodes:
        visit(node.id)
    return result

def _node_index(order: list[DagNode], node_id: str) -> int | None:
    for index, node in enumerate(order):
        if node.id == node_id:
            return index
    return None

def _load_generate_checkpoint(agent) -> dict | None:
    meta = getattr(agent, "_last_tool_meta", None) or {}
    checkpoint_id = meta.get("checkpoint_id")
    session_id = agent.session.get("id")
    if not checkpoint_id or not session_id:
        return None
    path = agent.checkpoint_store.root / session_id / f"{checkpoint_id}.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))

def _log_node(dag: DagInstance, step: int, total: int, node: DagNode, result: NodeResult) -> None:
    status = "ok" if result.ok else "fail"
    print(f"[harness] {dag.intent_id} {step}/{total} {node.type} {status}", file=sys.stderr, flush=True)
    # Emit structured event (Phase 9)
    emit_structured_event(node.type, {"step": step, "total": total, "ok": result.ok, "status": status})
    if not result.ok:
        payload: dict = {"type": "node_fail", "node": node.type, "step": step, "total": total}
        code = infer_node_failure_code(node.type, result.message)
        if code:
            payload["code"] = code
        emit_harness_event(payload)

# Phase 9 P1: Metrics Reporter

from __future__ import annotations

import json
from pathlib import Path
from eval.metrics.collector import MetricsCollector
from eval.oracle.routing.evaluator import RoutingQualityResult, summarize_routing_metrics


def format_report_markdown(
    collector,
    routing_results=None,
    title="Evaluation Report"
):
    lines = []
    lines.append(f"# {title}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    
    summary = collector.get_summary()
    total = summary.get('total_tasks', 0)
    lines.append(f"- **Total Tasks**: {total}")
    lines.append(f"- **Pass Rate**: {summary.get('pass_rate', 0):.1%}")
    lines.append(f"- **Pipeline OK Rate**: {summary.get('pipeline_ok_rate', 0):.1%}")
    lines.append(f"- **Avg Gate Accuracy**: {summary.get('avg_gate_accuracy', 0):.1%}")
    lines.append("")
    
    tier_data = collector.aggregate_by_tier()
    if tier_data:
        lines.append("## Results by Tier")
        lines.append("")
        lines.append("| Tier | Count | Pass | Pass Rate |")
        lines.append("|------|-------|------|----------|")
        for tier, data in sorted(tier_data.items()):
            pr = data.get('pass_rate', 0)
            lines.append(f"| {tier} | {data['count']} | {data['passed']} | {pr:.1%} |")
        lines.append("")
    
    failure_counts = collector.aggregate_by_failure_type()
    if failure_counts:
        lines.append("## Failure Distribution")
        lines.append("")
        for ftype, count in sorted(failure_counts.items(), key=lambda x: -x[1]):
            lines.append(f"- **{ftype}**: {count}")
        lines.append("")
    
    if routing_results:
        routing_summary = summarize_routing_metrics(routing_results)
        if routing_summary:
            lines.append("## Routing Quality")
            lines.append("")
            lines.append(f"- **Route Accuracy**: {routing_summary.get('route_accuracy', 0):.1%}")
            lines.append(f"- **Intent Accuracy**: {routing_summary.get('intent_accuracy', 0):.1%}")
            lines.append(f"- **Fallback Avoidance**: {routing_summary.get('fallback_avoidance_rate', 0):.1%}")
            lines.append("")
    
    return "\n".join(lines)


def format_report_json(collector, routing_results=None):
    result = {
        "summary": collector.get_summary(),
        "by_tier": collector.aggregate_by_tier(),
        "failure_distribution": collector.aggregate_by_failure_type(),
        "tasks": collector.export_to_dict(),
    }
    
    if routing_results:
        result["routing"] = summarize_routing_metrics(routing_results)
    
    return result


def save_report(collector, output_path, routing_results=None, fmt="markdown"):
    output_path = Path(output_path)
    
    if fmt == "markdown":
        content = format_report_markdown(collector, routing_results)
        output_path.write_text(content, encoding="utf-8")
    elif fmt == "json":
        content = json.dumps(format_report_json(collector, routing_results), indent=2, ensure_ascii=False)
        output_path.write_text(content, encoding="utf-8")
    else:
        raise ValueError(f"Unknown format: {fmt}")

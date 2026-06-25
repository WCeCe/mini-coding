# Phase 9 P1: Routing Quality Evaluator

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RoutingQualityResult:
    route_correct: bool
    intent_correct: bool
    confidence_calibration: float
    routing_latency_ms: float
    fallback_avoided: bool
    intent_id_expected: str = ""
    intent_id_actual: str = ""
    confidence_expected: str = ""
    confidence_actual: str = ""
    route_expected: str = ""
    route_actual: str = ""
    gap_types: list = field(default_factory=list)


def evaluate_routing_quality(task, session, parse_result=None):
    arch = task.get("architecture") or {}
    arch_gate = arch.get("gate") or {}
    
    if parse_result and hasattr(parse_result, 'gate_event') and parse_result.gate_event:
        gate_data = parse_result.gate_event.data
    else:
        gate_data = session.get("last_gate") or {}
    
    expected_intent = arch_gate.get("intent_id", "")
    expected_confidence = arch_gate.get("confidence", "")
    expected_route = arch_gate.get("route", "")
    
    actual_intent = gate_data.get("intent_id", "")
    actual_confidence = gate_data.get("confidence", "")
    actual_route = gate_data.get("route", "")
    
    route_correct = expected_route == actual_route if expected_route else True
    intent_correct = expected_intent == actual_intent if expected_intent else True
    
    confidence_calibration = _calculate_confidence_calibration(
        expected_confidence, actual_confidence, expected_route, actual_route
    )
    
    fallback_avoided = actual_route != "open" or expected_route == "open"
    
    gap_types = []
    if not route_correct:
        gap_types.append("GATE_ROUTE_MISMATCH")
    if not intent_correct:
        gap_types.append("GATE_INTENT_MISMATCH")
    if expected_route == "harness_pipeline" and actual_route == "open":
        gap_types.append("GATE_OPEN_ON_EXPECTED_PIPELINE")
    if expected_confidence == "high" and actual_confidence == "low":
        gap_types.append("GATE_OVERLY_CONSERVATIVE")
    
    return RoutingQualityResult(
        route_correct=route_correct,
        intent_correct=intent_correct,
        confidence_calibration=confidence_calibration,
        routing_latency_ms=gate_data.get("latency_ms", 0.0),
        fallback_avoided=fallback_avoided,
        intent_id_expected=expected_intent,
        intent_id_actual=actual_intent,
        confidence_expected=expected_confidence,
        confidence_actual=actual_confidence,
        route_expected=expected_route,
        route_actual=actual_route,
        gap_types=gap_types,
    )


def _calculate_confidence_calibration(expected, actual, expected_route, actual_route):
    if not expected or not actual:
        return 1.0
    if expected == actual:
        return 1.0
    if expected == "high" and actual == "low":
        if expected_route == "harness_pipeline" and actual_route == "open":
            return 0.0
        return 0.3
    if expected == "low" and actual == "high":
        if expected_route == "open" and actual_route == "harness_pipeline":
            return 0.7
        return 0.5
    return 0.5


def summarize_routing_metrics(results):
    if not results:
        return {}
    
    total = len(results)
    routes_correct = sum(1 for r in results if r.route_correct)
    intents_correct = sum(1 for r in results if r.intent_correct)
    fallbacks_avoided = sum(1 for r in results if r.fallback_avoided)
    
    avg_confidence_calibration = sum(r.confidence_calibration for r in results) / total
    avg_latency = sum(r.routing_latency_ms for r in results) / total
    
    gap_counts = {}
    for r in results:
        for gap in r.gap_types:
            gap_counts[gap] = gap_counts.get(gap, 0) + 1
    
    return {
        "total_tasks": total,
        "route_accuracy": routes_correct / total if total else 0.0,
        "intent_accuracy": intents_correct / total if total else 0.0,
        "fallback_avoidance_rate": fallbacks_avoided / total if total else 0.0,
        "avg_confidence_calibration": avg_confidence_calibration,
        "avg_routing_latency_ms": avg_latency,
        "gap_distribution": gap_counts,
    }

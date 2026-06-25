# Phase 9 P1: Metrics Collector

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import time


@dataclass
class EvalMetrics:
    task_id: str = ""
    tier: str = ""
    
    # Routing
    gate_accuracy: float = 0.0
    intent_classification_f1: float = 0.0
    confidence_calibration: float = 0.0
    
    # Locate
    locate_snippet_precision: float = 0.0
    locate_file_hit_rate: float = 0.0
    
    # Generate
    patch_first_try_success: float = 0.0
    avg_retry_to_success: float = 0.0
    
    # Verify
    verify_first_try_success: float = 0.0
    verify_method_accuracy: float = 0.0
    
    # Cost
    token_efficiency: float = 0.0
    total_tokens: int = 0
    pipeline_cost_estimate: float = 0.0
    pipeline_duration_ms: float = 0.0
    
    # Outcome
    passed: bool = False
    pipeline_ok: bool = False
    failure_type: str = ""
    gap_types: list = field(default_factory=list)
    timestamp: float = 0.0
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()


class MetricsCollector:
    def __init__(self):
        self._metrics = []
        self._current_task = ""
        self._task_start_time = 0.0
    
    def start_task(self, task_id):
        self._current_task = task_id
        self._task_start_time = time.perf_counter()
    
    def record_task_result(
        self,
        task_id,
        tier,
        passed,
        pipeline_ok,
        failure_type="",
        gap_types=None,
        **kwargs
    ):
        duration_ms = (time.perf_counter() - self._task_start_time) * 1000
        
        metrics = EvalMetrics(
            task_id=task_id,
            tier=tier,
            passed=passed,
            pipeline_ok=pipeline_ok,
            failure_type=failure_type,
            gap_types=gap_types or [],
            pipeline_duration_ms=duration_ms,
            **kwargs
        )
        self._metrics.append(metrics)
    
    def get_metrics(self):
        return self._metrics.copy()
    
    def aggregate_by_tier(self):
        tiers = {}
        for m in self._metrics:
            tier = m.tier or "unknown"
            if tier not in tiers:
                tiers[tier] = {"count": 0, "passed": 0, "pipeline_ok": 0, "total_duration_ms": 0.0}
            tiers[tier]["count"] += 1
            if m.passed:
                tiers[tier]["passed"] += 1
            if m.pipeline_ok:
                tiers[tier]["pipeline_ok"] += 1
            tiers[tier]["total_duration_ms"] += m.pipeline_duration_ms
        
        for tier_data in tiers.values():
            if tier_data["count"] > 0:
                tier_data["pass_rate"] = tier_data["passed"] / tier_data["count"]
                tier_data["pipeline_rate"] = tier_data["pipeline_ok"] / tier_data["count"]
                tier_data["avg_duration_ms"] = tier_data["total_duration_ms"] / tier_data["count"]
        
        return tiers
    
    def aggregate_by_failure_type(self):
        counts = {}
        for m in self._metrics:
            if not m.passed and m.failure_type:
                counts[m.failure_type] = counts.get(m.failure_type, 0) + 1
        return counts
    
    def get_summary(self):
        total = len(self._metrics)
        if total == 0:
            return {}
        
        passed = sum(1 for m in self._metrics if m.passed)
        pipeline_ok = sum(1 for m in self._metrics if m.pipeline_ok)
        
        gate_accuracies = [m.gate_accuracy for m in self._metrics if m.gate_accuracy > 0]
        avg_gate_accuracy = sum(gate_accuracies) / len(gate_accuracies) if gate_accuracies else 0.0
        
        return {
            "total_tasks": total,
            "passed": passed,
            "pass_rate": passed / total,
            "pipeline_ok_rate": pipeline_ok / total,
            "avg_gate_accuracy": avg_gate_accuracy,
        }
    
    def export_to_dict(self):
        return [
            {
                "task_id": m.task_id,
                "tier": m.tier,
                "passed": m.passed,
                "pipeline_ok": m.pipeline_ok,
                "failure_type": m.failure_type,
                "gap_types": m.gap_types,
                "gate_accuracy": m.gate_accuracy,
                "pipeline_duration_ms": m.pipeline_duration_ms,
                "timestamp": m.timestamp,
            }
            for m in self._metrics
        ]

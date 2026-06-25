# Phase 9 P1: Routing & Metrics Evaluation

## Overview

P1层实现路由质量评估和指标收集系统，用于量化评估框架的路由决策质量和执行效率。

## Architecture

P1层包含三个核心模块：
- MetricsCollector: 指标收集器
- RoutingEvaluator: 路由质量评估器
- MetricsReporter: 报告生成器

## Files

### eval/metrics/collector.py

指标收集器，负责收集和聚合任务执行指标。

**核心类: MetricsCollector**

    collector = MetricsCollector()
    collector.start_task("task_id")
    collector.record_task_result(
        task_id="task_id",
        tier="L2",
        passed=True,
        pipeline_ok=True,
        gate_accuracy=1.0,
        confidence_calibration=1.0
    )

**主要方法:**

| 方法 | 说明 |
|------|------|
| start_task(task_id) | 开始收集任务指标 |
| record_task_result(...) | 记录任务结果 |
| get_metrics() | 获取所有指标 |
| aggregate_by_tier() | 按层级聚合 |
| aggregate_by_failure_type() | 按失败类型聚合 |
| get_summary() | 获取汇总统计 |
| export_to_dict() | 导出为字典 |

### eval/oracle/routing/evaluator.py

路由质量评估器，用于评估Gate路由决策的质量。

**核心函数: evaluate_routing_quality**

    result = evaluate_routing_quality(task, session, parse_result=None)

**RoutingQualityResult字段:**

| 字段 | 类型 | 说明 |
|------|------|------|
| route_correct | bool | 路由是否正确 |
| intent_correct | bool | Intent分类是否正确 |
| confidence_calibration | float | 置信度校准分数(0-1) |
| routing_latency_ms | float | 路由延迟(ms) |
| fallback_avoided | bool | 是否避免了fallback |
| gap_types | list | 检测到的gap类型 |

**Gap Types:**

| Gap Type | 说明 |
|----------|------|
| GATE_ROUTE_MISMATCH | 路由决策与预期不符 |
| GATE_INTENT_MISMATCH | Intent分类与预期不符 |
| GATE_OPEN_ON_EXPECTED_PIPELINE | 应走pipeline却fallback到open |
| GATE_OVERLY_CONSERVATIVE | 过于保守(high->low) |

### eval/metrics/reporter.py

报告生成器，将收集的指标生成为可读报告。

| 函数 | 说明 |
|------|------|
| format_report_markdown | 生成Markdown报告 |
| format_report_json | 生成JSON报告 |
| save_report | 保存报告到文件 |

## Integration Points

### With Structured Events (P0)

    from eval.harness.parser import smart_parse

    parse_result = smart_parse(event_log)
    gate_event = parse_result.gate_event

    task = {"architecture": {"gate": {"route": "harness_pipeline"}}}
    session = {"last_gate": gate_event.data}
    result = evaluate_routing_quality(task, session, parse_result)

## Testing

All P1 modules have been tested and verified:

- RoutingQualityResult: route_correct, intent_correct, gap detection
- MetricsCollector: start_task, record_task_result, aggregation
- MetricsReporter: markdown/JSON format, file save

## Status

P1 implementation complete and tested.

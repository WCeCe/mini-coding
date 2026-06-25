# Phase 9: 结构化Harness事件系统 (P0)

> 返回索引：[README.md](./README.md)
> 相关文档：[02-five-layer-system.md](./02-five-layer-system.md) | [05-pipeline-checklist.md](./05-pipeline-checklist.md) | [14-gap-detector-spec.md](./14-gap-detector-spec.md)

---

## 1. 问题背景

### 1.1 当前架构的脆弱性

现有eval系统大量依赖**stderr字符串正则解析**来获取运行时状态：

`python
# eval/harness/pipeline.py
_GENERATE_ATTEMPT = re.compile(r"[harness]\s+\S+\s+\d+/\d+\s+generate\s+", re.IGNORECASE)
_HARNESS_FAIL = re.compile(r"harness.* (fail)\b", re.IGNORECASE)

# eval/runner/taxonomy.py
_GATE_LINE = re.compile(r"gate.*intent_id=(\S+).*confidence=(\S+).*route=(\S+)")
_HARNESS_STEP = re.compile(r"harness.*(\d+)/(\d+)\s+(\w+)\s+(ok|fail)", re.IGNORECASE)
`

**风险**：

| 风险类型 | 描述 | 影响 |
|---------|------|------|
| **版本脆弱** | 代码改动可能破坏正则 | 评测静默失败 |
| **解析歧义** | 字符串格式无强类型约束 | 难以调试 |
| **扩展困难** | 新增事件需修改多处正则 | 维护成本高 |
| **测试复杂** | 需构造真实stderr字符串 | mock困难 |

### 1.2 问题根源

Harness各节点输出**人类可读的日志字符串**，而非**机器可解析的结构化数据**。

---

## 2. 设计目标

### 2.1 核心目标

| 目标 | 描述 | 验收标准 |
|-----|------|---------|
| **确定性** | 事件解析结果稳定 | 相同运行产生相同事件 |
| **可测试** | 各组件可独立mock | 90%+覆盖率 |
| **可扩展** | 新增事件类型成本低 | 不超过20行代码 |
| **向后兼容** | 现有工具链继续工作 | steps格式不变 |

### 2.2 非目标

- 不改变TaskResult的输出schema
- 不要求100%替换现有正则
- 不改变Harness的执行逻辑

---

## 3. 设计方案

### 3.1 事件模型

`python
# eval/harness/events.py

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any
import json

class EventStage(Enum):
    GATE = "gate"
    LOCATE = "locate"
    GENERATE = "generate"
    VERIFY = "verify"
    PIPELINE = "pipeline"

class EventAction(Enum):
    START = "start"
    STEP = "step"
    END = "end"
    ERROR = "error"

@dataclass
class HarnessEvent:
    stage: str           # gate/locate/generate/verify/pipeline
    action: str          # start/step/end/error
    timestamp: float     # time.perf_counter()
    data: dict           # 事件特定数据
    
    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)
    
    @staticmethod
    def from_json(line: str):
        try:
            return HarnessEvent(**json.loads(line))
        except:
            return None
    
    @property
    def is_ok(self) -> bool:
        return self.data.get("status") in ("ok", "pass", True)
    
    @property
    def is_fail(self) -> bool:
        return self.data.get("status") in ("fail", "error", False)
`

### 3.2 事件类型

| 事件类型 | 触发时机 | 关键数据 |
|---------|---------|---------|
| GateEvent | 路由决策完成 | intent_id, confidence, route |
| LocateEvent | 每步定位完成 | index, total, files, snippets |
| GenerateEvent | 生成尝试 | attempt, max_attempts, used_guided_patch |
| VerifyEvent | 验证完成 | method, ok, detail |
| PipelineEvent | Pipeline结束 | ok, reason |

### 3.3 事件发射器

`python
# eval/harness/emitter.py

import sys
import time
from contextlib import contextmanager

class EventEmitter:
    def __init__(self, output=sys.stderr):
        self.output = output
        self._enabled = True
    
    def emit(self, event: HarnessEvent) -> None:
        if self._enabled:
            print(event.to_json(), file=self.output)
            self.output.flush()
    
    @contextmanager
    def disabled(self):
        original = self._enabled
        self._enabled = False
        try:
            yield
        finally:
            self._enabled = original

EMITTER = EventEmitter()

def emit_gate(intent_id: str, confidence: str, route: str) -> None:
    EMITTER.emit(GateEvent(intent_id, confidence, route, timestamp=time.perf_counter()))

def emit_locate_step(index: int, total: int, ok: bool = True) -> None:
    EMITTER.emit(LocateEvent("step", index, total, ok=ok))

def emit_locate_end(files: list, snippets: int, ok: bool) -> None:
    EMITTER.emit(LocateEvent("end", files=files, snippets=snippets, ok=ok))

def emit_generate_start(attempt: int, max_attempts: int) -> None:
    EMITTER.emit(GenerateEvent("start", attempt, max_attempts))

def emit_generate_end(ok: bool, used_guided_patch: bool = False) -> None:
    EMITTER.emit(GenerateEvent("end", ok=ok, used_guided_patch=used_guided_patch))

def emit_verify(method: str, ok: bool, detail: str = "") -> None:
    EMITTER.emit(VerifyEvent(method, ok, detail))

def emit_pipeline_end(ok: bool, reason: str = "") -> None:
    EMITTER.emit(PipelineEvent("end", ok, reason))

def emit_fallback_open() -> None:
    EMITTER.emit(PipelineEvent("fallback", ok=False, reason="fallback_open"))
`

### 3.4 事件解析器

`python
# eval/harness/parser.py

@dataclass
class ParseResult:
    events: list[HarnessEvent]
    errors: list[str]
    
    @property
    def gate_event(self) -> HarnessEvent | None:
        return next((e for e in self.events if e.stage == "gate"), None)
    
    @property
    def locate_events(self) -> list[HarnessEvent]:
        return [e for e in self.events if e.stage == "locate"]
    
    @property
    def generate_events(self) -> list[HarnessEvent]:
        return [e for e in self.events if e.stage == "generate"]
    
    @property
    def verify_event(self) -> HarnessEvent | None:
        return next((e for e in self.events if e.stage == "verify"), None)
    
    @property
    def pipeline_ok(self) -> bool | None:
        if events := [e for e in self.events if e.stage == "pipeline"]:
            return events[-1].is_ok
        return None
    
    @property
    def fallback_open(self) -> bool:
        return any(
            e.stage == "pipeline" and e.data.get("reason") == "fallback_open"
            for e in self.events
        )

def parse_events(source: str) -> ParseResult:
    events, errors = [], []
    for line in source.splitlines():
        if event := HarnessEvent.from_json(line):
            events.append(event)
    return ParseResult(events=events, errors=errors)

def smart_parse(source: str) -> ParseResult:
    # 优先JSON事件解析，fallback正则
    result = parse_events(source)
    if len(result.events) < 3:
        result = parse_fallback(source)  # 使用现有正则
    return result
`

---

## 4. 集成方案

### 4.1 Finalize集成

`python
# eval/harness/finalize.py (修改)

from eval.harness.parser import smart_parse, parse_harness_steps_from_events

def finalize_task_result(..., stderr_text: str, ...):
    # 使用结构化事件解析
    parse_result = smart_parse(stderr_text)
    
    # 从事件构建steps
    steps = parse_harness_steps_from_events(parse_result.events)
    
    # 直接从事件获取状态
    pipeline_ok = parse_result.pipeline_ok
    open_fallback = parse_result.fallback_open
    
    observability = {
        "gate": parse_result.gate_event.data if parse_result.gate_event else {},
        "last_verify": parse_result.verify_event.data if parse_result.verify_event else {},
        "events": [e.to_json() for e in parse_result.events],
        "parse_errors": parse_result.errors,
    }
`

### 4.2 GapDetector集成

`python
# eval/oracle/gap_detector.py (修改)

def detect_gaps(..., stderr: str, ...):
    parse_result = smart_parse(stderr)
    
    gate_event = parse_result.gate_event
    locate_events = parse_result.locate_events
    generate_events = parse_result.generate_events
    
    if gate_event:
        gate_data = gate_event.data
        # Gate检查逻辑
        if gate_data.get("route") == "open" and task.get("harness_intent") == "fix_bug":
            _add(result, "GATE_OPEN_ON_FIX_BUG_MSG", ...)
`

---

## 5. 迁移计划

### 阶段1：基础设施
1. 创建 eval/harness/events.py - 事件模型
2. 创建 eval/harness/emitter.py - 事件发射器
3. 创建 eval/harness/parser.py - 事件解析器
4. 创建 eval/harness/fallback_parser.py - 兼容层
5. 单元测试

### 阶段2：Harness集成
1. 修改 gate.py - 发射Gate事件
2. 修改 locate.py - 发射Locate事件
3. 修改 generate.py - 发射Generate事件
4. 修改 verify.py - 发射Verify事件
5. 修改 pipeline.py - 发射Pipeline事件

### 阶段3：Eval集成
1. 修改 finalize.py - 使用结构化事件
2. 修改 gap_detector.py - 使用结构化事件
3. 修改 taxonomy.py - 智能降级
4. 验证所有现有测试通过

### 回滚机制
`python
import os
if os.getenv("EVAL_USE_LEGACY_PARSER"):
    return parse_fallback(source)
`

---

## 6. 验收标准

### 功能验收

| 验收项 | 测试方法 | 成功标准 |
|-------|---------|---------|
| 事件解析完整性 | 对比正则解析结果 | 事件数量 >= 正则结果 |
| 状态判断一致性 | 对比pipeline_ok | 两种方式结论一致 |
| 向后兼容 | 运行L2/L3测试 | 100%通过 |
| Gap检测准确性 | 对比gap_types | 与正则版本一致 |

### 性能验收

| 指标 | 目标 |
|-----|------|
| 解析延迟 | < 1ms per 1000行 |
| 内存增量 | < 10KB per 任务 |

---

## 7. 文件清单

| 文件 | 操作 |
|-----|------|
| eval/harness/events.py | 新增 |
| eval/harness/emitter.py | 新增 |
| eval/harness/parser.py | 新增 |
| eval/harness/fallback_parser.py | 新增 |
| eval/harness/__init__.py | 修改 |
| eval/harness/finalize.py | 修改 |
| eval/oracle/gap_detector.py | 修改 |
| eval/runner/taxonomy.py | 修改 |
| mini_coding_agent/modes/graph/gate.py | 修改 |
| mini_coding_agent/modes/graph/nodes/*.py | 修改 |
| tests/l1/test_events.py | 新增 |
| tests/l1/test_parser.py | 新增 |

---

## 8. 附录：事件Schema示例

`json
{"stage": "gate", "action": "end", "timestamp": 1234.567, "data": {"intent_id": "fix_bug", "confidence": "high", "route": "harness_pipeline", "status": "ok"}}

{"stage": "locate", "action": "step", "timestamp": 1234.568, "data": {"index": 1, "total": 3, "status": "ok"}}

{"stage": "generate", "action": "start", "timestamp": 1234.570, "data": {"attempt": 1, "max_attempts": 3, "status": "ok"}}

{"stage": "verify", "action": "end", "timestamp": 1234.580, "data": {"method": "pytest", "status": "ok", "detail": ""}}

{"stage": "pipeline", "action": "end", "timestamp": 1234.590, "data": {"status": "ok", "reason": ""}}

{"stage": "pipeline", "action": "fallback", "timestamp": 1234.585, "data": {"status": "fail", "reason": "fallback_open"}}
`

---

*15-p0-structured-events.md | Phase 9 | 2026-06-24*

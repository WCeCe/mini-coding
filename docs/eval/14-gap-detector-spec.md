# GapDetector 规格（波次 E）

> 返回：[`12-wave-e-roadmap.md`](./12-wave-e-roadmap.md) · 对照：[`04-failure-taxonomy.md`](./04-failure-taxonomy.md)

`failure_type` 是**事后**启发式归类；GapDetector 在 finalize 前基于 session/stderr/node_outputs 做**零 LLM 规则检测**，输出 `gap_types[]`。

---

## 1. 与 failure_type 的关系

| 机制 | 时机 | 输出 |
|------|------|------|
| GapDetector | `finalize_task_result` 之前 | `gap_types: list[str]` |
| failure_type | finalize 汇总 | 单值主因 |
| pipeline contract | 有 architecture 时 | `pipeline_ok` |

`gap_types` 可多个；`failure_type` 取优先级最高者。

---

## 2. 规则表（目标 ≥20）

### Gate

| gap_type | 条件 |
|----------|------|
| `GATE_OPEN_ON_FIX_BUG_MSG` | message 含 Traceback/pytest fail，但 route=open |
| `GATE_LOW_ON_CLEAR_FIX` | confidence=low 且 harness_intent=fix_bug |
| `GATE_WRONG_INTENT` | arch 期望 intent_id ≠ actual |

### Locate

| gap_type | 条件 |
|----------|------|
| `LOCATE_EMPTY_SNIPPETS` | locate 完成但无 source line snippets |
| `LOCATE_DECOY_TOUCHED` | changed ∩ forbid_decoy ≠ ∅ |
| `LOCATE_MUST_FILE_MISSING` | must_include_files 未命中 |
| `LOCATE_RIG_REQUIRED_BUT_UNUSED` | must_use_rig 但 stage_trace.rig 未 built |

### Generate

| gap_type | 条件 |
|----------|------|
| `GENERATE_FINAL_ON_FIX_BUG` | fix_bug generate 返回 `<final>` |
| `GENERATE_PROTOCOL_INVALID` | stderr 含「须返回 tool」 |
| `GENERATE_PATCH_MATCH_FAIL` | old_text 0/多次匹配 |
| `GENERATE_GUIDED_PATCH_BYPASS` | must_use_guided_patch 但 session 无 guided 标记 |
| `GENERATE_POLICY_BLOCK_TESTS` | 试图 patch tests/ |

### Verify

| gap_type | 条件 |
|----------|------|
| `VERIFY_PY_COMPILE_ON_TESTS` | 有 tests/ 但 method=py_compile |
| `VERIFY_LOCK_TESTS_VIOLATION` | lock_tests 失败 |
| `VERIFY_PYTEST_FAIL` | pytest exit ≠ 0 |

### Pipeline / Retry

| gap_type | 条件 |
|----------|------|
| `RETRY_NOT_TRIGGERED` | verify fail 后 generate_attempts 未增 |
| `RETRY_EXHAUSTED` | attempts ≥ max 且 verify 仍 fail |
| `OPEN_FALLBACK` | stderr 含「降级 open」（历史） |
| `PIPELINE_FAIL_OUTCOME_OK` | 异常：pipeline fail 但 grading 过 |

---

## 3. API

```python
# eval/oracle/gap_detector.py

@dataclass
class GapResult:
    gap_types: list[str]
    details: list[dict]  # {type, message, stage?}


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
    ...
```

### 3.1 TaskResult 扩展

```json
{
  "gap_types": ["GENERATE_PROTOCOL_INVALID"],
  "failure_type": "generate_protocol"
}
```

---

## 4. 实现阶段

| 阶段 | 规则数 | 文件 |
|------|--------|------|
| E2 起步 | 8 | `gap_detector.py` + tests |
| E2 完成 | 20 | 覆盖 checklist 主要 Phase |
| E7 | 映射表 | gap_type → checklist 项 ID |

---

## 5. 测试

`tests/l1/oracle/test_gap_detector.py` — 纯 dict session/stderr fixture，零 LLM。

---

*14-gap-detector-spec.md · 波次 E*

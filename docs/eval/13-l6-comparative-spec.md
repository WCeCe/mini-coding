# L6 对照与 Ablation 规格（波次 E）

> 返回：[`12-wave-e-roadmap.md`](./12-wave-e-roadmap.md)

L6 回答：**Graph harness 相对 Open loop 强在哪？每个架构开关的边际价值是多少？**

---

## 1. 对照实验（Graph vs Open）

### 1.1 命令（规划）

```bash
# 单题双跑
python -m eval.runner.cli --suite comparative --variant graph,open --task arch_rig_neighbor_01

# 全 comparative 套件
python -m eval.runner.cli --suite comparative --variant graph,open --report json -o eval/runs/comparative.json
```

### 1.2 公平性约束

| 项 | 规则 |
|----|------|
| message | 完全相同 |
| workspace | 同一 `setup_files` |
| Open 步数上限 | 与 Graph 最大步数对齐（或固定如 12） |
| 模型 / 温度 | 相同 |

### 1.3 Graph 跑法

`handle_ask(..., harness_enabled=True)`

### 1.4 Open 跑法

`handle_ask(..., harness_enabled=False)` 或 `--variant open`

### 1.5 报告结构

```json
{
  "task_id": "arch_rig_neighbor_01",
  "variants": {
    "graph": {
      "pipeline_ok": true,
      "outcome_ok": true,
      "generate_attempts": 1,
      "failure_type": "pipeline_ok"
    },
    "open": {
      "pipeline_ok": null,
      "outcome_ok": true,
      "steps": 8,
      "failure_type": "outcome_ok"
    }
  },
  "delta": {
    "pipeline_ok": 1,
    "outcome_ok": 0,
    "steps": -7
  }
}
```

### 1.6 结项标准

- 15 题标记 `comparative` + `ablation_sensitive`
- **≥10/15** 题 Graph `pipeline_ok` 率 ≥ Open + 25%（Open 的 pipeline_ok 记为 null 时按 outcome 对比步数）

---

## 2. Ablation 实验

### 2.1 环境变量（仅 eval 注入）

| 变量 | 效果 |
|------|------|
| `MINI_AGENT_NO_RIG=1` | 跳过 RIG build / neighbor |
| `MINI_AGENT_MAX_GENERATE_RETRIES=0` | 禁用 verify→generate retry |
| `MINI_AGENT_GUIDED_PATCH=0` | 回退 7.0 自填 old_text |
| `MINI_AGENT_LOCATE_FAIL_FAST=0` | 关闭 snippet 门槛 fail |

### 2.2 命令（规划）

```bash
python -m eval.runner.cli --suite live-arch --ablation no-rig
python -m eval.runner.cli --suite live-arch --ablation no-retry
```

### 2.3 敏感题要求

`ablation_sensitive: ["rig", "retry"]` 标记在 task JSON。

### 2.4 结项标准

- 关 RIG 在 `requires_rig_neighbor` 题上 `pipeline_ok` 下降 ≥40%
- 关 retry 在 `requires_verify_retry` 题上 `pipeline_ok` 下降 ≥40%

---

## 3. 实现文件（Phase E4）

| 文件 | 职责 |
|------|------|
| `eval/runner/comparative.py` | 双跑编排 |
| `eval/runner/cli.py` | `--variant` `--ablation` |
| `mini_coding_agent/modes/graph/pipeline.py` | 读 ablation env |
| `eval/runner/reporting.py` | comparative 报告格式 |

---

*13-l6-comparative-spec.md · 波次 E*

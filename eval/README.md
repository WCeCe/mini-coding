# Eval

Oracle 独立判分 + Harness 跑题；按 **L1–L5** 分层测试。

## 目录结构

```
eval/
├── oracle/          # 裁判（与 Agent 解耦）
│   ├── grading.py       grade_workspace()
│   ├── spec.py          OracleSpec
│   ├── integrity.py     lock_tests / must_modify
│   ├── oracles/         pytest fail_to_pass
│   └── meta/            validate_task_quality()
│
├── harness/         # Agent 跑题
│   ├── agent_env.py     build_agent / lock_tests env
│   ├── fake_runner.py   L2/L3 pipeline 模式
│   ├── live_runner.py   L4 live 模式
│   ├── pipeline.py      过程契约 assert_pipeline_contract
│   └── finalize.py      TaskResult 汇总
│
├── catalog/         # 题库管理
│   ├── loaders.py       load_tasks / load_tasks_by_suite / load_live_arch_tasks
│   ├── validators.py
│   └── coverage/        覆盖矩阵
│
├── runner/          # CLI + 报告
│   ├── cli.py           eval run --mode pipeline|live
│   ├── reporting.py
│   └── taxonomy.py
│
├── tasks/
│   ├── tasks.json       统一题库（波次 E：`suites` 分集）
│   ├── WAVE-E-SUITES.md  suite 体系说明
│   ├── l4/README.md     legacy 占位
│   └── contract/README.md
│
├── L4-ONLY-DECISION.md  （历史）→ 见 WAVE-E-SUITES.md
└── run_eval.py      # 向后兼容 CLI（默认 live）
```

## 测试分层（tests/）

| 层 | 目录 | 测什么 |
|----|------|--------|
| L1 | `tests/l1/oracle/`, `tests/l1/catalog/`, `tests/diagnostic/`, `tests/test_harness_*` | 零件逻辑 |
| L2 | `tests/l2/` | 管道打通（FakeModel） |
| L3 | `tests/l3/` | 管道边角 |
| L4-arch | `python -m eval.runner.cli --suite live-arch` | 真模型 + architecture 门禁 |
| L4-cap | `python -m eval.runner.cli --suite live-cap` | smoke（12 条） |
| L5 | `tests/l5/` | 回归 |

## 用法

**加载 API**（`eval.catalog` / `eval.run_eval` 相同）：

| 函数 | 返回 |
|------|------|
| `load_tasks()` | 全量 **19** 题 |
| `load_tasks_by_suite("contract")` | **7** 题 L2 契约 |
| `load_live_arch_tasks()` | **2** 题 L4-arch（增长中） |
| `load_live_cap_tasks()` | **12** 题 smoke |
| `load_live_tasks()` | live-arch ∪ live-cap（**14**） |
| `load_l4_tasks()` | 向后兼容 → `load_live_cap_tasks()` |

```bash
# L2/L3 pipeline（CI，零 Ollama）
python -m eval.runner.cli --mode pipeline

# L4 live
python -m eval.runner.cli --mode live --task nameerror_greet --tasks eval/tasks/tasks.json

# 单题 meta-eval
python -m eval.runner.cli --validate-task nameerror_calc

# 向后兼容
python eval/run_eval.py --task nameerror_greet
```

## 跑题流程

```
catalog.load_tasks | load_live_tasks | load_pipeline_tasks
  → oracle.workspace.setup
  → harness.fake_runner | live_runner
  → harness.pipeline（过程，可选）
  → oracle.grading（终点）
  → runner.report
```

# L4-only 与 L2 契约任务划分

> **单一真相源**：[`tasks/tasks.json`](./tasks/tasks.json)（19 题）  
> **加载**：`load_tasks()` 全量 · `load_live_tasks()` L4 · `load_pipeline_tasks()` L2/L3

---

## 划分原则

| 集合 | 数量 | 筛选 | 跑法 |
|------|------|------|------|
| **L4-only（live）** | 12 | `tags` 含 `live` | `python -m eval.runner.cli --mode live` |
| **L2/L3 契约（pipeline）** | 7 | 含 `fake_script` + `architecture` | `python -m eval.runner.cli --mode pipeline` |
| **合计** | 19 | 两集合 **互斥** | — |

L4-only 题**无** `fake_script` / `architecture`，仅测真模型 fix_bug 能力。  
Pipeline 题**有**契约字段，用 FakeModel 在 CI 断言 `pipeline_ok` + `outcome_ok`。

---

## L4-only（12 条）

| task_id | tier | 用户困难类型 |
|---------|------|--------------|
| `syntaxerror_paren` | easy | 语法错误（括号） |
| `syntaxerror_colon` | easy | 函数定义缺冒号 |
| `nameerror_greet` | easy | NameError（pytest 报错） |
| `nameerror_index` | easy | NameError（traceback） |
| `wrong_operator_calc` | easy | 运算符写反 |
| `wrong_comparison_max` | easy | 比较方向错误 |
| `importerror_sqrt` | easy | 错误 import 名 |
| `missing_return_abs` | easy | 缺 return |
| `empty_body_double` | easy | 函数体 pass 无逻辑 |
| `off_by_one_range` | easy | 循环边界 off-by-one |
| `no_file_hint_add` | medium | 消息无路径/traceback |
| `logic_median_even` | medium | 中等逻辑（median） |

覆盖矩阵：`eval/catalog/coverage/l4.py` → `L4_DIFFICULTY_COVERAGE`

---

## L2/L3 契约（7 条）

| task_id | dimension | 测的架构点 |
|---------|-----------|------------|
| `nameerror_calc` | multi_file | Gate + slots + generate + verify |
| `off_by_one_sum` | — | verify 必须 pytest + lock_tests |
| `bench_retry_off_by_one` | retry | verify→generate retry |
| `bench_decoy_calc_backup` | decoy | Locate 不被 decoy 误导 |
| `bench_gate_explain_boundary` | gate_boundary | explain 不误入 fix_bug |
| `bench_no_rig_search` | no_rig | 无 index.db 回退 |
| `import_chain_rate` | multi_file | 改 root cause 非 symptom |

覆盖矩阵：`eval/catalog/coverage/contract.py` → `CONTRACT_COVERAGE`

测试入口：`tests/l2/test_pipeline_main.py` · `tests/l3/test_pipeline_bench.py`

---

## 与历史基线的关系

`eval/baselines/live-qwen2.5-coder-7b-post*.json` 中 **19/19** 为重构前「全 catalog 跑 live」口径。  
当前 `--mode live` 仅跑 **12 条 L4-only**；pipeline 7 条改由 FakeModel CI 覆盖。  
对比旧基线前请确认任务集一致，或重新 `--save-baseline` 生成 12 题基线。

---

## 新增任务 checklist

1. 写入 `eval/tasks/tasks.json`（不要另建 `l4/`、`contract/` 子目录 JSON）
2. L4-only：`tags: ["live"]`，无 `fake_script`
3. Pipeline 契约：`tags: ["pipeline"]` + `architecture` + `fake_script`
4. 登记覆盖矩阵（`coverage/l4.py` 或 `coverage/contract.py`）
5. 补 L1 meta-eval：`python -m eval.runner.cli --validate-task <id>`

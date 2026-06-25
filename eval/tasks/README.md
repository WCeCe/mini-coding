# Eval 任务清单

**统一题库：** [`tasks.json`](./tasks.json)（19 题 = **12 live** + **7 pipeline**，互斥）

| tags | 含义 | 跑法 | 数量 |
|------|------|------|------|
| `live` | L4 真模型能力探针 | `--mode live` | 12 |
| `pipeline` | L2/L3 FakeModel 管道契约 | `--mode pipeline` | 7 |
| `bench_*` | L3 架构维度（pipeline 子集） | 同 pipeline | 5 |

## 命令

```bash
# L2/L3 管道（CI）
python -m eval.runner.cli --mode pipeline

# L4 Live
python -m eval.runner.cli --mode live --task nameerror_greet

# 入库前 meta-eval
python -m eval.runner.cli --validate-task nameerror_calc

# 向后兼容
python eval/run_eval.py --task nameerror_greet
```

## 目录说明

- `tasks.json` — 唯一主题库
- `l4/`、`contract/` — legacy 占位目录（README 指向 `tasks.json`）
- 划分说明：[`../L4-ONLY-DECISION.md`](../L4-ONLY-DECISION.md)

加载：`from eval.catalog import load_tasks, load_live_tasks, load_pipeline_tasks`

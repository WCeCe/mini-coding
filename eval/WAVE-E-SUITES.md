# 波次 E：Suite 体系（取代 L4-only 互斥）

> **单一真相源**：[`tasks/tasks.json`](./tasks/tasks.json)  
> **完整路线图**：[`docs/eval/12-wave-e-roadmap.md`](../docs/eval/12-wave-e-roadmap.md)

---

## 变更摘要（2026-06）

波次 D 的 **live / pipeline 互斥**已废除，改为 **`suites`**：

| suite | 含义 | 加载 API |
|-------|------|----------|
| `contract` | FakeModel + architecture（L2/L3） | `load_pipeline_tasks()` |
| `live-arch` | Ollama + architecture 必填（L4 架构门禁） | `load_live_arch_tasks()` |
| `live-cap` | Ollama smoke（L4 非门禁） | `load_live_cap_tasks()` |
| `comparative` | L6 Graph vs Open（规划） | `load_comparative_tasks()` |

一题可属多 suite，例如 `nameerror_calc`：`["contract", "live-arch"]`。

---

## CLI

```bash
# L2 契约（CI）
python -m eval.runner.cli --suite contract

# L4 架构压测（默认 strict_pipeline）
python -m eval.runner.cli --suite live-arch

# L4 smoke（原 12 条 easy live）
python -m eval.runner.cli --suite live-cap

# 全部 live（arch + cap）
python -m eval.runner.cli --suite live-all
# 等价于 --mode live
```

---

## Legacy tags

`tags: ["live"]` / `["pipeline"]` 仍保留，用于推断 `suites`；新题请**显式写 suites**。

---

## 历史文档

原「L4-only 12 + pipeline 7 互斥」见 git 历史中的本文件旧版；勿再按互斥规则新增任务。

# 波次 E：完整架构评估体系（AES）路线图

> **状态**：🚧 进行中（2026-06）  
> **前置**：波次 D 结项 ✅（L1–L5 骨架、`pipeline_ok`/`outcome_ok`、7 契约题）  
> **返回**：[`README.md`](./README.md) · 波次 D：[`10-implementation-roadmap.md`](./10-implementation-roadmap.md)

---

## 1. 目标陈述

将 eval 从「fix_bug 回归脚手架」升级为**可支撑架构迭代决策、可长期演进的架构评估体系（Architecture Evaluation System, AES）**。

**核心原则**：一切围绕 Graph harness 的设计赌注可测量、可对照、可回归——不是 HumanEval 式通用 benchmark。

---

## 2. 结项成功定义（Done Definition）

| # | 问题 | 结项标准 |
|---|------|----------|
| Q1 | fix_bug DAG 每环节是否按契约工作？ | `05-pipeline-checklist` **58/58**；L2 契约题 **≥28**；`CONTRACT_COVERAGE` 16 槽全满 |
| Q2 | 真模型下架构是否成立？ | L4-arch **≥22** 题，**100%** 含 `architecture`；默认 strict；双绿基线 |
| Q3 | 架构比 Open loop 强在哪？ | L6：**15** 题 Graph vs Open，`Δ(pipeline_ok)` 可报告 |
| Q4 | 每个设计赌注的边际价值？ | Ablation 4 种；**≥12** 敏感题可测退化 |
| Q5 | 五类 intent DAG 不是死代码？ | 每 intent **≥2** contract + **≥1** live-arch |
| Q6 | 问题不会复发？ | L5 **≥30** 条；QA_LOG 闭环 |

**非目标**：SWE-bench、新 pip 依赖、把模型智商当主指标。

---

## 3. 七层体系（波次 E 后）

```
L1   组件诊断（零 LLM）
L2   契约回归（FakeModel + architecture）
L3   架构维度 Bench（dimension 标签）
L4-arch  Live 架构压测（Ollama + architecture 必填，strict 默认）  ← 新主 live
L4-cap   Live 能力 smoke（可选，非门禁）
L5   踩坑固化（QA_LOG → regression）
L6   对照与 Ablation（Graph vs Open、RIG/retry/guided patch 开关）
```

### 3.1 废除 live/pipeline 互斥

波次 D 的 `L4-ONLY-DECISION` 互斥设计是结构性缺陷。波次 E 用 **`suites`** 替代：

| suite | 跑法 | 门禁 |
|-------|------|------|
| `contract` | FakeModel + L2 | CI 必绿 |
| `live-arch` | Ollama + architecture | nightly / 发版前 |
| `live-cap` | Ollama smoke | 非门禁 |
| `comparative` | L6 双跑 | weekly |

一题可属多 suite（如 `contract` + `live-arch`）。

---

## 4. 实施阶段

### Phase E0：规格与门禁（第 1 周）✅ 启动

- [x] `12-wave-e-roadmap.md`（本文）
- [x] `11-task-design-guide.md`
- [x] `13-l6-comparative-spec.md`
- [x] `14-gap-detector-spec.md`
- [ ] `05-pipeline-checklist.md` 逐项标注目标用例 ID

### Phase E1：Schema 与 Loader（第 1–2 周）🚧

- [x] `suites` 字段 + `eval/catalog/suites.py`
- [x] 废除 tags 互斥校验；legacy tags 自动推断 suites
- [x] CLI `--suite`；`live-arch` 默认 `--strict-pipeline`
- [x] 现有 19 题迁移 `suites`
- [x] `L4_ARCH_COVERAGE` 矩阵占位
- [ ] 更新 `L4-ONLY-DECISION.md` → 指向本文

### Phase E2：GapDetector + Contract 扩展（第 2–4 周）✅

- [x] `eval/oracle/gap_detector.py` ≥20 规则（25 条）
- [x] 扩展 `assert_pipeline_contract`（guided_patch、must_use_rig、expect_fail）
- [x] 填满 4 个 contract 空槽 + 新增契约题至 20（矩阵 23 槽）
- [x] Agent session 观测元数据（`locate_used_rig`、`generate_used_guided_patch`）
- [x] L1 负路径测试 `tests/l1/oracle/test_pipeline_negative.py`

### Phase E3：L4-arch 题库（第 4–7 周）

- [ ] 22 道架构触发器题（见 `coverage/l4_arch.py`）
- [ ] 标准化 `oracle` 块；`--validate-task` 入库门禁
- [ ] 基线 `live-arch-{model}-{date}.json`

### Phase E4：L6 对照与 Ablation（第 6–8 周）

- [ ] `eval/runner/comparative.py`
- [ ] Ablation env：`MINI_AGENT_NO_RIG` 等
- [ ] 15 题 comparative 标记

### Phase E5：五类 Intent（第 7–9 周）

- [ ] explain / generate_code / refactor / project_ops 各 ≥3 题

### Phase E6：CI 与 L5 闭环（第 8–10 周）

- [ ] CI job 拆分；基线 compare 门禁
- [ ] L5 ≥30 条

### Phase E7：结项审计（第 10–12 周）

- [ ] Architecture Report 模板；波次 E Done 验收

---

## 5. 题库目标（结项 ~55 题）

| 分组 | 题数 | suite |
|------|------|-------|
| L2 契约库 | 28 | contract |
| L4-arch | 22 | live-arch |
| L4-cap smoke | ≤5 | live-cap |
| L6 comparative | 15 | comparative（子集） |
| 五 intent | 10 | 混合 |

详见 [`11-task-design-guide.md`](./11-task-design-guide.md)。

---

## 6. 主指标：Architecture Health Score (AHS)

```
AHS = 0.4 × contract_pass_rate
    + 0.4 × live_arch_dual_green_rate
    + 0.1 × comparative_delta_pipeline_ok
    + 0.1 × (1 - unknown_failure_rate)
```

**发版门禁**（结项后启用）：

- contract：100% 双绿
- live-arch：dual_green ≥ 基线 − 2%
- comparative：Graph `pipeline_ok` ≥ Open + 25%（15 题均值）

---

## 7. 入库 PR Checklist（强制）

- [ ] 设计卡（架构赌注 + 触发器 + oracle）
- [ ] `validate_task` 零错误
- [ ] `--validate-task` meta-eval 通过（medium+）
- [ ] 登记 `CONTRACT_COVERAGE` 或 `L4_ARCH_COVERAGE`
- [ ] L2 parametrized 覆盖（若有 fake_script）

---

## 8. 风险

| 风险 | 缓解 |
|------|------|
| live-arch 题编写耗时 | 设计卡评审；每周 5–6 题 |
| 真模型 flaky | 3 次 majority；flaky 标记 |
| Schema 迁移破坏 CI | E1 保留 tags 推断 suites |
| Graph vs Open 不公平 | 同步数、同步 message |

---

*12-wave-e-roadmap.md · 波次 E · 2026-06*

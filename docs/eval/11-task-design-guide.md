# 任务设计指南（波次 E）

> 返回：[`12-wave-e-roadmap.md`](./12-wave-e-roadmap.md) · Schema：[`03-task-schema.md`](./03-task-schema.md)

每道入库题目必须填写**设计卡**并通过评审。禁止「单文件一行 fix、不触发 architecture」的同质题。

---

## 1. 设计卡模板

```markdown
### task_id: <id>

**架构赌注**：checklist Phase X · contract slot `gate.fix_bug_high` / L4_ARCH `requires_rig_neighbor`

**如何 force 触发**：
- （例）pytest 只挂 tests/test_cart.py，bug 在 src/cart.py 三层 import 外

**Oracle 防作弊**：
- fail_to_pass: [...]
- wrong_patches: [hardcode, 改 decoy, ...]
- hidden tests: yes/no

**FakeModel 负路径**（contract）：
- 第一步 gate low → 期望 pipeline_must_succeed=false

**预期 live failure_type**：
- generate_protocol / locate_wrong_file / ...

**suites**：contract | live-arch | live-cap | comparative
```

---

## 2. 禁止入库

| 类型 | 原因 |
|------|------|
| 单文件 1 行 fix，无 architecture 断言 | 不测架构 |
| 与已有题同质（同触发器 + 同文件布局） | 矩阵虚假饱和 |
| buggy baseline 能通过 oracle | meta-eval 失败 |
| wrong_patches 能过 | 反作弊无效 |

---

## 3. suite 选择

| suite | 何时使用 |
|-------|----------|
| `contract` | 有 `fake_script` + `architecture`；CI 回归 |
| `live-arch` | 有 `architecture`；force 架构环节；真模型门禁 |
| `live-cap` | 仅 smoke；无 architecture 要求 |
| `comparative` | 预期 Graph 显著优于 Open |

**双 suite**：`["contract", "live-arch"]` — 同一题 FakeModel + Ollama 双跑。

---

## 4. tier 定义（波次 E）

| tier | 定义 |
|------|------|
| easy | 单文件；消息含路径；不 force retry |
| medium | 多文件 **或** 无路径 **或** force retry/decoy/RIG |
| hard | 5+ 文件；hidden tests；需 2+ retry 或 root cause 链 ≥3 跳 |

---

## 5. oracle 标准块（medium+ 必填）

```json
{
  "oracle": {
    "fail_to_pass": ["tests/test_x.py::test_y"],
    "pass_to_pass": ["tests/test_z.py::test_ok"],
    "run_hidden_tests": true,
    "wrong_patches": [
      {
        "description": "symptom fix only",
        "files": { "app.py": "..." }
      }
    ]
  }
}
```

入库前：`python -m eval.runner.cli --validate-task <id>`

---

## 6. architecture 扩展字段

见 [`03-task-schema.md`](./03-task-schema.md) 波次 E 增补：

- `locate.must_use_rig`
- `locate.forbid_decoy_files`
- `generate.must_use_guided_patch`
- `generate.forbid_protocol_final`

---

## 7. L4-arch 触发器类别

登记于 `eval/catalog/coverage/l4_arch.py`：

| 触发器 | 说明 |
|--------|------|
| `requires_rig_neighbor` | bug 在 import 链深处 |
| `requires_decoy_resistance` | 存在相似/decoy 文件 |
| `requires_verify_retry` | 需 retry 才能过 |
| `requires_no_file_hint` | 无 traceback |
| `requires_lock_tests` | 模型易改 tests |
| `requires_partial_test_pass` | 部分用例绿误导 |
| `requires_gate_precision` | fix/explain/refactor 边界 |
| `requires_multi_file_root` | symptom ≠ root cause |

每类结项时 **≥2** 题。

---

*11-task-design-guide.md · 波次 E*

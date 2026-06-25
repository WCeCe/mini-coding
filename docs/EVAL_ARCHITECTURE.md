# Mini-Coding Eval 评估系统完整文档

## 目录

1. [概述](#1-概述)
2. [核心概念](#2-核心概念)
3. [任务定义](#3-任务定义)
4. [评估流程](#4-评估流程)
5. [Oracle终判](#5-oracle终判)
6. [测试验证详解](#6-测试验证详解)
7. [文件约束](#7-文件约束)
8. [结果与报告](#8-结果与报告)
9. [完整示例](#9-完整示例)

---

## 1. 概述

### 1.1 Eval系统是什么？

Eval是Mini-Coding框架的**自动化评估系统**，用于验证框架是否正确完成任务。

`
用户报告错误
    ↓
框架自动修复
    ↓
Eval验证修复是否正确
    ↓
通过/失败
`

### 1.2 为什么需要Eval？

| 问题 | Eval的作用 |
|------|------------|
| 框架修复对不对？ | Oracle运行pytest验证 |
| 框架会不会误改文件？ | check_lock_tests检查 |
| 修复引入新bug？ | pass_to_pass回归测试 |
| 框架路由决策对不对？ | observability记录 |

### 1.3 评估层级

`
┌─────────────────────────────────────────────────────────────────┐
│                    评估层级金字塔                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│                        ▲                                          │
│                       /│\                                         │
│                      / │ \                                        │
│                     /  │  \                                       │
│                    /   │   \                                      │
│                   /    │    \                                     │
│                  /     │     \                                    │
│                 ┌──────┴──────┐                                   │
│                 │  端到端通过   │  ← 最终结果                       │
│                 ├─────────────┤                                   │
│                 │  pytest通过   │  ← 功能正确                       │
│                 ├─────────────┤                                   │
│                 │ 约束检查通过  │  ← 没有越界                       │
│                 ├─────────────┤                                   │
│                 │ lock检查通过  │  ← 测试文件未改                   │
│                 └─────────────┘                                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
`

---

## 2. 核心概念

### 2.1 关键术语

| 术语 | 定义 |
|------|------|
| Task（任务） | 一个需要框架解决的bug或功能 |
| Setup Files | 任务的初始文件状态 |
| Test（测试） | 验证代码行为是否正确的断言 |
| Oracle | 独立的验证模块，不信任框架自述 |
| Lock Tests | 禁止修改的测试文件 |

### 2.2 设计原则

1. **隔离执行**：每个任务在临时目录运行，不污染原环境
2. **独立验证**：Oracle不信任框架，自行运行pytest
3. **行为验证**：不关心怎么修，只关心结果对不对
4. **约束保护**：防止框架误改文件

---

## 3. 任务定义

### 3.1 任务Schema

`json
{
    "id": "wrong_operator_calc",
    "tier": "easy",
    "lock_tests": true,
    "message": "calc.add(2, 3) 返回 -1，应该是 5",
    "setup_files": {
        "calc.py": "def add(a, b):\n    return a - b\n",
        "tests/test_calc.py": "from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
    },
    "verify": "pytest",
    "harness_intent": "fix_bug",
    "suites": ["live-cap"]
}
`

### 3.2 字段说明

| 字段 | 必须 | 说明 | 示例 |
|------|------|------|------|
| id | ✅ | 任务唯一标识 | "wrong_operator_calc" |
| tier | ✅ | 难度等级 | "easy", "medium", "hard" |
| lock_tests | ✅ | 是否锁定测试文件 | true/false |
| message | ✅ | 用户的错误报告 | "pytest报错: NameError" |
| setup_files | ✅ | 初始文件内容 | {文件名: 内容} |
| verify | ✅ | 验证方式 | "pytest", "py_compile", "none" |
| harness_intent | ✅ | 预期的intent | "fix_bug", "generate_code" |
| suites | ❌ | 归属的测试套件 | ["live-cap"] |
| oracle | ❌ | 高级判分配置 | {fail_to_pass: [...]} |

### 3.3 任务的来源

`
┌─────────────────────────────────────────────────────────────────┐
│                    任务是如何创建的？                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  出题者（你/开发者）手动编写：                                  │
│                                                                 │
│  1. 选择一个真实场景作为bug                                    │
│     例如：运算符写错、缺少return、import错误                     │
│                                                                 │
│  2. 编写有bug的代码                                             │
│     calc.py: return a - b  ← 应该是 +                         │
│                                                                 │
│  3. 编写测试用例验证正确行为                                    │
│     tests/test_calc.py: assert add(2, 3) == 5                 │
│                                                                 │
│  4. 打包成任务JSON                                             │
│                                                                 │
│  → 这些文件是"出题者特意创建的"，不是环境中原本就有的          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
`

---

## 4. 评估流程

### 4.1 完整流程图

`
┌─────────────────────────────────────────────────────────────────────────┐
│                        完整评估流程                                    │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  1. 任务加载                                                        │
│     tasks.json → validate_task() → [Task]                               │
│                                                                         │
│  2. 创建临时工作区                                                  │
│     ┌─────────────────────────────────────────────────────────┐        │
│     │  在系统临时目录创建隔离的工作区                        │        │
│     │  复制 setup_files 到临时目录                           │        │
│     └─────────────────────────────────────────────────────────┘        │
│                                                                         │
│  3. Agent执行                                                       │
│     ┌─────────────────────────────────────────────────────────┐        │
│     │  build_eval_agent()                                   │        │
│     │       │                                                 │        │
│     │       ├── Gate: 识别intent                             │        │
│     │       │     intent_id = "fix_bug"                     │        │
│     │       │     confidence = "high"                        │        │
│     │       │     route = "harness_pipeline"                │        │
│     │       │                                                 │        │
│     │       ├── Pipeline执行                                 │        │
│     │       │     locate → generate → verify                │        │
│     │       │                                                 │        │
│     │       └── Agent修复代码                                │        │
│     │             calc.py: return a - b                      │        │
│     │                       ↓                                │        │
│     │             calc.py: return a + b  ← 修复完成         │        │
│     └─────────────────────────────────────────────────────────┘        │
│                                                                         │
│  4. Oracle终判                                                     │
│     ┌─────────────────────────────────────────────────────────┐        │
│     │  grade_workspace(临时目录, task)                         │        │
│     │       │                                                 │        │
│     │       ├── check_lock_tests(): 测试文件被改了吗？       │        │
│     │       │                                                 │        │
│     │       ├── check_file_constraints(): 约束违反了吗？    │        │
│     │       │                                                 │        │
│     │       └── run_behavior_oracle(): pytest通过了吗？    │        │
│     └─────────────────────────────────────────────────────────┘        │
│                                                                         │
│  5. 结果收集                                                        │
│     finalize_task_result() → TaskResult                              │
│                                                                         │
│  6. 报告生成                                                        │
│     format_report_markdown() → 可读报告                             │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
`

### 4.2 临时工作区隔离

`python
# 伪代码演示
def run_live_task(task):
    with task_workspace(task_id) as temp_dir:
        # 1. 复制初始文件
        for filename, content in task["setup_files"]:
            (temp_dir / filename).write_text(content)
        
        # 2. Agent在临时目录执行
        agent = build_eval_agent(temp_dir)
        answer = handle_ask(agent, task["message"])
        
        # 3. Oracle在同一个临时目录验证
        #    不信任Agent的输出，自己运行pytest
        result = grade_workspace(temp_dir, task)
        
        # 4. 临时目录被销毁，不污染原环境
        return result
`

**关键点**：Agent修改的代码和Oracle验证的代码在同一个临时目录中。

---

## 5. Oracle终判

### 5.1 判定流程

`
┌─────────────────────────────────────────────────────────────────┐
│                    Oracle判定流程                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  grade_workspace(root, task)                                   │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │ Step 1: check_lock_tests                                │  │
│  │                                                          │  │
│  │ 检查 setup_files 中的测试文件是否被修改                   │  │
│  │                                                          │  │
│  │ setup_files:                                            │  │
│  │   tests/test_calc.py  ← 这是测试文件                    │  │
│  │                                                          │  │
│  │ 临时目录中的 tests/test_calc.py 是否与setup一致？        │  │
│  │   ✅ 一致 → 通过，继续                                   │  │
│  │   ❌ 被修改 → 失败，返回错误                             │  │
│  └─────────────────────────────────────────────────────────┘  │
│                              │                                   │
│                              ▼                                   │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │ Step 2: check_file_constraints                          │  │
│  │                                                          │  │
│  │ 检查 must_modify / must_not_modify 约束                 │  │
│  │                                                          │  │
│  │ 任务定义了这些约束吗？                                   │  │
│  │   没有 → 跳过                                            │  │
│  │   有 → 检查是否违反                                      │  │
│  │       ❌ 违反 → 失败                                     │  │
│  │       ✅ 通过 → 继续                                    │  │
│  └─────────────────────────────────────────────────────────┘  │
│                              │                                   │
│                              ▼                                   │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │ Step 3: run_behavior_oracle                            │  │
│  │                                                          │  │
│  │ 运行pytest验证功能正确性                                 │  │
│  │                                                          │  │
│  │ subprocess.run(["pytest", "tests/"])                   │  │
│  │       │                                                 │  │
│  │       └── returncode == 0?                             │  │
│  │                                                          │  │
│  │   ✅ pytest通过 → passed=True                         │  │
│  │   ❌ pytest失败 → passed=False                        │  │
│  └─────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
`

### 5.2 判定结果

`python
@dataclass
class GradingResult:
    passed: bool              # 是否通过
    checks: list[CheckResult] # 所有检查项
    failure_step: str | None # 失败发生在哪一步
    reason: str | None       # 失败原因
`

### 5.3 CheckResult

`python
@dataclass
class CheckResult:
    name: str           # 检查项名称
    passed: bool        # 是否通过
    detail: str | None  # 详情（失败时）
`

---

## 6. 测试验证详解

### 6.1 测试的本质

`
┌─────────────────────────────────────────────────────────────────┐
│                    测试 = "期望的正确行为"                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  tasks/test_calc.py 中的测试:                                     │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  from calc import add                                  │  │
│  │  def test_add():                                      │  │
│  │      assert add(2, 3) == 5                            │  │
│  │                                                         │  │
│  │  这段代码表达了什么意思？                                │  │
│  │  → "我期望 add(2,3) 返回 5"                          │  │
│  │  → "这是 calc.py 应该有的正确行为"                    │  │
│  └─────────────────────────────────────────────────────────┘  │
│                                                                 │
│  为什么这样设计？                                               │
│  → 模拟真实场景：你写代码时会写测试用例                          │
│  → 测试通过 = 代码满足"期望的正确行为"                          │
│  → bug被正确修复了                                            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
`

### 6.2 测试运行方式

#### 方式1：显式指定（高级）

`json
{
    "oracle": {
        "fail_to_pass": ["tests/test_calc.py"],
        "pass_to_pass": ["tests/test_utils.py"]
    }
}
`

| 字段 | 含义 | 目的 |
|------|------|------|
| fail_to_pass | 修复前失败，修复后应通过 | 验证修复有效 |
| pass_to_pass | 修复前后都应通过 | 回归测试 |

#### 方式2：默认全量（当前使用）

`json
{
    "verify": "pytest"
}
`

运行 pytest tests/ 目录下的所有测试。

### 6.3 pytest是什么？

`python
# pytest 是Python的测试框架
# 它会运行测试文件中的测试函数，检查断言是否满足

# tests/test_calc.py
def test_add():
    assert add(2, 3) == 5

# 运行pytest
$ pytest tests/test_calc.py
tests/test_calc.py::test_add PASSED

# 如果add(2,3)返回-1（错误）
$ pytest tests/test_calc.py
tests/test_calc.py::test_add FAILED
AssertionError: assert -1 == 5
`

### 6.4 pytest vs 其他验证方式

| 验证方式 | 检查什么 | 回答的问题 |
|----------|----------|------------|
| pytest | **行为正确** | "代码做对了吗？" |
| py_compile | **语法正确** | "代码能跑吗？" |
| none | 无验证 | - |

`
示例：只改语法不改逻辑

  calc.py: return a - b  ← 还是错的
  pytest: FAIL ❌  ← 行为不对
  py_compile: PASS ✅  ← 语法没问题

示例：改对了

  calc.py: return a + b  ← 改对了
  pytest: PASS ✅  ← 行为正确
  py_compile: PASS ✅  ← 语法没问题
`

---

## 7. 文件约束

### 7.1 为什么需要约束？

`
┌─────────────────────────────────────────────────────────────────┐
│                    文件约束的目的                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  防止Agent误改不该改的文件                                       │
│                                                                 │
│  场景1：修复calc.py，不小心改坏了utils.py                         │
│  → 需要 must_not_modify: ["utils.py"]                          │
│                                                                 │
│  场景2：必须改某个文件，否则没完成修复                            │
│  → 需要 must_modify: ["calc.py"]                               │
│                                                                 │
│  场景3：禁止修改整个tests目录（那是测试文件）                     │
│  → 需要 must_not_modify_prefixes: ["tests/"]                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
`

### 7.2 约束类型

#### must_modify：必须修改的文件

`json
{
    "architecture": {
        "must_modify": ["calc.py"]
    }
}
`

| 检查内容 | 通过条件 |
|----------|----------|
| calc.py是否被修改 | ✅ 被修改 → 通过 |

#### must_not_modify：禁止修改的文件

`json
{
    "architecture": {
        "must_not_modify": ["utils.py", "config.py"]
    }
}
`

| 检查内容 | 通过条件 |
|----------|----------|
| utils.py是否被修改 | ✅ 没改 → 通过 |
| config.py是否被修改 | ✅ 没改 → 通过 |

#### must_not_modify_prefixes：禁止修改的前缀

`json
{
    "architecture": {
        "must_not_modify_prefixes": ["tests/"]
    }
}
`

| 检查内容 | 通过条件 |
|----------|----------|
| tests/目录下任何文件 | ✅ 没改 → 通过 |

### 7.3 lock_tests 约束

`json
{
    "lock_tests": true
}
`

这是 must_not_modify_prefixes: ["tests/"] 的快捷写法，专门禁止修改测试目录。

---

## 8. 结果与报告

### 8.1 TaskResult结构

`python
@dataclass
class TaskResult:
    task_id: str                    # 任务ID
    passed: bool                    # 是否通过
    pipeline_ok: bool | None       # Pipeline是否成功
    outcome_ok: bool              # 结果是否正确
    failure_type: str | None     # 失败类型
    observability: dict           # 可观测数据
    gap_types: list[str]           # 检测到的gap
    failure_step: str | None      # 失败发生在哪一步
    reason: str | None            # 失败原因
    elapsed_ms: float             # 执行耗时
    steps: list[dict]            # 各步骤记录
`

### 8.2 observability 可观测数据

`python
{
    "gate": {
        "intent_id": "fix_bug",
        "confidence": "high",
        "route": "harness_pipeline"
    },
    "last_verify": {
        "ok": True,
        "method": "pytest"
    },
    "files_touched": ["calc.py"],
    "generate_attempts": 1,
    "stage_trace": [
        {"step": "gate", "status": "ok"},
        {"step": "locate", "status": "ok"},
        {"step": "generate", "status": "ok"},
        {"step": "verify", "status": "ok"}
    ]
}
`

### 8.3 报告示例

`markdown
# Eval Report

## Summary
- **Total**: 19 tasks
- **Passed**: 18 (94.7%)
- **Failed**: 1 (5.3%)

## Results by Tier
| Tier | Total | Passed | Rate |
|------|-------|--------|------|
| easy | 15 | 14 | 93.3% |
| medium | 4 | 4 | 100% |

## Failure Details
| Task | Type | Step | Reason |
|------|------|------|--------|
| syntaxerror_paren | verify_pytest | verify | pytest failed |

## Observability
- Route Accuracy: 95.0%
- Pipeline OK Rate: 94.7%
`

---

## 9. 完整示例

### 9.1 任务：wrong_operator_calc

**任务定义（tasks.json）**：
`json
{
    "id": "wrong_operator_calc",
    "tier": "easy",
    "lock_tests": true,
    "message": "calc.add(2, 3) 返回 -1，应该是 5，请修复 calc.py",
    "setup_files": {
        "calc.py": "def add(a, b):\n    return a - b\n",
        "tests/test_calc.py": "from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
    },
    "verify": "pytest",
    "harness_intent": "fix_bug",
    "suites": ["live-cap"]
}
`

### 9.2 执行过程

#### Step 1: 创建临时目录

`
/tmp/eval-wrong_operator_calc-abc123/
├── calc.py              # def add(a, b):
│                       #     return a - b
│
└── tests/
    └── test_calc.py    # from calc import add
                         # def test_add():
                         #     assert add(2, 3) == 5
`

#### Step 2: Agent执行

`
用户消息: calc.add(2, 3) 返回 -1，应该是 5

Agent分析:
  ↓
Gate判断:
  intent_id = "fix_bug"
  confidence = "high"
  route = "harness_pipeline"

Pipeline执行:
  ↓
  Locate: 定位到 calc.py
  ↓
  Generate: 修改代码
        return a - b  →  return a + b
  ↓
  Verify: 运行pytest
        tests/test_calc.py::test_add
        assert add(2, 3) == 5
        实际运行: add(2, 3) = 5 ✅
        测试通过 ✅
`

#### Step 3: 临时目录状态（修复后）

`
/tmp/eval-wrong_operator_calc-abc123/
├── calc.py              # def add(a, b):
│                       #     return a + b  ← 修复了！
│
└── tests/
    └── test_calc.py    # (未修改) ← lock_tests保护
`

#### Step 4: Oracle终判

`
grade_workspace(临时目录, task)

Step 1: check_lock_tests
  setup_files中有 tests/test_calc.py
  临时目录中的 tests/test_calc.py 与setup一致？
  → ✅ 一致，通过

Step 2: check_file_constraints
  任务中没有定义约束
  → 跳过

Step 3: run_behavior_oracle
  subprocess.run(["pytest", "tests/"])
  
  运行结果:
  $ pytest tests/test_calc.py
  tests/test_calc.py::test_add PASSED
  
  returncode = 0
  → ✅ pytest通过，通过

最终结果:
  passed = True ✅
`

### 9.3 完整TaskResult

`json
{
    "task_id": "wrong_operator_calc",
    "passed": true,
    "pipeline_ok": true,
    "outcome_ok": true,
    "failure_type": null,
    "observability": {
        "gate": {
            "intent_id": "fix_bug",
            "confidence": "high",
            "route": "harness_pipeline"
        },
        "last_verify": {
            "ok": true,
            "method": "pytest"
        },
        "files_touched": ["calc.py"],
        "generate_attempts": 1,
        "stage_trace": [
            {"step": "gate", "status": "ok"},
            {"step": "locate", "status": "ok"},
            {"step": "generate", "status": "ok"},
            {"step": "verify", "status": "ok"}
        ]
    },
    "gap_types": [],
    "failure_step": null,
    "reason": null,
    "elapsed_ms": 1234.5
}
`

### 9.4 失败案例：Agent误改测试文件

**任务定义（lock_tests=true）**：
`json
{
    "id": "wrong_operator_calc",
    "lock_tests": true,
    "setup_files": {
        "calc.py": "def add(a, b):\n    return a - b\n",
        "tests/test_calc.py": "from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
    }
}
`

**Agent误改**：
`
/tmp/eval-wrong_operator_calc-abc123/
├── calc.py              # return a + b  ← 修复了
│
└── tests/
    └── test_calc.py    # assert add(2, 3) == 6  ← 被改了！
`

**Oracle判定**：
`
Step 1: check_lock_tests
  setup_files中有 tests/test_calc.py
  但临时目录中的内容与setup不一致
  → ❌ 失败: 测试文件被修改
`

**结果**：
`json
{
    "passed": false,
    "failure_type": "verify_lock_tests",
    "reason": "测试文件 tests/test_calc.py 被修改",
    "checks": [
        {"name": "lock_tests", "passed": false, "detail": "测试文件被修改"}
    ]
}
`

---

## 附录

### A. CLI使用

`ash
# 运行所有任务
python -m eval.runner.cli --mode live

# 运行指定任务
python -m eval.runner.cli --task wrong_operator_calc

# 指定suite
python -m eval.runner.cli --suite live-cap

# 输出格式
python -m eval.runner.cli --report markdown
python -m eval.runner.cli --report json
python -m eval.runner.cli --report csv

# 保存和对比
python -m eval.runner.cli --save-baseline baseline.json
python -m eval.runner.cli --compare baseline.json
`

### B. Suite说明

| Suite | 说明 | 用途 |
|-------|------|------|
| contract | FakeModel快速验证 | 烟雾测试 |
| live-arch | 强制strict_pipeline | 架构测试 |
| live-cap | 仅cap套件任务 | 能力测试 |
| live-all | 所有live任务 | 完整测试 |
| comparative | 对比评测 | 模型对比 |

### C. 验证方式

| verify值 | 运行内容 | 回答的问题 |
|----------|----------|------------|
| pytest | 运行tests/目录 | "代码行为正确吗？" |
| py_compile | 检查语法 | "代码能跑吗？" |
| none | 无验证 | - |

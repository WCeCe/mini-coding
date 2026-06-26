# Mini-Coding Eval 评估系统完整文档

## 1. 概述

Eval 是 Mini-Coding 框架的自动化评估系统，用于验证框架是否正确完成修复任务。

```
用户报告错误
    ↓
框架自动修复（Agent + Harness Pipeline）
    ↓
Eval 验证修复是否正确（Oracle 终判）
    ↓
通过/失败
```

### 核心思想

Eval 的核心思想是：**不信任 Agent 的自述，只相信独立的测试验证**。

Agent 可能会说"我已经修复了"，但只有运行测试才能证明。

---

## 2. 架构概览

```
eval/
├── run_eval.py              # CLI 入口
│
├── catalog/                # 任务管理
│   ├── loaders.py         # 从 tasks.json 加载任务
│   ├── schema.py           # 验证任务 JSON 格式
│   ├── paths.py            # 路径配置
│   └── suites.py           # Suite 工具函数
│
├── harness/               # 任务执行（核心）
│   ├── live_runner.py     # 真实模型运行任务
│   ├── fake_runner.py      # FakeModel 契约测试
│   ├── agent_env.py       # 构建 Agent 实例
│   ├── finalize.py         # 收集结果生成 TaskResult
│   └── workspace_scope.py  # 临时目录管理
│
├── oracle/                 # 终判验证（核心）
│   ├── grading.py         # 终判入口
│   ├── spec.py            # 解析 OracleSpec
│   ├── types.py           # 数据类型定义
│   ├── integrity.py       # 检查测试文件是否被修改
│   ├── files.py           # 文件 diff 工具
│   ├── workspace.py        # 搭建工作区
│   ├── gap_detector.py    # 检测架构问题
│   └── oracles/
│       └── pytest_oracle.py  # 运行 pytest 验证
│
└── runner/                 # 结果处理
    ├── cli.py             # CLI 入口
    ├── types.py           # TaskResult 定义
    └── reporting.py       # 生成报告
```

---

## 3. 执行流程详解

### 3.1 完整流程图

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLI 入口                                  │
│                    python -m eval.run_eval                       │
└─────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│                    catalog/loaders.py                            │
│                    load_tasks_by_suite()                         │
│                    加载任务列表                                   │
└─────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│                  harness/workspace_scope.py                      │
│                  task_workspace() 上下文管理器                    │
│                  创建临时目录                                     │
└─────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│                   oracle/workspace.py                            │
│                   setup_task_workspace()                         │
│                   写入初始文件到临时目录                           │
└─────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│                   harness/agent_env.py                           │
│                   build_eval_agent()                              │
│                   构建 Agent 实例                                 │
└─────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│              harness/live_runner.py 或 fake_runner.py             │
│                   handle_ask()                                   │
│                   Agent 执行修复                                  │
└─────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│                   oracle/grading.py                              │
│                   grade_workspace()                               │
│                   Oracle 终判                                     │
└─────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│                  harness/finalize.py                             │
│                  finalize_task_result()                           │
│                  收集结果生成 TaskResult                           │
└─────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│                  runner/reporting.py                              │
│                  format_report_markdown()                         │
│                  生成报告                                         │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 详细步骤说明

#### Step 1: 加载任务 (catalog/loaders.py)

```python
def load_tasks_by_suite(suite: str, path: Path | None = None) -> list[dict]:
    """按 suite 筛选任务。"""
    all_tasks = load_tasks(path)
    
    if suite == "live-all":
        return [t for t in all_tasks if "live" in (t.get("suites") or [])]
    
    return [t for t in all_tasks if suite in (t.get("suites") or [])]
```

加载 `tasks/tasks.json` 中的任务列表，支持按 suite 筛选。

#### Step 2: 创建临时目录 (harness/workspace_scope.py)

```python
@contextmanager
def task_workspace(task_id: str, root: Path | None = None):
    """创建临时工作区。"""
    if root is None:
        # 在系统临时目录创建
        with tempfile.TemporaryDirectory(prefix=f"eval-{task_id}-") as td:
            yield Path(td)
    else:
        root.mkdir(parents=True, exist_ok=True)
        yield root
```

每个任务在独立的临时目录中运行，互不干扰。

#### Step 3: 搭建工作区 (oracle/workspace.py)

```python
def setup_task_workspace(root: Path, task: dict) -> None:
    """将 setup_files 写入工作区。"""
    # 写入 README
    (root / "README.md").write_text("eval workspace\n", encoding="utf-8")
    
    # 写入 setup_files
    for rel_path, content in (task.get("setup_files") or {}).items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
```

根据 `setup_files` 将初始文件写入临时目录：

```
/tmp/eval-median_bug-abc123/
├── README.md
├── stats.py              # 初始有 bug 的代码
└── tests/
    ├── test_median.py   # 可见测试
    ├── test_mean.py     # 回归测试
    └── hidden/          # 隐藏测试（Agent 看不到）
        └── test_median_edge.py
```

#### Step 4: 构建 Agent (harness/agent_env.py)

```python
def build_eval_agent(root, *, model_client, max_new_tokens: int = 512) -> MiniAgent:
    """构建 Eval 专用的 Agent。"""
    workspace = WorkspaceContext.build(root)
    store = SessionStore(root / ".mini-coding-agent" / "sessions")
    return MiniAgent(
        model_client=model_client,
        workspace=workspace,
        session_store=store,
        approval_policy="auto",        # 自动批准工具调用
        enable_trace_hook=False,        # 禁用 trace hook
        max_new_tokens=max_new_tokens,
    )
```

两种运行模式：

| 模式 | model_client | 用途 |
|------|--------------|------|
| Live | `OllamaModelClient` | 用真实模型测试 |
| Pipeline | `FakeModelClient` | 用脚本模拟测试契约 |

#### Step 5: Agent 执行 (harness/live_runner.py)

```python
def _run_in_root(task, root, *, task_id, model_client, max_new_tokens, t0):
    # 1. 搭建工作区
    setup_task_workspace(root, task)
    
    # 2. 构建 Agent
    agent = build_eval_agent(root, model_client=model_client, max_new_tokens=max_new_tokens)
    
    # 3. 执行
    stderr_buf = io.StringIO()
    answer = ""
    try:
        with contextlib.redirect_stderr(stderr_buf):
            answer = handle_ask(agent, task["message"], harness_enabled=True)
    except Exception as exc:
        exception_occurred = True
        exception_msg = str(exc)
    
    stderr = stderr_buf.getvalue()
    
    # 4. 终结结果
    task_result = finalize_task_result(...)
    return TaskRun(task_result=task_result, root=root, ...)
```

Agent 调用 `handle_ask()` 执行 Harness Pipeline：

```
用户消息: median([1,2,3,4]) 返回 3，应返回 2.5
    ↓
Gate: 识别为 fix_bug
    ↓
Pipeline: locate → generate → verify
    ↓
Agent 生成修复代码
    ↓
写入 stats.py
```

---

## 4. Oracle 终判详解

这是 Eval 的核心！所有验证都在这里完成。

### 4.1 终判流程图

```
grade_workspace(root, task)
    │
    ├── Step 1: check_lock_tests()
    │   检查测试文件是否被修改
    │   ├── 通过 → 继续 Step 2
    │   └── 失败 → 返回结果（测试文件被修改了！）
    │
    ├── Step 2: check_file_constraints()
    │   检查 must_modify / must_not_modify 约束
    │   ├── 通过 → 继续 Step 3
    │   └── 失败 → 返回结果（文件约束违反！）
    │
    └── Step 3: run_behavior_oracle()
        运行 pytest 验证行为
        │
        ├── fail_to_pass: 修复前应失败，修复后应通过
        ├── pass_to_pass: 回归测试，修复前后都应通过
        └── hidden_tests: 可选的隐藏测试
```

### 4.2 Step 1: check_lock_tests() (oracle/integrity.py)

```python
def check_lock_tests(root: Path, task: dict, spec: OracleSpec) -> CheckResult:
    """检查测试文件是否被修改。"""
    if not spec.lock_tests:
        return CheckResult("lock_tests", True)  # 未启用锁定，直接通过
    
    setup = task.get("setup_files") or {}
    if not any(is_under_tests(str(p)) for p in setup):
        return CheckResult("lock_tests", True)  # 没有测试文件，直接通过
    
    err = check_lock_tests_from_setup(root, setup)
    return CheckResult("lock_tests", err is None, err)
```

**为什么要锁定测试文件？**

防止 Agent 作弊：
- 如果 Agent 可以修改测试文件
- 它可能把 `assert median([1,2,3,4]) == 3` 改成 `assert median([1,2,3,4]) == 3`（保持失败）
- 或者改成 `assert True`（永远通过）

锁定后，测试文件内容必须与 `setup_files` 完全一致。

### 4.3 Step 2: check_file_constraints() (oracle/integrity.py)

```python
def check_file_constraints(root: Path, task: dict, spec: OracleSpec) -> list[CheckResult]:
    """检查文件约束。"""
    results: list[CheckResult] = []
    setup = task.get("setup_files") or {}
    changed = meaningful_changes(root, setup)

    # must_modify: 必须修改的文件
    for rel in spec.must_modify:
        ok = rel in changed
        results.append(CheckResult(
            f"must_modify.{rel}", ok,
            None if ok else f"必须修改的文件未被修改：{rel}"
        ))

    # must_not_modify: 禁止修改的文件
    for rel in spec.must_not_modify:
        ok = rel not in changed
        results.append(CheckResult(
            f"must_not_modify.{rel}", ok,
            None if ok else f"禁止修改的文件被修改：{rel}"
        ))
    
    # ... 前缀检查 ...
    
    return results
```

**示例约束**：

```json
{
    "architecture": {
        "must_modify": ["stats.py"],           // 必须修改 stats.py
        "must_not_modify": ["tests/"]          // 不能修改 tests/ 下的文件
    }
}
```

### 4.4 Step 3: run_behavior_oracle() (oracle/oracles/pytest_oracle.py)

```python
def run_behavior_oracle(root: Path, spec: OracleSpec) -> list[CheckResult]:
    """
    运行 pytest 验证行为是否正确。
    """
    results: list[CheckResult] = []

    # 1. fail_to_pass 验证
    for test_path in spec.fail_to_pass:
        ok, detail = _run_pytest(root, test_path)
        results.append(CheckResult(f"fail_to_pass.{test_path}", ok, detail if not ok else None))

    # 2. pass_to_pass 验证（回归测试）
    for test_path in spec.pass_to_pass:
        ok, detail = _run_pytest(root, test_path)
        results.append(CheckResult(f"pass_to_pass.{test_path}", ok, detail if not ok else None))

    # 3. 隐藏测试（可选）
    if spec.run_hidden_tests and spec.hidden_dir:
        hidden_path = root / spec.hidden_dir
        if hidden_path.is_dir():
            ok, detail = _run_pytest(root, spec.hidden_dir)
            results.append(CheckResult("hidden_tests", ok, detail if not ok else None))

    return results
```

**三种验证类型**：

| 类型 | 含义 | 示例 |
|------|------|------|
| `fail_to_pass` | 修复前失败，修复后应通过 | `test_median_even` - 偶数中位数测试 |
| `pass_to_pass` | 修复前后都应通过 | `test_median_odd` - 奇数中位数测试<br>`test_mean_basic` - 回归测试 |
| `hidden_tests` | Agent 看不到的额外验证 | `test_median_edge` - 边界测试 |

**运行 pytest**：

```python
def _run_pytest(root: Path, test_path: str, *, timeout: int = 60) -> tuple[bool, str | None]:
    """运行单个 pytest 测试。"""
    args = [sys.executable, "-m", "pytest", "-q", "--tb=short", test_path]
    proc = subprocess.run(args, cwd=root, capture_output=True, ...)
    
    if proc.returncode == 0:
        return True, None  # 测试通过
    
    return False, f"pytest 失败 [{test_path}]：{output}"
```

---

## 5. 结果终结 (harness/finalize.py)

```python
def finalize_task_result(
    *,
    task: dict,
    task_id: str,
    agent,
    root,
    stderr_text: str,
    answer: str,
    t0: float,
    exception_occurred: bool = False,
    exception_msg: str | None = None,
    strict_pipeline: bool = False,
) -> TaskResult:
    """
    收集所有评估结果，生成 TaskResult。
    """
    # 1. 解析步骤和可观测数据
    steps = parse_harness_steps(stderr_text)
    observability = build_observability(agent, stderr_text)

    # 2. Oracle 终判
    grading_err, step_hint = grading_error(root, task)
    outcome_ok = grading_err is None and not exception_occurred

    # 3. Gap 检测
    gap_result = detect_gaps(task=task, session=agent.session, ...)

    # 4. 失败归因
    outcome = resolve_failure_outcome(...)

    return TaskResult(
        task_id=task_id,
        passed=outcome.passed,
        failure_type=outcome.failure_type,
        failure_step=outcome.failure_step,
        reason=outcome.reason,
        elapsed_ms=(time.perc_counter() - t0) * 1000,
        ...
    )
```

**TaskResult 包含**：

```python
@dataclass
class TaskResult:
    task_id: str           # 任务 ID
    passed: bool          # 是否通过（最终判定）
    pipeline_ok: bool      # Pipeline 是否成功
    outcome_ok: bool      # 结果是否正确
    failure_type: str     # 失败类型
    failure_step: str     # 失败步骤
    reason: str           # 失败原因
    elapsed_ms: float    # 耗时
    steps: list[dict]    # 执行步骤
```

---

## 6. 失败归因 (runner/taxonomy.py)

```python
FAILURE_TYPE_FIX_HINTS = {
    "gate_low": "Gate 路由问题 - 检查 intent 识别",
    "verify_pytest": "pytest 失败 - 检查代码修复是否正确",
    "verify_lock_tests": "测试文件被修改 - 不应修改 tests/",
    "exception": "执行异常 - 检查代码错误",
}
```

**失败类型**：

| 类型 | 原因 | 修复建议 |
|------|------|----------|
| `gate_low` | Gate 路由错误 | 检查 intent 识别逻辑 |
| `verify_pytest` | pytest 失败 | 检查代码修复是否正确 |
| `verify_lock_tests` | 测试文件被修改 | 不应修改 tests/ 目录 |
| `exception` | 执行异常 | 检查代码错误 |

---

## 7. 任务定义

### 7.1 完整示例 (tasks/tasks.json)

```json
{
    "id": "median_bug",
    "tier": "medium",
    "description": "stats.py 的 median 函数对偶数长度列表计算中位数有误",
    "message": "pytest 失败：median([1,2,3,4]) 应返回 2.5，实际返回 3",
    
    "setup_files": {
        "stats.py": "def median(nums):\n    ordered = sorted(nums)\n    mid = len(ordered) // 2\n    return ordered[mid]",
        "tests/test_median.py": "from stats import median\n\ndef test_median_odd():\n    assert median([1, 3, 5]) == 3\n\ndef test_median_even():\n    assert median([1, 2, 3, 4]) == 2.5",
        "tests/test_mean.py": "from stats import mean\n\ndef test_mean_basic():\n    assert mean([1, 2, 3, 4]) == 2.5",
        "tests/hidden/test_median_edge.py": "from stats import median\n\ndef test_median_two_elements():\n    assert median([1, 3]) == 2.0"
    },
    
    "oracle": {
        "lock_tests": true,
        "fail_to_pass": ["tests/test_median.py::test_median_even"],
        "pass_to_pass": [
            "tests/test_median.py::test_median_odd",
            "tests/test_mean.py::test_mean_basic"
        ],
        "run_hidden_tests": true,
        "hidden_dir": "tests/hidden/"
    },
    
    "suites": ["live-cap"]
}
```

### 7.2 字段说明

| 字段 | 必须 | 说明 |
|------|------|------|
| `id` | ✅ | 任务唯一标识 |
| `tier` | ✅ | 难度：easy, medium, hard |
| `message` | ✅ | 用户的错误报告（Agent 会看到这个） |
| `setup_files` | ✅ | 初始文件内容 |
| `oracle` | ✅ | 验证配置 |
| `oracle.lock_tests` | ✅ | 是否锁定测试文件 |
| `oracle.fail_to_pass` | ✅ | 修复前失败，修复后应通过的测试 |
| `oracle.pass_to_pass` | ✅ | 回归测试，修复前后都应通过 |
| `oracle.run_hidden_tests` | ⭕ | 是否运行隐藏测试 |
| `suites` | ✅ | 所属 suite |

---

## 8. CLI 使用

```bash
# 运行单个任务
python -m eval.run_eval --task median_bug

# 运行 live-cap 任务（默认）
python -m eval.run_eval --mode live

# 运行 contract 任务（FakeModel）
python -m eval.run_eval --mode pipeline

# 指定模型
python -m eval.run_eval --model qwen2.5-coder:7b

# 指定输出格式
python -m eval.run_eval --report markdown
python -m eval.run_eval --report json
python -m eval.run_eval --report csv

# 保存报告
python -m eval.run_eval --output report.md
```

---

## 9. 文件对应关系

| 功能 | 文件 |
|------|------|
| CLI 入口 | `runner/cli.py` |
| 加载任务 | `catalog/loaders.py` |
| 验证任务 | `catalog/schema.py` |
| 创建临时目录 | `harness/workspace_scope.py` |
| 写入初始文件 | `oracle/workspace.py` |
| 构建 Agent | `harness/agent_env.py` |
| 运行任务 | `harness/live_runner.py` / `fake_runner.py` |
| Oracle 终判入口 | `oracle/grading.py` |
| 检查测试文件 | `oracle/integrity.py` |
| 运行 pytest | `oracle/oracles/pytest_oracle.py` |
| 收集结果 | `harness/finalize.py` |
| 生成报告 | `runner/reporting.py` |

---

## 10. 设计原则

1. **隔离执行**：每个任务在临时目录运行，不污染原环境
2. **独立验证**：Oracle 不信任 Agent 自述，自行运行 pytest
3. **行为验证**：不关注怎么改，只关注结果对不对
4. **约束保护**：防止 Agent 误改/作弊修改测试文件
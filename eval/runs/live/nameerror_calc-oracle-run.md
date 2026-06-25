# Eval 报告

| 任务 | 结果 | failure_type | 失败环节 | 原因 | 耗时(ms) |
|------|------|--------------|----------|------|----------|
| nameerror_calc | pass | pipeline_ok | — | — | 136804 |

## Summary

| 指标 | 值 |
|------|-----|
| passed | 1/1 |
| outcome_ok | 1/1 |
| pipeline_ok（有契约任务） | 1/1 |

---

## 任务 `nameerror_calc` 阶段追踪
### gate

**input**
```
{
  "user_message": "pytest 挂了，昨天合并 constants 重构后就不对了。\n\nFAILED tests/test_cart.py::test_order_total_basic - NameError: name 'TAX_PCT' is not defined\n\nTraceback (most recent call last):\n  File \"src/cart.py\", line 9, in order_total\n    return sub + sub * TAX_PCT\nNameError: name 'TAX_PCT' is not defined\n\ntest_item_subtotal 还能过，带税总价算不了。帮我看下 cart 是不是常量名引用写错了？",
  "prompt": "你是 Mini-Coding-Agent 的意图分类器（Gate）。\n\n根据用户消息，将其归入下列五类意图之一；仅回复一个 JSON 对象（不要用 markdown 围栏，不要附加说明）。\n\nJSON 字段名必须为英文，说明性文字可用中文。\n\n{\n  \"intent_id\": \"generate_code | fix_bug | refactor | explain | project_ops\",\n  \"confidence\": \"high | low\",\n  \"skill\": \"null 或 skill 名字符串（可选）\"\n}\n\n五类意图（intent_id 必须精确使用下列英文 id）：\n\n| intent_id | 含义 | 典型用户话 |\n|-----------|------|------------|\n| generate_code | 新增/实现代码：新文件、新函数、加测试、按需求写功能 | 「实现一个…」「加个模块」「写单元测试」 |\n| fix_bug | 修复错误：traceback、测试挂、行为不对 | 「报错」「修 bug」「测试失败」 |\n| refactor | 不改语义前提下改结构：重命名、抽函数、整理目录 | 「重构」「提取公共逻辑」 |\n| explain | 只理解不改码：解释、阅读、梳理调用 | 「什么意思」「怎么工作的」「解释一下」 |\n| project_ops | 项目操作：装依赖、跑测试/脚本、git 状态（非改源码） | 「跑 pytest」「pip install」「git status」 |\n\n边界示例（减少混类）：\n\n1. 中英混杂 · 又要改又要解释：「explain how login works and fix the bug in auth.py」\n   → 要改文件 → fix_bug（不是 explain）\n\n2. 中英混杂 · 只跑不改：「please run pytest for me, 不用改代码」\n   → project_ops（不是 fix_bug）\n\n3. 「写测试」：新测试文件/大量新增 → generate_code；测试挂了要修 → fix_bug\n\n4. 「跑一下测试」不改码 → project_ops\n\n5. 意图跨多类且无法确定主目标 → confidence=low\n\n规则：\n\n- confidence=high：意图明确、可归入上述五类之一。\n\n- confidence=low：意图含糊、跨多类、或无法判断是否要改代码。\n\n- skill：若用户明确点名某 Skill 名可填字符串，否则 null。\n\n用户消息：\npytest 挂了，昨天合并 constants 重构后就不对了。\n\nFAILED tests/test_cart.py::test_order_total_basic - NameError: name 'TAX_PCT' is not defined\n\nTraceback (most recent call last):\n  File \"src/cart.py\", line 9, in order_total\n    return sub + sub * TAX_PCT\nNameError: name 'TAX_PCT' is not defined\n\ntest_item_subtotal 还能过，带税总价算不了。帮我看下 cart 是不是常量名引用写错了？"
}
```

**output**
```
{
  "intent_id": "fix_bug",
  "confidence": "high",
  "route": "harness_pipeline",
  "raw": "```json\n{\n  \"intent_id\": \"fix_bug\",\n  \"confidence\": \"high\",\n  \"skill\": null\n}\n```"
}
```

### rig

**output**
```
{
  "db_path": "C:\\Users\\hspcadmin\\AppData\\Local\\Temp\\eval-nameerror_calc-lgmmw60t\\.mini-coding-agent\\rig.db",
  "files": 8,
  "symbols": 9,
  "imports": 10,
  "built": true
}
```

### slots

**input**
```
{
  "user_message": "pytest 挂了，昨天合并 constants 重构后就不对了。\n\nFAILED tests/test_cart.py::test_order_total_basic - NameError: name 'TAX_PCT' is not defined\n\nTraceback (most recent call last):\n  File \"src/cart.py\", line 9, in order_total\n    return sub + sub * TAX_PCT\nNameError: name 'TAX_PCT' is not defined\n\ntest_item_subtotal 还能过，带税总价算不了。帮我看下 cart 是不是常量名引用写错了？",
  "intent_id": "fix_bug"
}
```

**output**
```
{
  "goal": "pytest 挂了，昨天合并 constants 重构后就不对了。\n\nFAILED tests/test_cart.py::test_order_total_basic - NameError: name 'TAX_PCT' is not defined\n\nTraceback (most recent call last):\n  File \"src/cart.py\", line 9, in order_total\n    return sub + sub * TAX_PCT\nNameError: name 'TAX_PCT' is not defined\n\ntest_item_subtotal\n...[已截断 35 字符]",
  "files_hint": [
    "src/cart.py",
    "tests/test_cart.py"
  ],
  "symbols_hint": [
    "TAX_PCT",
    "order_total"
  ],
  "test_command": "python -m pytest -q"
}
```

### locate

**input**
```
{
  "slots": {
    "goal": "pytest 挂了，昨天合并 constants 重构后就不对了。\n\nFAILED tests/test_cart.py::test_order_total_basic - NameError: name 'TAX_PCT' is not defined\n\nTraceback (most recent call last):\n  File \"src/cart.py\", line 9, in order_total\n    return sub + sub * TAX_PCT\nNameError: name 'TAX_PCT' is not defined\n\ntest_item_subtotal\n...[已截断 35 字符]",
    "files_hint": [
      "src/cart.py",
      "tests/test_cart.py"
    ],
    "symbols_hint": [
      "TAX_PCT",
      "order_total"
    ],
    "test_command": "python -m pytest -q"
  }
}
```

**output**
```
{
  "ok": true,
  "message": "定位完成（rig+回退）：4 个文件",
  "files": [
    "src/cart.py",
    "src/constants.py",
    "tests/hidden/test_cart_edge.py",
    "tests/test_cart.py"
  ],
  "snippets": [
    "# search: TAX_PCT\n# file: src/cart.py L1-L20\n   1: from src.constants import TAX_RATE\n   2: \n   3: \n   4: def item_subtotal(quantity, unit_price):\n   5:     return quantity * unit_price\n   6: \n   7: \n   8: def order_total(quantity, unit_price):\n   9:     sub = item_subtotal(quantity, unit_price)\n  10:     return sub + sub * TAX_PCT",
    "# rig: item_subtotal @ src/cart.py:4\n# file: src/cart.py L1-L15\n   1: from src.constants import TAX_RATE\n   2: \n   3: \n   4: def item_subtotal(quantity, unit_price):\n   5:     return quantity * unit_price\n   6: \n   7: \n   8: def order_total(quantity, unit_price):\n   9:     sub = item_subtotal(quantity, unit_price)\n  10:     return sub + sub * TAX_PCT",
    "# rig: neighbor src/constants.py\n# file: src/constants.py L1-L120\n   1: TAX_RATE = 0.08\n   2: FREE_SHIPPING_THRESHOLD = 50.0",
    "# rig: neighbor tests/hidden/test_cart_edge.py\n# file: tests/hidden/test_cart_edge.py L1-L120\n   1: import pytest\n   2: \n   3: from src.cart import order_total\n   4: \n   5: \n   6: def test_order_total_large_qty():\n   7:     assert order_total(5, 12.0) == pytest.approx(64.8)",
    "# rig: neighbor tests/test_cart.py\n# file: tests/test_cart.py L1-L120\n   1: import pytest\n   2: \n   3: from src.cart import item_subtotal, order_total\n   4: \n   5: \n   6: def test_item_subtotal():\n   7:     assert item_subtotal(2, 10.0) == 20.0\n   8: \n   9: \n  10: def test_order_total_basic():\n  11:     assert order_total(2, 10.0) == pytest.approx(21.6)\n  12: \n  13: \n  14: def test_order_total_single():\n  15:     assert order_total(1, 25.0) == pytest.approx(27.0)",
    "# rig: test_item_subtotal @ tests/test_cart.py:6\n# file: tests/test_cart.py L1-L17\n   1: import pytest\n   2: \n   3: from src.cart import item_subtotal, order_total\n   4: \n   5: \n   6: def test_item_subtotal():\n   7:     assert item_subtotal(2, 10.0) == 20.0\n   8: \n   9: \n  10: def test_order_total_basic():\n  11:     assert order_total(2, 10.0) == pytest.approx(21.6)\n  12: \n  13: \n  14: def test_order_total_single():\n  15:     assert order_total(1, 25.0) == pytest.approx(27.0)",
    "# rig: test_order_total_basic @ tests/test_cart.py:10\n# file: tests/test_cart.py L1-L21\n   1: import pytest\n   2: \n   3: from src.cart import item_subtotal, order_total\n   4: \n   5: \n   6: def test_item_subtotal():\n   7:     assert item_subtotal(2, 10.0) == 20.0\n   8: \n   9: \n  10: def test_order_total_basic():\n  11:     assert order_total(2, 10.0) == pytest.approx(21.6)\n  12: \n  13: \n  14: def test_order_total_single():\n  15:     assert order_total(1, 25.0) == pytest.approx(27.0)",
    "# rig: test_order_total_single @ tests/test_cart.py:14\n# file: tests/test_cart.py L4-L25\n   4: \n   5: \n   6: def test_item_subtotal():\n   7:     assert item_subtotal(2, 10.0) == 20.0\n   8: \n   9: \n  10: def test_order_total_basic():\n  11:     assert order_total(2, 10.0) == pytest.approx(21.6)\n  12: \n  13: \n  14: def test_order_total_single():\n  15:     assert order_total(1, 25.0) == pytest.approx(27.0)",
    "# rig: neighbor src/cart.py\n# file: src/cart.py L1-L120\n   1: from src.constants import TAX_RATE\n   2: \n   3: \n   4: def item_subtotal(quantity, unit_price):\n   5:     return quantity * unit_price\n   6: \n   7: \n   8: def order_total(quantity, unit_price):\n   9:     sub = item_subtotal(quantity, unit_price)\n  10:     return sub + sub * TAX_PCT"
  ],
  "used_rig": true,
  "symbols_hint": [
    "TAX_PCT",
    "order_total"
  ]
}
```

### generate
- meta: `{"intent_id": "fix_bug"}`

**input**
```
{
  "prompt": "你是 Mini-Coding-Agent 的代码生成节点。\n\n当前意图：fix_bug。偏向修复 traceback/测试失败。禁止 write_file/patch_file 修改 tests/ 下任何文件，只改源码。系统已从磁盘读取 old_text（见下方「待替换原文」），你只需输出 new_text 作为完整替换内容（含缩进）。调用 patch_file 时 args 仅含 path 与 new_text，不要输出 old_text。\n\n根据下方待替换原文，输出唯一一个 <tool> JSON 调用 patch_file，path 固定为 'src/cart.py'，仅含 new_text。\n\n不要输出 <final>；不要调用其他工具。\n\n示例：<tool>{\"name\":\"patch_file\",\"args\":{\"path\":\"src/cart.py\",\"new_text\":\"…完整替换内容…\"}}</tool>\n\n目标：\npytest 挂了，昨天合并 constants 重构后就不对了。\n\nFAILED tests/test_cart.py::test_order_total_basic - NameError: name 'TAX_PCT' is not defined\n\nTraceback (most recent call last):\n  File \"src/cart.py\", line 9, in order_total\n    return sub + sub * TAX_PCT\nNameError: name 'TAX_PCT' is not defined\n\ntest_item_subtotal\n...[已截断 35 字符]\n\n测试规格（必须满足；禁止修改 tests/ 下文件；以 assert 为准，勿擅自改语义）：\n- assert order_total(5, 12.0) == pytest.approx(64.8)\n- assert item_subtotal(2, 10.0) == 20.0\n- assert order_total(2, 10.0) == pytest.approx(21.6)\n- assert order_total(1, 25.0) == pytest.approx(27.0)\n- assert item_subtotal(2, 10.0) == 20.0\n- assert order_total(2, 10.0) == pytest.approx(21.6)\n- assert order_total(1, 25.0) == pytest.approx(27.0)\n- assert item_subtotal(2, 10.0) == 20.0\n- assert order_total(2, 10.0) == pytest.approx(21.6)\n- assert order_total(1, 25.0) == pytest.approx(27.0)\n\n待替换原文（old_text，系统已确定，勿修改）：\n```\nfrom src.constants import TAX_RATE\n\n\ndef item_subtotal(quantity, unit_price):\n    return quantity * unit_price\n\n\ndef order_total(quantity, unit_price):\n    sub = item_subtotal(quantity, unit_price)\n    return sub + sub * TAX_PCT\n\n```\n\n定位上下文：\n\n# search: TAX_PCT\n# file: src/cart.py L1-L20\n   1: from src.constants import TAX_RATE\n   2: \n   3: \n   4: def item_subtotal(quantity, unit_price):\n   5:     return quantity * unit_price\n   6: \n   7: \n   8: def order_total(quantity, unit_price):\n   9:     sub = item_subtotal(quantity, unit_price)\n  10:     return sub + sub * TAX_PCT\n\n# rig: item_subtotal @ src/cart.py:4\n# file: src/cart.py L1-L15\n   1: from src.constants import TAX_RATE\n   2: \n   3: \n   4: def item_subtotal(quantity, unit_price):\n   5:     return quantity * unit_price\n   6: \n   7: \n   8: def order_total(quantity, unit_price):\n   9:     sub = item_subtotal(quantity, unit_price)\n  10:     return sub + sub * TAX_PCT\n\n# rig: neighbor src/constants.py\n# file: src/constants.py L1-L120\n   1: TAX_RATE = 0.08\n   2: FREE_SHIPPING_THRESHOLD = 50.0\n\n# rig: neighbor tests/hidden/test_cart_edge.py\n# file: tests/hidden/test_cart_edge.py L1-L120\n   1: import pytest\n   2: \n   3: from src.cart import order_total\n   4: \n   5: \n   6: def test_order_total_large_qty():\n   7:     assert order_total(5, 12.0) == pytest.approx(64.8)\n\n# rig: neighbor tests/test_cart.py\n# file: tests/test_cart.py L1-L120\n   1: import pytest\n   2: \n   3: from src.cart import item_subtotal, order_total\n   4: \n   5: \n   6: def test_item_subtotal():\n   7:     assert item_subtotal(2, 10.0) == 20.0\n   8: \n   9: \n  10: def test_order_total_basic():\n  11:     assert order_total(2, 10.0) == pytest.approx(21.6)\n  12: \n  13: \n  14: def test_order_total_single():\n  15:     assert order_total(1, 25.0) == pytest.approx(27.0)\n\n# rig: test_item_subtotal @ tests/test_cart.py:6\n# file: tests/test_cart.py L1-L17\n   1: import pytest\n   2: \n   3: from src.cart import item_subtotal, order_total\n   4: \n   5: \n   6: def test_item_subtotal():\n   7:     assert item_subtotal(2, 10.0) == 20.0\n   8: \n   9: \n  10: def test_order_total_basic():\n  11:     assert order_total(2, 10.0) == pytest.approx(21.6)\n  12: \n  13: \n  14: def test_order_total_single():\n  15:     assert order_total(1, 25.0) == pytest.approx(27.0)\n\n# rig: test_order_total_basic @ tests/test_cart.py:10\n# file: tests/test_cart.py L1-L21\n   1: import pytest\n   2: \n   3: from src.cart import item_subtotal, order_total\n   4: \n   5: \n   6: def test_item_subtotal():\n   7:     assert item_subtotal(2, 10.0) == 20.0\n   8: \n   9: \n  10: def test_order_total_basic():\n  11:     assert order_total(2, 10.0) == pytest.approx(21.6)\n  12: \n  13: \n  14: def test_order_total_single():\n  15:     assert order_total(1, 25.0) == pytest.approx(27.0)\n\n# rig: test_order_total_single @ tests/test_cart.py:14\n# file: tests/test_cart.py L4-L25\n   4: \n   5: \n   6: def test_item_subtotal():\n   7:     assert item_subtotal(2, 10.0) == 20.0\n   8: \n   9: \n  10: def test_order_total_basic():\n  11:     assert order_total(2, 10.0) == pytest.approx(21.6)\n  12: \n  13: \n  14: def test_order_total_single():\n  15:     assert order_total(1, 25.0) == pytest.approx(27.0)\n\n# rig: neighbor src/cart.py\n# file: src/cart.py L1-L120\n   1: from src.constants import TAX_RATE\n   2: \n   3: \n   4: def item_subtotal(quantity, unit_price):\n   5:     return quantity * unit_price\n   6: \n   7: \n   8: def order_total(quantity, unit_price):\n   9:     sub = item_subtotal(quantity, unit_price)\n  10:     return sub + sub * TAX_PCT",
  "attempt": 0
}
```

**output**
```
{
  "raw": "```json\n{\"name\":\"patch_file\",\"args\":{\"path\":\"src/cart.py\",\"new_text\":\"from src.constants import TAX_RATE\\n\\n\\ndef item_subtotal(quantity, unit_price):\\n    return quantity * unit_price\\n\\n\\ndef order_total(quantity, unit_price):\\n    sub = item_subtotal(quantity, unit_price)\\n    return sub + sub * TAX_RATE\"}}\n```",
  "ok": true,
  "message": "已修补 src\\cart.py",
  "tool": "patch_file",
  "args": {
    "path": "src/cart.py",
    "old_text": "from src.constants import TAX_RATE\n\n\ndef item_subtotal(quantity, unit_price):\n    return quantity * unit_price\n\n\ndef order_total(quantity, unit_price):\n    sub = item_subtotal(quantity, unit_price)\n    return sub + sub * TAX_PCT\n",
    "new_text": "from src.constants import TAX_RATE\n\n\ndef item_subtotal(quantity, unit_price):\n    return quantity * unit_price\n\n\ndef order_total(quantity, unit_price):\n    sub = item_subtotal(quantity, unit_price)\n    return sub + sub * TAX_RATE"
  },
  "path": "src/cart.py"
}
```

### verify

**input**
```
{
  "intent_id": "fix_bug",
  "generate_attempt": 0
}
```

**output**
```
{
  "ok": true,
  "message": "verify 通过（pytest）",
  "data": {
    "method": "pytest"
  }
}
```


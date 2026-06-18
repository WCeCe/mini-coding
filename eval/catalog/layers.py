"""Eval 分层定义：契约侧测管线路径，L4 测真模型能力。"""

from __future__ import annotations

from enum import Enum


class EvalLayer(str, Enum):
    """Eval 运行层（与 docs/eval/02-five-layer-system 对齐）。"""

    L2_CONTRACT = "L2"  # 管线契约（FakeModel + architecture）
    L3_BENCH = "L3"     # 架构维度 bench（dimension 标签，仍走契约入口）
    L4_LIVE = "L4"      # Live 能力探针（Ollama）


# 各层 primary 指标（报告 / passed 语义）
LAYER_PRIMARY_METRIC: dict[EvalLayer, str] = {
    EvalLayer.L2_CONTRACT: "pipeline_ok",
    EvalLayer.L3_BENCH: "pipeline_ok",
    EvalLayer.L4_LIVE: "outcome_ok",
}

# 契约层：须 fake_script + architecture
CONTRACT_LAYERS = frozenset({EvalLayer.L2_CONTRACT, EvalLayer.L3_BENCH})

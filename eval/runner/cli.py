#!/usr/bin/env python3
"""Eval CLI - 运行评估任务。

用法:
    python -m eval.run_eval --task median_bug          # 运行单个任务
    python -m eval.run_eval --mode live                # 运行 live-cap 任务
    python -m eval.run_eval --mode pipeline             # 运行 contract 任务
    python -m eval.run_eval --report json             # JSON 格式输出
    python -m eval.run_eval --save-baseline base.json # 保存基线
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from eval.catalog.loaders import load_tasks_by_suite
from eval.catalog.paths import TASKS_PATH
from eval.harness.agent_env import ensure_eval_lock_tests_env
from eval.harness.fake_runner import run_pipeline_task
from eval.harness.live_runner import run_live_task
from eval.runner.reporting import (
    format_report_csv,
    format_report_json,
    format_report_markdown,
)
from eval.runner.types import TaskResult
from mini_coding_agent.platform.models import OllamaModelClient


def check_ollama_available(host: str, model: str, *, timeout: int = 10) -> str | None:
    """检查 Ollama 是否可用。"""
    base = host.rstrip("/")
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        return f"无法连接 Ollama（{base}）。请先运行 ollama serve"
    names = [m.get("name", m.get("model", "")) for m in data.get("models", [])]
    if model not in names and not any(n.startswith(model.split(":")[0]) for n in names):
        return f"未在 Ollama 中找到模型 {model!r}。已安装：{', '.join(names[:8]) or '无'}"
    return None


def main(argv: list[str] | None = None) -> int:
    """CLI 主入口。"""
    parser = argparse.ArgumentParser(description="Eval - Oracle 判分 + harness 运行")
    
    # 任务选择
    parser.add_argument("--task", help="只运行指定 task id")
    parser.add_argument("--tasks", type=Path, default=TASKS_PATH, help="任务清单路径")
    
    # 运行模式
    parser.add_argument("--mode", choices=("pipeline", "live"), default="live",
                        help="pipeline=contract 契约测试, live=真实模型测试")
    parser.add_argument("--suite", choices=("contract", "live-cap", "live-arch", "live-all"),
                        help="覆盖 --mode 的 suite 选择")
    
    # 模型配置
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-new-tokens", type=int, default=512)
    
    # 输出格式
    parser.add_argument("--report", choices=("markdown", "csv", "json"), default="markdown")
    parser.add_argument("--output", "-o", type=Path, help="保存报告到文件")
    
    # 基线对比
    parser.add_argument("--save-baseline", type=Path, help="保存基线")
    parser.add_argument("--compare", type=Path, help="与基线对比")
    
    args = parser.parse_args(argv)
    ensure_eval_lock_tests_env()

    # 确定 suite
    if args.suite:
        suite = args.suite
    elif args.mode == "pipeline":
        suite = "contract"
    else:
        suite = "live-cap"

    # 加载任务
    tasks = load_tasks_by_suite(suite, args.tasks)
    if args.task:
        tasks = [t for t in tasks if t.get("id") == args.task]
        if not tasks:
            print(f"未找到任务 {args.task!r}", file=sys.stderr)
            return 1

    # Live 模式检查 Ollama
    is_live = suite in ("live-cap", "live-arch", "live-all")
    if is_live:
        err = check_ollama_available(args.host, args.model)
        if err:
            print(err, file=sys.stderr)
            return 1
        model_client = OllamaModelClient(model=args.model, host=args.host, 
                                         temperature=args.temperature, top_p=0.9, timeout=400)
    else:
        model_client = None

    # 运行任务
    results: list[TaskResult] = []
    for task in tasks:
        if is_live:
            run = run_live_task(task, model_client=model_client, max_new_tokens=args.max_new_tokens)
        else:
            run = run_pipeline_task(task)
        results.append(run.task_result)

    # 输出报告
    if args.report == "markdown":
        report = format_report_markdown(results)
    elif args.report == "csv":
        report = format_report_csv(results)
    else:
        report = format_report_json(results)

    print(report)
    
    if args.output:
        args.output.write_text(report, encoding="utf-8")

    # 返回码：全部通过返回 0
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
#!/usr/bin/env python3
"""Eval 统一 CLI：--suite contract|live-arch|live-cap|live-all（波次 E）。"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from eval.catalog.loaders import load_tasks, load_tasks_by_suite
from eval.catalog.paths import TASKS_PATH
from eval.catalog.suites import default_strict_pipeline_for_task, normalize_suite_name
from eval.harness.agent_env import ensure_eval_lock_tests_env
from eval.harness.fake_runner import run_pipeline_task
from eval.harness.live_runner import run_live_task
from eval.oracle.meta.task_quality import validate_task_quality
from eval.runner.reporting import (
    format_compare_report,
    format_report_csv,
    format_report_json,
    format_report_markdown,
    load_baseline,
    save_baseline,
)
from eval.runner.types import TaskResult
from mini_coding_agent.platform.models import OllamaModelClient
from mini_coding_agent.platform.wait_display import set_wait_display_enabled

SUITE_CHOICES = (
    "contract",
    "live-arch",
    "live-cap",
    "live-all",
    "comparative",
    "pipeline",
    "live",
)


def check_ollama_available(host: str, model: str, *, timeout: int = 10) -> str | None:
    base = host.rstrip("/")
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        return (
            f"无法连接 Ollama（{base}）。请先运行 `ollama serve`，并确认模型已 pull。\n"
            f"详情：{exc}"
        )
    names = [m.get("name", m.get("model", "")) for m in data.get("models", [])]
    if model not in names and not any(n.startswith(model.split(":")[0]) for n in names):
        return (
            f"未在 Ollama 中找到模型 {model!r}。"
            f" 已安装：{', '.join(names[:8]) or '（无）'}。"
            f" 可执行 `ollama pull {model}`。"
        )
    return None


def _select_tasks(tasks: list[dict], task_filter: str | None) -> list[dict]:
    if not task_filter:
        return tasks
    selected = [t for t in tasks if t.get("id") == task_filter]
    if not selected:
        raise ValueError(f"未找到任务 id={task_filter!r}")
    return selected


def _resolve_suite(args: argparse.Namespace) -> str:
    if args.suite:
        return normalize_suite_name(args.suite)
    if args.mode == "pipeline":
        return "contract"
    return "live-cap"


def _is_live_suite(suite: str) -> bool:
    return suite in ("live-arch", "live-cap", "live-all", "comparative")


def _effective_strict(args: argparse.Namespace, task: dict, suite: str) -> bool:
    if args.strict_pipeline:
        return True
    if args.no_strict_pipeline:
        return False
    if suite == "live-arch":
        return True
    if suite == "live-all" and default_strict_pipeline_for_task(task):
        return True
    return False


def run_tasks_eval(
    tasks: list[dict],
    *,
    suite: str,
    task_filter: str | None = None,
    model_client=None,
    max_new_tokens: int = 512,
    strict_pipeline: bool = False,
    per_task_strict: bool = False,
    strict_ns: argparse.Namespace | None = None,
) -> list[TaskResult]:
    results: list[TaskResult] = []
    for task in _select_tasks(tasks, task_filter):
        if suite == "contract":
            run = run_pipeline_task(task, strict_pipeline=strict_pipeline)
        elif _is_live_suite(suite):
            strict = strict_pipeline
            if per_task_strict and strict_ns is not None:
                strict = _effective_strict(strict_ns, task, suite)
            run = run_live_task(
                task,
                model_client=model_client,
                max_new_tokens=max_new_tokens,
                strict_pipeline=strict,
            )
        else:
            raise ValueError(f"无法跑题：suite={suite!r}")
        results.append(run.task_result)
    return results


def _build_client(args: argparse.Namespace) -> OllamaModelClient:
    return OllamaModelClient(
        model=args.model,
        host=args.host,
        temperature=args.temperature,
        top_p=args.top_p,
        timeout=args.ollama_timeout,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Eval：Oracle 判分 + harness 跑题（波次 E）")
    parser.add_argument(
        "--suite",
        choices=SUITE_CHOICES,
        help="contract|live-arch|live-cap|live-all|comparative（优先于 --mode）",
    )
    parser.add_argument(
        "--mode",
        choices=("pipeline", "live"),
        default="live",
        help="向后兼容：pipeline=contract；live=live-cap（12 条 smoke）",
    )
    parser.add_argument("--task", help="仅运行指定 task id")
    parser.add_argument(
        "--tasks",
        type=Path,
        default=TASKS_PATH,
        help="任务清单路径（默认 tasks/tasks.json）",
    )
    parser.add_argument("--validate-task", metavar="ID", help="仅跑 oracle meta-eval 审题")
    parser.add_argument("--report", choices=("markdown", "csv", "json"), default="markdown")
    parser.add_argument("--save-baseline", type=Path, metavar="PATH")
    parser.add_argument("--compare", type=Path, metavar="PATH")
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--top-p", dest="top_p", type=float, default=0.9)
    parser.add_argument("--ollama-timeout", dest="ollama_timeout", type=int, default=400)
    parser.add_argument("--max-new-tokens", dest="max_new_tokens", type=int, default=512)
    parser.add_argument("--skip-preflight", action="store_true")
    parser.add_argument("--strict-pipeline", action="store_true", help="强制 pipeline_ok∧outcome_ok")
    parser.add_argument(
        "--no-strict-pipeline",
        action="store_true",
        help="禁用 live-arch 默认 strict",
    )
    parser.add_argument("--output", "-o", type=Path, metavar="PATH")
    args = parser.parse_args(argv)
    ensure_eval_lock_tests_env()

    try:
        return _run(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


def _run(args: argparse.Namespace) -> int:
    if args.validate_task:
        tasks = load_tasks(args.tasks)
        task = next((t for t in tasks if t.get("id") == args.validate_task), None)
        if task is None:
            print(f"未找到任务 {args.validate_task!r}", file=sys.stderr)
            return 2
        errors = validate_task_quality(task)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        print(f"task {args.validate_task}: meta-eval OK")
        return 0

    suite = _resolve_suite(args)
    tasks = load_tasks_by_suite(suite, args.tasks)

    if _is_live_suite(suite):
        if not args.skip_preflight:
            err = check_ollama_available(args.host, args.model)
            if err:
                print(err, file=sys.stderr)
                return 2

    set_wait_display_enabled(False)
    try:
        results = run_tasks_eval(
            tasks,
            suite=suite,
            task_filter=args.task,
            model_client=_build_client(args) if _is_live_suite(suite) else None,
            max_new_tokens=args.max_new_tokens,
            strict_pipeline=args.strict_pipeline,
            per_task_strict=_is_live_suite(suite),
            strict_ns=args,
        )
    finally:
        set_wait_display_enabled(True)

    if args.save_baseline:
        save_baseline(args.save_baseline, results, model=args.model, mode=suite)

    if args.compare:
        print(format_compare_report(results, args.compare), end="")

    if args.report == "markdown":
        report = format_report_markdown(results)
    elif args.report == "csv":
        report = format_report_csv(results)
    else:
        report = format_report_json(results)
    print(report, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")

    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())

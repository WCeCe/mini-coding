"""Harness event emitter."""
from __future__ import annotations
import sys
import time
from contextlib import contextmanager
from typing import Optional, Callable, Generator
from eval.harness.events import HarnessEvent

class EventEmitter:
    def __init__(self, output: Optional[Callable[[str], None]] = None):
        self._output = output
        self._enabled = True
    def emit(self, event: HarnessEvent) -> None:
        if not self._enabled: return
        line = event.to_json()
        if self._output: self._output(line)
        else:
            print(line, file=sys.stderr)
            sys.stderr.flush()
    @contextmanager
    def disabled(self) -> Generator[None, None, None]:
        original = self._enabled
        self._enabled = False
        try: yield
        finally: self._enabled = original
EMITTER = EventEmitter()

def emit_gate(intent_id, confidence, route):
    from eval.harness.events import HarnessEvent
    EMITTER.emit(HarnessEvent(stage="gate", action="end", timestamp=time.perf_counter(),
        data={"intent_id": intent_id, "confidence": confidence, "route": route,
             "status": "ok" if route == "harness_pipeline" else "fail"}))

def emit_locate_step(index, total, ok=True):
    from eval.harness.events import HarnessEvent
    EMITTER.emit(HarnessEvent(stage="locate", action="step", timestamp=time.perf_counter(),
        data={"index": index, "total": total, "status": "ok" if ok else "fail"}))

def emit_locate_end(files, snippets, ok):
    from eval.harness.events import HarnessEvent
    EMITTER.emit(HarnessEvent(stage="locate", action="end", timestamp=time.perf_counter(),
        data={"files": files, "snippets": snippets, "status": "ok" if ok else "fail"}))

def emit_generate_start(attempt, max_attempts):
    from eval.harness.events import HarnessEvent
    EMITTER.emit(HarnessEvent(stage="generate", action="start", timestamp=time.perf_counter(),
        data={"attempt": attempt, "max_attempts": max_attempts, "status": "ok"}))

def emit_generate_end(ok=True, used_guided_patch=False):
    from eval.harness.events import HarnessEvent
    EMITTER.emit(HarnessEvent(stage="generate", action="end", timestamp=time.perf_counter(),
        data={"ok": ok, "used_guided_patch": used_guided_patch, "status": "ok" if ok else "fail"}))

def emit_verify(method, ok=True, detail=""):
    from eval.harness.events import HarnessEvent
    EMITTER.emit(HarnessEvent(stage="verify", action="end", timestamp=time.perf_counter(),
        data={"method": method, "status": "ok" if ok else "fail", "detail": detail}))

def emit_pipeline_end(ok=True, reason=""):
    from eval.harness.events import HarnessEvent
    EMITTER.emit(HarnessEvent(stage="pipeline", action="end", timestamp=time.perf_counter(),
        data={"status": "ok" if ok else "fail", "reason": reason}))

def emit_fallback_open():
    from eval.harness.events import HarnessEvent
    EMITTER.emit(HarnessEvent(stage="pipeline", action="fallback", timestamp=time.perf_counter(),
        data={"status": "fail", "reason": "fallback_open"}))
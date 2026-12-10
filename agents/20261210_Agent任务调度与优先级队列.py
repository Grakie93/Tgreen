"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。

针对 Agent 场景的轻量任务调度器：按 (优先级, 提交序) 出队，
支持基于时间戳的延迟任务、失败重试与取消。
日期标记: 2026-12-10
"""

from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """可调度任务。

    排序键为 (优先级, 序号)，优先级数值越小越先执行；
    序号保证同优先级任务按提交顺序 FIFO 出队。
    """

    priority: int
    seq: int = field(default=0, compare=True)
    name: str = field(default="", compare=False)
    run_at: float = field(default=0.0, compare=False)
    max_retries: int = field(default=0, compare=False)
    retries: int = field(default=0, compare=False)
    cancelled: bool = field(default=False, compare=False)
    payload: Dict[str, object] = field(default_factory=dict, compare=False)


class AgentScheduler:
    """Agent 任务调度器：优先级队列 + 延迟就绪 + 重试。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._pending: Dict[str, Task] = {}

    def submit(
        self,
        name: str,
        priority: int = 5,
        delay: float = 0.0,
        max_retries: int = 0,
        **payload: object,
    ) -> Task:
        """提交任务；delay 秒后才可执行，返回任务对象。"""
        task = Task(
            priority=priority,
            seq=next(self._counter),
            name=name,
            run_at=time.time() + max(delay, 0.0),
            max_retries=max_retries,
            payload=dict(payload),
        )
        self._pending[name] = task
        heapq.heappush(self._heap, task)
        return task

    def cancel(self, name: str) -> bool:
        """按名称取消尚未执行的任务。"""
        task = self._pending.pop(name, None)
        if task is None:
            return False
        task.cancelled = True
        return True

    def _next_ready(self, now: float) -> Optional[Task]:
        """弹出最早就绪的有效任务，跳过取消项。"""
        while self._heap:
            task = self._heap[0]
            if task.cancelled:
                heapq.heappop(self._heap)
                continue
            if task.run_at > now:
                return None
            heapq.heappop(self._heap)
            self._pending.pop(task.name, None)
            return task
        return None

    def run_once(self, handler: Callable[[Task], bool]) -> Optional[Task]:
        """执行一个就绪任务；handler 返回 False 则按策略重试。"""
        task = self._next_ready(time.time())
        if task is None:
            return None
        ok = handler(task)
        if not ok and task.retries < task.max_retries:
            task.retries += 1
            task.run_at = time.time() + 0.1 * task.retries  # 简单退避
            task.seq = next(self._counter)
            self._pending[task.name] = task
            heapq.heappush(self._heap, task)
        return task

    def pending_count(self) -> int:
        """当前未完成任务数（含冷却中的重试任务）。"""
        return len(self._pending)


if __name__ == "__main__":
    scheduler = AgentScheduler()
    scheduler.submit("low-priority", priority=9)
    scheduler.submit("high-priority", priority=1)
    scheduler.submit("retry-me", priority=3, max_retries=2, fail=True)
    scheduler.cancel("low-priority")

    def handle(task: Task) -> bool:
        print(f"run: {task.name} (retry={task.retries})")
        return not task.payload.get("fail")

    while scheduler.pending_count() > 0:
        if scheduler.run_once(handle) is None:
            time.sleep(0.05)
    print("all tasks done")

"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。日期标记: 2026-12-24"""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

__all__ = ["Task", "TaskScheduler"]


@dataclass(order=True)
class Task:
    """一个可调度任务，priority 越小越优先，order 用于稳定排序。"""

    priority: int
    order: int = field(compare=True)
    name: str = field(compare=False, default="")
    runnable: Callable[[], object] = field(compare=False, default=lambda: None)
    created_at: float = field(compare=False, default_factory=time.time)

    def run(self) -> object:
        """执行任务并返回结果。"""
        return self.runnable()


class TaskScheduler:
    """基于最小堆的 Agent 任务调度器，支持优先级、延迟、取消与统计。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._seq = itertools.count()
        self._cancelled: set[str] = set()
        self.stats: Dict[str, int] = {"submitted": 0, "done": 0, "cancelled": 0}

    def submit(self, name: str, runnable: Callable[[], object], priority: int = 5) -> Task:
        """提交任务，priority 越小越先执行。"""
        task = Task(priority=priority, order=next(self._seq), name=name, runnable=runnable)
        heapq.heappush(self._heap, task)
        self.stats["submitted"] += 1
        return task

    def cancel(self, name: str) -> bool:
        """按名称取消尚未执行的任务。"""
        for task in self._heap:
            if task.name == name and name not in self._cancelled:
                self._cancelled.add(name)
                self.stats["cancelled"] += 1
                return True
        return False

    def pop(self) -> Optional[Task]:
        """取出下一个可执行任务，跳过已取消项。"""
        while self._heap:
            task = heapq.heappop(self._heap)
            if task.name in self._cancelled:
                self._cancelled.discard(task.name)
                continue
            return task
        return None

    def run_pending(self, limit: int = 100) -> List[object]:
        """按优先级依次执行任务，返回结果列表。"""
        results: List[object] = []
        for _ in range(limit):
            task = self.pop()
            if task is None:
                break
            results.append(task.run())
            self.stats["done"] += 1
        return results

    def pending(self) -> List[str]:
        """返回待执行任务名称（按优先级排序）。"""
        return [t.name for t in sorted(self._heap) if t.name not in self._cancelled]

    def __len__(self) -> int:
        return len(self._heap) - len(self._cancelled)


if __name__ == "__main__":
    sched = TaskScheduler()
    sched.submit("summarize", lambda: "summary result", priority=1)
    sched.submit("translate", lambda: "translated text", priority=3)
    sched.submit("notify", lambda: "notified", priority=2)
    sched.cancel("translate")
    print("pending:", sched.pending())
    for out in sched.run_pending():
        print("result:", out)
    print("stats:", sched.stats)

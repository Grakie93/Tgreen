"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列（2026-12-24）。"""
from __future__ import annotations
import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

TaskFn = Callable[[], Any]


@dataclass(order=True)
class Task:
    """待调度任务：数值越小越先执行。"""
    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False)
    fn: TaskFn = field(compare=False)
    created_at: float = field(default_factory=time.time, compare=False)
    retries: int = field(default=0, compare=False)


class TaskScheduler:
    """基于堆的优先级任务调度器，支持重试与执行统计。"""

    def __init__(self, max_retries: int = 2) -> None:
        self._heap: List[Task] = []
        self._seq = itertools.count()
        self._max_retries = max_retries
        self._stats: Dict[str, int] = {"submitted": 0, "done": 0, "failed": 0}
        self._results: Dict[str, Any] = {}

    def submit(self, name: str, fn: TaskFn, priority: int = 5) -> Task:
        """提交任务，priority 越小越优先。"""
        task = Task(priority=priority, seq=next(self._seq), name=name, fn=fn)
        heapq.heappush(self._heap, task)
        self._stats["submitted"] += 1
        return task

    def pending(self) -> int:
        """返回当前待执行任务数。"""
        return len(self._heap)

    def run_next(self) -> Tuple[str, str]:
        """执行一个最高优先级任务，返回 (任务名, 状态)。"""
        if not self._heap:
            return ("", "empty")
        task = heapq.heappop(self._heap)
        try:
            self._results[task.name] = task.fn()
            self._stats["done"] += 1
            return (task.name, "ok")
        except Exception as exc:  # noqa: BLE001
            if task.retries < self._max_retries:
                task.retries += 1
                heapq.heappush(self._heap, task)
                return (task.name, f"retry:{task.retries}:{exc}")
            self._stats["failed"] += 1
            return (task.name, f"failed:{exc}")

    def run_all(self) -> List[Tuple[str, str]]:
        """清空队列并返回每次执行的 (任务名, 状态) 列表。"""
        log: List[Tuple[str, str]] = []
        while self._heap:
            log.append(self.run_next())
        return log

    def stats(self) -> Dict[str, int]:
        """返回调度统计。"""
        return dict(self._stats)

    def result_of(self, name: str) -> Optional[Any]:
        """获取任务执行结果。"""
        return self._results.get(name)


def _demo_task(tag: str, value: int) -> TaskFn:
    return lambda: f"{tag}={value}"


if __name__ == "__main__":
    sched = TaskScheduler(max_retries=1)
    sched.submit("low", _demo_task("low", 1), priority=9)
    sched.submit("high", _demo_task("high", 2), priority=1)
    sched.submit("mid", _demo_task("mid", 3), priority=5)
    sched.submit("boom", lambda: 1 / 0, priority=2)
    for name, status in sched.run_all():
        print(f"{name:5s} -> {status}")
    print("stats:", sched.stats())
    print("high result:", sched.result_of("high"))

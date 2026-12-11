"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。

提供基于优先级队列的 Agent 任务调度器，支持优先级、入队时间公平性与截止时间。
日期标记: 2026-12-11
"""

from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """可调度任务。

    排序键：优先级（越小越先）、截止时间（越早越先）、入队序号（先进先出）。
    """

    priority: int
    deadline: float
    seq: int
    name: str = field(compare=False)
    fn: Callable[..., Any] = field(compare=False)
    args: tuple = field(compare=False, default=())
    kwargs: Dict[str, Any] = field(compare=False, default_factory=dict)

    def __post_init__(self) -> None:
        self.kwargs = dict(self.kwargs)


class TaskScheduler:
    """基于优先级队列的 Agent 任务调度器。

    - 优先级数值越小越先执行；
    - 同优先级时截止时间早者优先，再按入队顺序（FIFO）保证公平；
    - 支持按截止时间过滤过期任务。
    """

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._seq = itertools.count()
        self._completed: int = 0

    def submit(
        self,
        name: str,
        fn: Callable[..., Any],
        priority: int = 10,
        deadline: Optional[float] = None,
        *args: Any,
        **kwargs: Any,
    ) -> Task:
        """提交任务并按排序键入队，返回创建的任务对象。"""
        dl = deadline if deadline is not None else float("inf")
        task = Task(priority, dl, next(self._seq), name, fn, args, kwargs)
        heapq.heappush(self._heap, task)
        return task

    def peek(self) -> Optional[Task]:
        """查看下一个待执行任务但不移除。"""
        return self._heap[0] if self._heap else None

    def run_next(self, now: Optional[float] = None) -> Any:
        """执行并弹出优先级最高的任务；若任务已过期则跳过并继续。"""
        now = time.time() if now is None else now
        while self._heap:
            task = heapq.heappop(self._heap)
            if task.deadline < now:
                continue
            try:
                return task.fn(*task.args, **task.kwargs)
            finally:
                self._completed += 1
        raise IndexError("调度队列为空")

    def run_all(self) -> List[Any]:
        """依次执行全部任务，返回结果列表（跳过过期任务）。"""
        results: List[Any] = []
        while self._heap:
            try:
                results.append(self.run_next())
            except IndexError:
                break
        return results

    @property
    def pending(self) -> int:
        """当前待执行任务数。"""
        return len(self._heap)

    @property
    def completed(self) -> int:
        """已执行任务数。"""
        return self._completed


if __name__ == "__main__":
    sched = TaskScheduler()
    now = time.time()
    sched.submit("low", lambda: "low-done", priority=5)
    sched.submit("high", lambda: "high-done", priority=1, deadline=now + 60)
    sched.submit("expired", lambda: "never", priority=0, deadline=now - 10)
    sched.submit("add", lambda a, b: a + b, priority=2, deadline=now + 60, a=3, b=4)
    print("pending:", sched.pending)
    print("peek:", sched.peek().name)
    print("results:", sched.run_all())
    print("completed:", sched.completed, "pending:", sched.pending)

"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块 (2026-12-25)。"""
from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """可比较的任务项，按 (优先级, 入队序号) 排序，优先级数值越小越先执行。"""

    priority: int
    seq: int = field(compare=True)
    task_id: str = field(compare=False, default="")
    payload: Dict[str, Any] = field(compare=False, default_factory=dict)
    handler: Optional[Callable[["Task"], Any]] = field(compare=False, default=None)


class AgentScheduler:
    """基于最小堆的 Agent 任务优先级调度器。

    支持按优先级入队、阻塞式/非阻塞式出队、取消任务与运行统计。
    """

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._tasks: Dict[str, Task] = {}
        self._executed: List[str] = []

    def enqueue(
        self,
        task_id: str,
        priority: int = 5,
        payload: Optional[Dict[str, Any]] = None,
        handler: Optional[Callable[[Task], Any]] = None,
    ) -> Task:
        """将任务加入队列，返回创建好的 Task 对象。"""
        if task_id in self._tasks:
            raise ValueError(f"duplicate task id: {task_id}")
        task = Task(
            priority=priority,
            seq=next(self._counter),
            task_id=task_id,
            payload=payload or {},
            handler=handler,
        )
        self._tasks[task_id] = task
        heapq.heappush(self._heap, task)
        return task

    def dequeue(self) -> Optional[Task]:
        """弹出当前最高优先级的有效任务；队列为空返回 None。"""
        while self._heap:
            task = heapq.heappop(self._heap)
            if self._tasks.get(task.task_id) is task:
                self._tasks.pop(task.task_id)
                return task
        return None

    def cancel(self, task_id: str) -> bool:
        """取消尚未执行的任务，成功返回 True。"""
        return self._tasks.pop(task_id, None) is not None

    def run_all(self) -> List[Any]:
        """依次执行队列中所有任务并记录执行顺序。"""
        results: List[Any] = []
        while (task := self.dequeue()) is not None:
            self._executed.append(task.task_id)
            results.append(task.handler(task) if task.handler else task.payload)
        return results

    def pending(self) -> List[str]:
        """返回按调度顺序排列的待执行任务 ID。"""
        return [t.task_id for t in sorted(self._heap) if self._tasks.get(t.task_id) is t]

    @property
    def executed(self) -> List[str]:
        """已执行任务的 ID 列表（按执行顺序）。"""
        return list(self._executed)


if __name__ == "__main__":
    sched = AgentScheduler()
    sched.enqueue("low", priority=9, handler=lambda t: f"{t.task_id}: done")
    sched.enqueue("high", priority=1, handler=lambda t: f"{t.task_id}: urgent")
    sched.enqueue("mid", priority=5, payload={"tool": "search"})
    sched.enqueue("canceled", priority=0)
    sched.cancel("canceled")
    print("pending:", sched.pending())
    print("results:", sched.run_all())
    print("executed:", sched.executed)

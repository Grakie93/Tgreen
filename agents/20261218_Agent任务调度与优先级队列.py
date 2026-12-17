"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。"""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """表示一个待调度的 Agent 任务，按优先级排序。"""

    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False, default="")
    payload: Any = field(compare=False, default=None)
    submitted_at: float = field(compare=False, default_factory=time.time)


class TaskScheduler:
    """基于最小堆的优先级任务调度器，优先级数值越小越先执行。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()

    def submit(self, name: str, priority: int = 5, payload: Any = None) -> Task:
        """提交任务，返回创建的 Task。"""
        task = Task(priority=priority, seq=next(self._counter), name=name, payload=payload)
        heapq.heappush(self._heap, task)
        return task

    def pop(self) -> Optional[Task]:
        """取出当前优先级最高的任务，队列为空返回 None。"""
        return heapq.heappop(self._heap) if self._heap else None

    def run_next(self, handler: Callable[[Task], Any]) -> Optional[Any]:
        """取出并执行一个任务，返回处理结果。"""
        task = self.pop()
        return handler(task) if task is not None else None

    def drain(self, handler: Callable[[Task], Any], limit: Optional[int] = None) -> List[Any]:
        """依次执行队列中的任务，最多执行 limit 个。"""
        results: List[Any] = []
        while (limit is None or len(results) < limit) and self._heap:
            results.append(self.run_next(handler))
        return results

    def __len__(self) -> int:
        return len(self._heap)

    def pending(self) -> List[Task]:
        """返回当前队列中的任务快照（按调度顺序）。"""
        return sorted(self._heap)


def demo_handler(task: Task) -> str:
    """示例任务处理器。"""
    return f"[p{task.priority}] {task.name} -> done"


if __name__ == "__main__":
    scheduler = TaskScheduler()
    scheduler.submit("fetch_context", priority=3, payload={"id": 1})
    scheduler.submit("critical_alert", priority=1)
    scheduler.submit("write_report", priority=7)
    scheduler.submit("cleanup", priority=5)

    print("待处理任务数:", len(scheduler))
    for result in scheduler.drain(demo_handler):
        print(result)

"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列 (2026-12-28)。"""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """调度任务：priority 越小越先执行，同优先级按入队顺序。"""
    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False)
    payload: str = field(compare=False, default="")
    enqueued_at: float = field(compare=False, default_factory=time.time)
    retries_left: int = field(compare=False, default=1)


class PriorityScheduler:
    """基于最小堆的 Agent 任务调度器，支持优先级、重试与按名取消。"""

    def __init__(self, max_retries: int = 1) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._pending: Dict[str, Task] = {}
        self._max_retries = max_retries

    def submit(self, name: str, priority: int = 5, payload: str = "") -> Task:
        """提交任务，priority 数值越小优先级越高。"""
        task = Task(priority, next(self._counter), name, payload, retries_left=self._max_retries)
        heapq.heappush(self._heap, task)
        self._pending[name] = task
        return task

    def cancel(self, name: str) -> bool:
        """按名称取消待执行任务，成功返回 True。"""
        task = self._pending.pop(name, None)
        if task is None:
            return False
        self._heap = [t for t in self._heap if t.name != name]
        heapq.heapify(self._heap)
        return True

    def pop(self) -> Optional[Task]:
        """取出最高优先级任务；已取消的任务会被跳过。"""
        while self._heap:
            task = heapq.heappop(self._heap)
            if self._pending.get(task.name) is task:
                self._pending.pop(task.name, None)
                return task
        return None

    def run(self, handler: Callable[[Task], bool]) -> int:
        """执行所有任务；handler 返回 False 时按重试次数重新入队，返回成功数。"""
        done = 0
        while (task := self.pop()) is not None:
            if handler(task):
                done += 1
            elif task.retries_left > 0:
                task.retries_left -= 1
                task.priority += 1
                task.seq = next(self._counter)
                heapq.heappush(self._heap, task)
                self._pending[task.name] = task
        return done

    def __len__(self) -> int:
        return len(self._pending)


def demo_handler(task: Task) -> bool:
    """演示处理器：payload 含 'fail' 的任务首次失败。"""
    print(f"[run] {task.name} p={task.priority} retries={task.retries_left}")
    return "fail" not in task.payload or task.retries_left == 0


if __name__ == "__main__":
    s = PriorityScheduler(max_retries=1)
    s.submit("low", priority=9, payload="ok")
    s.submit("high", priority=1, payload="fail-once")
    s.submit("mid", priority=5, payload="ok")
    s.submit("drop", priority=0, payload="ok")
    s.cancel("drop")
    print("pending:", len(s), "succeeded:", s.run(demo_handler), "left:", len(s))

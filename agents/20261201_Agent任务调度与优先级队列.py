"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块，日期标记 2026-12-01。"""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass(order=True)
class Task:
    """可调度的 Agent 任务，按 (优先级, 序号) 排序，优先级数值越小越先执行。"""
    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False, default="")
    payload: Any = field(compare=False, default=None)
    created_at: float = field(compare=False, default_factory=time.time)


class Scheduler:
    """基于最小堆的 Agent 任务调度器，支持入队、出队、批量执行与状态统计。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._done = 0
        self._failed = 0

    def submit(self, name: str, priority: int = 5, payload: Any = None) -> Task:
        """提交任务并按优先级入队，返回任务对象。"""
        task = Task(priority=priority, seq=next(self._counter), name=name, payload=payload)
        heapq.heappush(self._heap, task)
        return task

    def pop(self) -> Optional[Task]:
        """取出优先级最高的任务，队列为空时返回 None。"""
        return heapq.heappop(self._heap) if self._heap else None

    def size(self) -> int:
        """返回当前待执行任务数量。"""
        return len(self._heap)

    def run(self, handler: Callable[[Task], Any], limit: int = -1) -> Tuple[int, int]:
        """依次执行至多 limit 个任务（-1 表示全部），返回 (成功数, 失败数)。"""
        ok = fail = 0
        while self._heap and (limit < 0 or ok + fail < limit):
            task = self.pop()
            if task is None:
                break
            try:
                handler(task)
                ok += 1
            except Exception:
                fail += 1
        self._done += ok
        self._failed += fail
        return ok, fail

    def stats(self) -> Dict[str, int]:
        """返回调度统计：待处理、累计成功、累计失败。"""
        return {"pending": self.size(), "done": self._done, "failed": self._failed}


if __name__ == "__main__":
    sched = Scheduler()
    for name, prio in [("low_batch", 9), ("urgent_reply", 1), ("normal_plan", 5)]:
        sched.submit(name, prio, payload={"name": name})

    def handle(t: Task) -> None:
        print(f"[run] priority={t.priority} task={t.name}")
        if t.name == "normal_plan":
            raise RuntimeError("模拟任务失败")

    print("result:", sched.run(handle))
    print("stats:", sched.stats())

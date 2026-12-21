"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

from __future__ import annotations

import heapq
import itertools
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """A scheduled agent task; smaller priority value means higher priority."""

    priority: int
    seq: int = field(default=0, compare=True)
    task_id: str = field(default="", compare=False)
    payload: Optional[Callable[[], Any]] = field(default=None, compare=False)


class TaskScheduler:
    """Thread-safe priority queue for agent tasks with cancellation support."""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._seq = itertools.count()
        self._cancelled: set[str] = set()
        self._lock = threading.Lock()

    def submit(self, task_id: str, priority: int, fn: Callable[[], Any]) -> None:
        """Enqueue a task. Lower priority number runs first."""
        with self._lock:
            heapq.heappush(self._heap, Task(priority, next(self._seq), task_id, fn))

    def cancel(self, task_id: str) -> bool:
        """Mark a task for lazy cancellation; returns True if it was queued."""
        with self._lock:
            if any(t.task_id == task_id for t in self._heap):
                self._cancelled.add(task_id)
                return True
            return False

    def pop_next(self) -> Optional[Task]:
        """Pop the highest-priority non-cancelled task, or None if empty."""
        with self._lock:
            while self._heap:
                task = heapq.heappop(self._heap)
                if task.task_id in self._cancelled:
                    self._cancelled.discard(task.task_id)
                    continue
                return task
            return None

    def drain(self, results: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute all queued tasks in priority order and collect results."""
        out: Dict[str, Any] = {} if results is None else results
        while (task := self.pop_next()) is not None:
            out[task.task_id] = task.payload() if task.payload else None
        return out

    def __len__(self) -> int:
        with self._lock:
            return len(self._heap)


if __name__ == "__main__":
    sched = TaskScheduler()
    sched.submit("low", 10, lambda: "done-low")
    sched.submit("high", 1, lambda: "done-high")
    sched.submit("mid", 5, lambda: "done-mid")
    sched.submit("drop", 0, lambda: "never")
    sched.cancel("drop")
    print(sched.drain())
    print("remaining:", len(sched))

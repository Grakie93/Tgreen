"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

import heapq
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass(order=True)
class Task:
    """A schedulable agent task ordered by priority, then creation time (FIFO)."""
    priority: int
    created_at: float = field(default_factory=time.time)
    task_id: str = field(compare=False)
    fn: Callable[[], Any] = field(compare=False)
    payload: Any = field(default=None, compare=False)


class PriorityScheduler:
    """Priority queue scheduler for agent tasks with cancellation and stats.

    Lower priority value means higher urgency. Tasks with equal priority are
    executed in FIFO order based on creation time.
    """

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._cancelled: set[str] = set()
        self._done: Dict[str, Any] = {}

    def submit(self, task_id: str, priority: int, fn: Callable[[], Any],
               payload: Any = None) -> None:
        """Enqueue a task; reusing an existing task_id is rejected."""
        if task_id in self._done or any(t.task_id == task_id for t in self._heap):
            raise ValueError(f"duplicate task_id: {task_id}")
        heapq.heappush(self._heap, Task(priority, task_id=task_id, fn=fn, payload=payload))

    def cancel(self, task_id: str) -> bool:
        """Mark a pending task as cancelled; returns True if it was pending."""
        if any(t.task_id == task_id for t in self._heap):
            self._cancelled.add(task_id)
            return True
        return False

    def run_next(self) -> Tuple[Optional[str], Any]:
        """Pop and execute the highest-priority non-cancelled task."""
        while self._heap:
            task = heapq.heappop(self._heap)
            if task.task_id in self._cancelled:
                self._cancelled.discard(task.task_id)
                continue
            result = task.fn()
            self._done[task.task_id] = result
            return task.task_id, result
        return None, None

    def run_all(self, limit: int = 100) -> List[Tuple[str, Any]]:
        """Run up to `limit` tasks and return the (task_id, result) pairs."""
        results: List[Tuple[str, Any]] = []
        for _ in range(limit):
            tid, res = self.run_next()
            if tid is None:
                break
            results.append((tid, res))
        return results

    def pending(self) -> int:
        """Number of tasks still queued (including cancelled ones)."""
        return len(self._heap)

    def stats(self) -> Dict[str, int]:
        """Return queue statistics."""
        return {
            "pending": len(self._heap),
            "cancelled": len(self._cancelled),
            "completed": len(self._done),
        }


if __name__ == "__main__":
    sched = PriorityScheduler()
    sched.submit("low", priority=5, fn=lambda: "low-result")
    sched.submit("high", priority=1, fn=lambda: "high-result")
    sched.submit("mid", priority=3, fn=lambda: "mid-result")
    sched.cancel("mid")
    for tid, res in sched.run_all():
        print(f"{tid}: {res}")
    print("stats:", sched.stats())

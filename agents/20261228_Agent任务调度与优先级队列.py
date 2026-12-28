"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent task scheduling with a priority queue (dated 2026-12-28)."""
from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple


@dataclass(order=True)
class Task:
    """A schedulable agent task ordered by priority (lower number = sooner)."""

    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False, default="")
    payload: Callable[[], object] = field(compare=False, default=lambda: None)


class AgentScheduler:
    """Priority-based task scheduler backed by a binary heap.

    Tasks are dequeued in ascending priority order; ties break by insertion
    sequence, which guarantees FIFO behaviour for equal priorities.
    """

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._seq = 0
        self._done: List[str] = []

    def submit(self, priority: int, name: str, payload: Callable[[], object]) -> Task:
        """Enqueue a task and return the created Task object."""
        task = Task(priority=priority, seq=self._seq, name=name, payload=payload)
        self._seq += 1
        heapq.heappush(self._heap, task)
        return task

    def pop(self) -> Optional[Task]:
        """Remove and return the highest-priority task, or None if empty."""
        if not self._heap:
            return None
        return heapq.heappop(self._heap)

    def run_next(self) -> Optional[str]:
        """Execute the next task, record its name, and propagate errors."""
        task = self.pop()
        if task is None:
            return None
        try:
            task.payload()
        except Exception as exc:  # noqa: BLE001 - propagate with context
            raise RuntimeError(f"task {task.name!r} failed: {exc}") from exc
        self._done.append(task.name)
        return task.name

    def drain(self) -> List[str]:
        """Run all remaining tasks and return the completion order."""
        return [n for n in (self._run_all()) if n is not None]

    def _run_all(self) -> List[Optional[str]]:
        return [self.run_next() for _ in range(len(self._heap))]

    def pending(self) -> int:
        """Number of tasks still waiting in the queue."""
        return len(self._heap)

    @property
    def completed(self) -> Tuple[str, ...]:
        """Tuple of names of tasks that finished successfully."""
        return tuple(self._done)


if __name__ == "__main__":
    sched = AgentScheduler()
    sched.submit(5, "cleanup", lambda: print("cleanup"))
    sched.submit(1, "urgent", lambda: print("urgent"))
    sched.submit(3, "normal", lambda: print("normal"))
    sched.submit(3, "normal-2", lambda: print("normal-2"))
    print("pending:", sched.pending())
    start = time.perf_counter()
    order = sched.drain()
    print("order:", order, "elapsed_ms:", round((time.perf_counter() - start) * 1000, 3))
    print("completed:", sched.completed)

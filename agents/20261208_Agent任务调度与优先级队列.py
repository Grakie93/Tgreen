"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass(order=True)
class Task:
    """调度任务：优先级数值越小越先执行，同优先级按入队顺序。"""
    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False, default="")
    action: Callable[[], Any] = field(compare=False, default=lambda: None)
    created_at: float = field(compare=False, default_factory=time.time)


class TaskScheduler:
    """基于堆的 Agent 任务优先级调度器。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter: itertools.count = itertools.count()
        self._results: Dict[str, Any] = {}

    def submit(self, name: str, action: Callable[[], Any], priority: int = 5) -> Task:
        """提交任务，priority 越小越优先。"""
        task = Task(priority=priority, seq=next(self._counter), name=name, action=action)
        heapq.heappush(self._heap, task)
        return task

    def pop(self) -> Optional[Task]:
        """取出当前最高优先级任务。"""
        return heapq.heappop(self._heap) if self._heap else None

    def run(self, max_tasks: Optional[int] = None) -> Dict[str, Any]:
        """依次执行任务，返回 name->result 映射；异常会被捕获记录。"""
        done = 0
        while self._heap and (max_tasks is None or done < max_tasks):
            task = self.pop()
            if task is None:
                break
            try:
                self._results[task.name] = task.action()
            except Exception as exc:  # noqa: BLE001
                self._results[task.name] = f"error: {exc}"
            done += 1
        return dict(self._results)

    def pending(self) -> List[Tuple[int, str]]:
        """返回未执行任务的 (priority, name) 快照，按调度顺序。"""
        return [(t.priority, t.name) for t in sorted(self._heap)]


if __name__ == '__main__':
    sched = TaskScheduler()
    sched.submit("low", lambda: "low done", priority=9)
    sched.submit("high", lambda: "high done", priority=1)
    sched.submit("mid", lambda: 1 / 0, priority=5)
    sched.submit("mid2", lambda: "mid2 done", priority=5)

    print("pending:", sched.pending())
    print("results:", sched.run(max_tasks=3))
    print("remaining:", sched.pending())

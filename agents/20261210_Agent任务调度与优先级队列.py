"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。日期标记: 2026-12-10。"""
from __future__ import annotations
import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass(order=True)
class Task:
    """可调度任务。排序键为 (-priority, seq)，priority 越大越先出队。"""
    priority: int
    seq: int
    name: str = field(compare=False)
    fn: Callable[[], Any] = field(compare=False, default=lambda: None)
    created: float = field(compare=False, default_factory=time.time)


class AgentScheduler:
    """基于优先级堆的 Agent 任务调度器，支持入队、取消与批量执行。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._by_name: Dict[str, Task] = {}

    def submit(self, name: str, fn: Callable[[], Any], priority: int = 0) -> Task:
        """提交任务；同名任务会被覆盖（旧任务惰性失效）。"""
        task = Task(priority, next(self._counter), name, fn)
        self._by_name[name] = task
        heapq.heappush(self._heap, task)
        return task

    def cancel(self, name: str) -> bool:
        """按名称取消任务，返回是否成功。"""
        return self._by_name.pop(name, None) is not None

    def _pop_valid(self) -> Optional[Task]:
        """弹出未取消且仍为最新同名任务的有效任务。"""
        while self._heap:
            task = heapq.heappop(self._heap)
            if self._by_name.get(task.name) is task:
                del self._by_name[task.name]
                return task
        return None

    def pending(self) -> int:
        """返回当前有效待执行任务数量。"""
        return len(self._by_name)

    def run_all(self) -> List[tuple[str, Any]]:
        """按优先级依次执行全部任务，返回 (名称, 结果) 列表。"""
        results: List[tuple[str, Any]] = []
        while (task := self._pop_valid()) is not None:
            try:
                results.append((task.name, task.fn()))
            except Exception as exc:  # 单任务失败不影响后续调度
                results.append((task.name, f"ERROR: {exc}"))
        return results

    def run_next(self) -> Optional[tuple[str, Any]]:
        """执行单个最高优先级任务。"""
        task = self._pop_valid()
        if task is None:
            return None
        return task.name, task.fn()


if __name__ == '__main__':
    scheduler = AgentScheduler()
    scheduler.submit("plan", lambda: "规划完成", priority=5)
    scheduler.submit("search", lambda: "检索结果", priority=8)
    scheduler.submit("summarize", lambda: "摘要生成", priority=3)
    scheduler.submit("legacy", lambda: "旧任务", priority=9)
    scheduler.cancel("legacy")
    print("待执行:", scheduler.pending())
    for name, result in scheduler.run_all():
        print(f"[{name}] {result}")

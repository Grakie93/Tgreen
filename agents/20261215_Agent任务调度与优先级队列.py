"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。日期标记: 2026-12-15。"""
from __future__ import annotations
import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class Task:
    """一个待调度的 Agent 任务。priority 越小越先执行。"""
    name: str
    priority: int = 5
    payload: Optional[dict] = None
    created_at: float = field(default_factory=time.time)
    retries: int = 0
    max_retries: int = 2


class TaskScheduler:
    """基于最小堆的优先级任务调度器，支持重试与按优先级出队。

    用法: 调用 `submit` 放入任务，`next_task` 取出最高优先级任务；
    执行失败时调用 `mark_failed` 决定是否重新入队。
    """

    def __init__(self) -> None:
        self._heap: List[Tuple[int, int, Task]] = []
        self._counter = itertools.count()  # 保证同优先级先进先出
        self._results: Dict[str, str] = {}

    def submit(self, task: Task) -> None:
        """提交任务到优先级队列。"""
        heapq.heappush(self._heap, (task.priority, next(self._counter), task))

    def next_task(self) -> Optional[Task]:
        """取出优先级最高的任务，队列空时返回 None。"""
        if not self._heap:
            return None
        return heapq.heappop(self._heap)[2]

    def mark_failed(self, task: Task) -> bool:
        """标记任务失败；若未超过重试上限则重新入队并返回 True。"""
        if task.retries < task.max_retries:
            task.retries += 1
            self.submit(task)
            return True
        self._results[task.name] = "failed"
        return False

    def mark_done(self, task: Task, output: str) -> None:
        """标记任务完成并记录结果。"""
        self._results[task.name] = output

    def pending(self) -> int:
        """返回待处理任务数量。"""
        return len(self._heap)

    def run(self, executor: Callable[[Task], str]) -> Dict[str, str]:
        """按优先级依次执行所有任务，executor 返回结果字符串；异常则触发重试。"""
        while (task := self.next_task()) is not None:
            try:
                self.mark_done(task, executor(task))
            except Exception as exc:  # noqa: BLE001
                if not self.mark_failed(task):
                    self._results[task.name] = f"error: {exc}"
        return self._results


if __name__ == "__main__":
    scheduler = TaskScheduler()
    for name, prio in [("summarize", 3), ("fetch", 1), ("index", 2), ("notify", 9)]:
        scheduler.submit(Task(name=name, priority=prio, payload={"step": name}))

    calls: Dict[str, int] = {}

    def fake_executor(task: Task) -> str:
        calls[task.name] = calls.get(task.name, 0) + 1
        if task.name == "fetch" and calls[task.name] == 1:
            raise RuntimeError("transient network error")
        return f"done:{task.name}"

    results = scheduler.run(fake_executor)
    for k, v in results.items():
        print(f"{k} -> {v}")
    print("pending:", scheduler.pending())

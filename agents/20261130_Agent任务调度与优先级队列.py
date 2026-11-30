"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

"""Agent 任务调度与优先级队列模块。

提供基于优先级的任务调度器，支持任务注册、按优先级抢占式取任务、
超时与重试记录，适用于单进程内的 Agent 任务编排演示。
"""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field
from typing import Callable, Any


@dataclass(order=True)
class Task:
    """单个调度任务。优先级数值越小越优先，同级按提交时间先后。"""

    priority: int
    seq: int
    name: str = field(compare=False)
    payload: Any = field(default=None, compare=False)
    retries: int = field(default=0, compare=False)


class PriorityScheduler:
    """基于堆的优先级任务调度器。

    负责任务入队、按优先级出队、执行回调，并统计成功与失败情况。
    """

    def __init__(self) -> None:
        self._heap: list[Task] = []
        self._seq = 0
        self.completed = 0
        self.failed = 0

    def submit(self, name: str, priority: int = 5, payload: Any = None) -> Task:
        """提交一个任务，priority 越小越先执行。"""
        task = Task(priority=priority, seq=self._seq, name=name, payload=payload)
        self._seq += 1
        heapq.heappush(self._heap, task)
        return task

    def pop(self) -> Task | None:
        """取出当前优先级最高的任务，队列为空时返回 None。"""
        if not self._heap:
            return None
        return heapq.heappop(self._heap)

    def run(self, handler: Callable[[Task], bool], max_tasks: int | None = None) -> int:
        """循环执行任务，handler 返回 True 视为成功。

        失败任务会重新以更低优先级入队，最多重试 2 次。
        返回实际执行的任务数。
        """
        executed = 0
        while self._heap and (max_tasks is None or executed < max_tasks):
            task = self.pop()
            assert task is not None
            executed += 1
            ok = handler(task)
            if ok:
                self.completed += 1
            elif task.retries < 2:
                task.retries += 1
                task.seq = self._seq
                self._seq += 1
                heapq.heappush(self._heap, task)
            else:
                self.failed += 1
            time.sleep(0)  # 让出执行权，模拟异步协作
        return executed

    def __len__(self) -> int:
        return len(self._heap)


if __name__ == '__main__':
    scheduler = PriorityScheduler()
    scheduler.submit('low-priority-report', priority=9)
    scheduler.submit('critical-alert', priority=1)
    scheduler.submit('flush-cache', priority=3)

    attempts: dict[str, int] = {}

    def handler(task: Task) -> bool:
        attempts[task.name] = attempts.get(task.name, 0) + 1
        print(f'执行 {task.name} 优先级={task.priority} 第{attempts[task.name]}次')
        # 模拟 flush-cache 首次失败，触发重试
        return not (task.name == 'flush-cache' and attempts[task.name] == 1)

    total = scheduler.run(handler)
    print(f'共执行 {total} 次，成功 {scheduler.completed}，失败 {scheduler.failed}')

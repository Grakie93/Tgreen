"""
Agent 任务调度与优先级队列
Auto-generated module skeleton.
"""

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

# 日期标记: 2026-12-16

@dataclass(order=True)
class Task:
    """调度任务，优先级越小越先执行。"""
    priority: int
    seq: int = field(compare=True)
    name: str = field(compare=False)
    payload: Callable[[], Any] = field(compare=False)
    created: float = field(default_factory=time.time, compare=False)

class AgentScheduler:
    """基于优先队列的 Agent 任务调度器，支持优先级、命名注册与批量执行。"""

    def __init__(self) -> None:
        self._heap: List[Task] = []
        self._counter = itertools.count()
        self._pending: Dict[str, Task] = {}

    def submit(self, name: str, func: Callable[[], Any], priority: int = 10) -> Task:
        """提交任务；priority 数值越小越先执行。重名任务会被取消。"""
        if name in self._pending:
            self.cancel(name)
        task = Task(priority=priority, seq=next(self._counter), name=name, payload=func)
        heapq.heappush(self._heap, task)
        self._pending[name] = task
        return task

    def cancel(self, name: str) -> bool:
        """取消指定名称的待执行任务。"""
        if name not in self._pending:
            return False
        self._pending.pop(name)
        self._heap = [t for t in self._heap if t.name != name]
        heapq.heapify(self._heap)
        return True

    def run_one(self) -> Optional[Tuple[str, Any]]:
        """执行一个最高优先级任务，返回 (名称, 结果)。"""
        if not self._heap:
            return None
        task = heapq.heappop(self._heap)
        self._pending.pop(task.name, None)
        return task.name, task.payload()

    def run_all(self, max_tasks: Optional[int] = None) -> List[Tuple[str, Any]]:
        """按优先级顺序执行全部任务，可限制数量。"""
        results: List[Tuple[str, Any]] = []
        while self._heap and (max_tasks is None or len(results) < max_tasks):
            item = self.run_one()
            if item is None:
                break
            results.append(item)
        return results

    def pending(self) -> List[Tuple[int, str]]:
        """返回待执行任务的 (优先级, 名称) 列表，按执行顺序排列。"""
        return sorted((t.priority, t.name) for t in self._heap)

if __name__ == '__main__':
    scheduler = AgentScheduler()
    scheduler.submit('report', lambda: '生成日报', priority=5)
    scheduler.submit('crawl', lambda: '抓取数据', priority=1)
    scheduler.submit('notify', lambda: '发送通知', priority=3)
    scheduler.submit('cleanup', lambda: '清理缓存', priority=9)
    print('待执行:', scheduler.pending())
    scheduler.cancel('cleanup')
    for name, result in scheduler.run_all():
        print(f'{name} -> {result}')

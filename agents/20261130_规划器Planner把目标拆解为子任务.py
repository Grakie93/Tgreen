"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把高层目标拆解为有序子任务。

日期标记：2026-11-30
仅依赖标准库，可独立导入运行。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Dict, List, Optional


class TaskStatus(Enum):
    """子任务状态。"""

    PENDING = "pending"
    DONE = "done"
    FAILED = "failed"


@dataclass
class Task:
    """单个子任务。deps 为依赖的前置任务 id 列表。"""

    id: int
    name: str
    deps: List[int] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING


def _default_decompose(goal: str) -> List[Task]:
    """占位拆解函数：真实场景可替换为 LLM 调用（返回 Task 列表）。"""
    steps = [s.strip() for s in goal.split("->") if s.strip()]
    return [Task(id=i, name=step, deps=[] if i == 0 else [i - 1])
            for i, step in enumerate(steps)]


class Planner:
    """把目标拆解为有依赖关系的子任务，并支持按序执行与状态追踪。"""

    def __init__(self, decompose: Optional[Callable[[str], List[Task]]] = None) -> None:
        # 拆解函数可由外部注入（如基于 LLM 的实现）
        self._decompose = decompose or _default_decompose
        self.tasks: List[Task] = []

    def plan(self, goal: str) -> List[Task]:
        """将目标拆解为子任务列表并保存。"""
        self.tasks = self._decompose(goal)
        return self.tasks

    def topo_order(self) -> List[Task]:
        """返回满足依赖的拓扑序；存在环时抛出 ValueError。"""
        index: Dict[int, Task] = {t.id: t for t in self.tasks}
        resolved: List[Task] = []
        seen: set[int] = set()
        while len(resolved) < len(index):
            progress = False
            for task in self.tasks:
                if task.id in seen:
                    continue
                if all(d in seen for d in task.deps):
                    seen.add(task.id)
                    resolved.append(index[task.id])
                    progress = True
            if not progress:
                raise ValueError("任务依赖存在环或引用了不存在的任务")
        return resolved

    def execute(self, runner: Callable[[Task], bool]) -> List[Task]:
        """按拓扑序执行子任务；runner 返回 False 视为失败并中断后续依赖。"""
        for task in self.topo_order():
            if any(index.status is TaskStatus.FAILED for index in self._deps_of(task)):
                task.status = TaskStatus.FAILED
                continue
            task.status = TaskStatus.DONE if runner(task) else TaskStatus.FAILED
        return self.tasks

    def _deps_of(self, task: Task) -> List[Task]:
        index = {t.id: t for t in self.tasks}
        return [index[d] for d in task.deps if d in index]


if __name__ == "__main__":
    planner = Planner()
    goal = "收集需求 -> 设计方案 -> 实现代码 -> 运行测试"
    planner.plan(goal)

    def demo_runner(task: Task) -> bool:
        print(f"[执行] {task.id}: {task.name}")
        return True

    planner.execute(demo_runner)
    for t in planner.tasks:
        print(f"{t.id} {t.name:<10} -> {t.status.value}")

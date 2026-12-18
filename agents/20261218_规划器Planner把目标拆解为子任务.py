"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

# 2026-12-18
"""Planner: 将目标拆解为带依赖关系的子任务，并给出可执行顺序。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Task:
    """一个子任务节点。"""
    id: str
    goal: str
    deps: List[str] = field(default_factory=list)


class Planner:
    """把高层目标拆解为子任务，按依赖拓扑排序输出执行计划。

    - 子任务由可替换的 decompose 函数生成（默认按分句规则拆分）。
    - 支持环检测，存在循环依赖时抛出 ValueError。
    """

    def __init__(self, decompose=None) -> None:
        self._decompose = decompose or self._default_decompose

    @staticmethod
    def _default_decompose(goal: str) -> List[Task]:
        """默认拆解：按 '；' 或 ';' 切分目标，生成线性依赖链。"""
        parts = [p.strip() for p in goal.replace("；", ";").split(";") if p.strip()]
        tasks: List[Task] = []
        prev: Optional[str] = None
        for i, part in enumerate(parts, 1):
            tid = f"t{i}"
            tasks.append(Task(id=tid, goal=part, deps=[prev] if prev else []))
            prev = tid
        return tasks

    def plan(self, goal: str) -> List[Task]:
        """拆解目标并返回拓扑排序后的子任务列表。"""
        tasks = self._decompose(goal)
        return self._toposort(tasks)

    @staticmethod
    def _toposort(tasks: List[Task]) -> List[Task]:
        """Kahn 拓扑排序；有环时抛出 ValueError。"""
        by_id: Dict[str, Task] = {t.id: t for t in tasks}
        indeg: Dict[str, int] = {t.id: 0 for t in tasks}
        children: Dict[str, List[str]] = {t.id: [] for t in tasks}
        for t in tasks:
            for d in t.deps:
                if d in by_id:
                    indeg[t.id] += 1
                    children[d].append(t.id)
        ready = [tid for tid, n in indeg.items() if n == 0]
        ordered: List[Task] = []
        while ready:
            tid = ready.pop(0)
            ordered.append(by_id[tid])
            for c in children[tid]:
                indeg[c] -= 1
                if indeg[c] == 0:
                    ready.append(c)
        if len(ordered) != len(tasks):
            raise ValueError("任务依赖存在环，无法生成计划")
        return ordered


if __name__ == "__main__":
    planner = Planner()
    for task in planner.plan("收集需求；设计接口；实现模块；编写测试"):
        print(f"{task.id}: {task.goal} (deps={task.deps})")

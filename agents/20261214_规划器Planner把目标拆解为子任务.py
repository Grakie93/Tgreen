"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务（2026-12-14）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Optional


@dataclass
class Task:
    """子任务节点。"""

    name: str
    deps: List[str] = field(default_factory=list)
    done: bool = False

    def __repr__(self) -> str:
        return f"Task({self.name!r}, deps={self.deps})"


class Planner:
    """将高层目标拆解为可执行子任务，并支持依赖校验与拓扑排序。

    decompose 通过 LLM 拆解函数生成任务列表；若未提供，则使用默认规则。
    """

    def __init__(self, llm_decompose: Optional[Callable[[str], List[Task]]] = None) -> None:
        self._llm = llm_decompose
        self.tasks: List[Task] = []

    def decompose(self, goal: str) -> List[Task]:
        """把目标拆解为子任务列表。"""
        if self._llm is not None:
            self.tasks = list(self._llm(goal))
        else:
            self.tasks = self._rule_based(goal)
        self._validate()
        return self.tasks

    @staticmethod
    def _rule_based(goal: str) -> List[Task]:
        """无 LLM 时的简单规则拆解：分析 -> 执行 -> 验证。"""
        steps = ["analyze", "execute", "verify"]
        tasks = [Task(name=f"{goal}:{s}", deps=[]) for s in steps]
        for i in range(1, len(tasks)):
            tasks[i].deps = [tasks[i - 1].name]
        return tasks

    def _validate(self) -> None:
        names = {t.name for t in self.tasks}
        for t in self.tasks:
            missing = [d for d in t.deps if d not in names]
            if missing:
                raise ValueError(f"任务 {t.name} 依赖不存在: {missing}")

    def order(self) -> List[Task]:
        """按依赖关系返回拓扑序（Kahn 算法）。"""
        indeg = {t.name: len(t.deps) for t in self.tasks}
        children: dict[str, List[str]] = {t.name: [] for t in self.tasks}
        for t in self.tasks:
            for d in t.deps:
                children[d].append(t.name)
        ready = [n for n, v in indeg.items() if v == 0]
        result: List[str] = []
        while ready:
            n = ready.pop(0)
            result.append(n)
            for c in children[n]:
                indeg[c] -= 1
                if indeg[c] == 0:
                    ready.append(c)
        if len(result) != len(self.tasks):
            raise ValueError("任务依赖存在环，无法排序")
        by_name = {t.name: t for t in self.tasks}
        return [by_name[n] for n in result]

    def mark_done(self, name: str) -> None:
        """标记任务完成。"""
        for t in self.tasks:
            if t.name == name:
                t.done = True
                return
        raise KeyError(name)

    def next_task(self) -> Optional[Task]:
        """返回第一个依赖已完成但自身未完成的任务。"""
        by_name = {t.name: t for t in self.tasks}
        for t in self.order():
            if not t.done and all(by_name[d].done for d in t.deps):
                return t
        return None


def _fake_llm(goal: str) -> List[Task]:
    """占位 LLM 调用：模拟模型返回的子任务。"""
    return [
        Task("collect_requirements"),
        Task("design", deps=["collect_requirements"]),
        Task("implement", deps=["design"]),
        Task("test", deps=["implement"]),
    ]


if __name__ == "__main__":
    planner = Planner(llm_decompose=_fake_llm)
    for task in planner.decompose("构建一个待办事项应用"):
        print(task)
    print("--- 执行顺序 ---")
    for task in planner.order():
        print(task.name)
    print("下一步:", planner.next_task())
    planner.mark_done("collect_requirements")
    print("下一步:", planner.next_task())

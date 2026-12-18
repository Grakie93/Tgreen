"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务 (2026-12-19)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable


@dataclass
class SubTask:
    """一个可执行的子任务节点。"""

    id: str
    description: str
    deps: list[str] = field(default_factory=list)  # 依赖的子任务 id
    done: bool = False

    def __str__(self) -> str:
        return f"[{self.id}] {self.description} (deps={self.deps})"


class Planner:
    """把高层目标拆解为子任务，并支持拓扑排序与执行。

    拆解策略通过注入的 ``splitter`` 函数提供，函数签名:
    ``splitter(goal: str) -> list[tuple[str, str, list[str]]]``
    返回 (id, description, deps) 三元组列表，便于替换为 LLM 实现。
    """

    def __init__(self, splitter: Callable[[str], list[tuple[str, str, list[str]]]]) -> None:
        self._splitter = splitter
        self._tasks: dict[str, SubTask] = {}

    def plan(self, goal: str) -> list[SubTask]:
        """拆解目标为子任务并返回拓扑序列表。"""
        self._tasks = {
            tid: SubTask(tid, desc, list(deps))
            for tid, desc, deps in self._splitter(goal)
        }
        return self.topological_order()

    def topological_order(self) -> list[SubTask]:
        """按依赖关系返回拓扑序；存在环时抛出 ValueError。"""
        order: list[SubTask] = []
        visited: set[str] = set()
        visiting: set[str] = set()

        def visit(tid: str) -> None:
            if tid in visited:
                return
            if tid in visiting:
                raise ValueError(f"检测到循环依赖: {tid}")
            visiting.add(tid)
            task = self._tasks[tid]
            for dep in task.deps:
                if dep not in self._tasks:
                    raise KeyError(f"未知依赖: {dep}")
                visit(dep)
            visiting.discard(tid)
            visited.add(tid)
            order.append(task)

        for tid in self._tasks:
            visit(tid)
        return order

    def execute(self, runner: Callable[[SubTask], bool]) -> list[SubTask]:
        """按拓扑序执行子任务，runner 返回 False 时中断。"""
        executed: list[SubTask] = []
        for task in self.topological_order():
            if not runner(task):
                break
            task.done = True
            executed.append(task)
        return executed


def default_splitter(goal: str) -> list[tuple[str, str, list[str]]]:
    """占位拆解器，实际项目可替换为 LLM 调用。"""
    return [
        ("t1", f"调研: {goal}", []),
        ("t2", f"设计: {goal}", ["t1"]),
        ("t3", f"实现: {goal}", ["t2"]),
        ("t4", f"验证: {goal}", ["t3"]),
    ]


def _run_task(task: SubTask) -> bool:
    print(f"执行 {task}")
    return True


if __name__ == "__main__":
    planner = Planner(default_splitter)
    goal = "构建一个 AI Agent 框架"
    print("目标:", goal)
    done: Iterable[SubTask] = planner.execute(_run_task)
    print("已完成子任务数:", len(list(done)))

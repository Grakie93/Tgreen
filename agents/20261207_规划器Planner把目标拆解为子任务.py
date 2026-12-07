"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""Planner 模块：把目标拆解为可执行的子任务。

日期: 2026-12-07
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Task:
    """一个最小可执行子任务。"""

    name: str
    description: str
    depends_on: List[str] = field(default_factory=list)
    done: bool = False


class Planner:
    """将高层目标按规则拆解为子任务，并按依赖顺序给出执行序列。"""

    def __init__(self, llm_call: Optional[Callable[[str], str]] = None) -> None:
        """初始化规划器；llm_call 为可选 LLM 占位函数。"""
        self.llm_call = llm_call
        self.tasks: Dict[str, Task] = {}

    def add_task(self, task: Task) -> None:
        """注册一个子任务。"""
        if task.name in self.tasks:
            raise ValueError(f"重复任务: {task.name}")
        self.tasks[task.name] = task

    def decompose(self, goal: str) -> List[Task]:
        """依据目标生成子任务列表；无 LLM 时使用内置规则。"""
        if self.llm_call is not None:
            raw = self.llm_call(goal)
            for line in raw.splitlines():
                if line.strip():
                    name, _, desc = line.partition("|")
                    self.add_task(Task(name.strip(), desc.strip() or goal))
        else:
            for i, step in enumerate(("调研", "设计", "实现", "校验"), start=1):
                self.add_task(Task(f"{goal}-{step}", f"{step}阶段: {goal}",
                                   [f"{goal}-调研"] if i > 1 else []))
        return list(self.tasks.values())

    def plan(self) -> List[Task]:
        """拓扑排序生成执行顺序，检测循环依赖。"""
        order: List[Task] = []
        visited: Dict[str, int] = {}  # 0=未访问, 1=访问中, 2=已完成

        def visit(name: str) -> None:
            state = visited.get(name, 0)
            if state == 1:
                raise ValueError(f"检测到循环依赖: {name}")
            if state == 2:
                return
            visited[name] = 1
            for dep in self.tasks[name].depends_on:
                if dep not in self.tasks:
                    raise KeyError(f"缺少依赖任务: {dep}")
                visit(dep)
            visited[name] = 2
            order.append(self.tasks[name])

        for name in self.tasks:
            visit(name)
        return order

    def run(self, handler: Callable[[Task], bool]) -> List[str]:
        """按计划执行任务，返回已完成任务名列表。"""
        completed: List[str] = []
        for task in self.plan():
            if handler(task):
                task.done = True
                completed.append(task.name)
            else:
                break
        return completed


if __name__ == "__main__":
    planner = Planner()
    planner.decompose("上线搜索功能")
    print("执行计划:")
    for t in planner.plan():
        print(f" - {t.name}: {t.description} (依赖={t.depends_on})")

    done = planner.run(lambda t: print(f"执行 {t.name}") or True)
    print("已完成:", done)

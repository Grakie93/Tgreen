"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务（2026-11-30）。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, List


@dataclass
class SubTask:
    """子任务：标识、描述、依赖与状态。"""
    tid: str
    desc: str
    deps: List[str] = field(default_factory=list)
    done: bool = False


class Planner:
    """将高层目标拆解为可执行子任务，并支持拓扑推进。

    通过可注入的拆分函数（默认为启发式规则）把目标分解成子任务，
    并按依赖关系逐条执行，返回执行轨迹。
    """

    def __init__(self, splitter: Callable[[str], List[SubTask]] | None = None) -> None:
        self._splitter = splitter or self._default_split
        self.tasks: List[SubTask] = []

    @staticmethod
    def _default_split(goal: str) -> List[SubTask]:
        """启发式拆分：按分号/换行/逗号切分目标，无分隔符则单任务。"""
        parts = [p.strip() for p in re.split(r"[；;\n，,]", goal) if p.strip()]
        return [SubTask(f"t{i+1}", d) for i, d in enumerate(parts or [goal])]

    def plan(self, goal: str) -> List[SubTask]:
        """拆分目标并线性串联依赖，返回子任务列表。"""
        self.tasks = self._splitter(goal)
        for prev, cur in zip(self.tasks, self.tasks[1:]):
            cur.deps.append(prev.tid)
        return self.tasks

    def run(self, executor: Callable[[SubTask], bool]) -> List[str]:
        """按依赖顺序执行，返回成功完成的子任务描述。"""
        done: set[str] = set()
        trace: List[str] = []
        progressed = True
        while progressed:
            progressed = False
            for t in self.tasks:
                if not t.done and all(d in done for d in t.deps):
                    t.done = bool(executor(t))
                    if t.done:
                        done.add(t.tid)
                        trace.append(t.desc)
                    progressed = True
        return trace


if __name__ == "__main__":
    p = Planner()
    goal = "调研需求；设计方案；实现原型；编写测试"
    for task in p.plan(goal):
        print(f"[{task.tid}] {task.desc} <- {task.deps}")
    print("执行轨迹:", p.run(lambda t: True))

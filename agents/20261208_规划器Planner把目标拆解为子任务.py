"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务（2026-12-08）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Task:
    """单个子任务。"""
    id: int
    desc: str
    deps: List[int] = field(default_factory=list)
    done: bool = False


class Planner:
    """将高层目标拆解为有序子任务，并支持按依赖执行。

    拆解策略可通过 decompose 回调注入；默认按分号切分目标。
    """

    def __init__(self, decompose: Optional[Callable[[str], List[str]]] = None) -> None:
        self._decompose = decompose or (lambda goal: [s.strip() for s in goal.split(";") if s.strip()])
        self._tasks: List[Task] = []

    def plan(self, goal: str, deps: Optional[List[List[int]]] = None) -> List[Task]:
        """把目标拆解为子任务，返回任务列表（编号从 1 开始）。"""
        parts = self._decompose(goal)
        self._tasks = []
        for i, desc in enumerate(parts, start=1):
            dep = deps[i - 1] if deps and i - 1 < len(deps) else []
            self._tasks.append(Task(id=i, desc=desc, deps=list(dep)))
        return self._tasks

    def next_ready(self) -> Optional[Task]:
        """返回下一个依赖已满足且未完成的任务。"""
        done = {t.id for t in self._tasks if t.done}
        for t in self._tasks:
            if not t.done and all(d in done for d in t.deps):
                return t
        return None

    def run(self, worker: Callable[[Task], bool]) -> int:
        """按依赖顺序执行任务，worker 返回 True 视为成功；返回成功数。"""
        ok = 0
        while True:
            task = self.next_ready()
            if task is None:
                break
            if worker(task):
                task.done = True
                ok += 1
            else:
                break
        return ok

    def render(self) -> str:
        """输出可读的任务清单。"""
        lines = []
        for t in self._tasks:
            mark = "x" if t.done else " "
            dep = f" <- {t.deps}" if t.deps else ""
            lines.append(f"[{mark}] {t.id}. {t.desc}{dep}")
        return "\n".join(lines)


if __name__ == "__main__":
    planner = Planner()
    planner.plan("搭建环境;编写代码;运行测试", deps=[[], [1], [1, 2]])
    print("初始计划:")
    print(planner.render())

    def worker(task: Task) -> bool:
        print(f"执行: {task.desc}")
        return True

    count = planner.run(worker)
    print(f"\n完成 {count} 个任务:")
    print(planner.render())

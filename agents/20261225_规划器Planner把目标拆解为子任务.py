"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""Planner：把目标拆解为子任务（2026-12-25）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional
import re


@dataclass(frozen=True)
class SubTask:
    """一个子任务节点。"""
    id: str
    title: str
    deps: tuple[str, ...] = ()
    done: bool = False


@dataclass
class Plan:
    """目标与子任务列表。"""
    goal: str
    tasks: List[SubTask] = field(default_factory=list)

    def ready(self) -> List[SubTask]:
        """返回依赖已全部完成的待办子任务。"""
        done = {t.id for t in self.tasks if t.done}
        return [t for t in self.tasks if not t.done and all(d in done for d in t.deps)]

    def complete(self, task_id: str) -> bool:
        """标记任务完成，返回是否成功。"""
        for i, t in enumerate(self.tasks):
            if t.id == task_id:
                self.tasks[i] = SubTask(t.id, t.title, t.deps, True)
                return True
        return False

    def is_finished(self) -> bool:
        return all(t.done for t in self.tasks)


class Planner:
    """将自然语言目标拆解为带依赖关系的子任务序列。"""

    def __init__(self, llm: Optional[Callable[[str], str]] = None) -> None:
        self.llm = llm or self._default_llm

    @staticmethod
    def _default_llm(prompt: str) -> str:
        """占位 LLM：按常见句式拆分步骤，替换为真实模型调用即可。"""
        goal = prompt.replace("拆解目标：", "").strip()
        parts = [p.strip() for p in re.split(r"[；;。]|然后|接着|并且", goal) if p.strip()]
        return "\n".join(f"{{}} {p}" for p in parts)

    @staticmethod
    def _parse(raw: str) -> List[SubTask]:
        """解析 '{依赖} 标题' 行；依赖可为逗号分隔的编号。"""
        tasks: List[SubTask] = []
        for i, line in enumerate(l.strip() for l in raw.splitlines() if l.strip()):
            m = re.match(r"^\{(.*?)\}\s*(.+)$", line)
            deps = tuple(d.strip() for d in m.group(1).split(",") if d.strip()) if m else ()
            title = m.group(2).strip() if m else line
            tasks.append(SubTask(id=f"T{i + 1}", title=title, deps=deps))
        return tasks

    def make_plan(self, goal: str) -> Plan:
        """调用 LLM 拆解目标并构造计划。"""
        raw = self.llm(f"拆解目标：{goal}")
        tasks = self._parse(raw)
        for idx, t in enumerate(tasks):
            if not t.deps and idx > 0 and not tasks[idx - 1].deps:
                tasks[idx] = SubTask(t.id, t.title, (tasks[idx - 1].id,), t.done)
        return Plan(goal=goal, tasks=tasks)

    def run(self, plan: Plan, executor: Callable[[SubTask], None]) -> int:
        """拓扑顺序执行可运行任务，返回执行数量。"""
        count = 0
        while not plan.is_finished():
            ready = plan.ready()
            if not ready:
                raise RuntimeError("存在循环依赖或缺失依赖")
            task = ready[0]
            executor(task)
            plan.complete(task.id)
            count += 1
        return count


if __name__ == "__main__":
    planner = Planner()
    plan = planner.make_plan("调研需求；设计接口；编写代码；运行测试")
    for t in plan.tasks:
        print(t.id, t.title, "deps=", t.deps)
    n = planner.run(plan, lambda t: print(f"执行 {t.id}: {t.title}"))
    print(f"共执行 {n} 个子任务，完成={plan.is_finished()}")

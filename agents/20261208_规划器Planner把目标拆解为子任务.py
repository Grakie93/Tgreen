"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器 Planner：把目标拆解为子任务。

日期标记: 2026-12-08
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Subtask:
    """单个子任务，包含描述与可选依赖。"""

    name: str
    description: str
    depends_on: List[str] = field(default_factory=list)
    done: bool = False


class Planner:
    """将高层目标拆解为有序子任务的规划器。

    通过注入的 ``llm_decompose`` 函数完成拆解，若未提供则使用
    基于规则的内置拆解逻辑，保证模块可独立运行。
    """

    def __init__(
        self,
        llm_decompose: Optional[Callable[[str], List[Subtask]]] = None,
    ) -> None:
        self._llm_decompose = llm_decompose
        self.subtasks: List[Subtask] = []

    def decompose(self, goal: str) -> List[Subtask]:
        """把目标拆解为子任务列表并保存，返回该列表。"""
        if not goal or not goal.strip():
            raise ValueError("目标不能为空")
        if self._llm_decompose is not None:
            subtasks = self._llm_decompose(goal)
        else:
            subtasks = self._rule_based_decompose(goal)
        self._validate(subtasks)
        self.subtasks = subtasks
        return subtasks

    def _rule_based_decompose(self, goal: str) -> List[Subtask]:
        """无 LLM 时的兜底拆解：理解 -> 设计 -> 执行 -> 验证。"""
        steps = ["理解需求", "设计方案", "执行实现", "验证结果"]
        result: List[Subtask] = []
        prev: Optional[str] = None
        for i, step in enumerate(steps, 1):
            name = f"step_{i}"
            result.append(
                Subtask(
                    name=name,
                    description=f"{step}: {goal}",
                    depends_on=[prev] if prev else [],
                )
            )
            prev = name
        return result

    def _validate(self, subtasks: List[Subtask]) -> None:
        """校验子任务名称唯一且依赖存在。"""
        names = {s.name for s in subtasks}
        if len(names) != len(subtasks):
            raise ValueError("子任务名称必须唯一")
        for s in subtasks:
            for dep in s.depends_on:
                if dep not in names:
                    raise ValueError(f"未知依赖: {dep}")

    def execution_order(self) -> List[Subtask]:
        """按依赖关系返回拓扑排序后的执行顺序。"""
        remaining = {s.name: s for s in self.subtasks}
        ordered: List[Subtask] = []
        resolved: set[str] = set()
        while remaining:
            ready = [
                s for s in remaining.values()
                if all(d in resolved for d in s.depends_on)
            ]
            if not ready:
                raise ValueError("检测到循环依赖")
            for s in ready:
                ordered.append(s)
                resolved.add(s.name)
                del remaining[s.name]
        return ordered

    def mark_done(self, name: str) -> None:
        """标记某个子任务完成。"""
        for s in self.subtasks:
            if s.name == name:
                s.done = True
                return
        raise KeyError(f"找不到子任务: {name}")

    def progress(self) -> float:
        """返回完成进度（0.0 ~ 1.0）。"""
        if not self.subtasks:
            return 0.0
        return sum(1 for s in self.subtasks if s.done) / len(self.subtasks)


if __name__ == "__main__":
    planner = Planner()
    tasks = planner.decompose("上线一个用户登录功能")
    for t in planner.execution_order():
        print(f"[{t.name}] {t.description} 依赖={t.depends_on}")
    planner.mark_done("step_1")
    print(f"当前进度: {planner.progress():.0%}")

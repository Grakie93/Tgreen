"""
规划器 Planner：把目标拆解为子任务
Auto-generated module skeleton.
"""

"""规划器模块：把高层目标拆解为可执行的子任务。

日期标记: 2026-12-11
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class SubTask:
    """一个子任务节点。"""

    task_id: str
    description: str
    depends_on: List[str] = field(default_factory=list)
    done: bool = False


class Planner:
    """将目标拆解为子任务的规划器。

    通过注册的拆解策略（rule）匹配目标关键词，生成带依赖关系的子任务序列。
    """

    def __init__(self) -> None:
        self._rules: Dict[str, Callable[[str], List[SubTask]]] = {}

    def register(self, keyword: str, rule: Callable[[str], List[SubTask]]) -> None:
        """注册一个关键词拆解规则。"""
        self._rules[keyword] = rule

    def decompose(self, goal: str) -> List[SubTask]:
        """把目标拆解为子任务列表；无匹配规则时返回单个兜底任务。"""
        for keyword, rule in self._rules.items():
            if keyword in goal:
                return rule(goal)
        return [SubTask("t0", f"直接执行: {goal}")]

    def order(self, tasks: List[SubTask]) -> List[SubTask]:
        """按依赖关系做拓扑排序；存在环或缺失依赖时抛出 ValueError。"""
        by_id = {t.task_id: t for t in tasks}
        result: List[SubTask] = []
        visited: Dict[str, int] = {}  # 0=访问中 1=已完成

        def visit(task: SubTask) -> None:
            state = visited.get(task.task_id)
            if state == 1:
                return
            if state == 0:
                raise ValueError(f"检测到循环依赖: {task.task_id}")
            visited[task.task_id] = 0
            for dep in task.depends_on:
                if dep not in by_id:
                    raise ValueError(f"缺失依赖: {dep}")
                visit(by_id[dep])
            visited[task.task_id] = 1
            result.append(task)

        for t in tasks:
            visit(t)
        return result

    def next_task(self, tasks: List[SubTask]) -> Optional[SubTask]:
        """返回第一个依赖已全部完成的未完成任务。"""
        done_ids = {t.task_id for t in tasks if t.done}
        for t in self.order(tasks):
            if not t.done and all(d in done_ids for d in t.depends_on):
                return t
        return None


def _code_rule(goal: str) -> List[SubTask]:
    return [
        SubTask("t1", "分析需求与约束"),
        SubTask("t2", "编写实现代码", ["t1"]),
        SubTask("t3", "运行测试并修复", ["t2"]),
        SubTask("t4", "整理交付文档", ["t2"]),
    ]


if __name__ == "__main__":
    planner = Planner()
    planner.register("开发", _code_rule)
    tasks = planner.decompose("开发一个登录模块")
    ordered = planner.order(tasks)
    print("拆解顺序:", [t.task_id for t in ordered])
    task = planner.next_task(ordered)
    print("下一个任务:", task.task_id if task else None, task.description if task else "")
    ordered[0].done = True
    task = planner.next_task(ordered)
    print("完成 t1 后下一个:", task.task_id if task else None)

"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架 —— 2026-12-04。

提供一个可扩展的循环式 Agent 执行骨架：规划 -> 执行工具 -> 观察 -> 判断终止。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Step:
    """单步执行记录。"""

    thought: str
    action: Optional[str] = None
    observation: str = ""


@dataclass
class AgentLoop:
    """Agent 主循环。

    通过可插拔的 planner / executor 实现决策与工具调用，
    每轮记录 Step，直到 planner 返回终止信号或达到最大轮数。

    Attributes:
        planner: 输入历史步骤，返回 (thought, action 或 None, done)。
        executor: 输入 action 名称，返回字符串观察。
        max_steps: 最大循环轮数。
        history: 累积的执行步骤。
    """

    planner: Callable[[List[Step]], "tuple[str, Optional[str], bool]"]
    executor: Callable[[str], str]
    max_steps: int = 5
    history: List[Step] = field(default_factory=list)

    def run(self, task: str) -> str:
        """执行任务循环，返回最终观察字符串。"""
        self.history.append(Step(thought=f"任务: {task}"))
        for _ in range(self.max_steps):
            thought, action, done = self.planner(self.history)
            if done or action is None:
                self.history.append(Step(thought=thought, observation="结束"))
                return thought
            observation = self.executor(action)
            self.history.append(Step(thought=thought, action=action, observation=observation))
        return "达到最大轮数"


def _demo_planner(history: List[Step]) -> "tuple[str, Optional[str], bool]":
    """示例规划器：依次调用 echo 与 sum 工具，然后结束。"""
    actions = ["echo", "sum"]
    done_count = sum(1 for s in history if s.action)
    if done_count < len(actions):
        return f"需要调用 {actions[done_count]}", actions[done_count], False
    return "任务完成", None, True


def _demo_executor(action: str) -> str:
    """示例工具执行器。"""
    tools: Dict[str, Callable[[], str]] = {
        "echo": lambda: "hello from echo",
        "sum": lambda: "sum = 42",
    }
    return tools.get(action, lambda: "unknown tool")()


if __name__ == "__main__":
    loop = AgentLoop(planner=_demo_planner, executor=_demo_executor, max_steps=5)
    result = loop.run("演示 Agent Loop")
    print("最终结果:", result)
    for i, step in enumerate(loop.history):
        print(f"[{i}] thought={step.thought!r} action={step.action} obs={step.observation!r}")

"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环智能体骨架。

日期标记: 2026-12-17
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List

Thought = str
Action = str | None
Observation = str


@dataclass
class Step:
    """记录一次循环中的推理与行动结果。"""

    thought: Thought
    action: Action
    observation: Observation


Tool = Callable[[str], str]


def llm_think(question: str, history: List[Step]) -> tuple[str, Action]:
    """占位 LLM 推理：返回 (thought, action)。action 为 None 表示可结束。"""
    if history:
        return ("已获得答案，准备结束。", None)
    return ("需要调用工具查询。", "search")


class ReActAgent:
    """基于 ReAct 范式的推理-行动循环智能体。

    每轮先由 LLM 产出思考与行动，再执行工具得到观察，
    直到给出最终答案或达到最大步数。
    """

    def __init__(self, tools: Dict[str, Tool], max_steps: int = 5,
                 think: Callable[[str, List[Step]], tuple[str, Action]] = llm_think) -> None:
        self.tools = tools
        self.max_steps = max_steps
        self.think = think
        self.history: List[Step] = []

    def _run_tool(self, action: str, arg: str) -> str:
        """执行工具，缺少工具或异常时返回错误文本。"""
        tool = self.tools.get(action)
        if tool is None:
            return f"error: unknown tool {action}"
        try:
            return tool(arg)
        except Exception as exc:  # noqa: BLE001
            return f"error: {exc}"

    def run(self, question: str) -> str:
        """运行完整循环，返回最终答案或终止原因。"""
        self.history.clear()
        for _ in range(self.max_steps):
            thought, action = self.think(question, self.history)
            if action is None:
                self.history.append(Step(thought, None, ""))
                return thought
            observation = self._run_tool(action, question)
            self.history.append(Step(thought, action, observation))
        return f"达到最大步数 {self.max_steps}，未得出结论"


if __name__ == "__main__":
    def search_tool(q: str) -> str:
        return f"搜索结果: 关于「{q}」的资料"

    agent = ReActAgent(tools={"search": search_tool}, max_steps=3)
    print("最终答案:", agent.run("ReAct 是什么"))
    for i, s in enumerate(agent.history, 1):
        print(f"[{i}] thought={s.thought!r} action={s.action!r} obs={s.observation!r}")

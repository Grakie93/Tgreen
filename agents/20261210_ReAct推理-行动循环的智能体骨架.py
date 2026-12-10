"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环智能体骨架 (2026-12-10)。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable


def llm_call(prompt: str) -> str:
    """占位 LLM 调用接口，真实实现中替换为模型请求。"""
    return ""


@dataclass
class Step:
    """单步记录：推理文本与动作。"""
    thought: str
    action: str | None = None
    observation: str | None = None


class ReActAgent:
    """ReAct 智能体：交替进行 Thought/Action 推理与工具调用，直至给出 Final Answer。"""

    def __init__(
        self,
        tools: dict[str, Callable[[str], str]],
        max_steps: int = 5,
        llm: Callable[[str], str] = llm_call,
    ) -> None:
        self.tools = tools
        self.max_steps = max_steps
        self.llm = llm
        self.history: list[Step] = []

    def _parse(self, text: str) -> tuple[str, str | None, str | None, str | None]:
        """从模型输出中解析 Thought / Action / Action Input / Final Answer。"""
        def grab(tag: str) -> str | None:
            m = re.search(rf"{tag}\s*:\s*(.+)", text, re.IGNORECASE)
            return m.group(1).strip() if m else None
        return (
            grab("Thought") or "",
            grab("Action"),
            grab("Action Input"),
            grab("Final Answer"),
        )

    def _prompt(self, question: str) -> str:
        """构造包含历史与工具清单的提示词。"""
        tool_desc = "\n".join(f"- {k}: {v.__doc__ or ''}" for k, v in self.tools.items())
        trace = "\n".join(
            f"Thought: {s.thought}\nAction: {s.action}\nObservation: {s.observation}"
            for s in self.history
        )
        return (
            f"可用工具:\n{tool_desc}\n问题: {question}\n{trace}\n"
            "请按 Thought/Action/Action Input 或 Thought/Final Answer 格式作答。"
        )

    def run(self, question: str) -> str:
        """执行 ReAct 循环，返回最终答案。"""
        for _ in range(self.max_steps):
            thought, action, action_input, final = self._parse(self.llm(self._prompt(question)))
            if final:
                self.history.append(Step(thought=thought))
                return final
            if action and action in self.tools and action_input is not None:
                try:
                    observation = self.tools[action](action_input)
                except Exception as exc:  # 工具异常不中断循环
                    observation = f"工具错误: {exc}"
                self.history.append(Step(thought, action, observation))
            else:
                self.history.append(Step(thought, action, "动作无效或工具不存在"))
        return "达到最大步数，未能得出结论。"


if __name__ == "__main__":
    def calc(expr: str) -> str:
        """计算简单算术表达式。"""
        return str(eval(expr, {"__builtins__": {}}, {}))

    def fake_llm(prompt: str) -> str:
        """演示用假模型：先算 2+3，再给最终答案。"""
        if "Observation:" not in prompt:
            return "Thought: 需要计算\nAction: calc\nAction Input: 2+3"
        return "Thought: 已得到结果\nFinal Answer: 结果是 5"

    agent = ReActAgent(tools={"calc": calc}, llm=fake_llm)
    print(agent.run("2+3 等于多少？"))
    for i, step in enumerate(agent.history, 1):
        print(f"{i}. {step}")

"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环智能体骨架 (2026-12-17)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass
class Step:
    """单步记录：包含思考文本、行动名与行动观察结果。"""
    thought: str
    action: Optional[str] = None
    action_input: Any = None
    observation: Optional[str] = None


def placeholder_llm(prompt: str) -> str:
    """LLM 调用占位函数，真实项目中替换为模型接口。

    返回格式约定为 "Thought: ...\\nAction: ...\\nActionInput: ..." 或
    "Thought: ...\\nFinalAnswer: ..."。
    """
    if "FINAL" in prompt:
        return "Thought: 已有足够信息。\nFinalAnswer: 42"
    return "Thought: 需要先查询工具。\nAction: lookup\nActionInput: key"


class ReActAgent:
    """ReAct 风格智能体：交替执行推理与行动直至得出最终答案。

    属性:
        tools: 工具名到可调用对象的映射，签名 (Any) -> str。
        llm: 接收 prompt 字符串并返回文本的模型函数。
        max_steps: 最大循环步数，防止无限循环。
        history: 已完成的 Step 列表。
    """

    def __init__(self, tools: Dict[str, Callable[[Any], str]],
                 llm: Callable[[str], str] = placeholder_llm,
                 max_steps: int = 5) -> None:
        self.tools = tools
        self.llm = llm
        self.max_steps = max_steps
        self.history: List[Step] = []

    def _build_prompt(self, question: str) -> str:
        """拼接历史观察结果与当前问题，构造一次 LLM 输入。"""
        lines = [f"Question: {question}"]
        for i, step in enumerate(self.history, 1):
            lines.append(f"Step {i} Thought: {step.thought}")
            if step.action:
                lines.append(f"Step {i} Action: {step.action}")
                lines.append(f"Step {i} Observation: {step.observation}")
        return "\n".join(lines)

    def _parse(self, text: str) -> Tuple[str, Optional[str], Any, Optional[str]]:
        """解析 LLM 输出，返回 (思考, 行动名, 行动输入, 最终答案)。"""
        thought, action, action_input, final = "", None, None, None
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("Thought:"):
                thought = line[len("Thought:"):].strip()
            elif line.startswith("ActionInput:"):
                action_input = line[len("ActionInput:"):].strip()
            elif line.startswith("Action:"):
                action = line[len("Action:"):].strip()
            elif line.startswith("FinalAnswer:"):
                final = line[len("FinalAnswer:"):].strip()
        return thought, action, action_input, final

    def run(self, question: str) -> str:
        """运行推理-行动循环，返回最终答案；超步数则返回兜底文本。"""
        for _ in range(self.max_steps):
            thought, action, action_input, final = self._parse(
                self.llm(self._build_prompt(question)))
            if final is not None:
                self.history.append(Step(thought=thought))
                return final
            handler = self.tools.get(action or "")
            observation = (handler(action_input) if handler
                           else f"未知工具: {action}")
            self.history.append(Step(thought, action, action_input, observation))
        return "达到最大步数，未能得出结论。"


if __name__ == "__main__":
    agent = ReActAgent(tools={"lookup": lambda k: f"{k} values 42"})
    print(agent.run("查一下 key 对应的数值"))
    for s in agent.history:
        print(f"- {s.thought} | {s.action} -> {s.observation}")

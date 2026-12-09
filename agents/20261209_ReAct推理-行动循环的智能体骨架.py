"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环的智能体骨架。日期: 2026-12-09"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def llm_generate(prompt: str) -> str:
    """占位 LLM 调用：真实环境下替换为模型接口。"""
    return "Thought: 需要查询天气\nAction: get_weather\nAction Input: Beijing"


@dataclass
class Step:
    """单轮 ReAct 步骤记录。"""
    thought: str
    action: Optional[str] = None
    action_input: Optional[str] = None
    observation: Optional[str] = None


class ReActAgent:
    """ReAct 推理-行动循环智能体骨架。

    循环流程：Think -> Act -> Observe，直到模型给出 Final Answer
    或达到最大步数上限。工具通过 name -> callable 的字典注册。
    """

    _PATTERN = re.compile(
        r"Thought:\s*(?P<thought>.*?)\s*"
        r"(?:Action:\s*(?P<action>.*?)\s*Action Input:\s*(?P<action_input>.*?)\s*)?"
        r"(?:Final Answer:\s*(?P<final>.*))?$",
        re.S,
    )

    def __init__(
        self,
        llm: Callable[[str], str] = llm_generate,
        tools: Optional[Dict[str, Callable[[str], str]]] = None,
        max_steps: int = 5,
    ) -> None:
        self.llm = llm
        self.tools: Dict[str, Callable[[str], str]] = tools or {}
        self.max_steps = max_steps
        self.steps: List[Step] = []

    def _build_prompt(self, question: str, scratchpad: str) -> str:
        """构造包含历史观察的提示词。"""
        tool_desc = "\n".join(f"- {n}" for n in self.tools) or "- (无可用工具)"
        return (
            f"可用工具:\n{tool_desc}\n\n"
            f"问题: {question}\n\n{scratchpad}\n"
            "请输出 Thought/Action/Action Input 或 Final Answer。"
        )

    def _parse(self, text: str) -> Step:
        """解析模型输出为 Step。"""
        m = self._PATTERN.search(text.strip())
        if not m:
            return Step(thought=text.strip())
        thought = m.group("thought") or ""
        action = (m.group("action") or "").strip() or None
        action_input = (m.group("action_input") or "").strip() or None
        final = (m.group("final") or "").strip() or None
        if final is not None:
            return Step(thought=thought, observation=f"FINAL:{final}")
        return Step(thought=thought, action=action, action_input=action_input)

    def _dispatch(self, name: str, arg: str) -> str:
        """执行工具调用，返回观察结果。"""
        fn = self.tools.get(name)
        if fn is None:
            return f"错误: 未知工具 {name}"
        try:
            return str(fn(arg))
        except Exception as exc:  # noqa: BLE001
            return f"工具异常: {exc}"

    def run(self, question: str) -> str:
        """运行 ReAct 循环并返回最终答案或兜底文本。"""
        self.steps.clear()
        scratchpad = ""
        for _ in range(self.max_steps):
            raw = self.llm(self._build_prompt(question, scratchpad))
            step = self._parse(raw)
            if step.observation and step.observation.startswith("FINAL:"):
                self.steps.append(step)
                return step.observation[len("FINAL:"):]
            if step.action:
                step.observation = self._dispatch(step.action, step.action_input or "")
                scratchpad += (
                    f"Thought: {step.thought}\n"
                    f"Action: {step.action}\n"
                    f"Action Input: {step.action_input}\n"
                    f"Observation: {step.observation}\n"
                )
            else:
                scratchpad += f"Thought: {step.thought}\n"
            self.steps.append(step)
        return "达到最大步数，未能得出最终答案。"


if __name__ == "__main__":
    def get_weather(city: str) -> str:
        """演示用天气工具。"""
        return f"{city} 今天晴，22℃"

    agent = ReActAgent(tools={"get_weather": get_weather})
    answer = agent.run("北京天气如何？")
    print("答案:", answer)
    for i, s in enumerate(agent.steps, 1):
        print(f"[{i}] thought={s.thought!r} action={s.action} obs={s.observation!r}")

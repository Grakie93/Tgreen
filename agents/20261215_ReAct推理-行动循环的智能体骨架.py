"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct reasoning-action loop agent skeleton. 2026-12-15"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

@dataclass
class Step:
    thought: str
    action: Optional[str]
    action_input: Optional[str]
    observation: str = ""

def _llm(prompt: str) -> str:
    """Placeholder LLM call; replace with a real model client."""
    return "Thought: need info\nAction: echo\nAction Input: hello"

def _default_tools() -> Dict[str, Callable[[str], str]]:
    return {"echo": lambda x: f"echoed:{x}"}

class ReActAgent:
    """Heuristic ReAct agent: Thought -> Action -> Observation loop."""

    def __init__(self, llm: Callable[[str], str], tools: Optional[Dict[str, Callable[[str], str]]] = None, max_steps: int = 5) -> None:
        self.llm = llm
        self.tools = tools if tools is not None else _default_tools()
        self.max_steps = max_steps
        self.history: List[Step] = []

    def _build_prompt(self, question: str) -> str:
        lines = [f"Question: {question}"]
        for s in self.history:
            lines.append(f"Thought: {s.thought}\nAction: {s.action}\nAction Input: {s.action_input}\nObservation: {s.observation}")
        return "\n".join(lines)

    @staticmethod
    def _parse(text: str) -> Tuple[str, Optional[str], Optional[str]]:
        thought, action, arg = "", None, None
        for line in text.splitlines():
            k, _, v = line.partition(":")
            v = v.strip()
            if k.strip().lower() == "thought":
                thought = v
            elif k.strip().lower() == "action":
                action = v
            elif k.strip().lower() == "action input":
                arg = v
        return thought, action, arg

    def run(self, question: str) -> str:
        """Run the loop until a final answer or max_steps is reached."""
        for _ in range(self.max_steps):
            thought, action, arg = self._parse(self.llm(self._build_prompt(question)))
            if not action or action.lower() == "final answer":
                return arg or thought
            fn = self.tools.get(action)
            obs = fn(arg or "") if fn else f"unknown tool: {action}"
            self.history.append(Step(thought, action, arg, obs))
        return "max steps reached"

if __name__ == "__main__":
    agent = ReActAgent(llm=_llm, tools={"echo": lambda x: f"echoed:{x}"}, max_steps=3)
    print(agent.run("Say hello via echo tool"))

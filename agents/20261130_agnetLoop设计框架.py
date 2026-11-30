"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架（2026-11-30）。"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def llm_call(prompt: str, history: List[Dict[str, str]]) -> str:
    """占位 LLM 调用，返回 JSON 字符串指令。"""
    return json.dumps({"type": "final", "content": f"echo: {prompt}"})


@dataclass
class Step:
    """单次循环的观测记录。"""
    index: int
    thought: str
    action: Optional[str] = None
    observation: Optional[str] = None


@dataclass
class AgentLoop:
    """Agent Loop 设计框架：思考-行动-观测的循环调度器。

    通过可注入的 LLM 与工具表，执行有限步数的推理循环，
    并保留每一步的观测轨迹，便于调试与评测。
    """

    tools: Dict[str, Callable[[str], str]] = field(default_factory=dict)
    max_steps: int = 5
    llm: Callable[[str, List[Dict[str, str]]], str] = llm_call
    trace: List[Step] = field(default_factory=list)

    def register(self, name: str, fn: Callable[[str], str]) -> None:
        """注册一个工具函数。"""
        self.tools[name] = fn

    def _parse(self, raw: str) -> Dict[str, Any]:
        """解析 LLM 返回的 JSON 指令，失败则视为最终答案。"""
        try:
            data = json.loads(raw)
            if isinstance(data, dict) and "type" in data:
                return data
        except json.JSONDecodeError:
            pass
        return {"type": "final", "content": raw}

    def run(self, task: str) -> str:
        """执行循环，返回最终答案。"""
        self.trace.clear()
        history: List[Dict[str, str]] = [{"role": "user", "content": task}]
        for i in range(self.max_steps):
            raw = self.llm(task, history)
            cmd = self._parse(raw)
            step = Step(index=i, thought=cmd.get("thought", ""))
            if cmd["type"] == "final":
                self.trace.append(step)
                return str(cmd.get("content", ""))
            action = cmd.get("action", "")
            arg = str(cmd.get("input", ""))
            fn = self.tools.get(action)
            obs = fn(arg) if fn else f"[unknown tool: {action}]"
            step.action, step.observation = action, obs
            self.trace.append(step)
            history.append({"role": "assistant", "content": raw})
            history.append({"role": "tool", "content": obs})
        return "[max steps reached]"


if __name__ == '__main__':
    loop = AgentLoop()
    loop.register("upper", str.upper)
    print(loop.run("hello world"))
    for s in loop.trace:
        print(s.index, s.action, s.observation)

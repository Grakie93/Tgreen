"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架，日期 2026-12-14。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Protocol


class LLM(Protocol):
    """LLM 调用协议，实际项目可替换为真实实现。"""

    def __call__(self, messages: list[dict[str, str]]) -> str: ...


@dataclass
class Step:
    """单次循环产生的步骤记录。"""

    index: int
    thought: str
    action: str | None = None


@dataclass
class AgentLoop:
    """Agent 主循环：Thought -> Action -> Observation 迭代直至结束。

    通过 `llm` 获取思考/动作输出，通过 `tools` 注册工具函数，
    当模型输出以 `DONE:` 开头时终止循环。
    """

    llm: LLM
    tools: dict[str, Callable[[str], str]] = field(default_factory=dict)
    max_steps: int = 5
    history: list[Step] = field(default_factory=list)

    def register(self, name: str, fn: Callable[[str], str]) -> None:
        """注册一个可被循环调用的工具。"""
        self.tools[name] = fn

    def run(self, goal: str) -> str:
        """执行循环并返回最终答案。"""
        messages: list[dict[str, str]] = [
            {"role": "system", "content": "你是工具调用代理，输出 ACTION:<工具> <参数> 或 DONE:<答案>"},
            {"role": "user", "content": goal},
        ]
        for i in range(self.max_steps):
            raw = self.llm(messages).strip()
            thought, action = raw, None
            if raw.startswith("ACTION:"):
                body = raw[len("ACTION:"):].strip()
                name, _, arg = body.partition(" ")
                action = f"{name}({arg})"
                obs = self.tools[name](arg) if name in self.tools else f"未知工具: {name}"
                messages.append({"role": "assistant", "content": raw})
                messages.append({"role": "tool", "content": obs})
            elif raw.startswith("DONE:"):
                self.history.append(Step(i, raw))
                return raw[len("DONE:"):].strip()
            else:
                messages.append({"role": "assistant", "content": raw})
                messages.append({"role": "user", "content": "请使用 ACTION: 或 DONE: 前缀回复"})
            self.history.append(Step(i, thought, action))
        return "达到最大步数，未能完成。"


if __name__ == "__main__":
    scripted = iter([
        "ACTION: calc 2+3",
        "DONE: 结果是 5",
    ])
    loop = AgentLoop(llm=lambda _msgs: next(scripted))
    loop.register("calc", lambda expr: str(eval(expr)))
    print(loop.run("计算 2+3"))
    for step in loop.history:
        print(step)

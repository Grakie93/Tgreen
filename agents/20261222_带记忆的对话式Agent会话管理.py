"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块。日期标记: 2026-12-22。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

CallLLM = Callable[[List[Dict[str, str]]], str]


def fake_llm(messages: List[Dict[str, str]]) -> str:
    """占位 LLM 调用：把最后一条用户消息回显，便于本地演示。"""
    last = messages[-1]["content"] if messages else ""
    return f"[agent] 收到: {last}"


@dataclass
class Turn:
    """单条对话记录。"""
    role: str
    content: str


@dataclass
class Memory:
    """会话记忆：保存消息历史与关键事实摘要。"""
    turns: List[Turn] = field(default_factory=list)
    facts: Dict[str, str] = field(default_factory=dict)
    max_turns: int = 20

    def add(self, role: str, content: str) -> None:
        """追加一条消息，超出窗口上限时丢弃最早的记录。"""
        self.turns.append(Turn(role, content))
        if len(self.turns) > self.max_turns:
            del self.turns[: len(self.turns) - self.max_turns]

    def remember(self, key: str, value: str) -> None:
        """写入一条长期事实。"""
        self.facts[key] = value

    def render(self) -> List[Dict[str, str]]:
        """渲染为 LLM 可用的消息列表，前置事实摘要。"""
        msgs: List[Dict[str, str]] = []
        if self.facts:
            summary = "; ".join(f"{k}={v}" for k, v in self.facts.items())
            msgs.append({"role": "system", "content": f"已知事实: {summary}"})
        msgs.extend({"role": t.role, "content": t.content} for t in self.turns)
        return msgs


class SessionAgent:
    """带记忆的对话式 Agent 会话，封装状态存取与轮次推进。"""

    def __init__(self, llm: Optional[CallLLM] = None, max_turns: int = 20) -> None:
        self.llm: CallLLM = llm or fake_llm
        self.memory = Memory(max_turns=max_turns)

    def remember(self, key: str, value: str) -> None:
        """让 Agent 记住一条关键事实。"""
        self.memory.remember(key, value)

    def chat(self, user_input: str) -> str:
        """处理一轮用户输入：写入记忆、调用模型、回写回复。"""
        self.memory.add("user", user_input)
        reply = self.llm(self.memory.render())
        self.memory.add("assistant", reply)
        return reply

    def history(self) -> List[Turn]:
        """返回当前会话的历史记录副本。"""
        return list(self.memory.turns)


if __name__ == "__main__":
    agent = SessionAgent(max_turns=6)
    agent.remember("user_name", "小明")
    for q in ["你好，我叫小明", "我今天想学 Python", "刚才我说了什么？"]:
        print(f"用户: {q}")
        print(f"模型: {agent.chat(q)}\n")
    print("历史条数:", len(agent.history()))

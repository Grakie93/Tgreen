"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块。

日期标记: 2026-12-10
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(messages: List[Dict[str, str]]) -> str:
    """LLM 调用占位函数，返回模拟回复。"""
    return f"[LLM] 收到 {len(messages)} 条消息，最后一条: {messages[-1]['content']}"


@dataclass
class Message:
    """单条对话消息。"""

    role: str
    content: str


@dataclass
class Session:
    """一个对话会话，持有短期窗口记忆与长期摘要。"""

    session_id: str
    window_size: int = 6
    messages: List[Message] = field(default_factory=list)
    summary: str = ""

    def add(self, role: str, content: str) -> None:
        """追加一条消息，超出窗口时压缩为摘要。"""
        self.messages.append(Message(role, content))
        if len(self.messages) > self.window_size:
            self._compress()

    def _compress(self) -> None:
        """将最早的消息折叠进摘要，保留窗口大小。"""
        overflow = self.messages[: -self.window_size]
        self.summary = (self.summary + " " + " ".join(m.content for m in overflow)).strip()
        self.messages = self.messages[-self.window_size:]

    def context(self) -> List[Dict[str, str]]:
        """构造发送给 LLM 的上下文字典列表。"""
        ctx: List[Dict[str, str]] = []
        if self.summary:
            ctx.append({"role": "system", "content": f"历史摘要: {self.summary}"})
        ctx.extend({"role": m.role, "content": m.content} for m in self.messages)
        return ctx


class SessionManager:
    """管理多个会话的生命周期与记忆。"""

    def __init__(self, llm: Callable[[List[Dict[str, str]]], str] = call_llm) -> None:
        self._sessions: Dict[str, Session] = {}
        self._llm = llm

    def get(self, session_id: str) -> Session:
        """获取或创建会话。"""
        if session_id not in self._sessions:
            self._sessions[session_id] = Session(session_id)
        return self._sessions[session_id]

    def chat(self, session_id: str, user_input: str) -> str:
        """处理一轮用户输入，返回 Agent 回复。"""
        session = self.get(session_id)
        session.add("user", user_input)
        reply = self._llm(session.context())
        session.add("assistant", reply)
        return reply

    def reset(self, session_id: str) -> None:
        """清空指定会话记忆。"""
        self._sessions.pop(session_id, None)


if __name__ == "__main__":
    manager = SessionManager()
    for text in ["你好", "帮我记住我的名字叫小明", "我叫什么？"]:
        print("用户:", text)
        print("Agent:", manager.chat("demo", text))
    print("摘要:", manager.get("demo").summary)

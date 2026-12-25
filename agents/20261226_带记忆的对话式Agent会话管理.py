"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块 (2026-12-26)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class Message:
    """单条对话消息。"""
    role: str  # user / assistant / system
    content: str


@dataclass
class Session:
    """一次会话的状态：消息历史 + 摘要记忆 + 元数据。"""
    session_id: str
    history: List[Message] = field(default_factory=list)
    memory: Dict[str, str] = field(default_factory=dict)
    max_history: int = 20

    def append(self, role: str, content: str) -> None:
        """追加消息，超出上限时裁剪最旧的非系统消息。"""
        self.history.append(Message(role, content))
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]

    def context(self, n: int = 8) -> List[Message]:
        """返回最近 n 条消息作为上下文。"""
        return self.history[-n:]


class SessionAgent:
    """管理多个会话的对话式 Agent，支持记忆注入与调用 LLM 占位函数。"""

    def __init__(self, llm: Callable[[List[Message], str], str]) -> None:
        self._llm = llm
        self._sessions: Dict[str, Session] = {}

    def get_session(self, session_id: str) -> Session:
        """获取或创建会话。"""
        if session_id not in self._sessions:
            self._sessions[session_id] = Session(session_id)
        return self._sessions[session_id]

    def remember(self, session_id: str, key: str, value: str) -> None:
        """写入一条长期记忆。"""
        self.get_session(session_id).memory[key] = value

    def chat(self, session_id: str, user_input: str) -> str:
        """处理一轮对话：记录输入、组装记忆、调用模型、记录输出。"""
        session = self.get_session(session_id)
        session.append("user", user_input)
        memory_text = "; ".join(f"{k}={v}" for k, v in session.memory.items())
        reply = self._llm(session.context(), memory_text)
        session.append("assistant", reply)
        return reply

    def close(self, session_id: str) -> Optional[Session]:
        """结束会话并返回其最终状态。"""
        return self._sessions.pop(session_id, None)


def _mock_llm(context: List[Message], memory: str) -> str:
    """占位 LLM：回显最近用户消息与记忆摘要。"""
    last = context[-1].content if context else ""
    return f"[mock] 收到『{last}』｜记忆: {memory or '无'}"


if __name__ == "__main__":
    agent = SessionAgent(_mock_llm)
    agent.remember("s1", "用户名", "小明")
    print(agent.chat("s1", "你好，我是小明"))
    print(agent.chat("s1", "我叫什么？"))
    final = agent.close("s1")
    assert final is not None
    print("会话结束，消息数:", len(final.history))

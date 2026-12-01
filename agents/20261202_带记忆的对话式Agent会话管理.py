"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块。日期: 2026-12-02"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


def call_llm(messages: List[Dict[str, str]]) -> str:
    """占位 LLM 调用，返回最后一条用户消息的回应。"""
    last = messages[-1]["content"] if messages else ""
    return f"[echo] {last}"


@dataclass
class Turn:
    """单轮对话记录。"""
    role: str
    content: str


@dataclass
class Session:
    """带短期记忆的会话，管理多轮对话并维护摘要记忆。"""
    session_id: str
    max_turns: int = 6
    summarizer: Optional[Callable[[List[Turn]], str]] = None
    history: List[Turn] = field(default_factory=list)
    summary: str = ""

    def add(self, role: str, content: str) -> None:
        """追加一轮对话，超出上限时压缩为摘要记忆。"""
        self.history.append(Turn(role, content))
        if len(self.history) > self.max_turns:
            self._compact()

    def _compact(self) -> None:
        """把最旧的对话折叠进摘要，保留最近 max_turns 轮。"""
        overflow = self.history[:-self.max_turns]
        if not overflow:
            return
        text = self.summarizer(overflow) if self.summarizer else self._default_summary(overflow)
        self.summary = f"{self.summary} {text}".strip()
        self.history = self.history[-self.max_turns:]

    @staticmethod
    def _default_summary(turns: List[Turn]) -> str:
        return "; ".join(f"{t.role}:{t.content[:20]}" for t in turns)

    def build_context(self) -> List[Dict[str, str]]:
        """组装发给 LLM 的消息上下文（摘要 + 最近对话）。"""
        msgs: List[Dict[str, str]] = []
        if self.summary:
            msgs.append({"role": "system", "content": f"历史摘要: {self.summary}"})
        msgs.extend({"role": t.role, "content": t.content} for t in self.history)
        return msgs

    def chat(self, user_input: str) -> str:
        """处理一次用户输入并返回 Agent 回复。"""
        self.add("user", user_input)
        reply = call_llm(self.build_context())
        self.add("assistant", reply)
        return reply


class SessionManager:
    """管理多个会话的生命周期。"""

    def __init__(self, max_turns: int = 6) -> None:
        self.max_turns = max_turns
        self._sessions: Dict[str, Session] = {}

    def get(self, session_id: str) -> Session:
        """获取或创建会话。"""
        if session_id not in self._sessions:
            self._sessions[session_id] = Session(session_id, self.max_turns)
        return self._sessions[session_id]

    def drop(self, session_id: str) -> None:
        """删除会话。"""
        self._sessions.pop(session_id, None)

    def ask(self, session_id: str, user_input: str) -> str:
        """在指定会话中对话。"""
        return self.get(session_id).chat(user_input)


if __name__ == "__main__":
    mgr = SessionManager(max_turns=2)
    for q in ["你好", "帮我记一个待办", "刚才说了什么", "总结一下"]:
        print(f"用户> {q}")
        print(f"Agent> {mgr.ask('s1', q)}")
    s = mgr.get("s1")
    print("摘要记忆:", s.summary)
    print("保留轮数:", len(s.history))

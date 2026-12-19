"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块（2026-12-19）。"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Callable, List, Optional


@dataclass
class Message:
    """单条对话消息。"""
    role: str
    content: str


def placeholder_llm(messages: List[Message]) -> str:
    """LLM 调用占位函数，返回基于历史的简单摘要。"""
    last = messages[-1].content if messages else ""
    return f"[mock-llm] 收到：{last}（历史 {len(messages)} 条）"


@dataclass
class ConversationSession:
    """带记忆的对话会话，支持历史裁剪与持久化。

    Attributes:
        session_id: 会话唯一标识。
        max_turns: 保留的最大消息轮数（按消息条数计）。
        summary: 压缩后的历史摘要，用于控制上下文长度。
    """
    session_id: str
    max_turns: int = 20
    history: List[Message] = field(default_factory=list)
    summary: str = ""

    def add(self, role: str, content: str) -> None:
        """追加一条消息并按需压缩记忆。"""
        self.history.append(Message(role, content))
        self._compact()

    def _compact(self) -> None:
        """超出窗口时把早期消息折叠进摘要。"""
        if len(self.history) <= self.max_turns:
            return
        overflow = self.history[: len(self.history) - self.max_turns]
        self.history = self.history[-self.max_turns:]
        merged = " | ".join(f"{m.role}:{m.content}" for m in overflow)
        self.summary = (self.summary + " " + merged).strip()[-500:]

    def chat(self, user_input: str, llm: Callable[[List[Message]], str] = placeholder_llm) -> str:
        """记录用户输入并生成回复。"""
        self.add("user", user_input)
        prompt: List[Message] = []
        if self.summary:
            prompt.append(Message("system", f"历史摘要：{self.summary}"))
        prompt.extend(self.history)
        reply = llm(prompt)
        self.add("assistant", reply)
        return reply

    def dump(self) -> str:
        """序列化为 JSON 字符串。"""
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def load(cls, raw: str) -> "ConversationSession":
        """从 JSON 字符串恢复会话。"""
        data = json.loads(raw)
        data["history"] = [Message(**m) for m in data.get("history", [])]
        return cls(**data)


if __name__ == "__main__":
    session = ConversationSession("demo-session", max_turns=4)
    for text in ("你好，我叫小林", "帮我记一下明天开会", "会议几点来着", "再说一遍"):
        print("用户:", text)
        print("助手:", session.chat(text))
    blob = session.dump()
    restored = ConversationSession.load(blob)
    print("恢复后消息数:", len(restored.history), "| 摘要:", restored.summary or "无")

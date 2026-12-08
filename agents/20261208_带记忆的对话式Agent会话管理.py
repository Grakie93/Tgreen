"""
带记忆的对话式 Agent 会话管理
Auto-generated module skeleton.
"""

"""带记忆的对话式 Agent 会话管理模块。

日期标记: 2026-12-08
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Message:
    """单条对话消息。"""
    role: str  # user / assistant / system
    content: str


def _placeholder_llm(messages: List[Message]) -> str:
    """占位 LLM 调用：真实场景替换为实际模型接口。"""
    last = messages[-1].content if messages else ""
    return f"[echo] 收到: {last}"


class ConversationAgent:
    """带记忆的对话式 Agent 会话管理器。

    维护多轮消息历史，支持上下文裁剪、会话重置与自定义 LLM。
    """

    def __init__(
        self,
        system_prompt: str = "你是一个乐于助人的助手。",
        max_turns: int = 20,
        llm: Optional[Callable[[List[Message]], str]] = None,
    ) -> None:
        self.system_prompt: str = system_prompt
        self.max_turns: int = max_turns
        self.llm: Callable[[List[Message]], str] = llm or _placeholder_llm
        self.history: List[Message] = []
        self._meta: Dict[str, int] = {"turns": 0}

    def _context(self) -> List[Message]:
        """组装发送给 LLM 的上下文（system + 裁剪后的历史）。"""
        trimmed = self.history[-self.max_turns * 2:]
        return [Message("system", self.system_prompt), *trimmed]

    def chat(self, user_input: str) -> str:
        """接收用户输入，返回 Agent 回复，并写入记忆。"""
        if not user_input.strip():
            return "请输入有效内容。"
        self.history.append(Message("user", user_input))
        reply = self.llm(self._context())
        self.history.append(Message("assistant", reply))
        self._meta["turns"] += 1
        return reply

    def reset(self) -> None:
        """清空会话记忆。"""
        self.history.clear()
        self._meta["turns"] = 0

    def summary(self) -> str:
        """返回当前会话摘要信息。"""
        return f"turns={self._meta['turns']}, messages={len(self.history)}"


if __name__ == "__main__":
    agent = ConversationAgent(max_turns=5)
    for text in ["你好", "我叫小明", "记住了吗？"]:
        print("用户:", text)
        print("Agent:", agent.chat(text))
    print("摘要:", agent.summary())
    agent.reset()
    print("重置后:", agent.summary())

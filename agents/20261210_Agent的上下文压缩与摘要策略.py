"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略模块 (2026-12-10)。"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Callable, Iterable


@dataclass(frozen=True)
class Message:
    """单条对话消息。"""

    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            object.__setattr__(self, "tokens", max(1, len(self.content) // 4))


Summarizer = Callable[[Iterable[Message]], str]


def _default_summarizer(messages: Iterable[Message]) -> str:
    """占位摘要函数：真实场景应调用 LLM。"""
    parts = [f"{m.role}: {m.content[:40]}" for m in messages]
    return "[摘要] " + " | ".join(parts)


class ContextCompressor:
    """按 token 预算压缩上下文，超出则摘要旧消息。

    保留最近消息原文，将更早的消息合并为一条摘要消息，
    摘要内容带哈希标识以便缓存去重。
    """

    def __init__(
        self,
        budget: int = 2000,
        keep_recent: int = 4,
        summarizer: Summarizer | None = None,
    ) -> None:
        if budget <= 0 or keep_recent < 1:
            raise ValueError("budget 与 keep_recent 必须为正数")
        self.budget = budget
        self.keep_recent = keep_recent
        self.summarizer = summarizer or _default_summarizer
        self._cache: dict[str, str] = field(default_factory=dict)  # type: ignore[assignment]
        self._cache = {}

    @staticmethod
    def _key(messages: Iterable[Message]) -> str:
        raw = "".join(f"{m.role}\x00{m.content}\x01" for m in messages)
        return hashlib.sha256(raw.encode()).hexdigest()

    def _summarize(self, messages: list[Message]) -> str:
        key = self._key(messages)
        if key not in self._cache:
            self._cache[key] = self.summarizer(messages)
        return self._cache[key]

    def compress(self, messages: list[Message]) -> list[Message]:
        """返回压缩后的消息列表，总 token 尽量不超过预算。"""
        if sum(m.tokens for m in messages) <= self.budget:
            return list(messages)

        recent = messages[-self.keep_recent :]
        older = messages[: -self.keep_recent]
        while older and sum(m.tokens for m in recent) > self.budget // 2:
            older = older[1:]
        if not older:
            return list(recent)

        summary = self._summarize(older)
        head = Message(role="system", content=summary, tokens=max(1, len(summary) // 4))
        return [head, *recent]


if __name__ == "__main__":
    history = [Message("user", f"第 {i} 轮讨论内容" * 10) for i in range(12)]
    compressor = ContextCompressor(budget=300, keep_recent=3)
    result = compressor.compress(history)
    print(f"原始 {len(history)} 条 / 压缩后 {len(result)} 条")
    for msg in result:
        print(f"  [{msg.role}] {msg.content[:50]}... ({msg.tokens} tokens)")

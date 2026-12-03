"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""上下文压缩与摘要策略 (Context Compression & Summarization) — 2026-12-03"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Message:
    """单条对话消息。"""
    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            # 粗略估算：约 4 字符 = 1 token
            self.tokens = max(1, len(self.content) // 4)


Summarizer = Callable[[List[Message]], str]


def _default_summarize(messages: List[Message]) -> str:
    """占位摘要函数：真实场景应替换为 LLM 调用。"""
    head = messages[0].content[:40] if messages else ""
    return f"[摘要] 共 {len(messages)} 条历史消息，起始内容：{head}..."


@dataclass
class ContextCompressor:
    """Agent 上下文压缩器。

    在 token 预算内保留关键消息：优先保留头部系统消息与最近消息，
    中间历史被折叠为摘要，从而控制上下文长度。
    """

    max_tokens: int = 2048
    keep_head: int = 1
    keep_tail: int = 4
    summarizer: Summarizer = field(default=_default_summarize)

    def _total(self, msgs: List[Message]) -> int:
        return sum(m.tokens for m in msgs)

    def compress(self, messages: List[Message]) -> List[Message]:
        """若超预算，则折叠中间消息为一条摘要消息。"""
        if self._total(messages) <= self.max_tokens:
            return list(messages)
        if len(messages) <= self.keep_head + self.keep_tail:
            return list(messages)

        head = messages[: self.keep_head]
        tail = messages[-self.keep_tail:]
        middle = messages[self.keep_head : -self.keep_tail]

        summary_text = self.summarizer(middle)
        summary = Message(role="system", content=summary_text)

        compressed = head + [summary] + tail
        # 若仍超预算，逐步丢弃尾部（保留最后一条），防止无限增长
        while self._total(compressed) > self.max_tokens and len(compressed) > 2:
            compressed.pop(-2)
        return compressed


if __name__ == "__main__":
    history = [Message("system", "你是一个严谨的助手。")]
    for i in range(12):
        history.append(Message("user", f"第 {i} 轮用户提问内容，涉及一些细节描述。" * 3))
        history.append(Message("assistant", f"第 {i} 轮助手回答，包含分析过程。" * 5))

    print(f"压缩前 token 数: {sum(m.tokens for m in history)}")
    compressor = ContextCompressor(max_tokens=600)
    result = compressor.compress(history)
    print(f"压缩后 token 数: {sum(m.tokens for m in result)}")
    print(f"消息条数: {len(history)} -> {len(result)}")
    for m in result:
        print(f"  [{m.role}] {m.content[:50]}")

"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略（2026-12-09）。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, List, Optional

Summarizer = Callable[[List[str]], str]


@dataclass
class Message:
    """单条上下文消息。"""
    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = max(1, len(self.content) // 4)


@dataclass
class ContextCompressor:
    """按预算压缩 Agent 上下文：保留近期消息，超限部分滚动摘要。

    策略：当总量超过 max_tokens 时，将最旧的一批消息合并进摘要，
    摘要自身也计入预算；摘要过长时再次摘要，形成递归压缩。
    """

    max_tokens: int = 100
    keep_recent: int = 2
    summarize: Optional[Summarizer] = None
    summary: str = ""
    _raw_summary_tokens: int = field(default=0, repr=False)

    def _summarize(self, texts: List[str]) -> str:
        if self.summarize:
            return self.summarize(texts)
        # 占位实现：无 LLM 时做简单拼接截断
        joined = " | ".join(t.strip() for t in texts if t.strip())
        return joined[: max(8, self.max_tokens // 2)]

    def _total(self, msgs: List[Message]) -> int:
        return sum(m.tokens for m in msgs) + (len(self.summary) // 4 if self.summary else 0)

    def compress(self, messages: List[Message]) -> List[Message]:
        """返回压缩后的消息列表，摘要通过 .summary 属性访问。"""
        msgs = list(messages)
        while len(msgs) > self.keep_recent and self._total(msgs) > self.max_tokens:
            drop_count = len(msgs) - self.keep_recent
            # 逐步扩大被折叠的消息范围，直到预算满足
            while drop_count > 0 and self._total(msgs) > self.max_tokens:
                old = msgs[:drop_count]
                texts = ([self.summary] if self.summary else []) + [m.content for m in old]
                self.summary = self._summarize(texts)
                if len(self.summary) // 4 > self.max_tokens // 2:
                    self.summary = self._summarize([self.summary])
                if self._total(msgs[drop_count:]) > self.max_tokens and drop_count < len(msgs) - 1:
                    drop_count += 1
                else:
                    break
            msgs = msgs[drop_count:]
        return msgs

    def render(self, messages: List[Message]) -> str:
        """将摘要 + 压缩后消息渲染为可注入 prompt 的文本。"""
        kept = self.compress(messages)
        parts = [f"[summary] {self.summary}"] if self.summary else []
        parts += [f"{m.role}: {m.content}" for m in kept]
        return "\n".join(parts)


if __name__ == "__main__":
    chat = [
        Message("user", "我想设计一个支持长对话的记忆系统。"),
        Message("assistant", "可以从短期窗口与长期摘要两层做，摘要定期滚动合并。"),
        Message("user", "那摘要太长怎么办？"),
        Message("assistant", "对摘要再摘要，保持预算恒定。"),
        Message("user", "给我一个最小实现。"),
    ]
    comp = ContextCompressor(max_tokens=40, keep_recent=2)
    print(comp.render(chat))
    print("---")
    print("预算:", comp.max_tokens, "保留消息数:", comp.keep_recent)

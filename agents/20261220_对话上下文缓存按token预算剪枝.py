"""
对话上下文缓存按 token 预算剪枝
Auto-generated module skeleton.
"""

"""对话上下文缓存按 token 预算剪枝模块。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, List


def estimate_tokens(text: str) -> int:
    """粗略估算文本 token 数：中文按 1 字 1 token，其他按 4 字符 1 token。"""
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return cjk + (other + 3) // 4


@dataclass
class Message:
    """单条对话消息。"""

    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = estimate_tokens(self.content)


@dataclass
class ContextCache:
    """按 token 预算剪枝的对话上下文缓存。

    保留顺序：系统消息优先，其后从最新消息向旧消息回溯，直至预算耗尽。
    """

    token_budget: int
    system: List[Message] = field(default_factory=list)
    history: List[Message] = field(default_factory=list)
    summarizer: Callable[[List[Message]], str] | None = None

    def add(self, role: str, content: str) -> Message:
        """追加一条消息并返回。"""
        msg = Message(role, content)
        (self.system if role == "system" else self.history).append(msg)
        return msg

    def used_tokens(self) -> int:
        """当前全部消息占用的 token 总数。"""
        return sum(m.tokens for m in self.system) + sum(m.tokens for m in self.history)

    def prune(self) -> List[Message]:
        """按预算剪枝，返回可直接送入 LLM 的消息列表（旧到新）。"""
        remaining = self.token_budget
        kept_system: List[Message] = []
        for m in self.system:
            if m.tokens <= remaining:
                kept_system.append(m)
                remaining -= m.tokens
        kept_history: List[Message] = []
        for m in reversed(self.history):
            if m.tokens > remaining:
                break
            kept_history.append(m)
            remaining -= m.tokens
        kept_history.reverse()
        dropped = self.history[: len(self.history) - len(kept_history)]
        if dropped and self.summarizer is not None:
            summary = self.summarizer(dropped)
            if summary:
                sm = Message("system", summary)
                if sm.tokens <= remaining:
                    kept_system.append(sm)
        return kept_system + kept_history


def _summarize(msgs: Iterable[Message]) -> str:
    """占位摘要函数：将丢弃的消息压缩为一行。"""
    parts = [f"{m.role}: {m.content[:12]}" for m in msgs]
    return "早期对话摘要 -> " + " | ".join(parts)


if __name__ == "__main__":
    cache = ContextCache(token_budget=40, summarizer=_summarize)
    cache.add("system", "你是一个严谨的助手。")
    for i in range(6):
        cache.add("user" if i % 2 == 0 else "assistant", f"第{i}轮对话内容，略显冗长一些")
    out = cache.prune()
    print(f"预算={cache.token_budget} 使用={cache.used_tokens()} 保留={len(out)}")
    for m in out:
        print(f"[{m.tokens:>3}t] {m.role}: {m.content}")

"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略模块。

通过滑动窗口、关键消息保留与 LLM 摘要三层策略压缩对话上下文，
在控制 token 预算的同时尽量保留任务关键信息。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Message:
    """单条对话消息。"""

    role: str
    content: str
    tokens: int = 0
    pinned: bool = False  # 关键消息，压缩时始终保留

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = max(1, len(self.content) // 4)


Summarizer = Callable[[List[Message]], str]


def _default_summarizer(messages: List[Message]) -> str:
    """占位摘要函数：真实场景替换为 LLM 调用。"""
    joined = " | ".join(f"{m.role}: {m.content[:40]}" for m in messages)
    return f"[摘要] 共 {len(messages)} 条消息：{joined}"


@dataclass
class ContextCompressor:
    """上下文压缩器：在 token 预算内裁剪并摘要历史消息。

    策略顺序：
    1. 始终保留 pinned 消息与最近 window 条消息；
    2. 溢出部分按时间顺序送入摘要函数，压缩为单条摘要消息；
    3. 若仍超预算，则继续裁剪摘要之前的老消息。
    """

    budget: int = 2000
    window: int = 6
    summarizer: Summarizer = _default_summarizer
    _summary_cache: Optional[Message] = field(default=None, init=False, repr=False)

    def _total(self, msgs: List[Message]) -> int:
        return sum(m.tokens for m in msgs)

    def compress(self, messages: List[Message]) -> List[Message]:
        """返回压缩后的消息列表。"""
        if self._total(messages) <= self.budget:
            return list(messages)

        recent = messages[-self.window:]
        old = messages[:-self.window]
        pinned_old = [m for m in old if m.pinned]
        to_summarize = [m for m in old if not m.pinned]

        result: List[Message] = []
        if to_summarize:
            summary_text = self.summarizer(to_summarize)
            self._summary_cache = Message("system", summary_text)
            result.append(self._summary_cache)
        result.extend(pinned_old)
        result.extend(recent)

        # 超预算时从头裁剪非 pinned 消息（保留摘要）
        while self._total(result) > self.budget and len(result) > 1:
            for i, m in enumerate(result):
                if not m.pinned and m is not self._summary_cache:
                    result.pop(i)
                    break
            else:
                break
        return result


if __name__ == "__main__":
    msgs = [Message("user", f"第 {i} 轮问题的详细内容描述" * 10) for i in range(20)]
    msgs[2].pinned = True
    compressor = ContextCompressor(budget=800, window=4)
    print("原始 token:", sum(m.tokens for m in msgs))
    out = compressor.compress(msgs)
    for m in out:
        print(f"[{m.role}] {m.content[:50]} (tokens={m.tokens})")
    print("压缩后 token:", sum(m.tokens for m in out))

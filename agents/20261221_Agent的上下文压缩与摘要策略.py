"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

from dataclasses import dataclass, field
from typing import Callable, List, Optional

Summarizer = Callable[[List[str]], str]


@dataclass
class Message:
    """一条上下文消息，role 区分 user/assistant/tool，tokens 为估算长度。"""
    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = max(1, len(self.content) // 4)


class ContextCompressor:
    """上下文压缩器：超预算时先丢弃旧消息，再对剩余片段做分段摘要。

    策略顺序：
      1. keep_recent 条最近消息始终保留，保证当前对话连贯。
      2. 若仍超预算，对中间段调用 summarizer 压缩成一条 system 摘要消息。
      3. 若摘要后仍超预算，按比例裁剪保留消息的内容。
    """

    def __init__(
        self,
        budget: int = 2000,
        keep_recent: int = 4,
        summarizer: Optional[Summarizer] = None,
    ) -> None:
        self.budget = budget
        self.keep_recent = keep_recent
        self.summarizer: Summarizer = summarizer or self._default_summarize

    @staticmethod
    def _default_summarize(contents: List[str]) -> str:
        """占位摘要函数：真实场景可替换为 LLM 调用。"""
        joined = " | ".join(contents)
        return f"[summary] {joined[: max(32, len(joined) // 3)]}"

    def total_tokens(self, messages: List[Message]) -> int:
        return sum(m.tokens for m in messages)

    def compress(self, messages: List[Message]) -> List[Message]:
        if self.total_tokens(messages) <= self.budget:
            return list(messages)
        n = len(messages)
        cut = max(0, n - self.keep_recent)
        middle, recent = messages[:cut], messages[cut:]
        result: List[Message] = []
        if middle:
            summary = self.summarizer([m.content for m in middle])
            result.append(Message("system", summary))
        result.extend(recent)
        if self.total_tokens(result) > self.budget:
            overflow = self.total_tokens(result) - self.budget
            for m in result:
                if overflow <= 0:
                    break
                shrink = min(overflow, max(1, m.tokens // 2))
                m.content = m.content[: max(8, len(m.content) - shrink * 4)]
                m.tokens = max(1, m.tokens - shrink)
                overflow -= shrink
        return result


if __name__ == "__main__":
    msgs = [Message("user", f"历史问题 {i}：请解释模块 {i} 的设计意图。") for i in range(8)]
    msgs.append(Message("assistant", "当前需要回答的最新问题。"))
    comp = ContextCompressor(budget=80, keep_recent=2)
    print("before tokens:", comp.total_tokens(msgs))
    out = comp.compress(msgs)
    print("after tokens:", comp.total_tokens(out))
    for m in out:
        print(f"{m.role:9s} | {m.tokens:3d} | {m.content[:40]}")

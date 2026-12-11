"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略模块。

日期标记: 2026-12-11

提供基于 token 预算的上下文压缩能力，支持滑动窗口保留、旧消息摘要化、
以及关键信息（如系统提示与工具结果）的保护策略。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Sequence


@dataclass
class Message:
    """上下文中的一条消息。"""

    role: str
    content: str
    pinned: bool = False  # 受保护，永不压缩


def llm_summarize(texts: Sequence[str]) -> str:
    """占位 LLM 摘要接口：真实环境中替换为模型调用。"""
    joined = " ".join(t.strip() for t in texts if t.strip())
    return f"[摘要] {joined[:120]}{'...' if len(joined) > 120 else ''}"


class ContextCompressor:
    """在 token 预算内压缩对话上下文。

    策略顺序：
    1. 保留所有 pinned 消息；
    2. 保留最近 window 条消息；
    3. 其余历史消息合并摘要为一条 system 消息。
    """

    def __init__(
        self,
        budget: int = 2000,
        window: int = 6,
        count_tokens: Callable[[str], int] | None = None,
        summarizer: Callable[[Sequence[str]], str] = llm_summarize,
    ) -> None:
        self.budget = budget
        self.window = window
        self.count_tokens = count_tokens or (lambda s: max(1, len(s) // 4))
        self.summarizer = summarizer

    def _total(self, msgs: Iterable[Message]) -> int:
        return sum(self.count_tokens(m.content) for m in msgs)

    def compress(self, messages: Sequence[Message]) -> List[Message]:
        """返回压缩后的消息列表，保证不超过预算（尽可能）。"""
        msgs = list(messages)
        if self._total(msgs) <= self.budget:
            return msgs

        pinned = [m for m in msgs if m.pinned]
        recent = msgs[-self.window:] if self.window > 0 else []
        recent_ids = {id(m) for m in recent}
        old = [m for m in msgs if not m.pinned and id(m) not in recent_ids]

        result: List[Message] = list(pinned)
        if old:
            summary = self.summarizer([m.content for m in old])
            result.append(Message(role="system", content=summary, pinned=True))
        result.extend(recent)

        # 若仍超预算，从最旧的非 pinned 消息开始裁剪
        while self._total(result) > self.budget and len(result) > 1:
            idx = next((i for i, m in enumerate(result) if not m.pinned), None)
            if idx is None:
                break
            result.pop(idx)
        return result


if __name__ == "__main__":
    history = [
        Message("system", "你是助手", pinned=True),
        Message("user", "任务一：查天气"),
        Message("assistant", "正在查询..."),
        Message("user", "任务二：订机票"),
        Message("assistant", "已找到航班"),
        Message("user", "任务三：总结行程"),
        Message("assistant", "好的，稍等"),
    ]
    comp = ContextCompressor(budget=40, window=3)
    for m in comp.compress(history):
        print(f"[{m.role}]{'*' if m.pinned else ''} {m.content}")

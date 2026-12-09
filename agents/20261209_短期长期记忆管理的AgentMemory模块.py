"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理模块（日期标记 2026-12-09）。"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class MemoryItem:
    """单条记忆条目。"""
    content: str
    timestamp: float = field(default_factory=time.time)
    importance: float = 0.5  # 0~1，越高越容易被提升为长期记忆
    hits: int = 0            # 被检索命中次数


class AgentMemory:
    """管理短期与长期记忆的 Agent 记忆模块。

    - 短期记忆：容量有限的列表，超出按重要度淘汰。
    - 长期记忆：溢出且足够重要的条目晋升而来，支持关键词检索。
    """

    def __init__(self, short_capacity: int = 8, promote_threshold: float = 0.7) -> None:
        self.short_capacity: int = short_capacity
        self.promote_threshold: float = promote_threshold
        self.short_term: list[MemoryItem] = []
        self.long_term: list[MemoryItem] = []
        self._summarizer: Optional[Callable[[list[str]], str]] = None

    # ---------- 写入 ----------
    def remember(self, content: str, importance: float = 0.5) -> None:
        """写入一条记忆，触发淘汰与晋升逻辑。"""
        self.short_term.append(MemoryItem(content, importance=importance))
        while len(self.short_term) > self.short_capacity:
            self._evict_and_promote()

    def _evict_and_promote(self) -> None:
        """淘汰短期记忆中最不重要的一条；若足够重要则晋升到长期。"""
        victim = min(self.short_term, key=lambda m: (m.importance, -m.timestamp))
        self.short_term.remove(victim)
        if victim.importance >= self.promote_threshold:
            victim.content = self._summarize(victim.content)
            self.long_term.append(victim)

    def _summarize(self, text: str) -> str:
        """将内容压缩为摘要，默认由外部注入的 summarizer 处理。"""
        if self._summarizer:
            return self._summarizer([text])
        return text if len(text) <= 80 else text[:80] + "..."

    def set_summarizer(self, fn: Callable[[list[str]], str]) -> None:
        """注入 LLM 摘要函数（占位实现由调用方提供）。"""
        self._summarizer = fn

    # ---------- 检索 ----------
    def recall(self, query: str, top_k: int = 3) -> list[str]:
        """按关键词在长期与短期记忆中检索，短期优先。"""
        def score(item: MemoryItem) -> float:
            return (item.content.count(query) * item.importance
                    + item.timestamp / 1e10)  # 时间做微小加权

        candidates = [m for m in self.short_term + self.long_term if query in m.content]
        candidates.sort(key=score, reverse=True)
        for m in candidates[:top_k]:
            m.hits += 1
        return [m.content for m in candidates[:top_k]]

    def stats(self) -> dict[str, int]:
        """返回记忆规模统计。"""
        return {"short": len(self.short_term), "long": len(self.long_term)}


def fake_llm_summarize(texts: list[str]) -> str:
    """占位的 LLM 摘要接口。"""
    return "[摘要] " + "；".join(t[:30] for t in texts)


if __name__ == "__main__":
    mem = AgentMemory(short_capacity=3, promote_threshold=0.6)
    mem.set_summarizer(fake_llm_summarize)
    for i, imp in enumerate([0.3, 0.9, 0.5, 0.8, 0.2]):
        mem.remember(f"用户讨论了任务{i}的细节", importance=imp)
    print("统计:", mem.stats())
    print("检索'任务':", mem.recall("任务", top_k=2))

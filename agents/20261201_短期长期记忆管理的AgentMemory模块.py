"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent memory management: short-term buffer + long-term vector store.

Date: 2026-12-01
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple


def _embed(text: str) -> List[float]:
    """Placeholder embedding function; replace with real LLM/tool call."""
    vec = [0.0] * 8
    for i, ch in enumerate(text):
        vec[i % 8] += (ord(ch) % 97) / 97.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _cosine(a: List[float], b: List[float]) -> float:
    """Cosine similarity for normalized vectors."""
    return sum(x * y for x, y in zip(a, b))


@dataclass
class MemoryItem:
    """A single memory unit with content, importance and embedding."""

    content: str
    importance: float = 0.5
    embedding: List[float] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.embedding:
            self.embedding = _embed(self.content)


class AgentMemory:
    """Two-tier agent memory: a bounded short-term deque plus a long-term store.

    Short-term items are promoted to long-term storage based on importance
    or when the buffer overflows, mimicking human memory consolidation.
    """

    def __init__(self, short_term_capacity: int = 8, promote_threshold: float = 0.6) -> None:
        self.short_term: Deque[MemoryItem] = deque(maxlen=short_term_capacity)
        self.long_term: List[MemoryItem] = []
        self.promote_threshold = promote_threshold

    def add(self, content: str, importance: float = 0.5) -> None:
        """Add a memory; important items are consolidated to long-term store."""
        item = MemoryItem(content, importance)
        if len(self.short_term) == self.short_term.maxlen:
            self._consolidate(self.short_term[0])
        self.short_term.append(item)
        if importance >= self.promote_threshold:
            self.long_term.append(item)

    def _consolidate(self, item: MemoryItem) -> None:
        """Move an evicted short-term item into long-term memory."""
        if item.importance >= self.promote_threshold / 2 and item not in self.long_term:
            self.long_term.append(item)

    def recall(self, query: str, top_k: int = 3) -> List[Tuple[str, float]]:
        """Semantic recall over long-term memory, falling back to short-term."""
        q = _embed(query)
        pool: List[MemoryItem] = self.long_term or list(self.short_term)
        scored = sorted(
            ((item, _cosine(q, item.embedding)) for item in pool),
            key=lambda pair: pair[1],
            reverse=True,
        )
        return [(item.content, round(score, 3)) for item, score in scored[:top_k]]

    def recent(self, n: Optional[int] = None) -> List[str]:
        """Return the most recent short-term contents."""
        items = list(self.short_term)[-n:] if n else list(self.short_term)
        return [item.content for item in items]

    def stats(self) -> Dict[str, int]:
        """Return counts of stored memories per tier."""
        return {"short_term": len(self.short_term), "long_term": len(self.long_term)}


if __name__ == "__main__":
    mem = AgentMemory(short_term_capacity=4, promote_threshold=0.7)
    mem.add("用户偏好简洁的中文回答", importance=0.9)
    mem.add("当前任务是修复登录接口", importance=0.3)
    mem.add("项目使用 Python 3.11 与 FastAPI", importance=0.8)
    mem.add("用户名字是林舟", importance=0.5)
    mem.add("用户对性能要求很高", importance=0.75)

    print("stats:", mem.stats())
    print("recent:", mem.recent(3))
    print("recall '接口任务':", mem.recall("接口任务"))
    print("recall '用户是谁':", mem.recall("用户是谁", top_k=2))

"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent memory module managing short-term and long-term memory (2026-12-09)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class MemoryItem:
    """A single memory record with content, importance and timestamps."""
    content: str
    importance: float = 0.5
    created_at: float = field(default_factory=time.time)
    last_access: float = field(default_factory=time.time)
    access_count: int = 0


class MemoryManager:
    """Manage an agent's short-term buffer and long-term store.

    Short-term memory holds recent items in a bounded FIFO list. When full,
    the lowest-scored item is evicted and, if important enough, promoted to
    long-term memory. Long-term memory is keyed by a stable id and retrieved
    by query keywords plus recency/importance scoring.
    """

    def __init__(self, short_capacity: int = 5, promote_threshold: float = 0.6) -> None:
        self.short_capacity = short_capacity
        self.promote_threshold = promote_threshold
        self.short_term: List[MemoryItem] = []
        self.long_term: Dict[str, MemoryItem] = {}

    # ---------- 短期记忆 ----------
    def add_short(self, content: str, importance: float = 0.5) -> None:
        """Add an item to short-term memory, evicting/promoting as needed."""
        item = MemoryItem(content, importance)
        if len(self.short_term) >= self.short_capacity:
            victim = min(self.short_term, key=lambda m: (m.importance, m.last_access))
            self.short_term.remove(victim)
            if victim.importance >= self.promote_threshold:
                self.promote(victim)
        self.short_term.append(item)

    def promote(self, item: MemoryItem) -> None:
        """Move an item into long-term memory under a stable key."""
        self.long_term[item.content] = item

    # ---------- 长期记忆 ----------
    def add_long(self, content: str, importance: float = 0.8) -> None:
        """Directly insert an item into long-term memory."""
        self.long_term[content] = MemoryItem(content, importance)

    def _score(self, item: MemoryItem, now: float) -> float:
        """Score = importance + recency bonus + access frequency bonus."""
        recency = 1.0 / (1.0 + (now - item.last_access))
        return item.importance + 0.3 * recency + 0.05 * min(item.access_count, 10)

    def recall(self, query: str, top_k: int = 3) -> List[str]:
        """Retrieve relevant memories from both tiers by keyword + score."""
        now = time.time()
        candidates: List[MemoryItem] = list(self.short_term) + list(self.long_term.values())
        matched = [m for m in candidates if query.lower() in m.content.lower()]
        if not matched:
            matched = candidates
        matched.sort(key=lambda m: self._score(m, now), reverse=True)
        result = matched[:top_k]
        for m in result:
            m.last_access = now
            m.access_count += 1
        return [m.content for m in result]

    def stats(self) -> Dict[str, Any]:
        """Return a snapshot of memory usage."""
        return {"short": len(self.short_term), "long": len(self.long_term)}


if __name__ == "__main__":
    mm = MemoryManager(short_capacity=3)
    mm.add_short("user prefers Python", importance=0.9)
    mm.add_short("meeting at 10am", importance=0.2)
    mm.add_short("budget is 5000", importance=0.5)
    mm.add_short("deadline moved to Friday", importance=0.7)  # 触发淘汰/晋升
    mm.add_long("project uses PostgreSQL", importance=0.8)

    print("stats:", mm.stats())
    print("recall 'python':", mm.recall("python"))
    print("recall 'deadline':", mm.recall("deadline"))
    print("long-term:", list(mm.long_term.keys()))

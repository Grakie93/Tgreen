"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理模块（Agent Memory）。

日期标记：2026-12-10

设计要点：
- 短期记忆使用有界的 FIFO 队列，容量满时淘汰最旧条目。
- 长期记忆通过重要性阈值与访问频次进行写入与检索。
- 提供统一的 add/retrieve 接口，便于 Agent 调用。
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Optional


@dataclass
class MemoryItem:
    """记忆条目，短长期共用同一数据结构。"""

    content: str
    importance: float = 0.5
    metadata: Dict[str, Any] = field(default_factory=dict)
    hits: int = 0


class AgentMemory:
    """短期/长期分层记忆管理器。

    短期记忆保存近期上下文，容量有限并按 FIFO 淘汰；
    长期记忆按重要性阈值筛选写入，支持关键词检索并累计命中次数。
    """

    def __init__(self, short_term_capacity: int = 8, long_term_threshold: float = 0.6) -> None:
        if short_term_capacity <= 0:
            raise ValueError("short_term_capacity must be positive")
        self.short_term_capacity = short_term_capacity
        self.long_term_threshold = long_term_threshold
        self._short_term: Deque[MemoryItem] = deque(maxlen=short_term_capacity)
        self._long_term: List[MemoryItem] = []

    def add(self, content: str, importance: float = 0.5, **metadata: Any) -> None:
        """写入一条记忆：必进短期，重要性达标则同步进入长期。"""
        item = MemoryItem(content=content, importance=importance, metadata=metadata)
        self._short_term.append(item)
        if importance >= self.long_term_threshold:
            self._long_term.append(item)

    def short_term(self) -> List[str]:
        """返回短期记忆内容（由旧到新）。"""
        return [item.content for item in self._short_term]

    def retrieve(self, query: str, limit: int = 3) -> List[MemoryItem]:
        """在长期记忆中按关键词检索，并按命中次数回写权重排序。"""
        matched = [item for item in self._long_term if query.lower() in item.content.lower()]
        for item in matched:
            item.hits += 1
        matched.sort(key=lambda i: (i.hits, i.importance), reverse=True)
        return matched[:limit]

    def consolidate(self) -> int:
        """将短期记忆中高重要性的条目迁移到长期，返回迁移数量。"""
        existing = {id(item) for item in self._long_term}
        moved = 0
        for item in self._short_term:
            if item.importance >= self.long_term_threshold and id(item) not in existing:
                self._long_term.append(item)
                moved += 1
        return moved


if __name__ == "__main__":
    memory = AgentMemory(short_term_capacity=3, long_term_threshold=0.7)
    memory.add("用户偏好简洁回答", importance=0.9, source="profile")
    memory.add("临时变量 x=42", importance=0.2)
    memory.add("项目使用 Python 3.12", importance=0.8, source="env")

    print("短期记忆:", memory.short_term())
    print("迁移条目:", memory.consolidate())
    print("检索 'Python':", [m.content for m in memory.retrieve("Python")])

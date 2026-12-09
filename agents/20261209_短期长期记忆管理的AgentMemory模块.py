"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理模块 (2026-12-09)。

短期记忆为容量有限的滑动窗口，长期记忆按重要度阈值沉淀并支持检索。
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Optional


@dataclass
class MemoryItem:
    """单条记忆。"""
    content: str
    score: float = 0.5          # 重要度 0~1
    ts: float = field(default_factory=time.time)
    meta: Dict[str, Any] = field(default_factory=dict)


class AgentMemory:
    """短期+长期双轨记忆管理器。

    - 短期记忆：固定容量 deque，超出即淘汰，保证上下文精简。
    - 长期记忆：短期淘汰或高分条目沉淀，按关键词召回。
    """

    def __init__(self, short_limit: int = 8, long_threshold: float = 0.7) -> None:
        self.short_limit = short_limit
        self.long_threshold = long_threshold
        self._short: Deque[MemoryItem] = deque(maxlen=short_limit)
        self._long: List[MemoryItem] = []

    def add(self, content: str, score: float = 0.5, **meta: Any) -> None:
        """写入记忆；高分或短期溢出条目转入长期记忆。"""
        item = MemoryItem(content=content, score=score, meta=meta)
        if self._short.maxlen and len(self._short) == self._short.maxlen:
            self._long.append(self._short[0])  # 淘汰项沉淀
        self._short.append(item)
        if score >= self.long_threshold:
            self._long.append(item)

    def short_context(self, limit: Optional[int] = None) -> List[str]:
        """取最近 N 条短期记忆（按时间正序）。"""
        items = list(self._short)[-(limit or self.short_limit):]
        return [i.content for i in items]

    def recall(self, keyword: str, top_k: int = 3) -> List[str]:
        """从长期记忆中按关键词与重要度召回。"""
        hits = [i for i in self._long if keyword in i.content]
        hits.sort(key=lambda i: i.score, reverse=True)
        return [i.content for i in hits[:top_k]]

    def forget(self, keyword: str) -> int:
        """删除长期记忆中匹配项，返回删除数量。"""
        before = len(self._long)
        self._long = [i for i in self._long if keyword not in i.content]
        return before - len(self._long)

    def stats(self) -> Dict[str, int]:
        """记忆容量统计。"""
        return {"short": len(self._short), "long": len(self._long)}


if __name__ == '__main__':
    mem = AgentMemory(short_limit=3, long_threshold=0.8)
    mem.add("用户偏好简洁回答", score=0.9)
    mem.add("今天讨论数据库索引", score=0.4)
    mem.add("用户名为 Alice", score=0.85)
    mem.add("临时草稿内容", score=0.2)
    print("short:", mem.short_context())
    print("recall 用户:", mem.recall("用户"))
    print("stats:", mem.stats())

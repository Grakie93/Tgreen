"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理模块，日期标记：2026-12-02。"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class MemoryItem:
    """单条记忆条目，包含内容、时间戳与重要性分值。"""
    content: str
    key: str
    created_at: float = field(default_factory=time.time)
    importance: float = 1.0
    access_count: int = 0


class AgentMemory:
    """带容量与重要性淘汰的短期/长期双层记忆管理器。

    - 短期记忆：容量有限的最近条目，超出时按重要性+访问次数分数淘汰。
    - 长期记忆：被淘汰但分数达标的条目转入，键值覆盖式存储。
    """

    def __init__(self, short_capacity: int = 5, long_capacity: int = 50) -> None:
        self.short_capacity = short_capacity
        self.long_capacity = long_capacity
        self._short: List[MemoryItem] = []
        self._long: Dict[str, MemoryItem] = {}

    @staticmethod
    def _score(item: MemoryItem) -> float:
        """综合重要性、访问次数与时间衰减计算保留分数。"""
        age = max(time.time() - item.created_at, 0.0)
        recency = 1.0 / (1.0 + age / 3600.0)
        return item.importance + 0.2 * item.access_count + recency

    def remember(self, key: str, content: str, importance: float = 1.0) -> None:
        """写入一条短期记忆，必要时淘汰到长期记忆。"""
        item = MemoryItem(content=content, key=key, importance=importance)
        self._short.append(item)
        if len(self._short) > self.short_capacity:
            self._evict_lowest()

    def _evict_lowest(self) -> None:
        """淘汰短期记忆分数最低的条目，达标则转入长期记忆。"""
        victim = min(self._short, key=self._score)
        self._short.remove(victim)
        if victim.importance >= 1.0:
            self._long[victim.key] = victim
            if len(self._long) > self.long_capacity:
                oldest = min(self._long.values(), key=lambda i: i.created_at)
                del self._long[oldest.key]

    def recall(self, key: str) -> Optional[str]:
        """按 key 检索，优先短期，其次长期，命中则提升访问计数。"""
        for item in self._short:
            if item.key == key:
                item.access_count += 1
                return item.content
        if key in self._long:
            item = self._long[key]
            item.access_count += 1
            return item.content
        return None

    def search(self, keyword: str) -> List[str]:
        """在所有记忆中按关键词检索内容，返回匹配列表。"""
        pool = list(self._short) + list(self._long.values())
        return [i.content for i in pool if keyword in i.content]

    def stats(self) -> Dict[str, Any]:
        """返回当前记忆层级的统计信息。"""
        return {
            "short": len(self._short),
            "long": len(self._long),
            "keys": [i.key for i in self._short] + list(self._long.keys()),
        }


def call_llm(prompt: str) -> str:
    """占位 LLM 调用接口，真实实现需替换。"""
    return f"[LLM] echo: {prompt}"


if __name__ == "__main__":
    mem = AgentMemory(short_capacity=3)
    for i in range(5):
        mem.remember(f"k{i}", f"任务 {i} 的处理结果", importance=1.0 + i * 0.1)
    print("统计:", mem.stats())
    print("召回 k3:", mem.recall("k3"))
    print("搜索 '任务':", mem.search("任务"))
    print("LLM 占位:", call_llm("总结长期记忆"))

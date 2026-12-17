"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理的 Agent Memory 模块。日期标记: 2026-12-18。"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class MemoryItem:
    """单条记忆：内容、时间戳、重要性与访问计数。"""
    content: str
    importance: float = 0.5
    ts: float = field(default_factory=time.time)
    hits: int = 0


class AgentMemory:
    """分层记忆：短期记忆按容量淘汰，长期记忆按分数筛选并支持检索。"""

    def __init__(
        self,
        short_capacity: int = 8,
        long_capacity: int = 256,
        promote_threshold: float = 0.7,
        decay: float = 0.9,
        scorer: Optional[Callable[[str], float]] = None,
    ) -> None:
        self.short_capacity = short_capacity
        self.long_capacity = long_capacity
        self.promote_threshold = promote_threshold
        self.decay = decay
        self.scorer = scorer
        self.short_term: List[MemoryItem] = []
        self.long_term: Dict[str, MemoryItem] = {}

    def _score(self, item: MemoryItem) -> float:
        """记忆分数 = 重要性 * 时间衰减 + 访问次数加成。"""
        age = max(0.0, time.time() - item.ts)
        return item.importance * (self.decay ** (age / 60.0)) + 0.1 * math.log1p(item.hits)

    def remember(self, content: str, importance: float = 0.5) -> None:
        """写入短期记忆；超过阈值或容量溢出时晋升到长期记忆。"""
        item = MemoryItem(content, importance)
        self.short_term.append(item)
        if importance >= self.promote_threshold or len(self.short_term) > self.short_capacity:
            self._consolidate()

    def _consolidate(self) -> None:
        """将短期记忆中最有价值的一条晋升至长期，并裁剪短期。"""
        if not self.short_term:
            return
        best = max(self.short_term, key=self._score)
        self.short_term.remove(best)
        self.long_term[best.content] = best
        while len(self.long_term) > self.long_capacity:
            worst = min(self.long_term.values(), key=self._score)
            del self.long_term[worst.content]

    def recall(self, query: str, top_k: int = 3) -> List[str]:
        """按关键词重叠度检索长期记忆，命中则增加访问计数。"""
        terms = [t for t in query.lower().split() if t]
        scored: List[tuple[float, MemoryItem]] = []
        for item in self.long_term.values():
            text = item.content.lower()
            overlap = sum(1 for t in terms if t in text)
            if overlap or not terms:
                scored.append((overlap + self._score(item), item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        result: List[str] = []
        for _, item in scored[:top_k]:
            item.hits += 1
            result.append(item.content)
        return result

    def stats(self) -> Dict[str, int]:
        """返回两层记忆的当前条数。"""
        return {"short": len(self.short_term), "long": len(self.long_term)}


if __name__ == "__main__":
    mem = AgentMemory(short_capacity=3, promote_threshold=0.8)
    mem.remember("用户偏好深色主题", 0.9)
    mem.remember("临时查询天气")
    mem.remember("会议改到周五")
    mem.remember("项目截止日期是 12 月 30 日", 0.85)
    print("stats:", mem.stats())
    print("recall:", mem.recall("项目 截止 日期"))
    print("recall:", mem.recall("主题"))

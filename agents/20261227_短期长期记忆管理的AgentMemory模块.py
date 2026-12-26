"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理模块 (2026-12-27)。"""
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional


@dataclass
class MemoryItem:
    """单条记忆条目。"""
    content: str
    importance: float = 0.5
    tags: List[str] = field(default_factory=list)


class AgentMemory:
    """短期(滑动窗口)与长期(重要条目提升)记忆管理器。"""

    def __init__(self, short_limit: int = 5, promote_threshold: float = 0.7) -> None:
        self.short_limit = short_limit
        self.promote_threshold = promote_threshold
        self.short_term: Deque[MemoryItem] = deque(maxlen=short_limit)
        self.long_term: Dict[str, MemoryItem] = {}

    def remember(self, content: str, importance: float = 0.5, tags: Optional[List[str]] = None) -> MemoryItem:
        """写入短期记忆；超过阈值则同时提升至长期记忆。"""
        item = MemoryItem(content=content, importance=importance, tags=tags or [])
        self.short_term.append(item)
        if importance >= self.promote_threshold:
            self.long_term[content] = item
        return item

    def recall_short(self, limit: Optional[int] = None) -> List[MemoryItem]:
        """按时间倒序返回最近 N 条短期记忆。"""
        items = list(self.short_term)[::-1]
        return items[:limit] if limit else items

    def recall_long(self, query: str) -> List[MemoryItem]:
        """按关键词/标签模糊检索长期记忆。"""
        q = query.lower()
        return [m for c, m in self.long_term.items()
                if q in c.lower() or any(q in t.lower() for t in m.tags)]

    def consolidate(self) -> int:
        """把短期记忆中的高价值条目批量提升到长期记忆，返回新增数量。"""
        added = 0
        for item in self.short_term:
            if item.importance >= self.promote_threshold and item.content not in self.long_term:
                self.long_term[item.content] = item
                added += 1
        return added

    def forget(self, content: str) -> bool:
        """从两端记忆中删除指定内容。"""
        removed = self.long_term.pop(content, None) is not None
        before = len(self.short_term)
        kept = [m for m in self.short_term if m.content != content]
        if len(kept) != before:
            self.short_term = deque(kept, maxlen=self.short_limit)
            removed = True
        return removed


if __name__ == "__main__":
    mem = AgentMemory(short_limit=3, promote_threshold=0.8)
    mem.remember("用户偏好中文回答", importance=0.9, tags=["preference"])
    mem.remember("今日天气晴", importance=0.2)
    mem.remember("项目代号 Atlas", importance=0.6)
    mem.remember("部署窗口为周五晚", importance=0.85, tags=["ops"])
    print("短期记忆:", [m.content for m in mem.recall_short()])
    print("长期记忆:", list(mem.long_term))
    print("检索 ops:", [m.content for m in mem.recall_long("ops")])
    print("提升数量:", mem.consolidate())
    print("删除结果:", mem.forget("今日天气晴"))
    print("最终长期记忆:", list(mem.long_term))

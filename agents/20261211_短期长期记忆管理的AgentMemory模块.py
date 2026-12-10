"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""短期/长期记忆管理模块 (2026-12-11)."""

from __future__ import annotations

import time
from collections import deque
from typing import Deque, Dict, List, Optional, Tuple


class AgentMemory:
    """管理 Agent 的短期（工作窗口）与长期（持久摘要）记忆。

    短期记忆保留最近 N 条交互；当被挤出窗口时，以简单频率衰减方式
    合并进长期记忆，长期记忆按重要度排序并限量保留。
    """

    def __init__(self, short_capacity: int = 8, long_capacity: int = 50,
                 decay: float = 0.95) -> None:
        if short_capacity <= 0 or long_capacity <= 0:
            raise ValueError("capacity must be positive")
        self.short_capacity = short_capacity
        self.long_capacity = long_capacity
        self.decay = decay
        self._short: Deque[Tuple[str, float]] = deque(maxlen=short_capacity)
        self._long: Dict[str, float] = {}

    def _absorb(self, text: str, weight: float) -> None:
        """将被挤出短期窗口的内容衰减后写入长期记忆。"""
        merged = self._long.get(text, 0.0) * self.decay + weight * self.decay
        self._long[text] = max(merged, weight * 0.1)
        if len(self._long) > self.long_capacity:
            weakest = min(self._long, key=self._long.get)  # type: ignore[arg-type]
            del self._long[weakest]

    def remember(self, text: str, weight: float = 1.0) -> None:
        """写入一条记忆，溢出短期窗口时自动下沉到长期记忆。"""
        if not text:
            return
        if len(self._short) == self.short_capacity:
            old_text, old_weight = self._short[0]
            self._absorb(old_text, old_weight)
        self._short.append((text, weight))

    def recall(self, query: str = "", limit: int = 5) -> List[Tuple[str, float]]:
        """按关键词检索长期记忆并拼接短期记忆，返回按权重排序的结果。"""
        hits = [(t, w) for t, w in self._long.items() if not query or query in t]
        hits.extend(self._short)
        hits.sort(key=lambda item: item[1], reverse=True)
        return hits[:limit]

    def consolidate(self) -> int:
        """强制把短期记忆全部下沉到长期记忆，返回转移条数。"""
        count = len(self._short)
        for text, weight in list(self._short):
            self._absorb(text, weight)
        self._short.clear()
        return count

    def forget(self, text: str) -> bool:
        """从长期记忆中移除指定条目，成功返回 True。"""
        return self._long.pop(text, None) is not None

    def snapshot(self) -> Dict[str, object]:
        """导出当前记忆状态，便于持久化。"""
        return {
            "short": list(self._short),
            "long": dict(self._long),
            "ts": time.time(),
        }


if __name__ == "__main__":
    mem = AgentMemory(short_capacity=3, long_capacity=10)
    mem.remember("用户偏好简短回答", 2.0)
    mem.remember("项目代号 Atlas", 1.5)
    mem.remember("部署在东京机房", 1.0)
    mem.remember("回答需附引用", 1.2)  # 触发一次下沉
    print("短期:", list(mem._short))
    print("长期:", mem._long)
    print("检索 '项目':", mem.recall("项目"))
    print("下沉条数:", mem.consolidate())
    print("遗忘成功:", mem.forget("部署在东京机房"))
    print("快照:", mem.snapshot())

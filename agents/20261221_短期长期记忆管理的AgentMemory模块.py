"""
短期/长期记忆管理的 Agent Memory 模块
Auto-generated module skeleton.
"""

"""Agent 记忆管理模块：短期工作记忆 + 长期向量记忆，2026-12-21。"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Deque, Iterable, List, Optional, Tuple


@dataclass
class MemoryItem:
    """一条记忆：文本、向量表示、重要度分数与时间戳。"""
    text: str
    embedding: List[float]
    importance: float
    ts: float


class AgentMemory:
    """短期/长期记忆管理器。

    短期记忆是有限容量的 FIFO 缓冲区；当缓冲区溢出或显式 consolidate 时，
    按重要度与相似度去重后写入长期记忆。检索时短期按时间倒序、长期按余弦相似度。
    """

    def __init__(
        self,
        embed_fn: Callable[[str], List[float]],
        short_capacity: int = 8,
        long_capacity: int = 256,
        promote_threshold: float = 0.5,
    ) -> None:
        self._embed = embed_fn
        self._short: Deque[MemoryItem] = deque(maxlen=short_capacity)
        self._long: List[MemoryItem] = []
        self._long_capacity = long_capacity
        self._promote_threshold = promote_threshold

    @staticmethod
    def _cosine(a: List[float], b: List[float]) -> float:
        """余弦相似度，维度不一致时按较短维度截断。"""
        if not a or not b:
            return 0.0
        n = min(len(a), len(b))
        dot = sum(a[i] * b[i] for i in range(n))
        na = math.sqrt(sum(a[i] * a[i] for i in range(n)))
        nb = math.sqrt(sum(b[i] * b[i] for i in range(n)))
        return dot / (na * nb) if na and nb else 0.0

    def add(self, text: str, importance: float = 0.5, ts: float = 0.0) -> None:
        """写入短期记忆；缓冲区满时先驱逐最旧条目再 consolidate。"""
        if len(self._short) == self._short.maxlen:
            self.consolidate()
        self._short.append(MemoryItem(text, self._embed(text), importance, ts))

    def consolidate(self) -> int:
        """将短期记忆按重要度阈值晋升为长期记忆，返回晋升条数。"""
        promoted = 0
        for item in list(self._short):
            if item.importance < self._promote_threshold:
                continue
            dup = any(self._cosine(item.embedding, m.embedding) > 0.95 for m in self._long)
            if not dup:
                self._long.append(item)
                promoted += 1
        if len(self._long) > self._long_capacity:
            self._long.sort(key=lambda m: m.importance, reverse=True)
            del self._long[self._long_capacity:]
        return promoted

    def retrieve(self, query: str, k: int = 3) -> List[MemoryItem]:
        """检索：短期取最近 k 条，长期取与 query 余弦相似度最高的 k 条。"""
        q = self._embed(query)
        recent = list(self._short)[-k:]
        scored: List[Tuple[float, MemoryItem]] = sorted(
            ((self._cosine(q, m.embedding), m) for m in self._long),
            key=lambda pair: pair[0],
            reverse=True,
        )
        return recent + [m for _, m in scored[:k]]

    def stats(self) -> Tuple[int, int]:
        """返回 (短期条数, 长期条数)。"""
        return len(self._short), len(self._long)


def _hash_embed(text: str, dim: int = 16) -> List[float]:
    """占位向量化：字符哈希投影，仅用于演示。"""
    vec = [0.0] * dim
    for i, ch in enumerate(text):
        vec[hash(ch) % dim] += 1.0 if i % 2 == 0 else -1.0
    return vec


if __name__ == "__main__":
    mem = AgentMemory(_hash_embed, short_capacity=3, promote_threshold=0.5)
    for i, (txt, imp) in enumerate([("用户偏好中文回答", 0.9), ("临时调试日志", 0.2),
                                    ("项目使用 FastAPI", 0.8), ("重复：项目使用 FastAPI", 0.8)]):
        mem.add(txt, imp, ts=float(i))
    print("stats before:", mem.stats(), "promoted:", mem.consolidate())
    print("stats after:", mem.stats())
    for item in mem.retrieve("项目技术栈", k=2):
        print(f"- [{item.importance:.1f}] {item.text}")

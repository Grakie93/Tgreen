"""
语义缓存相似度去重与旧项清理
Auto-generated module skeleton.
"""

"""语义缓存：相似度去重与旧项清理。2026-12-19"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

EmbedFn = Callable[[str], Sequence[float]]


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


@dataclass
class CacheEntry:
    """一条缓存项：原文、向量、结果与写入时间。"""
    key: str
    vector: List[float]
    value: str
    created_at: float = field(default_factory=time.time)
    hits: int = 0


class SemanticCache:
    """按向量余弦相似度去重的语义缓存，支持 TTL 与容量清理。"""

    def __init__(self, embed: EmbedFn, threshold: float = 0.92,
                 ttl: float = 3600.0, max_size: int = 128) -> None:
        self._embed = embed
        self.threshold = threshold
        self.ttl = ttl
        self.max_size = max_size
        self._entries: Dict[str, CacheEntry] = {}

    def _prune(self, now: Optional[float] = None) -> int:
        """清理过期项，并按 LRU 淘汰超额项，返回删除数量。"""
        now = time.time() if now is None else now
        expired = [k for k, e in self._entries.items() if now - e.created_at > self.ttl]
        for k in expired:
            del self._entries[k]
        while len(self._entries) > self.max_size:
            oldest = min(self._entries, key=lambda k: self._entries[k].created_at)
            del self._entries[oldest]
        return len(expired)

    def lookup(self, query: str) -> Optional[str]:
        """命中相似度最高的未过期项则返回其值，否则 None。"""
        self._prune()
        qv = list(self._embed(query))
        best: Tuple[float, Optional[CacheEntry]] = (0.0, None)
        for e in self._entries.values():
            s = _cosine(qv, e.vector)
            if s > best[0]:
                best = (s, e)
        if best[1] is not None and best[0] >= self.threshold:
            best[1].hits += 1
            return best[1].value
        return None

    def store(self, key: str, value: str) -> None:
        """写入缓存；若已有高相似项则覆盖其值而不新增条目。"""
        self._prune()
        vec = list(self._embed(key))
        for e in self._entries.values():
            if _cosine(vec, e.vector) >= self.threshold:
                e.value, e.created_at, e.hits = value, time.time(), 0
                return
        self._entries[key] = CacheEntry(key=key, vector=vec, value=value)
        self._prune()

    def stats(self) -> Dict[str, int]:
        """返回当前条目数与总命中数。"""
        return {"size": len(self._entries),
                "hits": sum(e.hits for e in self._entries.values())}


def _fake_embed(text: str) -> List[float]:
    """占位向量化：按字符哈希生成三维向量，演示用。"""
    h = [0.0, 0.0, 0.0]
    for i, ch in enumerate(text):
        h[i % 3] += ord(ch) % 17
    return h


if __name__ == '__main__':
    cache = SemanticCache(embed=_fake_embed, threshold=0.95, ttl=60.0, max_size=3)
    cache.store("hello world", "greeting")
    print("hit:", cache.lookup("hello world"))
    cache.store("foo bar", "foobar")
    cache.store("alpha beta", "alphabet")
    cache.store("gamma delta", "gammadelta")  # 触发容量淘汰
    print("miss:", cache.lookup("zzz zzz"))
    print("stats:", cache.stats())

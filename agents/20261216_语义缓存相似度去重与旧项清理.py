"""
语义缓存相似度去重与旧项清理
Auto-generated module skeleton.
"""

"""语义缓存：相似度去重与旧项清理。日期 2026-12-16。"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Tuple

Vector = Tuple[float, ...]


def _cosine(a: Vector, b: Vector) -> float:
    """计算两个向量的余弦相似度，零向量返回 0.0。"""
    num = sum(x * y for x, y in zip(a, b))
    da = math.sqrt(sum(x * x for x in a))
    db = math.sqrt(sum(y * y for y in b))
    return num / (da * db) if da and db else 0.0


@dataclass
class CacheEntry:
    """缓存条目：键、向量、答案、写入时间与命中次数。"""

    key: str
    vector: Vector
    value: str
    created_at: float = field(default_factory=time.time)
    hits: int = 0


class SemanticCache:
    """基于余弦相似度的语义缓存，支持重复项去重与过期/超限清理。

    写入时若与已有条目相似度达到阈值，则视为重复，只刷新旧条目的内容与时间，
    避免同一语义反复占用容量；清理阶段淘汰过期或最低命中条目。
    """

    def __init__(
        self,
        threshold: float = 0.95,
        max_size: int = 128,
        ttl: float = 3600.0,
        embed: Optional[Callable[[str], Vector]] = None,
    ) -> None:
        self.threshold = threshold
        self.max_size = max_size
        self.ttl = ttl
        self._embed = embed or self._default_embed
        self._entries: Dict[str, CacheEntry] = {}

    @staticmethod
    def _default_embed(text: str) -> Vector:
        """占位向量化函数：按字符哈希构造 8 维向量，仅用于演示。"""
        dim = 8
        vec = [0.0] * dim
        for ch in text:
            vec[ord(ch) % dim] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return tuple(v / norm for v in vec)

    def _similar(self, key: str) -> Optional[CacheEntry]:
        """找出与 key 相似度最高的已有条目，未达阈值返回 None。"""
        vec = self._embed(key)
        best: Optional[CacheEntry] = None
        best_score = 0.0
        for entry in self._entries.values():
            score = _cosine(vec, entry.vector)
            if score > best_score:
                best, best_score = entry, score
        return best if best is not None and best_score >= self.threshold else None

    def put(self, key: str, value: str) -> str:
        """写入缓存；命中语义重复则去重并刷新，返回实际存储的键。"""
        dup = self._similar(key)
        if dup is not None:
            dup.value = value
            dup.created_at = time.time()
            dup.hits += 1
            return dup.key
        self._entries[key] = CacheEntry(key, self._embed(key), value)
        self._evict()
        return key

    def get(self, key: str) -> Optional[str]:
        """精确键查询，命中则累加命中次数。"""
        entry = self._entries.get(key)
        if entry is None:
            return None
        entry.hits += 1
        return entry.value

    def _evict(self) -> List[str]:
        """清理过期条目，并在超出容量时淘汰命中次数最低的条目。"""
        now = time.time()
        removed = [k for k, e in self._entries.items() if now - e.created_at > self.ttl]
        for k in removed:
            del self._entries[k]
        while len(self._entries) > self.max_size:
            victim = min(self._entries.values(), key=lambda e: (e.hits, e.created_at))
            removed.append(victim.key)
            del self._entries[victim.key]
        return removed

    def cleanup(self) -> List[str]:
        """对外暴露的清理入口，返回被移除的键列表。"""
        return self._evict()

    def stats(self) -> Dict[str, int]:
        """返回当前条目数与总命中数。"""
        return {"size": len(self._entries), "hits": sum(e.hits for e in self._entries.values())}


if __name__ == "__main__":
    cache = SemanticCache(threshold=0.9, max_size=3, ttl=3600)
    print("put:", cache.put("今天天气怎么样", "晴天"))
    print("dup:", cache.put("今天天气怎么样？", "晴天，25度"))  # 语义重复，去重
    print("get:", cache.get("今天天气怎么样"))
    print("put:", cache.put("帮我写个排序", "使用 sorted"))
    print("put:", cache.put("解释一下量子力学", "量子力学是..."))
    print("put:", cache.put("推荐一部电影", "《星际穿越》"))  # 触发容量淘汰
    print("stats:", cache.stats())
    print("cleanup removed:", cache.cleanup())

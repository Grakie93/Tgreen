"""
语义缓存相似度去重与旧项清理
Auto-generated module skeleton.
"""

"""Semantic cache with similarity deduplication and stale entry eviction (2026-12-18)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Iterable


def _cosine(a: Iterable[float], b: Iterable[float]) -> float:
    av, bv = list(a), list(b)
    dot = sum(x * y for x, y in zip(av, bv))
    na = sum(x * x for x in av) ** 0.5
    nb = sum(y * y for y in bv) ** 0.5
    return dot / (na * nb) if na and nb else 0.0


@dataclass
class CacheEntry:
    key: str
    vector: tuple[float, ...]
    value: str
    created_at: float = field(default_factory=time.time)
    hits: int = 0


class SemanticCache:
    """Cache queries by embedding similarity: near-duplicate writes are merged, not duplicated.

    A write whose vector exceeds ``similarity_threshold`` against an existing entry
    refreshes that entry instead of adding a new one; entries older than ``ttl``
    are dropped by :meth:`evict_stale`.
    """

    def __init__(
        self,
        embed: Callable[[str], Iterable[float]],
        similarity_threshold: float = 0.92,
        ttl: float = 3600.0,
        max_size: int = 256,
    ) -> None:
        self.embed = embed
        self.similarity_threshold = similarity_threshold
        self.ttl = ttl
        self.max_size = max_size
        self._entries: dict[str, CacheEntry] = {}
        self.merged = 0

    def _nearest(self, vector: tuple[float, ...]) -> tuple[CacheEntry | None, float]:
        best, score = None, 0.0
        for entry in self._entries.values():
            s = _cosine(vector, entry.vector)
            if s > score:
                best, score = entry, s
        return best, score

    def put(self, key: str, value: str) -> str:
        """Store ``value``; returns the key actually used (may be an existing duplicate)."""
        vector = tuple(self.embed(key))
        best, score = self._nearest(vector)
        if best is not None and score >= self.similarity_threshold:
            best.value = value
            best.created_at = time.time()
            self.merged += 1
            return best.key
        if len(self._entries) >= self.max_size:
            oldest = min(self._entries.values(), key=lambda e: e.created_at)
            del self._entries[oldest.key]
        self._entries[key] = CacheEntry(key, vector, value)
        return key

    def get(self, key: str) -> str | None:
        """Return the value of the closest entry above threshold, or ``None``."""
        self.evict_stale()
        best, score = self._nearest(tuple(self.embed(key)))
        if best is not None and score >= self.similarity_threshold:
            best.hits += 1
            return best.value
        return None

    def evict_stale(self) -> int:
        """Drop entries older than ``ttl``; returns the number removed."""
        now = time.time()
        stale = [k for k, e in self._entries.items() if now - e.created_at > self.ttl]
        for k in stale:
            del self._entries[k]
        return len(stale)

    def __len__(self) -> int:
        return len(self._entries)


if __name__ == "__main__":
    vocab = {"hello": 0, "hi": 1, "world": 2, "earth": 3, "bye": 4}

    def embed(text: str) -> list[float]:
        vec = [0.0] * len(vocab)
        for word in text.lower().split():
            if word in vocab:
                vec[vocab[word]] += 1.0
        return vec

    cache = SemanticCache(embed, similarity_threshold=0.99, ttl=2.0)
    print("put:", cache.put("hello world", "greeting-A"))
    print("put duplicate:", cache.put("world hello", "greeting-B"))
    print("merged:", cache.merged, "size:", len(cache))
    print("get:", cache.get("hello world"))
    time.sleep(2.1)
    print("evicted:", cache.evict_stale(), "size:", len(cache))
    print("get after eviction:", cache.get("hello world"))

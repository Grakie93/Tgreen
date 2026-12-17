"""
语义缓存相似度去重与旧项清理
Auto-generated module skeleton.
"""

# 2026-12-17
"""Semantic cache with similarity-based dedup and stale entry cleanup."""
from __future__ import annotations

import hashlib
import math
import time
from dataclasses import dataclass, field
from typing import Callable, Iterable


def embed(text: str) -> list[float]:
    """Placeholder embedding; replace with a real model."""
    h = hashlib.sha256(text.encode()).digest()
    return [((h[i] / 255.0) * 2 - 1) for i in range(16)]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


@dataclass
class CacheEntry:
    key: str
    vector: list[float]
    value: str
    created_at: float = field(default_factory=time.time)
    hits: int = 0


class SemanticCache:
    """Caches query->response pairs, dedups near-identical queries by cosine
    similarity, and evicts entries that are too old or rarely used."""

    def __init__(
        self,
        threshold: float = 0.92,
        ttl: float = 3600.0,
        max_entries: int = 256,
        embedder: Callable[[str], list[float]] = embed,
        now: Callable[[], float] = time.time,
    ) -> None:
        self.threshold = threshold
        self.ttl = ttl
        self.max_entries = max_entries
        self._embed = embedder
        self._now = now
        self._entries: dict[str, CacheEntry] = {}

    def get(self, query: str) -> str | None:
        """Return a cached value for a semantically similar query, if fresh."""
        vec = self._embed(query)
        now = self._now()
        best: CacheEntry | None = None
        best_sim = -1.0
        for e in self._entries.values():
            if now - e.created_at > self.ttl:
                continue
            sim = cosine(vec, e.vector)
            if sim >= self.threshold and sim > best_sim:
                best, best_sim = e, sim
        if best is None:
            return None
        best.hits += 1
        return best.value

    def put(self, query: str, value: str) -> CacheEntry:
        """Store an entry, skipping duplicates that exceed the threshold."""
        vec = self._embed(query)
        now = self._now()
        for e in list(self._entries.values()):
            if now - e.created_at <= self.ttl and cosine(vec, e.vector) >= self.threshold:
                e.value = value
                e.created_at = now
                return e
        entry = CacheEntry(query, vec, value, now)
        self._entries[query] = entry
        self.cleanup()
        return entry

    def cleanup(self) -> int:
        """Evict expired entries, then trim the least-used ones over capacity."""
        now = self._now()
        expired = [k for k, e in self._entries.items() if now - e.created_at > self.ttl]
        for k in expired:
            del self._entries[k]
        overflow = len(self._entries) - self.max_entries
        if overflow > 0:
            ranked = sorted(self._entries.items(), key=lambda kv: (kv[1].hits, kv[1].created_at))
            for k, _ in ranked[:overflow]:
                del self._entries[k]
            expired.extend(k for k, _ in ranked[:overflow])
        return len(expired)

    def __len__(self) -> int:
        return len(self._entries)

    def keys(self) -> Iterable[str]:
        return self._entries.keys()


if __name__ == "__main__":
    clock = [0.0]
    cache = SemanticCache(threshold=0.9, ttl=10.0, max_entries=3, now=lambda: clock[0])
    cache.put("what is python", "a language")
    cache.put("explain vector search", "retrieval by embedding")
    cache.put("how to bake bread", "mix flour and water")
    print("hit:", cache.get("what is python"))
    print("dedup put:", cache.put("what is python", "a programming language").value)
    print("size:", len(cache), "keys:", list(cache.keys()))
    clock[0] = 20.0
    print("expired removed:", cache.cleanup(), "size:", len(cache))

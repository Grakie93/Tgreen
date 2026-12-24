"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

"""KV cache capacity limit with LRU eviction, 2026-12-25."""
from collections import OrderedDict
from typing import Generic, Optional, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class LRUCache(Generic[K, V]):
    """Fixed-capacity key-value cache that evicts the least recently used entry."""

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity: int = capacity
        self._store: "OrderedDict[K, V]" = OrderedDict()
        self.evictions: int = 0

    def get(self, key: K) -> Optional[V]:
        """Return the value for key and mark it as recently used."""
        if key not in self._store:
            return None
        self._store.move_to_end(key)
        return self._store[key]

    def put(self, key: K, value: V) -> Optional[K]:
        """Insert or update a key, returning the evicted key if any."""
        evicted: Optional[K] = None
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        if len(self._store) > self.capacity:
            evicted, _ = self._store.popitem(last=False)
            self.evictions += 1
        return evicted

    def __len__(self) -> int:
        return len(self._store)

    def __contains__(self, key: K) -> bool:
        return key in self._store

    def keys(self) -> list[K]:
        """Keys ordered from least to most recently used."""
        return list(self._store.keys())


if __name__ == "__main__":
    cache: LRUCache[str, int] = LRUCache(capacity=3)
    for name, value in [("a", 1), ("b", 2), ("c", 3)]:
        cache.put(name, value)
    print("hit b ->", cache.get("b"))
    evicted = cache.put("d", 4)
    print("evicted ->", evicted, "| keys ->", cache.keys(), "| evictions ->", cache.evictions)

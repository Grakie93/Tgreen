"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

"""KV cache with capacity limit and LRU eviction. 2026-12-20."""
from collections import OrderedDict
from typing import Any, Dict, Optional, Tuple


class LruKVCache:
    """有容量上限的键值缓存，基于 LRU 策略淘汰最久未使用的条目。

    读写操作均会将命中条目提升为最近使用；写入新键且容量已满时，
    淘汰队首（最久未使用）条目。提供命中/淘汰统计便于观测。
    """

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity: int = capacity
        self._store: "OrderedDict[str, Any]" = OrderedDict()
        self.hits: int = 0
        self.misses: int = 0
        self.evictions: int = 0

    def get(self, key: str) -> Optional[Any]:
        """读取键；命中则提升为最近使用并返回，未命中返回 None。"""
        if key not in self._store:
            self.misses += 1
            return None
        self._store.move_to_end(key)
        self.hits += 1
        return self._store[key]

    def put(self, key: str, value: Any) -> Optional[Tuple[str, Any]]:
        """写入键值；容量满时淘汰最久未使用条目并返回 (key, value)。"""
        evicted: Optional[Tuple[str, Any]] = None
        if key in self._store:
            self._store.move_to_end(key)
        elif len(self._store) >= self.capacity:
            evicted = self._store.popitem(last=False)
            self.evictions += 1
        self._store[key] = value
        return evicted

    def __len__(self) -> int:
        return len(self._store)

    def keys(self) -> Tuple[str, ...]:
        """返回按最近使用顺序（旧 -> 新）排列的键快照。"""
        return tuple(self._store.keys())

    def stats(self) -> Dict[str, int]:
        """返回容量与命中/淘汰统计。"""
        return {
            "capacity": self.capacity,
            "size": len(self._store),
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
        }


if __name__ == "__main__":
    cache = LruKVCache(capacity=3)
    for k, v in [("a", 1), ("b", 2), ("c", 3)]:
        cache.put(k, v)
    assert cache.get("a") == 1          # 命中，a 变为最近使用
    evicted = cache.put("d", 4)         # 容量满，淘汰最久未使用的 b
    assert evicted == ("b", 2)
    assert cache.get("b") is None
    assert cache.keys() == ("c", "a", "d")
    print("keys:", cache.keys())
    print("stats:", cache.stats())

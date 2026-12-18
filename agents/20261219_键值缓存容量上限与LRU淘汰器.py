"""
键值缓存容量上限与 LRU 淘汰器
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""键值缓存容量上限与 LRU 淘汰器 (2026-12-19)。"""

from __future__ import annotations

from collections import OrderedDict
from typing import Any, Callable, Generic, Optional, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class LRUCache(Generic[K, V]):
    """带容量上限的 LRU 键值缓存。

    维护键的访问顺序, 访问/写入时把键移到最新位置,
    超出容量时淘汰最久未使用的键。淘汰回调可用于统计或资源释放。
    """

    def __init__(self, capacity: int, on_evict: Optional[Callable[[K, V], None]] = None) -> None:
        if capacity <= 0:
            raise ValueError("capacity 必须为正整数")
        self.capacity: int = capacity
        self._data: "OrderedDict[K, V]" = OrderedDict()
        self._on_evict = on_evict
        self.hits: int = 0
        self.misses: int = 0
        self.evictions: int = 0

    def get(self, key: K, default: Any = None) -> Any:
        """读取键, 命中则刷新 LRU 顺序。"""
        if key in self._data:
            self._data.move_to_end(key)
            self.hits += 1
            return self._data[key]
        self.misses += 1
        return default

    def put(self, key: K, value: V) -> Optional[V]:
        """写入键值; 返回被淘汰的值(若有)。"""
        if key in self._data:
            self._data.move_to_end(key)
            self._data[key] = value
            return None
        self._data[key] = value
        if len(self._data) > self.capacity:
            old_key, old_value = self._data.popitem(last=False)
            self.evictions += 1
            if self._on_evict is not None:
                self._on_evict(old_key, old_value)
            return old_value
        return None

    def peek(self, key: K, default: Any = None) -> Any:
        """读取键但不影响 LRU 顺序与命中统计。"""
        return self._data.get(key, default)

    def keys(self) -> list:
        """按从旧到新的顺序返回当前键列表。"""
        return list(self._data.keys())

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key: K) -> bool:
        return key in self._data

    def __repr__(self) -> str:
        return f"LRUCache(capacity={self.capacity}, size={len(self._data)})"


if __name__ == "__main__":
    evicted: list = []
    cache: LRUCache[str, str] = LRUCache(3, on_evict=lambda k, v: evicted.append((k, v)))
    for name in ("a", "b", "c"):
        cache.put(name, name.upper())
    cache.get("a")                 # 刷新 a, b 变为最久未使用
    cache.put("d", "D")            # 容量溢出, 淘汰 b
    print(cache, cache.keys())
    print("命中 a ->", cache.get("a"), "| 未命中 z ->", cache.get("z"))
    print("淘汰记录:", evicted, "| 命中:", cache.hits, "未命中:", cache.misses)

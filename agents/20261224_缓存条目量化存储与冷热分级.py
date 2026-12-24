"""
缓存条目量化存储与冷热分级
Auto-generated module skeleton.
"""

"""缓存条目量化存储与冷热分级模块，日期标记 2026-12-24。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class CacheEntry:
    """缓存条目：保存原始值、量化后的存储值以及热度计数。"""
    key: str
    value: Any
    quantized: int = 0
    hits: int = 0
    last_access: float = 0.0
    tier: str = "cold"


def _default_quantize(value: Any) -> int:
    """默认量化函数：将数值缩放到整数区间 [-1000, 1000]。"""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return 0
    return int(max(-1000.0, min(1000.0, num * 100)))


class TieredCache:
    """带冷热分级的量化缓存，按访问频次将条目划入 hot/warm/cold 层。"""

    def __init__(self, capacity: int = 8, quantizer: Callable[[Any], int] | None = None,
                 hot_threshold: int = 5, warm_threshold: int = 2) -> None:
        self.capacity: int = capacity
        self.quantizer: Callable[[Any], int] = quantizer or _default_quantize
        self.hot_threshold: int = hot_threshold
        self.warm_threshold: int = warm_threshold
        self._store: dict[str, CacheEntry] = {}
        self._clock: float = 0.0

    def _classify(self, hits: int) -> str:
        """根据命中次数划分冷热层级。"""
        if hits >= self.hot_threshold:
            return "hot"
        if hits >= self.warm_threshold:
            return "warm"
        return "cold"

    def put(self, key: str, value: Any) -> CacheEntry:
        """写入条目并执行量化存储；容量满时淘汰最冷条目。"""
        self._clock += 1.0
        entry = CacheEntry(key=key, value=value, quantized=self.quantizer(value), last_access=self._clock)
        if key not in self._store and len(self._store) >= self.capacity:
            victim = min(self._store.values(), key=lambda e: (e.tier != "cold", e.hits, e.last_access))
            del self._store[victim.key]
        self._store[key] = entry
        return entry

    def get(self, key: str) -> Any | None:
        """读取条目并更新命中次数与热度层级。"""
        entry = self._store.get(key)
        if entry is None:
            return None
        self._clock += 1.0
        entry.hits += 1
        entry.last_access = self._clock
        entry.tier = self._classify(entry.hits)
        return entry.value

    def stats(self) -> dict[str, int]:
        """统计各冷热层级的条目数量。"""
        result = {"hot": 0, "warm": 0, "cold": 0}
        for entry in self._store.values():
            result[entry.tier] += 1
        return result


if __name__ == "__main__":
    cache = TieredCache(capacity=3, hot_threshold=3, warm_threshold=2)
    for i in range(3):
        cache.put(f"k{i}", i * 1.5)
    for _ in range(3):
        cache.get("k1")
    cache.get("k2")
    print("stats:", cache.stats())
    print("quantized k1:", cache._store["k1"].quantized)
    cache.put("k3", 9.9)
    print("keys after eviction:", sorted(cache._store.keys()))

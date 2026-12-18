"""
缓存统计指标与命中率监控模块
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""缓存统计指标与命中率监控模块（日期标记：2026-12-18）。

提供可独立使用的缓存统计收集器，记录命中/未命中/写入/淘汰等计数，
并支持按命名空间维度计算命中率与简单快照。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class CacheStats:
    """单个缓存命名空间的统计计数器。"""

    hits: int = 0
    misses: int = 0
    writes: int = 0
    evictions: int = 0
    size: int = 0

    @property
    def total_lookups(self) -> int:
        """总查询次数（命中 + 未命中）。"""
        return self.hits + self.misses

    @property
    def hit_rate(self) -> float:
        """命中率，无查询时返回 0.0。"""
        lookups = self.total_lookups
        return self.hits / lookups if lookups else 0.0

    def snapshot(self) -> Dict[str, float]:
        """返回可供上报的指标字典。"""
        return {
            "hits": float(self.hits),
            "misses": float(self.misses),
            "writes": float(self.writes),
            "evictions": float(self.evictions),
            "size": float(self.size),
            "hit_rate": self.hit_rate,
        }


class CacheMetricsMonitor:
    """缓存指标监控器，按命名空间聚合命中率等统计指标。"""

    def __init__(self) -> None:
        self._stats: Dict[str, CacheStats] = {}

    def _get(self, namespace: str) -> CacheStats:
        """获取或创建命名空间对应的统计对象。"""
        stats = self._stats.get(namespace)
        if stats is None:
            stats = CacheStats()
            self._stats[namespace] = stats
        return stats

    def record_hit(self, namespace: str = "default") -> None:
        """记录一次缓存命中。"""
        self._get(namespace).hits += 1

    def record_miss(self, namespace: str = "default") -> None:
        """记录一次缓存未命中。"""
        self._get(namespace).misses += 1

    def record_write(self, namespace: str = "default", delta_size: int = 1) -> None:
        """记录一次写入并更新缓存条目数。"""
        stats = self._get(namespace)
        stats.writes += 1
        stats.size += delta_size

    def record_eviction(self, namespace: str = "default", delta_size: int = -1) -> None:
        """记录一次淘汰并更新缓存条目数。"""
        stats = self._get(namespace)
        stats.evictions += 1
        stats.size = max(0, stats.size + delta_size)

    def hit_rate(self, namespace: str = "default") -> float:
        """返回指定命名空间的当前命中率。"""
        return self._get(namespace).hit_rate

    def snapshot(self, namespace: str = "default") -> Dict[str, float]:
        """返回指定命名空间的统计快照。"""
        return self._get(namespace).snapshot()

    def all_snapshots(self) -> Dict[str, Dict[str, float]]:
        """返回所有命名空间的统计快照。"""
        return {name: stats.snapshot() for name, stats in self._stats.items()}

    def reset(self, namespace: str | None = None) -> None:
        """重置指定命名空间统计；namespace 为 None 时重置全部。"""
        if namespace is None:
            self._stats.clear()
        else:
            self._stats.pop(namespace, None)


def demo_llm_cache_lookup(monitor: CacheMetricsMonitor, keys: List[str]) -> int:
    """模拟一次 LLM 响应缓存查询过程，返回命中次数。"""
    hit_count = 0
    cache: Dict[str, str] = {}
    for key in keys:
        if key in cache:
            monitor.record_hit("llm")
            hit_count += 1
        else:
            monitor.record_miss("llm")
            monitor.record_write("llm")
            cache[key] = f"response-for-{key}"
    return hit_count


if __name__ == "__main__":
    monitor = CacheMetricsMonitor()
    hits = demo_llm_cache_lookup(monitor, ["q1", "q1", "q2", "q1"])
    monitor.record_eviction("llm")
    print(f"命中次数: {hits}")
    print(f"llm 命中率: {monitor.hit_rate('llm'):.2%}")
    print(monitor.all_snapshots())

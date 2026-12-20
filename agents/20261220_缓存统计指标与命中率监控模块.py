"""
缓存统计指标与命中率监控模块
Auto-generated module skeleton.
"""

"""缓存统计指标与命中率监控模块 — 2026-12-20"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List


@dataclass
class CacheStats:
    """封装单个缓存实例的命中/未命中计数与派生指标。"""

    name: str = "default"
    hits: int = 0
    misses: int = 0
    evictions: int = 0

    @property
    def total(self) -> int:
        """总查询次数。"""
        return self.hits + self.misses

    @property
    def hit_rate(self) -> float:
        """命中率，无查询时返回 0.0。"""
        return self.hits / self.total if self.total else 0.0

    def record_hit(self, n: int = 1) -> None:
        """记录命中。"""
        self.hits += n

    def record_miss(self, n: int = 1) -> None:
        """记录未命中。"""
        self.misses += n

    def record_eviction(self, n: int = 1) -> None:
        """记录淘汰。"""
        self.evictions += n

    def snapshot(self) -> Dict[str, float]:
        """导出可序列化指标字典。"""
        return {
            "name": self.name,
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "total": self.total,
            "hit_rate": round(self.hit_rate, 4),
        }


class CacheMonitor:
    """监控多个缓存实例的指标汇总与命中率告警。"""

    def __init__(self, threshold: float = 0.8) -> None:
        self._stats: Dict[str, CacheStats] = {}
        self.threshold = threshold

    def register(self, name: str) -> CacheStats:
        """注册缓存实例（幂等）。"""
        if name not in self._stats:
            self._stats[name] = CacheStats(name=name)
        return self._stats[name]

    def get(self, name: str) -> CacheStats:
        """获取缓存统计，不存在则自动注册。"""
        return self.register(name)

    def record(self, name: str, hit: bool) -> None:
        """统一记录一次查询结果。"""
        stat = self.register(name)
        stat.record_hit() if hit else stat.record_miss()

    def overall_hit_rate(self) -> float:
        """所有实例聚合命中率。"""
        hits = sum(s.hits for s in self._stats.values())
        total = sum(s.total for s in self._stats.values())
        return hits / total if total else 0.0

    def low_hit_caches(self) -> List[str]:
        """返回命中率低于阈值且已有查询的缓存名。"""
        return [
            n for n, s in self._stats.items()
            if s.total and s.hit_rate < self.threshold
        ]

    def report(self) -> Dict[str, object]:
        """生成完整监控报告。"""
        return {
            "overall_hit_rate": round(self.overall_hit_rate(), 4),
            "threshold": self.threshold,
            "low_hit_caches": self.low_hit_caches(),
            "caches": [s.snapshot() for s in self._stats.values()],
        }


if __name__ == "__main__":
    monitor = CacheMonitor(threshold=0.85)
    for i in range(10):
        monitor.record("user_profile", hit=i % 5 != 0)
    for i in range(6):
        monitor.record("search_result", hit=i % 2 == 0)
    monitor.get("user_profile").record_eviction(2)

    for name, stat in ((k, v) for k, v in monitor.report()["caches"][0].items()):
        print(f"{name}: {stat}")
    report = monitor.report()
    print("overall_hit_rate:", report["overall_hit_rate"])
    print("low_hit_caches:", report["low_hit_caches"])

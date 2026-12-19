"""
缓存统计指标与命中率监控模块
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""缓存统计指标与命中率监控模块（2026-12-19）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List


@dataclass
class CacheMetrics:
    """单个缓存实例的命中率与容量指标快照。"""

    name: str
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    size: int = 0

    @property
    def requests(self) -> int:
        return self.hits + self.misses

    @property
    def hit_rate(self) -> float:
        return self.hits / self.requests if self.requests else 0.0

    def record_hit(self) -> None:
        self.hits += 1

    def record_miss(self) -> None:
        self.misses += 1

    def record_eviction(self, count: int = 1) -> None:
        self.evictions += count

    def snapshot(self) -> Dict[str, float]:
        return {
            "requests": self.requests,
            "hit_rate": round(self.hit_rate, 4),
            "miss_rate": round(1.0 - self.hit_rate, 4) if self.requests else 0.0,
            "evictions": self.evictions,
            "size": self.size,
        }


class CacheMonitor:
    """多缓存实例的命中率监控器，支持聚合统计与告警阈值。"""

    def __init__(self, hit_rate_threshold: float = 0.5, min_samples: int = 10) -> None:
        self._metrics: Dict[str, CacheMetrics] = {}
        self.hit_rate_threshold = hit_rate_threshold
        self.min_samples = min_samples

    def register(self, name: str, capacity: int = 0) -> CacheMetrics:
        """注册缓存实例，重复注册时返回已有指标对象。"""
        if name not in self._metrics:
            self._metrics[name] = CacheMetrics(name=name, size=capacity)
        return self._metrics[name]

    def get(self, name: str) -> CacheMetrics:
        return self._metrics[name]

    def record(self, name: str, hit: bool, size: int | None = None) -> None:
        """记录一次访问；size 非空时同步更新当前容量占用。"""
        m = self.register(name)
        m.record_hit() if hit else m.record_miss()
        if size is not None:
            m.size = size

    def aggregate_hit_rate(self) -> float:
        total_hits = sum(m.hits for m in self._metrics.values())
        total_req = sum(m.requests for m in self._metrics.values())
        return total_hits / total_req if total_req else 0.0

    def low_hit_rate_caches(self) -> List[str]:
        """返回样本充足且命中率低于阈值的缓存名列表。"""
        return [
            name
            for name, m in self._metrics.items()
            if m.requests >= self.min_samples and m.hit_rate < self.hit_rate_threshold
        ]

    def report(self) -> Dict[str, object]:
        return {
            "caches": {n: m.snapshot() for n, m in self._metrics.items()},
            "aggregate_hit_rate": round(self.aggregate_hit_rate(), 4),
            "low_hit_rate_caches": self.low_hit_rate_caches(),
        }


def _format_report(report: Dict[str, object]) -> str:
    lines = [f"aggregate_hit_rate={report['aggregate_hit_rate']}"]
    for name, snap in dict(report["caches"]).items():  # type: ignore[arg-type]
        lines.append(f"{name}: {snap}")
    lines.append(f"low_hit_rate_caches={report['low_hit_rate_caches']}")
    return "\n".join(lines)


if __name__ == "__main__":
    monitor = CacheMonitor(hit_rate_threshold=0.6, min_samples=5)
    samples: Iterable[bool] = [True, True, False, True, False, True, True, False]
    for i, ok in enumerate(samples):
        monitor.record("session", ok, size=min(i + 1, 4))
    for i in range(6):
        monitor.record("embedding", i % 4 == 0, size=i + 1)
    monitor.get("session").record_eviction(2)
    print(_format_report(monitor.report()))

"""
缓存统计指标与命中率监控模块
Auto-generated module skeleton.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Iterable, List


@dataclass
class CacheMetrics:
    """缓存统计指标：记录命中、未命中与失效次数，并提供命中率计算。

    说明：命中率 = 命中数 / (命中数 + 未命中数)，无请求时返回 0.0。
    """

    hits: int = 0
    misses: int = 0
    evictions: int = 0

    def record(self, hit: bool) -> None:
        """记录一次缓存查询结果。"""
        if hit:
            self.hits += 1
        else:
            self.misses += 1

    @property
    def requests(self) -> int:
        """总查询次数（命中 + 未命中）。"""
        return self.hits + self.misses

    @property
    def hit_rate(self) -> float:
        """缓存命中率，范围 [0.0, 1.0]。"""
        return self.hits / self.requests if self.requests else 0.0

    def snapshot(self) -> Dict[str, float]:
        """导出指标快照，便于上报或日志输出。"""
        return {
            "hits": float(self.hits),
            "misses": float(self.misses),
            "evictions": float(self.evictions),
            "requests": float(self.requests),
            "hit_rate": round(self.hit_rate, 4),
        }


class CacheMonitor:
    """按命名空间聚合缓存指标，并监控命中率是否低于阈值。"""

    def __init__(self, hit_rate_threshold: float = 0.8) -> None:
        self._metrics: Dict[str, CacheMetrics] = defaultdict(CacheMetrics)
        self._threshold = hit_rate_threshold

    def record(self, namespace: str, hit: bool) -> None:
        """记录某个命名空间的一次查询命中情况。"""
        self._metrics[namespace].record(hit)

    def record_eviction(self, namespace: str, count: int = 1) -> None:
        """记录缓存淘汰次数。"""
        self._metrics[namespace].evictions += count

    def metrics(self, namespace: str) -> CacheMetrics:
        """获取指定命名空间的指标对象。"""
        return self._metrics[namespace]

    def hit_rate(self, namespace: str) -> float:
        """获取指定命名空间的命中率。"""
        return self._metrics[namespace].hit_rate

    def underperforming(self) -> List[str]:
        """返回命中率低于阈值（且已有请求）的命名空间列表。"""
        return [
            name
            for name, m in self._metrics.items()
            if m.requests > 0 and m.hit_rate < self._threshold
        ]

    def report(self) -> Dict[str, Dict[str, float]]:
        """生成所有命名空间的指标报告。"""
        return {name: m.snapshot() for name, m in self._metrics.items()}

    def merge(self, other: "CacheMonitor") -> None:
        """合并另一个监控器的指标数据。"""
        for name, m in other._metrics.items():
            target = self._metrics[name]
            target.hits += m.hits
            target.misses += m.misses
            target.evictions += m.evictions


def summarize_hit_rates(monitor: CacheMonitor, namespaces: Iterable[str]) -> Dict[str, float]:
    """批量返回若干命名空间的命中率，缺失命名空间视为 0.0。"""
    return {name: (monitor.hit_rate(name) if name in monitor.report() else 0.0) for name in namespaces}


if __name__ == "__main__":
    mon = CacheMonitor(hit_rate_threshold=0.75)
    for i in range(10):
        mon.record("user_profile", hit=i % 4 != 0)
    for i in range(5):
        mon.record("embedding", hit=i < 2)
    mon.record_eviction("embedding", 3)

    print("报告:", mon.report())
    print("低命中率命名空间:", mon.underperforming())
    print("批量命中率:", summarize_hit_rates(mon, ["user_profile", "embedding", "missing"]))

"""
缓存统计指标与命中率监控模块
Auto-generated module skeleton.
"""

"""缓存统计指标与命中率监控模块（2026-12-26）。仅使用标准库。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple


@dataclass
class CacheMetrics:
    """记录缓存访问指标并计算命中率等派生统计量。

    线程安全性未保证；多线程场景请在外部加锁。
    """

    hits: int = 0
    misses: int = 0
    evictions: int = 0
    sets: int = 0
    per_key_hits: Dict[str, int] = field(default_factory=dict)
    per_key_misses: Dict[str, int] = field(default_factory=dict)

    def record_hit(self, key: str) -> None:
        """记录一次缓存命中。"""
        self.hits += 1
        self.per_key_hits[key] = self.per_key_hits.get(key, 0) + 1

    def record_miss(self, key: str) -> None:
        """记录一次缓存未命中。"""
        self.misses += 1
        self.per_key_misses[key] = self.per_key_misses.get(key, 0) + 1

    def record_set(self) -> None:
        """记录一次写入操作。"""
        self.sets += 1

    def record_eviction(self) -> None:
        """记录一次淘汰操作。"""
        self.evictions += 1

    @property
    def total(self) -> int:
        """总访问次数。"""
        return self.hits + self.misses

    @property
    def hit_rate(self) -> float:
        """整体命中率，无访问时返回 0.0。"""
        return self.hits / self.total if self.total else 0.0

    def key_hit_rate(self, key: str) -> float:
        """指定 key 的命中率。"""
        h = self.per_key_hits.get(key, 0)
        m = self.per_key_misses.get(key, 0)
        return h / (h + m) if h + m else 0.0

    def snapshot(self) -> Dict[str, object]:
        """返回可序列化的指标快照。"""
        return {
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "sets": self.sets,
            "total": self.total,
            "hit_rate": round(self.hit_rate, 4),
        }

    def reset(self) -> None:
        """清空全部统计。"""
        self.__init__()  # type: ignore[misc]


class HitRateMonitor:
    """按指标名称聚合 CacheMetrics，并支持命中率告警阈值。"""

    def __init__(self, min_hit_rate: float = 0.5, min_samples: int = 10) -> None:
        self.min_hit_rate = min_hit_rate
        self.min_samples = min_samples
        self._metrics: Dict[str, CacheMetrics] = {}

    def metrics_for(self, name: str) -> CacheMetrics:
        """获取或创建指定名称的指标对象。"""
        if name not in self._metrics:
            self._metrics[name] = CacheMetrics()
        return self._metrics[name]

    def record(self, name: str, hit: bool, key: str) -> None:
        """记录一次访问：hit 为 True 记命中，否则记未命中。"""
        m = self.metrics_for(name)
        m.record_set()
        if hit:
            m.record_hit(key)
        else:
            m.record_miss(key)

    def alerting(self) -> List[Tuple[str, float]]:
        """返回命中率低于阈值的指标列表 (name, hit_rate)。"""
        out: List[Tuple[str, float]] = []
        for name, m in self._metrics.items():
            if m.total >= self.min_samples and m.hit_rate < self.min_hit_rate:
                out.append((name, round(m.hit_rate, 4)))
        return out

    def report(self) -> Dict[str, Dict[str, object]]:
        """生成全部指标的快照报告。"""
        return {name: m.snapshot() for name, m in self._metrics.items()}

    def names(self) -> Iterable[str]:
        """返回已注册的指标名称。"""
        return tuple(self._metrics.keys())


def _demo() -> None:
    mon = HitRateMonitor(min_hit_rate=0.6, min_samples=5)
    pattern = [True, True, False, True, False, True, True, False]
    for i, hit in enumerate(pattern):
        mon.record("user_profile_cache", hit, key=f"user:{i % 3}")
    mon.record("session_cache", True, key="s1")
    mon.metrics_for("user_profile_cache").record_eviction()
    print("report:", mon.report())
    print("alerts:", mon.alerting())
    print("user:0 hit rate:", round(mon.metrics_for("user_profile_cache").key_hit_rate("user:0"), 4))


if __name__ == "__main__":
    _demo()

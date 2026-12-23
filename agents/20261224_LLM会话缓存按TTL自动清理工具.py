"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存按 TTL 自动清理工具。"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

__date__ = "2026-12-24"


@dataclass
class CacheEntry:
    """单条会话缓存记录。"""
    value: Any
    ttl: float
    created_at: float = field(default_factory=time.monotonic)

    def is_expired(self, now: Optional[float] = None) -> bool:
        """判断是否过期；ttl <= 0 视为永不过期。"""
        if self.ttl <= 0:
            return False
        return (now if now is not None else time.monotonic()) - self.created_at > self.ttl


class SessionCache:
    """带 TTL 的 LLM 会话缓存，支持惰性读取与主动清理。"""

    def __init__(self, default_ttl: float = 300.0, clock: Callable[[], float] = time.monotonic) -> None:
        self.default_ttl = default_ttl
        self._clock = clock
        self._store: Dict[str, CacheEntry] = {}
        self._hits = 0
        self._misses = 0

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """写入缓存，ttl 省略时使用默认值。"""
        self._store[key] = CacheEntry(value=value, ttl=self.default_ttl if ttl is None else ttl,
                                      created_at=self._clock())

    def get(self, key: str, default: Any = None) -> Any:
        """读取缓存，命中过期条目时顺带删除。"""
        entry = self._store.get(key)
        if entry is None:
            self._misses += 1
            return default
        if entry.is_expired(self._clock()):
            del self._store[key]
            self._misses += 1
            return default
        self._hits += 1
        return entry.value

    def purge_expired(self) -> List[str]:
        """清理所有过期条目，返回被移除的 key 列表。"""
        now = self._clock()
        expired = [k for k, e in self._store.items() if e.is_expired(now)]
        for k in expired:
            del self._store[k]
        return expired

    def __len__(self) -> int:
        return len(self._store)

    def stats(self) -> Dict[str, Any]:
        """返回命中统计与当前条目数。"""
        return {"size": len(self._store), "hits": self._hits, "misses": self._misses}


def run_cleanup_loop(cache: SessionCache, interval: float = 60.0,
                     max_rounds: Optional[int] = None) -> int:
    """按固定间隔循环清理，返回累计清理条数（max_rounds 便于测试/演示）。"""
    total, rounds = 0, 0
    while max_rounds is None or rounds < max_rounds:
        time.sleep(interval)
        total += len(cache.purge_expired())
        rounds += 1
    return total


if __name__ == '__main__':
    now = [0.0]
    cache = SessionCache(default_ttl=10.0, clock=lambda: now[0])
    cache.set("sess-1", {"prompt": "hello"})
    cache.set("sess-2", {"prompt": "world"}, ttl=30.0)
    cache.set("sess-3", {"prompt": "forever"}, ttl=0.0)
    now[0] = 15.0
    print("get sess-1:", cache.get("sess-1"))
    print("removed:", cache.purge_expired())
    cache.set("sess-4", {"prompt": "new"})
    print("stats:", cache.stats())
    print("total purged in 2 rounds:", run_cleanup_loop(cache, interval=0.01, max_rounds=2))

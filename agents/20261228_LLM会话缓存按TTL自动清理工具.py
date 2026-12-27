"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存按 TTL 自动清理工具。

日期标记: 2026-12-28
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional


@dataclass
class CacheEntry:
    """单条会话缓存记录。"""

    value: Any
    expires_at: float
    created_at: float = field(default_factory=time.time)


class SessionCache:
    """带 TTL 的 LLM 会话缓存，支持过期自动清理。

    用法:
        cache = SessionCache(default_ttl=60.0)
        cache.set("session-1", {"history": []})
        cache.get("session-1")
        cache.sweep()  # 清理过期条目
    """

    def __init__(self, default_ttl: float = 300.0, max_size: int = 1024) -> None:
        self.default_ttl: float = default_ttl
        self.max_size: int = max_size
        self._data: Dict[str, CacheEntry] = {}
        self._clock: Callable[[], float] = time.time

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """写入缓存；ttl 为秒，缺省使用 default_ttl。"""
        now = self._clock()
        lifetime = self.default_ttl if ttl is None else ttl
        if len(self._data) >= self.max_size and key not in self._data:
            self.sweep()
            if len(self._data) >= self.max_size:
                self._evict_oldest()
        self._data[key] = CacheEntry(value=value, expires_at=now + lifetime, created_at=now)

    def get(self, key: str, default: Any = None) -> Any:
        """读取缓存；已过期则删除并返回 default。"""
        entry = self._data.get(key)
        if entry is None:
            return default
        if entry.expires_at <= self._clock():
            self._data.pop(key, None)
            return default
        return entry.value

    def delete(self, key: str) -> bool:
        """删除指定键，返回是否命中。"""
        return self._data.pop(key, None) is not None

    def sweep(self) -> int:
        """清理所有过期条目，返回清理数量。"""
        now = self._clock()
        expired = [k for k, e in self._data.items() if e.expires_at <= now]
        for k in expired:
            self._data.pop(k, None)
        return len(expired)

    def _evict_oldest(self) -> None:
        """容量超限时淘汰最早创建的条目。"""
        if not self._data:
            return
        oldest = min(self._data, key=lambda k: self._data[k].created_at)
        self._data.pop(oldest, None)

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, key: str) -> bool:
        return self.get(key) is not None


def start_sweeper(cache: SessionCache, interval: float = 30.0,
                  max_rounds: Optional[int] = None) -> int:
    """周期性调用 sweep 清理过期缓存，返回累计清理条数。"""
    cleaned = 0
    rounds = 0
    while max_rounds is None or rounds < max_rounds:
        cleaned += cache.sweep()
        rounds += 1
    return cleaned


if __name__ == "__main__":
    now = [1000.0]
    cache = SessionCache(default_ttl=10.0, max_size=3)
    cache._clock = lambda: now[0]

    cache.set("a", {"role": "user", "text": "hi"})
    cache.set("b", {"role": "assistant", "text": "hello"}, ttl=5.0)
    print("初始条目:", len(cache), "| a =", cache.get("a"))

    now[0] += 6.0
    print("6 秒后 b:", cache.get("b"), "| 清理:", cache.sweep())
    now[0] += 5.0
    print("11 秒后 a:", cache.get("a"), "| 清理:", cache.sweep())
    print("剩余条目:", len(cache))

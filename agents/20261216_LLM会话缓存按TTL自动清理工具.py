"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存按 TTL 自动清理工具。日期标记 2026-12-16。"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class CacheEntry:
    """单条会话缓存记录。"""

    key: str
    value: Any
    created_at: float
    ttl: float
    last_access: float = field(default=0.0)

    @property
    def expires_at(self) -> float:
        """过期时间戳。"""
        return self.created_at + self.ttl

    def is_expired(self, now: Optional[float] = None) -> bool:
        """判断是否已过期。"""
        return (now if now is not None else time.time()) >= self.expires_at


class SessionCache:
    """带 TTL 的线程安全会话缓存，支持自动/手动清理过期条目。"""

    def __init__(self, default_ttl: float = 60.0, sweep_interval: float = 10.0) -> None:
        self._default_ttl = default_ttl
        self._sweep_interval = sweep_interval
        self._store: Dict[str, CacheEntry] = {}
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._sweeper: Optional[threading.Thread] = None

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """写入缓存条目，未指定 ttl 时使用默认值。"""
        now = time.time()
        entry = CacheEntry(key, value, now, self._default_ttl if ttl is None else ttl, now)
        with self._lock:
            self._store[key] = entry

    def get(self, key: str, default: Any = None) -> Any:
        """读取缓存，过期则删除并返回默认值。"""
        now = time.time()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return default
            if entry.is_expired(now):
                self._store.pop(key, None)
                return default
            entry.last_access = now
            return entry.value

    def delete(self, key: str) -> bool:
        """显式删除条目，返回是否存在。"""
        with self._lock:
            return self._store.pop(key, None) is not None

    def sweep(self) -> List[str]:
        """清理所有过期条目，返回被清理的 key 列表。"""
        now = time.time()
        with self._lock:
            expired = [k for k, e in self._store.items() if e.is_expired(now)]
            for k in expired:
                del self._store[k]
        return expired

    def size(self) -> int:
        """当前条目数量（含未清理的过期条目）。"""
        with self._lock:
            return len(self._store)

    def start_auto_cleanup(self, on_sweep: Optional[Callable[[List[str]], None]] = None) -> None:
        """启动后台线程，按 sweep_interval 周期清理。"""
        if self._sweeper and self._sweeper.is_alive():
            return
        self._stop_event.clear()

        def _run() -> None:
            while not self._stop_event.wait(self._sweep_interval):
                removed = self.sweep()
                if removed and on_sweep:
                    on_sweep(removed)

        self._sweeper = threading.Thread(target=_run, daemon=True, name="session-cache-sweeper")
        self._sweeper.start()

    def stop_auto_cleanup(self) -> None:
        """停止后台清理线程。"""
        self._stop_event.set()
        if self._sweeper:
            self._sweeper.join(timeout=1.0)
            self._sweeper = None


if __name__ == "__main__":
    cache = SessionCache(default_ttl=0.3, sweep_interval=0.2)
    cache.set("session:1", "hello", ttl=0.5)
    cache.set("session:2", "world", ttl=0.1)
    print("get session:1 ->", cache.get("session:1"))
    time.sleep(0.15)
    print("sweep removed:", cache.sweep())
    cache.start_auto_cleanup(on_sweep=lambda ks: print("auto removed:", ks))
    time.sleep(0.5)
    print("size after auto cleanup:", cache.size())
    cache.stop_auto_cleanup()

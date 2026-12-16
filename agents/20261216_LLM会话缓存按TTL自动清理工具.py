"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM 会话缓存 TTL 自动清理工具。日期标记: 2026-12-16。"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class SessionEntry:
    """单条会话缓存条目。"""
    session_id: str
    payload: Any
    created_at: float
    ttl: float
    last_access: float = field(default=0.0)

    def is_expired(self, now: Optional[float] = None) -> bool:
        now = time.time() if now is None else now
        return now - self.created_at >= self.ttl

    def touch(self, now: Optional[float] = None) -> None:
        self.last_access = time.time() if now is None else now


class SessionCache:
    """基于 TTL 的 LLM 会话缓存，支持自动清理过期条目。

    采用惰性清理 + 定期扫描两种策略：读写时顺带清理，另有 sweep 主动回收。
    """

    def __init__(self, default_ttl: float = 300.0, max_size: int = 1024) -> None:
        self.default_ttl = default_ttl
        self.max_size = max_size
        self._entries: Dict[str, SessionEntry] = {}
        self._expired_count: int = 0

    def set(self, session_id: str, payload: Any, ttl: Optional[float] = None) -> SessionEntry:
        """写入或覆盖会话；TTL 未指定时使用默认值。"""
        now = time.time()
        entry = SessionEntry(session_id, payload, now, ttl if ttl is not None else self.default_ttl, now)
        self._entries[session_id] = entry
        if len(self._entries) > self.max_size:
            self._evict_oldest()
        return entry

    def get(self, session_id: str) -> Optional[Any]:
        """读取会话；过期则删除并返回 None。"""
        entry = self._entries.get(session_id)
        if entry is None:
            return None
        if entry.is_expired():
            self._remove(session_id)
            return None
        entry.touch()
        return entry.payload

    def delete(self, session_id: str) -> bool:
        """显式删除会话。"""
        return self._remove(session_id)

    def sweep(self) -> int:
        """扫描并清理所有过期条目，返回清理数量。"""
        now = time.time()
        expired = [sid for sid, e in self._entries.items() if e.is_expired(now)]
        for sid in expired:
            self._remove(sid)
        return len(expired)

    def schedule_sweep(self, interval: float, callback: Optional[Callable[[int], None]] = None) -> Callable[[], int]:
        """返回一个可重复调用的清理函数，供外部调度器按 interval 周期执行。"""
        last_run = 0.0

        def _run() -> int:
            nonlocal last_run
            now = time.time()
            if now - last_run < interval:
                return 0
            last_run = now
            removed = self.sweep()
            if callback and removed:
                callback(removed)
            return removed

        return _run

    def stats(self) -> Dict[str, int]:
        """返回缓存统计信息。"""
        return {"size": len(self._entries), "expired_removed": self._expired_count}

    def _remove(self, session_id: str) -> bool:
        entry = self._entries.pop(session_id, None)
        if entry is None:
            return False
        self._expired_count += 1
        return True

    def _evict_oldest(self) -> None:
        oldest = min(self._entries.values(), key=lambda e: e.last_access)
        self._remove(oldest.session_id)


if __name__ == "__main__":
    cache = SessionCache(default_ttl=0.2, max_size=3)
    cache.set("s1", {"msg": "hello"})
    cache.set("s2", {"msg": "world"}, ttl=5.0)
    print("读取 s1:", cache.get("s1"))
    print("读取 s2:", cache.get("s2"))
    time.sleep(0.25)
    removed = cache.sweep()
    print("过期清理数量:", removed)
    print("s1 已失效:", cache.get("s1") is None)
    print("s2 仍有效:", cache.get("s2") is not None)
    print("统计:", cache.stats())

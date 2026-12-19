"""
LLM 会话缓存按 TTL 自动清理工具
Auto-generated module skeleton.
"""

"""LLM session cache with TTL-based eviction. 2026-12-20."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional


@dataclass
class CacheEntry:
    """A single cached LLM session record."""

    session_id: str
    payload: Any
    created_at: float = field(default_factory=time.monotonic)
    ttl: float = 300.0

    def is_expired(self, now: Optional[float] = None) -> bool:
        """Return True when the entry has exceeded its time-to-live."""
        return (now if now is not None else time.monotonic()) - self.created_at >= self.ttl


class SessionCache:
    """In-memory cache for LLM conversation sessions with TTL auto-cleanup."""

    def __init__(self, default_ttl: float = 300.0, max_size: int = 1024,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._entries: Dict[str, CacheEntry] = {}
        self._default_ttl = default_ttl
        self._max_size = max_size
        self._clock = clock

    def put(self, session_id: str, payload: Any, ttl: Optional[float] = None) -> None:
        """Store or refresh a session payload with the given or default TTL."""
        self._entries[session_id] = CacheEntry(
            session_id, payload, self._clock(), ttl if ttl is not None else self._default_ttl
        )
        self._evict_if_needed()

    def get(self, session_id: str) -> Optional[Any]:
        """Fetch a session payload, returning None if missing or expired."""
        entry = self._entries.get(session_id)
        if entry is None:
            return None
        if entry.is_expired(self._clock()):
            del self._entries[session_id]
            return None
        return entry.payload

    def cleanup(self) -> int:
        """Remove all expired entries and return the number removed."""
        now = self._clock()
        expired = [k for k, v in self._entries.items() if v.is_expired(now)]
        for key in expired:
            del self._entries[key]
        return len(expired)

    def _evict_if_needed(self) -> None:
        """Drop oldest entries when the cache exceeds its maximum size."""
        while len(self._entries) > self._max_size:
            oldest = min(self._entries.values(), key=lambda e: e.created_at)
            del self._entries[oldest.session_id]

    def __len__(self) -> int:
        return len(self._entries)


if __name__ == '__main__':
    cache = SessionCache(default_ttl=0.2, max_size=3)
    cache.put('s1', {'messages': ['hi']})
    cache.put('s2', {'messages': ['hello']}, ttl=0.05)
    print('s1 before expiry:', cache.get('s1'))
    time.sleep(0.08)
    print('s2 after expiry:', cache.get('s2'))
    time.sleep(0.15)
    removed = cache.cleanup()
    print('cleanup removed:', removed, 'remaining:', len(cache))

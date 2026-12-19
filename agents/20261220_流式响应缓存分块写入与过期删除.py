"""
流式响应缓存分块写入与过期删除
Auto-generated module skeleton.
"""

from __future__ import annotations

import time
from typing import Callable, Dict, Iterator, List, Optional


class StreamingCache:
    """流式响应缓存：按分块追加写入，支持 TTL 过期自动删除。"""

    def __init__(self, ttl: float = 30.0, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl
        self._clock = clock
        self._chunks: Dict[str, List[str]] = {}
        self._expire_at: Dict[str, float] = {}

    def _purge(self, key: str) -> None:
        deadline = self._expire_at.get(key)
        if deadline is not None and self._clock() >= deadline:
            self._chunks.pop(key, None)
            self._expire_at.pop(key, None)

    def purge_expired(self) -> int:
        """清理所有已过期条目，返回被删除的数量。"""
        now = self._clock()
        expired = [k for k, t in self._expire_at.items() if now >= t]
        for k in expired:
            self._chunks.pop(k, None)
            self._expire_at.pop(k, None)
        return len(expired)

    def write_chunk(self, key: str, chunk: str) -> None:
        """追加写入一个响应分块，并刷新该键的过期时间。"""
        self._purge(key)
        self._chunks.setdefault(key, []).append(chunk)
        self._expire_at[key] = self._clock() + self._ttl

    def read(self, key: str) -> Optional[str]:
        """读取已缓存的完整响应，过期则返回 None。"""
        self._purge(key)
        parts = self._chunks.get(key)
        return "".join(parts) if parts is not None else None

    def stream(self, key: str) -> Iterator[str]:
        """以生成器方式逐块读取缓存内容。"""
        self._purge(key)
        for chunk in list(self._chunks.get(key, [])):
            yield chunk

    def keys(self) -> List[str]:
        """返回当前未过期的所有缓存键。"""
        self.purge_expired()
        return list(self._chunks.keys())


if __name__ == "__main__":
    fake_now = [0.0]
    cache = StreamingCache(ttl=10.0, clock=lambda: fake_now[0])

    for piece in ["Hello", ", ", "streaming", " cache!"]:
        cache.write_chunk("resp-1", piece)
        fake_now[0] += 2.0

    print("stream:", list(cache.stream("resp-1")))
    print("read:", cache.read("resp-1"))
    print("keys:", cache.keys())

    fake_now[0] += 5.0  # 超过 TTL
    print("expired count:", cache.purge_expired())
    print("read after expiry:", cache.read("resp-1"))

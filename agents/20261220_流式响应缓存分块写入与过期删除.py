"""
流式响应缓存分块写入与过期删除
Auto-generated module skeleton.
"""

"""流式响应缓存分块写入与过期删除模块。日期标记: 2026-12-20"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ChunkEntry:
    """缓存中的单个分块条目。"""
    key: str
    data: bytes
    created_at: float
    expires_at: Optional[float] = None

    def is_expired(self, now: Optional[float] = None) -> bool:
        """判断该分块是否已过期。"""
        if self.expires_at is None:
            return False
        return (now if now is not None else time.time()) >= self.expires_at


class StreamingChunkCache:
    """支持流式分块写入与过期删除的缓存。

    每个 key 对应一条数据流，分块按写入顺序追加；
    过期条目可在写入或读取时被惰性清理。
    """

    def __init__(self, default_ttl: Optional[float] = 60.0) -> None:
        self._default_ttl = default_ttl
        self._streams: Dict[str, List[ChunkEntry]] = {}

    def write_chunk(self, key: str, chunk: bytes, ttl: Optional[float] = None) -> ChunkEntry:
        """向指定 key 的流追加一个分块，并返回该条目。"""
        now = time.time()
        self.purge_expired(now)
        effective_ttl = self._default_ttl if ttl is None else ttl
        expires_at = None if effective_ttl is None else now + effective_ttl
        entry = ChunkEntry(key=key, data=chunk, created_at=now, expires_at=expires_at)
        self._streams.setdefault(key, []).append(entry)
        return entry

    def read_stream(self, key: str) -> bytes:
        """读取并拼接指定 key 下所有未过期分块的数据。"""
        now = time.time()
        self.purge_expired(now)
        chunks: List[ChunkEntry] = self._streams.get(key, [])
        return b"".join(c.data for c in chunks if not c.is_expired(now))

    def purge_expired(self, now: Optional[float] = None) -> int:
        """删除所有已过期分块，返回被删除的分块数量。"""
        now = now if now is not None else time.time()
        removed = 0
        for key in list(self._streams.keys()):
            entries = self._streams[key]
            alive = [e for e in entries if not e.is_expired(now)]
            removed += len(entries) - len(alive)
            if alive:
                self._streams[key] = alive
            else:
                del self._streams[key]
        return removed

    def stats(self) -> Dict[str, int]:
        """返回当前缓存规模统计信息。"""
        self.purge_expired()
        return {
            "streams": len(self._streams),
            "chunks": sum(len(v) for v in self._streams.values()),
        }


if __name__ == "__main__":
    cache = StreamingChunkCache(default_ttl=0.1)
    cache.write_chunk("resp-1", b"hello ")
    cache.write_chunk("resp-1", b"streaming ")
    cache.write_chunk("resp-1", b"cache")
    print("stream:", cache.read_stream("resp-1"))
    print("stats before expiry:", cache.stats())
    time.sleep(0.2)
    print("purged:", cache.purge_expired())
    print("stats after expiry:", cache.stats())

"""
前缀 KV 缓存分段压缩与合并
Auto-generated module skeleton.
"""

"""前缀 KV 缓存分段压缩与合并 (2026-12-24)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

KV = Tuple[List[float], List[float]]


@dataclass
class Segment:
    """一段连续 token 的 KV 缓存。"""

    tokens: Tuple[int, ...]
    kv: KV
    ref: int = 0

    def __len__(self) -> int:
        return len(self.tokens)

    def compress(self, keep: int) -> "Segment":
        """把维度特征按均值池化压缩到 keep 维。"""
        def pool(v: List[float]) -> List[float]:
            step = max(1, len(v) // keep)
            return [sum(v[i:i + step]) / len(v[i:i + step])
                    for i in range(0, len(v), step)][:keep]
        return Segment(self.tokens, (pool(self.kv[0]), pool(self.kv[1])), self.ref)


class PrefixKVCache:
    """前缀 KV 缓存：按 token 前缀分段存储，支持压缩与合并。"""

    def __init__(self, max_segments: int = 16) -> None:
        self.max_segments = max_segments
        self.segments: List[Segment] = []
        self.index: Dict[Tuple[int, ...], Segment] = {}

    def put(self, tokens: Sequence[int], kv: KV) -> Segment:
        """写入一段 KV；若前缀已存在则复用旧段引用。"""
        key = tuple(tokens)
        if key in self.index:
            self.index[key].ref += 1
            return self.index[key]
        seg = Segment(key, kv, ref=1)
        self.segments.append(seg)
        self.index[key] = seg
        if len(self.segments) > self.max_segments:
            self._evict()
        return seg

    def _evict(self) -> None:
        """按引用计数最少淘汰一段，并释放索引。"""
        victim = min(self.segments, key=lambda s: s.ref)
        self.segments.remove(victim)
        self.index.pop(victim.tokens, None)

    def merge(self, keep: int | None = None) -> Segment:
        """把全部段合并为一段；keep 非空时对合并结果做维度压缩。"""
        if not self.segments:
            return Segment((), ([], []))
        tokens: Tuple[int, ...] = tuple(
            t for s in self.segments for t in s.tokens)
        k = [x for s in self.segments for x in s.kv[0]]
        v = [x for s in self.segments for x in s.kv[1]]
        merged = Segment(tokens, (k, v), ref=sum(s.ref for s in self.segments))
        if keep:
            merged = merged.compress(keep)
        self.segments = [merged]
        self.index = {merged.tokens: merged}
        return merged

    def stats(self) -> Dict[str, int]:
        return {"segments": len(self.segments),
                "tokens": sum(len(s) for s in self.segments)}


if __name__ == '__main__':
    cache = PrefixKVCache(max_segments=4)
    for i in range(6):
        toks = list(range(i, i + 3))
        kv = ([float(i)] * 8, [float(i + 1)] * 8)
        cache.put(toks, kv)
    print("stats:", cache.stats())
    seg = cache.merge(keep=4)
    print("merged tokens:", len(seg), "dim:", len(seg.kv[0]), "ref:", seg.ref)
    print("after merge:", cache.stats())

"""
前缀 KV 缓存分段压缩与合并
Auto-generated module skeleton.
"""

"""Prefix KV cache segmented compression and merging (2026-12-21)."""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

Vector = Tuple[float, ...]


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _mean(vecs: Sequence[Sequence[float]]) -> Vector:
    n = len(vecs)
    return tuple(sum(v[i] for v in vecs) / n for i in range(len(vecs[0])))


@dataclass
class Segment:
    """A contiguous token range of KV cache with a centroid vector."""

    start: int
    end: int
    keys: List[Vector]
    values: List[Vector]
    compressed: bool = False

    @property
    def length(self) -> int:
        return self.end - self.start

    def centroid(self) -> Vector:
        """代表该分段的平均 key 向量。"""
        return _mean(self.keys) if self.keys else ()

    def compress(self) -> None:
        """把分段内所有 KV 合并为单个均值向量，标记为已压缩。"""
        if self.keys:
            self.keys = [_mean(self.keys)]
            self.values = [_mean(self.values)]
            self.compressed = True


class PrefixKVCache:
    """按前缀分段管理 KV 缓存，支持分段压缩与相邻合并。

    每个 Segment 覆盖 [start, end) 的 token 区间；压缩后分段只保留
    一个均值 key/value，用于降低长前缀驻留显存。
    """

    def __init__(self, dim: int, capacity: int = 1024) -> None:
        self.dim = dim
        self.capacity = capacity
        self._segments: Dict[str, Segment] = {}

    def put(self, prefix_id: str, keys: List[Vector], values: List[Vector]) -> Segment:
        """写入一段 KV 数据；若 prefix_id 已存在则追加到末尾。"""
        if len(keys) != len(values):
            raise ValueError("keys and values length mismatch")
        seg = self._segments.get(prefix_id)
        start = seg.end if seg else 0
        new = Segment(start, start + len(keys), list(keys), list(values))
        if seg and not seg.compressed:
            seg.end = new.end
            seg.keys.extend(new.keys)
            seg.values.extend(new.values)
            return seg
        self._segments[prefix_id] = new
        return new

    def get(self, prefix_id: str) -> Segment | None:
        """取出某前缀的分段；不存在时返回 None。"""
        return self._segments.get(prefix_id)

    def compress(self, prefix_id: str, max_len: int = 1) -> int:
        """当分段长度超过 max_len 时压缩，返回被压缩的段数。"""
        seg = self._segments.get(prefix_id)
        if not seg or seg.compressed or seg.length <= max_len:
            return 0
        seg.compress()
        return 1

    def merge_similar(self, prefix_id: str, threshold: float = 0.98) -> int:
        """把相邻且质心余弦相似度高于阈值的前缀分段合并。"""
        seg = self._segments.get(prefix_id)
        if not seg:
            return 0
        merged = 0
        segs = self._segments
        names = [k for k, v in segs.items() if k != prefix_id]
        for name in names:
            other = segs[name]
            if _cosine(seg.centroid(), other.centroid()) >= threshold:
                seg.end = max(seg.end, other.end)
                if not seg.compressed and not other.compressed:
                    seg.keys.extend(other.keys)
                    seg.values.extend(other.values)
                del segs[name]
                merged += 1
        return merged

    def stats(self) -> Dict[str, Tuple[int, bool]]:
        """返回每个前缀分段的长度与压缩状态。"""
        return {k: (v.length, v.compressed) for k, v in self._segments.items()}

    @staticmethod
    def hash_prefix(tokens: Sequence[int]) -> str:
        """为 token 前缀生成稳定的缓存键。"""
        return hashlib.sha1(",".join(map(str, tokens)).encode()).hexdigest()[:12]


if __name__ == "__main__":
    cache = PrefixKVCache(dim=3)
    pid = PrefixKVCache.hash_prefix([1, 2, 3, 4])
    cache.put(pid, [(1.0, 0.0, 0.0), (0.9, 0.1, 0.0)], [(1.0, 1.0, 0.0), (0.8, 0.9, 0.1)])
    cache.put(pid, [(0.95, 0.05, 0.0)], [(0.9, 0.95, 0.05)])
    print("before:", cache.stats())
    print("compressed:", cache.compress(pid, max_len=2))
    print("after:", cache.stats())

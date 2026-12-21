"""
前缀 KV 缓存分段压缩与合并
Auto-generated module skeleton.
"""

"""Prefix KV cache segmented compression and merging (2026-12-21)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple


@dataclass
class KVSegment:
    """One contiguous prefix segment of a KV cache."""

    prefix_len: int
    layer_id: int
    data: Tuple[float, ...]

    def size(self) -> int:
        """Number of scalar entries held by this segment."""
        return len(self.data)


@dataclass
class SegmentedKVCache:
    """Stores prefix KV data as segments and merges adjacent ones.

    Compression groups neighbouring segments that share a layer into a
    single block once they exceed ``max_segments``, keeping memory bounded.
    """

    max_segments: int = 8
    segments: List[KVSegment] = field(default_factory=list)

    def add(self, prefix_len: int, layer_id: int, data: Sequence[float]) -> None:
        """Append a KV segment and trigger compression when over budget."""
        self.segments.append(KVSegment(prefix_len, layer_id, tuple(data)))
        if len(self.segments) > self.max_segments:
            self.compress()

    def compress(self) -> None:
        """Merge adjacent same-layer segments, then drop redundant prefixes."""
        merged: List[KVSegment] = []
        for seg in self.segments:
            if merged and merged[-1].layer_id == seg.layer_id:
                prev = merged[-1]
                merged[-1] = KVSegment(
                    prev.prefix_len + seg.prefix_len,
                    seg.layer_id,
                    prev.data + seg.data,
                )
            else:
                merged.append(seg)
        self.segments = merged[: self.max_segments]

    def by_layer(self) -> Dict[int, int]:
        """Total stored scalar count per layer id."""
        out: Dict[int, int] = {}
        for seg in self.segments:
            out[seg.layer_id] = out.get(seg.layer_id, 0) + seg.size()
        return out

    def total_size(self) -> int:
        """Total scalar entries across all segments."""
        return sum(seg.size() for seg in self.segments)


if __name__ == "__main__":
    cache = SegmentedKVCache(max_segments=3)
    for i in range(5):
        cache.add(prefix_len=4, layer_id=i % 2, data=[float(i)] * 4)
    print("segments:", len(cache.segments))
    print("per-layer:", cache.by_layer())
    print("total size:", cache.total_size())

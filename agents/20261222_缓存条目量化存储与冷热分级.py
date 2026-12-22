"""
缓存条目量化存储与冷热分级
Auto-generated module skeleton.
"""

"""Cache entry quantized storage with hot/cold tiering. 2026-12-22."""

from __future__ import annotations

from typing import Dict, List, Tuple

_HOT_LIMIT = 3


class QuantizedCache:
    """Store cache entries with quantized payloads and hot/cold tiering.

    Values are downscaled to 8-bit levels on write to save memory, and
    entries are promoted to hot tier on frequent access while cold ones
    are evicted first.
    """

    def __init__(self, levels: int = 256, max_entries: int = 8) -> None:
        self.levels = max(2, levels)
        self.max_entries = max(1, max_entries)
        self._hot: Dict[str, Tuple[int, int]] = {}
        self._cold: Dict[str, Tuple[int, int]] = {}

    def _quantize(self, value: float, lo: float, hi: float) -> int:
        if hi <= lo:
            return 0
        ratio = (value - lo) / (hi - lo)
        return int(max(0, min(self.levels - 1, round(ratio * (self.levels - 1)))))

    def _dequantize(self, q: int, lo: float, hi: float) -> float:
        return lo + (q / (self.levels - 1)) * (hi - lo)

    def put(self, key: str, value: float, lo: float = 0.0, hi: float = 1.0) -> None:
        """Insert a value as a quantized entry, evicting a cold entry if needed."""
        q = self._quantize(value, lo, hi)
        entry = (q, lo)  # hi derived from levels; stored lo for decode sanity
        self._hot[key] = entry
        self._cold.pop(key, None)
        self._rebalance()

    def get(self, key: str, hi: float = 1.0) -> float | None:
        """Read a value, promoting the entry to hot tier."""
        entry = self._hot.pop(key, None) or self._cold.pop(key, None)
        if entry is None:
            return None
        self._hot[key] = entry
        self._rebalance()
        return self._dequantize(entry[0], entry[1], hi)

    def _rebalance(self) -> None:
        while len(self._hot) > _HOT_LIMIT:
            oldest = next(iter(self._hot))
            self._cold[oldest] = self._hot.pop(oldest)
        while len(self._hot) + len(self._cold) > self.max_entries:
            if self._cold:
                self._cold.pop(next(iter(self._cold)))
            else:
                self._hot.pop(next(iter(self._hot)))

    def tiers(self) -> Tuple[List[str], List[str]]:
        """Return (hot_keys, cold_keys) for inspection."""
        return list(self._hot), list(self._cold)


if __name__ == "__main__":
    cache = QuantizedCache(levels=64, max_entries=5)
    for i in range(6):
        cache.put(f"k{i}", i / 5.0, lo=0.0, hi=1.0)
    print("get k0 ->", round(cache.get("k0") or 0.0, 4))
    print("get missing ->", cache.get("nope"))
    print("tiers:", cache.tiers())

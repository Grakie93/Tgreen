"""
提示词模板缓存哈希键规范化压缩
Auto-generated module skeleton.
"""

"""Canonical hash-key builder for prompt-template caches. 2026-12-28."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Mapping, Sequence

__all__ = ["PromptKeyNormalizer", "CacheKey"]


@dataclass(frozen=True, slots=True)
class CacheKey:
    """Immutable cache key: canonical digest plus human-readable fingerprint."""
    digest: str
    fingerprint: str

    def __str__(self) -> str:
        return f"{self.fingerprint}:{self.digest[:16]}"


@dataclass(slots=True)
class PromptKeyNormalizer:
    """Build stable cache keys from prompt templates by normalizing and compressing them.

    Normalization rules: whitespace runs collapse to one space, surrounding whitespace
    is trimmed, key ordering is canonicalized, and volatile fields are dropped.
    """
    algo: str = "blake2b"
    digest_size: int = 16
    drop_fields: frozenset[str] = field(default_factory=lambda: frozenset({"timestamp", "request_id", "trace_id"}))
    _key_map: Dict[str, CacheKey] = field(default_factory=dict, init=False, repr=False)

    def _canon(self, value: Any) -> Any:
        if value is None or isinstance(value, (bool, int, float)):
            return value
        if isinstance(value, str):
            return " ".join(value.split())
        if isinstance(value, Mapping):
            return {str(k): self._canon(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))
                    if str(k) not in self.drop_fields}
        if isinstance(value, (list, tuple, set, frozenset)):
            items = [self._canon(v) for v in value]
            return items if isinstance(value, (list, tuple)) else sorted(items, key=repr)
        return repr(value)

    def key(self, template: str, variables: Mapping[str, Any] | None = None,
            *, version: str = "v1") -> CacheKey:
        """Return a CacheKey for template + variables, memoized per normalized payload."""
        payload = {"tpl": self._canon(template), "vars": self._canon(dict(variables or {})), "v": version}
        fingerprint = repr(payload)
        cached = self._key_map.get(fingerprint)
        if cached is not None:
            return cached
        h = hashlib.new(self.algo, digest_size=self.digest_size)
        h.update(fingerprint.encode("utf-8", "surrogatepass"))
        key = CacheKey(digest=h.hexdigest(), fingerprint=f"tpl-{version}")
        self._key_map[fingerprint] = key
        return key

    def batch(self, items: Iterable[tuple[str, Mapping[str, Any] | None]]) -> list[CacheKey]:
        """Normalize a stream of (template, variables) pairs, preserving order."""
        return [self.key(t, v) for t, v in items]

    def stats(self) -> Dict[str, int]:
        """Observability: number of distinct keys retained."""
        return {"keys": len(self._key_map)}


def _demo() -> None:
    n = PromptKeyNormalizer()
    a = n.key("  Summarize {{topic}}  \n", {"topic": "Go  concurrency", "request_id": "abc"})
    b = n.key("Summarize {{topic}}", {"topic": "Go concurrency", "trace_id": "xyz"})
    c = n.key("Summarize {{topic}}", {"topic": "Go concurrency", "lang": "en"})
    assert a == b, "volatile fields and spacing must not change the key"
    assert a != c, "semantic variables must change the key"
    for k in n.batch([("Q: {{q}}", {"q": "1"}), ("Q: {{q}}", {"q": "2"})]):
        print(k)
    print("stats:", n.stats())


if __name__ == "__main__":
    _demo()

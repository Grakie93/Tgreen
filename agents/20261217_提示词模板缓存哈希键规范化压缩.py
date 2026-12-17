"""
提示词模板缓存哈希键规范化压缩
Auto-generated module skeleton.
"""

"""Prompt template cache hash-key normalization & compression (2026-12-17)."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Tuple

_WS_RE = re.compile(r"\s+")
_PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


@dataclass(frozen=True)
class CacheKey:
    """A normalized, compressed cache key for a prompt template."""

    template_digest: str
    var_names: Tuple[str, ...]
    raw_size: int = field(default=0, compare=False)

    def __str__(self) -> str:
        return f"{self.template_digest[:12]}:{','.join(self.var_names)}"


class PromptTemplateCache:
    """Normalizes prompt templates into stable keys and memoizes rendered output.

    Normalization: collapse whitespace, trim edges, lower-case placeholder names.
    Compression: SHA-256 digest of the normalized body plus the sorted variable set,
    so semantically identical templates share one cache entry.
    """

    def __init__(self, max_entries: int = 1024) -> None:
        if max_entries <= 0:
            raise ValueError("max_entries must be positive")
        self._max_entries = max_entries
        self._store: Dict[CacheKey, str] = {}

    @staticmethod
    def normalize(template: str) -> str:
        """Collapse redundant whitespace and canonicalize placeholder names."""
        text = _WS_RE.sub(" ", template).strip()
        return _PLACEHOLDER_RE.sub(
            lambda m: "{{" + m.group(1).lower() + "}}", text
        )

    @staticmethod
    def variables(template: str) -> Tuple[str, ...]:
        """Return the sorted, de-duplicated placeholder names in a template."""
        return tuple(sorted({m.group(1).lower() for m in _PLACEHOLDER_RE.finditer(template)}))

    def make_key(self, template: str) -> CacheKey:
        """Build the compressed cache key for a template."""
        norm = self.normalize(template)
        digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()
        return CacheKey(digest, self.variables(norm), raw_size=len(template))

    def get(self, template: str) -> str | None:
        """Return the cached normalized template if present."""
        return self._store.get(self.make_key(template))

    def put(self, template: str) -> CacheKey:
        """Store the normalized template, evicting oldest entry when full."""
        key = self.make_key(template)
        if key not in self._store and len(self._store) >= self._max_entries:
            self._store.pop(next(iter(self._store)))
        self._store[key] = self.normalize(template)
        return key

    def resolve(self, template: str) -> Tuple[str, CacheKey]:
        """Return the normalized template and its key, populating the cache."""
        key = self.make_key(template)
        cached = self._store.get(key)
        if cached is None:
            self.put(template)
            cached = self._store[key]
        return cached, key

    def __len__(self) -> int:
        return len(self._store)

    def keys(self) -> Iterable[CacheKey]:
        return self._store.keys()


if __name__ == "__main__":
    cache = PromptTemplateCache(max_entries=4)
    a = "Hello   {{ User }},  welcome!\n"
    b = "Hello {{user}}, welcome!"
    ca, ka = cache.resolve(a)
    cb, kb = cache.resolve(b)
    assert ka == kb and ca == cb, "normalized keys should collide"
    print("key:", ka)
    print("normalized:", repr(ca))
    print("entries:", len(cache))
    cache.put("Another {{  name  }} template")
    print("entries after second template:", len(cache))

"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果的结构化解析与重试策略模块 (2026-12-22)。"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class ParseResult:
    """结构化解析结果。"""
    ok: bool
    data: Any = None
    error: Optional[str] = None
    attempts: int = 0


class ResultParser:
    """解析工具返回结果并在失败时按策略重试。

    支持从原始字符串或 dict 中抽取 JSON 片段，可配置最大重试次数、
    退避基数与解析/重试回调，便于在 Agent 工具调度中复用。
    """

    def __init__(
        self,
        max_attempts: int = 3,
        backoff: float = 0.1,
        extractor: Optional[Callable[[str], str]] = None,
    ) -> None:
        self.max_attempts = max(1, max_attempts)
        self.backoff = backoff
        self.extractor = extractor or self._default_extract

    @staticmethod
    def _default_extract(raw: str) -> str:
        """从可能夹杂说明文字的返回中截取首个 JSON 片段。"""
        text = raw.strip()
        for start, end in (("{", "}"), ("[", "]")):
            i, j = text.find(start), text.rfind(end)
            if 0 <= i < j:
                return text[i : j + 1]
        return text

    def parse_once(self, payload: Any) -> ParseResult:
        """单次解析，失败返回 ok=False 与错误信息。"""
        if isinstance(payload, (dict, list)):
            return ParseResult(True, payload, attempts=1)
        if not isinstance(payload, str):
            return ParseResult(False, None, f"unsupported type: {type(payload).__name__}", 1)
        try:
            return ParseResult(True, json.loads(self.extractor(payload)), attempts=1)
        except Exception as exc:  # noqa: BLE001
            return ParseResult(False, None, f"{type(exc).__name__}: {exc}", 1)

    def parse_with_retry(
        self,
        fetch: Callable[[], Any],
        on_retry: Optional[Callable[[int, str], None]] = None,
    ) -> ParseResult:
        """循环拉取并解析，按指数退避重试直到成功或耗尽次数。"""
        last = ParseResult(False, None, "no attempt", 0)
        for attempt in range(1, self.max_attempts + 1):
            try:
                last = self.parse_once(fetch())
            except Exception as exc:  # noqa: BLE001
                last = ParseResult(False, None, f"fetch failed: {exc}", attempt)
            last.attempts = attempt
            if last.ok:
                return last
            if attempt < self.max_attempts:
                if on_retry:
                    on_retry(attempt, last.error or "")
                time.sleep(self.backoff * (2 ** (attempt - 1)))
        return last


if __name__ == "__main__":
    attempts: list[int] = [0]

    def fake_tool() -> str:
        attempts[0] += 1
        return 'result: {"name": "demo", "value": 42}' if attempts[0] > 1 else "not json"

    parser = ResultParser(max_attempts=3, backoff=0.01)
    res = parser.parse_with_retry(fake_tool, on_retry=lambda n, e: print(f"retry #{n}: {e}"))
    print(f"ok={res.ok} attempts={res.attempts} data={res.data} error={res.error}")

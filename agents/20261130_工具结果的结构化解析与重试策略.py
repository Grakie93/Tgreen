"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果结构化解析与重试策略模块 (2026-11-30)。"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass
class ParseResult:
    """单次工具调用结果。ok 表示解析是否成功，value 是结构化数据。"""
    ok: bool
    value: Any = None
    error: Optional[str] = None


class ToolResultParser:
    """将工具返回的原始字符串解析为结构化数据，失败时按策略重试。

    - parse: 尝试把 JSON 字符串解析为 dict/list。
    - run_with_retry: 调用工具函数，解析结果，失败则重试。
    """

    def __init__(self, max_retries: int = 2, backoff: Callable[[int], float] | None = None) -> None:
        self.max_retries = max_retries
        self.backoff = backoff or (lambda attempt: 0.0)

    def parse(self, raw: str) -> ParseResult:
        """解析原始字符串。空串或非 JSON 视为失败。"""
        if not raw or not raw.strip():
            return ParseResult(False, error="empty response")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            return ParseResult(False, error=f"invalid json: {exc.msg}")
        if not isinstance(data, (dict, list)):
            return ParseResult(False, error="json root must be object or array")
        return ParseResult(True, value=data)

    def validate(self, data: Any, required: List[str]) -> Tuple[bool, Optional[str]]:
        """校验结构化数据是否包含必需字段。"""
        if not isinstance(data, dict):
            return False, "expected object for field validation"
        missing = [k for k in required if k not in data]
        return (not missing, f"missing fields: {missing}" if missing else None)

    def run_with_retry(
        self,
        tool: Callable[[], str],
        required: Optional[List[str]] = None,
    ) -> Tuple[ParseResult, int]:
        """执行工具并解析，返回 (结果, 实际尝试次数)。"""
        last: ParseResult = ParseResult(False, error="not executed")
        for attempt in range(self.max_retries + 1):
            raw = tool()
            result = self.parse(raw)
            if result.ok and required:
                valid, err = self.validate(result.value, required)
                if not valid:
                    result = ParseResult(False, error=err)
            if result.ok:
                return result, attempt + 1
            last = result
            if attempt < self.max_retries:
                delay = self.backoff(attempt)
                if delay > 0:
                    import time
                    time.sleep(delay)
        return last, self.max_retries + 1


if __name__ == "__main__":
    # 演示：前两次返回坏数据，第三次成功，带字段校验
    responses = iter(["not-json", '{"status": "ok"}', '{"status": "ok", "items": [1, 2, 3]}'])
    parser = ToolResultParser(max_retries=2, backoff=lambda a: 0.0)
    result, attempts = parser.run_with_retry(lambda: next(responses), required=["status", "items"])
    print(f"ok={result.ok} attempts={attempts} value={result.value} error={result.error}")

    # 演示：始终失败，耗尽重试
    bad, attempts2 = parser.run_with_retry(lambda: "boom")
    print(f"ok={bad.ok} attempts={attempts2} error={bad.error}")

"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果结构化解析与重试策略模块，2026-12-09。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class ParseResult:
    """结构化解析结果。"""
    ok: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    attempts: int = 0


class ToolResultParser:
    """解析工具返回结果，带校验与重试策略。

    fetcher 每次调用返回原始字符串；解析失败时按 max_retries 重试。
    """

    def __init__(self, fetcher: Callable[[], str], validator: Callable[[Dict[str, Any]], bool],
                 max_retries: int = 3, required_keys: Optional[List[str]] = None) -> None:
        self.fetcher = fetcher
        self.validator = validator
        self.max_retries = max_retries
        self.required_keys = required_keys or []

    def _parse_once(self) -> ParseResult:
        """执行一次抓取与解析。"""
        raw = self.fetcher()
        if raw is None:
            return ParseResult(ok=False, error="空响应")
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, TypeError) as exc:
            return ParseResult(ok=False, error=f"JSON 解析失败: {exc}")
        if not isinstance(data, dict):
            return ParseResult(ok=False, error="结果不是对象")
        missing = [k for k in self.required_keys if k not in data]
        if missing:
            return ParseResult(ok=False, data=data, error=f"缺少字段: {missing}")
        if not self.validator(data):
            return ParseResult(ok=False, data=data, error="校验未通过")
        return ParseResult(ok=True, data=data)

    def run(self) -> ParseResult:
        """按重试策略执行解析。"""
        last: ParseResult = ParseResult(ok=False, error="未执行")
        for attempt in range(1, self.max_retries + 1):
            last = self._parse_once()
            last.attempts = attempt
            if last.ok:
                return last
        return last


if __name__ == "__main__":
    responses = iter(['bad json', '{"name": "x"}', '{"name": "demo", "value": 42}'])
    parser = ToolResultParser(
        fetcher=lambda: next(responses),
        validator=lambda d: d.get("value", 0) > 0,
        max_retries=3,
        required_keys=["name", "value"],
    )
    res = parser.run()
    print(f"成功={res.ok} 尝试={res.attempts} 数据={res.data} 错误={res.error}")

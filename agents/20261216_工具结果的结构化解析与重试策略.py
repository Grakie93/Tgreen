"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""工具结果的结构化解析与重试策略。

日期标记: 2026-12-16
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Generic, Optional, TypeVar

T = TypeVar("T")


class ParseError(ValueError):
    """结果无法被解析为期望结构时抛出。"""


@dataclass
class RetryPolicy:
    """重试策略配置。"""

    max_attempts: int = 3
    base_delay: float = 0.1
    backoff: float = 2.0
    retry_on: tuple[type[BaseException], ...] = (ParseError, TimeoutError)

    def delay_for(self, attempt: int) -> float:
        """第 attempt 次失败后的等待秒数（attempt 从 1 开始）。"""
        return self.base_delay * (self.backoff ** (attempt - 1))


@dataclass
class ParseResult(Generic[T]):
    """一次解析尝试的结果。"""

    ok: bool
    value: Optional[T] = None
    error: Optional[str] = None
    attempts: int = 1
    history: list[str] = field(default_factory=list)


class StructuredToolClient:
    """调用工具并把原始结果解析为结构化对象，失败时按策略重试。"""

    def __init__(
        self,
        caller: Callable[[str, dict[str, Any]], str],
        parser: Callable[[str], T],
        policy: Optional[RetryPolicy] = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._caller = caller
        self._parser = parser
        self._policy = policy or RetryPolicy()
        self._sleep = sleep

    def invoke(self, name: str, payload: dict[str, Any]) -> ParseResult[T]:
        """执行工具调用；仅对策略声明的异常重试。"""
        policy = self._policy
        history: list[str] = []
        for attempt in range(1, policy.max_attempts + 1):
            try:
                raw = self._caller(name, payload)
                value = self._parser(raw)
                return ParseResult(True, value, None, attempt, history)
            except policy.retry_on as exc:
                history.append(f"attempt {attempt}: {type(exc).__name__}: {exc}")
                if attempt == policy.max_attempts:
                    break
                self._sleep(policy.delay_for(attempt))
        return ParseResult(False, None, history[-1] if history else None,
                           policy.max_attempts, history)


def parse_json_object(raw: str) -> dict[str, Any]:
    """把工具返回的文本解析为 JSON 对象，失败抛 ParseError。"""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ParseError(f"invalid json: {exc}") from exc
    if not isinstance(data, dict):
        raise ParseError(f"expected object, got {type(data).__name__}")
    return data


if __name__ == "__main__":
    flaky = {"n": 0}

    def fake_tool(name: str, payload: dict[str, Any]) -> str:
        flaky["n"] += 1
        if flaky["n"] < 3:
            return "not-json"
        return json.dumps({"tool": name, "echo": payload, "n": flaky["n"]})

    client = StructuredToolClient(fake_tool, parse_json_object,
                                  RetryPolicy(max_attempts=3, base_delay=0.0),
                                  sleep=lambda _: None)
    result = client.invoke("search", {"q": "agent"})
    print("ok:", result.ok, "attempts:", result.attempts, "value:", result.value)
    print("history:", result.history)

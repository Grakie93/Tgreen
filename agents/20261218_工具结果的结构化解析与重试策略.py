"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

"""Structured parsing and retry strategy for tool results. 2026-12-18."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class ParseError(ValueError):
    """Raised when a tool result cannot be parsed into the expected shape."""


@dataclass
class RetryPolicy:
    """Retry configuration: max attempts and exponential backoff with jitter."""
    max_attempts: int = 3
    base_delay: float = 0.05
    backoff: float = 2.0
    max_delay: float = 1.0
    jitter: float = 0.01
    retry_on: tuple[type[BaseException], ...] = (ParseError, TimeoutError)

    def delay_for(self, attempt: int) -> float:
        """Compute delay before the given (1-based) attempt."""
        raw = min(self.base_delay * (self.backoff ** (attempt - 1)), self.max_delay)
        return raw + (self.jitter * attempt) % 1.0


@dataclass
class ToolResult:
    """Normalized result of a tool invocation."""
    ok: bool
    payload: Any = None
    error: Optional[str] = None
    attempts: int = 1
    meta: Dict[str, Any] = field(default_factory=dict)


class ToolResultParser:
    """Parser that normalizes raw tool output and enforces a schema."""

    def __init__(self, required_fields: Optional[List[str]] = None) -> None:
        self.required_fields = required_fields or []

    def parse(self, raw: Any) -> Any:
        """Parse raw output (str/bytes/dict) into a JSON-like object."""
        if isinstance(raw, (bytes, bytearray)):
            raw = raw.decode("utf-8", errors="replace")
        if isinstance(raw, str):
            text = raw.strip()
            if not text:
                raise ParseError("empty tool result")
            try:
                raw = json.loads(text)
            except json.JSONDecodeError as exc:
                raise ParseError(f"invalid json: {exc.msg}") from exc
        if not isinstance(raw, dict):
            raise ParseError(f"expected object, got {type(raw).__name__}")
        missing = [f for f in self.required_fields if f not in raw]
        if missing:
            raise ParseError(f"missing fields: {', '.join(missing)}")
        return raw


class ToolResultExecutor:
    """Invoke a tool and retry on parse failures using a RetryPolicy."""

    def __init__(
        self,
        parser: ToolResultParser,
        policy: Optional[RetryPolicy] = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.parser = parser
        self.policy = policy or RetryPolicy()
        self.sleep = sleep

    def run(self, fn: Callable[[int], Any]) -> ToolResult:
        """Call fn(attempt) until parsing succeeds or the policy is exhausted."""
        last_error = "unknown error"
        for attempt in range(1, self.policy.max_attempts + 1):
            try:
                payload = self.parser.parse(fn(attempt))
                return ToolResult(ok=True, payload=payload, attempts=attempt)
            except self.policy.retry_on as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt < self.policy.max_attempts:
                    self.sleep(self.policy.delay_for(attempt))
            except Exception as exc:  # non-retryable
                return ToolResult(
                    ok=False, error=f"fatal {type(exc).__name__}: {exc}", attempts=attempt
                )
        return ToolResult(
            ok=False, error=last_error, attempts=self.policy.max_attempts
        )


if __name__ == "__main__":
    parser = ToolResultParser(required_fields=["data"])
    policy = RetryPolicy(max_attempts=4, base_delay=0.01, jitter=0.0)
    executor = ToolResultExecutor(parser, policy, sleep=lambda _: None)

    responses = ['not json', '{"data": ', '{"data": {"value": 42}}']
    result = executor.run(lambda i: responses[min(i - 1, len(responses) - 1)])
    print("ok:", result.ok, "attempts:", result.attempts, "payload:", result.payload)
    print("failure case:", executor.run(lambda _: "{oops").error)

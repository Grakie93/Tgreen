"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

import json
import time
from typing import Any, Callable, Dict, Optional


class StructuredToolRunner:
    """结构化解析工具结果并在失败时按策略重试。

    工具返回值预期为 JSON 字符串。解析失败或业务校验失败时，
    按指数退避重试，最多 max_retries 次；全部失败则抛出最终异常。
    """

    def __init__(
        self,
        tool: Callable[[str], str],
        validator: Optional[Callable[[Dict[str, Any]], bool]] = None,
        max_retries: int = 3,
        backoff: float = 0.1,
    ) -> None:
        self.tool = tool
        self.validator = validator
        self.max_retries = max_retries
        self.backoff = backoff
        self.last_error: Optional[Exception] = None

    def _parse(self, raw: str) -> Dict[str, Any]:
        """将原始字符串解析为字典，失败时抛出 ValueError。"""
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError("tool result must be a JSON object")
        if self.validator and not self.validator(data):
            raise ValueError("tool result failed validation")
        return data

    def run(self, payload: str) -> Dict[str, Any]:
        """执行工具调用并返回解析后的结果，必要时重试。"""
        attempt = 0
        while True:
            try:
                return self._parse(self.tool(payload))
            except Exception as exc:  # 解析或校验失败
                self.last_error = exc
                attempt += 1
                if attempt > self.max_retries:
                    raise RuntimeError(
                        f"tool failed after {self.max_retries} retries: {exc}"
                    ) from exc
                time.sleep(self.backoff * (2 ** (attempt - 1)))


def _demo_tool(payload: str) -> str:
    """模拟不稳定工具：前两次返回坏数据，之后返回合法 JSON。"""
    _demo_tool.calls += 1  # type: ignore[attr-defined]
    if _demo_tool.calls < 3:  # type: ignore[attr-defined]
        return "{bad json"
    return json.dumps({"ok": True, "echo": payload, "calls": _demo_tool.calls})  # type: ignore[attr-defined]


if __name__ == '__main__':
    _demo_tool.calls = 0  # type: ignore[attr-defined]
    runner = StructuredToolRunner(
        tool=_demo_tool,
        validator=lambda d: d.get("ok") is True,
        max_retries=3,
        backoff=0.01,
    )
    print(runner.run("hello"))

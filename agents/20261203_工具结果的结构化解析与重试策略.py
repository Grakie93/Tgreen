"""
工具结果的结构化解析与重试策略
Auto-generated module skeleton.
"""

import json
import time
from typing import Any, Callable, Dict, Optional, Tuple


class ToolResultParser:
    """解析工具返回结果，并在失败时按策略重试。

    工具结果预期为 JSON 字符串或已解析的对象。解析失败或校验失败时，
    按指数退避重试调用工具，直到成功或达到最大重试次数。
    """

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 0.1,
        validator: Optional[Callable[[Dict[str, Any]], bool]] = None,
    ) -> None:
        """初始化解析器。

        Args:
            max_retries: 最大重试次数（不含首次调用）。
            base_delay: 指数退避的基础延迟秒数。
            validator: 可选的结果校验函数，返回 True 表示结构合法。
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.validator = validator

    def parse(self, raw: Any) -> Tuple[bool, Dict[str, Any]]:
        """将原始结果解析为结构化字典。

        Returns:
            (是否成功, 结果字典或错误信息)。
        """
        if isinstance(raw, dict):
            return True, raw
        if not isinstance(raw, str):
            return False, {"error": f"unsupported type: {type(raw).__name__}"}
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            return False, {"error": f"invalid json: {e}"}
        if not isinstance(data, dict):
            return False, {"error": "json root is not an object"}
        if self.validator and not self.validator(data):
            return False, {"error": "validation failed", "data": data}
        return True, data

    def run_with_retry(
        self, tool: Callable[[], Any], log: Optional[Callable[[str], None]] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """调用工具并解析结果，失败时指数退避重试。

        Args:
            tool: 无参可调用对象，返回待解析的原始结果。
            log: 可选的日志回调。

        Returns:
            最终 (是否成功, 结果或错误信息)。
        """
        last_err: Dict[str, Any] = {}
        for attempt in range(self.max_retries + 1):
            try:
                ok, result = self.parse(tool())
                if ok:
                    return True, result
                last_err = result
            except Exception as e:  # 工具自身异常也纳入重试
                last_err = {"error": f"tool raised: {e!r}"}
            if log:
                log(f"attempt {attempt + 1} failed: {last_err.get('error')}")
            if attempt < self.max_retries:
                time.sleep(self.base_delay * (2 ** attempt))
        return False, last_err


if __name__ == "__main__":
    calls = {"n": 0}

    def flaky_tool() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            return "not json"
        return json.dumps({"status": "ok", "value": calls["n"]})

    parser = ToolResultParser(
        max_retries=3, base_delay=0.01, validator=lambda d: "status" in d
    )
    success, out = parser.run_with_retry(flaky_tool, log=print)
    print("success:", success, "result:", out, "calls:", calls["n"])

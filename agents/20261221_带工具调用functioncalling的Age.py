"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent Tool 抽象与 function calling 调度模块。日期：2026-12-21。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """一个可被 LLM 通过 function calling 调用的工具。

    属性:
        name: 工具唯一名称，需与模型返回的 function name 一致。
        description: 供模型理解用途的描述文本。
        parameters: JSON Schema 形式的参数定义。
        func: 实际执行函数，接收关键字参数。
    """

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    def schema(self) -> Dict[str, Any]:
        """导出为 OpenAI 风格的 tool 描述字典。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def run(self, arguments: Dict[str, Any]) -> Any:
        """以关键字参数调用工具函数。"""
        return self.func(**arguments)


@dataclass
class ToolResult:
    """一次工具调用的结果封装。"""

    name: str
    ok: bool
    content: Any
    error: Optional[str] = None


class ToolRegistry:
    """工具注册表，负责注册、导出 schema 与按名调度。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册一个工具，名称重复则抛出异常。"""
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def schemas(self) -> List[Dict[str, Any]]:
        """导出全部工具的 schema 列表，可直接传入 LLM 请求。"""
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: str | Dict[str, Any]) -> ToolResult:
        """按名称执行工具，arguments 支持 JSON 字符串或字典。"""
        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(name, False, None, f"unknown tool: {name}")
        try:
            args = json.loads(arguments) if isinstance(arguments, str) else arguments
            return ToolResult(name, True, tool.run(args))
        except Exception as exc:  # 捕获参数或执行期异常，交还模型处理
            return ToolResult(name, False, None, f"{type(exc).__name__}: {exc}")


def call_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：真实实现应返回带 tool_calls 的 assistant 消息。"""
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {"id": "call_1", "type": "function",
             "function": {"name": "add", "arguments": '{"a": 2, "b": 3}'}}
        ],
    }


@dataclass
class AgentLoop:
    """最小化的 function calling 循环：请求模型 -> 执行工具 -> 回填结果。"""

    registry: ToolRegistry
    max_steps: int = 3
    history: List[Dict[str, Any]] = field(default_factory=list)

    def run(self, user_input: str) -> str:
        """执行对话循环，返回最终文本回复。"""
        self.history.append({"role": "user", "content": user_input})
        for _ in range(self.max_steps):
            msg = call_llm(self.history, self.registry.schemas())
            self.history.append(msg)
            calls = msg.get("tool_calls") or []
            if not calls:
                return msg.get("content") or ""
            for c in calls:
                fn = c["function"]
                res = self.registry.dispatch(fn["name"], fn["arguments"])
                payload = res.content if res.ok else {"error": res.error}
                self.history.append({
                    "role": "tool", "tool_call_id": c["id"],
                    "content": json.dumps(payload, ensure_ascii=False),
                })
        return "已达到最大步数上限"


if __name__ == "__main__":
    reg = ToolRegistry()
    reg.register(Tool(
        name="add", description="两数相加",
        parameters={"type": "object", "properties": {
            "a": {"type": "number"}, "b": {"type": "number"}},
            "required": ["a", "b"]},
        func=lambda a, b: {"sum": a + b},
    ))
    print("schema:", json.dumps(reg.schemas(), ensure_ascii=False))
    print("dispatch:", reg.dispatch("add", '{"a": 2, "b": 3}'))
    print("loop:", AgentLoop(reg).run("2 加 3 等于多少"))

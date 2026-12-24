"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent Tool 抽象：带 function calling 的工具注册与调度（2026-12-25）。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """一个可被 LLM 通过 function calling 调用的工具。"""

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    def schema(self) -> Dict[str, Any]:
        """导出兼容 OpenAI tools 格式的声明。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """工具注册表，负责注册、声明导出与按名分发调用。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise KeyError(f"unknown tool: {name}")
        return self._tools[name]

    def schemas(self) -> List[Dict[str, Any]]:
        return [t.schema() for t in self._tools.values()]

    def call(self, name: str, arguments: Dict[str, Any]) -> Any:
        """按名称执行工具，并返回结果；异常统一转为错误字典。"""
        try:
            return self.get(name).func(**arguments)
        except Exception as exc:  # noqa: BLE001
            return {"error": f"{type(exc).__name__}: {exc}"}


@dataclass
class ToolCall:
    """LLM 返回的一次工具调用请求。"""

    name: str
    arguments: Dict[str, Any] = field(default_factory=dict)


def invoke_tool_calls(registry: ToolRegistry, calls: List[ToolCall]) -> List[Dict[str, Any]]:
    """批量执行工具调用，返回可回填给 LLM 的消息列表。"""
    results: List[Dict[str, Any]] = []
    for call in calls:
        output = registry.call(call.name, call.arguments)
        results.append({
            "role": "tool",
            "name": call.name,
            "content": json.dumps(output, ensure_ascii=False, default=str),
        })
    return results


def fake_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> List[ToolCall]:
    """占位 LLM：返回固定调用，真实场景替换为模型 SDK。"""
    return [
        ToolCall("add", {"a": 3, "b": 4}),
        ToolCall("now", {}),
    ]


if __name__ == "__main__":
    import datetime

    registry = ToolRegistry()
    registry.register(Tool(
        name="add",
        description="两数相加",
        parameters={"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}, "required": ["a", "b"]},
        func=lambda a, b: a + b,
    ))
    registry.register(Tool(
        name="now",
        description="返回当前日期时间",
        parameters={"type": "object", "properties": {}},
        func=lambda: datetime.datetime.now().isoformat(timespec="seconds"),
    ))

    calls = fake_llm([{"role": "user", "content": "3+4 是多少？现在几点？"}], registry.schemas())
    for msg in invoke_tool_calls(registry, calls):
        print(msg["name"], "->", msg["content"])

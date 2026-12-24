"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

# -*- coding: utf-8 -*-
"""带工具调用（function calling）的 Agent Tool 抽象，日期标记 2026-12-24。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List


@dataclass
class Tool:
    """描述一个可被 Agent 调用的工具。

    Attributes:
        name: 工具名，需在注册表中唯一。
        description: 供 LLM 理解用途的自然语言描述。
        func: 实际执行的函数，接受关键字参数并返回任意可序列化结果。
        parameters: JSON Schema 风格的参数定义，用于生成 function calling 声明。
    """

    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=lambda: {"type": "object", "properties": {}})

    def to_schema(self) -> Dict[str, Any]:
        """导出为 OpenAI function calling 风格的声明。"""
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": self.parameters},
        }

    def call(self, arguments: Dict[str, Any]) -> Any:
        """调用工具，统一捕获异常并包装成可回传 LLM 的结构。"""
        try:
            return {"ok": True, "result": self.func(**arguments)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


class ToolRegistry:
    """工具注册表与调度器，负责注册、查询与按 function calling 结果执行。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具，重名则覆盖。"""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        """按名称获取工具，不存在时抛出 KeyError。"""
        if name not in self._tools:
            raise KeyError(f"tool not found: {name}")
        return self._tools[name]

    def schemas(self) -> List[Dict[str, Any]]:
        """返回全部工具的 function calling 声明列表。"""
        return [t.to_schema() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: Dict[str, Any]) -> Any:
        """根据 LLM 返回的工具名与参数执行对应工具。"""
        if name not in self._tools:
            return {"ok": False, "error": f"unknown tool: {name}"}
        return self._tools[name].call(arguments)


def fake_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：模拟返回一次 function call。"""
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [{"id": "call_1", "type": "function",
                        "function": {"name": "add", "arguments": json.dumps({"a": 2, "b": 3})}}],
    }


def run_agent(registry: ToolRegistry, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """单轮 Agent 循环：请求 LLM，执行工具调用并回填结果。"""
    planning = fake_llm(messages, registry.schemas())
    for call in planning.get("tool_calls", []):
        fn = call["function"]
        args = json.loads(fn["arguments"] or "{}")
        output = registry.dispatch(fn["name"], args)
        messages.append({"role": "tool", "tool_call_id": call["id"],
                         "content": json.dumps(output, ensure_ascii=False)})
    return planning


if __name__ == "__main__":
    registry = ToolRegistry()
    registry.register(Tool(
        name="add",
        description="计算两个整数之和",
        func=lambda a, b: a + b,
        parameters={"type": "object", "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                    "required": ["a", "b"]},
    ))
    messages: List[Dict[str, Any]] = [{"role": "user", "content": "2 加 3 等于多少？"}]
    run_agent(registry, messages)
    print(json.dumps(registry.schemas(), ensure_ascii=False, indent=2))
    print(json.dumps(messages[-1], ensure_ascii=False))

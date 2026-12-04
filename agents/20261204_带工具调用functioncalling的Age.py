"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象。日期标记 2026-12-04。"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """一个可被 Agent 调用的工具。

    属性:
        name: 工具名，需在 Agent 内唯一。
        description: 给 LLM 看的自然语言描述。
        parameters: JSON Schema 形式的参数定义。
        func: 实际执行函数，接收关键字参数并返回 Any。
    """

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    def schema(self) -> Dict[str, Any]:
        """转换为 function calling 所需的 schema。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def invoke(self, arguments: Dict[str, Any]) -> Any:
        """以关键字参数调用工具；参数错误时抛出 ValueError。"""
        required = self.parameters.get("required", [])
        missing = [k for k in required if k not in arguments]
        if missing:
            raise ValueError(f"tool '{self.name}' 缺少参数: {missing}")
        return self.func(**arguments)


class ToolRegistry:
    """工具注册表，负责注册、生成 schema 以及分发调用。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具；重名则抛出 ValueError。"""
        if tool.name in self._tools:
            raise ValueError(f"tool 已存在: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        """按名称获取工具，不存在则抛出 KeyError。"""
        if name not in self._tools:
            raise KeyError(f"未知 tool: {name}")
        return self._tools[name]

    def schemas(self) -> List[Dict[str, Any]]:
        """返回全部工具的 function calling schema 列表。"""
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, call: Dict[str, Any]) -> Dict[str, Any]:
        """执行一次 tool call 并返回结构化结果。

        call 形如 {"name": ..., "arguments": {...} 或 JSON 字符串}。
        """
        name = call.get("name", "")
        args = call.get("arguments", {})
        if isinstance(args, str):
            try:
                args = json.loads(args) if args else {}
            except json.JSONDecodeError as exc:
                return {"name": name, "ok": False, "error": f"参数 JSON 解析失败: {exc}"}
        try:
            result = self.get(name).invoke(args)
            return {"name": name, "ok": True, "result": result}
        except (KeyError, ValueError, TypeError) as exc:
            return {"name": name, "ok": False, "error": str(exc)}


def fake_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：真实实现应返回 tool_calls 或文本内容。"""
    return {"tool_calls": [{"name": "add", "arguments": '{"a": 2, "b": 3}'}]}


def run_agent(registry: ToolRegistry, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """单轮 Agent 循环：请求 LLM，执行 tool calls，追加结果。"""
    reply = fake_llm(messages, registry.schemas())
    for call in reply.get("tool_calls", []):
        result = registry.dispatch(call)
        messages.append({"role": "tool", "content": json.dumps(result, ensure_ascii=False)})
    return messages


def _add(a: float, b: float) -> float:
    return a + b


if __name__ == "__main__":
    registry = ToolRegistry()
    registry.register(
        Tool(
            name="add",
            description="计算两个数字之和",
            parameters={
                "type": "object",
                "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                "required": ["a", "b"],
            },
            func=_add,
        )
    )
    convo: List[Dict[str, Any]] = [{"role": "user", "content": "2 加 3 等于多少？"}]
    for msg in run_agent(registry, convo):
        print(msg)
    print(registry.schemas())

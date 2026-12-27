"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""带工具调用（function calling）的 Agent Tool 抽象，2026-12-27。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """单个可调用工具：名称、参数 schema 与执行函数。"""
    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    def spec(self) -> Dict[str, Any]:
        """返回 OpenAI function calling 风格的工具声明。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def invoke(self, arguments: Dict[str, Any]) -> Any:
        """校验必填参数后执行工具。"""
        required = self.parameters.get("required", [])
        missing = [k for k in required if k not in arguments]
        if missing:
            raise ValueError(f"tool {self.name} 缺少参数: {missing}")
        return self.func(**arguments)


@dataclass
class ToolRegistry:
    """工具注册表与调度器，负责注册、暴露 schema、按名分发调用。"""
    _tools: Dict[str, Tool] = field(default_factory=dict)

    def register(self, tool: Tool) -> None:
        """注册工具，重名时覆盖。"""
        self._tools[tool.name] = tool

    def specs(self) -> List[Dict[str, Any]]:
        """导出全部工具声明，供 LLM 选择调用。"""
        return [t.spec() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: Dict[str, Any]) -> str:
        """按名调用工具并把结果序列化为字符串（供回填给 LLM）。"""
        if name not in self._tools:
            return json.dumps({"error": f"unknown tool: {name}"}, ensure_ascii=False)
        try:
            result = self._tools[name].invoke(arguments)
            return json.dumps({"result": result}, ensure_ascii=False, default=str)
        except Exception as exc:  # noqa: BLE001
            return json.dumps({"error": str(exc)}, ensure_ascii=False)


def fake_llm(messages: List[Dict[str, Any]], specs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM：首次返回天气工具调用，收到结果后给出最终答复。"""
    if any(m.get("role") == "tool" for m in messages):
        return {"role": "assistant", "content": "北京今天晴，25 度。"}
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": "get_weather", "arguments": json.dumps({"city": "北京"})},
            }
        ],
    }


def run_agent(registry: ToolRegistry, user_input: str, max_steps: int = 4) -> str:
    """最小 agent 循环：调用 LLM，执行 tool_calls，回填结果直到收敛。"""
    messages: List[Dict[str, Any]] = [{"role": "user", "content": user_input}]
    for _ in range(max_steps):
        reply = fake_llm(messages, registry.specs())
        messages.append(reply)
        calls = reply.get("tool_calls") or []
        if not calls:
            return str(reply.get("content", ""))
        for call in calls:
            args = json.loads(call["function"]["arguments"] or "{}")
            output = registry.dispatch(call["function"]["name"], args)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": output})
    return "达到最大步数，未收敛。"


if __name__ == "__main__":
    reg = ToolRegistry()
    reg.register(
        Tool(
            name="get_weather",
            description="查询指定城市的天气",
            parameters={
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"],
            },
            func=lambda city: {"city": city, "weather": "晴", "temp_c": 25},
        )
    )
    print(reg.dispatch("get_weather", {}))          # 缺参错误
    print(reg.dispatch("not_exist", {}))            # 未知工具
    print(run_agent(reg, "北京今天天气怎么样？"))

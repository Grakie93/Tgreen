"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent 工具调用抽象模块 (2026-12-07)。"""
from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def llm_chat(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """占位 LLM 调用：返回首个工具调用的示意响应。"""
    return {"role": "assistant", "tool_calls": [{"id": "call_1", "name": "add", "arguments": {"a": 1, "b": 2}}]}


@dataclass
class Tool:
    """单个可调用工具，负责参数校验、执行与结果封装。"""
    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=dict)

    def schema(self) -> Dict[str, Any]:
        """生成 OpenAI 风格的 function schema。"""
        return {"type": "function", "function": {
            "name": self.name, "description": self.description, "parameters": self.parameters}}

    def run(self, arguments: Dict[str, Any]) -> Any:
        """按签名过滤参数后调用工具实现。"""
        sig = inspect.signature(self.func)
        kwargs = {k: v for k, v in arguments.items() if k in sig.parameters}
        return self.func(**kwargs)


class ToolRegistry:
    """工具注册表，支持装饰器注册与统一分发调用。"""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, name: str, description: str = "", parameters: Optional[Dict[str, Any]] = None) -> Callable:
        """装饰器：将函数注册为工具。"""
        def deco(func: Callable[..., Any]) -> Callable[..., Any]:
            self._tools[name] = Tool(name, description or func.__doc__ or "", func, parameters or {})
            return func
        return deco

    def schemas(self) -> List[Dict[str, Any]]:
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """执行工具并返回结构化结果，异常转为错误信息。"""
        if name not in self._tools:
            return {"ok": False, "error": f"unknown tool: {name}"}
        try:
            return {"ok": True, "result": self._tools[name].run(arguments)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc)}


class Agent:
    """最小 Agent 循环：请求模型 -> 执行工具 -> 回填结果。"""

    def __init__(self, registry: ToolRegistry, max_steps: int = 4) -> None:
        self.registry, self.max_steps = registry, max_steps

    def run(self, user_input: str) -> str:
        messages: List[Dict[str, Any]] = [{"role": "user", "content": user_input}]
        for _ in range(self.max_steps):
            reply = llm_chat(messages, self.registry.schemas())
            calls = reply.get("tool_calls") or []
            if not calls:
                return str(reply.get("content", ""))
            messages.append(reply)
            for call in calls:
                obs = self.registry.dispatch(call["name"], call.get("arguments", {}))
                messages.append({"role": "tool", "tool_call_id": call["id"],
                                 "content": json.dumps(obs, ensure_ascii=False)})
        return "达到最大步数"


if __name__ == "__main__":
    reg = ToolRegistry()

    @reg.register("add", "两数相加", {"type": "object", "properties": {
        "a": {"type": "number"}, "b": {"type": "number"}}, "required": ["a", "b"]})
    def add(a: float, b: float) -> float:
        return a + b

    print("schemas:", json.dumps(reg.schemas(), ensure_ascii=False))
    print("dispatch:", reg.dispatch("add", {"a": 1, "b": 2}))
    print("agent:", Agent(reg).run("1 加 2 等于几？"))

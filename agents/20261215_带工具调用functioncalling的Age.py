"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent tool abstraction with function calling. 2026-12-15."""
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List


@dataclass
class Tool:
    """A callable tool exposed to an LLM agent."""

    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=dict)

    def schema(self) -> Dict[str, Any]:
        """Return an OpenAI-style function-calling schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def invoke(self, **kwargs: Any) -> Any:
        """Execute the tool with keyword arguments."""
        return self.func(**kwargs)


class ToolRegistry:
    """Registry that dispatches LLM tool calls to registered Tool objects."""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool by name, overwriting any existing one."""
        self._tools[tool.name] = tool

    def schemas(self) -> List[Dict[str, Any]]:
        """Return schemas for all registered tools."""
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Run a tool by name; return an error dict if unknown."""
        tool = self._tools.get(name)
        if tool is None:
            return {"error": f"unknown tool: {name}"}
        try:
            return tool.invoke(**arguments)
        except Exception as exc:  # noqa: BLE001
            return {"error": f"{type(exc).__name__}: {exc}"}


def fake_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Placeholder LLM that always requests one tool call."""
    return {"role": "assistant", "tool_calls": [{"name": "add", "arguments": {"a": 2, "b": 3}}]}


if __name__ == "__main__":
    registry = ToolRegistry()
    registry.register(
        Tool(
            name="add",
            description="Add two integers.",
            func=lambda a, b: a + b,
            parameters={
                "type": "object",
                "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                "required": ["a", "b"],
            },
        )
    )
    response = fake_llm([], registry.schemas())
    for call in response["tool_calls"]:
        print(call["name"], registry.dispatch(call["name"], call["arguments"]))
    print(registry.dispatch("missing", {}))

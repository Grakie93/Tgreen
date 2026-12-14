"""
带工具调用（function calling）的 Agent Tool 抽象
Auto-generated module skeleton.
"""

"""Agent tool abstraction with function calling, dated 2026-12-15."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """A callable tool exposed to an LLM agent.

    Attributes:
        name: Unique tool identifier used in function-calling schemas.
        description: Human-readable purpose shown to the model.
        func: Underlying Python callable implementing the tool.
        parameters: JSON-schema style parameter definitions.
    """

    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=dict)

    def schema(self) -> Dict[str, Any]:
        """Return the OpenAI-style function-calling schema for this tool."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {"type": "object", "properties": self.parameters},
            },
        }

    def run(self, arguments: Dict[str, Any]) -> str:
        """Execute the tool with parsed arguments and return a string result."""
        try:
            return str(self.func(**arguments))
        except Exception as exc:  # noqa: BLE001
            return f"error: {exc}"


class ToolRegistry:
    """Registry that dispatches model-provided tool calls to Python functions."""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool, replacing any existing entry with the same name."""
        self._tools[tool.name] = tool

    def schemas(self) -> List[Dict[str, Any]]:
        """Return all tool schemas for injection into an LLM request."""
        return [t.schema() for t in self._tools.values()]

    def dispatch(self, name: str, raw_arguments: str) -> str:
        """Parse raw JSON arguments and invoke the named tool."""
        if name not in self._tools:
            return f"error: unknown tool '{name}'"
        try:
            args = json.loads(raw_arguments or "{}")
        except json.JSONDecodeError as exc:
            return f"error: invalid arguments ({exc})"
        return self._tools[name].run(args)


def mock_llm(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Placeholder LLM call returning a simulated function call."""
    return {
        "role": "assistant",
        "tool_calls": [
            {"function": {"name": "add", "arguments": json.dumps({"a": 2, "b": 3})}}
        ],
    }


def run_agent(registry: ToolRegistry, prompt: str) -> str:
    """Single-turn agent loop: ask the model, dispatch tool calls, return output."""
    response = mock_llm([{"role": "user", "content": prompt}], registry.schemas())
    results: List[str] = []
    for call in response.get("tool_calls", []):
        fn = call["function"]
        results.append(registry.dispatch(fn["name"], fn["arguments"]))
    return "; ".join(results) if results else response.get("content", "")


if __name__ == "__main__":
    reg = ToolRegistry()
    reg.register(
        Tool(
            name="add",
            description="Return the sum of two integers",
            func=lambda a, b: a + b,
            parameters={"a": {"type": "integer"}, "b": {"type": "integer"}},
        )
    )
    print("schemas:", json.dumps(reg.schemas(), ensure_ascii=False))
    print("agent output:", run_agent(reg, "What is 2 + 3?"))

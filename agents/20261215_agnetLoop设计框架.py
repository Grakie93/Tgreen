"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架 (2026-12-15)。

提供一个精简的 Agent 循环抽象：工具注册、LLM 占位调用、循环直到终止。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

# 工具签名: 接收参数字典, 返回任意结果
ToolFn = Callable[[Dict[str, Any]], Any]


def llm_call(messages: List[Dict[str, str]]) -> Tuple[str, Optional[str]]:
    """占位 LLM 调用：返回 (文本回复, 可选工具名)。"""
    last = messages[-1]["content"] if messages else ""
    if "计算" in last:
        return "", "add"
    return f"收到: {last}", None


@dataclass
class Step:
    """单步执行记录。"""

    thought: str
    tool: Optional[str] = None
    args: Dict[str, Any] = field(default_factory=dict)
    observation: Any = None


class AgentLoop:
    """Agent 主循环：观察 -> 思考 -> 行动 -> 观察，直到无工具调用或达到上限。"""

    def __init__(self, max_steps: int = 5) -> None:
        self.max_steps = max_steps
        self.tools: Dict[str, ToolFn] = {}
        self.history: List[Step] = []

    def register(self, name: str, fn: ToolFn) -> None:
        """注册一个可被调用的工具。"""
        self.tools[name] = fn

    def _parse_args(self, text: str) -> Dict[str, Any]:
        """从输入中解析简单参数（演示用）。"""
        nums = [int(x) for x in text.replace("加", " ").split() if x.isdigit()]
        return {"a": nums[0], "b": nums[1]} if len(nums) >= 2 else {"a": 0, "b": 0}

    def run(self, task: str) -> str:
        """运行循环并返回最终结果。"""
        messages: List[Dict[str, str]] = [{"role": "user", "content": task}]
        for _ in range(self.max_steps):
            text, tool = llm_call(messages)
            step = Step(thought=text)
            if tool is None or tool not in self.tools:
                step.observation = text
                self.history.append(step)
                return text
            args = self._parse_args(task)
            result = self.tools[tool](args)
            step.tool, step.args, step.observation = tool, args, result
            self.history.append(step)
            messages.append({"role": "assistant", "content": f"调用 {tool} {args}"})
            messages.append({"role": "tool", "content": str(result)})
            task = str(result)
        return "超过最大步数"


if __name__ == "__main__":
    loop = AgentLoop(max_steps=3)
    loop.register("add", lambda args: args["a"] + args["b"])
    print(loop.run("计算 3 加 4"))
    for s in loop.history:
        print(s)

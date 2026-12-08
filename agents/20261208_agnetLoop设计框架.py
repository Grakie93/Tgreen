"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架 — 极简实现 (2026-12-08)。"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def llm_call(prompt: str, history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """LLM 调用占位函数，返回 {"thought": str, "action": str|None, "input": dict}。"""
    return {"thought": "思考中", "action": None, "input": {}}


@dataclass
class Step:
    """Loop 中的单步记录。"""
    index: int
    thought: str
    action: Optional[str]
    output: Any
    elapsed: float


@dataclass
class AgentLoop:
    """Agent 主循环：思考 -> 决策 -> 工具执行 -> 观察，直至给出终答或达到上限。

    通过注册工具函数、设置最大轮次，驱动一个可复用的 ReAct 式循环。
    """

    name: str = "agent"
    max_steps: int = 5
    tools: Dict[str, Callable[[Dict[str, Any]], Any]] = field(default_factory=dict)
    history: List[Dict[str, Any]] = field(default_factory=list)
    steps: List[Step] = field(default_factory=list)

    def register(self, name: str, fn: Callable[[Dict[str, Any]], Any]) -> "AgentLoop":
        """注册工具并返回自身以支持链式调用。"""
        self.tools[name] = fn
        return self

    def run(self, task: str) -> str:
        """执行主循环，返回最终文本结果。"""
        self.history.append({"role": "user", "content": task})
        for i in range(self.max_steps):
            start = time.time()
            decision = llm_call(task, self.history)
            thought = decision.get("thought", "")
            action = decision.get("action")
            action_input = decision.get("input", {}) or {}

            if not action:
                output: Any = thought
                self.steps.append(Step(i, thought, None, output, time.time() - start))
                self.history.append({"role": "assistant", "content": thought})
                return thought

            handler = self.tools.get(action)
            try:
                output = handler(action_input) if handler else f"未知工具: {action}"
            except Exception as exc:  # 工具异常不终止循环
                output = f"工具错误: {exc}"

            self.steps.append(Step(i, thought, action, output, time.time() - start))
            self.history.append({"role": "tool", "name": action, "content": output})

        return "达到最大步数，未能完成。"

    def trace(self) -> List[str]:
        """返回可读的执行轨迹。"""
        return [f"[{s.index}] {s.action or 'final'}: {s.output}" for s in self.steps]


if __name__ == "__main__":
    loop = AgentLoop(name="demo", max_steps=3)
    loop.register("echo", lambda inp: f"echo:{inp.get('text', '')}")
    print(loop.run("演示任务"))
    print("\n".join(loop.trace()))

"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架：可插拔的思考-行动循环骨架。2026-12-09"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Protocol


class LLM(Protocol):
    """LLM 占位接口：给定消息列表返回下一步动作描述。"""

    def complete(self, messages: List[str]) -> str: ...


@dataclass
class Step:
    """单次循环迭代的记录。"""

    index: int
    thought: str
    action: Optional[str] = None
    observation: Optional[str] = None


@dataclass
class AgentLoop:
    """Agent 主循环：反复执行 思考 -> 行动 -> 观察，直到结束或达到上限。

    工具以 name -> callable(arg) -> str 的形式注册；LLM 决定要调用哪个工具。
    """

    llm: LLM
    tools: Dict[str, Callable[[str], str]] = field(default_factory=dict)
    max_steps: int = 5

    def register(self, name: str, fn: Callable[[str], str]) -> None:
        """注册一个可被调用的工具。"""
        self.tools[name] = fn

    def _parse(self, raw: str) -> tuple[str, Optional[str], Optional[str]]:
        """解析 LLM 输出，格式约定为 'tool:arg' 或空表示结束。"""
        raw = raw.strip()
        if not raw:
            return "", None, None
        if ":" in raw:
            name, arg = raw.split(":", 1)
            return raw, name.strip(), arg.strip()
        return raw, None, None

    def _act(self, name: Optional[str], arg: Optional[str]) -> Optional[str]:
        """执行工具，返回观察结果；未知工具给出错误信息。"""
        if not name:
            return None
        fn = self.tools.get(name)
        if fn is None:
            return f"未知工具: {name}"
        try:
            return fn(arg or "")
        except Exception as exc:  # 工具异常不应中断循环
            return f"工具异常: {exc}"

    def run(self, task: str) -> List[Step]:
        """执行循环并返回完整轨迹。"""
        history: List[Step] = []
        messages = [task]
        for i in range(self.max_steps):
            raw = self.llm.complete(messages)
            thought, name, arg = self._parse(raw)
            if not thought:
                break
            obs = self._act(name, arg)
            history.append(Step(i, thought, name, obs))
            if obs is None:
                break
            messages.append(f"{thought} -> {obs}")
        return history


class MockLLM:
    """演示用 LLM：按预设脚本依次返回动作。"""

    def __init__(self, script: List[str]) -> None:
        self._script = list(script)

    def complete(self, messages: List[str]) -> str:
        return self._script.pop(0) if self._script else ""


if __name__ == "__main__":
    loop = AgentLoop(MockLLM(["calc:2+3", "echo:done", ""]))
    loop.register("calc", lambda s: str(eval(s)))  # 演示用
    loop.register("echo", lambda s: s.upper())
    for step in loop.run("计算 2+3 并返回"):
        print(step)

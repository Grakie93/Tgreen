"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架 —— 日期标记 2026-12-27。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Message:
    """对话消息。"""
    role: str
    content: str


@dataclass
class AgentLoop:
    """Agent Loop 设计框架核心类。

    以「思考 -> 调用工具 -> 观察 -> 再思考」的循环驱动 LLM，
    直到模型不再请求工具或达到最大轮次。LLM 与工具均以可注入
    的回调表示，便于离线测试与替换。

    Attributes:
        llm: 占位 LLM 调用函数，接收消息列表返回 (文本, 工具调用列表)。
        tools: 工具名到执行函数的映射。
        max_rounds: 最大循环轮数，防止死循环。
        history: 累积的消息历史。
    """

    llm: Callable[[List[Message]], "tuple[str, List[tuple[str, str]]]"]
    tools: Dict[str, Callable[[str], str]] = field(default_factory=dict)
    max_rounds: int = 5
    history: List[Message] = field(default_factory=list)

    def run(self, task: str) -> str:
        """执行一次完整的 Agent 循环，返回最终文本结果。"""
        self.history.append(Message("user", task))
        for round_idx in range(self.max_rounds):
            text, calls = self.llm(self.history)
            self.history.append(Message("assistant", text))
            if not calls:
                return text
            for name, arg in calls:
                result = self._dispatch(name, arg)
                self.history.append(Message("tool", f"{name}({arg}) -> {result}"))
            print(f"[round {round_idx + 1}] 工具调用完成，继续思考")
        return self.history[-1].content

    def _dispatch(self, name: str, arg: str) -> str:
        """安全执行单个工具调用，未知工具或异常返回错误文本。"""
        fn = self.tools.get(name)
        if fn is None:
            return f"error: unknown tool {name}"
        try:
            return fn(arg)
        except Exception as exc:  # noqa: BLE001
            return f"error: {exc}"


def _demo_llm(history: List[Message]) -> "tuple[str, List[tuple[str, str]]]":
    """占位 LLM：首轮请求 add 工具，之后收尾。"""
    if len(history) == 1:
        return "", [("add", "2,3")]
    return f"计算结果已确认：{history[-1].content}", []


if __name__ == '__main__':
    loop = AgentLoop(
        llm=_demo_llm,
        tools={"add": lambda s: str(sum(int(x) for x in s.split(",")))},
    )
    print("最终输出:", loop.run("计算 2 加 3"))

"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agnetic Loop 设计框架 —— 极简事件循环与状态管理模块 (2026-12-09)。"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def default_llm_call(prompt: str) -> str:
    """占位 LLM 调用接口，真实实现应替换此函数。"""
    return f"[mock-llm] echo: {prompt}"


@dataclass
class LoopState:
    """循环运行时状态，保存迭代轮次与历史记录。"""
    iteration: int = 0
    history: List[str] = field(default_factory=list)
    done: bool = False


class AgneticLoop:
    """Agnetic Loop 设计框架核心类。

    通过注册步骤函数（step）驱动一个可观测的循环，
    每轮执行所有步骤，直到步骤标记完成或达到最大轮次。
    """

    def __init__(
        self,
        steps: Optional[List[Callable[[LoopState], LoopState]]] = None,
        max_iterations: int = 5,
        llm_call: Callable[[str], str] = default_llm_call,
    ) -> None:
        self.steps: List[Callable[[LoopState], LoopState]] = steps or []
        self.max_iterations = max_iterations
        self.llm_call = llm_call
        self.state = LoopState()

    def register(self, step: Callable[[LoopState], LoopState]) -> "AgneticLoop":
        """注册一个步骤函数并返回自身以支持链式调用。"""
        self.steps.append(step)
        return self

    def run(self, seed_prompt: str = "") -> LoopState:
        """启动循环，返回最终状态。"""
        if seed_prompt:
            self.state.history.append(self.llm_call(seed_prompt))
        while not self.state.done and self.state.iteration < self.max_iterations:
            self.state.iteration += 1
            for step in self.steps:
                self.state = step(self.state)
                if self.state.done:
                    break
        return self.state

    def snapshot(self) -> Dict[str, Any]:
        """导出当前状态快照，便于日志或调试。"""
        return {
            "iteration": self.state.iteration,
            "done": self.state.done,
            "history_len": len(self.state.history),
        }


def logging_step(state: LoopState) -> LoopState:
    """示例步骤：记录时间戳到历史。"""
    state.history.append(f"t={time.time():.2f}")
    return state


def finish_after(state: LoopState, threshold: int = 3) -> Callable[[LoopState], LoopState]:
    """生成一个在达到阈值轮次后结束循环的步骤。"""
    def _step(s: LoopState) -> LoopState:
        if s.iteration >= threshold:
            s.done = True
        return s
    return _step


if __name__ == "__main__":
    loop = AgneticLoop(max_iterations=5)
    loop.register(logging_step).register(finish_after(threshold=3))
    final = loop.run(seed_prompt="start the agentic loop")
    print("final state:", loop.snapshot())
    print("history:", final.history)

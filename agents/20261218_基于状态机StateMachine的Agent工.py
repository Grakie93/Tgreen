"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流模块 (2026-12-18)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

CallableStep = Callable[["AgentState"], None]


@dataclass
class AgentState:
    """Agent 运行期状态容器。"""

    phase: str = "plan"
    context: List[str] = field(default_factory=list)
    attempts: int = 0
    done: bool = False


class StateMachineAgent:
    """以状态机驱动的 Agent 工作流：plan -> act -> verify -> done。

    每一步由注册的处理函数执行，可动态切换状态并支持失败重试。
    """

    def __init__(self, max_attempts: int = 3) -> None:
        self.max_attempts = max_attempts
        self.state = AgentState()
        self._handlers: Dict[str, CallableStep] = {}
        self._transitions: Dict[str, str] = {}

    def add_step(self, name: str, handler: CallableStep, next_state: str) -> None:
        """注册一个状态处理函数及其后继状态。"""
        self._handlers[name] = handler
        self._transitions[name] = next_state

    def run(self) -> AgentState:
        """循环推进状态机，直到进入 done 或超出重试上限。"""
        while not self.state.done:
            phase = self.state.phase
            if phase == "done":
                self.state.done = True
                break
            handler = self._handlers.get(phase)
            if handler is None:
                raise ValueError(f"未注册的状态: {phase}")
            try:
                handler(self.state)
                self.state.phase = self._transitions[phase]
            except Exception as exc:  # 失败则重试
                self.state.attempts += 1
                if self.state.attempts > self.max_attempts:
                    raise RuntimeError(f"状态 {phase} 重试超限") from exc
        return self.state


def _plan(s: AgentState) -> None:
    """规划阶段：生成任务清单。"""
    s.context.append("plan: 拆解任务为三步")


def _act(s: AgentState) -> None:
    """执行阶段：调用工具（占位）。"""
    s.context.append("act: 执行工具调用")


def _verify(s: AgentState) -> None:
    """校验阶段：检查结果。"""
    s.context.append("verify: 校验通过")


if __name__ == "__main__":
    agent = StateMachineAgent(max_attempts=2)
    agent.add_step("plan", _plan, "act")
    agent.add_step("act", _act, "verify")
    agent.add_step("verify", _verify, "done")
    result = agent.run()
    print("phase:", result.phase, "done:", result.done)
    for line in result.context:
        print(" -", line)

"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流模块。

日期: 2026-12-11
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable, Dict, List, Optional


class State(Enum):
    """Agent 生命周期状态。"""
    IDLE = auto()
    PLANNING = auto()
    TOOL_CALL = auto()
    REVIEW = auto()
    DONE = auto()
    FAILED = auto()


# 状态转移表: 当前状态 -> 允许的下一状态集合
TRANSITIONS: Dict[State, List[State]] = {
    State.IDLE: [State.PLANNING],
    State.PLANNING: [State.TOOL_CALL, State.DONE, State.FAILED],
    State.TOOL_CALL: [State.REVIEW, State.FAILED],
    State.REVIEW: [State.PLANNING, State.DONE, State.FAILED],
    State.DONE: [],
    State.FAILED: [State.IDLE],
}


def fake_llm(prompt: str) -> str:
    """占位 LLM 调用，返回模拟决策字符串。"""
    return f"plan:{prompt}"


@dataclass
class AgentWorkflow:
    """一个最小可用的状态机 Agent 工作流。

    通过注册每个状态的处理器（handler），驱动 Agent 在
    规划 -> 工具调用 -> 评审 之间流转，直到 DONE 或 FAILED。
    """

    max_steps: int = 6
    state: State = State.IDLE
    history: List[State] = field(default_factory=list)
    handlers: Dict[State, Callable[["AgentWorkflow"], Optional[State]]] = field(
        default_factory=dict
    )

    def register(self, state: State, handler: Callable[["AgentWorkflow"], Optional[State]]) -> None:
        """为指定状态注册处理器。"""
        self.handlers[state] = handler

    def can_transition(self, target: State) -> bool:
        """判断当前状态能否转移到目标状态。"""
        return target in TRANSITIONS[self.state]

    def transition(self, target: State) -> None:
        """执行状态转移，非法转移抛出异常。"""
        if not self.can_transition(target):
            raise ValueError(f"非法转移: {self.state.name} -> {target.name}")
        self.history.append(self.state)
        self.state = target

    def run(self, task: str) -> State:
        """运行工作流直到终止状态，返回最终状态。"""
        self.transition(State.PLANNING)
        steps = 0
        while self.state not in (State.DONE, State.FAILED):
            if steps >= self.max_steps:
                self.transition(State.FAILED)
                break
            handler = self.handlers.get(self.state)
            if handler is None:
                self.transition(State.FAILED)
                break
            nxt = handler(self) or TRANSITIONS[self.state][0]
            self.transition(nxt)
            steps += 1
        return self.state


def plan_handler(wf: AgentWorkflow) -> Optional[State]:
    """规划阶段：调用 LLM 决定下一步。"""
    decision = fake_llm("请规划任务")
    return State.TOOL_CALL if "plan" in decision else State.DONE


def tool_handler(wf: AgentWorkflow) -> Optional[State]:
    """工具调用阶段：执行工具并进入评审。"""
    return State.REVIEW


def review_handler(wf: AgentWorkflow) -> Optional[State]:
    """评审阶段：前两次继续规划，之后完成。"""
    return State.PLANNING if len(wf.history) < 4 else State.DONE


if __name__ == "__main__":
    wf = AgentWorkflow()
    wf.register(State.PLANNING, plan_handler)
    wf.register(State.TOOL_CALL, tool_handler)
    wf.register(State.REVIEW, review_handler)
    final = wf.run("演示任务")
    print("最终状态:", final.name)
    print("流转轨迹:", " -> ".join(s.name for s in wf.history + [final]))

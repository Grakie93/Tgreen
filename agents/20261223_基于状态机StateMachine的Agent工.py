"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流模块，日期标记 2026-12-23。"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable, Dict, List, Optional


class State(Enum):
    """Agent 工作流状态。"""
    IDLE = auto()
    PLANNING = auto()
    ACTING = auto()
    DONE = auto()
    FAILED = auto()


def fake_llm(prompt: str) -> str:  # LLM 调用占位函数
    return f"[LLM] processed: {prompt}"


@dataclass
class AgentContext:
    """状态机运行时上下文。"""
    goal: str
    history: List[str] = field(default_factory=list)
    retries: int = 0


class AgentStateMachine:
    """基于状态机的 Agent 工作流，管理状态转移与钩子。"""

    TRANSITIONS: Dict[State, List[State]] = {
        State.IDLE: [State.PLANNING, State.FAILED],
        State.PLANNING: [State.ACTING, State.FAILED],
        State.ACTING: [State.DONE, State.FAILED, State.PLANNING],
        State.DONE: [],
        State.FAILED: [],
    }

    def __init__(self, goal: str, max_retries: int = 2) -> None:
        self.ctx = AgentContext(goal=goal)
        self.state = State.IDLE
        self.max_retries = max_retries
        self.handlers: Dict[State, Callable[[AgentContext], None]] = {
            State.PLANNING: self._plan,
            State.ACTING: self._act,
        }

    def transition(self, target: State) -> None:
        """校验并执行状态转移。"""
        if target not in self.TRANSITIONS[self.state]:
            raise ValueError(f"非法转移: {self.state.name} -> {target.name}")
        self.state = target
        self.ctx.history.append(f"{self.ctx.goal}:{target.name}")

    def _plan(self, ctx: AgentContext) -> None:
        ctx.history.append(fake_llm(f"plan for {ctx.goal}"))

    def _act(self, ctx: AgentContext) -> None:
        ctx.history.append(fake_llm(f"act on {ctx.goal}"))
        if ctx.retries < self.max_retries:
            ctx.retries += 1
            raise RuntimeError("模拟执行失败，触发重试")

    def run(self) -> State:
        """驱动状态机直到终止状态。"""
        self.transition(State.PLANNING)
        while self.state != State.DONE:
            handler = self.handlers.get(self.state)
            try:
                if handler:
                    handler(self.ctx)
                next_state = self._decide_next()
            except RuntimeError:
                next_state = State.PLANNING if self.ctx.retries < self.max_retries else State.FAILED
            self.transition(next_state)
        return self.state

    def _decide_next(self) -> State:
        return State.DONE if self.state == State.ACTING else State.ACTING


if __name__ == "__main__":
    machine = AgentStateMachine(goal="summarize report", max_retries=2)
    final = machine.run()
    print("final state:", final.name)
    print("history:", machine.ctx.history)

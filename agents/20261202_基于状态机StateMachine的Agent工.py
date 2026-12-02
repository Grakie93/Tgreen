"""
基于状态机（State Machine）的 Agent 工作流
Auto-generated module skeleton.
"""

"""基于状态机的 Agent 工作流模块。日期: 2026-12-02"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable, Dict, Optional


class State(Enum):
    """Agent 工作流状态枚举。"""
    IDLE = auto()
    PLANNING = auto()
    EXECUTING = auto()
    REVIEWING = auto()
    DONE = auto()
    FAILED = auto()


@dataclass
class Context:
    """在工作流各状态间传递的上下文数据。"""
    task: str
    plan: list[str] = field(default_factory=list)
    results: list[str] = field(default_factory=list)
    error: Optional[str] = None


def _mock_llm(prompt: str) -> str:
    """占位 LLM 调用接口。"""
    return f"[llm] {prompt[:40]}"


class AgentWorkflow:
    """基于状态机驱动的 Agent 工作流。

    通过注册状态转移表驱动任务从规划到执行的完整流程。
    """

    def __init__(self, max_retries: int = 2) -> None:
        self.max_retries = max_retries
        self._transitions: Dict[State, Callable[[Context], State]] = {
            State.IDLE: self._plan,
            State.PLANNING: self._execute,
            State.EXECUTING: self._review,
            State.REVIEWING: self._finish,
        }
        self.state = State.IDLE
        self.retries = 0

    def _plan(self, ctx: Context) -> State:
        ctx.plan = [f"step-{i}" for i in range(1, 3)]
        return State.PLANNING

    def _execute(self, ctx: Context) -> State:
        for step in ctx.plan:
            ctx.results.append(_mock_llm(f"{ctx.task}:{step}"))
        return State.EXECUTING

    def _review(self, ctx: Context) -> State:
        ok = all(ctx.results)
        if ok:
            return State.REVIEWING
        self.retries += 1
        if self.retries > self.max_retries:
            ctx.error = "超过最大重试次数"
            return State.FAILED
        return State.PLANNING

    def _finish(self, ctx: Context) -> State:
        return State.DONE

    def run(self, task: str) -> Context:
        """运行工作流直至终态，返回上下文。"""
        ctx = Context(task=task)
        while self.state not in (State.DONE, State.FAILED):
            handler = self._transitions.get(self.state)
            if handler is None:
                ctx.error = f"未知状态: {self.state}"
                self.state = State.FAILED
                break
            self.state = handler(ctx)
        return ctx


if __name__ == '__main__':
    workflow = AgentWorkflow()
    result = workflow.run("撰写季度报告")
    print(f"最终状态: {workflow.state.name}")
    print(f"计划: {result.plan}")
    print(f"结果: {result.results}")
    print(f"错误: {result.error}")

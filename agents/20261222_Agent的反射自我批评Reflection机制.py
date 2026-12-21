"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent reflection / self-critique mechanism. 2026-12-22"""
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

__all__ = ["StepRecord", "Reflector", "ReflectiveAgent"]


@dataclass
class StepRecord:
    """一次行动及其结果的记录。"""
    action: str
    observation: str
    reward: float


CritiqueFn = Callable[[str, Sequence[StepRecord]], str]
ReviseFn = Callable[[str, str], str]


class Reflector:
    """对轨迹做自我批评，并据批评重写下一步计划。"""

    def __init__(self, critique: CritiqueFn, revise: ReviseFn,
                 threshold: float = 0.5, window: int = 3) -> None:
        self.critique = critique
        self.revise = revise
        self.threshold = threshold
        self.window = window

    def should_reflect(self, history: Sequence[StepRecord]) -> bool:
        if len(history) < self.window:
            return False
        recent = history[-self.window:]
        return sum(s.reward for s in recent) / self.window < self.threshold

    def reflect(self, plan: str, history: Sequence[StepRecord]) -> str:
        """返回修订后的计划；无批评返回原计划。"""
        if not self.should_reflect(history):
            return plan
        note = self.critique(plan, history)
        return self.revise(plan, note) if note else plan


class ReflectiveAgent:
    """带反射循环的极简 Agent：执行 -> 记录 -> 反射 -> 再执行。"""

    def __init__(self, act: Callable[[str], StepRecord], reflector: Reflector,
                 max_rounds: int = 5) -> None:
        self.act = act
        self.reflector = reflector
        self.max_rounds = max_rounds
        self.history: List[StepRecord] = []

    def run(self, plan: str) -> List[StepRecord]:
        for _ in range(self.max_rounds):
            self.history.append(self.act(plan))
            new_plan = self.reflector.reflect(plan, self.history)
            if new_plan == plan:
                break
            plan = new_plan
        return self.history


def _critique(plan: str, history: Sequence[StepRecord]) -> str:
    """占位 LLM 调用：指出最近一次失败。"""
    return f"最近观测 {history[-1].observation!r} 未达预期"


def _revise(plan: str, note: str) -> str:
    return f"{plan} | 修正: {note}"


def _act(plan: str) -> StepRecord:
    """占位执行器：计划越长奖励越高。"""
    reward = min(1.0, len(plan) / 40.0)
    return StepRecord(action="run", observation=f"ok, plan 长度 {len(plan)}", reward=reward)


if __name__ == "__main__":
    agent = ReflectiveAgent(_act, Reflector(_critique, _revise, threshold=0.9))
    steps = agent.run("探索环境")
    for i, s in enumerate(steps, 1):
        print(f"[{i}] reward={s.reward:.2f} | {s.observation}")

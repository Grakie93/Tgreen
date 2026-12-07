"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop design framework. Date: 2026-12-07."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Step:
    """A single record of one loop iteration."""
    index: int
    thought: str
    action: Optional[str]
    observation: Any


@dataclass
class Context:
    """Mutable state carried across loop iterations."""
    goal: str
    history: List[Step] = field(default_factory=list)
    memory: Dict[str, Any] = field(default_factory=dict)

    def remember(self, key: str, value: Any) -> None:
        self.memory[key] = value


class AgentLoop:
    """A generic think-act-observe loop.

    The loop repeatedly calls `think` to produce a thought, `act` to turn that
    thought into an action name, and `observe` to execute the action and return
    an observation. It stops when `done` is satisfied or max_steps is reached.
    """

    def __init__(
        self,
        think: Callable[[Context], str],
        act: Callable[[Context, str], Optional[str]],
        observe: Callable[[Context, Optional[str]], Any],
        done: Optional[Callable[[Context, Any], bool]] = None,
        max_steps: int = 8,
    ) -> None:
        self.think = think
        self.act = act
        self.observe = observe
        self.done = done or (lambda ctx, obs: obs == "FINISH")
        self.max_steps = max_steps

    def run(self, goal: str) -> List[Step]:
        """Run the loop toward `goal` and return the step history."""
        ctx = Context(goal=goal)
        for i in range(self.max_steps):
            thought = self.think(ctx)
            action = self.act(ctx, thought)
            observation = self.observe(ctx, action)
            ctx.history.append(Step(i, thought, action, observation))
            if self.done(ctx, observation):
                break
        return ctx.history


def demo_think(ctx: Context) -> str:
    """Toy planner that alternates between searching and summarizing."""
    n = len(ctx.history)
    return "search" if n == 0 else ("summarize" if n == 1 else "finish")


def demo_act(ctx: Context, thought: str) -> Optional[str]:
    """Map a thought to an action name."""
    return {"search": "search", "summarize": "summarize", "finish": None}.get(thought)


def demo_observe(ctx: Context, action: Optional[str]) -> Any:
    """Fake tool execution returning deterministic observations."""
    if action == "search":
        return ["apple", "banana"]
    if action == "summarize":
        return "found 2 fruits"
    return "FINISH"


if __name__ == '__main__':
    loop = AgentLoop(demo_think, demo_act, demo_observe)
    for step in loop.run("list some fruits"):
        print(f"[{step.index}] thought={step.thought!r} "
              f"action={step.action!r} obs={step.observation!r}")

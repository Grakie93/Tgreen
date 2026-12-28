"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent loop framework — minimal generate-act-observe kernel (2026-12-28)."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

ToolFn = Callable[[Dict[str, Any]], Any]


@dataclass
class Step:
    """One loop iteration record."""
    index: int
    thought: str
    action: Optional[str]
    observation: Any = None
    error: Optional[str] = None
    elapsed_ms: float = 0.0


@dataclass
class Result:
    """Final loop outcome with full trace."""
    steps: List[Step] = field(default_factory=list)
    output: Any = None
    stopped: str = "max_steps"


class AgentLoop:
    """Generate → act → observe loop with pluggable policy and tool dispatch.

    The policy returns a dict: {"thought": str, "action": str|None,
    "args": dict, "done": bool, "output": Any}. Tools are registered by name;
    unknown actions become observations rather than exceptions, keeping the
    loop observable and resilient.
    """

    def __init__(self, policy: Callable[[List[Step]], Dict[str, Any]],
                 max_steps: int = 5, tools: Optional[Dict[str, ToolFn]] = None):
        self.policy = policy
        self.max_steps = max_steps
        self.tools: Dict[str, ToolFn] = tools or {}

    def register(self, name: str, fn: ToolFn) -> None:
        self.tools[name] = fn

    def run(self, goal: str) -> Result:
        """Execute the loop until policy signals done or max_steps is hit."""
        res = Result()
        for i in range(self.max_steps):
            t0 = time.perf_counter()
            try:
                decision = self.policy(res.steps)
            except Exception as exc:  # policy failure ends the loop
                res.steps.append(Step(i, "", None, error=repr(exc)))
                res.stopped = "policy_error"
                break
            thought = decision.get("thought", "")
            action = decision.get("action")
            obs: Any = None
            err: Optional[str] = None
            if action:
                fn = self.tools.get(action)
                if fn is None:
                    err = f"unknown action: {action}"
                else:
                    try:
                        obs = fn(decision.get("args", {}))
                    except Exception as exc:
                        err = repr(exc)
            step = Step(i, thought, action, obs, err,
                        (time.perf_counter() - t0) * 1000)
            res.steps.append(step)
            if decision.get("done"):
                res.output = decision.get("output")
                res.stopped = "done"
                break
        return res


if __name__ == "__main__":
    def search(args: Dict[str, Any]) -> str:
        return f"found:{args.get('q', '')}:{len(args.get('q', ''))}"

    def policy(steps: List[Step]) -> Dict[str, Any]:
        if not steps:
            return {"thought": "need info", "action": "search", "args": {"q": "loop"}}
        last = steps[-1]
        if last.action == "search":
            return {"thought": "summarize", "action": None,
                    "done": True, "output": f"result={last.observation}"}
        return {"thought": "stop", "action": None, "done": True, "output": None}

    loop = AgentLoop(policy, max_steps=4)
    loop.register("search", search)
    result = loop.run("learn agent loop")
    print(f"stopped={result.stopped} output={result.output}")
    for s in result.steps:
        print(f"[{s.index}] {s.thought} action={s.action} obs={s.observation} "
              f"err={s.error} {s.elapsed_ms:.3f}ms")

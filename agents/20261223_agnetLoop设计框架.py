"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架, 2026-12-23."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

StepFn = Callable[[str], str]


@dataclass
class Trace:
    """单轮执行记录: 输入、输出与是否终止."""
    step: int
    prompt: str
    output: str
    done: bool = False


class AgentLoop:
    """最小化的 Agent 循环骨架.

    负责驱动「思考 -> 行动 -> 观察」的迭代, 并通过终止条件
    与最大步数双重约束, 防止无限循环。
    """

    def __init__(
        self,
        step_fn: StepFn,
        stop_markers: tuple[str, ...] = ("DONE",),
        max_steps: int = 5,
    ) -> None:
        self.step_fn = step_fn
        self.stop_markers = stop_markers
        self.max_steps = max_steps
        self.trace: list[Trace] = []

    def _is_done(self, output: str) -> bool:
        """判断输出是否包含任一终止标记."""
        return any(m in output for m in self.stop_markers)

    def run(self, prompt: str) -> str:
        """执行循环, 返回最后一次输出."""
        current = prompt
        for i in range(self.max_steps):
            output = self.step_fn(current)
            done = self._is_done(output)
            self.trace.append(Trace(step=i, prompt=current, output=output, done=done))
            if done:
                return output
            current = output
        return current

    def summary(self) -> str:
        """返回可读的执行摘要."""
        lines = [f"step {t.step}: done={t.done} out={t.output[:30]}" for t in self.trace]
        return "\n".join(lines) or "(empty trace)"


def fake_llm(prompt: str) -> str:
    """占位 LLM 调用: 模拟逐步推进并最终给出 DONE."""
    if "step2" in prompt:
        return "result ready DONE"
    return f"step2 from {prompt[:10]}"


if __name__ == "__main__":
    loop = AgentLoop(step_fn=fake_llm, max_steps=4)
    final = loop.run("start")
    print("final:", final)
    print(loop.summary())

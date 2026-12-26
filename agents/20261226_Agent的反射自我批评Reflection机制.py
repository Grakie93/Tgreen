"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""2026-12-26 Agent 反射/自我批评机制（Reflection）模块。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Sequence


def _llm_placeholder(prompt: str) -> str:
    """占位 LLM 调用：返回固定批评文本，实际项目替换为真实模型。"""
    return f"[critique] 建议缩短推理链并校验中间结论。prompt_len={len(prompt)}"


@dataclass
class ReflectionStep:
    """单轮反思记录。"""
    iteration: int
    critique: str
    score: float


class ReflectiveAgent:
    """带自我批评闭环的 Agent：产出 -> 批评 -> 修订，直到达标或轮次耗尽。"""

    def __init__(
        self,
        generate: Callable[[str], str],
        critique: Callable[[str, str], str] | None = None,
        max_rounds: int = 3,
        min_score: float = 0.7,
    ) -> None:
        self.generate = generate
        self.critique = critique or (lambda task, draft: _llm_placeholder(f"{task}\n{draft}"))
        self.max_rounds = max_rounds
        self.min_score = min_score

    def _score(self, critique: str) -> float:
        """启发式打分：批评越像“无问题”越高，越长越低。"""
        if not critique.strip():
            return 1.0
        return max(0.0, 1.0 - len(critique) / 200.0)

    def run(self, task: str) -> tuple[str, List[ReflectionStep]]:
        """执行带反射的任务，返回最终答案与反思轨迹。"""
        draft = self.generate(task)
        trace: List[ReflectionStep] = []
        for i in range(1, self.max_rounds + 1):
            c = self.critique(task, draft)
            s = self._score(c)
            trace.append(ReflectionStep(i, c, round(s, 3)))
            if s >= self.min_score:
                break
            draft = self.generate(f"{task}\n请根据批评修订：{c}")
        return draft, trace


if __name__ == "__main__":
    def fake_generate(prompt: str) -> str:
        """占位生成函数。"""
        return f"草稿({len(prompt)}): 我的结论是 42。"

    agent = ReflectiveAgent(fake_generate, max_rounds=2)
    answer, steps = agent.run("计算 6*7 并说明理由")
    print("最终答案:", answer)
    for s in steps:
        print(f"第{s.iteration}轮 得分={s.score} 批评={s.critique}")

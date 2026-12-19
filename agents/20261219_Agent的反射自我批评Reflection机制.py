"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评（Reflection）机制，2026-12-19。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Protocol, Tuple


class LLM(Protocol):
    """LLM 调用协议：输入提示词，返回文本。"""

    def __call__(self, prompt: str) -> str: ...


@dataclass
class ReflectionRecord:
    """一次反思的输入输出记录。"""

    attempt: int
    draft: str
    critique: str
    revised: str
    score: float


class Reflector:
    """带批评与修订循环的反射器，按阈值提前收敛。"""

    def __init__(
        self,
        llm: LLM,
        critic: Optional[LLM] = None,
        max_rounds: int = 3,
        threshold: float = 0.8,
    ) -> None:
        self.llm = llm
        self.critic = critic or llm
        self.max_rounds = max_rounds
        self.threshold = threshold
        self.history: List[ReflectionRecord] = []

    def critique(self, task: str, draft: str) -> str:
        """让批评者对草稿提出具体改进意见。"""
        prompt = f"任务：{task}\n草稿：{draft}\n请指出不足并给出改进建议。"
        return self.critic(prompt).strip()

    def revise(self, task: str, draft: str, critique: str) -> str:
        """依据批评意见修订草稿。"""
        prompt = f"任务：{task}\n草稿：{draft}\n意见：{critique}\n请输出修订后的答案。"
        return self.llm(prompt).strip()

    def score(self, task: str, answer: str) -> float:
        """启发式评分：回答完整度与任务关键词的简单重合度。"""
        if not answer:
            return 0.0
        keys = {w for w in task.split() if len(w) > 1}
        hit = sum(1 for w in keys if w in answer)
        ratio = hit / len(keys) if keys else 1.0
        length_bonus = min(len(answer) / 200.0, 0.2)
        return round(min(ratio * 0.8 + length_bonus, 1.0), 3)

    def run(self, task: str) -> Tuple[str, List[ReflectionRecord]]:
        """执行 草稿-批评-修订 循环，返回最终答案与全部记录。"""
        draft = self.llm(f"任务：{task}\n请给出初稿。").strip()
        self.history = []
        for i in range(1, self.max_rounds + 1):
            critique = self.critique(task, draft)
            revised = self.revise(task, draft, critique)
            s = self.score(task, revised)
            self.history.append(ReflectionRecord(i, draft, critique, revised, s))
            draft = revised
            if s >= self.threshold:
                break
        return draft, self.history


def fake_llm(prompt: str) -> str:
    """占位 LLM：按提示类型返回可预测的答案，便于演示。"""
    if "初稿" in prompt:
        return "这是关于任务的初步回答，内容较简略。"
    if "改进建议" in prompt:
        return "建议补充关键要点与结论，使回答更完整。"
    return "这是修订后的完整回答，包含任务的关键要点、分析与结论。"


if __name__ == "__main__":
    reflector = Reflector(fake_llm, max_rounds=3, threshold=0.8)
    final, records = reflector.run("设计 Agent 反射机制")
    for r in records:
        print(f"round={r.attempt} score={r.score}\n  critique={r.critique}\n  revised={r.revised}")
    print(f"FINAL: {final}")

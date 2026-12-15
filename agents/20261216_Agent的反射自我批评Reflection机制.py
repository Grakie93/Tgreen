"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Reflection 机制：让 Agent 在给出答案后自我批评并迭代改进。日期标记: 2026-12-16"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class ReflectionRecord:
    """一次反思迭代的记录。"""
    round: int
    draft: str
    critique: str
    revised: str


class ReflectiveAgent:
    """带反射/自我批评循环的 Agent。

    每轮先由 draft_fn 生成答案，再由 critique_fn 打分并给出改进意见；
    若分数达到阈值或轮次耗尽则停止，否则用 revise_fn 修正答案。
    """

    def __init__(
        self,
        draft_fn: Callable[[str, Optional[str]], str],
        critique_fn: Callable[[str, str], tuple[float, str]],
        revise_fn: Callable[[str, str, str], str],
        max_rounds: int = 3,
        threshold: float = 0.8,
    ) -> None:
        self.draft_fn = draft_fn
        self.critique_fn = critique_fn
        self.revise_fn = revise_fn
        self.max_rounds = max_rounds
        self.threshold = threshold
        self.history: List[ReflectionRecord] = []

    def run(self, task: str) -> str:
        """执行完整反思循环，返回最终答案。"""
        self.history.clear()
        answer = self.draft_fn(task, None)
        for round_idx in range(1, self.max_rounds + 1):
            score, critique = self.critique_fn(task, answer)
            if score >= self.threshold:
                self.history.append(ReflectionRecord(round_idx, answer, critique, answer))
                break
            revised = self.revise_fn(task, answer, critique)
            self.history.append(ReflectionRecord(round_idx, answer, critique, revised))
            answer = revised
        return answer

    def summary(self) -> str:
        """返回反思过程的简要可读摘要。"""
        lines = [f"第{r.round}轮 批评: {r.critique[:40]}" for r in self.history]
        return "\n".join(lines) or "无反思记录"


def _draft(task: str, _prev: Optional[str]) -> str:
    """占位 LLM 生成函数。"""
    return f"草稿答案: {task}"


def _critique(task: str, answer: str) -> tuple[float, str]:
    """占位 LLM 批评函数，返回 (分数, 意见)。"""
    score = 0.4 if len(answer) < 30 else 0.9
    return score, "答案过于简略，需补充细节" if score < 0.8 else "答案已充分"


def _revise(task: str, answer: str, critique: str) -> str:
    """占位 LLM 修正函数。"""
    return f"{answer}（依据批评改进：{critique}）"


if __name__ == "__main__":
    agent = ReflectiveAgent(_draft, _critique, _revise, max_rounds=3, threshold=0.8)
    final = agent.run("解释反射机制的作用")
    print("最终答案:", final)
    print("--- 反思过程 ---")
    print(agent.summary())

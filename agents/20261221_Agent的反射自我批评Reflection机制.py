"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评（Reflection）机制，2026-12-21。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class ReflectionRecord:
    """一次反思记录：原始输出、批评意见与改进后的输出。"""
    step: int
    draft: str
    critique: str
    revised: str


class ReflectiveAgent:
    """带自我批评循环的 Agent：生成草稿 -> 批评 -> 修订，直至通过或达到上限。

    llm(prompt) 为外部 LLM 调用占位函数；
    reviewer(draft) 返回 (是否通过, 批评意见)。
    """

    def __init__(
        self,
        llm: Callable[[str], str],
        reviewer: Callable[[str], tuple[bool, str]],
        max_rounds: int = 2,
    ) -> None:
        self.llm = llm
        self.reviewer = reviewer
        self.max_rounds = max_rounds
        self.history: List[ReflectionRecord] = []

    def run(self, task: str) -> str:
        """执行任务并返回最终输出。"""
        draft = self.llm(f"完成以下任务：{task}")
        for step in range(1, self.max_rounds + 1):
            ok, critique = self.reviewer(draft)
            if ok:
                self.history.append(ReflectionRecord(step, draft, critique, draft))
                return draft
            revised = self.llm(
                f"任务：{task}\n初稿：{draft}\n批评：{critique}\n请修订改进。"
            )
            self.history.append(ReflectionRecord(step, draft, critique, revised))
            draft = revised
        return draft

    def summary(self) -> str:
        """返回反思过程摘要。"""
        lines = [
            f"第{r.step}轮 | 批评: {r.critique or '无'} | 修订长度: {len(r.revised)}"
            for r in self.history
        ]
        return "\n".join(lines) or "无反思记录"


def demo_llm(prompt: str) -> str:
    """LLM 调用占位函数：根据批评内容模拟修订。"""
    if "请修订" in prompt:
        return "修订版：包含具体步骤与验证方法的答案。"
    return "草稿：一个笼统的答案。"


def demo_reviewer(draft: str) -> tuple[bool, str]:
    """评审占位函数：草稿不够具体则不通过。"""
    if "具体步骤" in draft:
        return True, ""
    return False, "回答过于笼统，缺少具体步骤。"


if __name__ == "__main__":
    agent = ReflectiveAgent(demo_llm, demo_reviewer, max_rounds=3)
    final = agent.run("如何做单元测试？")
    print("最终输出：", final)
    print(agent.summary())

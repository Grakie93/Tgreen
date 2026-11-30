"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评机制 —— 2026-11-30"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, List, Sequence

# 占位：假设存在的 LLM 调用接口
LlmCall = Callable[[str], str]


def call_llm(prompt: str) -> str:
    """占位函数，真实实现应调用 LLM 并返回文本。"""
    return ""


@dataclass
class Reflection:
    """对一次 Agent 输出进行自我批评，产出改进建议。"""

    critic: LlmCall = call_llm
    max_rounds: int = 2
    min_score: float = 0.7

    def critique(self, task: str, answer: str) -> str:
        """返回针对 answer 的批评文本。"""
        prompt = (
            f"任务：{task}\n现有回答：{answer}\n"
            "请指出回答中的错误、遗漏与可改进之处，简明列出。"
        )
        return self.critic(prompt) or "未发现明显问题。"

    def score(self, critique_text: str) -> float:
        """从批评文本估计质量分（越少问题分越高）。"""
        issues = len([s for s in re.split(r"[\n;；]", critique_text) if s.strip()])
        return max(0.0, 1.0 - 0.2 * issues)

    def refine(self, task: str, answer: str, critique_text: str) -> str:
        """依据批评重写回答。"""
        prompt = (
            f"任务：{task}\n原回答：{answer}\n批评：{critique_text}\n"
            "请基于批评给出改进后的最终回答。"
        )
        return self.critic(prompt) or answer


@dataclass
class ReflectiveAgent:
    """带反射循环的 Agent：生成 -> 批评 -> 改进。"""

    generator: LlmCall = call_llm
    reflection: Reflection = field(default_factory=Reflection)
    history: List[dict] = field(default_factory=list)

    def run(self, task: str) -> str:
        """执行任务并在必要时自我批评改进。"""
        answer = self.generator(f"请完成任务：{task}") or ""
        for _ in range(self.reflection.max_rounds):
            critique_text = self.reflection.critique(task, answer)
            s = self.reflection.score(critique_text)
            self.history.append({"task": task, "answer": answer,
                                 "critique": critique_text, "score": s})
            if s >= self.reflection.min_score:
                break
            answer = self.reflection.refine(task, answer, critique_text)
        return answer


if __name__ == "__main__":
    def fake_llm(prompt: str) -> str:
        if "批评" in prompt or "指出" in prompt:
            return "1. 缺少数据依据\n2. 结论过于绝对"
        return "改进后的回答：补充数据并弱化结论。"

    agent = ReflectiveAgent(generator=fake_llm)
    result = agent.run("解释反射机制的作用")
    print("最终回答:", result)
    print("迭代次数:", len(agent.history))

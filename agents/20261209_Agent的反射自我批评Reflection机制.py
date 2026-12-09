"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评机制模块 (2026-12-09)。

提供 ReflectionEngine：对 LLM 产出进行自我批评、打分、修订，并在
分数未达标时循环改进，形成可复用的反思闭环。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence

# 占位 LLM 调用接口：真实环境中替换为具体模型客户端
LLM = Callable[[str], str]


def _call_llm(prompt: str) -> str:
    """占位函数：模拟 LLM 返回。"""
    return ""


@dataclass
class Critique:
    """一次自我批评的结果。"""

    score: int
    issues: List[str] = field(default_factory=list)
    suggestion: str = ""


@dataclass
class ReflectionRecord:
    """反思轮次记录，便于追踪改进轨迹。"""

    round_index: int
    score: int
    output: str


class ReflectionEngine:
    """Agent 的反射引擎：生成 → 批评 → 修订，直到达标或达到上限。"""

    def __init__(
        self,
        llm: LLM,
        threshold: int = 80,
        max_rounds: int = 3,
        critic: Optional[LLM] = None,
    ) -> None:
        """
        :param llm: 主生成函数
        :param threshold: 合格分数阈值 (0-100)
        :param max_rounds: 最大反思轮数
        :param critic: 批评函数，缺省使用 llm
        """
        self.llm = llm
        self.critic = critic or llm
        self.threshold = threshold
        self.max_rounds = max_rounds
        self.records: List[ReflectionRecord] = []

    def _critique(self, task: str, output: str) -> Critique:
        """让批评函数审视输出，解析出分数与问题点。"""
        prompt = (
            f"任务: {task}\n输出: {output}\n"
            "请给出0-100分及问题列表，格式: SCORE: <n>\nISSUES: <a;b>"
        )
        raw = self.critic(prompt)
        score = 0
        issues: List[str] = []
        m = re.search(r"SCORE:\s*(\d+)", raw)
        if m:
            score = min(100, max(0, int(m.group(1))))
        m = re.search(r"ISSUES:\s*(.+)", raw)
        if m:
            issues = [s.strip() for s in m.group(1).split(";") if s.strip()]
        return Critique(score, issues, raw.strip())

    def _revise(self, task: str, output: str, critique: Critique) -> str:
        """基于批评意见修订输出。"""
        prompt = (
            f"任务: {task}\n原输出: {output}\n"
            f"问题: {'; '.join(critique.issues)}\n请给修订版。"
        )
        return self.llm(prompt)

    def run(self, task: str) -> str:
        """执行反射闭环，返回最终输出。"""
        self.records.clear()
        output = self.llm(task)
        for i in range(1, self.max_rounds + 1):
            critique = self._critique(task, output)
            self.records.append(ReflectionRecord(i, critique.score, output))
            if critique.score >= self.threshold:
                break
            output = self._revise(task, output, critique)
        return output


if __name__ == "__main__":
    def demo_llm(prompt: str) -> str:
        if "SCORE:" in prompt:
            return "SCORE: 60\nISSUES: 缺少示例; 表述冗长"
        if "修订版" in prompt:
            return "修订后的简洁答案（含示例）。"
        return "初始草稿答案。"

    engine = ReflectionEngine(demo_llm, threshold=80, max_rounds=2)
    final = engine.run("解释 Python 装饰器")
    print("最终输出:", final)
    for r in engine.records:
        print(f"第{r.round_index}轮 分数={r.score} 输出={r.output}")

"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""反射/自我批评机制（Reflection），日期标记 2026-12-02。

核心思想：Agent 完成一次行动后，让 LLM 对自己的输出进行批评，
根据批评决定是否需要修订，最多进行 max_rounds 轮。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional

# 占位 LLM 调用接口：真实场景替换为具体实现
LLM = Callable[[str], str]


def _fake_llm(prompt: str) -> str:
    """占位函数：模拟 LLM 返回，用于独立运行演示。"""
    if "批评" in prompt:
        return "批评: 回答过于简略，缺少关键细节。"
    return "修订后的完整回答（含细节）。"


@dataclass
class ReflectionResult:
    """反射过程的结果快照。"""

    final_answer: str
    rounds: int
    critiques: List[str] = field(default_factory=list)
    revised: bool = False


class ReflectionAgent:
    """带自我批评机制的 Agent。

    流程：生成初稿 -> 自我批评 -> 若批评有效则修订 -> 重复至收敛或达上限。
    """

    def __init__(
        self,
        llm: LLM,
        max_rounds: int = 2,
        stop_marker: str = "无需修改",
    ) -> None:
        if max_rounds < 0:
            raise ValueError("max_rounds 必须非负")
        self.llm = llm
        self.max_rounds = max_rounds
        self.stop_marker = stop_marker

    def _critique(self, task: str, answer: str) -> str:
        prompt = f"请批评以下回答是否有问题。\n任务:{task}\n回答:{answer}\n"
        return self.llm(prompt).strip()

    def _revise(self, task: str, answer: str, critique: str) -> str:
        prompt = f"根据批评修订回答。\n任务:{task}\n原回答:{answer}\n{critique}\n"
        return self.llm(prompt).strip()

    def run(self, task: str) -> ReflectionResult:
        """执行带反射的任务，返回最终结果。"""
        answer = self.llm(f"请完成任务:{task}").strip()
        critiques: List[str] = []
        revised = False
        rounds = 0
        for _ in range(self.max_rounds):
            critique = self._critique(task, answer)
            if not critique or self.stop_marker in critique:
                break
            critiques.append(critique)
            answer = self._revise(task, answer, critique)
            revised = True
            rounds += 1
        return ReflectionResult(answer, rounds, critiques, revised)


if __name__ == "__main__":
    agent = ReflectionAgent(llm=_fake_llm, max_rounds=2)
    result = agent.run("解释什么是 Agent 的反射机制")
    print("轮数:", result.rounds, "| 是否修订:", result.revised)
    print("最终回答:", result.final_answer)
    for i, c in enumerate(result.critiques, 1):
        print(f"批评{i}:", c)

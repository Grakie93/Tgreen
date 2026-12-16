"""
Agent 的反射/自我批评（Reflection）机制
Auto-generated module skeleton.
"""

"""Agent 反射/自我批评（Reflection）机制，2026-12-17。"""
from dataclasses import dataclass, field
from typing import Callable, List, Optional

Judge = Callable[[str, str], str]  # (任务, 输出) -> 批评文本


@dataclass
class Attempt:
    """一次尝试的产物与批评记录。"""
    output: str
    critique: str = ""
    score: float = 0.0
    round: int = 0


@dataclass
class Reflector:
    """Reflection 核心：执行 -> 自我批评 -> 修订 -> 择优。

    generate: 任务 -> 输出；revise: (任务, 输出, 批评) -> 新输出；
    judge: (任务, 输出) -> 批评文本（空串表示通过）；scorer: 可选打分函数。
    """
    generate: Callable[[str], str]
    revise: Callable[[str, str, str], str]
    judge: Judge
    scorer: Optional[Callable[[str, str], float]] = None
    max_rounds: int = 3
    history: List[Attempt] = field(default_factory=list)

    def _score(self, task: str, output: str) -> float:
        return self.scorer(task, output) if self.scorer else (1.0 if not self.judge(task, output) else 0.0)

    def run(self, task: str) -> Attempt:
        """执行完整反射循环，返回得分最高的尝试。"""
        self.history.clear()
        cur = self.generate(task)
        best = Attempt(cur, round=0, score=self._score(task, cur))
        self.history.append(best)
        for r in range(1, self.max_rounds + 1):
            critique = self.judge(task, cur)
            if not critique:  # 自我批评通过，提前结束
                break
            cur = self.revise(task, cur, critique)
            att = Attempt(cur, critique=critique, score=self._score(task, cur), round=r)
            self.history.append(att)
            if att.score > best.score:
                best = att
        return best


def _mock_generate(task: str) -> str:
    """占位 LLM 调用：初稿。"""
    return f"草稿: {task}（未校验）"


def _mock_judge(task: str, output: str) -> str:
    """占位评审：输出过短或不含关键词则给出批评。"""
    if "校验" in output and len(output) > 20 and "未校验" not in output:
        return ""
    return "缺少校验说明，请补充依据与结论。"


def _mock_revise(task: str, output: str, critique: str) -> str:
    """占位修订：根据批评重写。"""
    return f"终稿: {task}｜已补充校验依据与结论（回应：{critique[:12]}）"


def _mock_scorer(task: str, output: str) -> float:
    """占位打分：通过评审得 1.0，否则按长度给分。"""
    return 1.0 if not _mock_judge(task, output) else min(0.8, len(output) / 100.0)


if __name__ == '__main__':
    reflector = Reflector(
        generate=_mock_generate,
        revise=_mock_revise,
        judge=_mock_judge,
        scorer=_mock_scorer,
        max_rounds=3,
    )
    result = reflector.run("为退款流程写一份操作说明")
    print("最佳输出:", result.output)
    print("最佳得分:", result.score, "| 轮次:", result.round)
    for a in reflector.history:
        print(f"  [round {a.round}] score={a.score:.2f} critique={a.critique!r}")

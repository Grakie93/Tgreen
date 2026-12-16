"""
agnet Loop 设计框架
Auto-generated module skeleton.
"""

"""Agent Loop 设计框架（2026-12-17）：思考-行动-观察 循环的最小可运行实现。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Protocol


class LLM(Protocol):
    """语言模型占位接口。"""

    def generate(self, prompt: str) -> str: ...


def _llm_stub(prompt: str) -> str:
    """占位 LLM：返回简单指令，便于演示。"""
    return f"THINK: 分析任务 -> {prompt}\nACTION: echo(hello)\n"


@dataclass
class Step:
    """单步循环记录。"""

    index: int
    thought: str
    action: str
    observation: str


@dataclass
class AgentLoop:
    """Agent 循环：反复调用 LLM、解析动作、执行工具，直到输出 FINAL 或达上限。"""

    llm: Callable[[str], str]
    tools: dict[str, Callable[[str], str]] = field(default_factory=dict)
    max_steps: int = 5

    def parse(self, raw: str) -> tuple[str, str, str]:
        """解析 LLM 输出，返回 (thought, action, final)。"""
        thought, action, final = "", "", ""
        for line in raw.splitlines():
            if line.startswith("THINK:"):
                thought = line[6:].strip()
            elif line.startswith("ACTION:"):
                action = line[7:].strip()
            elif line.startswith("FINAL:"):
                final = line[6:].strip()
        return thought, action, final

    def dispatch(self, action: str) -> str:
        """执行形如 name(args) 的动作。"""
        if not action:
            return "无动作"
        name, _, rest = action.partition("(")
        args = rest.rstrip(")").strip()
        fn = self.tools.get(name.strip())
        return fn(args) if fn else f"未知工具: {name}"

    def run(self, task: str) -> tuple[str, list[Step]]:
        """运行循环，返回 (最终答案, 步骤列表)。"""
        prompt, history = task, []
        for i in range(1, self.max_steps + 1):
            thought, action, final = self.parse(self.llm(prompt))
            if final:
                history.append(Step(i, thought, "", final))
                return final, history
            obs = self.dispatch(action)
            history.append(Step(i, thought, action, obs))
            prompt = f"{task}\n历史: {history}"
        return "超过最大步数", history


if __name__ == "__main__":
    tools = {"echo": lambda x: f"echoed: {x}"}
    loop = AgentLoop(llm=_llm_stub, tools=tools, max_steps=3)
    answer, steps = loop.run("演示任务")
    for s in steps:
        print(f"[{s.index}] thought={s.thought} action={s.action} obs={s.observation}")
    print("最终:", answer)

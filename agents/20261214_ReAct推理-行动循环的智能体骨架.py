"""
ReAct 推理-行动循环的智能体骨架
Auto-generated module skeleton.
"""

"""ReAct 推理-行动循环的智能体骨架 (2026-12-14)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple

Action = Tuple[str, Dict[str, object]]


@dataclass
class Step:
    """记录单步推理-行动的结果。"""

    thought: str
    action: Action | None
    observation: str


class ReActAgent:
    """ReAct 风格智能体骨架：交替执行推理与工具调用。

    think_fn: 接收 (任务, 历史), 返回 (思考文本, 行动或 None)。
    tools: 工具名 -> 可调用对象, 接收参数字典并返回字符串观察结果。
    """

    def __init__(
        self,
        think_fn: Callable[[str, List[Step]], Tuple[str, Action | None]],
        tools: Dict[str, Callable[[Dict[str, object]], str]],
        max_steps: int = 5,
    ) -> None:
        self.think_fn = think_fn
        self.tools = tools
        self.max_steps = max_steps

    def run(self, task: str) -> List[Step]:
        """执行推理-行动循环，直到模型给出最终答案或达到步数上限。"""
        history: List[Step] = []
        for _ in range(self.max_steps):
            thought, action = self.think_fn(task, history)
            if action is None:
                history.append(Step(thought, None, ""))
                break
            name, args = action
            observation = self._dispatch(name, args)
            history.append(Step(thought, action, observation))
        return history

    def _dispatch(self, name: str, args: Dict[str, object]) -> str:
        """根据工具名分派调用，未注册工具返回错误信息。"""
        tool = self.tools.get(name)
        if tool is None:
            return f"error: unknown tool '{name}'"
        try:
            return str(tool(args))
        except Exception as exc:  # 工具异常应转为观察结果而非中断循环
            return f"error: {exc}"

    @staticmethod
    def format(history: List[Step]) -> str:
        """将历史步骤格式化为可读轨迹文本。"""
        lines: List[str] = []
        for i, step in enumerate(history, 1):
            lines.append(f"[{i}] Thought: {step.thought}")
            if step.action is not None:
                lines.append(f"    Action: {step.action[0]}{step.action[1]}")
                lines.append(f"    Observation: {step.observation}")
        return "\n".join(lines)


def _demo_think(task: str, history: List[Step]) -> Tuple[str, Action | None]:
    """占位推理函数：模拟 LLM 的 think-then-act 输出。"""
    if not history:
        return f"需要先查询 {task} 的信息", ("search", {"query": task})
    last = history[-1]
    return f"根据观察 '{last.observation}'，可以给出结论", None


if __name__ == "__main__":
    demo_tools: Dict[str, Callable[[Dict[str, object]], str]] = {
        "search": lambda a: f"关于 '{a['query']}' 的查询结果：示例数据",
    }
    agent = ReActAgent(_demo_think, demo_tools, max_steps=3)
    print(ReActAgent.format(agent.run("Python 类型注解")))

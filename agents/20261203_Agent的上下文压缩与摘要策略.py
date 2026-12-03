"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略模块。

提供上下文窗口管理，当消息累积超出预算时按策略压缩为摘要。
日期标记：2026-12-03
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List


# 占位 LLM 摘要函数：真实环境替换为模型调用
def _default_summarizer(text: str) -> str:
    return f"[摘要] {text[:60]}..."


@dataclass
class Message:
    """单条对话消息。"""

    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if not self.tokens:
            self.tokens = max(1, len(self.content) // 4)


@dataclass
class ContextCompressor:
    """上下文压缩器：在 token 预算内保留近期消息，旧消息折叠为摘要。

    策略：保留最近 keep_recent 条，更早的消息合并摘要后置于最前。
    """

    max_tokens: int = 2000
    keep_recent: int = 4
    summarizer: Callable[[str], str] = _default_summarizer
    messages: List[Message] = field(default_factory=list)

    def add(self, role: str, content: str) -> None:
        """追加一条消息并按需触发压缩。"""
        self.messages.append(Message(role, content))
        self.compress()

    def _total_tokens(self) -> int:
        return sum(m.tokens for m in self.messages)

    def compress(self) -> None:
        """当总 token 超预算时压缩旧消息。"""
        if self._total_tokens() <= self.max_tokens:
            return
        if len(self.messages) <= self.keep_recent:
            # 无法保留全部近期消息，仅截断最早一条
            self.messages.pop(0)
            return
        old, recent = self.messages[:-self.keep_recent], self.messages[-self.keep_recent:]
        merged = "\n".join(f"{m.role}: {m.content}" for m in old)
        summary = Message("system", self.summarizer(merged))
        self.messages = [summary] + recent

    def render(self) -> str:
        """渲染为可发送的上下文字符串。"""
        return "\n".join(f"{m.role}: {m.content}" for m in self.messages)


if __name__ == '__main__':
    cc = ContextCompressor(max_tokens=50, keep_recent=2)
    for i in range(8):
        cc.add("user", f"这是第 {i} 条较长的消息内容用于触发压缩逻辑测试。")
    print(cc.render())
    print("总 token:", sum(m.tokens for m in cc.messages))

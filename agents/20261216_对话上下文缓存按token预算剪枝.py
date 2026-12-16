"""
对话上下文缓存按 token 预算剪枝
Auto-generated module skeleton.
"""

"""对话上下文缓存按 token 预算剪枝模块。2026-12-16"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class Message:
    """单条对话消息。"""

    role: str
    content: str
    priority: int = 0  # 越大越重要，剪枝时优先保留
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = max(1, len(self.content) // 4)


@dataclass
class ContextCache:
    """按 token 预算维护对话上下文的缓存。

    保证 system 消息与最近消息优先保留，超预算时从低优先级、
    最旧的消息开始丢弃。
    """

    max_tokens: int
    messages: list[Message] = field(default_factory=list)

    @property
    def used_tokens(self) -> int:
        return sum(m.tokens for m in self.messages)

    def add(self, msg: Message) -> None:
        """追加消息并立即按预算剪枝。"""
        self.messages.append(msg)
        self.prune()

    def extend(self, msgs: Iterable[Message]) -> None:
        """批量追加并剪枝一次。"""
        self.messages.extend(msgs)
        self.prune()

    def prune(self) -> list[Message]:
        """按 token 预算剪枝，返回被丢弃的消息列表。"""
        if self.used_tokens <= self.max_tokens:
            return []
        # 索引 0 表示最旧；system 消息不可丢弃
        droppable = [
            i for i, m in enumerate(self.messages)
            if m.role != "system" and i < len(self.messages) - 1
        ]
        droppable.sort(key=lambda i: (self.messages[i].priority, i))
        dropped: list[Message] = []
        for i in droppable:
            if self.used_tokens <= self.max_tokens:
                break
            dropped.append(self.messages.pop(i))
        return dropped

    def render(self) -> list[dict[str, str]]:
        """导出为 LLM 接口所需的字典列表。"""
        return [{"role": m.role, "content": m.content} for m in self.messages]


if __name__ == "__main__":
    cache = ContextCache(max_tokens=60)
    cache.extend([
        Message("system", "你是助手", priority=100),
        Message("user", "你好", priority=1),
        Message("assistant", "你好，有什么可以帮你？", priority=1),
        Message("user", "解释一下缓存剪枝", priority=2),
        Message("assistant", "按预算丢弃低优先级旧消息。", priority=2),
    ])
    print("used:", cache.used_tokens, "/", cache.max_tokens)
    for item in cache.render():
        print(item)

"""
对话上下文缓存按 token 预算剪枝
Auto-generated module skeleton.
"""

# 2026-12-25
"""对话上下文缓存按 token 预算剪枝。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class Message:
    """一条对话消息。"""
    role: str
    content: str
    tokens: int


def default_counter(text: str) -> int:
    """占位 token 计数：粗略按 4 字符/词估算。"""
    return max(1, len(text) // 4)


class ContextCache:
    """按 token 预算维护对话上下文的缓存。

    保留策略：始终保留 system 消息；其余消息按「最近优先」保留，
    超预算时从最旧的 user/assistant 消息开始淘汰。pin() 可标记不可淘汰消息。
    """

    def __init__(self, budget: int, counter: Callable[[str], int] = default_counter) -> None:
        if budget <= 0:
            raise ValueError("budget must be positive")
        self.budget: int = budget
        self.counter: Callable[[str], int] = counter
        self._messages: List[Message] = []
        self._pinned: set[int] = set()

    def add(self, role: str, content: str, pinned: bool = False) -> Message:
        """追加消息，返回新消息对象。"""
        msg = Message(role=role, content=content, tokens=self.counter(content))
        self._messages.append(msg)
        if pinned or role == "system":
            self._pinned.add(id(msg))
        self.prune()
        return msg

    def prune(self) -> List[Message]:
        """按预算淘汰消息，返回被移除的消息列表。"""
        removed: List[Message] = []
        while self._total_tokens() > self.budget:
            victim = self._find_victim()
            if victim is None:
                break
            self._messages.remove(victim)
            self._pinned.discard(id(victim))
            removed.append(victim)
        return removed

    def _find_victim(self) -> Optional[Message]:
        """找到最旧的可淘汰消息。"""
        for msg in self._messages:
            if id(msg) not in self._pinned:
                return msg
        return None

    def _total_tokens(self) -> int:
        return sum(m.tokens for m in self._messages)

    @property
    def messages(self) -> List[Message]:
        """当前保留的消息（只读副本）。"""
        return list(self._messages)

    @property
    def used_tokens(self) -> int:
        return self._total_tokens()


if __name__ == "__main__":
    cache = ContextCache(budget=12)
    cache.add("system", "你是代码助手，回答简洁准确。", pinned=True)
    cache.add("user", "如何读取文件")
    cache.add("assistant", "使用 open 函数并指定编码。")
    cache.add("user", "再详细一点")
    cache.add("assistant", "配合 with 语句自动关闭文件句柄。")

    print(f"预算: {cache.budget}, 使用: {cache.used_tokens}")
    for m in cache.messages:
        print(f"[{m.role}] {m.content} ({m.tokens} tokens)")

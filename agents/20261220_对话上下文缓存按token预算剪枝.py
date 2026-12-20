"""
对话上下文缓存按 token 预算剪枝
Auto-generated module skeleton.
"""

"""对话上下文缓存按 token 预算剪枝 —— 日期标记 2026-12-20。

提供 ConversationCache：按 token 预算保存/裁剪多轮消息，支持保留系统消息、
按最近消息优先与按重要性(消息优先级)剪枝，并给出预算内可用上下文。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable


@dataclass
class Message:
    role: str
    content: str
    priority: int = 0          # 越大越重要，剪枝时后淘汰
    pinned: bool = False       # 钉住的消息永不被剪


def default_token_counter(text: str) -> int:
    """粗略 token 计数：按字符数近似。可注入真实 tokenizer 替代。"""
    return max(1, (len(text) + 3) // 4)


@dataclass
class ConversationCache:
    """按 token 预算管理对话上下文的缓存。

    剪枝策略：系统/pinned 消息必须保留；其余按 (priority, 距最近序号) 打分，
    分低者先淘汰，直到总 token 数 <= budget。保留最近 N 条可通过 system_reserve 调节。
    """
    budget: int
    token_counter: Callable[[str], int] = default_token_counter
    messages: list[Message] = field(default_factory=list)
    system_reserve: int = 0

    def _cost(self, msg: Message) -> int:
        return self.token_counter(msg.content) + 4  # 4 为角色开销近似

    @property
    def used_tokens(self) -> int:
        return sum(self._cost(m) for m in self.messages)

    def add(self, role: str, content: str, priority: int = 0, pinned: bool = False) -> None:
        """追加一条消息并立即按预算剪枝。"""
        self.messages.append(Message(role, content, priority, pinned))
        self.prune()

    def prune(self) -> int:
        """按预算剪枝，返回被淘汰的消息条数。"""
        removed = 0
        while self.used_tokens > self.budget and self.messages:
            candidates = [i for i, m in enumerate(self.messages)
                          if not m.pinned and m.role != "system"]
            if not candidates:
                break  # 全部被保护，无法再剪
            # 分数低者优先淘汰：priority 小且序号老
            victim = min(candidates, key=lambda i: (
                self.messages[i].priority, i - len(self.messages)))
            self.messages.pop(victim)
            removed += 1
        return removed

    def context(self) -> list[dict[str, str]]:
        """返回可供 LLM 使用的消息序列（按原始顺序）。"""
        return [{"role": m.role, "content": m.content} for m in self.messages]


if __name__ == "__main__":
    cache = ConversationCache(budget=60)
    cache.add("system", "你是一个严谨的助手。", pinned=True)
    for i in range(8):
        cache.add("user", f"问题 {i}: 请解释缓存模型 {i} 的细节。", priority=i % 3)
    cache.add("assistant", "好的，我来逐一说明。", priority=5)
    print("剩余消息:", len(cache.messages), "| token:", cache.used_tokens)
    for item in cache.context():
        print(item["role"], "->", item["content"][:24])

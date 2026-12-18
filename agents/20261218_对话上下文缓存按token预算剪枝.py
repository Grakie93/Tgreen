"""
对话上下文缓存按 token 预算剪枝
Auto-generated module skeleton.
"""

"""对话上下文缓存按 token 预算剪枝模块。日期：2026-12-18。"""
from __future__ import annotations
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, List, Optional, Tuple


@dataclass
class Message:
    role: str
    content: str
    tokens: int = 0
    pinned: bool = False


def default_tokenizer(text: str) -> int:
    """占位分词器：按字符数粗略估算 token。"""
    return max(1, (len(text) + 3) // 4)


class ContextCache:
    """按 token 预算剪枝的对话上下文缓存。

    维护一条消息序列, 超过 token 预算时从最旧的非钉住消息开始逐条淘汰,
    保留最近对话与钉住消息, 并提供预算内可回放的上下文视图。
    """

    def __init__(self, max_tokens: int, tokenizer: Callable[[str], int] = default_tokenizer) -> None:
        if max_tokens <= 0:
            raise ValueError("max_tokens must be positive")
        self.max_tokens = max_tokens
        self._tok = tokenizer
        self._items: "OrderedDict[int, Message]" = OrderedDict()
        self._seq = 0
        self._used = 0

    @property
    def used_tokens(self) -> int:
        return self._used

    def add(self, role: str, content: str, pinned: bool = False) -> int:
        """追加一条消息, 返回其序号; 超预算时触发剪枝。"""
        tokens = self._tok(content)
        self._seq += 1
        msg = Message(role=role, content=content, tokens=tokens, pinned=pinned)
        self._items[self._seq] = msg
        self._used += tokens
        if pinned:
            self._evict()
        return self._seq

    def pin(self, seq: int) -> bool:
        """将指定序号消息标记为钉住, 不再被剪枝。"""
        msg = self._items.get(seq)
        if msg is None:
            return False
        msg.pinned = True
        return True

    def _evict(self) -> List[int]:
        """按 FIFO 淘汰非钉住消息直到不超过预算, 返回被淘汰序号。"""
        removed: List[int] = []
        for seq in list(self._items.keys()):
            if self._used <= self.max_tokens:
                break
            msg = self._items[seq]
            if msg.pinned:
                continue
            del self._items[seq]
            self._used -= msg.tokens
            removed.append(seq)
        return removed

    def context(self) -> List[Message]:
        """返回当前预算内的消息序列(按时间顺序)。"""
        return list(self._items.values())

    def render(self) -> List[Tuple[str, str]]:
        """返回可回放的角色-内容对。"""
        return [(m.role, m.content) for m in self._items.values()]

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"ContextCache(used={self._used}/{self.max_tokens}, n={len(self._items)})"


if __name__ == "__main__":
    cache = ContextCache(max_tokens=40)
    s1 = cache.add("system", "you are a helpful assistant", pinned=True)
    for i in range(6):
        cache.add("user", f"提问内容第{i}条, 大致二十个字左右吧")
    cache.add("assistant", "收到, 正在处理")
    print(repr(cache))
    for role, content in cache.render():
        print(f"[{role}] {content[:24]}")
    print("pinned seq:", s1, "still present:", s1 in cache._items)

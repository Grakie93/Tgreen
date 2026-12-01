"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Agent 上下文压缩与摘要策略模块。

日期标记: 2026-12-01
"""

from dataclasses import dataclass, field
from typing import Callable, List, Protocol


class LLMProtocol(Protocol):
    """LLM 调用接口，实际使用时可替换为真实实现。"""

    def __call__(self, prompt: str) -> str: ...


@dataclass
class Message:
    """一条上下文消息。"""

    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            self.tokens = max(1, len(self.content) // 4)


class ContextCompressor:
    """在 token 预算内压缩对话上下文，并生成摘要。

    策略:
      1. 若总 token 未超预算，原样返回。
      2. 否则保留最近消息（尾部），中部消息折叠为摘要。
    """

    def __init__(
        self,
        summarizer: LLMProtocol,
        max_tokens: int = 2000,
        keep_recent: int = 4,
    ) -> None:
        self.summarizer = summarizer
        self.max_tokens = max_tokens
        self.keep_recent = keep_recent

    def _total(self, msgs: List[Message]) -> int:
        return sum(m.tokens for m in msgs)

    def _summarize(self, msgs: List[Message]) -> Message:
        text = "\n".join(f"{m.role}: {m.content}" for m in msgs)
        summary = self.summarizer(f"请用简洁中文总结以下对话要点:\n{text}")
        return Message(role="system", content=f"[摘要] {summary}")

    def compress(self, messages: List[Message]) -> List[Message]:
        """压缩消息列表，确保 token 不超过预算。"""
        if self._total(messages) <= self.max_tokens:
            return list(messages)

        recent = messages[-self.keep_recent:]
        head = messages[:-self.keep_recent] if len(messages) > self.keep_recent else []
        result: List[Message] = []
        if head and self._total(head) > 0:
            result.append(self._summarize(head))
        result.extend(recent)

        # 仍超预算时丢弃最旧的非 system 消息
        while self._total(result) > self.max_tokens and len(result) > 1:
            drop_idx = next(
                (i for i, m in enumerate(result) if m.role != "system"), 0
            )
            result.pop(drop_idx)
        return result


def fake_llm(prompt: str) -> str:
    """占位 LLM：返回截断的伪摘要。"""
    return (prompt[:40] + "...") if len(prompt) > 40 else prompt


if __name__ == "__main__":
    msgs = [
        Message("user", "请帮我分析这份超长日志文件。" * 5),
        Message("assistant", "好的，正在读取文件内容。" * 5),
        Message("user", "重点关注错误堆栈部分。" * 5),
        Message("assistant", "发现 3 处空指针异常。" * 5),
        Message("user", "请给出修复建议。" * 5),
        Message("assistant", "建议增加空值校验。" * 5),
    ]
    compressor = ContextCompressor(summarizer=fake_llm, max_tokens=60, keep_recent=3)
    print("原始 tokens:", sum(m.tokens for m in msgs))
    for m in compressor.compress(msgs):
        print(f"[{m.role}] {m.content} (tokens={m.tokens})")

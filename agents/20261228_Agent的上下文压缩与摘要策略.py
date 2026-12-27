"""
Agent 的上下文压缩与摘要策略
Auto-generated module skeleton.
"""

"""Context compression and summarization strategies for LLM agents (2026-12-28)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Sequence


@dataclass(frozen=True)
class Message:
    """A single conversation turn."""
    role: str
    content: str
    tokens: int = 0

    def __post_init__(self) -> None:
        if self.tokens <= 0:
            object.__setattr__(self, "tokens", max(1, len(self.content) // 4))


@dataclass
class SummaryState:
    """Holds the rolling summary text and the messages already folded into it."""
    summary: str = ""
    folded_count: int = 0


def _default_summarizer(messages: Sequence[Message]) -> str:
    """Placeholder LLM call: replace with a real model invocation."""
    joined = " | ".join(f"{m.role}: {m.content}" for m in messages)
    return joined[:500]


class ContextCompressor:
    """Keeps an agent's context under a token budget via truncation and summarization.

    Strategy: drop oldest turns first, fold the dropped turns into a rolling
    summary produced by an injectable summarizer, and finally hard-truncate
    the summary itself if it alone exceeds the budget.
    """

    def __init__(
        self,
        budget: int,
        keep_recent: int = 4,
        summarizer: Callable[[Sequence[Message]], str] | None = None,
    ) -> None:
        self.budget = budget
        self.keep_recent = keep_recent
        self.summarizer = summarizer or _default_summarizer
        self.state = SummaryState()

    def _summary_cost(self) -> int:
        return max(1, len(self.state.summary) // 4) if self.state.summary else 0

    def _total_cost(self, msgs: Sequence[Message]) -> int:
        return self._summary_cost() + sum(m.tokens for m in msgs)

    def compress(self, messages: Iterable[Message]) -> List[Message]:
        """Return the messages that fit within budget, updating the summary."""
        msgs: List[Message] = list(messages)
        if self._total_cost(msgs) <= self.budget:
            return msgs

        overflow = len(msgs) - self.keep_recent
        if overflow > 0:
            dropped, msgs = msgs[:overflow], msgs[overflow:]
            self.state.summary = self.summarizer([*self._folded_messages(dropped)])
            self.state.folded_count += len(dropped)

        # Trim oldest remaining messages until the budget is respected.
        while msgs and self._total_cost(msgs) > self.budget and len(msgs) > 1:
            msgs.pop(0)

        # Last resort: truncate the summary itself.
        summary_budget = max(0, self.budget - sum(m.tokens for m in msgs))
        if self._summary_cost() > summary_budget:
            self.state.summary = self.state.summary[: summary_budget * 4]
        return msgs

    def _folded_messages(self, dropped: Sequence[Message]) -> Sequence[Message]:
        """Messages to feed the summarizer: prior summary plus newly dropped turns."""
        prior = [Message("system", f"[prior summary] {self.state.summary}")] if self.state.summary else []
        return [*prior, *dropped]

    def render(self, messages: Sequence[Message]) -> List[Message]:
        """Prepend a system summary message when present."""
        if not self.state.summary:
            return list(messages)
        return [Message("system", f"[summary] {self.state.summary}"), *messages]


def demo() -> None:
    history = [
        Message("user", f"turn {i}: " + "context detail " * 10)
        for i in range(12)
    ]
    compressor = ContextCompressor(budget=220, keep_recent=4)
    kept = compressor.compress(history)
    rendered = compressor.render(kept)
    print("kept:", len(kept), "folded:", compressor.state.folded_count)
    print("rendered tokens:", sum(m.tokens for m in rendered))
    print("summary:", compressor.state.summary[:120])


if __name__ == '__main__':
    demo()

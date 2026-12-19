"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线模块（2026-12-19）。"""
from __future__ import annotations
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Callable, Deque, Dict, List, Optional


@dataclass
class Message:
    """总线上的消息单元。"""
    sender: str
    channel: str
    payload: dict = field(default_factory=dict)
    seq: int = 0


class MessageBus:
    """多智能体消息总线：支持频道订阅、广播与点对点投递。"""

    def __init__(self) -> None:
        self._subs: Dict[str, List[Callable[[Message], None]]] = defaultdict(list)
        self._pending: Dict[str, Deque[Message]] = defaultdict(deque)
        self._seq = 0

    def subscribe(self, channel: str, handler: Callable[[Message], None]) -> None:
        """订阅指定频道，handler 接收 Message。"""
        self._subs[channel].append(handler)

    def publish(self, sender: str, channel: str, payload: Optional[dict] = None) -> Message:
        """向频道发布消息并同步分发给订阅者；无订阅者则暂存。"""
        self._seq += 1
        msg = Message(sender=sender, channel=channel, payload=payload or {}, seq=self._seq)
        handlers = self._subs.get(channel)
        if handlers:
            for h in handlers:
                h(msg)
        else:
            self._pending[channel].append(msg)
        return msg

    def send(self, sender: str, receiver: str, payload: Optional[dict] = None) -> Message:
        """点对点投递：使用 `@receiver` 频道。"""
        return self.publish(sender, f"@{receiver}", payload)

    def drain(self, channel: str) -> List[Message]:
        """取出频道中暂存的消息。"""
        q = self._pending.pop(channel, None)
        return list(q) if q else []


if __name__ == "__main__":
    bus = MessageBus()
    log: List[str] = []
    bus.subscribe("chat", lambda m: log.append(f"{m.sender}->chat:{m.payload}"))
    bus.subscribe("@planner", lambda m: log.append(f"{m.sender}->planner:{m.payload}"))
    bus.publish("planner", "chat", {"task": "split"})
    bus.send("planner", "worker", {"job": 1})
    bus.send("planner", "worker", {"job": 2})
    print(log)
    print("pending worker:", len(bus.drain("@worker")))

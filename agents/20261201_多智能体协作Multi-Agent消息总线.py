"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线模块。日期: 2026-12-01"""
from __future__ import annotations

import queue
import threading
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Message:
    """总线中传递的消息单元。"""
    sender: str
    topic: str
    payload: str
    recipients: Optional[List[str]] = None  # None 表示广播


class MessageBus:
    """线程安全的多智能体消息总线，支持订阅、广播与定向投递。

    每个智能体拥有独立收件队列，通过 subscribe 注册后即可使用
    send / broadcast 投递消息，receive 以阻塞方式拉取自身消息。
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._queues: Dict[str, "queue.Queue[Message]"] = {}
        self._handlers: Dict[str, List[Callable[[Message], None]]] = {}
        self._history: List[Message] = []

    def register(self, agent_id: str) -> None:
        """注册智能体并为其创建收件队列。"""
        with self._lock:
            self._queues.setdefault(agent_id, queue.Queue())

    def subscribe(self, topic: str, handler: Callable[[Message], None]) -> None:
        """按主题注册回调处理器。"""
        with self._lock:
            self._handlers.setdefault(topic, []).append(handler)

    def send(self, msg: Message) -> int:
        """投递消息，返回实际接收者数量。"""
        with self._lock:
            self._history.append(msg)
            targets = msg.recipients if msg.recipients is not None else list(self._queues)
            delivered = 0
            for agent_id in targets:
                q = self._queues.get(agent_id)
                if q is not None:
                    q.put(msg)
                    delivered += 1
            handlers = list(self._handlers.get(msg.topic, []))
        for handler in handlers:
            handler(msg)
        return delivered

    def broadcast(self, sender: str, topic: str, payload: str) -> int:
        """向所有已注册智能体广播消息。"""
        return self.send(Message(sender=sender, topic=topic, payload=payload))

    def receive(self, agent_id: str, timeout: float = 1.0) -> Optional[Message]:
        """阻塞拉取智能体的下一条消息，超时返回 None。"""
        q = self._queues.get(agent_id)
        if q is None:
            return None
        try:
            return q.get(timeout=timeout)
        except queue.Empty:
            return None

    def history(self) -> List[Message]:
        """返回消息历史快照。"""
        with self._lock:
            return list(self._history)


if __name__ == '__main__':
    bus = MessageBus()
    for aid in ("planner", "executor", "reviewer"):
        bus.register(aid)

    bus.subscribe("task", lambda m: print(f"[订阅回调] {m.sender} -> {m.topic}: {m.payload}"))

    bus.broadcast("planner", "task", "拆分需求为三个子任务")
    bus.send(Message("planner", "review", "请审查子任务", recipients=["reviewer"]))

    for aid in ("executor", "reviewer"):
        msg = bus.receive(aid)
        if msg:
            print(f"{aid} 收到: {msg.topic} | {msg.payload}")
    print(f"历史消息数: {len(bus.history())}")

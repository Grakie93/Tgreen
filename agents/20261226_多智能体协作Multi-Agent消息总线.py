"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""Multi-Agent 消息总线 (2026-12-26)"""
from __future__ import annotations
import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass(frozen=True)
class Message:
    """总线上的单条消息: 发送者、主题、负载、时间戳。"""
    sender: str
    topic: str
    payload: str
    ts: float = field(default_factory=time.time)


class MessageBus:
    """多智能体协作的消息总线: 按主题路由, 支持同步发布与阻塞订阅。"""

    def __init__(self) -> None:
        self._queues: Dict[str, queue.Queue[Message]] = {}
        self._subs: Dict[str, List[Callable[[Message], None]]] = {}
        self._lock = threading.Lock()

    def publish(self, msg: Message) -> int:
        """发布消息, 返回成功投递的订阅者数量。"""
        with self._lock:
            q = self._queues.setdefault(msg.topic, queue.Queue())
            callbacks = list(self._subs.get(msg.topic, []))
        q.put(msg)
        for cb in callbacks:
            cb(msg)
        return len(callbacks)

    def subscribe(self, topic: str, handler: Callable[[Message], None]) -> None:
        """注册回调式订阅者。"""
        with self._lock:
            self._subs.setdefault(topic, []).append(handler)

    def receive(self, topic: str, timeout: Optional[float] = None) -> Optional[Message]:
        """从主题队列阻塞取出一条消息, 超时返回 None。"""
        with self._lock:
            q = self._queues.setdefault(topic, queue.Queue())
        try:
            return q.get(timeout=timeout)
        except queue.Empty:
            return None


if __name__ == '__main__':
    bus: MessageBus = MessageBus()
    log: List[str] = []
    bus.subscribe('plan', lambda m: log.append(f"[{m.sender}]->plan: {m.payload}"))
    bus.publish(Message('planner', 'plan', 'task split done'))
    got = bus.receive('plan', timeout=0.5)
    print(log)
    print('received:', got.sender, got.payload)

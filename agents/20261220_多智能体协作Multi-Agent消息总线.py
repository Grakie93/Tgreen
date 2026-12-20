"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线（Multi-Agent Message Bus）模块。

提供线程安全的发布/订阅消息总线，支持按主题广播、定向投递与请求-响应模式。
"""
from __future__ import annotations

import queue
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Message:
    """总线上的单条消息。"""

    topic: str
    payload: Any
    sender: str = "anonymous"
    reply_to: Optional[str] = None


class MessageBus:
    """多智能体消息总线，线程安全。

    智能体通过 ``register`` 订阅主题并得到自己的收件箱队列，
    通过 ``publish`` 向主题广播，通过 ``request`` 进行同步请求-响应。
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._inboxes: Dict[str, "queue.Queue[Message]"] = {}
        self._subs: Dict[str, List[str]] = {}
        self._handlers: Dict[str, Callable[[Message], Any]] = {}

    def register(self, agent_id: str) -> "queue.Queue[Message]":
        """为智能体注册收件箱，返回其专属队列。"""
        with self._lock:
            if agent_id not in self._inboxes:
                self._inboxes[agent_id] = queue.Queue()
            return self._inboxes[agent_id]

    def subscribe(self, agent_id: str, topic: str) -> None:
        """订阅指定主题，消息将投递到该智能体的收件箱。"""
        with self._lock:
            self.register(agent_id)
            self._subs.setdefault(topic, [])
            if agent_id not in self._subs[topic]:
                self._subs[topic].append(agent_id)

    def publish(self, message: Message) -> int:
        """向主题广播消息，返回投递的订阅者数量。"""
        with self._lock:
            targets = list(self._subs.get(message.topic, []))
            for agent_id in targets:
                self._inboxes[agent_id].put(message)
            return len(targets)

    def direct(self, agent_id: str, message: Message) -> None:
        """向指定智能体定向投递消息。"""
        with self._lock:
            self.register(agent_id)
            self._inboxes[agent_id].put(message)

    def register_handler(self, topic: str, handler: Callable[[Message], Any]) -> None:
        """注册主题处理器，用于请求-响应模式。"""
        with self._lock:
            self._handlers[topic] = handler

    def request(self, topic: str, payload: Any, timeout: float = 5.0) -> Any:
        """同步请求-响应：调用主题处理器并返回其结果。"""
        with self._lock:
            handler = self._handlers.get(topic)
        if handler is None:
            raise KeyError(f"no handler registered for topic: {topic}")
        return handler(Message(topic=topic, payload=payload, sender="bus"))

    def receive(self, agent_id: str, timeout: Optional[float] = None) -> Message:
        """从智能体收件箱取出下一条消息。"""
        with self._lock:
            inbox = self.register(agent_id)
        return inbox.get(timeout=timeout)

    def pending(self, agent_id: str) -> int:
        """返回智能体收件箱中待处理消息数量。"""
        with self._lock:
            return self._inboxes.get(agent_id, queue.Queue()).qsize()


if __name__ == "__main__":
    bus = MessageBus()
    planner, executor = "planner", "executor"
    bus.subscribe(planner, "task.created")
    bus.subscribe(executor, "task.created")
    bus.register_handler("task.describe", lambda m: f"handled: {m.payload}")

    sent = bus.publish(Message("task.created", {"id": 1}, sender=planner))
    print(f"published to {sent} subscribers")
    print("planner got:", bus.receive(planner).payload)
    print("executor got:", bus.receive(executor).payload)
    print("request result:", bus.request("task.describe", {"id": 1}))

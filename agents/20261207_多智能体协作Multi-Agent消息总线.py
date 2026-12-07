"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线 (Multi-Agent Message Bus) — 2026-12-07"""
from __future__ import annotations

import queue
import threading
import uuid
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class Message:
    """总线中的一条消息。"""
    sender: str
    topic: str
    payload: dict = field(default_factory=dict)
    msg_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])


class MessageBus:
    """多智能体协作消息总线：支持主题订阅、点对点收发。

    每个 agent 拥有一个独立收件箱（queue.Queue）。发布到主题的消息会
    分发给该主题所有订阅者；也可直接投递到指定 agent 的收件箱。
    """

    def __init__(self) -> None:
        self._inboxes: Dict[str, "queue.Queue[Message]"] = {}
        self._topics: Dict[str, List[str]] = {}
        self._lock = threading.Lock()

    def register(self, agent_id: str) -> None:
        """注册智能体并为其创建收件箱。"""
        with self._lock:
            self._inboxes.setdefault(agent_id, queue.Queue())

    def subscribe(self, agent_id: str, topic: str) -> None:
        """订阅主题，agent 会收到该主题下发布的消息。"""
        self.register(agent_id)
        with self._lock:
            subs = self._topics.setdefault(topic, [])
            if agent_id not in subs:
                subs.append(agent_id)

    def publish(self, sender: str, topic: str, payload: Optional[dict] = None) -> int:
        """向主题发布消息，返回分发数量。"""
        msg = Message(sender=sender, topic=topic, payload=payload or {})
        with self._lock:
            targets = list(self._topics.get(topic, []))
        for agent_id in targets:
            self._inboxes[agent_id].put(msg)
        return len(targets)

    def send(self, sender: str, receiver: str, payload: Optional[dict] = None) -> None:
        """点对点投递消息。"""
        self.register(receiver)
        msg = Message(sender=sender, topic=f"@{receiver}", payload=payload or {})
        self._inboxes[receiver].put(msg)

    def receive(self, agent_id: str, timeout: float = 0.5) -> Optional[Message]:
        """从收件箱取一条消息，超时返回 None。"""
        self.register(agent_id)
        try:
            return self._inboxes[agent_id].get(timeout=timeout)
        except queue.Empty:
            return None

    def run_agent(self, agent_id: str, handler: Callable[[Message], None],
                  stop: threading.Event, timeout: float = 0.2) -> None:
        """在后台线程中持续消费消息并交给 handler 处理。"""
        def loop() -> None:
            while not stop.is_set():
                msg = self.receive(agent_id, timeout)
                if msg is not None:
                    handler(msg)

        threading.Thread(target=loop, name=f"agent-{agent_id}", daemon=True).start()


if __name__ == "__main__":
    import time

    bus = MessageBus()
    stop = threading.Event()

    def planner_handler(msg: Message) -> None:
        print(f"[planner] 收到 {msg.sender}: {msg.payload}")
        bus.publish("planner", "tasks", {"task": "summarize", "origin": msg.sender})

    def worker_handler(msg: Message) -> None:
        print(f"[{msg.sender}] 处理任务: {msg.payload}")
        bus.send("worker", "planner", {"done": msg.payload.get("task")})

    for agent in ("planner", "worker"):
        bus.register(agent)
    bus.subscribe("planner", "requests")
    bus.subscribe("worker", "tasks")

    bus.run_agent("planner", planner_handler, stop)
    bus.run_agent("worker", worker_handler, stop)

    bus.publish("user", "requests", {"query": "analyze logs"})
    time.sleep(1.0)
    stop.set()
    print("演示结束")

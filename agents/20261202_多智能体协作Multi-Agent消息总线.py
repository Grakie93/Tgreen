"""
多智能体协作（Multi-Agent）消息总线
Auto-generated module skeleton.
"""

"""多智能体协作消息总线，2026-12-02。

提供轻量的发布/订阅消息总线，支持智能体注册、广播与点对点消息。
使用方法：
    bus = MessageBus()
    bus.register("alice", handler)
    bus.publish("hello", sender="alice")
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Any


@dataclass
class Message:
    """总线中传递的消息对象。"""
    sender: str
    topic: str
    payload: Any = None
    target: str | None = None  # 为空表示广播


Handler = Callable[[Message], None]


class MessageBus:
    """多智能体消息总线，支持注册、广播和定向发送。"""

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[Handler]] = {}
        self._history: List[Message] = []

    def register(self, topic: str, handler: Handler) -> None:
        """将处理函数订阅到指定主题。"""
        self._subscribers.setdefault(topic, []).append(handler)

    def _dispatch(self, msg: Message) -> None:
        for handler in self._subscribers.get(msg.topic, []):
            handler(msg)

    def publish(self, topic: str, sender: str, payload: Any = None) -> None:
        """向订阅该主题的所有智能体广播消息。"""
        msg = Message(sender=sender, topic=topic, payload=payload)
        self._history.append(msg)
        self._dispatch(msg)

    def send(self, target: str, topic: str, sender: str, payload: Any = None) -> None:
        """向指定智能体发送定向消息（topic 作路由键）。"""
        msg = Message(sender=sender, topic=topic, payload=payload, target=target)
        self._history.append(msg)
        for handler in self._subscribers.get(target, []):
            handler(msg)

    def history(self) -> List[Message]:
        """返回全部已处理消息的副本。"""
        return list(self._history)


def make_agent(name: str) -> Handler:
    """创建一个简单智能体，打印收到的消息。"""
    def handle(msg: Message) -> None:
        if msg.target is None or msg.target == name:
            print(f"[{name}] 收到来自 {msg.sender} 的 {msg.topic}: {msg.payload}")
    return handle


if __name__ == '__main__':
    bus = MessageBus()
    bus.register("task", make_agent("alice"))
    bus.register("task", make_agent("bob"))
    bus.register("bob", make_agent("bob"))

    bus.publish("task", sender="orchestrator", payload={"step": 1})
    bus.send(target="bob", topic="bob", sender="alice", payload="hi bob")
    print(f"消息总数: {len(bus.history())}")

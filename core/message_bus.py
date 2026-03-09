"""
Agent 间通信总线 — 支持发布/订阅模式和冲突仲裁
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class Message:
    sender: str
    receiver: str  # "*" for broadcast
    msg_type: str  # request | response | conflict | decision | update
    content: dict[str, Any]
    priority: int = 0  # higher = more urgent
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class MessageBus:
    """
    中央消息总线：
    - Agent 之间通过消息通信
    - AI Scientist (orchestrator) 可监听所有消息
    - 支持冲突检测 & 仲裁请求
    """

    def __init__(self):
        self._subscribers: dict[str, list[Callable[[Message], None]]] = {}
        self._message_log: list[Message] = []
        self._conflict_queue: list[Message] = []

    def subscribe(self, agent_name: str, callback: Callable[[Message], None]) -> None:
        self._subscribers.setdefault(agent_name, []).append(callback)

    def publish(self, msg: Message) -> None:
        self._message_log.append(msg)
        logger.debug(f"[MsgBus] {msg.sender} -> {msg.receiver}: {msg.msg_type}")

        if msg.msg_type == "conflict":
            self._conflict_queue.append(msg)
            # 冲突消息自动路由给 orchestrator
            for cb in self._subscribers.get("orchestrator", []):
                cb(msg)
            return

        # 广播或定向投递
        if msg.receiver == "*":
            for name, callbacks in self._subscribers.items():
                if name != msg.sender:
                    for cb in callbacks:
                        cb(msg)
        else:
            for cb in self._subscribers.get(msg.receiver, []):
                cb(msg)

    def get_conflicts(self) -> list[Message]:
        conflicts = list(self._conflict_queue)
        self._conflict_queue.clear()
        return conflicts

    def get_log(self, last_n: int = 20) -> list[Message]:
        return self._message_log[-last_n:]

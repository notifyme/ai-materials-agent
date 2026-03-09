"""
Agent 基类 — 所有专业 Agent 的公共抽象
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any
import logging

from core.state import ResearchState
from core.message_bus import MessageBus, Message
from tools.llm_client import LLMClient

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    每个 Agent 拥有:
    - 角色名称 & 系统提示词
    - 对全局 ResearchState 的读写权限
    - 通过 MessageBus 与其他 Agent 通信
    - 通过 LLMClient 调用基座模型进行推理
    """

    name: str = "BaseAgent"
    role_description: str = ""

    def __init__(
        self,
        state: ResearchState,
        bus: MessageBus,
        llm: LLMClient,
        domain_config: dict[str, Any] | None = None,
    ):
        self.state = state
        self.bus = bus
        self.llm = llm
        self.domain_config = domain_config or {}

        # 注册消息订阅
        self.bus.subscribe(self.name.lower(), self._on_message)
        self._inbox: list[Message] = []

    def _on_message(self, msg: Message) -> None:
        self._inbox.append(msg)

    def get_system_prompt(self) -> str:
        """构建 Agent 的系统提示词，融合角色定义 + 领域约束 + 当前状态"""
        domain_context = ""
        if self.domain_config:
            domain_context = f"\n\n## 领域约束\n{self._format_domain_config()}"

        return (
            f"# Role: {self.name}\n\n"
            f"{self.role_description}\n"
            f"{domain_context}\n\n"
            f"## 当前研究状态\n{self.state.to_context_string()}\n\n"
            f"## 输出要求\n"
            f"请以 JSON 格式返回结果，不要包含 markdown 代码块标记。"
        )

    def _format_domain_config(self) -> str:
        import json
        return json.dumps(self.domain_config, ensure_ascii=False, indent=2)

    @abstractmethod
    def run(self) -> dict[str, Any]:
        """
        执行 Agent 的核心逻辑，返回结构化结果。
        每个子类实现具体的：
        - 构造 user prompt
        - 调用 LLM
        - 解析结果并更新 state
        """
        ...

    def send_message(self, receiver: str, msg_type: str, content: dict[str, Any], priority: int = 0) -> None:
        self.bus.publish(Message(
            sender=self.name.lower(),
            receiver=receiver,
            msg_type=msg_type,
            content=content,
            priority=priority,
        ))

    def raise_conflict(self, description: str, details: dict[str, Any]) -> None:
        """向 AI Scientist 报告冲突"""
        self.bus.publish(Message(
            sender=self.name.lower(),
            receiver="orchestrator",
            msg_type="conflict",
            content={"description": description, **details},
            priority=10,
        ))

    def drain_inbox(self) -> list[Message]:
        msgs = list(self._inbox)
        self._inbox.clear()
        return msgs

"""
研究状态管理 — 跟踪整个科研闭环的状态流转
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from datetime import datetime
import json


class Phase(str, Enum):
    """科研闭环阶段"""
    HYPOTHESIS = "hypothesis"          # 假设生成
    EXPERIMENT_DESIGN = "experiment_design"  # 实验设计
    EXECUTION = "execution"            # 实验执行
    CHARACTERIZATION = "characterization"   # 表征分析
    ANALYSIS = "analysis"              # 数据融合 & 模型更新
    DECISION = "decision"              # AI Scientist 全局决策


class ResearchGoalStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Hypothesis:
    id: str
    description: str
    rationale: str
    target_properties: dict[str, Any]
    confidence: float = 0.5
    status: str = "proposed"  # proposed | testing | validated | rejected
    evidence: list[str] = field(default_factory=list)


@dataclass
class Experiment:
    id: str
    hypothesis_id: str
    parameters: dict[str, Any]        # 实验参数
    expected_outcome: dict[str, Any]  # 预期结果
    actual_outcome: dict[str, Any] | None = None
    status: str = "designed"  # designed | queued | running | completed | failed
    characterization_results: dict[str, Any] = field(default_factory=dict)


@dataclass
class KnowledgeEntry:
    """从实验/分析中提取的知识条目"""
    source_experiment_id: str
    insight: str
    category: str  # structure-property | process-structure | theory-validation
    confidence: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ResearchState:
    """
    全局研究状态 — AI Scientist 的核心数据结构
    所有 Agent 共享和更新此状态
    """
    # 研究目标
    goal: str = ""
    goal_status: ResearchGoalStatus = ResearchGoalStatus.ACTIVE
    domain: str = ""

    # 当前阶段
    current_phase: Phase = Phase.HYPOTHESIS
    iteration: int = 0
    max_iterations: int = 20

    # 假设库
    hypotheses: list[Hypothesis] = field(default_factory=list)

    # 实验记录
    experiments: list[Experiment] = field(default_factory=list)

    # 知识库（持续积累）
    knowledge_base: list[KnowledgeEntry] = field(default_factory=list)

    # Agent 间消息日志
    agent_messages: list[dict[str, Any]] = field(default_factory=list)

    # 全局上下文（领域特定约束等）
    context: dict[str, Any] = field(default_factory=dict)

    # 性能指标
    metrics: dict[str, list[float]] = field(default_factory=dict)

    def add_hypothesis(self, h: Hypothesis) -> None:
        self.hypotheses.append(h)

    def add_experiment(self, e: Experiment) -> None:
        self.experiments.append(e)

    def add_knowledge(self, k: KnowledgeEntry) -> None:
        self.knowledge_base.append(k)

    def log_message(self, sender: str, receiver: str, content: str, msg_type: str = "info") -> None:
        self.agent_messages.append({
            "timestamp": datetime.now().isoformat(),
            "sender": sender,
            "receiver": receiver,
            "type": msg_type,
            "content": content,
        })

    def get_active_hypotheses(self) -> list[Hypothesis]:
        return [h for h in self.hypotheses if h.status in ("proposed", "testing")]

    def get_pending_experiments(self) -> list[Experiment]:
        return [e for e in self.experiments if e.status in ("designed", "queued")]

    def summary(self) -> str:
        return (
            f"=== Research State (Iteration {self.iteration}) ===\n"
            f"Goal: {self.goal}\n"
            f"Domain: {self.domain}\n"
            f"Phase: {self.current_phase.value}\n"
            f"Hypotheses: {len(self.hypotheses)} "
            f"(active: {len(self.get_active_hypotheses())})\n"
            f"Experiments: {len(self.experiments)} "
            f"(pending: {len(self.get_pending_experiments())})\n"
            f"Knowledge entries: {len(self.knowledge_base)}\n"
        )

    def to_context_string(self) -> str:
        """序列化为 LLM 可读的上下文"""
        parts = [self.summary(), "\n--- Active Hypotheses ---"]
        for h in self.get_active_hypotheses():
            parts.append(
                f"  [{h.id}] {h.description} "
                f"(confidence={h.confidence:.2f}, status={h.status})"
            )

        recent_exp = self.experiments[-5:] if self.experiments else []
        if recent_exp:
            parts.append("\n--- Recent Experiments ---")
            for e in recent_exp:
                parts.append(
                    f"  [{e.id}] hyp={e.hypothesis_id} status={e.status} "
                    f"params={json.dumps(e.parameters, ensure_ascii=False)}"
                )

        recent_knowledge = self.knowledge_base[-5:] if self.knowledge_base else []
        if recent_knowledge:
            parts.append("\n--- Recent Knowledge ---")
            for k in recent_knowledge:
                parts.append(f"  [{k.category}] {k.insight}")

        if self.context:
            parts.append(f"\n--- Domain Context ---\n{json.dumps(self.context, ensure_ascii=False, indent=2)}")

        return "\n".join(parts)

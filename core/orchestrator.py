"""
AI Scientist — 科研总调度大脑

核心职责：
- 定义科研目标
- 自主决策 · 自动化执行
- 跨 Agent 冲突消解与全局权衡决策
- 判断研究收敛/终止条件
"""
from __future__ import annotations
from typing import Any
import logging

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from core.state import ResearchState, Phase
from core.message_bus import MessageBus, Message
from core.base_agent import BaseAgent
from tools.llm_client import LLMClient

from agents.researcher import ResearcherAgent
from agents.designer import DesignerAgent
from agents.manufacturer import ManufacturerAgent
from agents.characterizer import CharacterizerAgent
from agents.analyst import AnalystAgent

logger = logging.getLogger(__name__)
console = Console()


class AIScientist:
    """
    科研总调度大脑 — 编排五大 Agent 的执行循环

    执行流程：
    1. 初始化研究目标 & 领域配置
    2. 循环执行：
       Researcher → Designer → Manufacturer → Characterizer → Analyst
       ↑                                                        │
       └────────────── AI Scientist 全局决策 ←──────────────────┘
    3. 每轮结束后 AI Scientist 评估：
       - 是否达到目标？
       - 是否有冲突需要仲裁？
       - 是否调整策略/优先级？
       - 是否终止研究？
    """

    ORCHESTRATOR_SYSTEM_PROMPT = """你是 AI Scientist（科研总调度大脑），负责管理一个多Agent材料科学研究系统。

你的职责：
1. 评估当前研究进展，判断是否继续、调整策略或终止
2. 仲裁 Agent 之间的冲突（如 Designer 认为实验不可行但 Researcher 坚持）
3. 全局权衡资源分配（时间、实验次数、成本）
4. 识别研究瓶颈并提出突破方向

输出格式（JSON）：
{
  "decision": "continue|adjust|terminate",
  "next_phase": "hypothesis|experiment_design|execution|characterization|analysis",
  "reasoning": "决策理由",
  "priority_adjustments": ["调整内容"],
  "conflicts_resolved": ["冲突解决方案"],
  "goal_progress": 0.0-1.0
}"""

    def __init__(
        self,
        goal: str,
        domain_config: dict[str, Any],
        max_iterations: int = 10,
        llm_model: str = "claude-sonnet-4-20250514",
        mock: bool = False,
    ):
        # 初始化核心组件
        self.state = ResearchState(
            goal=goal,
            domain=domain_config.get("domain_name", "general"),
            max_iterations=max_iterations,
            context=domain_config,
        )
        self.bus = MessageBus()
        self.llm = LLMClient(model=llm_model, mock=mock)

        # 注册自身到消息总线
        self.bus.subscribe("orchestrator", self._on_message)
        self._inbox: list[Message] = []

        # 初始化五大 Agent
        self.agents: dict[str, BaseAgent] = {
            "researcher": ResearcherAgent(self.state, self.bus, self.llm, domain_config),
            "designer": DesignerAgent(self.state, self.bus, self.llm, domain_config),
            "manufacturer": ManufacturerAgent(self.state, self.bus, self.llm, domain_config),
            "characterizer": CharacterizerAgent(self.state, self.bus, self.llm, domain_config),
            "analyst": AnalystAgent(self.state, self.bus, self.llm, domain_config),
        }

        # Agent 执行顺序
        self.pipeline = ["researcher", "designer", "manufacturer", "characterizer", "analyst"]

    def _on_message(self, msg: Message) -> None:
        self._inbox.append(msg)

    def run(self) -> ResearchState:
        """运行完整的科研闭环"""
        console.print(Panel(
            f"[bold green]AI Scientist 启动[/bold green]\n"
            f"目标: {self.state.goal}\n"
            f"领域: {self.state.domain}\n"
            f"最大迭代: {self.state.max_iterations}",
            title="🔬 Self-Evolving Scientific System",
            border_style="green",
        ))

        while self.state.iteration < self.state.max_iterations:
            self.state.iteration += 1
            console.print(f"\n{'='*60}")
            console.print(f"[bold cyan]>>> 迭代 {self.state.iteration} / {self.state.max_iterations}[/bold cyan]")
            console.print(f"{'='*60}")

            # 执行 Agent 管道
            for agent_name in self.pipeline:
                agent = self.agents[agent_name]
                self.state.current_phase = Phase(self._agent_to_phase(agent_name))

                console.print(f"\n[bold yellow]▶ {agent.name}[/bold yellow] 执行中...")
                try:
                    result = agent.run()
                    self._print_agent_result(agent.name, result)
                except Exception as e:
                    logger.error(f"{agent.name} execution error: {e}")
                    console.print(f"  [red]✗ Error: {e}[/red]")

            # AI Scientist 全局决策
            decision = self._make_decision()
            self._print_decision(decision)

            if decision.get("decision") == "terminate":
                console.print("\n[bold red]🏁 研究终止[/bold red]")
                console.print(f"  理由: {decision.get('reasoning', 'N/A')}")
                break

        # 输出最终报告
        self._print_final_report()
        return self.state

    def _agent_to_phase(self, agent_name: str) -> str:
        mapping = {
            "researcher": "hypothesis",
            "designer": "experiment_design",
            "manufacturer": "execution",
            "characterizer": "characterization",
            "analyst": "analysis",
        }
        return mapping.get(agent_name, "decision")

    def _make_decision(self) -> dict[str, Any]:
        """AI Scientist 全局评估与决策"""
        self.state.current_phase = Phase.DECISION

        # 处理冲突
        conflicts = self.bus.get_conflicts()
        conflict_str = ""
        if conflicts:
            conflict_str = "\n冲突待仲裁:\n" + "\n".join(
                f"  - [{m.sender}] {m.content.get('description', str(m.content))}"
                for m in conflicts
            )

        user_prompt = (
            f"当前研究状态:\n{self.state.to_context_string()}"
            f"{conflict_str}\n\n"
            f"请评估当前进展并做出决策。"
        )

        result = self.llm.call_json(self.ORCHESTRATOR_SYSTEM_PROMPT, user_prompt)
        return result

    def _print_agent_result(self, agent_name: str, result: dict) -> None:
        """简洁输出 Agent 执行结果"""
        import json
        # 只打印关键信息
        summary_keys = {
            "Researcher": "hypotheses",
            "Designer": "experiments",
            "Manufacturer": "execution_results",
            "Characterizer": "characterization",
            "Analyst": "analysis",
        }
        key = summary_keys.get(agent_name, None)
        if key and key in result:
            data = result[key]
            if isinstance(data, list):
                console.print(f"  ✓ 输出 {len(data)} 项结果")
            else:
                console.print(f"  ✓ 分析完成")
        else:
            console.print(f"  ✓ 完成")

    def _print_decision(self, decision: dict) -> None:
        table = Table(title=f"🧠 AI Scientist 决策 (迭代 {self.state.iteration})", show_lines=True)
        table.add_column("项目", style="cyan")
        table.add_column("内容", style="white")
        table.add_row("决策", decision.get("decision", "N/A"))
        table.add_row("下一阶段", decision.get("next_phase", "N/A"))
        table.add_row("理由", decision.get("reasoning", "N/A"))
        progress = decision.get("goal_progress", "N/A")
        if isinstance(progress, (int, float)):
            bar = "█" * int(progress * 20) + "░" * (20 - int(progress * 20))
            table.add_row("进度", f"{bar} {progress:.0%}")
        console.print(table)

    def _print_final_report(self) -> None:
        console.print(Panel(
            f"[bold]研究目标:[/bold] {self.state.goal}\n"
            f"[bold]总迭代:[/bold] {self.state.iteration}\n"
            f"[bold]假设数:[/bold] {len(self.state.hypotheses)}\n"
            f"[bold]实验数:[/bold] {len(self.state.experiments)}\n"
            f"[bold]知识条目:[/bold] {len(self.state.knowledge_base)}\n\n"
            f"[bold]已验证假设:[/bold]\n" +
            "\n".join(
                f"  ✓ [{h.id}] {h.description} (conf={h.confidence:.2f})"
                for h in self.state.hypotheses if h.status == "validated"
            ) or "  (无)",
            title="📊 最终研究报告",
            border_style="blue",
        ))

"""
Researcher Agent — 从知识与数据中抽象机理假设，定义并拓展高潜力材料设计空间
"""
from __future__ import annotations
from typing import Any

from core.base_agent import BaseAgent
from core.state import Hypothesis


class ResearcherAgent(BaseAgent):
    name = "Researcher"
    role_description = """你是一位顶尖的材料科学研究员（Researcher Agent）。

你的核心职责：
1. 从已有知识库、文献数据和实验反馈中提炼关键机理假设
2. 定义并拓展高潜力材料的设计空间（组分、结构、工艺参数）
3. 基于 Analyst 反馈的实验结果，修正或提出新假设
4. 评估假设的科学合理性和实验可行性

输出格式（JSON）：
{
  "hypotheses": [
    {
      "id": "H00x",
      "description": "假设描述",
      "rationale": "科学依据",
      "target_properties": {"property": value},
      "confidence": 0.0-1.0
    }
  ],
  "design_space_expansion": "对设计空间的拓展建议（可选）"
}"""

    def run(self) -> dict[str, Any]:
        # 收集 Analyst 的反馈
        analyst_feedback = [m for m in self.drain_inbox() if m.sender == "analyst"]
        feedback_str = ""
        if analyst_feedback:
            feedback_str = "\n".join(
                f"- {m.content.get('recommendation', m.content)}"
                for m in analyst_feedback
            )

        user_prompt = self._build_prompt(feedback_str)
        result = self.llm.call_json(self.get_system_prompt(), user_prompt)

        # 更新 state
        for h_data in result.get("hypotheses", []):
            hypothesis = Hypothesis(
                id=h_data["id"],
                description=h_data["description"],
                rationale=h_data["rationale"],
                target_properties=h_data.get("target_properties", {}),
                confidence=h_data.get("confidence", 0.5),
            )
            self.state.add_hypothesis(hypothesis)
            self.state.log_message(self.name, "state", f"New hypothesis: {hypothesis.id} - {hypothesis.description}")

        # 通知 Designer
        self.send_message("designer", "update", {
            "new_hypotheses": [h["id"] for h in result.get("hypotheses", [])],
        })

        return result

    def _build_prompt(self, analyst_feedback: str) -> str:
        prompt_parts = [f"研究目标: {self.state.goal}"]

        if self.state.knowledge_base:
            prompt_parts.append("\n已积累的知识:")
            for k in self.state.knowledge_base[-10:]:
                prompt_parts.append(f"  - [{k.category}] {k.insight}")

        if analyst_feedback:
            prompt_parts.append(f"\nAnalyst 反馈:\n{analyst_feedback}")

        existing = self.state.get_active_hypotheses()
        if existing:
            prompt_parts.append("\n当前活跃假设:")
            for h in existing:
                prompt_parts.append(f"  - [{h.id}] {h.description} (conf={h.confidence:.2f})")
            prompt_parts.append("\n请基于以上信息，提出新的或改进的假设。避免重复已有假设。")
        else:
            prompt_parts.append("\n这是第一轮，请基于研究目标和领域知识提出初始假设（2-3个）。")

        return "\n".join(prompt_parts)

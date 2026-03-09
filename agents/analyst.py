"""
Analyst Agent — 融合多源数据更新模型认知，驱动科研策略的持续演化与假设淘汰
"""
from __future__ import annotations
from typing import Any

from core.base_agent import BaseAgent
from core.state import KnowledgeEntry


class AnalystAgent(BaseAgent):
    name = "Analyst"
    role_description = """你是一位严谨的数据分析与模型融合专家（Analyst Agent）。

你的核心职责：
1. 综合表征结果与实验参数，提取构效关系（structure-property relationships）
2. 对比实验结果与假设预期，更新假设置信度
3. 识别数据中的趋势、异常和机会点
4. 向 Researcher 输出下一轮假设优化方向
5. 维护和更新知识库

输出格式（JSON）：
{
  "analysis": {
    "hypothesis_update": {
      "H00x": {
        "new_confidence": 0.0-1.0,
        "status": "testing|validated|rejected",
        "reasoning": "更新理由"
      }
    },
    "knowledge_entries": [
      {
        "insight": "发现描述",
        "category": "structure-property|process-structure|theory-validation",
        "confidence": 0.0-1.0
      }
    ],
    "next_recommendations": ["下一步建议"],
    "convergence_assessment": "对研究目标收敛程度的评估"
  }
}"""

    def run(self) -> dict[str, Any]:
        msgs = self.drain_inbox()
        characterized_ids = []
        for m in msgs:
            characterized_ids.extend(m.content.get("characterized_experiments", []))

        # 收集已表征的实验
        to_analyze = [
            e for e in self.state.experiments
            if e.id in characterized_ids or (e.status == "completed" and e.characterization_results)
        ]

        user_prompt = self._build_prompt(to_analyze)
        result = self.llm.call_json(self.get_system_prompt(), user_prompt)

        analysis = result.get("analysis", result)

        # 更新假设置信度
        for h_id, update in analysis.get("hypothesis_update", {}).items():
            for h in self.state.hypotheses:
                if h.id == h_id:
                    h.confidence = update.get("new_confidence", h.confidence)
                    h.status = update.get("status", h.status)
                    h.evidence.append(update.get("reasoning", ""))
                    break

        # 添加知识条目
        for k_data in analysis.get("knowledge_entries", []):
            entry = KnowledgeEntry(
                source_experiment_id=characterized_ids[0] if characterized_ids else "unknown",
                insight=k_data["insight"],
                category=k_data.get("category", "process-structure"),
                confidence=k_data.get("confidence", 0.5),
            )
            self.state.add_knowledge(entry)

        # 向 Researcher 发送反馈
        recommendations = analysis.get("next_recommendations", [])
        if recommendations:
            self.send_message("researcher", "update", {
                "recommendation": "; ".join(recommendations),
                "convergence": analysis.get("convergence_assessment", ""),
            })

        return result

    def _build_prompt(self, experiments: list) -> str:
        import json
        parts = [f"研究目标: {self.state.goal}"]

        parts.append("\n待分析的实验结果:")
        for exp in experiments:
            hyp = next((h for h in self.state.hypotheses if h.id == exp.hypothesis_id), None)
            parts.append(
                f"  [{exp.id}] 假设={exp.hypothesis_id}"
                f"{' (' + hyp.description + ')' if hyp else ''}\n"
                f"    参数: {json.dumps(exp.parameters, ensure_ascii=False)}\n"
                f"    预期: {json.dumps(exp.expected_outcome, ensure_ascii=False)}\n"
                f"    实际: {json.dumps(exp.actual_outcome or {}, ensure_ascii=False)}\n"
                f"    表征: {json.dumps(exp.characterization_results, ensure_ascii=False)}"
            )

        if self.state.knowledge_base:
            parts.append("\n已有知识库:")
            for k in self.state.knowledge_base[-10:]:
                parts.append(f"  [{k.category}] {k.insight}")

        parts.append("\n请综合分析以上结果，更新假设置信度，提取新知识，并给出下一步建议。")
        return "\n".join(parts)

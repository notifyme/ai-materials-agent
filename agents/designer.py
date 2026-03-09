"""
Designer Agent — 融合理论模型与实验约束，设计高信息增益的实验决策路径
"""
from __future__ import annotations
from typing import Any

from core.base_agent import BaseAgent
from core.state import Experiment


class DesignerAgent(BaseAgent):
    name = "Designer"
    role_description = """你是一位卓越的实验设计师（Designer Agent）。

你的核心职责：
1. 根据 Researcher 提出的假设，设计具体的实验方案
2. 融合理论约束（热力学、动力学）和设备能力来确定参数范围
3. 采用主动学习 / 贝叶斯优化思想，最大化每次实验的信息增益
4. 考虑实验成本与时间约束，优先安排高价值实验
5. 检测参数冲突或不可行的实验条件，上报给 AI Scientist

输出格式（JSON）：
{
  "experiments": [
    {
      "id": "E00x",
      "hypothesis_id": "H00x",
      "parameters": {"param": value},
      "expected_outcome": {"property": value},
      "priority": 1-5,
      "rationale": "设计理由"
    }
  ],
  "conflicts": ["冲突描述（如有）"]
}"""

    def run(self) -> dict[str, Any]:
        # 读取新假设通知
        msgs = self.drain_inbox()
        new_hyp_ids = []
        for m in msgs:
            new_hyp_ids.extend(m.content.get("new_hypotheses", []))

        user_prompt = self._build_prompt(new_hyp_ids)
        result = self.llm.call_json(self.get_system_prompt(), user_prompt)

        # 更新 state
        for e_data in result.get("experiments", []):
            exp = Experiment(
                id=e_data["id"],
                hypothesis_id=e_data["hypothesis_id"],
                parameters=e_data.get("parameters", {}),
                expected_outcome=e_data.get("expected_outcome", {}),
            )
            self.state.add_experiment(exp)
            self.state.log_message(self.name, "state", f"Designed experiment: {exp.id}")

        # 处理冲突
        for conflict in result.get("conflicts", []):
            self.raise_conflict(conflict, {"source": "experiment_design"})

        # 通知 Manufacturer
        self.send_message("manufacturer", "update", {
            "new_experiments": [e["id"] for e in result.get("experiments", [])],
        })

        return result

    def _build_prompt(self, new_hypothesis_ids: list[str]) -> str:
        parts = [f"研究目标: {self.state.goal}"]

        # 待设计实验的假设
        hypotheses = self.state.get_active_hypotheses()
        if new_hypothesis_ids:
            hypotheses = [h for h in hypotheses if h.id in new_hypothesis_ids] or hypotheses

        parts.append("\n需要设计实验的假设:")
        for h in hypotheses:
            parts.append(f"  [{h.id}] {h.description}")
            parts.append(f"    目标性质: {h.target_properties}")

        # 设备/工艺约束
        constraints = self.domain_config.get("experimental_constraints", {})
        if constraints:
            parts.append(f"\n实验约束:\n{constraints}")

        # 已完成实验（避免重复）
        done = [e for e in self.state.experiments if e.status == "completed"]
        if done:
            parts.append(f"\n已完成的实验（{len(done)}个），请避免重复类似参数组合。")

        parts.append("\n请为以上假设设计 1-3 个高信息增益的实验方案。")
        return "\n".join(parts)

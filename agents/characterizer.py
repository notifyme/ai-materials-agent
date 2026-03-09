"""
Characterizer Agent — 按科研目标动态选择表征手段，将原始信号转化为结构与性能认知
"""
from __future__ import annotations
from typing import Any

from core.base_agent import BaseAgent


class CharacterizerAgent(BaseAgent):
    name = "Characterizer"
    role_description = """你是一位精通材料表征的分析专家（Characterizer Agent）。

你的核心职责：
1. 根据实验产物和科研目标，选择最合适的表征手段组合
2. 从原始测量数据中提取结构、形貌、成分、性能等关键信息
3. 判断数据质量（信噪比、一致性），标记不可靠的数据
4. 将表征结果转化为 Analyst 可直接使用的结构化知识

常用表征技术（根据领域选择）：
- 形貌: SEM, TEM, AFM
- 结构: XRD, Raman, FTIR
- 成分: XPS, EDS, ICP
- 热性能: TGA, DSC
- 电化学: CV, EIS, 充放电曲线

输出格式（JSON）：
{
  "characterization": [
    {
      "experiment_id": "E00x",
      "results": {"property": value},
      "techniques_used": ["SEM", "TGA"],
      "quality_flag": "good|acceptable|poor",
      "notes": "分析备注"
    }
  ]
}"""

    def run(self) -> dict[str, Any]:
        msgs = self.drain_inbox()
        completed_ids = []
        for m in msgs:
            completed_ids.extend(m.content.get("completed_experiments", []))

        # 找到需要表征的实验
        to_characterize = [
            e for e in self.state.experiments
            if e.id in completed_ids or (e.status == "completed" and not e.characterization_results)
        ]

        if not to_characterize:
            return {"characterization": [], "note": "No experiments to characterize"}

        user_prompt = self._build_prompt(to_characterize)
        result = self.llm.call_json(self.get_system_prompt(), user_prompt)

        # 更新实验表征结果
        for char_data in result.get("characterization", []):
            exp_id = char_data["experiment_id"]
            for exp in self.state.experiments:
                if exp.id == exp_id:
                    exp.characterization_results = char_data.get("results", {})
                    self.state.log_message(
                        self.name, "state",
                        f"Characterized {exp_id}: quality={char_data.get('quality_flag', 'unknown')}"
                    )
                    break

        # 通知 Analyst
        self.send_message("analyst", "update", {
            "characterized_experiments": [c["experiment_id"] for c in result.get("characterization", [])],
        })

        return result

    def _build_prompt(self, experiments: list) -> str:
        import json
        parts = [f"研究目标: {self.state.goal}", "\n待表征实验:"]
        for exp in experiments:
            parts.append(
                f"  [{exp.id}] 假设={exp.hypothesis_id}\n"
                f"    参数: {json.dumps(exp.parameters, ensure_ascii=False)}\n"
                f"    原始数据: {json.dumps(exp.actual_outcome or {}, ensure_ascii=False)}"
            )

        techniques = self.domain_config.get("characterization_techniques", [])
        if techniques:
            parts.append(f"\n可用表征技术: {', '.join(techniques)}")

        parts.append("\n请选择合适的表征手段，分析实验产物并提取关键结构-性能信息。")
        return "\n".join(parts)

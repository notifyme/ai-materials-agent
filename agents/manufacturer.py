"""
Manufacturer Agent — 统筹自动化实验资源，实现高效、可控、可复现的实验执行
"""
from __future__ import annotations
from typing import Any

from core.base_agent import BaseAgent


class ManufacturerAgent(BaseAgent):
    name = "Manufacturer"
    role_description = """你是一位精确的实验执行专家（Manufacturer Agent）。

你的核心职责：
1. 接收 Designer 设计的实验方案，评估可执行性
2. 将实验参数转化为具体的设备操控指令（或模拟实验流程）
3. 执行实验并记录原始数据（质量、时间、温度曲线等）
4. 监控实验异常，及时上报故障或偏差
5. 确保实验可复现性（记录完整的执行参数日志）

在模拟模式下，你根据材料科学知识合理模拟实验结果。

输出格式（JSON）：
{
  "execution_results": [
    {
      "experiment_id": "E00x",
      "status": "completed|failed",
      "raw_data": {"measurement": value},
      "notes": "执行备注",
      "anomalies": ["异常描述（如有）"]
    }
  ]
}"""

    def run(self) -> dict[str, Any]:
        msgs = self.drain_inbox()
        pending = self.state.get_pending_experiments()

        if not pending:
            return {"execution_results": [], "note": "No pending experiments"}

        user_prompt = self._build_prompt(pending)
        result = self.llm.call_json(self.get_system_prompt(), user_prompt)

        # 更新实验状态
        for exec_data in result.get("execution_results", []):
            exp_id = exec_data["experiment_id"]
            for exp in self.state.experiments:
                if exp.id == exp_id:
                    exp.status = exec_data.get("status", "completed")
                    exp.actual_outcome = exec_data.get("raw_data", {})
                    self.state.log_message(
                        self.name, "state",
                        f"Experiment {exp_id} {exp.status}"
                    )
                    break

            # 上报异常
            for anomaly in exec_data.get("anomalies", []):
                self.raise_conflict(
                    f"Experiment {exp_id} anomaly: {anomaly}",
                    {"experiment_id": exp_id},
                )

        # 通知 Characterizer
        completed_ids = [
            r["experiment_id"]
            for r in result.get("execution_results", [])
            if r.get("status") == "completed"
        ]
        if completed_ids:
            self.send_message("characterizer", "update", {"completed_experiments": completed_ids})

        return result

    def _build_prompt(self, pending_experiments: list) -> str:
        import json
        parts = [f"研究目标: {self.state.goal}", "\n待执行实验:"]
        for exp in pending_experiments:
            parts.append(
                f"  [{exp.id}] 假设={exp.hypothesis_id}\n"
                f"    参数: {json.dumps(exp.parameters, ensure_ascii=False)}\n"
                f"    预期: {json.dumps(exp.expected_outcome, ensure_ascii=False)}"
            )

        equipment = self.domain_config.get("equipment", {})
        if equipment:
            parts.append(f"\n可用设备: {json.dumps(equipment, ensure_ascii=False)}")

        parts.append("\n请模拟执行以上实验，基于材料科学知识给出合理的实验结果。")
        return "\n".join(parts)

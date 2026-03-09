"""
LLM 调用封装 — 统一管理所有 Agent 的模型调用
"""
from __future__ import annotations
import json
import os
import logging
from typing import Any

logger = logging.getLogger(__name__)

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False


class LLMClient:
    """封装 Anthropic API 调用，支持降级到 mock 模式"""

    def __init__(
        self,
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4096,
        mock: bool = False,
    ):
        self.model = model
        self.max_tokens = max_tokens
        self.mock = mock or not HAS_ANTHROPIC or not os.environ.get("ANTHROPIC_API_KEY")

        if not self.mock:
            self.client = anthropic.Anthropic()
        else:
            self.client = None
            logger.warning("LLMClient running in MOCK mode (no API key or anthropic not installed)")

    def call(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        json_output: bool = False,
    ) -> str:
        """调用 LLM 并返回文本响应"""
        if self.mock:
            return self._mock_response(system_prompt, user_prompt)

        if json_output:
            system_prompt += (
                "\n\nIMPORTANT: Respond ONLY with valid JSON. "
                "No markdown fences, no preamble."
            )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text = response.content[0].text
        return text

    def call_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
    ) -> dict[str, Any]:
        """调用 LLM 并解析 JSON 响应"""
        raw = self.call(system_prompt, user_prompt, temperature=temperature, json_output=True)
        # 清理可能的 markdown 包裹
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        return json.loads(cleaned)

    def _mock_response(self, system_prompt: str, user_prompt: str) -> str:
        """Mock 模式：返回占位响应，用于离线测试框架逻辑"""
        # 根据 system prompt 中的 agent 角色返回不同 mock
        role = "unknown"
        for r in ["Researcher", "Designer", "Manufacturer", "Characterizer", "Analyst", "Orchestrator"]:
            if r.lower() in system_prompt.lower():
                role = r
                break

        mock_responses = {
            "Researcher": json.dumps({
                "hypotheses": [{
                    "id": "H001",
                    "description": "Fe/Co双金属催化剂在800°C下可提高CNT产率至85%",
                    "rationale": "双金属协同效应降低碳源分解活化能",
                    "target_properties": {"yield": 0.85, "diameter_nm": "5-10", "purity": 0.95},
                    "confidence": 0.6,
                }]
            }, ensure_ascii=False),
            "Designer": json.dumps({
                "experiments": [{
                    "id": "E001",
                    "hypothesis_id": "H001",
                    "parameters": {
                        "catalyst": "Fe0.5Co0.5/Al2O3",
                        "temperature_C": 800,
                        "carbon_source": "C2H4",
                        "flow_rate_sccm": 200,
                        "growth_time_min": 30,
                    },
                    "expected_outcome": {"yield": 0.85, "diameter_nm": 7.5},
                    "priority": 1,
                    "rationale": "基于文献数据，Fe:Co=1:1配比在此温度区间活性最佳",
                }]
            }, ensure_ascii=False),
            "Manufacturer": json.dumps({
                "execution_results": [{
                    "experiment_id": "E001",
                    "status": "completed",
                    "raw_data": {
                        "mass_product_mg": 42.5,
                        "mass_substrate_mg": 50.0,
                        "growth_duration_actual_min": 30,
                    },
                    "notes": "实验正常完成，未观察到异常",
                }]
            }, ensure_ascii=False),
            "Characterizer": json.dumps({
                "characterization": [{
                    "experiment_id": "E001",
                    "results": {
                        "yield": 0.82,
                        "avg_diameter_nm": 8.2,
                        "purity_tga": 0.91,
                        "ig_id_ratio": 1.8,
                        "morphology": "multi-wall, some bundling",
                    },
                    "techniques_used": ["SEM", "TGA", "Raman"],
                    "quality_flag": "acceptable",
                }]
            }, ensure_ascii=False),
            "Analyst": json.dumps({
                "analysis": {
                    "hypothesis_update": {
                        "H001": {
                            "new_confidence": 0.7,
                            "status": "testing",
                            "reasoning": "产率82%接近预期85%，纯度略低于目标，需要优化温度或气氛",
                        }
                    },
                    "knowledge_entries": [{
                        "insight": "Fe0.5Co0.5催化剂在800°C下CNT产率约82%，管径偏大(8.2nm vs 目标5-10nm)",
                        "category": "process-structure",
                        "confidence": 0.85,
                    }],
                    "next_recommendations": [
                        "降低温度至750°C观察管径变化",
                        "增加H2稀释比例提高纯度",
                    ],
                },
            }, ensure_ascii=False),
            "Orchestrator": json.dumps({
                "decision": "continue",
                "next_phase": "hypothesis",
                "reasoning": "当前结果显示Fe/Co双金属路线可行但需优化，进入下一轮假设细化",
                "priority_adjustments": [],
                "conflicts_resolved": [],
            }, ensure_ascii=False),
        }
        return mock_responses.get(role, '{"status": "ok"}')

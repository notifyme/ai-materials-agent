"""
示例：CNT 催化剂优化 — 运行完整的 AI Scientist 闭环

用法:
    cd ai-materials-agent
    python -m examples.cnt_catalyst_optimization
"""
import sys
import os
import logging

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.orchestrator import AIScientist
from domains.cnt_cvd import CNT_CVD_CONFIG

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")


def main():
    scientist = AIScientist(
        goal=(
            "优化CVD法合成碳纳米管的催化剂配方和工艺参数，"
            "目标：产率>85%，管径5-10nm，纯度>95%（TGA），"
            "IG/ID比>5（Raman）。"
        ),
        domain_config=CNT_CVD_CONFIG,
        max_iterations=3,  # demo 用 3 轮
        mock=True,  # 设为 False 并配置 ANTHROPIC_API_KEY 使用真实模型
    )

    final_state = scientist.run()

    # 输出知识库
    if final_state.knowledge_base:
        print("\n=== 累积知识库 ===")
        for k in final_state.knowledge_base:
            print(f"  [{k.category}] {k.insight} (conf={k.confidence:.2f})")


if __name__ == "__main__":
    main()

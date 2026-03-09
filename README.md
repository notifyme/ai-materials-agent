# AI for Materials — Self-Evolving Scientific System

**Rhinovate™ AI Scientist Multi-Agent Framework**

一个可演化的多Agent材料科学研究系统，以 AI Scientist 为中枢调度大脑，
协调 Researcher、Designer、Manufacturer、Characterizer、Analyst 五大专业Agent，
构建干湿闭环的自动化材料发现流程。

## 架构概览

```
                    ┌─────────────┐
                    │  Researcher  │  假设生成 & 设计空间拓展
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │                         │
     ┌────────┴───────┐       ┌────────┴───────┐
     │    Analyst      │       │    Designer     │
     │ 数据融合/模型更新 │       │ 实验决策路径设计  │
     └────────┬───────┘       └────────┬───────┘
              │                         │
              │    ┌───────────────┐    │
              │    │ AI Scientist  │    │
              │    │  科研总调度大脑  │    │
              │    └───────────────┘    │
              │                         │
     ┌────────┴───────┐       ┌────────┴───────┐
     │ Characterizer   │       │  Manufacturer   │
     │ 表征 & 结构解析  │       │ 自动化实验执行    │
     └────────────────┘       └────────────────┘
```

## 可扩展应用领域

- 新能源材料 (电池正负极、电解质)
- 碳纳米材料 (CNT/CVD)
- 高分子纤维材料
- 半导体材料
- More...

## 快速开始

```bash
pip install -r requirements.txt
# 设置 API Key
export ANTHROPIC_API_KEY=your_key_here

# 运行示例：CNT催化剂优化
python -m examples.cnt_catalyst_optimization

# 运行示例：电池电解质筛选
python -m examples.battery_electrolyte_screening
```

## 项目结构

```
ai-materials-agent/
├── core/                  # 核心框架
│   ├── orchestrator.py    # AI Scientist 总调度
│   ├── base_agent.py      # Agent 基类
│   ├── message_bus.py     # Agent 间通信
│   └── state.py           # 研究状态管理
├── agents/                # 五大专业 Agent
│   ├── researcher.py      # 假设生成
│   ├── designer.py        # 实验设计
│   ├── manufacturer.py    # 实验执行
│   ├── characterizer.py   # 表征分析
│   └── analyst.py         # 数据融合 & 模型更新
├── domains/               # 领域配置（可扩展）
│   ├── base_domain.py
│   ├── cnt_cvd.py         # 碳纳米管/CVD
│   └── battery.py         # 电池材料
├── tools/                 # 外部工具集成
│   ├── llm_client.py      # LLM 调用封装
│   ├── simulation.py      # 模拟计算接口
│   └── lab_interface.py   # 实验设备接口(预留)
├── configs/               # 配置文件
│   └── default.yaml
├── examples/              # 示例脚本
│   ├── cnt_catalyst_optimization.py
│   └── battery_electrolyte_screening.py
└── requirements.txt
```

"""
碳纳米管 (CNT) / CVD 领域配置
"""

CNT_CVD_CONFIG = {
    "domain_name": "碳纳米管CVD合成",

    # 设计空间定义
    "design_space": {
        "catalyst": {
            "metals": ["Fe", "Co", "Ni", "Fe-Co", "Fe-Ni", "Fe-Mo"],
            "supports": ["Al2O3", "MgO", "SiO2", "zeolite"],
            "loading_wt_percent": [1, 3, 5, 10, 15, 20],
        },
        "process": {
            "temperature_C": {"min": 600, "max": 1000, "step": 50},
            "carbon_source": ["CH4", "C2H4", "C2H2", "CO", "ethanol"],
            "carrier_gas": ["Ar", "N2", "H2/Ar"],
            "flow_rate_sccm": {"min": 50, "max": 500},
            "growth_time_min": {"min": 5, "max": 120},
            "pressure": ["atmospheric", "low_pressure"],
        },
    },

    # 目标性质
    "target_properties": {
        "yield_percent": {"target": ">80", "unit": "%"},
        "diameter_nm": {"target": "5-15", "unit": "nm"},
        "length_um": {"target": ">100", "unit": "μm"},
        "purity_tga": {"target": ">95", "unit": "%"},
        "ig_id_ratio": {"target": ">5", "unit": ""},
        "wall_type": {"target": "SWCNT or few-wall", "unit": ""},
    },

    # 实验约束
    "experimental_constraints": {
        "max_temperature_C": 1100,
        "available_carbon_sources": ["CH4", "C2H4", "C2H2"],
        "reactor_type": "horizontal_tube_furnace",
        "batch_capacity": 3,  # 每批最多3个实验
    },

    # 可用表征技术
    "characterization_techniques": [
        "SEM", "TEM", "Raman", "TGA", "BET", "XRD", "XPS",
    ],

    # 设备信息
    "equipment": {
        "cvd_reactor": "horizontal tube furnace (Φ60mm, L=1200mm)",
        "gas_system": "4-channel MFC (Ar, H2, C2H4, CH4)",
        "characterization": "SEM (Zeiss), Raman (532nm), TGA (TA Q500)",
    },
}

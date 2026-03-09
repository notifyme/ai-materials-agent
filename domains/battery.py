"""
电池材料领域配置
"""

BATTERY_CONFIG = {
    "domain_name": "锂电池正极材料",

    "design_space": {
        "composition": {
            "base_system": ["NCM", "NCA", "LFP", "LMFP", "Na-ion"],
            "ni_content": [0.5, 0.6, 0.7, 0.8, 0.83, 0.88, 0.9],
            "dopants": ["Al", "Mg", "Ti", "Zr", "W", "B", "Ta"],
            "coating": ["Al2O3", "Li3PO4", "LiNbO3", "none"],
        },
        "synthesis": {
            "method": ["coprecipitation", "sol-gel", "solid-state", "spray-drying"],
            "calcination_temp_C": {"min": 700, "max": 950, "step": 25},
            "calcination_time_h": [6, 8, 10, 12, 15],
            "atmosphere": ["O2", "air", "N2"],
            "li_ratio": {"min": 1.0, "max": 1.1, "step": 0.02},
        },
    },

    "target_properties": {
        "specific_capacity_mAh_g": {"target": ">200", "unit": "mAh/g"},
        "first_cycle_efficiency": {"target": ">88", "unit": "%"},
        "capacity_retention_100cycles": {"target": ">95", "unit": "%"},
        "rate_capability_5C": {"target": ">70", "unit": "% of 0.1C"},
    },

    "experimental_constraints": {
        "max_calcination_temp_C": 1000,
        "coin_cell_format": "CR2032",
        "electrolyte": "1M LiPF6 in EC:DMC (1:1)",
        "voltage_window_V": [2.8, 4.3],
    },

    "characterization_techniques": [
        "XRD", "SEM", "TEM", "ICP-OES", "BET",
        "galvanostatic_cycling", "CV", "EIS", "dQ/dV",
    ],

    "equipment": {
        "synthesis": "coprecipitation reactor + tube furnace",
        "cell_assembly": "glove box (Ar, H2O<0.1ppm, O2<0.1ppm)",
        "testing": "LAND CT2001A battery tester (8 channels)",
    },
}

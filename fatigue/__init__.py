# ABOUTME: Main package initialization for fatigue analysis library.
# ABOUTME: Exports core classes and functions for S-N curves, rainflow counting, and damage calculation.

"""
Fatigue Analysis Library
========================

A Python library for structural fatigue analysis following industry standards
including API RP 2A, DNV-RP-C203, and BS 7608.

Main components:
- sn_curves: S-N curve implementations for various standards
- rainflow: Rainflow cycle counting algorithm
- damage: Miner's rule damage accumulation
"""

from fatigue.sn_curves import (
    SNCurve,
    API_RP2A_X,
    API_RP2A_X_PRIME,
    DNV_B1,
    DNV_C,
    DNV_D,
    DNV_E,
    DNV_F,
    DNV_F1,
    DNV_F3,
    DNV_W3,
    BS7608_B,
    BS7608_C,
    BS7608_D,
    BS7608_E,
    BS7608_F,
    BS7608_F2,
    BS7608_G,
    BS7608_W,
    get_sn_curve,
)
from fatigue.rainflow import rainflow_count, RainflowCycle, bin_cycles, equivalent_stress_range
from fatigue.damage import (
    calculate_damage,
    calculate_fatigue_life,
    DamageResult,
)

__version__ = "0.1.0"
__all__ = [
    # S-N Curves
    "SNCurve",
    "API_RP2A_X",
    "API_RP2A_X_PRIME",
    "DNV_B1",
    "DNV_C",
    "DNV_D",
    "DNV_E",
    "DNV_F",
    "DNV_F1",
    "DNV_F3",
    "DNV_W3",
    "BS7608_B",
    "BS7608_C",
    "BS7608_D",
    "BS7608_E",
    "BS7608_F",
    "BS7608_F2",
    "BS7608_G",
    "BS7608_W",
    "get_sn_curve",
    # Rainflow
    "rainflow_count",
    "RainflowCycle",
    "bin_cycles",
    "equivalent_stress_range",
    # Damage
    "calculate_damage",
    "calculate_fatigue_life",
    "DamageResult",
]

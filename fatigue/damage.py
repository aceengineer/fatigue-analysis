# ABOUTME: Miner's rule fatigue damage accumulation and life calculation.
# ABOUTME: Integrates S-N curves and rainflow cycles for fatigue assessment.

"""
Fatigue Damage Calculation
==========================

This module implements Miner's rule for linear fatigue damage accumulation,
which is the standard approach for assessing cumulative fatigue damage
under variable amplitude loading.

Miner's Rule:
    D = sum(n_i / N_i)

Where:
    D = Cumulative damage (failure at D >= 1.0)
    n_i = Number of applied cycles at stress range S_i
    N_i = Number of cycles to failure at stress range S_i (from S-N curve)
"""

from dataclasses import dataclass
from typing import List, Optional, Sequence
import math

from fatigue.sn_curves import SNCurve
from fatigue.rainflow import RainflowCycle


@dataclass
class DamageResult:
    """
    Results from fatigue damage calculation.

    Attributes:
        total_damage: Cumulative fatigue damage (Miner's sum)
        fatigue_life: Calculated fatigue life (total cycles / damage)
        design_life_factor: Factor of safety on design life
        cycle_count: Total number of applied cycles
        critical_range: Stress range contributing most damage
        damage_by_range: List of (stress_range, damage_contribution) tuples
    """
    total_damage: float
    fatigue_life: float
    design_life_factor: float
    cycle_count: float
    critical_range: float
    damage_by_range: List[tuple]

    @property
    def is_safe(self) -> bool:
        """Check if design is safe (damage < 1.0)."""
        return self.total_damage < 1.0

    @property
    def damage_ratio(self) -> float:
        """Utilization ratio (damage / 1.0)."""
        return self.total_damage

    def summary(self) -> str:
        """Generate a text summary of results."""
        status = "SAFE" if self.is_safe else "FAILURE"
        lines = [
            f"Fatigue Assessment: {status}",
            f"  Total Damage: {self.total_damage:.4f}",
            f"  Fatigue Life: {self.fatigue_life:.2e} cycles",
            f"  Life Factor: {self.design_life_factor:.2f}",
            f"  Applied Cycles: {self.cycle_count:.1f}",
            f"  Critical Range: {self.critical_range:.1f} MPa",
        ]
        return "\n".join(lines)


def calculate_damage(
    cycles: List[RainflowCycle],
    sn_curve: SNCurve,
    thickness: Optional[float] = None,
    design_factor: float = 1.0,
) -> DamageResult:
    """
    Calculate cumulative fatigue damage using Miner's rule.

    Args:
        cycles: List of RainflowCycle objects from rainflow counting
        sn_curve: S-N curve to use for life calculation
        thickness: Actual thickness in mm (for thickness correction)
        design_factor: Design factor of safety (multiplies damage)

    Returns:
        DamageResult containing damage assessment

    Raises:
        ValueError: If no cycles provided

    Example:
        >>> from fatigue import rainflow_count, get_sn_curve, calculate_damage
        >>> signal = [0, 100, -50, 80, -30, 60, 0]
        >>> cycles = rainflow_count(signal)
        >>> curve = get_sn_curve("DNV-D")
        >>> result = calculate_damage(cycles, curve)
        >>> print(f"Damage: {result.total_damage:.6f}")
    """
    if not cycles:
        raise ValueError("At least one cycle is required")

    total_damage = 0.0
    total_count = 0.0
    damage_contributions = []
    max_damage = 0.0
    critical_range = 0.0

    for cycle in cycles:
        if cycle.stress_range <= 0:
            continue

        # Get cycles to failure from S-N curve
        n_failure = sn_curve.cycles_to_failure(
            cycle.stress_range,
            thickness=thickness,
        )

        # Calculate damage contribution
        damage = cycle.count / n_failure

        total_damage += damage
        total_count += cycle.count
        damage_contributions.append((cycle.stress_range, damage))

        # Track critical (most damaging) stress range
        if damage > max_damage:
            max_damage = damage
            critical_range = cycle.stress_range

    # Apply design factor
    total_damage *= design_factor

    # Calculate equivalent life
    if total_damage > 0:
        fatigue_life = total_count / total_damage
        design_life_factor = 1.0 / total_damage
    else:
        fatigue_life = float('inf')
        design_life_factor = float('inf')

    # Sort damage contributions by stress range
    damage_contributions.sort(key=lambda x: x[0], reverse=True)

    return DamageResult(
        total_damage=total_damage,
        fatigue_life=fatigue_life,
        design_life_factor=design_life_factor,
        cycle_count=total_count,
        critical_range=critical_range,
        damage_by_range=damage_contributions,
    )


def calculate_fatigue_life(
    cycles: List[RainflowCycle],
    sn_curve: SNCurve,
    thickness: Optional[float] = None,
    repetitions: float = 1.0,
) -> float:
    """
    Calculate fatigue life in terms of loading block repetitions.

    This function calculates how many times the given loading spectrum
    can be repeated before fatigue failure.

    Args:
        cycles: List of RainflowCycle objects from one loading block
        sn_curve: S-N curve to use for life calculation
        thickness: Actual thickness in mm (for thickness correction)
        repetitions: Number of times the cycle list represents one block

    Returns:
        Number of block repetitions to failure

    Example:
        >>> # Calculate life for a daily loading spectrum
        >>> signal = load_daily_stress_history()
        >>> cycles = rainflow_count(signal)
        >>> curve = get_sn_curve("DNV-D")
        >>> days_to_failure = calculate_fatigue_life(cycles, curve)
        >>> years = days_to_failure / 365
    """
    result = calculate_damage(cycles, sn_curve, thickness=thickness)

    if result.total_damage <= 0:
        return float('inf')

    # Life = 1 / damage per block
    block_damage = result.total_damage
    life_blocks = 1.0 / block_damage

    return life_blocks / repetitions


def damage_from_spectrum(
    stress_ranges: Sequence[float],
    cycle_counts: Sequence[float],
    sn_curve: SNCurve,
    thickness: Optional[float] = None,
) -> DamageResult:
    """
    Calculate damage from stress range histogram (spectrum).

    This is a convenience function when cycles are already binned
    into stress range vs count format.

    Args:
        stress_ranges: Stress range values (MPa)
        cycle_counts: Number of cycles at each stress range
        sn_curve: S-N curve to use
        thickness: Actual thickness in mm

    Returns:
        DamageResult containing damage assessment

    Example:
        >>> ranges = [50, 100, 150, 200]  # MPa
        >>> counts = [1e6, 1e5, 1e4, 1e3]  # cycles
        >>> result = damage_from_spectrum(ranges, counts, curve)
    """
    if len(stress_ranges) != len(cycle_counts):
        raise ValueError("stress_ranges and cycle_counts must have same length")

    cycles = [
        RainflowCycle(
            stress_range=s,
            mean_stress=0.0,  # Assume zero mean
            count=n,
            min_stress=-s/2,
            max_stress=s/2,
        )
        for s, n in zip(stress_ranges, cycle_counts)
        if s > 0 and n > 0
    ]

    return calculate_damage(cycles, sn_curve, thickness=thickness)


def mean_stress_correction(
    stress_range: float,
    mean_stress: float,
    yield_strength: float,
    method: str = "goodman",
) -> float:
    """
    Apply mean stress correction to stress range.

    Several correction methods are available:
    - Goodman: Conservative for most applications
    - Gerber: Less conservative, often matches test data better
    - Soderberg: Most conservative, uses yield strength

    Args:
        stress_range: Nominal stress range (MPa)
        mean_stress: Mean stress of cycle (MPa)
        yield_strength: Material yield strength (MPa)
        method: Correction method ("goodman", "gerber", or "soderberg")

    Returns:
        Equivalent stress range at zero mean stress

    Raises:
        ValueError: If unknown method specified
    """
    amplitude = stress_range / 2.0

    # Assume tensile strength is ~1.5x yield for structural steel
    tensile_strength = yield_strength * 1.5

    method = method.lower()

    if method == "goodman":
        # S_eq = S / (1 - sigma_m / sigma_u)
        if mean_stress >= tensile_strength:
            return float('inf')
        correction = 1.0 - mean_stress / tensile_strength
        eq_amplitude = amplitude / correction

    elif method == "gerber":
        # S_eq = S / (1 - (sigma_m / sigma_u)^2)
        ratio = mean_stress / tensile_strength
        if abs(ratio) >= 1.0:
            return float('inf')
        correction = 1.0 - ratio ** 2
        eq_amplitude = amplitude / correction

    elif method == "soderberg":
        # S_eq = S / (1 - sigma_m / sigma_y)
        if mean_stress >= yield_strength:
            return float('inf')
        correction = 1.0 - mean_stress / yield_strength
        eq_amplitude = amplitude / correction

    else:
        raise ValueError(
            f"Unknown mean stress correction method: '{method}'. "
            "Use 'goodman', 'gerber', or 'soderberg'."
        )

    return eq_amplitude * 2.0  # Return as range

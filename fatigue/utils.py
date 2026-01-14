# ABOUTME: Utility functions for fatigue analysis workflows.
# ABOUTME: Includes stress concentration factors, loading generation, and result formatting.

"""
Fatigue Analysis Utilities
==========================

Helper functions for common fatigue analysis tasks including:
- Stress concentration factor (SCF) calculations
- Standard loading spectrum generation
- Unit conversions
- Result formatting and export
"""

from typing import List, Tuple, Optional, Sequence
import math
import random


def stress_concentration_factor(
    geometry: str,
    **params,
) -> float:
    """
    Calculate stress concentration factor for common geometries.

    Args:
        geometry: Geometry type (see supported types below)
        **params: Geometry-specific parameters

    Returns:
        Stress concentration factor (Kt)

    Supported geometries:
        - "hole_plate": Circular hole in infinite plate
            - d: hole diameter
            - w: plate width
        - "fillet_shaft": Shoulder fillet in shaft
            - d: smaller diameter
            - D: larger diameter
            - r: fillet radius
        - "notch_plate": U-notch in plate
            - r: notch radius
            - d: notch depth
            - w: plate width

    Example:
        >>> kt = stress_concentration_factor(
        ...     "hole_plate", d=10, w=100
        ... )
    """
    geometry = geometry.lower()

    if geometry == "hole_plate":
        # Peterson's formula for finite width plate
        d = params.get("d", 0)
        w = params.get("w", 0)

        if w <= d:
            raise ValueError("Plate width must be greater than hole diameter")

        ratio = d / w
        # Kt = 3 for infinite plate, increases with d/w ratio
        kt = 3.0 * (1.0 - ratio) ** (-0.5) * (1.0 - 0.5 * ratio + 0.5 * ratio**2)
        return min(kt, 10.0)  # Cap at reasonable value

    elif geometry == "fillet_shaft":
        d = params.get("d", 0)
        D = params.get("D", 0)
        r = params.get("r", 0)

        if D <= d:
            raise ValueError("Larger diameter D must exceed smaller diameter d")
        if r <= 0:
            raise ValueError("Fillet radius must be positive")

        # Simplified Peterson's formula
        ratio_D_d = D / d
        ratio_r_d = r / d

        c1 = 0.926 + 1.157 * math.sqrt(ratio_D_d - 1)
        c2 = -0.377 - 1.274 * (ratio_D_d - 1)

        kt = c1 + c2 * ratio_r_d**(-0.5)
        return max(1.0, min(kt, 5.0))

    elif geometry == "notch_plate":
        r = params.get("r", 0)
        d = params.get("d", 0)
        w = params.get("w", 0)

        if r <= 0:
            raise ValueError("Notch radius must be positive")

        # Simplified Neuber's formula for U-notch
        kt = 1.0 + 2.0 * math.sqrt(d / r)
        return min(kt, 10.0)

    else:
        raise ValueError(
            f"Unknown geometry type: '{geometry}'. "
            "Supported: 'hole_plate', 'fillet_shaft', 'notch_plate'"
        )


def generate_loading_spectrum(
    spectrum_type: str,
    n_cycles: int = 1000,
    max_stress: float = 100.0,
    min_stress: float = -100.0,
    seed: Optional[int] = None,
) -> List[float]:
    """
    Generate synthetic loading spectrum for testing and examples.

    Args:
        spectrum_type: Type of loading pattern
        n_cycles: Approximate number of cycles
        max_stress: Maximum stress value (MPa)
        min_stress: Minimum stress value (MPa)
        seed: Random seed for reproducibility

    Returns:
        List of stress values representing time history

    Spectrum types:
        - "constant": Constant amplitude, regular cycling
        - "random": Random amplitude Gaussian distribution
        - "block": Block loading with different amplitude levels
        - "narrowband": Narrowband random (ocean wave-like)
        - "wideband": Wideband random (turbulence-like)

    Example:
        >>> signal = generate_loading_spectrum("narrowband", n_cycles=1000)
    """
    if seed is not None:
        random.seed(seed)

    spectrum_type = spectrum_type.lower()
    mean = (max_stress + min_stress) / 2
    amplitude = (max_stress - min_stress) / 2

    if spectrum_type == "constant":
        # Simple sinusoidal constant amplitude
        signal = []
        for i in range(n_cycles * 2):
            t = i * math.pi
            value = mean + amplitude * math.sin(t)
            signal.append(value)
        return signal

    elif spectrum_type == "random":
        # Random Gaussian with clipping
        signal = [mean]  # Start at mean
        for _ in range(n_cycles * 2):
            delta = random.gauss(0, amplitude * 0.5)
            new_val = signal[-1] + delta
            new_val = max(min_stress, min(max_stress, new_val))
            signal.append(new_val)
        return signal

    elif spectrum_type == "block":
        # Block loading: 3 stress levels
        levels = [0.3, 0.6, 1.0]  # Amplitude factors
        cycles_per_block = n_cycles // (len(levels) * 2)

        signal = []
        for level in levels:
            block_amp = amplitude * level
            for i in range(cycles_per_block * 2):
                t = i * math.pi
                value = mean + block_amp * math.sin(t)
                signal.append(value)
        return signal

    elif spectrum_type == "narrowband":
        # Narrowband: Rayleigh-distributed peaks (ocean waves)
        signal = [mean]
        phase = 0
        for _ in range(n_cycles * 4):  # More points for smooth narrowband
            # Slowly varying amplitude (envelope)
            envelope = abs(random.gauss(0.7, 0.2)) * amplitude
            envelope = min(envelope, amplitude)

            phase += 0.5 + random.uniform(-0.1, 0.1)
            value = mean + envelope * math.sin(phase)
            value = max(min_stress, min(max_stress, value))
            signal.append(value)
        return signal

    elif spectrum_type == "wideband":
        # Wideband: More irregular, multiple frequency content
        signal = [mean]
        phases = [0, 0, 0]  # Multiple frequency components
        frequencies = [1.0, 2.3, 0.4]
        amplitudes_factor = [0.5, 0.3, 0.2]

        for i in range(n_cycles * 2):
            value = mean
            for j in range(3):
                phases[j] += frequencies[j] * (0.5 + random.uniform(-0.1, 0.1))
                component_amp = amplitude * amplitudes_factor[j]
                component_amp *= abs(random.gauss(1.0, 0.2))
                value += component_amp * math.sin(phases[j])

            value = max(min_stress, min(max_stress, value))
            signal.append(value)
        return signal

    else:
        raise ValueError(
            f"Unknown spectrum type: '{spectrum_type}'. "
            "Supported: 'constant', 'random', 'block', 'narrowband', 'wideband'"
        )


def mpa_to_ksi(stress_mpa: float) -> float:
    """Convert stress from MPa to ksi."""
    return stress_mpa * 0.145038


def ksi_to_mpa(stress_ksi: float) -> float:
    """Convert stress from ksi to MPa."""
    return stress_ksi / 0.145038


def psi_to_mpa(stress_psi: float) -> float:
    """Convert stress from psi to MPa."""
    return stress_psi / 145.038


def mpa_to_psi(stress_mpa: float) -> float:
    """Convert stress from MPa to psi."""
    return stress_mpa * 145.038


def mm_to_inch(length_mm: float) -> float:
    """Convert length from mm to inches."""
    return length_mm / 25.4


def inch_to_mm(length_inch: float) -> float:
    """Convert length from inches to mm."""
    return length_inch * 25.4


def format_cycles(cycles: float) -> str:
    """
    Format cycle count for display.

    Args:
        cycles: Number of cycles

    Returns:
        Formatted string (e.g., "1.23e6" or "1,234")

    Example:
        >>> format_cycles(1234567)
        '1.23e6'
        >>> format_cycles(1234)
        '1,234'
    """
    if cycles >= 1e6:
        return f"{cycles:.2e}"
    elif cycles >= 1000:
        return f"{cycles:,.0f}"
    else:
        return f"{cycles:.1f}"


def safety_factor_from_damage(damage: float) -> float:
    """
    Calculate safety factor from Miner's damage sum.

    Args:
        damage: Cumulative damage (D)

    Returns:
        Safety factor (1/D)
    """
    if damage <= 0:
        return float('inf')
    return 1.0 / damage


def required_scf_for_life(
    current_damage: float,
    target_life_factor: float,
    sn_slope: float = 3.0,
) -> float:
    """
    Calculate required SCF reduction to achieve target life.

    This estimates how much the stress concentration factor
    would need to be reduced to achieve a target fatigue life.

    Args:
        current_damage: Current damage per unit time
        target_life_factor: Desired life improvement factor
        sn_slope: S-N curve slope (typically 3)

    Returns:
        Required SCF reduction factor
    """
    # For S-N curve: N ~ S^(-m)
    # Damage ~ S^m
    # To reduce damage by factor f, reduce stress by f^(1/m)

    damage_reduction_needed = target_life_factor
    scf_reduction = damage_reduction_needed ** (1.0 / sn_slope)

    return scf_reduction

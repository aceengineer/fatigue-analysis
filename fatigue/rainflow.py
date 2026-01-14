# ABOUTME: Rainflow cycle counting algorithm for fatigue analysis.
# ABOUTME: Implements the ASTM E1049-85 four-point rainflow counting method.

"""
Rainflow Cycle Counting
=======================

This module implements the rainflow cycle counting algorithm for extracting
fatigue cycles from variable amplitude loading histories.

The algorithm follows ASTM E1049-85 "Standard Practices for Cycle Counting
in Fatigue Analysis" using the four-point method.

Rainflow counting identifies closed hysteresis loops in the stress-strain
response, which correspond to fatigue damage-causing cycles.
"""

from dataclasses import dataclass
from typing import List, Tuple, Sequence
import math


@dataclass
class RainflowCycle:
    """
    Represents a single fatigue cycle extracted by rainflow counting.

    Attributes:
        stress_range: Peak-to-valley stress range (MPa)
        mean_stress: Mean stress of the cycle (MPa)
        count: Cycle count (0.5 for half-cycles, 1.0 for full cycles)
        min_stress: Minimum stress in cycle (MPa)
        max_stress: Maximum stress in cycle (MPa)
    """
    stress_range: float
    mean_stress: float
    count: float
    min_stress: float
    max_stress: float

    @property
    def amplitude(self) -> float:
        """Stress amplitude (half of stress range)."""
        return self.stress_range / 2.0

    @property
    def r_ratio(self) -> float:
        """Stress ratio R = min/max. Returns 0 if max_stress is zero."""
        if self.max_stress == 0:
            return 0.0
        return self.min_stress / self.max_stress


def _find_peaks_and_valleys(signal: Sequence[float]) -> List[float]:
    """
    Extract peaks and valleys from a signal, removing intermediate points.

    Args:
        signal: Time series of stress values

    Returns:
        List containing only local maxima and minima
    """
    if len(signal) < 2:
        return list(signal)

    # Start with first point
    peaks_valleys = [signal[0]]

    # Find direction changes
    for i in range(1, len(signal) - 1):
        prev_val = signal[i - 1]
        curr_val = signal[i]
        next_val = signal[i + 1]

        # Check if current point is a peak or valley
        is_peak = curr_val > prev_val and curr_val > next_val
        is_valley = curr_val < prev_val and curr_val < next_val

        # Also include points where signal changes direction
        direction_before = curr_val - prev_val
        direction_after = next_val - curr_val
        direction_change = (direction_before > 0) != (direction_after > 0)

        if is_peak or is_valley or direction_change:
            # Avoid duplicates
            if peaks_valleys[-1] != curr_val:
                peaks_valleys.append(curr_val)

    # Add last point if different from current last
    if peaks_valleys[-1] != signal[-1]:
        peaks_valleys.append(signal[-1])

    return peaks_valleys


def rainflow_count(
    signal: Sequence[float],
    extract_residual: bool = True,
) -> List[RainflowCycle]:
    """
    Perform rainflow cycle counting on a stress-time history.

    Implements the four-point rainflow counting algorithm per ASTM E1049-85.
    This method identifies closed hysteresis loops that correspond to
    fatigue-damaging cycles.

    Args:
        signal: Sequence of stress values (time history)
        extract_residual: If True, process residual sequence as half-cycles

    Returns:
        List of RainflowCycle objects representing extracted cycles

    Raises:
        ValueError: If signal has fewer than 2 points

    Example:
        >>> signal = [0, 100, -50, 80, -30, 60, 0]
        >>> cycles = rainflow_count(signal)
        >>> for cycle in cycles:
        ...     print(f"Range: {cycle.stress_range:.1f}, Count: {cycle.count}")
    """
    if len(signal) < 2:
        raise ValueError("Signal must have at least 2 points")

    # Extract peaks and valleys
    extrema = _find_peaks_and_valleys(signal)

    if len(extrema) < 2:
        return []

    cycles: List[RainflowCycle] = []
    stack: List[float] = []

    for point in extrema:
        stack.append(point)

        while len(stack) >= 4:
            # Get the last four points
            s0, s1, s2, s3 = stack[-4], stack[-3], stack[-2], stack[-1]

            # Calculate ranges
            r1 = abs(s1 - s0)  # First range
            r2 = abs(s2 - s1)  # Second range (potential cycle)
            r3 = abs(s3 - s2)  # Third range

            # Four-point rule: if middle range is smallest, extract cycle
            if r2 <= r1 and r2 <= r3:
                # Extract a full cycle from s1 to s2
                min_stress = min(s1, s2)
                max_stress = max(s1, s2)
                stress_range = max_stress - min_stress
                mean_stress = (max_stress + min_stress) / 2.0

                cycles.append(RainflowCycle(
                    stress_range=stress_range,
                    mean_stress=mean_stress,
                    count=1.0,
                    min_stress=min_stress,
                    max_stress=max_stress,
                ))

                # Remove the two middle points
                stack.pop(-2)  # Remove s2
                stack.pop(-2)  # Remove s1 (now at -2)
            else:
                break

    # Process residual sequence
    if extract_residual and len(stack) >= 2:
        # Remaining points form half-cycles
        for i in range(len(stack) - 1):
            s_from = stack[i]
            s_to = stack[i + 1]

            min_stress = min(s_from, s_to)
            max_stress = max(s_from, s_to)
            stress_range = max_stress - min_stress
            mean_stress = (max_stress + min_stress) / 2.0

            if stress_range > 0:  # Skip zero-range cycles
                cycles.append(RainflowCycle(
                    stress_range=stress_range,
                    mean_stress=mean_stress,
                    count=0.5,  # Half-cycle
                    min_stress=min_stress,
                    max_stress=max_stress,
                ))

    return cycles


def bin_cycles(
    cycles: List[RainflowCycle],
    bin_width: float = 10.0,
    min_range: float = 0.0,
    max_range: float = None,
) -> List[Tuple[float, float]]:
    """
    Bin cycles by stress range for histogram representation.

    Args:
        cycles: List of RainflowCycle objects
        bin_width: Width of each stress range bin (MPa)
        min_range: Minimum stress range to include
        max_range: Maximum stress range (auto-calculated if None)

    Returns:
        List of (bin_center, cycle_count) tuples

    Example:
        >>> cycles = rainflow_count(signal)
        >>> histogram = bin_cycles(cycles, bin_width=20.0)
    """
    if not cycles:
        return []

    ranges = [c.stress_range for c in cycles]
    counts = [c.count for c in cycles]

    if max_range is None:
        max_range = max(ranges) + bin_width

    # Create bins
    n_bins = int(math.ceil((max_range - min_range) / bin_width))
    bin_counts = [0.0] * n_bins

    for stress_range, count in zip(ranges, counts):
        if stress_range < min_range:
            continue
        bin_idx = int((stress_range - min_range) / bin_width)
        bin_idx = min(bin_idx, n_bins - 1)  # Clamp to last bin
        bin_counts[bin_idx] += count

    # Return (center, count) pairs for non-empty bins
    result = []
    for i, count in enumerate(bin_counts):
        if count > 0:
            center = min_range + (i + 0.5) * bin_width
            result.append((center, count))

    return result


def equivalent_stress_range(
    cycles: List[RainflowCycle],
    m: float = 3.0,
) -> float:
    """
    Calculate equivalent constant-amplitude stress range.

    Uses the damage equivalence approach to find a single stress range
    that produces the same fatigue damage as the variable amplitude spectrum.

    Args:
        cycles: List of RainflowCycle objects
        m: S-N curve slope (typically 3.0 for steel)

    Returns:
        Equivalent stress range (MPa)

    Raises:
        ValueError: If no cycles provided

    Example:
        >>> cycles = rainflow_count(signal)
        >>> s_eq = equivalent_stress_range(cycles, m=3.0)
    """
    if not cycles:
        raise ValueError("At least one cycle is required")

    total_count = sum(c.count for c in cycles)

    if total_count == 0:
        return 0.0

    # S_eq = (sum(n_i * S_i^m) / N_total)^(1/m)
    weighted_sum = sum(c.count * (c.stress_range ** m) for c in cycles)
    s_eq = (weighted_sum / total_count) ** (1.0 / m)

    return s_eq

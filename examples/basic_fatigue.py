#!/usr/bin/env python3
# ABOUTME: Example script demonstrating fatigue analysis workflow.
# ABOUTME: Shows S-N curves, rainflow counting, and damage calculation.

"""
Basic Fatigue Analysis Example
==============================

This script demonstrates a complete fatigue analysis workflow:
1. Generate or load a stress-time history
2. Perform rainflow cycle counting
3. Calculate fatigue damage using S-N curves
4. Assess fatigue life and safety factors

Run with: python examples/basic_fatigue.py
"""

from fatigue import (
    rainflow_count,
    get_sn_curve,
    calculate_damage,
    calculate_fatigue_life,
    equivalent_stress_range,
    bin_cycles,
)
from fatigue.utils import generate_loading_spectrum, format_cycles


def main():
    """Run basic fatigue analysis example."""
    print("=" * 60)
    print("Fatigue Analysis Example")
    print("=" * 60)

    # -------------------------------------------------------------------------
    # Step 1: Generate a loading spectrum
    # -------------------------------------------------------------------------
    print("\n1. Generating loading spectrum...")

    # Generate a narrowband (ocean wave-like) loading
    signal = generate_loading_spectrum(
        spectrum_type="narrowband",
        n_cycles=500,
        max_stress=150.0,  # MPa
        min_stress=-50.0,  # MPa
        seed=42,  # For reproducibility
    )

    print(f"   Generated {len(signal)} data points")
    print(f"   Stress range: {min(signal):.1f} to {max(signal):.1f} MPa")

    # -------------------------------------------------------------------------
    # Step 2: Rainflow cycle counting
    # -------------------------------------------------------------------------
    print("\n2. Performing rainflow cycle counting...")

    cycles = rainflow_count(signal)

    total_cycles = sum(c.count for c in cycles)
    full_cycles = sum(c.count for c in cycles if c.count == 1.0)
    half_cycles = sum(c.count for c in cycles if c.count == 0.5)

    print(f"   Extracted {len(cycles)} cycle events")
    print(f"   Full cycles: {full_cycles:.0f}")
    print(f"   Half cycles: {half_cycles:.0f}")
    print(f"   Total equivalent cycles: {total_cycles:.1f}")

    # Show cycle histogram
    print("\n   Cycle histogram:")
    histogram = bin_cycles(cycles, bin_width=20.0)
    for center, count in histogram[:5]:  # Show top 5 bins
        print(f"     {center:6.1f} MPa: {count:6.1f} cycles")
    if len(histogram) > 5:
        print(f"     ... and {len(histogram) - 5} more bins")

    # Calculate equivalent stress range
    s_eq = equivalent_stress_range(cycles, m=3.0)
    print(f"\n   Equivalent stress range: {s_eq:.1f} MPa")

    # -------------------------------------------------------------------------
    # Step 3: S-N Curve comparison
    # -------------------------------------------------------------------------
    print("\n3. Comparing S-N curves...")

    curves_to_compare = ["DNV-D", "DNV-E", "DNV-F", "BS7608-D"]
    test_stress = 100.0  # MPa

    print(f"\n   Cycles to failure at S = {test_stress:.0f} MPa:")
    for curve_name in curves_to_compare:
        curve = get_sn_curve(curve_name)
        n_fail = curve.cycles_to_failure(test_stress)
        print(f"     {curve_name:12s}: {format_cycles(n_fail)}")

    # -------------------------------------------------------------------------
    # Step 4: Damage calculation
    # -------------------------------------------------------------------------
    print("\n4. Calculating fatigue damage...")

    # Use DNV-D curve (common for tubular joints)
    curve = get_sn_curve("DNV-D")

    # Without thickness correction
    result = calculate_damage(cycles, curve)

    print(f"\n   Using S-N curve: {curve.name} ({curve.standard})")
    print(f"   Total damage (D): {result.total_damage:.6f}")
    print(f"   Fatigue life: {format_cycles(result.fatigue_life)} cycles")
    print(f"   Design life factor: {result.design_life_factor:.1f}")
    print(f"   Critical stress range: {result.critical_range:.1f} MPa")
    print(f"   Status: {'SAFE' if result.is_safe else 'FAILURE'}")

    # With thickness correction (e.g., 32mm thick plate)
    print("\n   With thickness correction (32mm):")
    result_thick = calculate_damage(cycles, curve, thickness=32.0)
    print(f"   Total damage (D): {result_thick.total_damage:.6f}")
    print(f"   Fatigue life: {format_cycles(result_thick.fatigue_life)} cycles")

    # -------------------------------------------------------------------------
    # Step 5: Life estimation for service
    # -------------------------------------------------------------------------
    print("\n5. Service life estimation...")

    # Assume this spectrum represents 1 day of operation
    days_to_failure = calculate_fatigue_life(cycles, curve)
    years_to_failure = days_to_failure / 365.25

    print(f"   If spectrum represents 1 day of operation:")
    print(f"   Days to failure: {days_to_failure:.0f}")
    print(f"   Years to failure: {years_to_failure:.1f}")

    # Calculate design life with safety factor
    design_life_years = 25.0
    design_damage_allowable = 1.0  # Per DNV

    actual_damage_per_year = result.total_damage * 365.25
    design_life_damage = actual_damage_per_year * design_life_years

    print(f"\n   For {design_life_years:.0f}-year design life:")
    print(f"   Accumulated damage: {design_life_damage:.4f}")
    print(f"   Utilization: {design_life_damage / design_damage_allowable * 100:.1f}%")

    # -------------------------------------------------------------------------
    # Step 6: Sensitivity study
    # -------------------------------------------------------------------------
    print("\n6. Sensitivity to S-N curve selection...")

    for curve_name in ["DNV-D", "DNV-E", "DNV-F", "DNV-W3"]:
        curve = get_sn_curve(curve_name)
        result = calculate_damage(cycles, curve)
        life_years = (1.0 / result.total_damage) / 365.25
        print(f"   {curve_name:8s}: D = {result.total_damage:.6f}, Life = {life_years:.1f} years")

    print("\n" + "=" * 60)
    print("Analysis complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()

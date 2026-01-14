# ABOUTME: Unit tests for fatigue damage calculation.
# ABOUTME: Validates Miner's rule implementation and life estimation.

"""
Tests for Damage Calculation Module
===================================

Tests verify:
1. Miner's rule damage accumulation
2. Fatigue life calculations
3. Mean stress corrections
4. Edge cases and error handling
"""

import pytest
import math
from fatigue.damage import (
    calculate_damage,
    calculate_fatigue_life,
    damage_from_spectrum,
    mean_stress_correction,
    DamageResult,
)
from fatigue.rainflow import RainflowCycle
from fatigue.sn_curves import get_sn_curve, SNCurve


class TestMinersDamage:
    """Tests for Miner's rule damage calculation."""

    def test_single_cycle_damage(self):
        """Test damage from a single cycle."""
        curve = get_sn_curve("DNV-D")

        # One cycle at 100 MPa
        cycles = [RainflowCycle(100, 0, 1.0, -50, 50)]

        result = calculate_damage(cycles, curve)

        # Damage should be 1/N where N is cycles to failure
        n_fail = curve.cycles_to_failure(100.0)
        expected_damage = 1.0 / n_fail

        assert abs(result.total_damage - expected_damage) < 1e-10

    def test_multiple_cycles_accumulation(self):
        """Test damage accumulation from multiple cycles."""
        curve = get_sn_curve("DNV-D")

        cycles = [
            RainflowCycle(100, 0, 10.0, -50, 50),   # 10 cycles at 100 MPa
            RainflowCycle(50, 0, 100.0, -25, 25),   # 100 cycles at 50 MPa
        ]

        result = calculate_damage(cycles, curve)

        # Calculate expected damage manually
        n1 = curve.cycles_to_failure(100.0)
        n2 = curve.cycles_to_failure(50.0)
        expected = 10.0/n1 + 100.0/n2

        assert abs(result.total_damage - expected) < 1e-10

    def test_design_factor(self):
        """Test application of design factor."""
        curve = get_sn_curve("DNV-D")
        cycles = [RainflowCycle(100, 0, 10.0, -50, 50)]

        result_no_factor = calculate_damage(cycles, curve, design_factor=1.0)
        result_with_factor = calculate_damage(cycles, curve, design_factor=2.0)

        assert abs(result_with_factor.total_damage - 2 * result_no_factor.total_damage) < 1e-10

    def test_thickness_correction(self):
        """Test that thickness correction affects damage."""
        curve = get_sn_curve("DNV-D")  # Has thickness exponent
        cycles = [RainflowCycle(100, 0, 10.0, -50, 50)]

        result_thin = calculate_damage(cycles, curve, thickness=25.0)
        result_thick = calculate_damage(cycles, curve, thickness=50.0)

        # Thicker material should have higher damage
        assert result_thick.total_damage > result_thin.total_damage

    def test_critical_range_identification(self):
        """Test identification of most damaging stress range."""
        curve = get_sn_curve("DNV-D")

        # 200 MPa cycle does more damage per cycle than 50 MPa cycles
        # At 200 MPa: N ~ 10^4, so damage per cycle ~ 10^-4
        # At 50 MPa: N ~ 10^7, so damage per cycle ~ 10^-7
        # 100 cycles at 200 MPa gives ~0.01 damage total
        # 10 cycles at 50 MPa gives ~0.00001 damage total
        cycles = [
            RainflowCycle(50, 0, 10.0, -25, 25),    # Few small cycles (low total damage)
            RainflowCycle(200, 0, 100.0, -100, 100),  # More large cycles (high total damage)
        ]

        result = calculate_damage(cycles, curve)

        # Large cycle should be critical (highest damage contribution)
        assert result.critical_range == 200.0

    def test_empty_cycles_error(self):
        """Test error with no cycles."""
        curve = get_sn_curve("DNV-D")
        with pytest.raises(ValueError, match="At least one"):
            calculate_damage([], curve)


class TestDamageResult:
    """Tests for DamageResult dataclass."""

    def test_is_safe_property(self):
        """Test is_safe property."""
        result_safe = DamageResult(
            total_damage=0.5,
            fatigue_life=1000,
            design_life_factor=2.0,
            cycle_count=500,
            critical_range=100,
            damage_by_range=[],
        )
        assert result_safe.is_safe is True

        result_failed = DamageResult(
            total_damage=1.5,
            fatigue_life=666,
            design_life_factor=0.67,
            cycle_count=1000,
            critical_range=100,
            damage_by_range=[],
        )
        assert result_failed.is_safe is False

    def test_summary_output(self):
        """Test summary string generation."""
        result = DamageResult(
            total_damage=0.5,
            fatigue_life=1e6,
            design_life_factor=2.0,
            cycle_count=500000,
            critical_range=100,
            damage_by_range=[],
        )

        summary = result.summary()
        assert "SAFE" in summary
        assert "0.5" in summary or "0.50" in summary


class TestFatigueLife:
    """Tests for fatigue life calculation."""

    def test_life_calculation(self):
        """Test life calculation from cycle spectrum."""
        curve = get_sn_curve("DNV-D")

        # Create a simple spectrum
        cycles = [RainflowCycle(100, 0, 100.0, -50, 50)]

        life = calculate_fatigue_life(cycles, curve)

        # Life should be N_fail / n_applied
        n_fail = curve.cycles_to_failure(100.0)
        expected_life = n_fail / 100.0

        assert abs(life - expected_life) / expected_life < 0.01

    def test_repetitions_factor(self):
        """Test repetitions factor in life calculation."""
        curve = get_sn_curve("DNV-D")
        cycles = [RainflowCycle(100, 0, 10.0, -50, 50)]

        life_1x = calculate_fatigue_life(cycles, curve, repetitions=1.0)
        life_2x = calculate_fatigue_life(cycles, curve, repetitions=2.0)

        # Double repetitions should halve life
        assert abs(life_2x - life_1x / 2.0) < 1.0


class TestDamageFromSpectrum:
    """Tests for spectrum-based damage calculation."""

    def test_spectrum_damage(self):
        """Test damage calculation from stress histogram."""
        curve = get_sn_curve("DNV-D")

        ranges = [50, 100, 150]
        counts = [1000, 100, 10]

        result = damage_from_spectrum(ranges, counts, curve)

        assert result.total_damage > 0
        assert result.cycle_count == 1110

    def test_mismatched_arrays_error(self):
        """Test error with mismatched array lengths."""
        curve = get_sn_curve("DNV-D")

        with pytest.raises(ValueError, match="same length"):
            damage_from_spectrum([50, 100], [1000], curve)


class TestMeanStressCorrection:
    """Tests for mean stress correction methods."""

    def test_goodman_correction(self):
        """Test Goodman mean stress correction."""
        s_range = 100.0
        s_mean = 100.0
        s_yield = 350.0

        s_eq = mean_stress_correction(s_range, s_mean, s_yield, method="goodman")

        # With tensile mean, equivalent range should increase
        assert s_eq > s_range

    def test_zero_mean_no_correction(self):
        """Test that zero mean stress gives no correction."""
        s_range = 100.0
        s_yield = 350.0

        s_eq = mean_stress_correction(s_range, 0.0, s_yield, method="goodman")

        # Should be equal to input (no correction)
        assert abs(s_eq - s_range) < 0.1

    def test_gerber_less_conservative(self):
        """Test that Gerber is less conservative than Goodman."""
        s_range = 100.0
        s_mean = 100.0
        s_yield = 350.0

        s_goodman = mean_stress_correction(s_range, s_mean, s_yield, "goodman")
        s_gerber = mean_stress_correction(s_range, s_mean, s_yield, "gerber")

        # Gerber should give smaller equivalent (less conservative)
        assert s_gerber < s_goodman

    def test_soderberg_most_conservative(self):
        """Test that Soderberg is most conservative."""
        s_range = 100.0
        s_mean = 100.0
        s_yield = 350.0

        s_goodman = mean_stress_correction(s_range, s_mean, s_yield, "goodman")
        s_soderberg = mean_stress_correction(s_range, s_mean, s_yield, "soderberg")

        # Soderberg should give larger equivalent (more conservative)
        assert s_soderberg > s_goodman

    def test_unknown_method_error(self):
        """Test error for unknown correction method."""
        with pytest.raises(ValueError, match="Unknown"):
            mean_stress_correction(100, 50, 350, method="invalid")

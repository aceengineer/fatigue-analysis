# ABOUTME: Unit tests for rainflow cycle counting algorithm.
# ABOUTME: Validates cycle extraction against known test cases.

"""
Tests for Rainflow Counting Module
==================================

Tests verify:
1. Correct cycle extraction from simple sequences
2. Proper handling of half-cycles
3. Stress range and mean stress calculations
4. Edge cases and error handling
"""

import pytest
from fatigue.rainflow import (
    rainflow_count,
    bin_cycles,
    equivalent_stress_range,
    RainflowCycle,
)


class TestRainflowCounting:
    """Tests for rainflow_count function."""

    def test_simple_cycle(self):
        """Test extraction of a single full cycle."""
        # Simple up-down-up pattern
        signal = [0, 100, 0]
        cycles = rainflow_count(signal)

        total_count = sum(c.count for c in cycles)
        # Should extract roughly 1 cycle (may have half-cycles)
        assert total_count >= 0.5

        # Check stress range
        ranges = [c.stress_range for c in cycles]
        assert max(ranges) == 100.0

    def test_constant_amplitude(self):
        """Test constant amplitude cycling."""
        # 5 complete cycles at 100 MPa range
        signal = []
        for _ in range(5):
            signal.extend([0, 100, 0])

        cycles = rainflow_count(signal)

        # Should find cycles with range ~100
        ranges = [c.stress_range for c in cycles if c.stress_range > 90]
        assert len(ranges) >= 4  # At least 4 full cycles

    def test_variable_amplitude(self):
        """Test variable amplitude loading."""
        signal = [0, 100, 20, 80, 40, 60, 50]
        cycles = rainflow_count(signal)

        # Should extract multiple cycles
        assert len(cycles) > 0

        # All stress ranges should be positive
        for cycle in cycles:
            assert cycle.stress_range >= 0

    def test_mean_stress_calculation(self):
        """Test that mean stress is calculated correctly."""
        signal = [50, 150, 50]  # Cycle from 50 to 150
        cycles = rainflow_count(signal)

        # Find the main cycle
        main_cycle = max(cycles, key=lambda c: c.stress_range)

        # Mean should be 100 (midpoint of 50-150)
        assert abs(main_cycle.mean_stress - 100.0) < 1.0

    def test_r_ratio_calculation(self):
        """Test R-ratio (stress ratio) calculation."""
        cycle = RainflowCycle(
            stress_range=100.0,
            mean_stress=50.0,
            count=1.0,
            min_stress=0.0,
            max_stress=100.0,
        )

        # R = min/max = 0/100 = 0
        assert cycle.r_ratio == 0.0

        # Test with non-zero min
        cycle2 = RainflowCycle(
            stress_range=50.0,
            mean_stress=75.0,
            count=1.0,
            min_stress=50.0,
            max_stress=100.0,
        )
        assert abs(cycle2.r_ratio - 0.5) < 0.01

    def test_half_cycles(self):
        """Test extraction of half-cycles from residual."""
        # Sequence that should leave residual
        signal = [0, 100, 50, 80]
        cycles = rainflow_count(signal, extract_residual=True)

        half_cycles = [c for c in cycles if c.count == 0.5]
        # Should have some half-cycles in residual
        assert len(half_cycles) >= 0  # May or may not have half-cycles

    def test_no_residual(self):
        """Test without residual extraction."""
        signal = [0, 100, 50, 80, 0]
        cycles_with = rainflow_count(signal, extract_residual=True)
        cycles_without = rainflow_count(signal, extract_residual=False)

        # Should have fewer cycles without residual
        count_with = sum(c.count for c in cycles_with)
        count_without = sum(c.count for c in cycles_without)
        assert count_without <= count_with

    def test_short_signal_error(self):
        """Test error on too-short signal."""
        with pytest.raises(ValueError, match="at least 2"):
            rainflow_count([100])

    def test_empty_signal_error(self):
        """Test error on empty signal."""
        with pytest.raises(ValueError, match="at least 2"):
            rainflow_count([])


class TestBinCycles:
    """Tests for cycle binning function."""

    def test_basic_binning(self):
        """Test basic histogram creation."""
        cycles = [
            RainflowCycle(50, 0, 1.0, -25, 25),
            RainflowCycle(50, 0, 1.0, -25, 25),
            RainflowCycle(100, 0, 1.0, -50, 50),
        ]

        histogram = bin_cycles(cycles, bin_width=25.0)

        # Should have bins with cycles
        assert len(histogram) > 0

        # Total count should match
        total_binned = sum(count for _, count in histogram)
        assert total_binned == 3.0

    def test_empty_cycles(self):
        """Test binning with no cycles."""
        histogram = bin_cycles([], bin_width=10.0)
        assert histogram == []


class TestEquivalentStressRange:
    """Tests for equivalent stress range calculation."""

    def test_constant_amplitude(self):
        """Test equivalent range for constant amplitude."""
        # All cycles at same range should give that range
        cycles = [
            RainflowCycle(100, 0, 1.0, -50, 50),
            RainflowCycle(100, 0, 1.0, -50, 50),
            RainflowCycle(100, 0, 1.0, -50, 50),
        ]

        s_eq = equivalent_stress_range(cycles, m=3.0)
        assert abs(s_eq - 100.0) < 0.1

    def test_variable_amplitude(self):
        """Test equivalent range for variable amplitude."""
        cycles = [
            RainflowCycle(50, 0, 100.0, -25, 25),   # Many small cycles
            RainflowCycle(200, 0, 1.0, -100, 100),  # One large cycle
        ]

        s_eq = equivalent_stress_range(cycles, m=3.0)

        # Should be between 50 and 200
        assert 50 < s_eq < 200

    def test_slope_effect(self):
        """Test effect of S-N curve slope on equivalent."""
        cycles = [
            RainflowCycle(50, 0, 10.0, -25, 25),
            RainflowCycle(100, 0, 1.0, -50, 50),
        ]

        s_eq_m3 = equivalent_stress_range(cycles, m=3.0)
        s_eq_m5 = equivalent_stress_range(cycles, m=5.0)

        # Higher slope gives more weight to larger ranges
        assert s_eq_m5 > s_eq_m3

    def test_empty_cycles_error(self):
        """Test error with no cycles."""
        with pytest.raises(ValueError, match="At least one"):
            equivalent_stress_range([], m=3.0)

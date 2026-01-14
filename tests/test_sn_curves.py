# ABOUTME: Unit tests for S-N curve implementations.
# ABOUTME: Validates curve calculations against published standard values.

"""
Tests for S-N Curve Module
==========================

Tests verify:
1. S-N curve calculations match published values
2. Bi-linear curve transitions work correctly
3. Thickness corrections are applied properly
4. Error handling for invalid inputs
"""

import pytest
import math
from fatigue.sn_curves import (
    SNCurve,
    get_sn_curve,
    DNV_D,
    DNV_E,
    DNV_F,
    API_RP2A_X,
    BS7608_D,
)


class TestSNCurve:
    """Tests for SNCurve dataclass."""

    def test_basic_calculation(self):
        """Test basic cycles to failure calculation."""
        # Simple single-slope curve
        curve = SNCurve(
            name="Test",
            log_a1=12.0,
            m1=3.0,
        )

        # At S=100 MPa: log(N) = 12 - 3*log(100) = 12 - 6 = 6
        # N = 10^6
        n = curve.cycles_to_failure(100.0)
        assert abs(n - 1e6) < 1e3  # Within 0.1%

    def test_stress_range_for_life(self):
        """Test inverse calculation (stress from life)."""
        curve = SNCurve(
            name="Test",
            log_a1=12.0,
            m1=3.0,
        )

        # Calculate stress for N=1e6
        s = curve.stress_range_for_life(1e6)
        # Should get back ~100 MPa
        assert abs(s - 100.0) < 1.0

    def test_negative_stress_raises_error(self):
        """Test that negative stress range raises ValueError."""
        curve = get_sn_curve("DNV-D")
        with pytest.raises(ValueError, match="positive"):
            curve.cycles_to_failure(-50.0)

    def test_zero_stress_raises_error(self):
        """Test that zero stress range raises ValueError."""
        curve = get_sn_curve("DNV-D")
        with pytest.raises(ValueError, match="positive"):
            curve.cycles_to_failure(0.0)


class TestDNVCurves:
    """Tests for DNV-RP-C203 S-N curves."""

    def test_dnv_d_curve_values(self):
        """Verify DNV-D curve against published values."""
        curve = DNV_D

        # DNV-RP-C203 Table 2-1: log(a1) = 12.164, m1 = 3.0
        assert abs(curve.log_a1 - 12.164) < 0.001
        assert curve.m1 == 3.0

        # At 10^7 cycles, stress should be around transition
        s_at_1e7 = curve.stress_range_for_life(1e7)
        assert abs(s_at_1e7 - curve.s_transition) < 5.0  # Within 5 MPa

    def test_dnv_bilinear_transition(self):
        """Test bi-linear curve behavior at transition."""
        curve = DNV_D

        # Calculate life just above and below transition
        s_high = curve.s_transition * 1.1
        s_low = curve.s_transition * 0.9

        n_high = curve.cycles_to_failure(s_high)
        n_low = curve.cycles_to_failure(s_low)

        # Life should be longer at lower stress
        assert n_low > n_high

        # At transition, both slopes should give same result
        n_at_trans = curve.cycles_to_failure(curve.s_transition)
        assert n_at_trans > 1e6  # Should be in high-cycle region

    def test_dnv_thickness_correction(self):
        """Test thickness correction factor."""
        curve = DNV_D

        # Reference thickness = 25mm, exponent = 0.2
        s_base = 100.0

        # At reference thickness, no correction
        n_25mm = curve.cycles_to_failure(s_base, thickness=25.0)
        n_no_thick = curve.cycles_to_failure(s_base)
        assert abs(n_25mm - n_no_thick) < 1  # Should be equal

        # At 50mm, stress is magnified by (50/25)^0.2 = 1.149
        n_50mm = curve.cycles_to_failure(s_base, thickness=50.0)
        assert n_50mm < n_25mm  # Shorter life with thicker material

    def test_dnv_curve_hierarchy(self):
        """Test that DNV curves follow expected hierarchy."""
        s_test = 80.0  # MPa

        n_d = DNV_D.cycles_to_failure(s_test)
        n_e = DNV_E.cycles_to_failure(s_test)
        n_f = DNV_F.cycles_to_failure(s_test)

        # D > E > F in fatigue strength
        assert n_d > n_e > n_f


class TestAPICurves:
    """Tests for API RP 2A curves."""

    def test_api_x_curve(self):
        """Test API X curve basic functionality."""
        curve = API_RP2A_X

        assert curve.standard == "API RP 2A-WSD"
        assert curve.m1 == 3.74  # API uses different slope

        # Should return reasonable life for typical offshore stress
        n = curve.cycles_to_failure(50.0)
        # API curves are more conservative; 50 MPa gives ~2e5 cycles
        assert 1e4 < n < 1e7


class TestBS7608Curves:
    """Tests for BS 7608 curves."""

    def test_bs7608_d_curve(self):
        """Test BS 7608 Class D curve."""
        curve = BS7608_D

        assert curve.standard == "BS 7608:2014"
        assert curve.m1 == 3.0

        # BS 7608 uses 16mm reference thickness
        assert curve.reference_thickness == 16.0

    def test_bs7608_single_slope(self):
        """Verify BS 7608 curves are single-slope."""
        curve = BS7608_D

        # Should not have second slope
        assert curve.s_transition is None


class TestGetSNCurve:
    """Tests for curve lookup function."""

    def test_lookup_by_name(self):
        """Test curve retrieval by name."""
        curve = get_sn_curve("DNV-D")
        assert curve.name == "DNV-D"

    def test_case_insensitive(self):
        """Test that lookup is case-insensitive."""
        curve1 = get_sn_curve("DNV-D")
        curve2 = get_sn_curve("dnv-d")
        curve3 = get_sn_curve("Dnv-D")

        assert curve1.name == curve2.name == curve3.name

    def test_unknown_curve_raises_error(self):
        """Test that unknown curve name raises ValueError."""
        with pytest.raises(ValueError, match="Unknown S-N curve"):
            get_sn_curve("NonExistent-Curve")

    def test_available_curves_in_error(self):
        """Test that error message lists available curves."""
        try:
            get_sn_curve("fake")
        except ValueError as e:
            assert "dnv-d" in str(e).lower()


class TestCurveIntegration:
    """Integration tests for S-N curve usage."""

    def test_realistic_stress_levels(self):
        """Test curves with realistic offshore stress levels."""
        curve = get_sn_curve("DNV-D")

        # Typical hot-spot stress ranges for offshore structures
        # Based on DNV-D curve: log(A1)=12.164, m1=3.0
        test_cases = [
            (200.0, 1e5, 1e6),     # High stress: ~1.8e5 cycles
            (100.0, 1e6, 1e7),     # Medium stress: ~1.5e6 cycles
            (50.0, 1e7, 1e8),      # Low stress: ~1.3e7 cycles
        ]

        for stress, n_min, n_max in test_cases:
            n = curve.cycles_to_failure(stress)
            assert n_min < n < n_max, (
                f"For S={stress}MPa, expected N between {n_min:.0e} and {n_max:.0e}, "
                f"got {n:.2e}"
            )

    def test_round_trip_calculation(self):
        """Test that stress -> life -> stress is consistent."""
        curve = get_sn_curve("DNV-E")

        original_stress = 75.0
        life = curve.cycles_to_failure(original_stress)
        recovered_stress = curve.stress_range_for_life(life)

        assert abs(original_stress - recovered_stress) < 0.1

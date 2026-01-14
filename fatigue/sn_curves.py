# ABOUTME: S-N curve implementations for fatigue analysis per API RP 2A, DNV-RP-C203, and BS 7608.
# ABOUTME: Provides standard curves and custom curve definition capabilities.

"""
S-N Curve Implementations
=========================

This module provides S-N (stress vs. number of cycles) curve implementations
following major industry standards:

- API RP 2A-WSD (21st Edition): Offshore platform design
- DNV-RP-C203 (2021): Fatigue design of offshore steel structures
- BS 7608 (2014): Fatigue design and assessment of steel structures

S-N curves follow the general form:
    N = A * S^(-m)  or  log(N) = log(A) - m * log(S)

Where:
    N = Number of cycles to failure
    S = Stress range (MPa)
    A = Fatigue strength coefficient
    m = Slope of S-N curve (negative inverse slope)
"""

from dataclasses import dataclass
from typing import Union, Optional
import math


@dataclass
class SNCurve:
    """
    Represents an S-N fatigue curve.

    The curve follows the equation: log10(N) = log10(A) - m * log10(S)

    For bi-linear curves (like DNV), two slopes are used with a transition
    at the endurance limit.

    Attributes:
        name: Curve identifier (e.g., "DNV-D", "API-X")
        log_a1: log10 of fatigue strength coefficient (first slope region)
        m1: Slope in the first region (typically 3.0)
        log_a2: log10 of fatigue strength coefficient (second slope region)
        m2: Slope in the second region (typically 5.0 for DNV)
        s_transition: Stress range at slope transition (MPa)
        thickness_exponent: Thickness correction exponent
        reference_thickness: Reference thickness for correction (mm)
        standard: Source standard identifier
        environment: Design environment (air, seawater, etc.)
    """
    name: str
    log_a1: float
    m1: float
    log_a2: Optional[float] = None
    m2: Optional[float] = None
    s_transition: Optional[float] = None
    thickness_exponent: float = 0.0
    reference_thickness: float = 25.0
    standard: str = ""
    environment: str = "air"

    def cycles_to_failure(
        self,
        stress_range: float,
        thickness: Optional[float] = None,
    ) -> float:
        """
        Calculate number of cycles to failure for a given stress range.

        Args:
            stress_range: Applied stress range in MPa
            thickness: Actual thickness in mm (for thickness correction)

        Returns:
            Number of cycles to failure (N)

        Raises:
            ValueError: If stress_range is not positive
        """
        if stress_range <= 0:
            raise ValueError("Stress range must be positive")

        # Apply thickness correction if applicable
        s_corrected = self._apply_thickness_correction(stress_range, thickness)

        # Determine which slope region applies
        if self.s_transition is not None and s_corrected < self.s_transition:
            # Use second slope (below transition, high-cycle region)
            if self.log_a2 is not None and self.m2 is not None:
                log_n = self.log_a2 - self.m2 * math.log10(s_corrected)
            else:
                log_n = self.log_a1 - self.m1 * math.log10(s_corrected)
        else:
            # Use first slope
            log_n = self.log_a1 - self.m1 * math.log10(s_corrected)

        return 10 ** log_n

    def stress_range_for_life(
        self,
        cycles: float,
        thickness: Optional[float] = None,
    ) -> float:
        """
        Calculate allowable stress range for a given fatigue life.

        Args:
            cycles: Target number of cycles
            thickness: Actual thickness in mm (for thickness correction)

        Returns:
            Allowable stress range in MPa

        Raises:
            ValueError: If cycles is not positive
        """
        if cycles <= 0:
            raise ValueError("Number of cycles must be positive")

        log_n = math.log10(cycles)

        # Check if we're in the second slope region
        if self.s_transition is not None and self.log_a2 is not None and self.m2 is not None:
            # Calculate stress at transition
            n_transition = 10 ** (self.log_a1 - self.m1 * math.log10(self.s_transition))

            if cycles > n_transition:
                # High-cycle region (second slope)
                log_s = (self.log_a2 - log_n) / self.m2
            else:
                # Low-cycle region (first slope)
                log_s = (self.log_a1 - log_n) / self.m1
        else:
            log_s = (self.log_a1 - log_n) / self.m1

        s_base = 10 ** log_s

        # Reverse thickness correction
        if thickness is not None and self.thickness_exponent > 0:
            correction = (thickness / self.reference_thickness) ** self.thickness_exponent
            s_base = s_base / correction

        return s_base

    def _apply_thickness_correction(
        self,
        stress_range: float,
        thickness: Optional[float],
    ) -> float:
        """Apply thickness correction factor to stress range."""
        if thickness is None or self.thickness_exponent == 0:
            return stress_range

        if thickness <= self.reference_thickness:
            return stress_range

        correction = (thickness / self.reference_thickness) ** self.thickness_exponent
        return stress_range * correction


# =============================================================================
# API RP 2A-WSD Curves
# =============================================================================
# Reference: API RP 2A-WSD, 21st Edition, Section 5 - Fatigue

API_RP2A_X = SNCurve(
    name="API-X",
    log_a1=11.705,  # Intercept at N=1
    m1=3.74,
    log_a2=15.637,
    m2=4.38,
    s_transition=35.0,  # MPa, approximate transition
    standard="API RP 2A-WSD",
    environment="seawater with CP",
)

API_RP2A_X_PRIME = SNCurve(
    name="API-X'",
    log_a1=11.533,  # Intercept at N=1
    m1=3.74,
    log_a2=15.465,
    m2=4.38,
    s_transition=23.0,  # MPa
    standard="API RP 2A-WSD",
    environment="seawater with CP",
)


# =============================================================================
# DNV-RP-C203 Curves
# =============================================================================
# Reference: DNV-RP-C203 (2021), Table 2-1

DNV_B1 = SNCurve(
    name="DNV-B1",
    log_a1=15.117,
    m1=4.0,
    log_a2=17.146,
    m2=5.0,
    s_transition=106.97,  # MPa at N=10^7
    thickness_exponent=0.1,
    reference_thickness=25.0,
    standard="DNV-RP-C203",
    environment="air",
)

DNV_C = SNCurve(
    name="DNV-C",
    log_a1=12.592,
    m1=3.0,
    log_a2=16.320,
    m2=5.0,
    s_transition=73.10,  # MPa at N=10^7
    thickness_exponent=0.15,
    reference_thickness=25.0,
    standard="DNV-RP-C203",
    environment="air",
)

DNV_D = SNCurve(
    name="DNV-D",
    log_a1=12.164,
    m1=3.0,
    log_a2=15.606,
    m2=5.0,
    s_transition=52.63,  # MPa at N=10^7
    thickness_exponent=0.2,
    reference_thickness=25.0,
    standard="DNV-RP-C203",
    environment="air",
)

DNV_E = SNCurve(
    name="DNV-E",
    log_a1=12.010,
    m1=3.0,
    log_a2=15.350,
    m2=5.0,
    s_transition=46.78,  # MPa at N=10^7
    thickness_exponent=0.2,
    reference_thickness=25.0,
    standard="DNV-RP-C203",
    environment="air",
)

DNV_F = SNCurve(
    name="DNV-F",
    log_a1=11.855,
    m1=3.0,
    log_a2=15.091,
    m2=5.0,
    s_transition=41.52,  # MPa at N=10^7
    thickness_exponent=0.25,
    reference_thickness=25.0,
    standard="DNV-RP-C203",
    environment="air",
)

DNV_F1 = SNCurve(
    name="DNV-F1",
    log_a1=11.699,
    m1=3.0,
    log_a2=14.832,
    m2=5.0,
    s_transition=36.84,  # MPa at N=10^7
    thickness_exponent=0.25,
    reference_thickness=25.0,
    standard="DNV-RP-C203",
    environment="air",
)

DNV_F3 = SNCurve(
    name="DNV-F3",
    log_a1=11.546,
    m1=3.0,
    log_a2=14.576,
    m2=5.0,
    s_transition=32.75,  # MPa at N=10^7
    thickness_exponent=0.25,
    reference_thickness=25.0,
    standard="DNV-RP-C203",
    environment="air",
)

DNV_W3 = SNCurve(
    name="DNV-W3",
    log_a1=10.970,
    m1=3.0,
    log_a2=13.617,
    m2=5.0,
    s_transition=21.05,  # MPa at N=10^7
    thickness_exponent=0.25,
    reference_thickness=25.0,
    standard="DNV-RP-C203",
    environment="air",
)


# =============================================================================
# BS 7608 Curves
# =============================================================================
# Reference: BS 7608:2014, Table 1

BS7608_B = SNCurve(
    name="BS7608-B",
    log_a1=15.3697,
    m1=4.0,
    s_transition=None,  # Single slope
    thickness_exponent=0.0,
    standard="BS 7608:2014",
    environment="air",
)

BS7608_C = SNCurve(
    name="BS7608-C",
    log_a1=14.0342,
    m1=3.5,
    s_transition=None,
    thickness_exponent=0.0,
    standard="BS 7608:2014",
    environment="air",
)

BS7608_D = SNCurve(
    name="BS7608-D",
    log_a1=12.6007,
    m1=3.0,
    s_transition=None,
    thickness_exponent=0.25,
    reference_thickness=16.0,
    standard="BS 7608:2014",
    environment="air",
)

BS7608_E = SNCurve(
    name="BS7608-E",
    log_a1=12.5169,
    m1=3.0,
    s_transition=None,
    thickness_exponent=0.25,
    reference_thickness=16.0,
    standard="BS 7608:2014",
    environment="air",
)

BS7608_F = SNCurve(
    name="BS7608-F",
    log_a1=12.2370,
    m1=3.0,
    s_transition=None,
    thickness_exponent=0.25,
    reference_thickness=16.0,
    standard="BS 7608:2014",
    environment="air",
)

BS7608_F2 = SNCurve(
    name="BS7608-F2",
    log_a1=12.0900,
    m1=3.0,
    s_transition=None,
    thickness_exponent=0.25,
    reference_thickness=16.0,
    standard="BS 7608:2014",
    environment="air",
)

BS7608_G = SNCurve(
    name="BS7608-G",
    log_a1=11.7525,
    m1=3.0,
    s_transition=None,
    thickness_exponent=0.25,
    reference_thickness=16.0,
    standard="BS 7608:2014",
    environment="air",
)

BS7608_W = SNCurve(
    name="BS7608-W",
    log_a1=11.3940,
    m1=3.0,
    s_transition=None,
    thickness_exponent=0.25,
    reference_thickness=16.0,
    standard="BS 7608:2014",
    environment="air",
)


# Curve registry for lookup
_CURVE_REGISTRY: dict[str, SNCurve] = {
    # API curves
    "api-x": API_RP2A_X,
    "api-x'": API_RP2A_X_PRIME,
    "api-xprime": API_RP2A_X_PRIME,
    # DNV curves
    "dnv-b1": DNV_B1,
    "dnv-c": DNV_C,
    "dnv-d": DNV_D,
    "dnv-e": DNV_E,
    "dnv-f": DNV_F,
    "dnv-f1": DNV_F1,
    "dnv-f3": DNV_F3,
    "dnv-w3": DNV_W3,
    # BS 7608 curves
    "bs7608-b": BS7608_B,
    "bs7608-c": BS7608_C,
    "bs7608-d": BS7608_D,
    "bs7608-e": BS7608_E,
    "bs7608-f": BS7608_F,
    "bs7608-f2": BS7608_F2,
    "bs7608-g": BS7608_G,
    "bs7608-w": BS7608_W,
}


def get_sn_curve(name: str) -> SNCurve:
    """
    Retrieve an S-N curve by name.

    Args:
        name: Curve name (case-insensitive), e.g., "DNV-D", "API-X", "BS7608-F"

    Returns:
        The requested SNCurve object

    Raises:
        ValueError: If curve name is not recognized

    Example:
        >>> curve = get_sn_curve("DNV-D")
        >>> n = curve.cycles_to_failure(100.0)
    """
    key = name.lower().replace(" ", "")

    if key not in _CURVE_REGISTRY:
        available = sorted(_CURVE_REGISTRY.keys())
        raise ValueError(
            f"Unknown S-N curve: '{name}'. "
            f"Available curves: {', '.join(available)}"
        )

    return _CURVE_REGISTRY[key]

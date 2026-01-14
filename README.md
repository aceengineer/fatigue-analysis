# Fatigue Analysis Library

A Python library for structural fatigue analysis following industry standards including API RP 2A, DNV-RP-C203, and BS 7608.

## Features

- **S-N Curves**: Pre-defined curves for API, DNV, and BS standards with bi-linear support and thickness correction
- **Rainflow Counting**: ASTM E1049-85 compliant cycle counting algorithm
- **Damage Calculation**: Miner's rule linear damage accumulation
- **Mean Stress Correction**: Goodman, Gerber, and Soderberg methods
- **Pure Python**: No external dependencies for core functionality

## Installation

```bash
# Clone the repository
git clone https://github.com/aceengineer/fatigue-analysis.git
cd fatigue-analysis

# Install in development mode
pip install -e .

# Or install with all optional dependencies
pip install -e ".[all]"
```

## Quick Start

```python
from fatigue import rainflow_count, get_sn_curve, calculate_damage

# 1. Define your stress-time history
signal = [0, 100, -50, 80, -30, 60, 0]

# 2. Extract fatigue cycles using rainflow counting
cycles = rainflow_count(signal)

# 3. Select an S-N curve (e.g., DNV Class D)
curve = get_sn_curve("DNV-D")

# 4. Calculate fatigue damage
result = calculate_damage(cycles, curve)

print(f"Total damage: {result.total_damage:.6f}")
print(f"Fatigue life: {result.fatigue_life:.2e} cycles")
print(f"Status: {'SAFE' if result.is_safe else 'FAILURE'}")
```

## S-N Curves

### Available Curves

| Standard | Curves |
|----------|--------|
| API RP 2A-WSD | X, X' |
| DNV-RP-C203 | B1, C, D, E, F, F1, F3, W3 |
| BS 7608:2014 | B, C, D, E, F, F2, G, W |

### Usage

```python
from fatigue import get_sn_curve

# Get a curve by name (case-insensitive)
curve = get_sn_curve("DNV-D")

# Calculate cycles to failure
n_fail = curve.cycles_to_failure(stress_range=100.0)  # MPa

# Calculate allowable stress for target life
s_allow = curve.stress_range_for_life(cycles=1e7)

# Apply thickness correction
n_thick = curve.cycles_to_failure(100.0, thickness=50.0)
```

### S-N Curve Equation

All curves follow the standard form:

```
log10(N) = log10(A) - m * log10(S)
```

Where:
- N = Cycles to failure
- S = Stress range (MPa)
- A = Fatigue strength coefficient
- m = Slope (typically 3.0 for steel)

## Rainflow Counting

Implements the four-point rainflow counting algorithm per ASTM E1049-85.

```python
from fatigue import rainflow_count, bin_cycles, equivalent_stress_range

# Extract cycles from stress history
signal = [0, 100, -50, 150, -20, 80, 0]
cycles = rainflow_count(signal)

# Examine individual cycles
for cycle in cycles:
    print(f"Range: {cycle.stress_range:.1f} MPa, "
          f"Mean: {cycle.mean_stress:.1f} MPa, "
          f"Count: {cycle.count}")

# Create histogram
histogram = bin_cycles(cycles, bin_width=20.0)

# Calculate equivalent constant-amplitude stress
s_eq = equivalent_stress_range(cycles, m=3.0)
```

## Damage Calculation

Uses Miner's rule for linear damage accumulation:

```
D = sum(n_i / N_i)
```

```python
from fatigue import calculate_damage, calculate_fatigue_life

# Calculate damage
result = calculate_damage(
    cycles,
    curve,
    thickness=32.0,      # mm (optional)
    design_factor=1.0,   # Safety factor (optional)
)

print(result.summary())

# Calculate fatigue life in loading blocks
life_blocks = calculate_fatigue_life(cycles, curve)
```

### DamageResult Properties

- `total_damage`: Miner's damage sum
- `fatigue_life`: Cycles to failure
- `design_life_factor`: Safety factor (1/D)
- `is_safe`: True if damage < 1.0
- `critical_range`: Most damaging stress range

## Mean Stress Correction

```python
from fatigue.damage import mean_stress_correction

# Correct for non-zero mean stress
s_eq = mean_stress_correction(
    stress_range=100.0,
    mean_stress=50.0,
    yield_strength=350.0,
    method="goodman"  # or "gerber", "soderberg"
)
```

## Utilities

```python
from fatigue.utils import (
    generate_loading_spectrum,
    stress_concentration_factor,
    mpa_to_ksi,
    format_cycles,
)

# Generate test spectra
signal = generate_loading_spectrum(
    "narrowband",  # or "random", "block", "wideband"
    n_cycles=1000,
    max_stress=150.0,
    min_stress=-50.0,
)

# Calculate stress concentration
kt = stress_concentration_factor(
    "hole_plate",
    d=10,  # hole diameter
    w=100, # plate width
)

# Unit conversion
stress_ksi = mpa_to_ksi(100.0)  # 14.5 ksi
```

## Example: Complete Analysis

See `examples/basic_fatigue.py` for a complete workflow:

```bash
python examples/basic_fatigue.py
```

Output:
```
============================================================
Fatigue Analysis Example
============================================================

1. Generating loading spectrum...
   Generated 2001 data points
   Stress range: -48.2 to 148.9 MPa

2. Performing rainflow cycle counting...
   Extracted 156 cycle events
   Full cycles: 142
   Half cycles: 14
   ...

4. Calculating fatigue damage...
   Using S-N curve: DNV-D (DNV-RP-C203)
   Total damage (D): 0.000234
   Fatigue life: 2.14e+06 cycles
   Status: SAFE
```

## Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run all tests
pytest

# Run with coverage
pytest --cov=fatigue --cov-report=html
```

## Standards References

- **API RP 2A-WSD**: Recommended Practice for Planning, Designing and Constructing Fixed Offshore Platforms
- **DNV-RP-C203**: Fatigue Design of Offshore Steel Structures (2021)
- **BS 7608:2014**: Guide to Fatigue Design and Assessment of Steel Products
- **ASTM E1049-85**: Standard Practices for Cycle Counting in Fatigue Analysis

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Author

AceEngineer - [aceengineer.com](https://aceengineer.com)

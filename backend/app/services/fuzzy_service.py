"""
Fuzzy logic service for computing answer certainty from swipe data.

Pure numpy implementation (no scikit-fuzzy dependency).

Maps continuous swipe metrics (distance, velocity) to a certainty score [0, 1].

Membership functions:
  - Distance: weak (0-0.35), moderate (0.2-0.75), strong (0.6-1.0)
  - Velocity: slow (0-0.4), medium (0.25-0.75), fast (0.6-1.0)
  - Certainty: low (0-0.4), medium (0.25-0.75), high (0.6-1.0)

Rules:
  1. IF distance is weak AND velocity is slow THEN certainty is low
  2. IF distance is weak AND velocity is medium THEN certainty is low
  3. IF distance is moderate AND velocity is slow THEN certainty is low
  4. IF distance is moderate AND velocity is medium THEN certainty is medium
  5. IF distance is moderate AND velocity is fast THEN certainty is medium
  6. IF distance is strong AND velocity is slow THEN certainty is medium
  7. IF distance is strong AND velocity is medium THEN certainty is high
  8. IF distance is strong AND velocity is fast THEN certainty is high
  9. IF distance is weak AND velocity is fast THEN certainty is medium
"""

import numpy as np


def _trimf(x: float, abc: list[float]) -> float:
    """Triangular membership function."""
    a, b, c = abc
    if x <= a or x >= c:
        return 0.0
    elif x <= b:
        return (x - a) / (b - a) if b != a else 1.0
    else:
        return (c - x) / (c - b) if c != b else 1.0


def _trimf_array(universe: np.ndarray, abc: list[float]) -> np.ndarray:
    """Triangular membership function over array."""
    a, b, c = abc
    result = np.zeros_like(universe)
    # Rising edge
    mask_rise = (universe > a) & (universe <= b)
    if b != a:
        result[mask_rise] = (universe[mask_rise] - a) / (b - a)
    else:
        result[mask_rise] = 1.0
    # Falling edge
    mask_fall = (universe > b) & (universe < c)
    if c != b:
        result[mask_fall] = (c - universe[mask_fall]) / (c - b)
    else:
        result[mask_fall] = 1.0
    # Peak
    result[universe == b] = 1.0
    return result


def _centroid_defuzz(universe: np.ndarray, aggregated: np.ndarray) -> float:
    """Centroid defuzzification."""
    total = np.sum(aggregated)
    if total == 0:
        return 0.5
    return float(np.sum(universe * aggregated) / total)


# Membership function parameters
_DIST_WEAK = [0, 0, 0.35]
_DIST_MODERATE = [0.2, 0.5, 0.75]
_DIST_STRONG = [0.6, 1, 1]

_VEL_SLOW = [0, 0, 0.4]
_VEL_MEDIUM = [0.25, 0.5, 0.75]
_VEL_FAST = [0.6, 1, 1]

_CERT_LOW = [0, 0, 0.4]
_CERT_MEDIUM = [0.25, 0.5, 0.75]
_CERT_HIGH = [0.6, 1, 1]

# Universe for defuzzification
_UNIVERSE = np.arange(0, 1.01, 0.01)

# Pre-compute output membership arrays
_CERT_LOW_ARR = _trimf_array(_UNIVERSE, _CERT_LOW)
_CERT_MED_ARR = _trimf_array(_UNIVERSE, _CERT_MEDIUM)
_CERT_HIGH_ARR = _trimf_array(_UNIVERSE, _CERT_HIGH)

# Rules: (distance_mf, velocity_mf, output_mf_array)
_RULES = [
    (_DIST_WEAK, _VEL_SLOW, _CERT_LOW_ARR),
    (_DIST_WEAK, _VEL_MEDIUM, _CERT_LOW_ARR),
    (_DIST_MODERATE, _VEL_SLOW, _CERT_LOW_ARR),
    (_DIST_MODERATE, _VEL_MEDIUM, _CERT_MED_ARR),
    (_DIST_MODERATE, _VEL_FAST, _CERT_MED_ARR),
    (_DIST_STRONG, _VEL_SLOW, _CERT_MED_ARR),
    (_DIST_STRONG, _VEL_MEDIUM, _CERT_HIGH_ARR),
    (_DIST_STRONG, _VEL_FAST, _CERT_HIGH_ARR),
    (_DIST_WEAK, _VEL_FAST, _CERT_MED_ARR),
]


def compute_certainty(swipe_distance: float | None, swipe_velocity: float | None) -> float:
    """
    Compute fuzzy certainty from swipe data using Mamdani inference.

    Args:
        swipe_distance: Normalized distance (0.0 to 1.0)
        swipe_velocity: Normalized velocity (0.0 to 1.0)

    Returns:
        Certainty score between 0.0 and 1.0
    """
    if swipe_distance is None or swipe_velocity is None:
        return 0.5  # default certainty if no swipe data

    # Clamp inputs
    dist = float(np.clip(swipe_distance, 0.01, 0.99))
    vel = float(np.clip(swipe_velocity, 0.01, 0.99))

    # Aggregate output using Mamdani (min for AND, max for aggregation)
    aggregated = np.zeros_like(_UNIVERSE)

    for dist_mf, vel_mf, out_arr in _RULES:
        # Firing strength = min(distance_membership, velocity_membership)
        firing = min(_trimf(dist, dist_mf), _trimf(vel, vel_mf))
        if firing > 0:
            # Clip the output membership at firing strength
            clipped = np.minimum(out_arr, firing)
            # Aggregate using max
            aggregated = np.maximum(aggregated, clipped)

    # Defuzzify using centroid
    result = _centroid_defuzz(_UNIVERSE, aggregated)
    return float(np.clip(result, 0.0, 1.0))

"""
Test 1: IRT 3PL probability function and Fisher Information.

Verifies:
- P(θ) = c + (1−c) / (1 + exp(−a(θ−b))) against manual calculations
- Boundary behavior (low/high theta, guessing parameter)
- Monotonicity of probability function
- I(θ) = a² · (P−c)² · (1−P) / [(1−c)² · P] against manual calculations
- Information peaks near difficulty parameter
- Higher discrimination → more information
"""

import math
import numpy as np
from test_helpers import TestRunner

T = TestRunner("irt_functions")

# ══════════════════════════════════════════════════════════════
T.section("TEST 1: IRT 3PL PROBABILITY FUNCTION")
# ══════════════════════════════════════════════════════════════

from app.services.irt_service import probability_3pl, fisher_information

T.subsection("1a: Known analytical values")

# When theta = b and c = 0: P = 0.5
p = probability_3pl(theta=0.0, a=1.0, b=0.0, c=0.0)
T.check(abs(p - 0.5) < 1e-10, f"P(θ=b, c=0) = 0.5 (exact): got {p:.10f}", f"Expected 0.5, got {p}")

# When theta = b and c = 0.2: P = 0.6 (midpoint between c and 1)
p = probability_3pl(theta=1.0, a=2.0, b=1.0, c=0.2)
T.check(abs(p - 0.6) < 1e-10, f"P(θ=b, c=0.2) = (1+c)/2 = 0.6: got {p:.10f}", f"Expected 0.6, got {p}")

# Manual calculation: theta=1, a=1.5, b=0.5, c=0.1
manual_exp = math.exp(-1.5 * (1.0 - 0.5))
manual_p = 0.1 + 0.9 / (1.0 + manual_exp)
p = probability_3pl(theta=1.0, a=1.5, b=0.5, c=0.1)
T.check(
    abs(p - manual_p) < 1e-10,
    f"Manual calc P(1.0; a=1.5, b=0.5, c=0.1) = {manual_p:.6f}: got {p:.6f}",
    f"Mismatch: expected {manual_p:.6f}, got {p:.6f}",
)

T.subsection("1b: Boundary behavior")

p_low = probability_3pl(theta=-10.0, a=2.0, b=0.0, c=0.25)
T.check(abs(p_low - 0.25) < 0.01, f"P(θ=-10) ≈ c = 0.25: got {p_low:.6f}", f"Expected ≈0.25, got {p_low}")

p_high = probability_3pl(theta=10.0, a=2.0, b=0.0, c=0.25)
T.check(p_high > 0.9999, f"P(θ=10) → 1.0: got {p_high:.6f}", f"Expected ≈1.0, got {p_high}")

# Monotonicity
thetas_test = [-3, -2, -1, 0, 1, 2, 3]
probs_test = [probability_3pl(t, 1.5, 0.0, 0.1) for t in thetas_test]
is_monotone = all(probs_test[i] <= probs_test[i + 1] for i in range(len(probs_test) - 1))
T.check(is_monotone, f"Monotonicity holds: P = {[f'{p:.4f}' for p in probs_test]}", "Monotonicity violated")


# ══════════════════════════════════════════════════════════════
T.section("TEST 2: FISHER INFORMATION FUNCTION")
# ══════════════════════════════════════════════════════════════

T.subsection("2a: Manual calculation verification")

# theta=0, a=2, b=0, c=0
p_val = probability_3pl(0.0, 2.0, 0.0, 0.0)
manual_info = (2.0**2) * (p_val - 0.0)**2 * (1 - p_val) / ((1.0 - 0.0)**2 * p_val)
info = fisher_information(0.0, 2.0, 0.0, 0.0)
T.check(
    abs(info - manual_info) < 1e-10,
    f"I(θ=0; a=2, b=0, c=0) = {manual_info:.4f}: got {info:.4f}",
    f"Expected {manual_info}, got {info}",
)

# With guessing
p_val = probability_3pl(0.0, 1.5, 0.0, 0.2)
manual_info = (1.5**2) * (p_val - 0.2)**2 * (1 - p_val) / ((1.0 - 0.2)**2 * p_val)
info = fisher_information(0.0, 1.5, 0.0, 0.2)
T.check(
    abs(info - manual_info) < 1e-10,
    f"I(θ=0; a=1.5, b=0, c=0.2) = {manual_info:.4f}: got {info:.4f}",
    f"Expected {manual_info}, got {info}",
)

T.subsection("2b: Properties of Fisher Information")

# Information peaks near difficulty
infos = [fisher_information(t, 1.5, 1.0, 0.1) for t in np.arange(-4, 4.1, 0.5)]
peak_idx = np.argmax(infos)
peak_theta = -4 + peak_idx * 0.5
# With c>0, peak shifts above b (guessing compresses info towards higher theta)
T.check(peak_theta >= 0.5, f"Info peaks near/above b=1.0 (c=0.1 shifts peak up): peak at θ={peak_theta:.1f}", f"Peak too low: θ={peak_theta:.1f}")

# Higher a → more info
info_a1 = fisher_information(0.0, 1.0, 0.0, 0.0)
info_a2 = fisher_information(0.0, 2.0, 0.0, 0.0)
info_a3 = fisher_information(0.0, 3.0, 0.0, 0.0)
T.check(
    info_a1 < info_a2 < info_a3,
    f"Higher a → more info: I(a=1)={info_a1:.3f} < I(a=2)={info_a2:.3f} < I(a=3)={info_a3:.3f}",
    f"Order wrong",
)

# Guessing reduces info at low theta
info_no_g = fisher_information(-2.0, 1.5, 0.0, 0.0)
info_with_g = fisher_information(-2.0, 1.5, 0.0, 0.2)
T.check(
    info_no_g > info_with_g,
    f"Guessing reduces info: c=0→{info_no_g:.4f} > c=0.2→{info_with_g:.4f}",
    f"Expected less info with guessing",
)

T.summary()

"""
Test 2: Fuzzy certainty (Mamdani inference system).

Verifies:
- Default value for None inputs
- Boundary behavior (minimal/maximal swipe)
- Monotonicity along distance axis
- Monotonicity along velocity axis
- Output always in [0, 1] range for all input combinations
- Specific rule verification (strong+fast yields high, weak+slow yields low)
"""

from test_helpers import TestRunner

T = TestRunner("fuzzy_certainty")

from app.services.fuzzy_service import compute_certainty

# ══════════════════════════════════════════════════════════════
T.section("TEST: FUZZY CERTAINTY (MAMDANI INFERENCE)")
# ══════════════════════════════════════════════════════════════

T.subsection("Boundary and edge cases")

cert = compute_certainty(None, None)
T.check(cert == 0.5, f"None inputs yield default 0.5: {cert}", f"Expected 0.5: {cert}")

cert_min = compute_certainty(0.0, 0.0)
T.check(cert_min < 0.3, f"Minimal swipe yields low certainty: {cert_min:.3f}", f"Expected < 0.3: {cert_min:.3f}")

cert_max = compute_certainty(1.0, 1.0)
T.check(cert_max > 0.7, f"Maximal swipe yields high certainty: {cert_max:.3f}", f"Expected > 0.7: {cert_max:.3f}")

T.subsection("Monotonicity along distance axis (velocity=0.5)")

certs_dist = [compute_certainty(d, 0.5) for d in [0.1, 0.3, 0.5, 0.7, 0.9]]
is_monotone = all(certs_dist[i] <= certs_dist[i + 1] for i in range(len(certs_dist) - 1))
T.check(
    is_monotone,
    f"Certainty increases with distance: {[f'{c:.3f}' for c in certs_dist]}",
    f"Not monotone: {[f'{c:.3f}' for c in certs_dist]}",
)

T.subsection("Monotonicity along velocity axis (distance=0.5)")

certs_vel = [compute_certainty(0.5, v) for v in [0.1, 0.3, 0.5, 0.7, 0.9]]
is_monotone = all(certs_vel[i] <= certs_vel[i + 1] for i in range(len(certs_vel) - 1))
T.check(
    is_monotone,
    f"Certainty increases with velocity: {[f'{c:.3f}' for c in certs_vel]}",
    f"Not monotone: {[f'{c:.3f}' for c in certs_vel]}",
)

T.subsection("Range validation: all 25 combinations in [0, 1]")

all_valid = True
for d_val in [0.0, 0.2, 0.5, 0.8, 1.0]:
    for v_val in [0.0, 0.2, 0.5, 0.8, 1.0]:
        c = compute_certainty(d_val, v_val)
        if not (0.0 <= c <= 1.0):
            T.log_fail(f"Out of range: compute_certainty({d_val}, {v_val}) = {c}")
            all_valid = False
            break
    if not all_valid:
        break
if all_valid:
    T.log_ok("All 25 input combinations produce certainty in [0, 1]")

T.subsection("Specific rule verification")

cert_strong_fast = compute_certainty(0.9, 0.9)
cert_weak_slow = compute_certainty(0.1, 0.1)
cert_mid_mid = compute_certainty(0.5, 0.5)

T.check(cert_strong_fast > 0.7, f"Strong+fast yields high: {cert_strong_fast:.3f}", f"Expected > 0.7: {cert_strong_fast:.3f}")
T.check(cert_weak_slow < 0.3, f"Weak+slow yields low: {cert_weak_slow:.3f}", f"Expected < 0.3: {cert_weak_slow:.3f}")
T.check(0.3 < cert_mid_mid < 0.7, f"Medium+medium yields medium: {cert_mid_mid:.3f}", f"Expected 0.3-0.7: {cert_mid_mid:.3f}")
T.check(
    cert_strong_fast > cert_mid_mid > cert_weak_slow,
    f"Ordering: {cert_strong_fast:.3f} > {cert_mid_mid:.3f} > {cert_weak_slow:.3f}",
    f"Ordering violated",
)

# Cross-axis: strong distance + slow velocity yields medium
cert_cross1 = compute_certainty(0.9, 0.1)
T.check(0.2 < cert_cross1 < 0.7, f"Strong dist + slow vel yields medium: {cert_cross1:.3f}", f"Unexpected: {cert_cross1:.3f}")

cert_cross2 = compute_certainty(0.1, 0.9)
T.check(0.2 < cert_cross2 < 0.7, f"Weak dist + fast vel yields medium: {cert_cross2:.3f}", f"Unexpected: {cert_cross2:.3f}")

T.summary()

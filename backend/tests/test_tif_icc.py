"""
Test 5: Test Information Function (TIF), Standard Error (SE), and ICC curves.

Verifies:
- TIF = Σ I_i(θ) across all items at each theta point
- SE = 1/√(TIF) inverse relationship
- ICC at θ=b gives P = (1+c)/2
- All probabilities in [0, 1]
- Theta range is [-4, 4] with 81 points
- TIF peak and SE trough coincide
"""

import math
import numpy as np
from test_helpers import TestRunner

T = TestRunner("tif_icc")

from app.services.irt_service import fisher_information
from app.services.analytics_service import _irt_analysis

class MockQuestionIRT:
    def __init__(self, qid, a, b, c):
        self.id = qid
        self.text = f"Q{qid}"
        self.order_index = int(qid)
        self.irt_discrimination = a
        self.irt_difficulty = b
        self.irt_guessing = c

questions = [
    MockQuestionIRT("1", a=1.5, b=-1.0, c=0.1),
    MockQuestionIRT("2", a=2.0, b=0.0, c=0.05),
    MockQuestionIRT("3", a=1.0, b=1.5, c=0.15),
]

result = _irt_analysis(questions)
theta_range = result["theta_range"]
tif = result["test_information"]
se = result["standard_error"]
icc = result["icc_curves"]


# ══════════════════════════════════════════════════════════════
T.section("TEST: TIF STRUCTURE AND RANGE")
# ══════════════════════════════════════════════════════════════

T.check(len(theta_range) == 81, f"81 theta points: {len(theta_range)}", f"Expected 81, got {len(theta_range)}")
T.check(theta_range[0] == -4.0, f"Theta starts at -4: {theta_range[0]}", f"Expected -4")
T.check(theta_range[-1] == 4.0, f"Theta ends at 4: {theta_range[-1]}", f"Expected 4")
T.check(len(tif) == 81, f"TIF has 81 values", f"Expected 81, got {len(tif)}")
T.check(len(se) == 81, f"SE has 81 values", f"Expected 81, got {len(se)}")


# ══════════════════════════════════════════════════════════════
T.section("TEST: TIF = SUM OF ITEM FISHER INFORMATIONS")
# ══════════════════════════════════════════════════════════════

# Verify at theta = 0 (index 40)
manual_tif = sum(
    fisher_information(0.0, q.irt_discrimination, q.irt_difficulty, q.irt_guessing)
    for q in questions
)
T.check(
    abs(tif[40] - round(manual_tif, 4)) < 0.001,
    f"TIF at θ=0: computed={tif[40]}, manual={manual_tif:.4f}",
    f"Mismatch at θ=0: {tif[40]} vs {manual_tif:.4f}",
)

# Verify at theta = -2 (index 20)
manual_tif_neg = sum(
    fisher_information(-2.0, q.irt_discrimination, q.irt_difficulty, q.irt_guessing)
    for q in questions
)
T.check(
    abs(tif[20] - round(manual_tif_neg, 4)) < 0.001,
    f"TIF at θ=-2: computed={tif[20]}, manual={manual_tif_neg:.4f}",
    f"Mismatch at θ=-2: {tif[20]} vs {manual_tif_neg:.4f}",
)

# Verify at theta = 2 (index 60)
manual_tif_pos = sum(
    fisher_information(2.0, q.irt_discrimination, q.irt_difficulty, q.irt_guessing)
    for q in questions
)
T.check(
    abs(tif[60] - round(manual_tif_pos, 4)) < 0.001,
    f"TIF at θ=2: computed={tif[60]}, manual={manual_tif_pos:.4f}",
    f"Mismatch at θ=2: {tif[60]} vs {manual_tif_pos:.4f}",
)

T.check(all(t >= 0 for t in tif), "TIF ≥ 0 at all θ", "Negative TIF found")


# ══════════════════════════════════════════════════════════════
T.section("TEST: SE = 1/√(TIF) RELATIONSHIP")
# ══════════════════════════════════════════════════════════════

manual_se = 1.0 / math.sqrt(manual_tif) if manual_tif > 0 else 10.0
T.check(
    abs(se[40] - round(manual_se, 4)) < 0.001,
    f"SE at θ=0: computed={se[40]}, manual={manual_se:.4f}",
    f"Mismatch: {se[40]} vs {manual_se:.4f}",
)

# SE × √TIF = 1 at all valid points
for i in range(len(tif)):
    if tif[i] > 0.01:
        product = se[i] * math.sqrt(tif[i])
        if abs(product - 1.0) > 0.01:
            T.log_fail(f"SE × √TIF ≠ 1 at θ={theta_range[i]}: {product:.4f}")
            break
else:
    T.log_ok("SE × √TIF = 1 holds at all measured θ points")

T.check(all(s > 0 for s in se), "All SE values > 0", "Non-positive SE found")

# TIF peak ↔ SE trough
tif_peak = np.argmax(tif)
se_trough = np.argmin(se)
T.check(
    abs(tif_peak - se_trough) <= 2,
    f"TIF peak (idx {tif_peak}) ≈ SE trough (idx {se_trough})",
    f"TIF/SE inverse broken: peak={tif_peak}, trough={se_trough}",
)


# ══════════════════════════════════════════════════════════════
T.section("TEST: ICC CURVES")
# ══════════════════════════════════════════════════════════════

T.check(len(icc) == 3, f"3 ICC curves: {len(icc)}", f"Expected 3")

for curve in icc:
    b_val = curve["b"]
    c_val = curve["c"]
    # P(θ=b) should be (1+c)/2
    b_idx = min(range(len(theta_range)), key=lambda i: abs(theta_range[i] - b_val))
    p_at_b = curve["probabilities"][b_idx]
    expected_p = (1.0 + c_val) / 2.0
    T.check(
        abs(p_at_b - expected_p) < 0.05,
        f"ICC Q{curve['order']}: P(θ≈b={b_val}) = {p_at_b:.3f} ≈ (1+c)/2 = {expected_p:.3f}",
        f"Mismatch: {p_at_b:.3f} vs {expected_p:.3f}",
    )

for curve in icc:
    all_valid = all(0 <= p <= 1 for p in curve["probabilities"])
    T.check(all_valid, f"ICC Q{curve['order']}: all P ∈ [0, 1]", f"Out of range in Q{curve['order']}")

# ICC should be monotonically increasing for each item
for curve in icc:
    probs = curve["probabilities"]
    increases = sum(1 for i in range(1, len(probs)) if probs[i] >= probs[i-1] - 0.001)
    T.check(
        increases >= len(probs) - 2,
        f"ICC Q{curve['order']}: monotonically increasing ({increases}/{len(probs)-1} steps)",
        f"ICC Q{curve['order']}: not monotone ({increases}/{len(probs)-1} steps)",
    )

T.summary()

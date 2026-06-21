"""
Test 4: Cronbach's alpha and Standard Error of Measurement.

Verifies:
- α = (k/(k−1)) · (1 − Σσ²ᵢ / σ²ₜ) formula against manual matrix calculation
- Perfect reliability (identical items) gives α = 1.0
- Random data → low α
- Known textbook example with step-by-step calculation
- SEM = SD × √(1 − α) relationship (SEM derived from SD and alpha)
- Point-biserial correlation (corrected item-total) with manual numpy verification
"""

import math
import numpy as np
from test_helpers import TestRunner

T = TestRunner("reliability")

from app.services.analytics_service import _point_biserial

# ══════════════════════════════════════════════════════════════
T.section("TEST: CRONBACH'S ALPHA, α = (k/(k−1)) · (1 − Σσ²ᵢ / σ²ₜ)")
# ══════════════════════════════════════════════════════════════

T.subsection("Perfect reliability (identical items)")

matrix_perfect = np.array([
    [1, 1, 1, 1],
    [2, 2, 2, 2],
    [3, 3, 3, 3],
    [4, 4, 4, 4],
    [5, 5, 5, 5],
], dtype=float)

k = matrix_perfect.shape[1]
item_vars = np.var(matrix_perfect, axis=0, ddof=1)
total_scores = np.sum(matrix_perfect, axis=1)
total_var = np.var(total_scores, ddof=1)
alpha = (k / (k - 1)) * (1 - np.sum(item_vars) / total_var)

T.detail(f"Matrix: {matrix_perfect.shape[0]} respondents × {k} items")
T.detail(f"Item variances: {item_vars}")
T.detail(f"Total variance: {total_var:.4f}")
T.detail(f"Sum of item variances: {np.sum(item_vars):.4f}")
T.detail(f"Alpha = ({k}/{k-1}) × (1 − {np.sum(item_vars):.4f}/{total_var:.4f}) = {alpha:.4f}")
T.check(abs(alpha - 1.0) < 1e-10, f"Perfect reliability: α = {alpha:.4f} (expected 1.0)", f"Expected 1.0, got {alpha}")

T.subsection("Low reliability (random data)")

np.random.seed(42)
matrix_random = np.random.rand(20, 4)

k = matrix_random.shape[1]
item_vars_r = np.var(matrix_random, axis=0, ddof=1)
total_scores_r = np.sum(matrix_random, axis=1)
total_var_r = np.var(total_scores_r, ddof=1)
alpha_r = (k / (k - 1)) * (1 - np.sum(item_vars_r) / total_var_r)

T.detail(f"Random matrix: {matrix_random.shape[0]}×{k}")
T.detail(f"Alpha = {alpha_r:.4f}")
T.check(alpha_r < 0.5, f"Random data → low α = {alpha_r:.4f}", f"Too high for random: {alpha_r}")

T.subsection("Textbook example: step-by-step")

matrix_tb = np.array([
    [4, 3, 5, 4, 5],
    [3, 4, 4, 3, 4],
    [5, 5, 5, 5, 5],
    [2, 2, 3, 2, 3],
    [4, 4, 4, 5, 5],
    [1, 1, 2, 1, 1],
], dtype=float)

k = matrix_tb.shape[1]
item_vars_tb = np.var(matrix_tb, axis=0, ddof=1)
total_scores_tb = np.sum(matrix_tb, axis=1)
total_var_tb = np.var(total_scores_tb, ddof=1)
alpha_tb = (k / (k - 1)) * (1 - np.sum(item_vars_tb) / total_var_tb)

T.detail(f"Item variances: {[f'{v:.3f}' for v in item_vars_tb]}")
T.detail(f"Sum of item vars: {np.sum(item_vars_tb):.4f}")
T.detail(f"Total scores: {total_scores_tb}")
T.detail(f"Total score variance: {total_var_tb:.4f}")
T.detail(f"Alpha = ({k}/{k-1}) × (1 − {np.sum(item_vars_tb):.4f}/{total_var_tb:.4f}) = {alpha_tb:.4f}")
T.check(0.7 < alpha_tb < 1.0, f"Correlated items → good reliability: α = {alpha_tb:.4f}", f"Unexpected: {alpha_tb}")

T.subsection("SEM = SD × √(1 − α)")

sd = float(np.std(total_scores_tb, ddof=1))
sem = sd * math.sqrt(1 - alpha_tb)
T.detail(f"SD(total) = {sd:.4f}")
T.detail(f"SEM = {sd:.4f} × √(1 − {alpha_tb:.4f}) = {sem:.4f}")
T.check(sem < sd, f"SEM < SD: {sem:.4f} < {sd:.4f}", f"SEM ≥ SD")
T.check(sem >= 0, f"SEM ≥ 0: {sem:.4f}", f"SEM negative")


# ══════════════════════════════════════════════════════════════
T.section("TEST: POINT-BISERIAL CORRELATION (corrected item-total)")
# ══════════════════════════════════════════════════════════════

class MockQuestionPB:
    def __init__(self, score_yes=1.0, score_no=0.0, score_unknown=0.5):
        self.score_yes = score_yes
        self.score_no = score_no
        self.score_unknown = score_unknown

class MockAnswerPB:
    def __init__(self, session_id, response, certainty=1.0):
        self.session_id = session_id
        self.response = response
        self.fuzzy_certainty = certainty

T.subsection("Positive correlation: manual numpy verification")

q = MockQuestionPB(score_yes=1.0, score_no=0.0)
answers_pb = [
    MockAnswerPB("s1", "no"), MockAnswerPB("s2", "no"),
    MockAnswerPB("s3", "yes"), MockAnswerPB("s4", "yes"), MockAnswerPB("s5", "yes"),
]
session_scores = {"s1": 2.0, "s2": 3.0, "s3": 8.0, "s4": 9.0, "s5": 10.0}

pb = _point_biserial(q, answers_pb, session_scores)

# Manual verification
item_scores = np.array([0.0, 0.0, 1.0, 1.0, 1.0])
total_arr = np.array([2.0, 3.0, 8.0, 9.0, 10.0])
corrected = total_arr - item_scores
manual_pb = float(np.corrcoef(item_scores, corrected)[0, 1])

T.detail(f"Item scores: {item_scores}")
T.detail(f"Total scores: {total_arr}")
T.detail(f"Corrected total (total - item): {corrected}")
T.detail(f"Manual r = {manual_pb:.6f}")

T.check(abs(pb - manual_pb) < 1e-10, f"Matches manual: r = {pb:.4f}", f"Mismatch: {pb} vs {manual_pb}")
T.check(pb > 0, f"Positive correlation (good item): r = {pb:.4f}", f"Expected positive")

T.subsection("No item variance gives r = 0")

answers_all = [MockAnswerPB(f"s{i}", "yes") for i in range(5)]
scores_all = {f"s{i}": float(i + 5) for i in range(5)}
pb2 = _point_biserial(q, answers_all, scores_all)
T.check(pb2 == 0.0, f"No variance → r = 0: {pb2}", f"Expected 0: {pb2}")

T.subsection("Too few responses gives r = 0")

answers_few = [MockAnswerPB("s1", "yes"), MockAnswerPB("s2", "no")]
pb3 = _point_biserial(q, answers_few, {"s1": 5.0, "s2": 3.0})
T.check(pb3 == 0.0, f"< 3 responses → r = 0: {pb3}", f"Expected 0: {pb3}")

T.summary()

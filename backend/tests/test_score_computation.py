"""
Test: engagement score computation with fuzzy certainty weighting.

Verifies the behavioural overlay:
- engagement_score = Σ (base × fuzzy_certainty) per response type
- Full certainty (1.0) gives exact base score
- Partial certainty scales the score proportionally
- Mixed response types (yes/no/dk) compute correctly
- None certainty defaults to 1.0 multiplier (button input or legacy NULL)
- DK contributes no content; weighting is forced to 1.0 regardless of
  the stored fuzzy_certainty (DK score invariance)

The unweighted base score is exercised separately in test_statistics.py.
"""

from test_helpers import TestRunner

T = TestRunner("score_computation")

from app.services.analytics_service import _compute_engagement_score

# Mock objects
class MockAnswer:
    def __init__(self, qid, response, certainty):
        self.question_id = qid
        self.response = response
        self.fuzzy_certainty = certainty

class MockQuestion:
    def __init__(self, qid, score_yes=1.0, score_no=0.0, score_unknown=0.5):
        self.id = qid
        self.score_yes = score_yes
        self.score_no = score_no
        self.score_unknown = score_unknown


# ══════════════════════════════════════════════════════════════
T.section("TEST: SCORE COMPUTATION WITH FUZZY CERTAINTY WEIGHTING")
# ══════════════════════════════════════════════════════════════

q1 = MockQuestion("q1", score_yes=1.0, score_no=0.0, score_unknown=0.5)
q2 = MockQuestion("q2", score_yes=2.0, score_no=0.0, score_unknown=1.0)
qmap = {"q1": q1, "q2": q2}

T.subsection("Full certainty (1.0)")

answers = [MockAnswer("q1", "yes", 1.0), MockAnswer("q2", "yes", 1.0)]
score = _compute_engagement_score(answers, qmap)
T.check(score == 3.0, f"1.0*1.0 + 2.0*1.0 = 3.0: got {score}", f"Expected 3.0, got {score}")

T.subsection("Partial certainty")

answers = [MockAnswer("q1", "yes", 0.8), MockAnswer("q2", "yes", 0.5)]
score = _compute_engagement_score(answers, qmap)
expected = 1.0 * 0.8 + 2.0 * 0.5  # = 1.8
T.check(abs(score - expected) < 1e-10, f"1.0*0.8 + 2.0*0.5 = {expected}: got {score:.4f}", f"Expected {expected}, got {score}")

T.subsection("Mixed responses (yes + no)")

answers = [MockAnswer("q1", "yes", 1.0), MockAnswer("q2", "no", 1.0)]
score = _compute_engagement_score(answers, qmap)
expected = 1.0 * 1.0 + 0.0 * 1.0  # = 1.0
T.check(abs(score - expected) < 1e-10, f"yes(1.0) + no(0.0) = {expected}: got {score:.4f}", f"Expected {expected}, got {score}")

T.subsection("DK responses ignore fuzzy weighting")

# DK contributes no content (score_unknown is typically 0); weighting by
# fuzzy_certainty would let the gesture style affect a constant base, which
# is undesirable. _compute_engagement_score therefore uses certainty=1.0
# for DK regardless of the stored fuzzy_certainty value.
answers = [MockAnswer("q1", "dk", 0.7), MockAnswer("q2", "dk", 0.7)]
score = _compute_engagement_score(answers, qmap)
expected = 0.5 * 1.0 + 1.0 * 1.0  # DK uses 1.0, not stored certainty
T.check(abs(score - expected) < 1e-10, f"0.5*1.0 + 1.0*1.0 = {expected}: got {score:.4f}", f"Expected {expected}, got {score}")

# Same DK answers with different certainty -> identical score (invariance)
answers_low = [MockAnswer("q1", "dk", 0.1), MockAnswer("q2", "dk", 0.9)]
score_low = _compute_engagement_score(answers_low, qmap)
T.check(
    abs(score - score_low) < 1e-10,
    f"DK skóre nezávisí na fuzzy_certainty: cert=0.7 -> {score:.4f} == cert=(0.1,0.9) -> {score_low:.4f}",
    f"DK score should be invariant: {score} vs {score_low}",
)

answers_none = [MockAnswer("q1", "dk", None), MockAnswer("q2", "dk", None)]
score_none = _compute_engagement_score(answers_none, qmap)
T.check(abs(score - score_none) < 1e-10, f"DK s NULL certainty také -> {score_none:.4f}", f"DK with NULL diverged")

T.subsection("None certainty defaults to 1.0")

answers = [MockAnswer("q1", "yes", None)]
score = _compute_engagement_score(answers, qmap)
T.check(score == 1.0, f"None certainty → 1.0 multiplier: score = {score}", f"Expected 1.0, got {score}")

T.subsection("Empty answers")

score = _compute_engagement_score([], qmap)
T.check(score == 0.0, f"Empty answers → 0.0: got {score}", f"Expected 0.0, got {score}")

T.subsection("Custom scoring weights")

q3 = MockQuestion("q3", score_yes=3.0, score_no=-1.0, score_unknown=0.0)
qmap3 = {"q3": q3}

score = _compute_engagement_score([MockAnswer("q3", "yes", 0.6)], qmap3)
expected = 3.0 * 0.6
T.check(abs(score - expected) < 1e-10, f"3.0*0.6 = {expected}: got {score:.4f}", f"Expected {expected}, got {score}")

score = _compute_engagement_score([MockAnswer("q3", "no", 0.9)], qmap3)
expected = -1.0 * 0.9
T.check(abs(score - expected) < 1e-10, f"-1.0*0.9 = {expected}: got {score:.4f}", f"Expected {expected}, got {score}")

T.summary()

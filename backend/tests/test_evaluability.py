"""
Test: RespondentSession evaluability properties (Phase 1).

Verifies n_meaningful_responses, total_assigned, and is_evaluable on
the session model. DB-independent — uses a stub session whose `answers`
is a plain list of objects with a `response` attribute, mirroring the
SQLAlchemy relationship contract.

Threshold rule (from oponent.md 1.7): is_evaluable requires
n_meaningful_responses >= max(3, ceil(total_assigned / 3)).
For total_assigned == 0: is_evaluable is always False.
"""
from test_helpers import TestRunner

T = TestRunner("evaluability")

from app.models.answer import Answer
from app.models.respondent_session import RespondentSession


def make_session(responses: list[str]) -> RespondentSession:
    """Build a detached session with in-memory Answer rows (no DB commit)."""
    s = RespondentSession()
    s.answers = [
        Answer(session_id=s.id, question_id=f"q{i}", response=r)
        for i, r in enumerate(responses)
    ]
    return s


# ══════════════════════════════════════════════════════════════
T.section("TEST: empty session")
# ══════════════════════════════════════════════════════════════

s0 = make_session([])
T.check(s0.total_assigned == 0, f"total_assigned=0: {s0.total_assigned}", f"Expected 0")
T.check(s0.n_meaningful_responses == 0, f"n_meaningful=0", f"Expected 0")
T.check(s0.is_evaluable is False, "is_evaluable=False (empty)", "Empty must be non-evaluable")


# ══════════════════════════════════════════════════════════════
T.section("TEST: 5 answers, all meaningful (3 yes + 2 no)")
# ══════════════════════════════════════════════════════════════

s1 = make_session(["yes", "yes", "yes", "no", "no"])
T.check(s1.total_assigned == 5, f"total_assigned=5: {s1.total_assigned}", "Expected 5")
T.check(s1.n_meaningful_responses == 5, f"n_meaningful=5", "Expected 5")
# threshold = max(3, ceil(5/3)) = max(3, 2) = 3 → 5 >= 3 → True
T.check(s1.is_evaluable is True, "is_evaluable=True (5 meaningful, threshold=3)", "Should be evaluable")


# ══════════════════════════════════════════════════════════════
T.section("TEST: 5 answers, 2 meaningful (1 yes + 1 no + 3 dk)")
# ══════════════════════════════════════════════════════════════

s2 = make_session(["yes", "no", "dk", "dk", "dk"])
T.check(s2.total_assigned == 5, f"total_assigned=5", "Expected 5")
T.check(s2.n_meaningful_responses == 2, f"n_meaningful=2", "Expected 2")
# threshold = max(3, 2) = 3 → 2 < 3 → False
T.check(s2.is_evaluable is False, "is_evaluable=False (2 < threshold=3)", "Should be non-evaluable")


# ══════════════════════════════════════════════════════════════
T.section("TEST: 15 answers, 5 meaningful (4 yes + 1 no + 10 dk)")
# ══════════════════════════════════════════════════════════════

s3 = make_session(["yes", "yes", "yes", "yes", "no"] + ["dk"] * 10)
T.check(s3.total_assigned == 15, f"total_assigned=15", "Expected 15")
T.check(s3.n_meaningful_responses == 5, f"n_meaningful=5", "Expected 5")
# threshold = max(3, ceil(15/3)) = max(3, 5) = 5 → 5 >= 5 → True
T.check(s3.is_evaluable is True, "is_evaluable=True (5 meaningful, threshold=5)", "Should be evaluable")


# ══════════════════════════════════════════════════════════════
T.section("TEST: 15 answers, 4 meaningful (3 yes + 1 no + 11 dk)")
# ══════════════════════════════════════════════════════════════

s4 = make_session(["yes", "yes", "yes", "no"] + ["dk"] * 11)
T.check(s4.total_assigned == 15, f"total_assigned=15", "Expected 15")
T.check(s4.n_meaningful_responses == 4, f"n_meaningful=4", "Expected 4")
# threshold = max(3, 5) = 5 → 4 < 5 → False
T.check(s4.is_evaluable is False, "is_evaluable=False (4 < threshold=5)", "Should be non-evaluable")


# ══════════════════════════════════════════════════════════════
T.section("TEST: edge — all DK")
# ══════════════════════════════════════════════════════════════

s5 = make_session(["dk"] * 10)
T.check(s5.n_meaningful_responses == 0, "All-DK has 0 meaningful", "Expected 0")
T.check(s5.is_evaluable is False, "All-DK is non-evaluable", "All-DK must be non-evaluable")


# ══════════════════════════════════════════════════════════════
T.section("TEST: edge — minimal evaluable session (3 meaningful out of 3)")
# ══════════════════════════════════════════════════════════════

s6 = make_session(["yes", "no", "yes"])
T.check(s6.n_meaningful_responses == 3, "3 meaningful out of 3", "Expected 3")
# threshold = max(3, ceil(3/3)) = max(3, 1) = 3 → 3 >= 3 → True
T.check(s6.is_evaluable is True, "is_evaluable=True at minimum", "Should be evaluable")


# ══════════════════════════════════════════════════════════════
T.section("TEST: edge — large session, sparse meaningful (10 / 30)")
# ══════════════════════════════════════════════════════════════

s7 = make_session(["yes"] * 10 + ["dk"] * 20)
T.check(s7.total_assigned == 30, "total=30", "Expected 30")
T.check(s7.n_meaningful_responses == 10, "10 meaningful", "Expected 10")
# threshold = max(3, ceil(30/3)) = 10 → 10 >= 10 → True
T.check(s7.is_evaluable is True, "is_evaluable=True at exact threshold", "Should be evaluable")

s8 = make_session(["yes"] * 9 + ["dk"] * 21)
T.check(s8.n_meaningful_responses == 9, "9 meaningful", "Expected 9")
T.check(s8.is_evaluable is False, "is_evaluable=False just below threshold", "Should be non-evaluable")


T.summary()

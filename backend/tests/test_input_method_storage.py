"""
Test: Answer.input_method storage (Phase 1).

Verifies that the new input_method column accepts 'swipe', 'button', and
NULL via the AnswerSubmit schema and the Answer ORM model. DB-independent —
exercises the model and schema layers directly. The actual write path
through submit_answer is exercised by test_irt.py once the backend runs.
"""
import sys
from pydantic import ValidationError

from test_helpers import TestRunner

T = TestRunner("input_method_storage")

from app.models.answer import Answer
from app.schemas.answer import AnswerSubmit, AnswerResponse


# ══════════════════════════════════════════════════════════════
T.section("TEST: Answer model has input_method column")
# ══════════════════════════════════════════════════════════════

cols = {c.name: c for c in Answer.__table__.columns}
T.check("input_method" in cols, "Column input_method exists", "Column input_method missing")
T.check(cols["input_method"].nullable, "input_method is nullable", "input_method should be nullable")


# ══════════════════════════════════════════════════════════════
T.section("TEST: AnswerSubmit accepts input_method values")
# ══════════════════════════════════════════════════════════════

a_swipe = AnswerSubmit(question_id="q1", response="yes", swipe_distance=0.8, swipe_velocity=0.6, input_method="swipe")
T.check(a_swipe.input_method == "swipe", f"swipe accepted: {a_swipe.input_method}", "swipe rejected")

a_button = AnswerSubmit(question_id="q1", response="no", input_method="button")
T.check(a_button.input_method == "button", f"button accepted: {a_button.input_method}", "button rejected")

a_default = AnswerSubmit(question_id="q1", response="dk")
T.check(a_default.input_method is None, f"omitted -> None: {a_default.input_method}", f"Expected None, got {a_default.input_method}")

a_explicit_none = AnswerSubmit(question_id="q1", response="yes", input_method=None)
T.check(a_explicit_none.input_method is None, "Explicit None accepted", "Explicit None rejected")


# ══════════════════════════════════════════════════════════════
T.section("TEST: AnswerSubmit rejects invalid input_method")
# ══════════════════════════════════════════════════════════════

for bad in ("voice", "tap", "click", "", "SWIPE"):
    try:
        AnswerSubmit(question_id="q1", response="yes", input_method=bad)
        T.log_fail(f"Invalid value '{bad}' was accepted")
    except ValidationError:
        T.log_ok(f"Invalid value '{bad}' rejected")


# ══════════════════════════════════════════════════════════════
T.section("TEST: Answer ORM construction with each input_method")
# ══════════════════════════════════════════════════════════════

# In-memory construction only (no commit). Verifies the field is settable.
a1 = Answer(session_id="s1", question_id="q1", response="yes", swipe_distance=0.8, swipe_velocity=0.6, fuzzy_certainty=0.7, input_method="swipe")
T.check(a1.input_method == "swipe", "ORM accepts 'swipe'", "ORM rejects 'swipe'")

a2 = Answer(session_id="s1", question_id="q2", response="no", input_method="button")
T.check(a2.input_method == "button", "ORM accepts 'button'", "ORM rejects 'button'")

a3 = Answer(session_id="s1", question_id="q3", response="dk")
T.check(a3.input_method is None, "ORM defaults to None when omitted", f"Expected None, got {a3.input_method}")


# ══════════════════════════════════════════════════════════════
T.section("TEST: AnswerResponse exposes input_method")
# ══════════════════════════════════════════════════════════════

# Verify AnswerResponse schema includes input_method (for API contract).
fields = AnswerResponse.model_fields
T.check("input_method" in fields, "AnswerResponse exposes input_method", "AnswerResponse missing input_method")


# ══════════════════════════════════════════════════════════════
T.section("TEST: Existing fields untouched")
# ══════════════════════════════════════════════════════════════

# Pre-existing behaviour must not regress.
a = AnswerSubmit(question_id="q1", response="yes", swipe_distance=0.7, swipe_velocity=0.5)
T.check(a.swipe_distance == 0.7, "swipe_distance still works", "swipe_distance broken")
T.check(a.swipe_velocity == 0.5, "swipe_velocity still works", "swipe_velocity broken")
T.check(a.response == "yes", "response still works", "response broken")


T.summary()

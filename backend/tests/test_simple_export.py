"""
Test: simple CSV export (generate_simple_csv) — only item answers.

Owns an in-memory SQLite engine (same pattern as test_dk_scoring.py) with the
minimal subset of tables, seeds one questionnaire with three ordered questions
and two respondents (one fully answered, one with a missing item), then asserts
the stripped-down matrix:

  1. header is exactly session_id + info_* form fields + q1..qN (no behavioural
     or scoring columns).
  2. one row per respondent, ordered by started_at; form values filled per
     respondent (blank when the field was not answered) and guarded by
     _csv_safe against Excel formula injection.
  3. each answer cell is the raw yes/no/dk response, blank for an
     un-administered item.
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from test_helpers import TestRunner

T = TestRunner("simple_export")

from app.database import Base
from app.models.user import User
from app.models.questionnaire import Questionnaire
from app.models.question import Question
from app.models.respondent_session import RespondentSession
from app.models.answer import Answer
from app.models.respondent_field import RespondentFormField
from app.models.respondent_data import RespondentFieldData

from app.services.export_service import generate_simple_csv


engine = create_engine("sqlite:///:memory:", future=True)
Base.metadata.create_all(
    engine,
    tables=[
        User.__table__,
        Questionnaire.__table__,
        Question.__table__,
        RespondentSession.__table__,
        Answer.__table__,
        RespondentFormField.__table__,
        RespondentFieldData.__table__,
    ],
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
db = SessionLocal()

base_time = datetime(2026, 6, 6, 9, 0, 0, tzinfo=timezone.utc)

u = User(id="uS", email="uS@example.com", password_hash="x", full_name="t")
qS = Questionnaire(id="qs", owner_id="uS", title="Simple export", is_adaptive=False)
db.add_all([u, qS])

questions = [
    Question(
        id=f"qs_q{i}", questionnaire_id="qs", text=f"Q{i}", order_index=i,
        score_yes=1.0, score_no=0.0, score_unknown=0.0,
        irt_discrimination=1.0, irt_difficulty=0.0, irt_guessing=0.0,
    )
    for i in range(1, 4)
]
db.add_all(questions)

db.add_all([
    RespondentFormField(id="ff_age", questionnaire_id="qs", field_label="Věk",
                        field_type="number", order_index=1),
    RespondentFormField(id="ff_gender", questionnaire_id="qs", field_label="Pohlaví",
                        field_type="text", order_index=2),
])


def _seed(sid: str, responses: dict[int, str], *, offset: int) -> None:
    """responses maps order_index -> 'yes'/'no'/'dk'. Omitted item = unanswered."""
    db.add(RespondentSession(
        id=sid, questionnaire_id="qs", session_token=sid + "_tok",
        current_theta=0.0, is_completed=True,
        started_at=base_time + timedelta(seconds=offset),
        completed_at=base_time + timedelta(seconds=offset + 50),
    ))
    for order_index, resp in responses.items():
        db.add(Answer(
            session_id=sid, question_id=f"qs_q{order_index}", response=resp,
            input_method="button",
            answered_at=base_time + timedelta(seconds=offset + order_index),
        ))


# S1 (earlier) answers all three; S2 (later) skips q2.
_seed("sS1", {1: "yes", 2: "no", 3: "dk"}, offset=1)
_seed("sS2", {1: "no", 3: "yes"}, offset=10)

# S1 filled both form fields ("=35" also probes the _csv_safe formula guard);
# S2 filled only the age, gender stays blank.
db.add_all([
    RespondentFieldData(session_id="sS1", field_id="ff_age", value="35"),
    RespondentFieldData(session_id="sS1", field_id="ff_gender", value="=žena"),
    RespondentFieldData(session_id="sS2", field_id="ff_age", value="42"),
])
db.commit()


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: generate_simple_csv (item-answer matrix)")
# ──────────────────────────────────────────────────────────────────────

csv_text = generate_simple_csv(db, "qs")
rows = [line.split(";") for line in csv_text.strip().splitlines()]

T.check(rows[0] == ["session_id", "info_Věk", "info_Pohlaví", "q1", "q2", "q3"],
        f"header = session_id;info_Věk;info_Pohlaví;q1;q2;q3: got {rows[0]}",
        f"header wrong: {rows[0]}")

T.check(len(rows) == 3,
        f"header + 2 respondent rows = 3 lines: got {len(rows)}",
        f"expected 3 lines, got {len(rows)}")

# started_at ordering: S1 before S2
T.check(rows[1][0] == "sS1" and rows[2][0] == "sS2",
        "rows ordered by started_at (sS1 then sS2)",
        f"row order wrong: {rows[1][0]}, {rows[2][0]}")

T.check(rows[1][1:3] == ["35", "'=žena"],
        "sS1 form values filled, '=žena' prefixed by _csv_safe apostrophe",
        f"sS1 form values wrong: {rows[1][1:3]}")

T.check(rows[2][1:3] == ["42", ""],
        "sS2 form values = 42 + blank for unanswered gender",
        f"sS2 form values wrong: {rows[2][1:3]}")

T.check(rows[1][3:] == ["yes", "no", "dk"],
        f"sS1 answers = yes;no;dk: got {rows[1][3:]}",
        f"sS1 answers wrong: {rows[1][3:]}")

# sS2 skipped q2 → blank cell, no behavioural columns appended
T.check(rows[2][3:] == ["no", "", "yes"],
        f"sS2 answers = no;(blank);yes: got {rows[2][3:]}",
        f"sS2 answers wrong: {rows[2][3:]}")

T.check(all(len(r) == 6 for r in rows),
        "every row has exactly 6 columns (session_id, 2x info, q1..q3)",
        f"row width inconsistent: {[len(r) for r in rows]}")

import sys
sys.exit(T.summary())

"""
Test: analytics service against the chunked DB-streaming API.

The service operates only on a real SQLAlchemy `Session`, so this test
owns its own in-memory SQLite engine, registers a minimal subset of the
project's tables (users, questionnaires, questions, respondent_sessions,
answers — `RespondentFormField` is intentionally excluded because it
uses `JSONB`, which SQLite cannot create), seeds deterministic data and
exercises every analytic function end-to-end.

Sections:
  1. Descriptive statistics — base, engagement, theta arithmetic
  2. Score distribution histogram
  3. Theta distribution and progression
  4. Swipe behaviour filter (input_method = 'swipe' only)
  5. Engagement correlation (all-button → r == 1.0; with one low-cert
     swipe session → r < 1.0)
  6. Item exposure (counts and rates against seeded pattern)
  7. Evaluability filter (all-DK session excluded from descriptive,
     histograms, correlation; included in item exposure)

Reliability and item-analysis arithmetic are exercised by
`test_reliability.py` and `test_score_computation.py` against pure-
function inputs; this suite focuses on the DB-driven aggregations that
the legacy mock-based suite could no longer reach.
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from test_helpers import TestRunner

T = TestRunner("statistics")

from app.database import Base
from app.models.user import User
from app.models.questionnaire import Questionnaire
from app.models.question import Question
from app.models.respondent_session import RespondentSession
from app.models.answer import Answer

from app.services.analytics_service import (
    _compute_base_score,
    _compute_engagement_score,
    _descriptive_stats,
    _score_distribution,
    _theta_distribution,
    _theta_progression,
    _swipe_behavior,
    _engagement_correlation,
    _item_exposure,
    compute_analytics,
)


# ──────────────────────────────────────────────────────────────────────
# In-memory SQLite engine + minimal schema
# ──────────────────────────────────────────────────────────────────────

engine = create_engine("sqlite:///:memory:", future=True)


# SQLite has no native `stddev_samp`. Production runs against PostgreSQL,
# which provides it; for tests we register an in-process Python aggregate
# with the same semantics so `_swipe_behavior` works unchanged.
class _StdSampAgg:
    def __init__(self):
        self._values: list[float] = []

    def step(self, value):
        if value is not None:
            self._values.append(float(value))

    def finalize(self):
        n = len(self._values)
        if n < 2:
            return None
        m = sum(self._values) / n
        var = sum((v - m) ** 2 for v in self._values) / (n - 1)
        return var ** 0.5


@event.listens_for(engine, "connect")
def _register_sqlite_funcs(dbapi_conn, _record):
    dbapi_conn.create_aggregate("stddev_samp", 1, _StdSampAgg)


Base.metadata.create_all(
    engine,
    tables=[
        User.__table__,
        Questionnaire.__table__,
        Question.__table__,
        RespondentSession.__table__,
        Answer.__table__,
    ],
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
db = SessionLocal()


def _user(uid: str = "u1") -> User:
    return User(id=uid, email=f"{uid}@example.com", password_hash="x", full_name="t")


def _qnaire(qid: str, owner_id: str, title: str = "Test") -> Questionnaire:
    return Questionnaire(id=qid, owner_id=owner_id, title=title)


def _question(qid: str, qnaire_id: str, order: int, *, sy=1.0, sn=0.0, sd=0.0,
              a=1.0, b=0.0, c=0.0) -> Question:
    return Question(
        id=qid, questionnaire_id=qnaire_id, text=f"Q{order}",
        order_index=order, score_yes=sy, score_no=sn, score_unknown=sd,
        irt_discrimination=a, irt_difficulty=b, irt_guessing=c,
    )


def _session(sid: str, qnaire_id: str, *, theta=0.0, completed=True,
             started: datetime | None = None) -> RespondentSession:
    return RespondentSession(
        id=sid, questionnaire_id=qnaire_id, session_token=sid + "_tok",
        current_theta=theta, is_completed=completed,
        started_at=started or datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc) if completed else None,
    )


def _answer(sid: str, qid: str, response: str, *, certainty=None,
            distance=None, velocity=None, input_method=None,
            theta_after=None, answered_at: datetime | None = None) -> Answer:
    return Answer(
        session_id=sid, question_id=qid, response=response,
        fuzzy_certainty=certainty, swipe_distance=distance,
        swipe_velocity=velocity, input_method=input_method,
        theta_after=theta_after,
        answered_at=answered_at or datetime.now(timezone.utc),
    )


# ──────────────────────────────────────────────────────────────────────
# Seed: scenario A — main population
#   Questionnaire QA, 5 questions (binary scoring 1/0/0), 7 sessions:
#     SA1: 5 yes  swipe cert=1.0  → evaluable, base=5, eng=5
#     SA2: 5 yes  swipe cert=0.5  → evaluable, base=5, eng=2.5
#     SA3: 5 no   button null    → evaluable, base=0, eng=0
#     SA4: 5 yes  button null    → evaluable, base=5, eng=5
#     SA5: 5 dk   button null    → NOT evaluable (n_meaningful=0)
#     SA6: 3 yes + 2 no swipe cert=0.8 → evaluable (3 ≥ 3), base=3, eng=2.4
#     SA7: 2 yes incomplete swipe   → not completed (excluded from
#                                      compute_analytics base population)
# ──────────────────────────────────────────────────────────────────────

u = _user("uA")
qA = _qnaire("qa", "uA", title="Scenario A")
db.add_all([u, qA])

qa_questions = [_question(f"qa_q{i}", "qa", order=i) for i in range(1, 6)]
db.add_all(qa_questions)

base_time = datetime(2026, 5, 5, 12, 0, 0, tzinfo=timezone.utc)


def _seed_session(sid: str, theta: float, responses: list[tuple[str, float | None, str | None]],
                  completed: bool = True, idx_offset: int = 0) -> None:
    """responses = list of (response, fuzzy_certainty, input_method)."""
    db.add(_session(sid, "qa", theta=theta, completed=completed,
                    started=base_time + timedelta(seconds=idx_offset)))
    for i, (resp, cert, inp) in enumerate(responses):
        db.add(_answer(
            sid, f"qa_q{i + 1}", resp,
            certainty=cert,
            input_method=inp,
            distance=0.8 if inp == "swipe" else None,
            velocity=0.6 if inp == "swipe" else None,
            theta_after=theta + (i + 1) * 0.05,
            answered_at=base_time + timedelta(seconds=idx_offset * 100 + i),
        ))


_seed_session("sA1", theta=1.5, idx_offset=1, responses=[("yes", 1.0, "swipe")] * 5)
_seed_session("sA2", theta=1.0, idx_offset=2, responses=[("yes", 0.5, "swipe")] * 5)
_seed_session("sA3", theta=-1.5, idx_offset=3, responses=[("no", None, "button")] * 5)
_seed_session("sA4", theta=1.5, idx_offset=4, responses=[("yes", None, "button")] * 5)
_seed_session("sA5", theta=0.0, idx_offset=5, responses=[("dk", None, "button")] * 5)
_seed_session(
    "sA6", theta=0.5, idx_offset=6,
    responses=[("yes", 0.8, "swipe")] * 3 + [("no", 0.8, "swipe")] * 2,
)
_seed_session("sA7", theta=0.3, idx_offset=7, completed=False,
              responses=[("yes", 0.7, "swipe")] * 2)
db.commit()


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: per-call score primitives")
# ──────────────────────────────────────────────────────────────────────

q_map = {q.id: q for q in qa_questions}
sA1_answers = db.query(Answer).filter(Answer.session_id == "sA1").all()
sA2_answers = db.query(Answer).filter(Answer.session_id == "sA2").all()

T.check(_compute_base_score(sA1_answers, q_map) == 5.0,
        "sA1 base = 5.0 (5 yes, score_yes=1)", "Wrong base for sA1")
T.check(_compute_engagement_score(sA1_answers, q_map) == 5.0,
        "sA1 engagement = 5.0 (cert=1.0 throughout)", "Wrong engagement for sA1")
T.check(_compute_base_score(sA2_answers, q_map) == 5.0,
        "sA2 base = 5.0 (cert irrelevant for base)", "sA2 base contaminated by certainty")
T.check(abs(_compute_engagement_score(sA2_answers, q_map) - 2.5) < 1e-9,
        "sA2 engagement = 2.5 (5 × 0.5)", "Wrong engagement for sA2")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: descriptive statistics arithmetic")
# ──────────────────────────────────────────────────────────────────────

desc = _descriptive_stats(db, "qa", q_map)

T.check(desc["n"] == 5, f"n = 5 (sA5 all-DK excluded, sA7 incomplete excluded), got {desc['n']}",
        f"Expected 5 evaluable sessions, got {desc['n']}")

# bases: [5, 5, 0, 5, 3]; engagement: [5, 2.5, 0, 5, 2.4]; thetas: [1.5, 1.0, -1.5, 1.5, 0.5]
expected_base_mean = (5 + 5 + 0 + 5 + 3) / 5
expected_eng_mean = (5 + 2.5 + 0 + 5 + 2.4) / 5
expected_theta_mean = (1.5 + 1.0 + -1.5 + 1.5 + 0.5) / 5

T.check(abs(desc["score"]["mean"] - expected_base_mean) < 1e-9,
        f"base mean = {expected_base_mean}: got {desc['score']['mean']:.4f}",
        f"Expected {expected_base_mean}, got {desc['score']['mean']}")
T.check(abs(desc["engagement_score"]["mean"] - expected_eng_mean) < 1e-9,
        f"engagement mean = {expected_eng_mean}: got {desc['engagement_score']['mean']:.4f}",
        f"Expected {expected_eng_mean}, got {desc['engagement_score']['mean']}")
T.check(abs(desc["theta"]["mean"] - expected_theta_mean) < 1e-9,
        f"theta mean = {expected_theta_mean}: got {desc['theta']['mean']:.4f}",
        f"Expected {expected_theta_mean}, got {desc['theta']['mean']}")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: score distribution histogram")
# ──────────────────────────────────────────────────────────────────────

dist = _score_distribution(db, "qa", q_map)
T.check(len(dist) > 0, f"Histogram non-empty ({len(dist)} bins)", "Empty histogram")

bin_count_sum = sum(b["count"] for b in dist)
T.check(bin_count_sum == 5,
        f"Σcount = 5 evaluable sessions, got {bin_count_sum}",
        f"Expected 5 (evaluable only, all-DK and incomplete excluded), got {bin_count_sum}")

contiguous = all(
    abs(dist[i]["bin_start"] - dist[i - 1]["bin_end"]) < 1e-9
    for i in range(1, len(dist))
)
T.check(contiguous, "All histogram bins contiguous", "Gap between adjacent bins")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: theta distribution and progression")
# ──────────────────────────────────────────────────────────────────────

theta_dist = _theta_distribution(db, "qa")
T.check(len(theta_dist) > 0, f"Theta histogram non-empty ({len(theta_dist)} bins)", "Empty")
theta_sum = sum(b["count"] for b in theta_dist)
T.check(theta_sum == 5,
        f"theta histogram count sum = 5, got {theta_sum}",
        f"Expected 5 (evaluable), got {theta_sum}")

prog = _theta_progression(db, "qa")
T.check(len(prog) >= 5, f"Progression has ≥5 steps, got {len(prog)}",
        f"Expected ≥5 (one per item), got {len(prog)}")
T.check(prog[-1]["mean_theta"] > prog[0]["mean_theta"],
        f"Mean θ rises across steps ({prog[0]['mean_theta']:.3f} → {prog[-1]['mean_theta']:.3f}) — seeded theta_after is monotone increasing",
        "Mean theta did not increase as expected")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: swipe behaviour filter (input_method = 'swipe')")
# ──────────────────────────────────────────────────────────────────────

swipe = _swipe_behavior(db, "qa")

# Swipe rows in scenario A across completed sessions: sA1 (5) + sA2 (5) + sA6 (5) = 15.
# sA7 is incomplete and contributes 2 swipe rows; the function does NOT filter on
# is_completed (it joins to RespondentSession only for the questionnaire scope), so
# the expected count is 15 + 2 = 17.
T.check(swipe["total_answers"] == 17,
        f"swipe total = 17 (sA1+sA2+sA6 completed + sA7 incomplete), got {swipe['total_answers']}",
        f"Expected 17, got {swipe['total_answers']}")

# Mean distance across all swipe rows is 0.8 by construction.
T.check(abs(swipe["overall"]["avg_distance"] - 0.8) < 0.01,
        f"swipe avg_distance ≈ 0.8 (constant per seed): got {swipe['overall']['avg_distance']}",
        f"Expected 0.8, got {swipe['overall']['avg_distance']}")

# DK rows in scenario A all came from button input (sA5) — they must be excluded.
T.check(swipe["by_response"]["dk"]["count"] == 0,
        "swipe by-response DK count = 0 (sA5 was button)",
        f"DK swipe rows leaked into aggregation: {swipe['by_response']['dk']['count']}")

# Yes swipe count: sA1(5) + sA2(5) + sA6(3) + sA7(2) = 15
T.check(swipe["by_response"]["yes"]["count"] == 15,
        f"swipe by-response YES count = 15: got {swipe['by_response']['yes']['count']}",
        f"Expected 15, got {swipe['by_response']['yes']['count']}")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: engagement correlation — all-button population")
# ──────────────────────────────────────────────────────────────────────

# Build a separate questionnaire (qB) where every answer is button
# (fuzzy_certainty NULL → engagement_score == base_score for every session).
# Vary base across sessions so std > 0; r must be exactly 1.0.

uB = _user("uB")
qB = _qnaire("qb", "uB", title="Scenario B all-button")
db.add_all([uB, qB])
qb_questions = [_question(f"qb_q{i}", "qb", order=i) for i in range(1, 6)]
db.add_all(qb_questions)

# 5 sessions, each with a different yes/no mix → varying base
profiles = [
    ("sB1", [("yes", None, "button")] * 5),                                    # base=5
    ("sB2", [("yes", None, "button")] * 4 + [("no", None, "button")] * 1),    # base=4
    ("sB3", [("yes", None, "button")] * 3 + [("no", None, "button")] * 2),    # base=3
    ("sB4", [("yes", None, "button")] * 2 + [("no", None, "button")] * 3),    # base=2
    ("sB5", [("yes", None, "button")] * 1 + [("no", None, "button")] * 4),    # base=1
]
for off, (sid, resp_list) in enumerate(profiles):
    db.add(_session(sid, "qb", theta=0.0, completed=True,
                    started=base_time + timedelta(seconds=off)))
    for j, (resp, cert, inp) in enumerate(resp_list):
        db.add(_answer(sid, f"qb_q{j + 1}", resp, certainty=cert,
                       input_method=inp,
                       answered_at=base_time + timedelta(seconds=off * 100 + j)))
db.commit()

qb_map = {q.id: q for q in qb_questions}
ec_btn = _engagement_correlation(db, "qb", qb_map)

T.check(ec_btn is not None and ec_btn.get("pearson_r") is not None,
        f"engagement_correlation returned a numeric r: {ec_btn}",
        f"Expected numeric r, got {ec_btn}")
T.check(abs(ec_btn["pearson_r"] - 1.0) < 1e-6,
        f"pearson_r == 1.0 (engagement = base by construction): got {ec_btn['pearson_r']}",
        f"Expected 1.0, got {ec_btn['pearson_r']}")
T.check(ec_btn["n"] == 5, f"n = 5 (all evaluable), got {ec_btn['n']}",
        f"Expected n=5, got {ec_btn['n']}")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: engagement correlation — one low-cert swipe drops r below 1.0")
# ──────────────────────────────────────────────────────────────────────

# Add a 6th session with an aggressive low-certainty swipe yes pattern;
# its engagement falls well below its base. r must drop strictly below 1.0.
db.add(_session("sB6", "qb", theta=0.0, completed=True,
                started=base_time + timedelta(seconds=200)))
for j in range(5):
    db.add(_answer("sB6", f"qb_q{j + 1}", "yes",
                   certainty=0.1, distance=0.3, velocity=0.2,
                   input_method="swipe",
                   answered_at=base_time + timedelta(seconds=200 + j)))
db.commit()

ec_mixed = _engagement_correlation(db, "qb", qb_map)
T.check(ec_mixed is not None and ec_mixed.get("pearson_r") is not None,
        f"engagement_correlation still numeric after mixing: {ec_mixed}",
        f"Got {ec_mixed}")
T.check(ec_mixed["pearson_r"] < 1.0,
        f"pearson_r < 1.0 after low-cert session injected: got {ec_mixed['pearson_r']}",
        f"Expected r < 1.0, got {ec_mixed['pearson_r']}")
T.check(ec_mixed["n"] == 6, f"n = 6 after injection, got {ec_mixed['n']}",
        f"Expected n=6, got {ec_mixed['n']}")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: item exposure (counts and rates)")
# ──────────────────────────────────────────────────────────────────────

exposure = _item_exposure(db, "qa", qa_questions)

# Scenario A completed sessions: sA1, sA2, sA3, sA4, sA5, sA6 = 6.
# Each of those answered all 5 items (sA6 has 3 yes + 2 no covering all 5
# question slots), so each item should have count = 6 and rate = 1.0.
T.check(len(exposure) == 5,
        f"Exposure list has 5 items (one per question), got {len(exposure)}",
        f"Expected 5, got {len(exposure)}")
T.check(all(item["count"] == 6 for item in exposure),
        f"Every item answered by all 6 completed sessions: counts {[i['count'] for i in exposure]}",
        f"Got counts {[i['count'] for i in exposure]}")
T.check(all(abs(item["rate"] - 1.0) < 1e-9 for item in exposure),
        "Every item rate = 1.0 (saturating exposure for fixed-length design)",
        f"Got rates {[i['rate'] for i in exposure]}")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: evaluability filter")
# ──────────────────────────────────────────────────────────────────────

# sA5 (all-DK) has n_meaningful = 0 → not evaluable. It must be:
#   - absent from descriptive.n
#   - absent from score_distribution count sum
#   - absent from theta_distribution count sum
#   - absent from engagement_correlation n
# but PRESENT in item_exposure (selection happened regardless).

T.check(desc["n"] == 5, "descriptive.n excludes all-DK session", "all-DK leaked into descriptive")
T.check(bin_count_sum == 5, "score_distribution Σcount excludes all-DK", "all-DK leaked")
T.check(theta_sum == 5, "theta_distribution Σcount excludes all-DK", "all-DK leaked")

ec_qa = _engagement_correlation(db, "qa", q_map)
T.check(ec_qa is not None and ec_qa["n"] == 5,
        f"engagement_correlation n = 5 (all-DK excluded): got {ec_qa}",
        f"Expected n=5, got {ec_qa}")

T.check(all(item["count"] == 6 for item in exposure),
        "item_exposure counts include all-DK session (selection-level metric)",
        "item_exposure dropped all-DK rows")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: end-to-end compute_analytics shape")
# ──────────────────────────────────────────────────────────────────────

result = compute_analytics(db, "qa")

T.check("descriptive" in result and "engagement_score" in result["descriptive"],
        "descriptive.engagement_score present",
        "Missing engagement_score block in descriptive")
T.check("engagement_correlation" in result,
        "Top-level engagement_correlation present",
        "Missing top-level engagement_correlation key")
T.check("item_exposure" in result["irt_analysis"],
        "irt_analysis.item_exposure present",
        "Missing item_exposure under irt_analysis")
T.check(result["reliability"] is not None and "alpha" in result["reliability"],
        f"reliability.alpha computed (α={result['reliability'].get('alpha')})",
        "reliability missing")


T.summary()
db.close()

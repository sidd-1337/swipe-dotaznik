"""
Test: per-questionnaire dk_scoring switch (credit vs missing).

Owns an in-memory SQLite engine (same pattern as test_statistics.py) with a
minimal subset of the project's tables, seeds one non-adaptive questionnaire
with sessions that mix yes/no/dk, then runs compute_analytics twice over the
same physical sessions — once with dk_scoring='credit' (default) and once with
'missing' — and asserts:

  1. base score (descriptive mean) differs: under 'credit' DK adds
     score_unknown; under 'missing' DK is dropped.
  2. Cronbach's alpha differs between the two modes.
  3. a DK-dominated session (>50 % DK) is evaluable yet dropped from the
     'missing' descriptive/reliability population.
  4. 'credit' reproduces the hand-computed complete-data values (the default
     keeps existing behaviour).

Plus pure-function checks of the primitives (_compute_base_score,
_point_biserial, _is_dk_dominated).
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from test_helpers import TestRunner

T = TestRunner("dk_scoring")

from app.database import Base
from app.models.user import User
from app.models.questionnaire import Questionnaire
from app.models.question import Question
from app.models.respondent_session import RespondentSession
from app.models.answer import Answer

from app.services.analytics_service import (
    _compute_base_score,
    _is_dk_dominated,
    _point_biserial,
    compute_analytics,
)


# ──────────────────────────────────────────────────────────────────────
# In-memory SQLite engine + minimal schema (stddev_samp shim for _swipe_behavior)
# ──────────────────────────────────────────────────────────────────────

engine = create_engine("sqlite:///:memory:", future=True)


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

N_ITEMS = 12  # evaluability threshold = max(3, ceil(12/3)) = 4 meaningful; >50 % DK = >6 DK
SU = 0.5      # DK credit per item

base_time = datetime(2026, 5, 5, 12, 0, 0, tzinfo=timezone.utc)

u = User(id="uD", email="uD@example.com", password_hash="x", full_name="t")
qD = Questionnaire(id="qd", owner_id="uD", title="DK scoring", is_adaptive=False)
db.add_all([u, qD])

questions = [
    Question(
        id=f"qd_q{i}", questionnaire_id="qd", text=f"Q{i}", order_index=i,
        score_yes=1.0, score_no=0.0, score_unknown=SU,
        irt_discrimination=1.0, irt_difficulty=0.0, irt_guessing=0.0,
    )
    for i in range(1, N_ITEMS + 1)
]
db.add_all(questions)
q_map = {q.id: q for q in questions}


def _seed(sid: str, responses: list[str], *, completed: bool = True, offset: int = 0) -> None:
    """responses = list of 'yes'/'no'/'dk', one per item in order."""
    db.add(RespondentSession(
        id=sid, questionnaire_id="qd", session_token=sid + "_tok",
        current_theta=0.0, is_completed=completed,
        started_at=base_time + timedelta(seconds=offset),
        completed_at=datetime.now(timezone.utc) if completed else None,
    ))
    for i, resp in enumerate(responses):
        db.add(Answer(
            session_id=sid, question_id=f"qd_q{i + 1}", response=resp,
            input_method="button",
            answered_at=base_time + timedelta(seconds=offset * 100 + i),
        ))


def _resp(n_yes: int, n_no: int, n_dk: int) -> list[str]:
    out = ["yes"] * n_yes + ["no"] * n_no + ["dk"] * n_dk
    assert len(out) == N_ITEMS, out
    return out


# D1..D6 evaluable; D7 not evaluable (2 meaningful < 4). D5 is DK-dominated (7 DK).
_seed("dD1", _resp(12, 0, 0), offset=1)
_seed("dD2", _resp(0, 12, 0), offset=2)
_seed("dD3", _resp(8, 0, 4), offset=3)
_seed("dD4", _resp(6, 0, 6), offset=4)
_seed("dD5", _resp(5, 0, 7), offset=5)   # 7/12 DK > 50 % → dropped under 'missing'
_seed("dD6", _resp(0, 10, 2), offset=6)
_seed("dD7", _resp(2, 0, 10), offset=7)  # 2 meaningful < 4 → not evaluable (both modes)
db.commit()


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: primitives (_compute_base_score, _is_dk_dominated, _point_biserial)")
# ──────────────────────────────────────────────────────────────────────

d3 = db.query(Answer).filter(Answer.session_id == "dD3").all()
T.check(_compute_base_score(d3, q_map) == 10.0,
        f"credit base(dD3) = 8·1 + 4·0.5 = 10.0: got {_compute_base_score(d3, q_map)}",
        "credit base wrong")
T.check(_compute_base_score(d3, q_map, exclude_dk=True) == 8.0,
        f"missing base(dD3) = 8·1 (DK dropped) = 8.0: got {_compute_base_score(d3, q_map, exclude_dk=True)}",
        "missing base wrong")

d5 = db.query(Answer).filter(Answer.session_id == "dD5").all()
d4 = db.query(Answer).filter(Answer.session_id == "dD4").all()
T.check(_is_dk_dominated(d5) is True, "dD5 (7/12 DK) is DK-dominated", "dD5 should be dominated")
T.check(_is_dk_dominated(d4) is False, "dD4 (6/12 DK, exactly 50 %) is NOT dominated", "dD4 should not be dominated")
T.check(_is_dk_dominated(d3) is False, "dD3 (4/12 DK) is NOT dominated", "dD3 should not be dominated")
T.check(_is_dk_dominated([]) is False, "empty → not dominated", "empty wrong")

# point-biserial: DK rows dropped under exclude_dk changes the correlation input
class _Row:
    def __init__(self, sid, response):
        self.session_id = sid
        self.response = response

q_pb = questions[0]
rows = [_Row("s1", "yes"), _Row("s2", "no"), _Row("s3", "dk"), _Row("s4", "yes"), _Row("s5", "no")]
scores = {"s1": 9.0, "s2": 3.0, "s3": 6.0, "s4": 8.0, "s5": 2.0}
pb_credit = _point_biserial(q_pb, rows, scores)
pb_missing = _point_biserial(q_pb, rows, scores, exclude_dk=True)
T.check(pb_credit != pb_missing,
        f"point-biserial differs when DK row dropped: credit={pb_credit:.4f} vs missing={pb_missing:.4f}",
        "point-biserial should change when DK dropped")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: compute_analytics credit vs missing (same sessions)")
# ──────────────────────────────────────────────────────────────────────

qD.dk_scoring = "credit"
db.commit()
a_credit = compute_analytics(db, "qd")

qD.dk_scoring = "missing"
db.commit()
a_missing = compute_analytics(db, "qd")

dc = a_credit["descriptive"]
dm = a_missing["descriptive"]

# credit: D1..D6 evaluable (D7 excluded), n=6, mean = (12+0+10+9+8.5+1)/6 = 6.75
T.check(dc["n"] == 6, f"credit n = 6 evaluable sessions: got {dc['n']}", f"expected 6, got {dc['n']}")
T.check(abs(dc["score"]["mean"] - 6.75) < 1e-9,
        f"credit mean base = 6.75: got {dc['score']['mean']:.4f}", f"expected 6.75, got {dc['score']['mean']}")

# missing: D5 (>50 % DK) dropped → n=5, mean = (12+0+8+6+0)/5 = 5.2
T.check(dm["n"] == 5, f"missing n = 5 (DK-dominated dD5 dropped): got {dm['n']}", f"expected 5, got {dm['n']}")
T.check(abs(dm["score"]["mean"] - 5.2) < 1e-9,
        f"missing mean base = 5.2: got {dm['score']['mean']:.4f}", f"expected 5.2, got {dm['score']['mean']}")

T.check(dc["score"]["mean"] != dm["score"]["mean"],
        "base score differs between credit and missing", "base score should differ")

rc = a_credit["reliability"]
rm = a_missing["reliability"]
T.check(rc is not None and rm is not None and rc["method"] == "classical" == rm["method"],
        f"both classical reliability: credit={rc and rc['method']}, missing={rm and rm['method']}",
        "expected classical reliability")
T.check(rc["alpha"] is not None and rm["alpha"] is not None and rc["alpha"] != rm["alpha"],
        f"alpha differs: credit α={rc['alpha']} vs missing α={rm['alpha']}",
        "alpha should differ between credit and missing")


# ──────────────────────────────────────────────────────────────────────
T.section("TEST: default credit is the baseline (DK credited, nothing dropped)")
# ──────────────────────────────────────────────────────────────────────

# Re-confirm default questionnaire (no dk_scoring set) behaves as credit.
qX = Questionnaire(id="qx", owner_id="uD", title="default", is_adaptive=False)
db.add(qX)
db.commit()
T.check(qX.dk_scoring == "credit", f"default dk_scoring == 'credit': got {qX.dk_scoring}", "default should be credit")

T.summary()

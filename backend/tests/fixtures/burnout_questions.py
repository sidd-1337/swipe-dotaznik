"""Frozen copy of the burnout demo questionnaire IRT parameters.

Manually mirrored from `backend/seed_demo.py` at commit `cf355f5`. The
golden TIF/ICC snapshot in `tests/fixtures/golden_tif_icc.json` is
generated from this fixture; the snapshot test in
`test_tif_icc_snapshot.py` verifies the analytics output against it.

If `seed_demo.py` changes the burnout parameters, this fixture must be
re-synchronised by hand and the snapshot regenerated:

    python scripts/generate_tif_icc_fixture.py

Auto-derivation from `seed_demo.py` is intentionally avoided so the
snapshot test does not depend on the seed module's import side effects
(DB engine import, env-driven configuration). The fixture is the
authoritative input for the regression guard; `seed_demo.py` is the
authoritative source for the running database.
"""


class _Q:
    def __init__(self, qid: str, order: int, a: float, b: float, c: float):
        self.id = qid
        self.text = f"Q{order}"
        self.order_index = order
        self.irt_discrimination = a
        self.irt_difficulty = b
        self.irt_guessing = c


BURNOUT_QUESTIONS = [
    _Q("burnout-01", 1, a=1.5, b=-0.5, c=0.05),
    _Q("burnout-02", 2, a=1.8, b=0.0, c=0.05),
    _Q("burnout-03", 3, a=1.6, b=0.3, c=0.05),
    _Q("burnout-04", 4, a=1.4, b=-0.2, c=0.05),
    _Q("burnout-05", 5, a=1.7, b=0.5, c=0.05),
    _Q("burnout-06", 6, a=2.0, b=0.8, c=0.05),
    _Q("burnout-07", 7, a=1.9, b=1.0, c=0.05),
    _Q("burnout-08", 8, a=1.6, b=0.4, c=0.05),
    _Q("burnout-09", 9, a=1.5, b=0.1, c=0.05),
    _Q("burnout-10", 10, a=1.8, b=0.6, c=0.05),
    _Q("burnout-11", 11, a=2.0, b=1.2, c=0.05),
    _Q("burnout-12", 12, a=1.5, b=0.7, c=0.05),
    _Q("burnout-13", 13, a=1.9, b=1.0, c=0.05),
    _Q("burnout-14", 14, a=1.4, b=0.0, c=0.05),
    _Q("burnout-15", 15, a=1.6, b=0.3, c=0.05),
    _Q("burnout-16", 16, a=1.5, b=0.5, c=0.05),
    _Q("burnout-17", 17, a=1.8, b=0.9, c=0.05),
    _Q("burnout-18", 18, a=1.7, b=0.7, c=0.05),
    _Q("burnout-19", 19, a=1.5, b=0.6, c=0.05),
    _Q("burnout-20", 20, a=1.3, b=-0.3, c=0.05),
    _Q("burnout-21", 21, a=1.4, b=-0.1, c=0.05),
    _Q("burnout-22", 22, a=1.3, b=0.2, c=0.05),
    _Q("burnout-23", 23, a=1.6, b=0.4, c=0.05),
    _Q("burnout-24", 24, a=1.5, b=0.3, c=0.05),
    _Q("burnout-25", 25, a=1.5, b=0.5, c=0.05),
]

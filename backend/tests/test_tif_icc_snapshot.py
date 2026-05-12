"""
Snapshot test for TIF/ICC analytics.

Locks the current output of `_irt_analysis` for the pinned burnout
questionnaire (tests/fixtures/burnout_questions.py) against the JSON
fixture (tests/fixtures/golden_tif_icc.json). Any unintended change
in `_irt_analysis`, `probability_3pl`, or `fisher_information` will
break this test on 4-decimal precision.

DB-independent and deterministic — uses the pinned question params,
not a live DB load. If the fixture needs to be regenerated (e.g. the
burnout params change deliberately), run:
    python scripts/generate_tif_icc_fixture.py
"""
import json
import os
import sys

from test_helpers import TestRunner

T = TestRunner("tif_icc_snapshot")

from app.services.analytics_service import _irt_analysis
from tests.fixtures.burnout_questions import BURNOUT_QUESTIONS


FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "golden_tif_icc.json")
TOLERANCE = 1e-4


# ══════════════════════════════════════════════════════════════
T.section("TEST: GOLDEN FIXTURE LOADS")
# ══════════════════════════════════════════════════════════════

if not os.path.exists(FIXTURE_PATH):
    T.log_fail(f"Golden fixture missing: {FIXTURE_PATH} — run scripts/generate_tif_icc_fixture.py")
    T.summary()
    sys.exit(1)

with open(FIXTURE_PATH, "r", encoding="utf-8") as f:
    golden = json.load(f)

T.log_ok(f"Loaded golden fixture: {os.path.basename(FIXTURE_PATH)} (n_items={golden['n_items']})")
T.check(
    golden["n_items"] == len(BURNOUT_QUESTIONS),
    f"Fixture n_items ({golden['n_items']}) matches BURNOUT_QUESTIONS ({len(BURNOUT_QUESTIONS)})",
    f"Mismatch: fixture={golden['n_items']}, burnout={len(BURNOUT_QUESTIONS)} — regenerate fixture",
)


# ══════════════════════════════════════════════════════════════
T.section("TEST: COMPUTE CURRENT TIF/ICC")
# ══════════════════════════════════════════════════════════════

result = _irt_analysis(BURNOUT_QUESTIONS)

T.check(
    len(result["theta_range"]) == len(golden["theta_range"]),
    f"theta_range length matches: {len(result['theta_range'])}",
    f"theta_range length differs: actual={len(result['theta_range'])}, golden={len(golden['theta_range'])}",
)

T.check(
    len(result["icc_curves"]) == len(golden["icc"]),
    f"ICC curves count matches: {len(result['icc_curves'])}",
    f"ICC curves count differs: actual={len(result['icc_curves'])}, golden={len(golden['icc'])}",
)


# ══════════════════════════════════════════════════════════════
T.section("TEST: theta_range matches exactly")
# ══════════════════════════════════════════════════════════════

theta_mismatches = [
    (i, a, g)
    for i, (a, g) in enumerate(zip(result["theta_range"], golden["theta_range"]))
    if abs(a - g) > 1e-6
]
T.check(
    not theta_mismatches,
    f"All {len(result['theta_range'])} theta points match",
    f"theta_range mismatch at indices {[m[0] for m in theta_mismatches[:3]]}: e.g. {theta_mismatches[:1]}",
)


# ══════════════════════════════════════════════════════════════
T.section("TEST: TIF values match golden (tol=1e-4)")
# ══════════════════════════════════════════════════════════════

tif_mismatches = [
    (i, a, g)
    for i, (a, g) in enumerate(zip(result["test_information"], golden["test_information"]))
    if abs(a - g) > TOLERANCE
]
if tif_mismatches:
    first = tif_mismatches[0]
    T.log_fail(
        f"TIF mismatch at {len(tif_mismatches)} indices, first at i={first[0]} "
        f"(theta={result['theta_range'][first[0]]}): actual={first[1]:.6f}, golden={first[2]:.6f}, "
        f"delta={abs(first[1] - first[2]):.6f}"
    )
else:
    T.log_ok(f"All {len(result['test_information'])} TIF points within tol={TOLERANCE}")


# ══════════════════════════════════════════════════════════════
T.section("TEST: SE values match golden (tol=1e-4)")
# ══════════════════════════════════════════════════════════════

se_mismatches = [
    (i, a, g)
    for i, (a, g) in enumerate(zip(result["standard_error"], golden["standard_error"]))
    if abs(a - g) > TOLERANCE
]
if se_mismatches:
    first = se_mismatches[0]
    T.log_fail(
        f"SE mismatch at {len(se_mismatches)} indices, first at i={first[0]} "
        f"(theta={result['theta_range'][first[0]]}): actual={first[1]:.6f}, golden={first[2]:.6f}"
    )
else:
    T.log_ok(f"All {len(result['standard_error'])} SE points within tol={TOLERANCE}")


# ══════════════════════════════════════════════════════════════
T.section("TEST: ICC curves match golden (tol=1e-4)")
# ══════════════════════════════════════════════════════════════

golden_by_id = {c["question_id"]: c for c in golden["icc"]}
total_icc_mismatches = 0
broken_curves = []

for actual_curve in result["icc_curves"]:
    qid = actual_curve["question_id"]
    g_curve = golden_by_id.get(qid)
    if g_curve is None:
        T.log_fail(f"Question {qid} present in actual but missing from golden")
        continue

    diffs = [
        abs(a - g)
        for a, g in zip(actual_curve["probabilities"], g_curve["probabilities"])
    ]
    n_bad = sum(1 for d in diffs if d > TOLERANCE)
    if n_bad > 0:
        total_icc_mismatches += n_bad
        broken_curves.append((qid, n_bad, max(diffs)))

if broken_curves:
    T.log_fail(
        f"ICC mismatch in {len(broken_curves)} curves "
        f"(total {total_icc_mismatches} points), e.g. {broken_curves[0]}"
    )
else:
    T.log_ok(
        f"All {len(result['icc_curves'])} ICC curves × {len(result['theta_range'])} points within tol={TOLERANCE}"
    )


T.summary()

"""
Comprehensive IRT adaptive algorithm test suite.

Tests:
1. Theta estimation changes correctly with yes/no/mixed responses
2. Adaptive question selection picks most informative items
3. Different respondent profiles get different question sequences
4. Fuzzy certainty integrates with swipe data
5. Edge cases (all yes, all no, all unknown)
6. Unit tests for IRT probability, information, theta estimation
7. Unit tests for fuzzy certainty
"""

import os
import sys
os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8")

import requests
import json

BASE = "http://127.0.0.1:8000/api/v1"
PASS = 0
FAIL = 0
TEST_LOG = []  # For export to text file


def log_ok(msg):
    global PASS
    PASS += 1
    print(f"  [PASS] {msg}")
    TEST_LOG.append(f"  [PASS] {msg}")


def log_fail(msg):
    global FAIL
    FAIL += 1
    print(f"  [FAIL] {msg}")
    TEST_LOG.append(f"  [FAIL] {msg}")


def check(condition, pass_msg, fail_msg):
    if condition:
        log_ok(pass_msg)
    else:
        log_fail(fail_msg)


def section(title):
    line = "=" * 70
    print(f"\n{line}")
    print(title)
    print(line)
    TEST_LOG.append(f"\n{line}")
    TEST_LOG.append(title)
    TEST_LOG.append(line)


def subsection(title):
    line = "-" * 60
    print(f"\n{line}")
    print(f"  {title}")
    print(line)
    TEST_LOG.append(f"\n{line}")
    TEST_LOG.append(f"  {title}")
    TEST_LOG.append(line)


# Setup
section("IRT ADAPTIVE ALGORITHM - COMPREHENSIVE TEST SUITE")

r = requests.post(f"{BASE}/auth/login", json={
    "email": "admin@swipedotaznik.cz",
    "password": "admin123"
})
assert r.status_code == 200, f"Login failed: {r.text}"
token = r.json()["access_token"]
h = {"Authorization": f"Bearer {token}"}

qs = requests.get(f"{BASE}/questionnaires", headers=h).json()
q = next(q for q in qs if "Burnout" in q["title"])
qid = q["id"]
share_token = q["share_token"]
print(f"Questionnaire: {q['title']}")
print(f"Questions in pool: {q['question_count']}, Adaptive max: 15")
TEST_LOG.append(f"Questionnaire: {q['title']}")
TEST_LOG.append(f"Questions in pool: {q['question_count']}, Adaptive max: 15")

all_questions = requests.get(f"{BASE}/questionnaires/{qid}/questions", headers=h).json()
q_by_id = {q["id"]: q for q in all_questions}


def simulate_respondent(label, answer_strategy, swipe_dist=0.7, swipe_vel=0.5):
    subsection(f"Respondent: {label}")

    r = requests.post(f"{BASE}/respond/{share_token}/start", json={"fields": {}})
    if r.status_code != 200:
        log_fail(f"Failed to start session: {r.status_code} {r.text}")
        return None
    session = r.json()
    session_token = session["session_token"]
    total = session["total_questions"]

    answers = []
    question_ids_seen = []
    difficulties_seen = []
    theta_history = []

    for i in range(total + 5):
        r = requests.get(f"{BASE}/respond/{share_token}/next", params={"session_token": session_token})
        data = r.json()

        if data.get("completed"):
            break

        qid_current = data["question_id"]
        q_text = data["text"]
        q_num = data["question_number"]
        q_info = q_by_id.get(qid_current, {})
        difficulty = q_info.get("irt_difficulty", 0)

        response = answer_strategy(i, q_text)

        r = requests.post(
            f"{BASE}/respond/{share_token}/answer",
            params={"session_token": session_token},
            json={
                "question_id": qid_current,
                "response": response,
                "swipe_distance": swipe_dist if response != "dk" else 0.3,
                "swipe_velocity": swipe_vel if response != "dk" else 0.3,
            }
        )
        if r.status_code != 200:
            log_fail(f"Answer submit failed: {r.status_code} {r.text}")
            return None

        answer_data = r.json()
        theta_after = answer_data.get("theta_after", 0)

        answers.append({
            "index": i,
            "question_id": qid_current,
            "text": q_text[:50],
            "response": response,
            "difficulty": difficulty,
            "theta_after": theta_after,
        })
        question_ids_seen.append(qid_current)
        difficulties_seen.append(difficulty)
        theta_history.append(theta_after)

        line = f"  Q{q_num:2d} (b={difficulty:+.1f}): {q_text[:45]:45s} -> {response:7s}  theta={theta_after:+.3f}"
        print(line)
        TEST_LOG.append(line)

    # Get final theta from session status
    r = requests.get(f"{BASE}/respond/{share_token}/status", params={"session_token": session_token})
    status = r.json() if r.status_code == 200 else {}

    return {
        "label": label,
        "session_token": session_token,
        "answers": answers,
        "question_ids": question_ids_seen,
        "difficulties": difficulties_seen,
        "theta_history": theta_history,
        "final_theta": theta_history[-1] if theta_history else 0.0,
        "count": len(answers),
    }


# ══════════════════════════════════════════════════════════════
# TEST 1: All YES (high burnout)
# ══════════════════════════════════════════════════════════════
section("TEST 1: All YES respondent (high burnout profile)")

result_yes = simulate_respondent(
    "ALL YES (high burnout)",
    lambda i, t: "yes",
    swipe_dist=0.9,
    swipe_vel=0.8,
)

if result_yes:
    check(
        result_yes["count"] == 15,
        f"Max questions limit enforced: answered {result_yes['count']}/15",
        f"Expected 15 questions, got {result_yes['count']}",
    )

    diffs = result_yes["difficulties"]
    first_half_avg = sum(diffs[:7]) / 7
    second_half_avg = sum(diffs[7:]) / max(len(diffs[7:]), 1)
    check(
        second_half_avg >= first_half_avg - 0.3,
        f"Difficulty trends upward: first_half_avg={first_half_avg:.2f}, second_half_avg={second_half_avg:.2f}",
        f"Difficulty should trend up: first={first_half_avg:.2f}, second={second_half_avg:.2f}",
    )

    final_theta = result_yes["final_theta"]
    check(
        final_theta > 0.5,
        f"Final theta strongly positive for all-YES: theta={final_theta:.3f}",
        f"Final theta should be > 0.5 for all-YES: theta={final_theta:.3f}",
    )

    # Theta should monotonically increase
    thetas = result_yes["theta_history"]
    increases = sum(1 for i in range(1, len(thetas)) if thetas[i] >= thetas[i-1])
    check(
        increases >= len(thetas) * 0.7,
        f"Theta generally increases with YES answers: {increases}/{len(thetas)-1} steps up",
        f"Theta should increase with YES: only {increases}/{len(thetas)-1} steps up",
    )


# ══════════════════════════════════════════════════════════════
# TEST 2: All NO (no burnout)
# ══════════════════════════════════════════════════════════════
section("TEST 2: All NO respondent (no burnout profile)")

result_no = simulate_respondent(
    "ALL NO (no burnout)",
    lambda i, t: "no",
    swipe_dist=0.9,
    swipe_vel=0.8,
)

if result_no:
    check(result_no["count"] == 15, f"Answered 15 questions", f"Expected 15, got {result_no['count']}")

    final_theta = result_no["final_theta"]
    check(
        final_theta < -0.5,
        f"Final theta strongly negative for all-NO: theta={final_theta:.3f}",
        f"Final theta should be < -0.5 for all-NO: theta={final_theta:.3f}",
    )

    thetas = result_no["theta_history"]
    decreases = sum(1 for i in range(1, len(thetas)) if thetas[i] <= thetas[i-1])
    check(
        decreases >= len(thetas) * 0.7,
        f"Theta generally decreases with NO answers: {decreases}/{len(thetas)-1} steps down",
        f"Theta should decrease: only {decreases}/{len(thetas)-1} steps down",
    )


# ══════════════════════════════════════════════════════════════
# TEST 3: Theta comparison
# ══════════════════════════════════════════════════════════════
section("TEST 3: Theta separation between profiles")

if result_yes and result_no:
    theta_yes = result_yes["final_theta"]
    theta_no = result_no["final_theta"]
    check(
        theta_yes > theta_no,
        f"YES theta ({theta_yes:.3f}) > NO theta ({theta_no:.3f})",
        f"YES theta ({theta_yes:.3f}) should be > NO theta ({theta_no:.3f})",
    )
    diff = abs(theta_yes - theta_no)
    check(
        diff > 1.0,
        f"Significant theta separation: delta={diff:.3f} (> 1.0)",
        f"Theta separation too small: delta={diff:.3f}",
    )


# ══════════════════════════════════════════════════════════════
# TEST 4: Mixed respondent
# ══════════════════════════════════════════════════════════════
section("TEST 4: Mixed respondent (moderate burnout)")

def mixed_strategy(i, text):
    if any(w in text.lower() for w in ["vyčerpan", "únav", "spánk", "bolest"]):
        return "yes"
    elif any(w in text.lower() for w in ["cynismus", "bezmoci", "empatii"]):
        return "no"
    elif i % 3 == 0:
        return "dk"
    else:
        return "yes" if i % 2 == 0 else "no"

result_mixed = simulate_respondent("MIXED (moderate burnout)", mixed_strategy, 0.6, 0.5)

if result_mixed and result_yes and result_no:
    theta_mixed = result_mixed["final_theta"]
    check(
        result_no["final_theta"] < theta_mixed < result_yes["final_theta"],
        f"Mixed theta ({theta_mixed:.3f}) between NO ({result_no['final_theta']:.3f}) and YES ({result_yes['final_theta']:.3f})",
        f"Mixed theta ({theta_mixed:.3f}) should be between NO and YES",
    )


# ══════════════════════════════════════════════════════════════
# TEST 5: Adaptive question selection differs
# ══════════════════════════════════════════════════════════════
section("TEST 5: Adaptive question selection differs between profiles")

if result_yes and result_no:
    yes_ids = set(result_yes["question_ids"])
    no_ids = set(result_no["question_ids"])
    overlap = yes_ids & no_ids
    unique_yes = yes_ids - no_ids
    unique_no = no_ids - yes_ids

    check(
        len(unique_yes) > 0 or len(unique_no) > 0,
        f"Different questions selected: {len(overlap)} shared, {len(unique_yes)} unique-to-YES, {len(unique_no)} unique-to-NO",
        f"All questions identical - adaptive selection not working",
    )

    check(
        result_yes["question_ids"][0] == result_no["question_ids"][0],
        f"First question identical (both start at theta=0)",
        f"First question differs unexpectedly",
    )

    if len(result_yes["question_ids"]) >= 5:
        later_yes = set(result_yes["question_ids"][3:])
        later_no = set(result_no["question_ids"][3:])
        later_diff = later_yes.symmetric_difference(later_no)
        check(
            len(later_diff) > 0,
            f"Questions diverge after initial: {len(later_diff)} different selections after Q3",
            f"No divergence after Q3 - adaptive not responding to theta",
        )

    # YES respondent should get harder questions on average
    yes_avg_diff = sum(result_yes["difficulties"]) / len(result_yes["difficulties"])
    no_avg_diff = sum(result_no["difficulties"]) / len(result_no["difficulties"])
    check(
        yes_avg_diff > no_avg_diff,
        f"YES gets harder questions: avg_diff_YES={yes_avg_diff:.2f} > avg_diff_NO={no_avg_diff:.2f}",
        f"Expected YES to get harder questions: YES={yes_avg_diff:.2f}, NO={no_avg_diff:.2f}",
    )


# ══════════════════════════════════════════════════════════════
# TEST 6: All UNKNOWN respondent
# ══════════════════════════════════════════════════════════════
section("TEST 6: All UNKNOWN respondent")

result_unknown = simulate_respondent("ALL UNKNOWN", lambda i, t: "dk", 0.3, 0.3)

if result_unknown:
    theta_unk = result_unknown["final_theta"]
    # Phase 2: DK is excluded from 3PL likelihood as missing-at-random.
    # All-DK respondent therefore stays at the prior (theta = 0.0). The
    # is_evaluable flag (Phase 1) distinguishes „no data" from „truly
    # neutral latent trait" — see oponent.md 1.7.
    check(
        theta_unk == 0.0,
        f"All-DK respondent stays at theta=0 (DK excluded as missing): theta={theta_unk:.3f}",
        f"Expected theta=0 (prior), got {theta_unk:.3f}",
    )

    # Verify session is flagged non-evaluable (Phase 1 evaluability propagation).
    r = requests.get(
        f"{BASE}/respond/{share_token}/status",
        params={"session_token": result_unknown["session_token"]},
    )
    if r.status_code == 200:
        status = r.json()
        check(
            status.get("n_meaningful_responses") == 0,
            f"All-DK -> n_meaningful_responses=0: {status.get('n_meaningful_responses')}",
            f"Expected 0, got {status.get('n_meaningful_responses')}",
        )
        check(
            status.get("is_evaluable") is False,
            f"All-DK -> is_evaluable=False: {status.get('is_evaluable')}",
            f"Expected False, got {status.get('is_evaluable')}",
        )
    else:
        log_fail(f"Could not fetch status for all-DK session: {r.status_code}")


# ══════════════════════════════════════════════════════════════
# TEST 7: IRT service unit tests
# ══════════════════════════════════════════════════════════════
section("TEST 7: IRT service - unit tests")

sys.path.insert(0, ".")
from app.services.irt_service import (
    probability_3pl,
    fisher_information,
    select_next_question,
    estimate_theta,
)

subsection("7a: Probability function (3PL)")

p_easy = probability_3pl(theta=1.0, a=1.5, b=-0.5, c=0.05)
p_hard = probability_3pl(theta=1.0, a=1.5, b=2.0, c=0.05)
check(p_easy > p_hard, f"P(easy) > P(hard): {p_easy:.4f} > {p_hard:.4f}", f"Wrong: {p_easy:.4f} vs {p_hard:.4f}")

p_mid = probability_3pl(theta=0.0, a=1.0, b=0.0, c=0.0)
check(abs(p_mid - 0.5) < 0.01, f"P(theta=b, c=0) = 0.5: got {p_mid:.4f}", f"Expected 0.5, got {p_mid:.4f}")

p_guess = probability_3pl(theta=-5.0, a=2.0, b=0.0, c=0.2)
check(abs(p_guess - 0.2) < 0.05, f"Low theta approaches guessing c=0.2: got {p_guess:.4f}", f"Expected ~0.2, got {p_guess:.4f}")

p_high = probability_3pl(theta=5.0, a=1.0, b=0.0, c=0.0)
check(p_high > 0.99, f"Very high theta -> P near 1.0: got {p_high:.4f}", f"Expected >0.99, got {p_high:.4f}")

subsection("7b: Fisher Information function")

info_at = fisher_information(theta=0.5, a=1.8, b=0.5, c=0.05)
info_far = fisher_information(theta=0.5, a=1.8, b=2.0, c=0.05)
check(info_at > info_far, f"Info peaks near difficulty: I(b=0.5)={info_at:.4f} > I(b=2.0)={info_far:.4f}", f"Wrong ordering")

info_high_a = fisher_information(theta=0.0, a=2.0, b=0.0, c=0.05)
info_low_a = fisher_information(theta=0.0, a=0.5, b=0.0, c=0.05)
check(info_high_a > info_low_a, f"Higher a -> more info: a=2.0->{info_high_a:.4f} > a=0.5->{info_low_a:.4f}", f"Wrong")

# With guessing, info is lower at extreme theta values (where guessing dominates)
info_no_guess_low = fisher_information(theta=-2.0, a=1.5, b=0.0, c=0.0)
info_with_guess_low = fisher_information(theta=-2.0, a=1.5, b=0.0, c=0.2)
check(info_no_guess_low > info_with_guess_low, f"Guessing reduces info at low theta: c=0->{info_no_guess_low:.4f} > c=0.2->{info_with_guess_low:.4f}", f"Expected less info with guessing at low theta")

subsection("7c: Maximum Likelihood Estimation (theta)")

answers_yes = [{"a": 1.5, "b": 0.0, "c": 0.05, "response": 1.0} for _ in range(5)]
theta_yes_unit = estimate_theta(answers_yes)
check(theta_yes_unit > 0, f"All-yes -> positive theta: {theta_yes_unit:.3f}", f"Expected > 0: {theta_yes_unit:.3f}")

answers_no = [{"a": 1.5, "b": 0.0, "c": 0.05, "response": 0.0} for _ in range(5)]
theta_no_unit = estimate_theta(answers_no)
check(theta_no_unit < 0, f"All-no -> negative theta: {theta_no_unit:.3f}", f"Expected < 0: {theta_no_unit:.3f}")

check(theta_yes_unit > theta_no_unit, f"YES > NO: {theta_yes_unit:.3f} > {theta_no_unit:.3f}", f"Wrong order")

answers_mixed = [{"a": 1.5, "b": 0.0, "c": 0.05, "response": 0.5} for _ in range(5)]
theta_mixed_unit = estimate_theta(answers_mixed)
check(
    abs(theta_mixed_unit) < 1.0,
    f"Mixed answers -> moderate theta: {theta_mixed_unit:.3f}",
    f"Expected near 0: {theta_mixed_unit:.3f}",
)

# More answers = more extreme theta
answers_many_yes = [{"a": 1.5, "b": 0.0, "c": 0.05, "response": 1.0} for _ in range(15)]
theta_many = estimate_theta(answers_many_yes)
check(
    theta_many > theta_yes_unit,
    f"More YES answers -> higher theta: {theta_many:.3f} > {theta_yes_unit:.3f}",
    f"Expected more extreme: {theta_many:.3f} vs {theta_yes_unit:.3f}",
)

theta_empty = estimate_theta([])
check(theta_empty == 0.0, f"Empty answers -> theta=0: {theta_empty}", f"Expected 0: {theta_empty}")


# ══════════════════════════════════════════════════════════════
# TEST 8: Fuzzy certainty
# ══════════════════════════════════════════════════════════════
section("TEST 8: Fuzzy certainty service (Mamdani inference)")

from app.services.fuzzy_service import compute_certainty

cert_strong = compute_certainty(0.9, 0.9)
check(cert_strong > 0.7, f"Strong swipe (0.9, 0.9) -> high certainty: {cert_strong:.3f}", f"Expected > 0.7: {cert_strong:.3f}")

cert_weak = compute_certainty(0.1, 0.1)
check(cert_weak < 0.3, f"Weak swipe (0.1, 0.1) -> low certainty: {cert_weak:.3f}", f"Expected < 0.3: {cert_weak:.3f}")

cert_mid = compute_certainty(0.5, 0.5)
check(0.3 < cert_mid < 0.7, f"Moderate swipe (0.5, 0.5) -> medium: {cert_mid:.3f}", f"Expected 0.3-0.7: {cert_mid:.3f}")

check(
    cert_strong > cert_mid > cert_weak,
    f"Monotonicity: {cert_strong:.3f} > {cert_mid:.3f} > {cert_weak:.3f}",
    f"Monotonicity violated: {cert_strong:.3f}, {cert_mid:.3f}, {cert_weak:.3f}",
)

cert_none = compute_certainty(None, None)
check(cert_none == 0.5, f"None inputs -> default 0.5: {cert_none}", f"Expected 0.5: {cert_none}")

cert_strong_slow = compute_certainty(0.9, 0.1)
check(0.2 < cert_strong_slow < 0.7, f"Strong distance + slow velocity -> medium: {cert_strong_slow:.3f}", f"Unexpected: {cert_strong_slow:.3f}")

cert_weak_fast = compute_certainty(0.1, 0.9)
check(0.2 < cert_weak_fast < 0.7, f"Weak distance + fast velocity -> medium: {cert_weak_fast:.3f}", f"Unexpected: {cert_weak_fast:.3f}")


# ══════════════════════════════════════════════════════════════
# TEST 9: Results integrity
# ══════════════════════════════════════════════════════════════
section("TEST 9: Results integrity (API)")

results = requests.get(f"{BASE}/questionnaires/{q['id']}/results", headers=h).json()
sessions = results.get("sessions", [])

check(len(sessions) >= 4, f"Test sessions recorded: {len(sessions)}", f"Expected >= 4 sessions, got {len(sessions)}")

if sessions:
    for s in sessions[-4:]:
        ans_with_cert = [a for a in s.get("answers", []) if a.get("fuzzy_certainty") is not None]
        if ans_with_cert:
            certs = [a["fuzzy_certainty"] for a in ans_with_cert]
            all_valid = all(0 <= c <= 1 for c in certs)
            if not all_valid:
                log_fail(f"Certainty out of range in session {s['session_id'][:8]}")
                break
    else:
        log_ok(f"All certainty values in valid range [0, 1]")


# ══════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════
section("TEST SUMMARY")

total = PASS + FAIL
summary = f"Results: {PASS}/{total} passed, {FAIL} failed"
print(summary)
TEST_LOG.append(summary)

if FAIL == 0:
    verdict = "ALL TESTS PASSED"
else:
    verdict = f"{FAIL} TESTS FAILED"
print(verdict)
TEST_LOG.append(verdict)

# Save test log to file
log_path = os.path.join(os.path.dirname(__file__), "..", "test_irt_results.txt")
with open(log_path, "w", encoding="utf-8") as f:
    f.write("IRT Adaptive Algorithm - Test Report\n")
    f.write(f"Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write("\n".join(TEST_LOG))
print(f"\nTest log saved to: {os.path.abspath(log_path)}")

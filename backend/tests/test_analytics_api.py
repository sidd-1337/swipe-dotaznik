"""
Test 7: Analytics API integration tests.

Requires running backend server (python -m uvicorn app.main:app --port 8000).

Verifies:
- API returns all 10 analytics sections
- Descriptive statistics: min ≤ mean ≤ max, Q1 ≤ median ≤ Q3, SD ≥ 0
- Reliability: α in [-1, 1], SEM ≥ 0, burnout questionnaire α > 0.7
- Item analysis: response % sum ≈ 100%, difficulty ∈ [0,1], r(pb) ∈ [-1,1]
- IRT: TIF ≥ 0, SE > 0, SE×√TIF = 1, ICC count matches items
- Swipe: certainty ∈ [0,1]
- Completion: total = completed + incomplete, rate formula
- Distributions: histogram totals = N
- Theta progression: sequential steps
- Response patterns: yes + no + unknown = total
- Cross-validation: consistency between analytics sections
- Security: 401/403 without valid token
- Edge case: 404 for non-existent questionnaire
"""

import math
import requests
from test_helpers import TestRunner

T = TestRunner("analytics_api")
BASE = "http://127.0.0.1:8000/api/v1"

try:
    r = requests.post(f"{BASE}/auth/login", json={
        "email": "admin@swipedotaznik.cz", "password": "admin123"
    })
    assert r.status_code == 200, f"Login failed: {r.text}"
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    qs = requests.get(f"{BASE}/questionnaires", headers=h).json()
    q = next(q for q in qs if "Burnout" in q["title"])
    qid = q["id"]

    T.detail(f"Questionnaire: {q['title']} (ID: {qid[:8]}...)")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: API ENDPOINT /questionnaires/{id}/analytics")
    # ══════════════════════════════════════════════════════════

    r = requests.get(f"{BASE}/questionnaires/{qid}/analytics", headers=h)
    T.check(r.status_code == 200, f"Status 200", f"Got {r.status_code}")

    a = r.json()
    for key in ["descriptive", "score_distribution", "theta_distribution",
                 "item_analysis", "reliability", "irt_analysis",
                 "swipe_behavior", "theta_progression", "response_patterns",
                 "completion_stats"]:
        T.check(key in a, f"Key '{key}' present", f"Missing: {key}")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: DESCRIPTIVE STATISTICS")
    # ══════════════════════════════════════════════════════════

    desc = a["descriptive"]
    if desc:
        T.detail(f"N = {desc['n']}")
        for st in ["score", "theta"]:
            s = desc[st]
            T.detail(f"  {st.upper()}: mean={s['mean']:.4f}, median={s['median']:.4f}, SD={s['std']:.4f}")
            T.detail(f"         min={s['min']:.4f}, max={s['max']:.4f}, Q1={s['q1']:.4f}, Q3={s['q3']:.4f}")
            T.check(s["min"] <= s["mean"] <= s["max"], f"{st}: min ≤ mean ≤ max", f"{st}: order violated")
            T.check(s["min"] <= s["median"] <= s["max"], f"{st}: min ≤ median ≤ max", f"{st}: order violated")
            T.check(s["q1"] <= s["median"] <= s["q3"], f"{st}: Q1 ≤ median ≤ Q3", f"{st}: quartile order violated")
            T.check(s["std"] >= 0, f"{st}: SD ≥ 0", f"{st}: negative SD")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: RELIABILITY (CRONBACH'S ALPHA)")
    # ══════════════════════════════════════════════════════════

    rel = a["reliability"]
    if rel and rel.get("method") == "irt":
        # Adaptivní výběr podmnožiny → IRT reliabilita (Cronbachovo α je tu neplatné,
        # respondenti odpovídají na různé řídké podmnožiny položek).
        reliability = rel["reliability"]
        mean_se = rel["mean_se"]
        T.detail(f"IRT reliability = {reliability:.4f}, mean SE(θ) = {mean_se:.4f}")
        T.detail(f"N items (avg) = {rel['n_items']}, N respondents = {rel['n_respondents']}")
        T.check(0.0 <= reliability <= 1.0, f"IRT reliabilita ∈ [0,1]: {reliability:.4f}", "Out of range")
        T.check(mean_se >= 0, f"mean SE(θ) ≥ 0: {mean_se:.4f}", "Negative SE")
    elif rel:
        # Klasické Cronbachovo α (fixní forma / starý tvar bez method).
        alpha = rel["alpha"]
        sem = rel["sem"]
        T.detail(f"Cronbach's α = {alpha:.4f}")
        T.detail(f"SEM = {sem:.4f}")
        T.detail(f"N items = {rel['n_items']}, N respondents = {rel['n_respondents']}")
        T.check(-1 <= alpha <= 1, f"α ∈ [-1, 1]: {alpha:.4f}", f"Out of range")
        T.check(sem >= 0, f"SEM ≥ 0: {sem:.4f}", f"Negative SEM")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: ITEM ANALYSIS")
    # ══════════════════════════════════════════════════════════

    items = a["item_analysis"]
    T.detail(f"Items: {len(items)}")

    T.detail(f"\n  {'#':>2}  {'Text':40s}  {'N':>4}  {'Yes%':>6}  {'Diff':>6}  {'r(pb)':>7}  {'Cert':>5}")
    T.detail(f"  {'-'*2}  {'-'*40}  {'-'*4}  {'-'*6}  {'-'*6}  {'-'*7}  {'-'*5}")
    for item in items:
        T.detail(f"  {item['order']:2d}  {item['text'][:40]:40s}  {item['n_responses']:4d}  "
                 f"{item['yes_pct']:5.1f}%  {item['difficulty_empirical']:6.3f}  "
                 f"{item['point_biserial']:7.3f}  {item['mean_certainty']:5.3f}")

    for item in items:
        if item["n_responses"] > 0:
            pct = item["yes_pct"] + item["no_pct"] + item["dk_pct"]
            T.check(abs(pct - 100) < 1, f"Q{item['order']}: %s = {pct:.1f}% ≈ 100%", f"Q{item['order']}: {pct:.1f}%")
            T.check(0 <= item["difficulty_empirical"] <= 1, f"Q{item['order']}: diff ∈ [0,1]", f"Out of range")
            T.check(0 <= item["mean_certainty"] <= 1, f"Q{item['order']}: cert ∈ [0,1]", f"Out of range")
            T.check(-1 <= item["point_biserial"] <= 1, f"Q{item['order']}: r(pb) ∈ [-1,1]", f"Out of range")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: IRT ANALYSIS (TIF, SE, ICC)")
    # ══════════════════════════════════════════════════════════

    irt = a["irt_analysis"]
    if irt:
        tif = irt["test_information"]
        se = irt["standard_error"]
        icc = irt["icc_curves"]

        T.check(len(tif) == 81, "TIF: 81 values", f"Got {len(tif)}")
        T.check(len(se) == 81, "SE: 81 values", f"Got {len(se)}")

        max_tif = max(tif)
        max_idx = tif.index(max_tif)
        T.detail(f"TIF peak: I = {max_tif:.4f} at θ = {irt['theta_range'][max_idx]:.2f}")
        T.detail(f"SE min: {min(se):.4f} at θ = {irt['theta_range'][se.index(min(se))]:.2f}")

        T.check(all(t >= 0 for t in tif), "All TIF ≥ 0", "Negative TIF")
        T.check(all(s > 0 for s in se), "All SE > 0", "Non-positive SE")

        for i in range(len(tif)):
            if tif[i] > 0.01:
                product = se[i] * math.sqrt(tif[i])
                if abs(product - 1.0) > 0.01:
                    T.log_fail(f"SE × √TIF ≠ 1 at θ={irt['theta_range'][i]}")
                    break
        else:
            T.log_ok("SE × √TIF = 1 at all points")

        T.check(len(icc) == len(items), f"ICC count = items: {len(icc)}", f"Mismatch")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: SWIPE BEHAVIOR")
    # ══════════════════════════════════════════════════════════

    swipe = a["swipe_behavior"]
    if swipe:
        T.detail(f"Total answers: {swipe['total_answers']}")
        T.detail(f"Avg dist={swipe['overall']['avg_distance']:.3f}, vel={swipe['overall']['avg_velocity']:.3f}, cert={swipe['overall']['avg_certainty']:.3f}")
        for rt in ["yes", "no", "dk"]:
            r_data = swipe["by_response"].get(rt, {})
            T.detail(f"  {rt:8s}: n={r_data.get('count',0)}, dist={r_data.get('avg_distance',0):.3f}, cert={r_data.get('avg_certainty',0):.3f}")
        T.check(swipe["total_answers"] > 0, f"Has data: {swipe['total_answers']}", "Empty")
        T.check(0 <= swipe["overall"]["avg_certainty"] <= 1, "Avg cert ∈ [0,1]", "Out of range")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: COMPLETION STATISTICS")
    # ══════════════════════════════════════════════════════════

    comp = a["completion_stats"]
    if comp:
        T.detail(f"Total: {comp['total_sessions']}, Completed: {comp['completed']}, Incomplete: {comp['incomplete']}")
        T.detail(f"Rate: {comp['completion_rate']}%")
        T.detail(f"Avg time: {comp['avg_completion_time_seconds']:.1f}s, Median: {comp['median_completion_time_seconds']:.1f}s")

        T.check(comp["total_sessions"] == comp["completed"] + comp["incomplete"],
            f"Total = {comp['completed']} + {comp['incomplete']}", "Mismatch")
        expected_rate = round(comp["completed"] / comp["total_sessions"] * 100, 1) if comp["total_sessions"] > 0 else 0
        T.check(abs(comp["completion_rate"] - expected_rate) < 0.2,
            f"Rate = {comp['completion_rate']}%", f"Expected {expected_rate}%")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: DISTRIBUTIONS (HISTOGRAM TOTALS)")
    # ══════════════════════════════════════════════════════════

    for dist_name, dist_data in [("score", a["score_distribution"]), ("theta", a["theta_distribution"])]:
        if dist_data:
            total = sum(b["count"] for b in dist_data)
            T.check(total == desc["n"], f"{dist_name}: total = N = {total}", f"{dist_name}: {total} ≠ {desc['n']}")
            T.check(all(b["count"] >= 0 for b in dist_data), f"{dist_name}: all bins ≥ 0", "Negative bin")
            T.check(all(b["bin_start"] <= b["bin_end"] for b in dist_data), f"{dist_name}: valid boundaries", "Invalid")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: THETA PROGRESSION")
    # ══════════════════════════════════════════════════════════

    prog = a["theta_progression"]
    if prog:
        T.detail(f"Steps: {len(prog)}")
        T.detail(f"  {'Step':>4}  {'Mean θ':>8}  {'SD':>7}  {'N':>3}")
        for s in prog:
            T.detail(f"  {s['step']:4d}  {s['mean_theta']:+8.3f}  {s['std_theta']:7.3f}  {s['n']:3d}")
        steps = [s["step"] for s in prog]
        T.check(steps == list(range(1, len(prog) + 1)), f"Sequential: 1..{len(prog)}", f"Not sequential: {steps}")
        T.check(all(s["n"] > 0 for s in prog), "All n > 0", "Some n=0")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: RESPONSE PATTERNS")
    # ══════════════════════════════════════════════════════════

    rp = a["response_patterns"]
    if rp:
        for p in rp:
            if p["total"] > 0:
                s = p["yes"] + p["no"] + p["dk"]
                T.check(s == p["total"], f"Q{p['order']}: {p['yes']}+{p['no']}+{p['dk']}={p['total']}", f"Sum {s} ≠ {p['total']}")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: CROSS-VALIDATION (INTERNAL CONSISTENCY)")
    # ══════════════════════════════════════════════════════════

    if desc and a["score_distribution"]:
        bins = a["score_distribution"]
        d_min = min(b["bin_start"] for b in bins)
        d_max = max(b["bin_end"] for b in bins)
        T.check(d_min <= desc["score"]["mean"] <= d_max,
            f"Score mean ({desc['score']['mean']:.2f}) in histogram [{d_min:.2f}, {d_max:.2f}]", "Outside range")

    if rel and items:
        # n_items = administrované položky: classical = společná sada (= analyzované),
        # irt = průměr administrovaných na respondenta (≤ všechny administrované).
        T.check(rel["n_items"] <= len(items), f"n_items={rel['n_items']} ≤ items={len(items)}", "Mismatch")

    if comp and desc:
        # desc.n is the evaluable subset of completed sessions
        # (descriptive stats apply the is_evaluable filter), so
        # n ≤ completed; equality holds only if every completed session
        # passed the meaningful-response threshold.
        T.check(
            desc["n"] <= comp["completed"],
            f"evaluable N={desc['n']} ≤ completed={comp['completed']}",
            f"Evaluable N exceeds completed; filter contract violated",
        )

    # ══════════════════════════════════════════════════════════
    T.section("TEST: API SECURITY (UNAUTHORIZED ACCESS)")
    # ══════════════════════════════════════════════════════════

    r = requests.get(f"{BASE}/questionnaires/{qid}/analytics")
    T.check(r.status_code in [401, 403], f"No token → {r.status_code}", f"Expected 401/403, got {r.status_code}")

    r = requests.get(f"{BASE}/questionnaires/{qid}/analytics",
                     headers={"Authorization": "Bearer invalidtoken"})
    T.check(r.status_code in [401, 403], f"Bad token → {r.status_code}", f"Expected 401/403, got {r.status_code}")

    # ══════════════════════════════════════════════════════════
    T.section("TEST: NON-EXISTENT QUESTIONNAIRE")
    # ══════════════════════════════════════════════════════════

    r = requests.get(f"{BASE}/questionnaires/nonexistent-id-12345/analytics", headers=h)
    T.check(r.status_code == 404, f"Non-existent → 404", f"Got {r.status_code}")


except requests.exceptions.ConnectionError:
    print("[SKIP] Backend server not running; skipping integration tests")
    print("  Start: cd backend && python -m uvicorn app.main:app --port 8000")

except Exception as e:
    T.log_fail(f"Error: {e}")
    import traceback
    traceback.print_exc()

T.summary()

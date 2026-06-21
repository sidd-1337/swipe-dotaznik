"""
Test: input_method routing v submit_answer.

Ověřuje defenzivní invariant na backendu:
- swipe vstup: fuzzy_certainty se počítá z reálných swipe hodnot;
- button vstup: fuzzy_certainty, swipe_distance, swipe_velocity vždy NULL,
  i kdyby request obsahoval falešné swipe hodnoty;
- legacy vstup (bez input_method): backward compat, fuzzy se počítá jako dřív.

Integration test přes HTTP, vyžaduje běžící backend. Pokud server neběží,
suite se gracefully skipne.
"""
import requests

from test_helpers import TestRunner

T = TestRunner("input_method_routing")
BASE = "http://127.0.0.1:8000/api/v1"


def post_answer(share_token, session_token, payload):
    return requests.post(
        f"{BASE}/respond/{share_token}/answer",
        params={"session_token": session_token},
        json=payload,
        timeout=5,
    )


try:
    # Login & locate burnout questionnaire (already seeded for dev).
    r = requests.post(
        f"{BASE}/auth/login",
        json={"email": "admin@swipedotaznik.cz", "password": "admin123"},
        timeout=5,
    )
    if r.status_code != 200:
        print(f"[SKIP] Login failed ({r.status_code}); seed missing or backend misconfigured.")
        T.summary()
        raise SystemExit(0)
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}

    qs = requests.get(f"{BASE}/questionnaires", headers=h, timeout=5).json()
    burnout = next((q for q in qs if "Burnout" in q["title"]), None)
    if not burnout:
        print("[SKIP] Burnout questionnaire not seeded.")
        T.summary()
        raise SystemExit(0)
    share_token = burnout["share_token"]

    # Required form fields must be supplied or /start returns 400. Fetch them
    # from the public info endpoint and fill each required one with a dummy value
    # (server validates only non-empty, not option membership).
    info = requests.get(f"{BASE}/respond/{share_token}", timeout=5).json()
    required_fields = {f["id"]: "1" for f in info.get("form_fields", []) if f.get("is_required")}

    def fresh_session():
        """Start a new respondent session and return (session_token, first_question_id)."""
        r = requests.post(
            f"{BASE}/respond/{share_token}/start", json={"fields": required_fields}, timeout=5
        )
        st = r.json()["session_token"]
        nq = requests.get(
            f"{BASE}/respond/{share_token}/next",
            params={"session_token": st},
            timeout=5,
        ).json()
        return st, nq["question_id"]

    # ══════════════════════════════════════════════════════════════
    T.section("TEST: swipe vstup, fuzzy_certainty se počítá")
    # ══════════════════════════════════════════════════════════════

    st, qid = fresh_session()
    r = post_answer(share_token, st, {
        "question_id": qid, "response": "yes",
        "swipe_distance": 0.8, "swipe_velocity": 0.6,
        "input_method": "swipe",
    })
    T.check(r.status_code == 200, f"POST 200 (swipe)", f"Got {r.status_code}: {r.text[:200]}")
    data = r.json()
    T.check(data["input_method"] == "swipe", "input_method='swipe'", f"Got {data.get('input_method')}")
    T.check(
        data["fuzzy_certainty"] is not None and 0.0 <= data["fuzzy_certainty"] <= 1.0,
        f"fuzzy_certainty spočítáno: {data['fuzzy_certainty']:.3f}",
        f"Got {data.get('fuzzy_certainty')}",
    )
    T.check(data["swipe_distance"] == 0.8, "swipe_distance=0.8", f"Got {data.get('swipe_distance')}")
    T.check(data["swipe_velocity"] == 0.6, "swipe_velocity=0.6", f"Got {data.get('swipe_velocity')}")


    # ══════════════════════════════════════════════════════════════
    T.section("TEST: button vstup, fuzzy a swipe NULL")
    # ══════════════════════════════════════════════════════════════

    st, qid = fresh_session()
    r = post_answer(share_token, st, {
        "question_id": qid, "response": "no",
        "swipe_distance": None, "swipe_velocity": None,
        "input_method": "button",
    })
    T.check(r.status_code == 200, "POST 200 (button null)", f"Got {r.status_code}: {r.text[:200]}")
    data = r.json()
    T.check(data["input_method"] == "button", "input_method='button'", f"Got {data.get('input_method')}")
    T.check(data["fuzzy_certainty"] is None, "fuzzy_certainty=NULL", f"Got {data.get('fuzzy_certainty')}")
    T.check(data["swipe_distance"] is None, "swipe_distance=NULL", f"Got {data.get('swipe_distance')}")
    T.check(data["swipe_velocity"] is None, "swipe_velocity=NULL", f"Got {data.get('swipe_velocity')}")


    # ══════════════════════════════════════════════════════════════
    T.section("TEST: button + falešné swipe hodnoty, invariant")
    # ══════════════════════════════════════════════════════════════

    # Defenzivní: nesprávný klient pošle swipe hodnoty s input_method=button.
    # Backend MUSÍ zahodit (tvrdší invariant než frontend).
    st, qid = fresh_session()
    r = post_answer(share_token, st, {
        "question_id": qid, "response": "yes",
        "swipe_distance": 0.99, "swipe_velocity": 0.99,
        "input_method": "button",
    })
    T.check(r.status_code == 200, "POST 200 (button + fake swipe)", f"Got {r.status_code}: {r.text[:200]}")
    data = r.json()
    T.check(data["fuzzy_certainty"] is None, "fuzzy_certainty NULL i s falešnými hodnotami", f"Got {data.get('fuzzy_certainty')}")
    T.check(data["swipe_distance"] is None, "swipe_distance ignored", f"Got {data.get('swipe_distance')}")
    T.check(data["swipe_velocity"] is None, "swipe_velocity ignored", f"Got {data.get('swipe_velocity')}")


    # ══════════════════════════════════════════════════════════════
    T.section("TEST: legacy klient bez input_method, backward compat")
    # ══════════════════════════════════════════════════════════════

    st, qid = fresh_session()
    r = post_answer(share_token, st, {
        "question_id": qid, "response": "yes",
        "swipe_distance": 0.7, "swipe_velocity": 0.5,
        # input_method neuvedeno, tedy None
    })
    T.check(r.status_code == 200, "POST 200 (legacy)", f"Got {r.status_code}: {r.text[:200]}")
    data = r.json()
    T.check(data["input_method"] is None, "input_method=None (legacy)", f"Got {data.get('input_method')}")
    T.check(
        data["fuzzy_certainty"] is not None,
        f"fuzzy_certainty spočítáno (legacy compat): {data.get('fuzzy_certainty')}",
        "Expected non-None",
    )
    T.check(data["swipe_distance"] == 0.7, "swipe_distance=0.7 (legacy)", f"Got {data.get('swipe_distance')}")


    # ══════════════════════════════════════════════════════════════
    T.section("TEST: swipe input s NULL hodnotami, fuzzy default 0.5")
    # ══════════════════════════════════════════════════════════════

    # Edge: input_method=swipe, ale swipe_distance/velocity=null. compute_certainty
    # vrátí default 0.5 (viz fuzzy_service.py).
    st, qid = fresh_session()
    r = post_answer(share_token, st, {
        "question_id": qid, "response": "yes",
        "swipe_distance": None, "swipe_velocity": None,
        "input_method": "swipe",
    })
    T.check(r.status_code == 200, "POST 200 (swipe + null)", f"Got {r.status_code}: {r.text[:200]}")
    data = r.json()
    T.check(data["input_method"] == "swipe", "input_method='swipe'", f"Got {data.get('input_method')}")
    T.check(
        data["fuzzy_certainty"] == 0.5,
        f"fuzzy_certainty=0.5 (default při None vstupech)",
        f"Got {data.get('fuzzy_certainty')}",
    )

except requests.exceptions.ConnectionError:
    print("[SKIP] Backend server not running; skipping integration tests")
    print("  Start: cd backend && python -m uvicorn app.main:app --port 8000")

except Exception as e:
    T.log_fail(f"Error: {e}")
    import traceback
    traceback.print_exc()


T.summary()

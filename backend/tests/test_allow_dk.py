"""
Test: přepínač allow_dk na úrovni dotazníku.

Ověřuje server-side invariant: když má dotazník allow_dk=False, submit_answer
odmítne odpověď "dk" (HTTP 400) bez ohledu na to, co pošle klient; u dotazníku
s allow_dk=True (default) "dk" projde. Přepínač je primárně v UI; tohle je
obrana proti obejití.

Integration test přes HTTP, vyžaduje běžící backend. Pokud server neběží
(nebo chybí seed/login), suite se gracefully skipne.
"""
import requests

from test_helpers import TestRunner

T = TestRunner("allow_dk")
BASE = "http://127.0.0.1:8000/api/v1"


def create_questionnaire(h, allow_dk):
    return requests.post(
        f"{BASE}/questionnaires",
        headers=h,
        json={"title": "allow_dk test", "is_adaptive": False, "allow_dk": allow_dk},
        timeout=5,
    ).json()


def add_question(h, qid):
    requests.post(
        f"{BASE}/questionnaires/{qid}/questions",
        headers=h,
        json={"text": "Testovaci polozka", "order_index": 0},
        timeout=5,
    )


def first_question(share_token):
    st = requests.post(
        f"{BASE}/respond/{share_token}/start", json={"fields": {}}, timeout=5
    ).json()["session_token"]
    nq = requests.get(
        f"{BASE}/respond/{share_token}/next",
        params={"session_token": st},
        timeout=5,
    ).json()
    return st, nq["question_id"]


def post_answer(share_token, st, qid, response):
    return requests.post(
        f"{BASE}/respond/{share_token}/answer",
        params={"session_token": st},
        json={
            "question_id": qid,
            "response": response,
            "swipe_distance": None,
            "swipe_velocity": None,
            "input_method": "button",
        },
        timeout=5,
    )


created = []

try:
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

    # allow_dk=False: "dk" odmítnuto, "yes" projde
    T.section("TEST: allow_dk=False odmítne 'dk'")
    q_off = create_questionnaire(h, False)
    created.append(q_off["id"])
    T.check(q_off.get("allow_dk") is False, "vytvořeno allow_dk=False", f"Got {q_off.get('allow_dk')}")
    add_question(h, q_off["id"])
    st, qid = first_question(q_off["share_token"])

    r = post_answer(q_off["share_token"], st, qid, "dk")
    T.check(r.status_code == 400, "POST 'dk' → 400", f"Got {r.status_code}: {r.text[:200]}")

    r = post_answer(q_off["share_token"], st, qid, "yes")
    T.check(r.status_code == 200, "POST 'yes' → 200", f"Got {r.status_code}: {r.text[:200]}")

    # allow_dk=True (default): "dk" projde
    T.section("TEST: allow_dk=True povolí 'dk'")
    q_on = create_questionnaire(h, True)
    created.append(q_on["id"])
    T.check(q_on.get("allow_dk") is True, "vytvořeno allow_dk=True", f"Got {q_on.get('allow_dk')}")
    add_question(h, q_on["id"])
    st2, qid2 = first_question(q_on["share_token"])

    r = post_answer(q_on["share_token"], st2, qid2, "dk")
    T.check(r.status_code == 200, "POST 'dk' → 200", f"Got {r.status_code}: {r.text[:200]}")

finally:
    # Úklid: smazat vytvořené testovací dotazníky (i při chybě).
    try:
        for qid in created:
            requests.delete(f"{BASE}/questionnaires/{qid}", headers=h, timeout=5)
    except Exception:
        pass

T.summary()

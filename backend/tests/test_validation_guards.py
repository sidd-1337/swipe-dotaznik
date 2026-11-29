"""
Test: validační guardy API (chybné vstupy → 4xx místo 500).

Ověřuje obranu proti ručně craftnutým requestům, které dřív končily 500:
  1. Explicitní null v PATCH těle na NOT NULL pole se přeskočí (200, hodnota zůstává).
  2. Duplicitní e-mail při vytváření uživatele → 400.
  3. role mimo enum → 422 (Literal ve schématu).
  4. field_type mimo enum → 422 (Literal ve schématu).
  5. max_questions <= 0 → 422 (Field ge=1).
  6. swipe_distance/velocity mimo [0, 1] → 422 (Field ge/le).
  7. DELETE otázky s nasbíranými odpověďmi → 409; s ?force=true → 204.

Integration test přes HTTP, vyžaduje běžící backend. Pokud server neběží
(nebo chybí seed/login), suite se gracefully skipne. Testovací dotazník
se v finally uklízí, do žádného živého dotazníku se nesahá.
"""
import requests

from test_helpers import TestRunner

T = TestRunner("validation_guards")
BASE = "http://127.0.0.1:8000/api/v1"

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
    admin_email = "admin@swipedotaznik.cz"

    q = requests.post(
        f"{BASE}/questionnaires",
        headers=h,
        json={"title": "validation guards test", "is_adaptive": False},
        timeout=5,
    ).json()
    created.append(q["id"])
    question = requests.post(
        f"{BASE}/questionnaires/{q['id']}/questions",
        headers=h,
        json={"text": "Testovaci polozka", "order_index": 0},
        timeout=5,
    ).json()

    # ── 1. Explicitní null v PATCH tělech ────────────────────────────────
    T.section("TEST: explicitní null v PATCH se přeskakuje (NOT NULL pole)")
    r = requests.patch(
        f"{BASE}/questions/{question['id']}", headers=h, json={"text": None}, timeout=5
    )
    T.check(r.status_code == 200, "PATCH question text=null → 200", f"Got {r.status_code}: {r.text[:200]}")
    T.check(
        r.status_code == 200 and r.json()["text"] == "Testovaci polozka",
        "text zůstal nezměněn",
        f"Got {r.text[:200]}",
    )
    r = requests.patch(
        f"{BASE}/questionnaires/{q['id']}", headers=h, json={"title": None}, timeout=5
    )
    T.check(r.status_code == 200, "PATCH questionnaire title=null → 200", f"Got {r.status_code}: {r.text[:200]}")
    T.check(
        r.status_code == 200 and r.json()["title"] == "validation guards test",
        "title zůstal nezměněn",
        f"Got {r.text[:200]}",
    )
    r = requests.patch(
        f"{BASE}/questionnaires/{q['id']}", headers=h, json={"description": None}, timeout=5
    )
    T.check(
        r.status_code == 200 and r.json()["description"] is None,
        "nullable description=null projde a uloží se",
        f"Got {r.status_code}: {r.text[:200]}",
    )

    # ── 2.-3. Uživatelé: duplicitní e-mail a role mimo enum ─────────────
    T.section("TEST: uživatelé (duplicitní e-mail, role enum)")
    r = requests.post(
        f"{BASE}/users",
        headers=h,
        json={"email": admin_email, "password": "x", "full_name": "Dup"},
        timeout=5,
    )
    T.check(r.status_code == 400, "duplicitní e-mail → 400", f"Got {r.status_code}: {r.text[:200]}")
    r = requests.post(
        f"{BASE}/users",
        headers=h,
        json={"email": "guard-test@example.com", "password": "x", "full_name": "R", "role": "banana"},
        timeout=5,
    )
    T.check(r.status_code == 422, "role mimo enum → 422", f"Got {r.status_code}: {r.text[:200]}")

    # ── 4. field_type mimo enum ──────────────────────────────────────────
    T.section("TEST: field_type mimo enum")
    r = requests.post(
        f"{BASE}/questionnaires/{q['id']}/form-fields",
        headers=h,
        json={"field_label": "Vek", "field_type": "banana"},
        timeout=5,
    )
    T.check(r.status_code == 422, "field_type='banana' → 422", f"Got {r.status_code}: {r.text[:200]}")

    # ── 5. max_questions <= 0 ────────────────────────────────────────────
    T.section("TEST: max_questions mimo rozsah")
    for bad in (0, -1):
        r = requests.patch(
            f"{BASE}/questionnaires/{q['id']}", headers=h, json={"max_questions": bad}, timeout=5
        )
        T.check(r.status_code == 422, f"max_questions={bad} → 422", f"Got {r.status_code}: {r.text[:200]}")

    # ── 5b. se_stop_threshold: null při vytvoření i úpravě, rozsah ───────
    T.section("TEST: se_stop_threshold (null a rozsah)")
    r = requests.post(
        f"{BASE}/questionnaires",
        headers=h,
        json={"title": "guard se_stop_threshold", "se_stop_threshold": None},
        timeout=5,
    )
    q_null = r.json()
    created.append(q_null["id"])
    # Explicitní null při vytvoření musí zůstat null (kritérium přesnosti vypnuto),
    # ne se tiše nahradit výchozí hodnotou.
    T.check(
        q_null.get("se_stop_threshold") is None,
        "POST se_stop_threshold=null → null",
        f"Got {q_null.get('se_stop_threshold')}",
    )
    r = requests.get(f"{BASE}/questionnaires/{q_null['id']}", headers=h, timeout=5)
    T.check(
        r.json().get("se_stop_threshold") is None,
        "GET po vytvoření → null (uloženo v DB)",
        f"Got {r.json().get('se_stop_threshold')}",
    )
    r = requests.post(
        f"{BASE}/questionnaires", headers=h, json={"title": "guard se default"}, timeout=5
    )
    created.append(r.json()["id"])
    T.check(
        r.json().get("se_stop_threshold") == 0.32,
        "POST bez pole → výchozí 0.32",
        f"Got {r.json().get('se_stop_threshold')}",
    )
    for bad in (0, -0.1, 1.01):
        r = requests.patch(
            f"{BASE}/questionnaires/{q['id']}", headers=h, json={"se_stop_threshold": bad}, timeout=5
        )
        T.check(r.status_code == 422, f"se_stop_threshold={bad} → 422", f"Got {r.status_code}: {r.text[:200]}")
    r = requests.patch(
        f"{BASE}/questionnaires/{q['id']}", headers=h, json={"se_stop_threshold": None}, timeout=5
    )
    T.check(
        r.status_code == 200 and r.json().get("se_stop_threshold") is None,
        "PATCH se_stop_threshold=null → null",
        f"Got {r.status_code}: {r.text[:200]}",
    )

    # ── 6. Swipe metriky mimo [0, 1] ─────────────────────────────────────
    T.section("TEST: swipe metriky mimo [0, 1]")
    st = requests.post(
        f"{BASE}/respond/{q['share_token']}/start", json={"fields": {}}, timeout=5
    ).json()["session_token"]
    nq = requests.get(
        f"{BASE}/respond/{q['share_token']}/next", params={"session_token": st}, timeout=5
    ).json()
    r = requests.post(
        f"{BASE}/respond/{q['share_token']}/answer",
        params={"session_token": st},
        json={
            "question_id": nq["question_id"],
            "response": "yes",
            "swipe_distance": 1e12,
            "swipe_velocity": 0.5,
            "input_method": "swipe",
        },
        timeout=5,
    )
    T.check(r.status_code == 422, "swipe_distance=1e12 → 422", f"Got {r.status_code}: {r.text[:200]}")
    r = requests.post(
        f"{BASE}/respond/{q['share_token']}/answer",
        params={"session_token": st},
        json={
            "question_id": nq["question_id"],
            "response": "yes",
            "swipe_distance": 0.8,
            "swipe_velocity": 0.5,
            "input_method": "swipe",
        },
        timeout=5,
    )
    T.check(r.status_code == 200, "validní swipe odpověď → 200", f"Got {r.status_code}: {r.text[:200]}")

    # ── 7. DELETE otázky s odpověďmi: 409, s force 204 ───────────────────
    T.section("TEST: mazání otázky s nasbíranými odpověďmi")
    r = requests.delete(f"{BASE}/questions/{question['id']}", headers=h, timeout=5)
    T.check(r.status_code == 409, "DELETE s odpověďmi → 409", f"Got {r.status_code}: {r.text[:200]}")
    r = requests.delete(f"{BASE}/questions/{question['id']}?force=true", headers=h, timeout=5)
    T.check(r.status_code == 204, "DELETE ?force=true → 204", f"Got {r.status_code}: {r.text[:200]}")

finally:
    # Úklid: smazat testovací dotazník (kaskádově i session/odpovědi).
    try:
        for qid in created:
            requests.delete(f"{BASE}/questionnaires/{qid}", headers=h, timeout=5)
    except Exception:
        pass

import sys
sys.exit(T.summary())

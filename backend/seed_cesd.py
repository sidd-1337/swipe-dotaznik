"""Seed druhého reálného nástroje: CES-D-10 dichotomická forma.

Vytvoří DVA dotazníky s IDENTICKÝMI 10 položkami (čisté srovnání režimů bez
konfoundu):
  A) "CES-D, sekvenční sběr": is_adaptive=False, všech 10 v pevném pořadí
  B) "CES-D, adaptivní sběr": is_adaptive=True, max_questions=6 (CAT)

Obě s allow_dk=False → respondent vidí jen ANO/NE (věrně dichotomické formě
CES-D; žádné „Nevím" → odpadá DK=missing skórování). Model 2PL (irt_guessing=0),
reverzní položky 5 a 8 mají záporné a + obrácené hrubé skóre. Parametry a/b jsou
PROVIZORNÍ (literaturou informované), k rekalibraci na sebraných datech.

NÁSTROJ NENÍ DIAGNOSTICKÝ, slouží k ověření swipe/CAT administrace.
Položky věrný překlad CES-D-10; před ostrým sběrem sladit s CZ HAPIEE/Klusáček.

Použití:
  python seed_cesd.py            # vytvoří (pokud už existují, varuje a skončí)
  python seed_cesd.py --reset    # smaže existující CES-D dotazníky a vytvoří znovu
"""
import os
import sys
import requests

BASE = os.getenv("SEED_BASE_URL", "http://127.0.0.1:8000/api/v1")
ADMIN_EMAIL = os.getenv("SEED_ADMIN_EMAIL", "admin@swipedotaznik.cz")
ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "admin123")
FRONTEND_URL = os.getenv("SEED_FRONTEND_URL", "http://localhost:3000")

RESET = "--reset" in sys.argv

# Form fields: minimální, pro srovnání kohort (stejné u obou dotazníků).
FIELDS = [
    {"field_label": "Věk", "field_type": "number", "is_required": True, "placeholder": "Např. 35", "order_index": 1},
    {"field_label": "Pohlaví", "field_type": "dropdown", "is_required": True, "placeholder": "Vyberte", "order_index": 2,
     "options": {"choices": ["Muž", "Žena", "Jiné", "Nechci uvádět"]}},
]

# CES-D-10 (Boston short form; dichotomie Kohout et al. 1993). Časový rámec:
# „během uplynulého týdne". score_yes/score_no = hrubé skóre (depresivní směr = 1);
# reverzní položky (5, 8) mají yes=0/no=1 a záporné a. irt_guessing=0 (2PL).
ITEMS = [
    {"text": "Trápily mě věci, které mě obvykle netrápí.", "score_yes": 1, "score_no": 0, "irt_discrimination": 1.2, "irt_difficulty": -0.3},
    {"text": "Měl(a) jsem problém soustředit se na to, co dělám.", "score_yes": 1, "score_no": 0, "irt_discrimination": 1.3, "irt_difficulty": -0.1},
    {"text": "Cítil(a) jsem se sklíčeně až skleslo.", "score_yes": 1, "score_no": 0, "irt_discrimination": 2.0, "irt_difficulty": 0.4},
    {"text": "Měl(a) jsem pocit, že všechno, co dělám, mě stojí velké úsilí.", "score_yes": 1, "score_no": 0, "irt_discrimination": 1.4, "irt_difficulty": -0.2},
    {"text": "Hleděl(a) jsem s nadějí do budoucnosti.", "score_yes": 0, "score_no": 1, "irt_discrimination": -1.5, "irt_difficulty": 0.0},
    {"text": "Cítil(a) jsem strach nebo obavy.", "score_yes": 1, "score_no": 0, "irt_discrimination": 1.5, "irt_difficulty": 0.5},
    {"text": "Můj spánek byl neklidný.", "score_yes": 1, "score_no": 0, "irt_discrimination": 1.1, "irt_difficulty": -0.1},
    {"text": "Byl(a) jsem šťastný(á).", "score_yes": 0, "score_no": 1, "irt_discrimination": -1.7, "irt_difficulty": 0.2},
    {"text": "Cítil(a) jsem se osamělý(á).", "score_yes": 1, "score_no": 0, "irt_discrimination": 1.6, "irt_difficulty": 0.6},
    {"text": "Nemohl(a) jsem se „rozhýbat\" a dát se do činnosti.", "score_yes": 1, "score_no": 0, "irt_discrimination": 1.4, "irt_difficulty": 0.3},
]

DESCRIPTION = (
    "Krátká dichotomická forma CES-D-10 (depresivní symptomatologie za uplynulý "
    "týden). Odpovídá se ano/ne. Slouží k ověření swipe administrace a adaptivního "
    "testování. NENÍ diagnostický nástroj. Parametry položek jsou provizorní "
    "(k rekalibraci na sebraných datech)."
)

QUESTIONNAIRES = [
    {"title": "CES-D, sekvenční sběr", "is_adaptive": False, "max_questions": None},
    {"title": "CES-D, adaptivní sběr", "is_adaptive": True, "max_questions": 6},
]


def main():
    r = requests.post(f"{BASE}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=10)
    r.raise_for_status()
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    print("Logged in OK")

    titles = {c["title"] for c in QUESTIONNAIRES}
    existing = [q for q in requests.get(f"{BASE}/questionnaires", headers=h, timeout=10).json() if q["title"] in titles]
    if existing:
        if not RESET:
            print(f"[ABORT] Už existuje {len(existing)} CES-D dotazník(ů). Spusť s --reset pro přeseedování.")
            for q in existing:
                print(f"  - {q['title']} ({q['id']}, {q['session_count']} odpovědí)")
            sys.exit(1)
        for q in existing:
            requests.delete(f"{BASE}/questionnaires/{q['id']}", headers=h, timeout=10)
            print(f"  smazán starý: {q['title']} ({q['id']})")

    for cfg in QUESTIONNAIRES:
        q = requests.post(f"{BASE}/questionnaires", headers=h, json={
            "title": cfg["title"],
            "description": DESCRIPTION,
            "is_adaptive": cfg["is_adaptive"],
            "max_questions": cfg["max_questions"],
            "allow_dk": False,
        }, timeout=10).json()
        qid = q["id"]
        print(f"\nDotazník: {cfg['title']} -> {qid} (allow_dk={q['allow_dk']})")

        for f in FIELDS:
            requests.post(f"{BASE}/questionnaires/{qid}/form-fields", headers=h, json=f, timeout=10)

        for i, item in enumerate(ITEMS, start=1):
            payload = {**item, "order_index": i, "score_unknown": 0, "irt_model": "2PL", "irt_guessing": 0.0}
            rr = requests.post(f"{BASE}/questionnaires/{qid}/questions", headers=h, json=payload, timeout=10)
            print(f"  Q{i:2d}: {rr.status_code} - {item['text'][:50]}")

        detail = requests.get(f"{BASE}/questionnaires/{qid}", headers=h, timeout=10).json()
        print(f"  Odkaz: {FRONTEND_URL}/cs/q/{detail['share_token']}")

    print("\nHotovo. Pro populační simulaci (úspora položek adaptivní vs sekvenční):")
    print('  python scripts/seed_simulated_respondents.py --questionnaire-title="CES-D, adaptivní sběr" --n=500 --theta-normal')
    print('  python scripts/seed_simulated_respondents.py --questionnaire-title="CES-D, sekvenční sběr" --n=500 --theta-normal')


if __name__ == "__main__":
    main()

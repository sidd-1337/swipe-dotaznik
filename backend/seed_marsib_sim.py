"""Seed MaRs-IB jako SIMULAČNÍ CAT benchmark (NE reálný nástroj).

384 publikovaných 3PL parametrů z github.com/ndawlab/mars-irt (MIT, Zorowitz et al. 2023),
soubor tutorials/stats.csv. Položky jsou jen placeholdery ("MaRs-IB #NNN"), bez obrázků a obsahu:
CAT engine i populační simulace čtou výhradně a/b/c, ne text (viz claudecode/dotaznik-rozhodnuti-seed-plan §3b).

Vytvoří DVA dotazníky se stejnými 384 položkami:
  - adaptivní  (is_adaptive=True)   pro CAT,
  - sekvenční  (is_adaptive=False)  jako srovnání při stejné délce (max_questions).

Po naseedování pustit populační simulaci, např.:
  python scripts/seed_simulated_respondents.py --questionnaire-title="adaptivní" --n=500
  python scripts/seed_simulated_respondents.py --questionnaire-title="sekvenční" --n=500
(seed_simulated_respondents.py PROFILES jsou laděné na burnout θ; pro MaRs-IB lze upravit na N(0,1).)

POZOR: čistě simulační benchmark. Data generuje 3PL model, který engine pak fituje (kruhové),
c je vendor-fixní 0.25 (ne odhad). V práci rámovat jako ověření adaptivní logiky, ne empirii MaRs-IB,
a odlišit od reálných CES-D-10 dat. Citovat Zorowitz et al. (2023).

ponytail: re-run vytvoří DUPLICITNÍ dotazníky (stejně jako seed_demo.py); idempotenci neřeším, smazat ručně v adminu.
"""
import argparse
import csv
import os
import sys

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
PARAMS_CSV = os.path.join(HERE, "marsib_params.csv")
PARAMS_URL = "https://raw.githubusercontent.com/ndawlab/mars-irt/main/tutorials/stats.csv"

BASE = os.getenv("SEED_BASE_URL", "http://127.0.0.1:8000/api/v1")
ADMIN_EMAIL = os.getenv("SEED_ADMIN_EMAIL", "admin@swipedotaznik.cz")
ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "admin123")
FRONTEND_URL = os.getenv("SEED_FRONTEND_URL", "http://localhost:3000")

EXPECTED_ROWS = 384


def load_params():
    """Vrátí seznam dictů {item_id, a, b, c}. Stáhne CSV, pokud chybí."""
    if not os.path.exists(PARAMS_CSV):
        print(f"marsib_params.csv chybí, stahuji z {PARAMS_URL}")
        r = requests.get(PARAMS_URL, timeout=30)
        r.raise_for_status()
        with open(PARAMS_CSV, "w", encoding="utf-8", newline="") as f:
            f.write(r.text)

    items = []
    with open(PARAMS_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            items.append({
                "item_id": int(row["item_id"]),
                "a": float(row["alpha"]),    # diskriminace
                "b": float(row["beta"]),     # obtížnost
                "c": float(row["gamma"]),    # pseudo-guessing (fixní)
            })

    # ponytail-check: invarianty, na kterých závisí simulace CAT
    assert len(items) == EXPECTED_ROWS, f"čekáno {EXPECTED_ROWS} položek, načteno {len(items)}"
    assert all(it["a"] > 0 for it in items), "diskriminace musí být kladná"
    assert all(-5 < it["b"] < 5 for it in items), "obtížnost mimo rozumný rozsah"
    assert all(it["c"] == 0.25 for it in items), "MaRs-IB guessing je fixní 0.25"
    return items


def to_question(it):
    return {
        "text": f"MaRs-IB #{it['item_id']:03d}",  # placeholder, obsah se nepoužívá
        "order_index": it["item_id"],
        "score_yes": 1, "score_no": 0, "score_unknown": 0,  # irelevantní pro simulaci
        "irt_discrimination": it["a"],
        "irt_difficulty": it["b"],
        "irt_guessing": it["c"],
    }


def seed_questionnaire(headers, title, is_adaptive, max_q, questions):
    q = requests.post(f"{BASE}/questionnaires", json={
        "title": title,
        "description": (
            "Simulační CAT benchmark nad 384 publikovanými 3PL parametry MaRs-IB "
            "(Zorowitz et al. 2023, MIT). Položky jsou placeholdery; slouží jen k testování "
            "adaptivní logiky populační simulací, NE k reálnému měření."
        ),
        "is_adaptive": is_adaptive,
        "max_questions": max_q,
    }, headers=headers)
    q.raise_for_status()
    qid = q.json()["id"]
    print(f"Dotazník '{title}' (adaptive={is_adaptive}, max_q={max_q}) -> {qid}")

    for i, qd in enumerate(questions, 1):
        r = requests.post(f"{BASE}/questionnaires/{qid}/questions", json=qd, headers=headers)
        r.raise_for_status()
        if i % 50 == 0 or i == len(questions):
            print(f"  ... {i}/{len(questions)} položek")

    detail = requests.get(f"{BASE}/questionnaires/{qid}", headers=headers).json()
    print(f"  Odkaz: {FRONTEND_URL}/cs/q/{detail['share_token']}")
    return qid


def main():
    ap = argparse.ArgumentParser(description="Seed MaRs-IB simulačního CAT benchmarku.")
    ap.add_argument("--max-questions", type=int, default=30,
                    help="délka testu pro oba režimy (default 30; sekvenční vezme prvních N dle order_index)")
    ap.add_argument("--dry-run", action="store_true",
                    help="jen načti a zvaliduj parametry, neseeduj (offline)")
    args = ap.parse_args()

    items = load_params()
    questions = [to_question(it) for it in items]
    b = [it["b"] for it in items]
    a = [it["a"] for it in items]
    print(f"Nacteno {len(items)} polozek | b v [{min(b):.2f}, {max(b):.2f}] | a prumer {sum(a)/len(a):.2f} | c=0.25 fix")

    if args.dry_run:
        print("dry-run: parametry OK, neseeduji.")
        return

    r = requests.post(f"{BASE}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    if r.status_code != 200:
        sys.exit(f"Login selhal ({r.status_code}). Nastav SEED_ADMIN_PASSWORD. {r.text[:200]}")
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    print("Přihlášeno OK")

    seed_questionnaire(headers, "MaRs-IB SIM (adaptivní)", True, args.max_questions, questions)
    seed_questionnaire(headers, "MaRs-IB SIM (sekvenční)", False, args.max_questions, questions)
    print("\nHotovo. Dál: scripts/seed_simulated_respondents.py --questionnaire-title=\"adaptivní\" --n=500")


if __name__ == "__main__":
    main()

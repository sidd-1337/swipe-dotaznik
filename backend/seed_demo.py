"""Create a demo burnout screening questionnaire."""
import os
import requests

BASE = os.getenv("SEED_BASE_URL", "http://127.0.0.1:8000/api/v1")
ADMIN_EMAIL = os.getenv("SEED_ADMIN_EMAIL", "admin@swipedotaznik.cz")
ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "admin123")
FRONTEND_URL = os.getenv("SEED_FRONTEND_URL", "http://localhost:3000")

# 1. Login
r = requests.post(f"{BASE}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
token = r.json()["access_token"]
h = {"Authorization": f"Bearer {token}"}
print("Logged in OK")

# 2. Create questionnaire
q = requests.post(f"{BASE}/questionnaires", json={
    "title": "Screening syndromu vyhoření (Burnout)",
    "description": "Krátký screeningový dotazník zaměřený na identifikaci příznaků syndromu vyhoření. Dotazník vychází z konceptu Maslach Burnout Inventory a hodnotí tři klíčové dimenze: emocionální vyčerpání, depersonalizaci a sníženou osobní výkonnost. Adaptivní algoritmus (IRT) vybírá nejrelevantnější otázky na základě dosavadních odpovědí.",
    "is_adaptive": True,
    "max_questions": 15
}, headers=h)
qid = q.json()["id"]
print(f"Questionnaire created: {qid}")

# 3. Create form fields
fields = [
    {"field_label": "Věk", "field_type": "number", "is_required": True, "placeholder": "Např. 35", "order_index": 1},
    {"field_label": "Pohlaví", "field_type": "dropdown", "is_required": True, "placeholder": "Vyberte", "order_index": 2, "options": {"choices": ["Muž", "Žena", "Jiné", "Nechci uvádět"]}},
    {"field_label": "Obor zaměstnání", "field_type": "text", "is_required": True, "placeholder": "Např. IT, zdravotnictví, školství...", "order_index": 3},
    {"field_label": "Délka praxe (roky)", "field_type": "number", "is_required": False, "placeholder": "Např. 10", "order_index": 4},
]
for f in fields:
    r = requests.post(f"{BASE}/questionnaires/{qid}/form-fields", json=f, headers=h)
    print(f"  Field: {f['field_label']} -> {r.status_code}")

# 4. Create questions
questions = [
    # === EMOCIONÁLNÍ VYČERPÁNÍ ===
    {"text": "Cítíte se na konci pracovního dne zcela vyčerpaný/á?", "order_index": 1, "score_yes": 3, "score_no": 0, "score_unknown": 1, "irt_difficulty": -0.5, "irt_discrimination": 1.5, "irt_guessing": 0.05},
    {"text": "Máte pocit, že práce z vás vysává veškerou energii?", "order_index": 2, "score_yes": 3, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.0, "irt_discrimination": 1.8, "irt_guessing": 0.05},
    {"text": "Probouzíte se ráno s pocitem únavy a neochoty jít do práce?", "order_index": 3, "score_yes": 3, "score_no": 0, "score_unknown": 1.5, "irt_difficulty": 0.3, "irt_discrimination": 1.6, "irt_guessing": 0.05},
    {"text": "Cítíte se frustrovaný/á ze své práce?", "order_index": 4, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": -0.2, "irt_discrimination": 1.4, "irt_guessing": 0.05},
    {"text": "Máte pocit, že pracujete příliš tvrdě a už nemáte sílu pokračovat?", "order_index": 5, "score_yes": 3, "score_no": 0, "score_unknown": 1.5, "irt_difficulty": 0.5, "irt_discrimination": 1.7, "irt_guessing": 0.05},
    {"text": "Cítíte se emočně vyprahlý/á?", "order_index": 6, "score_yes": 3, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.8, "irt_discrimination": 2.0, "irt_guessing": 0.05},
    {"text": "Zažíváte pocity bezmoci v souvislosti s prací?", "order_index": 7, "score_yes": 3, "score_no": 0, "score_unknown": 1.5, "irt_difficulty": 1.0, "irt_discrimination": 1.9, "irt_guessing": 0.05},
    # === DEPERSONALIZACE ===
    {"text": "Přistihli jste se, že jednáte s kolegy nebo klienty neosobně?", "order_index": 8, "score_yes": 3, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.4, "irt_discrimination": 1.6, "irt_guessing": 0.05},
    {"text": "Máte pocit, že vás práce s lidmi stále více zatěžuje?", "order_index": 9, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.1, "irt_discrimination": 1.5, "irt_guessing": 0.05},
    {"text": "Pochybujete o smysluplnosti své práce?", "order_index": 10, "score_yes": 3, "score_no": 0, "score_unknown": 1.5, "irt_difficulty": 0.6, "irt_discrimination": 1.8, "irt_guessing": 0.05},
    {"text": "Pociťujete cynismus nebo lhostejnost vůči problémům druhých?", "order_index": 11, "score_yes": 3, "score_no": 0, "score_unknown": 1, "irt_difficulty": 1.2, "irt_discrimination": 2.0, "irt_guessing": 0.05},
    {"text": "Máte tendenci se v práci izolovat od ostatních?", "order_index": 12, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.7, "irt_discrimination": 1.5, "irt_guessing": 0.05},
    {"text": "Je pro vás stále těžší projevit empatii v práci?", "order_index": 13, "score_yes": 3, "score_no": 0, "score_unknown": 1.5, "irt_difficulty": 1.0, "irt_discrimination": 1.9, "irt_guessing": 0.05},
    # === SNÍŽENÁ OSOBNÍ VÝKONNOST ===
    {"text": "Máte pocit, že ve své práci dosahujete méně než dříve?", "order_index": 14, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.0, "irt_discrimination": 1.4, "irt_guessing": 0.05},
    {"text": "Ztrácíte schopnost soustředit se na pracovní úkoly?", "order_index": 15, "score_yes": 3, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.3, "irt_discrimination": 1.6, "irt_guessing": 0.05},
    {"text": "Pochybujete o svých profesních schopnostech?", "order_index": 16, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.5, "irt_discrimination": 1.5, "irt_guessing": 0.05},
    {"text": "Máte pocit, že vaše práce nemá pozitivní dopad?", "order_index": 17, "score_yes": 3, "score_no": 0, "score_unknown": 1.5, "irt_difficulty": 0.9, "irt_discrimination": 1.8, "irt_guessing": 0.05},
    {"text": "Přestáváte mít radost z pracovních úspěchů?", "order_index": 18, "score_yes": 3, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.7, "irt_discrimination": 1.7, "irt_guessing": 0.05},
    {"text": "Máte problém s dokončováním úkolů, které jste dříve zvládali snadno?", "order_index": 19, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.6, "irt_discrimination": 1.5, "irt_guessing": 0.05},
    # === FYZICKÉ PŘÍZNAKY ===
    {"text": "Trpíte častými bolestmi hlavy nebo napětím v těle?", "order_index": 20, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": -0.3, "irt_discrimination": 1.3, "irt_guessing": 0.05},
    {"text": "Máte problémy se spánkem (nespavost, časté buzení)?", "order_index": 21, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": -0.1, "irt_discrimination": 1.4, "irt_guessing": 0.05},
    {"text": "Změnil se váš vztah k jídlu (přejídání nebo nechutenství)?", "order_index": 22, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.2, "irt_discrimination": 1.3, "irt_guessing": 0.05},
    {"text": "Cítíte fyzickou únavu i po odpočinku?", "order_index": 23, "score_yes": 3, "score_no": 0, "score_unknown": 1.5, "irt_difficulty": 0.4, "irt_discrimination": 1.6, "irt_guessing": 0.05},
    # === SOCIÁLNÍ DOPADY ===
    {"text": "Má vaše pracovní vytížení negativní dopad na osobní vztahy?", "order_index": 24, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.3, "irt_discrimination": 1.5, "irt_guessing": 0.05},
    {"text": "Vyhýbáte se sociálním aktivitám kvůli únavě z práce?", "order_index": 25, "score_yes": 2, "score_no": 0, "score_unknown": 1, "irt_difficulty": 0.5, "irt_discrimination": 1.5, "irt_guessing": 0.05},
]

for q_data in questions:
    r = requests.post(f"{BASE}/questionnaires/{qid}/questions", json=q_data, headers=h)
    print(f"  Q{q_data['order_index']:2d}: {r.status_code} - {q_data['text'][:55]}...")

# 5. Get share token
q_detail = requests.get(f"{BASE}/questionnaires/{qid}", headers=h).json()
print(f"\nDone! Share token: {q_detail['share_token']}")
print(f"Respondent link: {FRONTEND_URL}/cs/q/{q_detail['share_token']}")
print(f"\nRailway tip: railway run --service backend python seed_demo.py")
print(f"  with env: SEED_ADMIN_PASSWORD=<heslo> SEED_FRONTEND_URL=https://<frontend>.up.railway.app")

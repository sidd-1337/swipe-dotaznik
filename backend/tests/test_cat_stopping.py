"""
Test: SEM-based stopping pro adaptivní CAT (variabilní délka testu).

Ověřuje:
- standard_error(answered, θ) = 1/√(Σ Fisherova informace)
- SE klesá s přibývajícími položkami a je +inf při nulové informaci
  (prázdná banka / neinformativní položky)
- kombinované stop-pravidlo (zrcadlí get_next_question i simulate_one):
  banka s vysokým a zastaví dřív než max_questions, banka s nízkou informací
  dojede až na tvrdý strop max_questions
- min-items guard: test se neukončí před cat_min_items položkami, i když SE
  už klesl pod práh (jinak by vysoce diskriminující banka skončila po 1–3 pol.)
"""

import math
from test_helpers import TestRunner

T = TestRunner("cat_stopping")

from app.config import settings
from app.services.irt_service import (
    ci_classifies,
    classify,
    fisher_information,
    should_stop_adaptive,
    standard_error,
)


class Item:
    """Minimální náhrada modelu Question, jen IRT parametry, které
    standard_error čte (duck typing). Nepotřebuje DB ani odpovědi: SE závisí
    pouze na parametrech administrovaných položek a aktuálním θ."""

    def __init__(self, a, b, c):
        self.irt_discrimination = a
        self.irt_difficulty = b
        self.irt_guessing = c


def stop_count(bank, theta, threshold, min_items, max_items, cut_points=None, ci_multiplier=1.65):
    """Smyčka nad bankou, rozhodnutí o zastavení dělá skutečná funkce
    should_stop_adaptive (tu samou používá get_next_question i simulace).

    Administruje položky v pořadí a vrací počet odpovězených položek v okamžiku
    ukončení: tvrdý strop max_items (mimo should_stop_adaptive) NEBO stop-pravidlo.
    """
    administered = []
    for i, item in enumerate(bank, start=1):
        administered.append(item)
        if i >= max_items:
            return i  # tvrdý horní strop
        se = standard_error(administered, theta)
        classified = ci_classifies(theta, se, cut_points, ci_multiplier)
        if should_stop_adaptive(i, se, classified, min_items, threshold):
            return i
    return len(bank)


THETA = 0.0
MAX_Q = 35  # stejný strop jako naseedované MaRs-IB SIM dotazníky

# ══════════════════════════════════════════════════════════════
T.section("TEST 1: standard_error = 1/√ΣI a klesá s počtem položek")
# ══════════════════════════════════════════════════════════════

T.subsection("1a: shoda s analytickým 1/√ΣI a monotónní pokles")

bank = [Item(1.5, 0.0, 0.2) for _ in range(10)]
for k in range(1, len(bank) + 1):
    items = bank[:k]
    total_I = sum(
        fisher_information(THETA, it.irt_discrimination, it.irt_difficulty, it.irt_guessing)
        for it in items
    )
    manual = 1.0 / math.sqrt(total_I)
    se = standard_error(items, THETA)
    T.check(
        abs(se - manual) < 1e-10,
        f"SE({k:2d} pol.) = 1/√ΣI = {manual:.4f}: got {se:.4f}",
        f"SE mismatch při {k} pol.: expected {manual:.6f}, got {se:.6f}",
    )

ses = [standard_error(bank[:k], THETA) for k in range(1, len(bank) + 1)]
monotone = all(ses[i] > ses[i + 1] for i in range(len(ses) - 1))
T.check(
    monotone,
    f"SE monotónně klesá: {[f'{s:.3f}' for s in ses]}",
    f"SE neklesá monotónně: {[f'{s:.3f}' for s in ses]}",
)

T.subsection("1b: degenerované případy → +inf (stop-pravidlo nikdy nespustí předčasně)")

T.check(
    standard_error([], THETA) == float("inf"),
    "SE prázdné banky = +inf",
    f"Expected +inf, got {standard_error([], THETA)}",
)

zero_info = [Item(0.0, 0.0, 0.0) for _ in range(5)]  # a=0 → Fisherova info = 0
se_zero = standard_error(zero_info, THETA)
T.check(
    se_zero == float("inf"),
    "SE banky s nulovou informací (a=0) = +inf",
    f"Expected +inf, got {se_zero}",
)

# ══════════════════════════════════════════════════════════════
T.section("TEST 2: variabilní délka; vysoké a zastaví dřív, nízká informace dojede na strop")
# ══════════════════════════════════════════════════════════════

thr = settings.cat_se_stop_threshold
min_items = settings.cat_min_items

T.subsection(f"2a: vysoce informativní banka zastaví před max_questions (práh SE={thr}, min={min_items})")

high_a = [Item(2.5, 0.0, 0.1) for _ in range(MAX_Q)]
n_high = stop_count(high_a, THETA, thr, min_items, MAX_Q)
T.check(
    min_items <= n_high < MAX_Q,
    f"vysoké a (=2.5): test zastaví po {n_high} pol. (≥{min_items} a <{MAX_Q})",
    f"Očekáván stop v [{min_items}, {MAX_Q}), got {n_high}",
)

T.subsection("2b: málo informativní banka dojede na tvrdý strop max_questions")

low_info = [Item(0.3, 0.0, 0.2) for _ in range(MAX_Q)]
n_low = stop_count(low_info, THETA, thr, min_items, MAX_Q)
T.check(
    n_low == MAX_Q,
    f"nízké a (=0.3): SE nikdy neklesne pod práh → dojede na strop {MAX_Q} (got {n_low})",
    f"Očekáván stop na stropu {MAX_Q}, got {n_low}",
)

# Doložení rozdílu: adaptivita reálně šetří položky jen u informativní banky.
T.detail(f"úspora položek u informativní banky: {MAX_Q} − {n_high} = {MAX_Q - n_high} pol.")

# ══════════════════════════════════════════════════════════════
T.section("TEST 3: min-items guard (povinný, recenze B.3)")
# ══════════════════════════════════════════════════════════════

# Extrémně diskriminující banka: bez guardu by SE spadl pod práh už po pár pol.
very_high = [Item(4.0, 0.0, 0.0) for _ in range(MAX_Q)]

T.subsection("3a: bez guardu by banka skončila předčasně")

below_min = max(1, min_items - 1)
se_below_min = standard_error(very_high[:below_min], THETA)
T.check(
    se_below_min < thr,
    f"SE už po {below_min} pol. = {se_below_min:.3f} < práh {thr} → bez guardu by test skončil dřív",
    f"Banka není dost informativní pro test guardu: SE({below_min})={se_below_min:.3f} ≥ {thr}",
)

T.subsection("3b: guard drží minimální délku")

n_vh = stop_count(very_high, THETA, thr, min_items, MAX_Q)
T.check(
    n_vh >= min_items,
    f"i u extrémně vysokého a test administruje ≥ cat_min_items: stop po {n_vh} (≥{min_items})",
    f"Guard selhal: stop po {n_vh} < cat_min_items={min_items}",
)

# ══════════════════════════════════════════════════════════════
T.section("TEST 4: cut-point klasifikace (screening dle CATO/Thompson 2009)")
# ══════════════════════════════════════════════════════════════

T.subsection("4a: classify, zařazení θ dle cut-pointu")

LABELS = ["stabilní", "zvýšený"]
T.check(classify(-1.0, [0.0], LABELS) == (0, "stabilní"),
        "θ=−1 pod cut-pointem 0 → (0, 'stabilní')", f"got {classify(-1.0, [0.0], LABELS)}")
T.check(classify(0.5, [0.0], LABELS) == (1, "zvýšený"),
        "θ=0.5 nad cut-pointem 0 → (1, 'zvýšený')", f"got {classify(0.5, [0.0], LABELS)}")
T.check(classify(0.0, [0.0], LABELS) == (1, "zvýšený"),
        "θ=0 na cut-pointu → horní kategorie (>=)", f"got {classify(0.0, [0.0], LABELS)}")
T.check(classify(0.0, None) is None, "bez cut-pointů → None (klasifikace vypnutá)",
        f"got {classify(0.0, None)}")
# víc cut-pointů → víc kategorií
T.check(classify(1.5, [-1.0, 1.0])[0] == 2, "tři pásma: θ=1.5 → index 2", "špatný index")

T.subsection("4b: ci_classifies, ukončení, když interval θ neprotíná cut-point")

# θ=1.0, SE=0.3, k=1.65 → CI [0.505, 1.495] celé nad 0 → lze zařadit
T.check(ci_classifies(1.0, 0.3, [0.0], 1.65),
        "CI [0.505,1.495] neprotíná cut-point 0 → stop+zařadit", "mělo zařadit")
# θ=0.1, SE=0.3 → CI [-0.395, 0.595] přes 0 → nelze, pokračuj
T.check(not ci_classifies(0.1, 0.3, [0.0], 1.65),
        "CI [-0.395,0.595] protíná cut-point 0 → pokračovat", "nemělo zařadit")
# degenerované: SE=inf nebo bez cut-pointů → nikdy nezařadí
T.check(not ci_classifies(1.0, float("inf"), [0.0], 1.65), "SE=inf → nezařadí", "chyba")
T.check(not ci_classifies(1.0, 0.1, None, 1.65), "bez cut-pointů → nezařadí", "chyba")
# screening je efektivnější než přesnost: u jasného případu zařadí dřív, než SE<práh
# (θ=2.0, SE=0.5 → CI [1.175,2.825] nad 0 → zařadí, ač SE 0.5 > práh 0.32)
T.check(ci_classifies(2.0, 0.5, [0.0], 1.65) and 0.5 > settings.cat_se_stop_threshold,
        "jasný případ: zařadí při SE=0.5 (> práh 0.32) → screening šetří položky",
        "screening nezařadil dřív")

# ══════════════════════════════════════════════════════════════
T.section("TEST 5: should_stop_adaptive, konfigurovatelný práh SE per dotazník")
# ══════════════════════════════════════════════════════════════

T.subsection("5a: čistá funkce")

T.check(not should_stop_adaptive(4, 0.01, True, 5, 0.32),
        "n < min_items → nikdy nezastaví (ani při klasifikaci a SE≈0)", "guard selhal")
T.check(should_stop_adaptive(5, 0.31, False, 5, 0.32), "SE < práh po min_items → stop", "nezastavilo")
T.check(not should_stop_adaptive(5, 0.32, False, 5, 0.32), "SE == práh → pokračuje (přísná nerovnost)", "zastavilo")
T.check(should_stop_adaptive(5, 0.9, True, 5, 0.32), "klasifikace zastaví i při vysokém SE", "nezastavilo")
T.check(not should_stop_adaptive(30, 0.001, False, 5, None), "práh None: přesnost vypnuta", "zastavilo")
T.check(should_stop_adaptive(30, 0.9, True, 5, None), "práh None: klasifikace stále zastaví", "nezastavilo")

T.subsection("5b: vlastní práh na stejné bance")

n_default = stop_count(high_a, THETA, 0.32, min_items, MAX_Q)
n_loose = stop_count(high_a, THETA, 0.5, min_items, MAX_Q)
T.check(n_loose < n_default,
        f"vysoké a: práh 0.5 zastaví dřív než 0.32 ({n_loose} vs {n_default})",
        f"Očekáván dřívější stop: 0.5 → {n_loose}, 0.32 → {n_default}")
mid_bank = [Item(1.2, 0.0, 0.1) for _ in range(MAX_Q)]
n_mid_loose = stop_count(mid_bank, THETA, 0.5, min_items, MAX_Q)
n_mid_default = stop_count(mid_bank, THETA, 0.32, min_items, MAX_Q)
T.check(n_mid_loose < n_mid_default,
        f"střední banka: práh 0.5 → {n_mid_loose} < práh 0.32 → {n_mid_default}",
        f"Očekáváno 0.5 < 0.32, got {n_mid_loose} vs {n_mid_default}")

T.subsection("5c: práh None dojede na strop, klasifikace stále zastaví")

n_none = stop_count(high_a, THETA, None, min_items, MAX_Q)
T.check(n_none == MAX_Q, f"None: SE se ignoruje, dojede na strop {MAX_Q} (got {n_none})",
        f"Očekáván strop {MAX_Q}, got {n_none}")
n_none_cls = stop_count(high_a, 2.0, None, min_items, MAX_Q, cut_points=[0.0])
T.check(min_items <= n_none_cls < MAX_Q,
        f"None + cut-point: klasifikace zastaví po {n_none_cls} pol.",
        f"Očekáván stop klasifikací, got {n_none_cls}")

T.subsection("5d: min-items guard drží i s vlastním prahem")

n_vh_loose = stop_count(very_high, THETA, 0.9, min_items, MAX_Q)
T.check(n_vh_loose == min_items, f"práh 0.9 na extrémní bance: stop přesně po {min_items} (got {n_vh_loose})",
        f"Guard selhal: {n_vh_loose}")

T.subsection("5e: schéma se_stop_threshold (0 < x <= 1, None povoleno)")

from pydantic import ValidationError
from app.schemas.questionnaire import QuestionnaireCreate, QuestionnaireUpdate


def _accepts(schema, value):
    kw = {"title": "t"} if schema is QuestionnaireCreate else {}
    try:
        schema(se_stop_threshold=value, **kw)
        return True
    except ValidationError:
        return False


for schema in (QuestionnaireCreate, QuestionnaireUpdate):
    nm = schema.__name__
    T.check(_accepts(schema, 1.0) and _accepts(schema, None) and _accepts(schema, 0.325),
            f"{nm}: 1.0, 0.325 a None přijato", f"{nm}: platná hodnota odmítnuta")
    T.check(not _accepts(schema, 1.01) and not _accepts(schema, 0) and not _accepts(schema, float("inf")),
            f"{nm}: 1.01, 0 a inf odmítnuto", f"{nm}: neplatná hodnota přijata")

T.summary()

"""
Test: DK responses are missing-at-random in IRT MLE.

Verifies:
- response_to_numeric returns None for 'dk' (filter signal);
- build_answer_dicts excludes DK answers from the output;
- estimate_theta is invariant under added DK answers, i.e. an equivalent yes/no
  profile produces the same estimate regardless of how many DKs surround it;
- estimate_theta([]) returns the prior (0.0); an all-DK respondent stays at
  the centre, which the `is_evaluable` flag later filters out at the
  analytics layer;
- DK answers do not contribute to the likelihood; Answer ORM rows remain
  stored, just ignored by the estimator.

Reference for the missing-at-random treatment of DK in dichotomous IRT:
Lord (1980); Mislevy & Wu (1996).

Pure-unit test, DB-independent.
"""
from test_helpers import TestRunner

T = TestRunner("dk_skip_irt")

from app.services.irt_service import (
    response_to_numeric,
    build_answer_dicts,
    estimate_theta,
)


# ══════════════════════════════════════════════════════════════
T.section("TEST: response_to_numeric")
# ══════════════════════════════════════════════════════════════

T.check(response_to_numeric("yes") == 1.0, "yes -> 1.0", f"Got {response_to_numeric('yes')}")
T.check(response_to_numeric("no") == 0.0, "no -> 0.0", f"Got {response_to_numeric('no')}")
T.check(response_to_numeric("dk") is None, "dk -> None (missing-at-random)", f"Got {response_to_numeric('dk')}")


# ══════════════════════════════════════════════════════════════
T.section("TEST: build_answer_dicts filters DK")
# ══════════════════════════════════════════════════════════════

class _MockQ:
    def __init__(self, a=1.5, b=0.0, c=0.05):
        self.irt_discrimination = a
        self.irt_difficulty = b
        self.irt_guessing = c


class _MockAnswer:
    def __init__(self, response, q=None):
        self.response = response
        self.question = q if q is not None else _MockQ()


# Pure DK -> empty
dk_only = [_MockAnswer("dk") for _ in range(5)]
T.check(build_answer_dicts(dk_only) == [], "5 DK odpovědí -> prázdný list", f"Got {build_answer_dicts(dk_only)}")

# Mixed: 2 yes, 3 dk, 1 no -> 3 dicts (yes/yes/no)
mixed = [
    _MockAnswer("yes"),
    _MockAnswer("dk"),
    _MockAnswer("yes"),
    _MockAnswer("dk"),
    _MockAnswer("dk"),
    _MockAnswer("no"),
]
dicts = build_answer_dicts(mixed)
T.check(len(dicts) == 3, f"6 odpovědí (2 yes + 3 dk + 1 no) -> 3 dicts: {len(dicts)}", f"Expected 3, got {len(dicts)}")
T.check(
    all(d["response"] in (0.0, 1.0) for d in dicts),
    f"Pouze yes(1.0)/no(0.0) v dicts: responses={[d['response'] for d in dicts]}",
    "Found non-binary response in build output",
)
T.check(
    [d["response"] for d in dicts] == [1.0, 1.0, 0.0],
    f"Pořadí zachováno: {[d['response'] for d in dicts]}",
    f"Order broken",
)

# Yes only -> all yes
yes_only = [_MockAnswer("yes") for _ in range(4)]
T.check(len(build_answer_dicts(yes_only)) == 4, "4 yes -> 4 dicts", f"Got {len(build_answer_dicts(yes_only))}")

# All-yes mixed with DKs at start, middle, end
yes_with_dks = [
    _MockAnswer("dk"),
    _MockAnswer("yes"),
    _MockAnswer("dk"),
    _MockAnswer("yes"),
    _MockAnswer("dk"),
]
dicts_with_dk = build_answer_dicts(yes_with_dks)
T.check(len(dicts_with_dk) == 2, "2 yes + 3 dk -> 2 dicts", f"Got {len(dicts_with_dk)}")
T.check(
    all(d["response"] == 1.0 for d in dicts_with_dk),
    "Only yes responses survive filter",
    "Non-yes leaked through",
)


# ══════════════════════════════════════════════════════════════
T.section("TEST: estimate_theta invariantní vůči DK")
# ══════════════════════════════════════════════════════════════

# Stejný yes/no profil, jen různý počet DK kolem -> stejný theta odhad
# (DK jsou filtrované v build_answer_dicts; estimate_theta dostane identické dicts).
core_yn = [_MockAnswer("yes"), _MockAnswer("no"), _MockAnswer("yes")]
yn_with_dks_v1 = [_MockAnswer("yes"), _MockAnswer("dk"), _MockAnswer("no"), _MockAnswer("dk"), _MockAnswer("yes")]
yn_with_dks_v2 = [
    _MockAnswer("dk"), _MockAnswer("yes"), _MockAnswer("dk"), _MockAnswer("dk"),
    _MockAnswer("no"), _MockAnswer("yes"), _MockAnswer("dk"), _MockAnswer("dk"),
    _MockAnswer("dk"), _MockAnswer("dk"),
]

theta_core = estimate_theta(build_answer_dicts(core_yn))
theta_v1 = estimate_theta(build_answer_dicts(yn_with_dks_v1))
theta_v2 = estimate_theta(build_answer_dicts(yn_with_dks_v2))

T.check(
    abs(theta_core - theta_v1) < 1e-9,
    f"Theta neměnné při přidání DK (varianta 1): core={theta_core:.6f} == v1={theta_v1:.6f}",
    f"Theta drifted: {theta_core} vs {theta_v1}",
)
T.check(
    abs(theta_core - theta_v2) < 1e-9,
    f"Theta neměnné při přidání 7 DK (varianta 2): core={theta_core:.6f} == v2={theta_v2:.6f}",
    f"Theta drifted: {theta_core} vs {theta_v2}",
)


# ══════════════════════════════════════════════════════════════
T.section("TEST: all-DK respondent -> theta = prior 0.0")
# ══════════════════════════════════════════════════════════════

# build_answer_dicts vrátí [] -> estimate_theta([]) -> 0.0 (prior). Tím
# je smysluplně odlišena „žádná informace o latentní vlastnosti" od
# skutečně neutrální vlastnosti; to v analytice řeší is_evaluable flag.
all_dk = [_MockAnswer("dk") for _ in range(15)]
theta_alldk = estimate_theta(build_answer_dicts(all_dk))
T.check(theta_alldk == 0.0, f"All-DK -> theta=0.0 (prior): {theta_alldk}", f"Expected 0.0, got {theta_alldk}")


# ══════════════════════════════════════════════════════════════
T.section("TEST: theta nezávislé na počtu DK kolem yes/no profilu")
# ══════════════════════════════════════════════════════════════

# 10 yes + 5 dk musí dát stejnou theta jako 10 yes (DK je missing).
ten_yes = [_MockAnswer("yes") for _ in range(10)]
ten_yes_five_dk = ten_yes + [_MockAnswer("dk") for _ in range(5)]

t_pure = estimate_theta(build_answer_dicts(ten_yes))
t_with_dk = estimate_theta(build_answer_dicts(ten_yes_five_dk))

T.check(
    t_pure == t_with_dk,
    f"10 yes ≡ 10 yes + 5 dk: {t_pure:.4f} == {t_with_dk:.4f}",
    f"DK leaked into likelihood: {t_pure} vs {t_with_dk}",
)

# Sanity: theta po 10 yes je výrazně kladná (high latent trait)
T.check(t_pure > 1.0, f"10 yes -> theta vysoké: {t_pure:.4f} > 1.0", f"Expected > 1.0, got {t_pure}")


T.summary()

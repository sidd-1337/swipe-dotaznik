"""
IRT (Item Response Theory) adaptive algorithm.

Uses a 3-Parameter Logistic (3PL) model for item selection
and Maximum Likelihood Estimation (MLE) for ability (theta) estimation.

3PL model: P(theta) = c + (1 - c) / (1 + exp(-a * (theta - b)))
  - a: discrimination (how well the item differentiates)
  - b: difficulty (where on the theta scale the item is most informative)
  - c: guessing (lower asymptote / chance of correct answer by guessing)

Fisher Information (Embretson & Reise 2000, Eq. 4.20; Lord 1980):
    I(theta) = a^2 * (P - c)^2 * (1 - P) / [(1 - c)^2 * P]
  - Used to select the most informative next item at current theta.
"""

import numpy as np
from scipy.optimize import minimize_scalar

from app.models.answer import Answer
from app.models.question import Question


def probability_3pl(theta: float, a: float, b: float, c: float) -> float:
    """Calculate probability of correct/positive response under 3PL model."""
    exponent = -a * (theta - b)
    exponent = np.clip(exponent, -500, 500)
    return c + (1 - c) / (1 + np.exp(exponent))


def fisher_information(theta: float, a: float, b: float, c: float) -> float:
    """Calculate Fisher Information for an item at a given theta.

    Standard 3PL Fisher information (Embretson & Reise 2000, Eq. 4.20; Lord 1980):
        I(theta) = a^2 * (P - c)^2 * (1 - P) / [(1 - c)^2 * P]

    Derivation: I(theta) = [P'(theta)]^2 / [P * (1 - P)] where
        P'(theta) = a * (P - c) * (1 - P) / (1 - c)
    """
    p = probability_3pl(theta, a, b, c)
    if p <= c or p >= 1.0:
        return 0.0
    numerator = a**2 * (p - c) ** 2 * (1 - p)
    denominator = (1 - c) ** 2 * p
    if denominator == 0:
        return 0.0
    return numerator / denominator


def standard_error(answered_questions: list[Question], theta: float) -> float:
    """Standard error of the theta estimate over the answered items.

    SE(theta) = 1 / sqrt(sum of test information) where the test information
    is the sum of item Fisher informations at the current theta (Lord 1980).
    Information is additive, so SE depends only on which items were administered
    (their a/b/c parameters) and the current theta, not on the responses.

    Returns +inf when total information is non-positive (e.g. no items yet, or
    all items uninformative at this theta), so a stopping rule never fires
    prematurely on a degenerate value.
    """
    total = sum(
        fisher_information(theta, q.irt_discrimination, q.irt_difficulty, q.irt_guessing)
        for q in answered_questions
    )
    return float("inf") if total <= 0 else 1.0 / (total ** 0.5)


def classify(theta: float, cut_points: list[float] | None, labels: list[str] | None = None):
    """Zařadí θ do kategorie podle vzestupných cut-pointů (klasifikační screening).

    Vrací (index, label), kde index = počet cut-pointů, které θ dosáhne nebo
    překročí (0..len(cut_points)); label je odpovídající název nebo None.
    Vrací None, když cut-pointy nejsou definované (klasifikace vypnutá).
    """
    if not cut_points:
        return None
    index = sum(1 for cp in cut_points if theta >= cp)
    label = labels[index] if labels and index < len(labels) else None
    return index, label


def ci_classifies(theta: float, se: float, cut_points: list[float] | None,
                  ci_multiplier: float) -> bool:
    """Lze osobu spolehlivě zařadit? True, když interval θ ± ci_multiplier·SE
    neprotíná žádný cut-point (leží celý uvnitř jedné kategorie). Tím se řídí
    klasifikační ukončení adaptivního testu (CI přístup, Thompson 2009)."""
    if not cut_points or se == float("inf"):
        return False
    lo = theta - ci_multiplier * se
    hi = theta + ci_multiplier * se
    return not any(lo < cp < hi for cp in cut_points)


def should_stop_adaptive(n_answered: int, se: float, classified: bool,
                         min_items: int, se_threshold: float | None) -> bool:
    """Má se adaptivní test ukončit? Čistá funkce, sdílená API i simulacemi.

    Do min_items odpovězených položek nikdy nekončí. Potom skončí, pokud lze
    respondenta klasifikovat (classified), nebo pokud je zadán práh a SE(θ) je
    pod ním. se_threshold=None vypíná kritérium přesnosti (zůstává klasifikace
    a tvrdý strop max_questions, který se hlídá mimo tuto funkci)."""
    if n_answered < min_items:
        return False
    if classified:
        return True
    return se_threshold is not None and se < se_threshold


def estimate_theta(answers: list[dict]) -> float:
    """
    Estimate ability (theta) using Maximum Likelihood Estimation.

    Each answer dict has: {a, b, c, response} where response is 1.0 (yes)
    or 0.0 (no). DK responses are NOT included; they are filtered upstream
    in build_answer_dicts (missing-at-random; Lord 1980; Mislevy & Wu 1996).
    For an empty answer list (e.g. respondent gave only DK answers) the
    estimate falls back to the prior mean (theta = 0.0).
    """
    if not answers:
        return 0.0

    def neg_log_likelihood(theta):
        ll = 0.0
        for ans in answers:
            p = probability_3pl(theta, ans["a"], ans["b"], ans["c"])
            p = np.clip(p, 1e-10, 1 - 1e-10)
            r = ans["response"]
            ll += r * np.log(p) + (1 - r) * np.log(1 - p)
        # Add weak prior (standard normal) to avoid extreme values
        ll -= 0.5 * theta**2 * 0.1
        return -ll

    result = minimize_scalar(neg_log_likelihood, bounds=(-4, 4), method="bounded")
    return float(result.x)


def select_next_question(
    theta: float,
    available_questions: list[Question],
) -> Question | None:
    """Select the question with maximum Fisher Information at current theta."""
    if not available_questions:
        return None

    best_question = None
    best_info = -1.0

    for q in available_questions:
        info = fisher_information(theta, q.irt_discrimination, q.irt_difficulty, q.irt_guessing)
        if info > best_info:
            best_info = info
            best_question = q

    return best_question


def response_to_numeric(response: str) -> float | None:
    """Convert string response to numeric value for IRT estimation.

    DK ('don't know') returns None; DK responses are excluded from the 3PL
    likelihood as missing-at-random (Lord 1980; Mislevy & Wu 1996). The
    dichotomous 3PL model cannot meaningfully represent partial credit, so a
    DK is treated as 'no information about latent trait', not 'half yes'.
    """
    if response == "yes":
        return 1.0
    elif response == "no":
        return 0.0
    else:  # "dk"
        return None


def build_answer_dicts(answers: list[Answer]) -> list[dict]:
    """Convert Answer ORM objects to dicts for theta estimation.

    DK answers are excluded from the result; they have no information about
    the latent trait under the dichotomous 3PL model (see response_to_numeric).
    """
    result = []
    for ans in answers:
        r = response_to_numeric(ans.response)
        if r is None:  # skip DK
            continue
        q = ans.question
        result.append({
            "a": q.irt_discrimination,
            "b": q.irt_difficulty,
            "c": q.irt_guessing,
            "response": r,
        })
    return result

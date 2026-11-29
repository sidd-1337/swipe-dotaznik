"""
Deterministický generátor populačního datasetu pro empirickou validaci
adaptivní logiky a analytiky.

Sample 100 simulovaných respondentů přes pět archetypálních profilů
(high/low burnout, moderate, fast clicker, uncertain), každý prochází
burnout dotazník přes adaptivní algoritmus stejnou cestou jako
`submit_answer` v API: select_next_question → compute_certainty (jen pro
swipe; button má NULL invariant) → insert Answer → estimate_theta →
update session.theta_after.

Pracuje **přímo nad DB** (bez FastAPI vrstvy), protože:
1. HTTP overhead × ~3000 calls je bottleneck, který tuto operaci
   protáhne na 30+ minut. Direct-DB cesta běží pod ~2 minuty.
2. HTTP stack už pokrývá `test_input_method_routing.py` (button vs
   swipe vs legacy) a `test_irt.py` (end-to-end algoritmika). Tento
   skript není test, je to data generator.
3. Algoritmický výstup je identický, protože voláme stejné service funkce,
   jen bez JSON kola.

Use:
    python scripts/seed_simulated_respondents.py --n=100 --seed=42
    python scripts/seed_simulated_respondents.py --cleanup-only
"""
import argparse
import os
import sys
import uuid

# Force UTF-8 stdout so Unicode summary characters (── etc.) print on Windows.
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
from sqlalchemy.orm import joinedload

from app.config import settings
from app.database import SessionLocal
from app.models.answer import Answer
from app.models.question import Question
from app.models.questionnaire import Questionnaire
from app.models.respondent_session import RespondentSession
from app.services.fuzzy_service import compute_certainty
from app.services.irt_service import (
    build_answer_dicts,
    ci_classifies,
    estimate_theta,
    probability_3pl,
    select_next_question,
    should_stop_adaptive,
    standard_error,
)


PROFILES = [
    # (label,         n,  theta_mu, theta_sd, swipe_prob, dist_mu, dist_sd, vel_mu, vel_sd, dk_rate)
    ("high_burnout", 25,    1.5,     0.3,       0.90,      0.80,    0.08,    0.65,   0.10,   0.05),
    ("low_burnout",  25,   -1.5,     0.3,       0.90,      0.80,    0.08,    0.65,   0.10,   0.05),
    ("moderate",     30,    0.0,     0.5,       0.85,      0.55,    0.10,    0.45,   0.10,   0.10),
    ("fast_clicker", 10,    0.0,     1.0,       0.20,      0.85,    0.05,    0.85,   0.05,   0.15),
    ("uncertain",    10,    0.0,     0.5,       0.70,      0.35,    0.08,    0.25,   0.08,   0.30),
]

# Ability-test populace (MaRs-IB): jediný profil, θ ~ N(0,1) přes celou banku, nízké DK.
# Aktivuje se --theta-normal. ponytail: stejný tvar tuplu jako PROFILES, liší se jen rozdělení θ.
MARS_PROFILE = ("mars_normal", 100, 0.0, 1.0, 0.85, 0.55, 0.10, 0.45, 0.10, 0.05)

DROPOUT_PROB = 0.10        # ~10 % respondents drop out mid-session
DROPOUT_MIN_Q = 5          # earliest drop-out point (after Q5)
DROPOUT_MAX_Q = 10         # latest drop-out point (after Q10)

THETA_CLAMP = (-3.5, 3.5)
SWIPE_CLAMP = (0.05, 1.0)


# ---------------------------------------------------------------------------
# Sampling helpers
# ---------------------------------------------------------------------------

def sample_response(rng, target_theta, a, b, c, dk_rate):
    """Bernoulli over 3PL probability with prepended DK lottery."""
    if rng.random() < dk_rate:
        return "dk"
    p_yes = probability_3pl(target_theta, a, b, c)
    return "yes" if rng.random() < p_yes else "no"


def sample_swipe(rng, dist_mu, dist_sd, vel_mu, vel_sd):
    d = float(np.clip(rng.normal(dist_mu, dist_sd), *SWIPE_CLAMP))
    v = float(np.clip(rng.normal(vel_mu, vel_sd), *SWIPE_CLAMP))
    return d, v


def sample_input_method(rng, swipe_prob):
    return "swipe" if rng.random() < swipe_prob else "button"


# ---------------------------------------------------------------------------
# DB operations (replicate API logic exactly)
# ---------------------------------------------------------------------------

def find_questionnaire(db, title_substr):
    needle = title_substr.lower()
    qs = db.query(Questionnaire).all()
    for q in qs:
        if needle in q.title.lower():
            return q
    raise SystemExit(f"No questionnaire title contains: {title_substr!r}")


def cleanup(db, questionnaire_id):
    n = (
        db.query(RespondentSession)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_simulated.is_(True),
        )
        .count()
    )
    if n == 0:
        print("Cleaned: 0 simulated sessions (none found)")
        return
    (
        db.query(RespondentSession)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_simulated.is_(True),
        )
        .delete(synchronize_session=False)
    )
    db.commit()
    print(f"Cleaned: {n} simulated sessions removed")


def get_active_questions(db, questionnaire_id):
    return (
        db.query(Question)
        .filter(Question.questionnaire_id == questionnaire_id, Question.is_active.is_(True))
        .order_by(Question.order_index)
        .all()
    )


def submit_answer_db(db, session, question, response, swipe_distance, swipe_velocity,
                     input_method, is_adaptive):
    """Replicates app.api.v1.respondent.submit_answer side effects in-process."""
    # Defenzivní invariant, stejně jako backend:
    if input_method == "button":
        sd, sv = None, None
        fuzzy_cert = None
    else:
        sd = swipe_distance
        sv = swipe_velocity
        fuzzy_cert = compute_certainty(sd, sv)

    answer = Answer(
        session_id=session.id,
        question_id=question.id,
        response=response,
        swipe_distance=sd,
        swipe_velocity=sv,
        fuzzy_certainty=fuzzy_cert,
        input_method=input_method,
    )
    db.add(answer)
    db.flush()

    if is_adaptive:
        all_answers = (
            db.query(Answer)
            .options(joinedload(Answer.question))
            .filter(Answer.session_id == session.id)
            .all()
        )
        new_theta = estimate_theta(build_answer_dicts(all_answers))
        session.current_theta = new_theta
        answer.theta_after = new_theta

    return answer


def simulate_one(rng, db, questionnaire, all_questions, profile):
    label, _, theta_mu, theta_sd, swipe_prob, d_mu, d_sd, v_mu, v_sd, dk_rate = profile

    target_theta = float(np.clip(rng.normal(theta_mu, theta_sd), *THETA_CLAMP))
    drops_at = None
    if rng.random() < DROPOUT_PROB:
        drops_at = int(rng.integers(DROPOUT_MIN_Q, DROPOUT_MAX_Q + 1))

    session = RespondentSession(
        questionnaire_id=questionnaire.id,
        is_simulated=True,
    )
    db.add(session)
    db.flush()

    max_q = questionnaire.max_questions or len(all_questions)
    answered_ids = set()
    informative_ids = set()  # ne-DK položky pro SE(θ), zrcadlí get_next_question
    counts = {"yes": 0, "no": 0, "dk": 0, "swipe": 0, "button": 0}
    answered = 0
    final_theta = 0.0

    while answered < max_q:
        if drops_at is not None and answered >= drops_at:
            break

        available = [q for q in all_questions if q.id not in answered_ids]
        if not available:
            break

        if questionnaire.is_adaptive and answered > 0:
            next_q = select_next_question(session.current_theta, available)
        else:
            next_q = available[0]
        if next_q is None:
            break

        response = sample_response(
            rng, target_theta,
            next_q.irt_discrimination, next_q.irt_difficulty, next_q.irt_guessing,
            dk_rate if questionnaire.allow_dk else 0.0,  # věrně: bez DK volby žádné „nevím"
        )
        method = sample_input_method(rng, swipe_prob)
        if method == "swipe":
            sd, sv = sample_swipe(rng, d_mu, d_sd, v_mu, v_sd)
        else:
            sd, sv = None, None

        ans = submit_answer_db(
            db, session, next_q, response,
            swipe_distance=sd, swipe_velocity=sv, input_method=method,
            is_adaptive=questionnaire.is_adaptive,
        )

        if ans.theta_after is not None:
            final_theta = ans.theta_after
        counts[response] += 1
        counts[method] += 1
        answered_ids.add(next_q.id)
        if response != "dk":
            informative_ids.add(next_q.id)
        answered += 1

        # Adaptivní zastavení zrcadlí get_next_question v API (jinak by simulace
        # novou logiku neukázala): po aktualizaci θ a aspoň cat_min_items položkách
        # ukonči na přesnost (SE<se_stop_threshold dotazníku) NEBO klasifikací
        # (interval θ neprotíná cut-point). max_q dál horní strop.
        if questionnaire.is_adaptive and answered >= settings.cat_min_items:
            answered_qs = [q for q in all_questions if q.id in informative_ids]
            se = standard_error(answered_qs, session.current_theta)
            classified = ci_classifies(session.current_theta, se, questionnaire.cut_points,
                                       questionnaire.ci_multiplier)
            if should_stop_adaptive(answered, se, classified, settings.cat_min_items,
                                    questionnaire.se_stop_threshold):
                break

    if drops_at is not None and answered >= drops_at:
        completed = False
    else:
        # Dokončeno: dosažen strop max_q, došly položky, nebo (adaptivní) SE(θ)
        # klesl pod práh = předčasné ukončení na přesnost.
        completed = True
    if completed:
        from datetime import datetime, timezone
        session.is_completed = True
        session.completed_at = datetime.now(timezone.utc)

    db.commit()

    # zrcadlí is_evaluable property (počet smysluplných odpovědí yes/no)
    n_meaningful = counts["yes"] + counts["no"]
    return {
        "label": label,
        "answered": answered,
        "completed": completed,
        "final_theta": final_theta,
        "is_evaluable": session.is_evaluable,
        "n_meaningful": n_meaningful,
        "counts": counts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=100, help="Total respondents (default 100). Profiles scaled proportionally.")
    parser.add_argument("--seed", type=int, default=42, help="RNG seed (default 42).")
    parser.add_argument("--questionnaire-title", default="Burnout", help="Title substring to find the questionnaire.")
    parser.add_argument("--cleanup-only", action="store_true", help="Just remove existing simulated sessions and exit.")
    parser.add_argument("--theta-normal", action="store_true",
                        help="Single theta~N(0,1) population (ability tests like MaRs-IB) instead of burnout archetypes.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        quest = find_questionnaire(db, args.questionnaire_title)
        quest_title = quest.title  # capture before session close (avoid DetachedInstanceError)
        print(f"Questionnaire: {quest_title} (id={quest.id})")

        cleanup(db, quest.id)

        if args.cleanup_only:
            return

        all_questions = get_active_questions(db, quest.id)
        print(f"Loaded {len(all_questions)} active items")

        rng = np.random.default_rng(args.seed)

        # Scale profile counts proportionally for non-default n
        base_profiles = [MARS_PROFILE] if args.theta_normal else PROFILES
        scale = args.n / 100.0
        scaled_profiles = []
        for prof in base_profiles:
            label, n_in, *rest = prof
            scaled_profiles.append((label, max(1, int(round(n_in * scale))), *rest))
        diff = args.n - sum(p[1] for p in scaled_profiles)
        if diff != 0:
            for i, p in enumerate(scaled_profiles):
                if p[0] == "moderate":
                    scaled_profiles[i] = (p[0], max(1, p[1] + diff), *p[2:])
                    break

        summary = {
            p[0]: {
                "n": 0, "answered_total": 0, "theta_total": 0.0, "evaluable": 0,
                "counts": {"yes": 0, "no": 0, "dk": 0, "swipe": 0, "button": 0},
                "completed": 0, "dropped": 0,
            }
            for p in scaled_profiles
        }
        overall_completed = 0
        overall_dropped = 0

        for prof in scaled_profiles:
            label, n_in_profile, *_ = prof
            for _ in range(n_in_profile):
                result = simulate_one(rng, db, quest, all_questions, prof)
                agg = summary[label]
                agg["n"] += 1
                agg["answered_total"] += result["answered"]
                agg["theta_total"] += result["final_theta"]
                if result["is_evaluable"]:
                    agg["evaluable"] += 1
                for k in agg["counts"]:
                    agg["counts"][k] += result["counts"][k]
                if result["completed"]:
                    agg["completed"] += 1
                    overall_completed += 1
                else:
                    agg["dropped"] += 1
                    overall_dropped += 1
    finally:
        db.close()

    print(f"\nGenerated {sum(s['n'] for s in summary.values())} respondents (n={args.n}, seed={args.seed}, questionnaire={quest_title!r}):")
    for label, agg in summary.items():
        avg_q = agg["answered_total"] / agg["n"] if agg["n"] else 0.0
        avg_t = agg["theta_total"] / agg["n"] if agg["n"] else 0.0
        print(f"  {label:14s}  {agg['n']:3d}  avg_q={avg_q:5.1f}  avg_theta={avg_t:+.2f}  is_evaluable=True ({agg['evaluable']}/{agg['n']})")
    print("  --")
    print(f"  completed={overall_completed}, dropped={overall_dropped}")
    total_swipe = sum(s["counts"]["swipe"] for s in summary.values())
    total_button = sum(s["counts"]["button"] for s in summary.values())
    total_yes = sum(s["counts"]["yes"] for s in summary.values())
    total_no = sum(s["counts"]["no"] for s in summary.values())
    total_dk = sum(s["counts"]["dk"] for s in summary.values())
    print(f"  swipe answers={total_swipe}, button answers={total_button}")
    print(f"  DK answers={total_dk}  yes={total_yes}  no={total_no}")


if __name__ == "__main__":
    main()

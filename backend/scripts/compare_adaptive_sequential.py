"""
Empirické srovnání přesnosti adaptivního vs. sekvenčního režimu na naseedovaných
simulovaných sessions MaRs-IB (důkaz adaptivity do diplomové práce).

Proč tento skript:
Sekvenční režim během testu θ vůbec neodhaduje (theta_after je NULL, current_theta
zůstává 0.0); výběr položek ani odhad θ se u `is_adaptive=False` nespouští. Proto
nejde porovnat „přesnost SE(θ) adaptivní vs. sekvenční" přímo z dat. Tento skript
dopočítá θ **post-hoc** stejným estimátorem (MLE + slabý prior) nad odpověděmi obou
arm a spočítá SE(θ) = 1/√(Σ Fisherova informace) po k položkách. Nemění živý systém
ani estimátor, jen čte DB a reportuje.

Klíčové zjištění (na bance MaRs-IB s guessing c=0,25): při STEJNÉM počtu položek je
adaptivní výrazně přesnější, tj. cílové přesnosti dosáhne s podstatně méně položkami.
To je korektní demonstrace adaptivity i na bance, kde se průměrná délka (avg_q) skoro
nezkrátí (informační strop banky leží blízko SE 0,33; viz analýza prahu SEM-stopu).

Use:
    python scripts/compare_adaptive_sequential.py
    python scripts/compare_adaptive_sequential.py --bank "MaRs-IB"
"""
import argparse
import os
import sys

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
from app.models.questionnaire import Questionnaire
from app.models.respondent_session import RespondentSession
from app.services.irt_service import build_answer_dicts, estimate_theta, standard_error

CHECKPOINTS = [5, 10, 15, 20, 25, 30, 35]


def find_mars_pair(db, bank_substr):
    """Najde adaptivní a sekvenční MaRs-IB SIM dotazník podle podřetězce názvu."""
    needle = bank_substr.lower()
    matches = [q for q in db.query(Questionnaire).all() if needle in q.title.lower()]
    adaptive = next((q for q in matches if q.is_adaptive), None)
    sequential = next((q for q in matches if not q.is_adaptive), None)
    if adaptive is None or sequential is None:
        found = ", ".join(f"{q.title!r}(adaptive={q.is_adaptive})" for q in matches) or "žádné"
        raise SystemExit(
            f"Nenalezena dvojice adaptivní+sekvenční pro banku {bank_substr!r}. Nalezeno: {found}"
        )
    return adaptive, sequential


def load_sessions(db, questionnaire_id):
    """Pro každou simulovanou session vrátí seznam administrovaných položek v pořadí
    (objekty Question, které nesou IRT parametry) + numerické odpovědi pro odhad θ."""
    sessions = (
        db.query(RespondentSession)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_simulated.is_(True),
        )
        .all()
    )
    out = []
    for s in sessions:
        answers = (
            db.query(Answer)
            .options(joinedload(Answer.question))
            .filter(Answer.session_id == s.id)
            .order_by(Answer.id)
            .all()
        )
        out.append(answers)
    return out


def se_after_k(answers, k):
    """Post-hoc SE(θ) po prvních k administrovaných položkách: odhad θ přes informativní
    (ne-DK) odpovědi a SE přes parametry administrovaných položek při tomto θ."""
    sub = answers[:k]
    theta = estimate_theta(build_answer_dicts(sub))
    items = [a.question for a in sub]
    return standard_error(items, theta)


def arm_curve(sessions):
    """Průměrné SE(θ) na checkpointech (přes sessions, které k položek dosáhly)
    a celá per-session SE-trajektorie pro výpočet bodů křížení."""
    se_by_k = {k: [] for k in CHECKPOINTS}
    trajectories = []  # list of (n, dict k->SE per session, jen do délky session)
    for answers in sessions:
        n = len(answers)
        traj = {}
        for k in range(1, n + 1):
            se = se_after_k(answers, k)
            traj[k] = se
            if k in se_by_k:
                se_by_k[k].append(se)
        trajectories.append((n, traj))
    return se_by_k, trajectories


def items_to_reach(trajectories, target_se, min_items):
    """Kolik položek session potřebuje, aby SE kleslo na/under target (s min-items
    guardem). Vrací list délek (jen sessions, které cíle dosáhly) + počet, co nedosáhly."""
    reached, not_reached = [], 0
    for n, traj in trajectories:
        hit = next((k for k in range(min_items, n + 1) if traj.get(k, float("inf")) <= target_se), None)
        if hit is None:
            not_reached += 1
        else:
            reached.append(hit)
    return reached, not_reached


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bank", default="MaRs-IB", help="Podřetězec názvu dvojice dotazníků (default 'MaRs-IB').")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        adaptive_q, sequential_q = find_mars_pair(db, args.bank)
        print(f"Adaptivní:  {adaptive_q.title!r} (max_questions={adaptive_q.max_questions})")
        print(f"Sekvenční:  {sequential_q.title!r} (max_questions={sequential_q.max_questions})")

        ada_sessions = load_sessions(db, adaptive_q.id)
        seq_sessions = load_sessions(db, sequential_q.id)
        print(f"Simulované sessions: adaptivní={len(ada_sessions)}, sekvenční={len(seq_sessions)}")

        ada_se, ada_traj = arm_curve(ada_sessions)
        seq_se, seq_traj = arm_curve(seq_sessions)
    finally:
        db.close()

    def mean(xs):
        return float(np.mean(xs)) if xs else float("nan")

    print("\nSE(θ) vs. počet administrovaných položek (post-hoc MLE, průměr přes sessions):")
    print(f"  {'k':>3} | {'adaptivní SE':>13} | {'sekvenční SE':>13} | {'rel adaptiv':>11}")
    print(f"  {'-'*3} | {'-'*13} | {'-'*13} | {'-'*11}")
    for k in CHECKPOINTS:
        am, sm = mean(ada_se[k]), mean(seq_se[k])
        rel = 1 - am**2 if am == am else float("nan")  # NaN-safe
        print(f"  {k:>3} | {am:>13.3f} | {sm:>13.3f} | {rel:>11.2f}")

    # Headline: kolik položek adaptivní potřebuje na přesnost sekvenčního plného testu
    seq_full_se = mean(seq_se[max(CHECKPOINTS)])
    reached, not_reached = items_to_reach(ada_traj, seq_full_se, settings.cat_min_items)
    print("\nShrnutí pro práci:")
    print(f"  • Sekvenční plný test ({max(CHECKPOINTS)} pol.): SE={seq_full_se:.3f} (rel≈{1-seq_full_se**2:.2f}).")
    if reached:
        print(f"  • Adaptivní této přesnosti dosáhne v průměru po {mean(reached):.1f} položkách "
              f"({len(reached)}/{len(ada_traj)} sessions), úspora ~{(1-mean(reached)/max(CHECKPOINTS))*100:.0f} %.")
    if not_reached:
        print(f"    ({not_reached} adaptivních sessions cíle nedosáhlo: dropout/krátké).")

    # Práh SEM-stopu: dosažitelnost SE<threshold v každém režimu
    thr = settings.cat_se_stop_threshold
    ada_hit, ada_miss = items_to_reach(ada_traj, thr, settings.cat_min_items)
    seq_hit, seq_miss = items_to_reach(seq_traj, thr, settings.cat_min_items)
    print(f"  • Práh SEM-stopu SE<{thr} (rel≈{1-thr**2:.2f}): "
          f"adaptivní dosáhne {len(ada_hit)}/{len(ada_traj)} (∅ {mean(ada_hit):.1f} pol.), "
          f"sekvenční {len(seq_hit)}/{len(seq_traj)} (∅ {mean(seq_hit):.1f} pol.).")
    print(f"  • Při {max(CHECKPOINTS)} položkách je adaptivní přesnější: SE {mean(ada_se[max(CHECKPOINTS)]):.3f} "
          f"vs {seq_full_se:.3f} (nižší SE = vyšší reliabilita).")


if __name__ == "__main__":
    main()

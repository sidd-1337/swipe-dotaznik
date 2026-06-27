"""
Comprehensive analytics service for questionnaire results.

Provides statistical analysis for psychologists including:
- Descriptive statistics (base score and engagement score, mean, median, SD, min, max)
- Score distribution / histogram (base score)
- Item analysis (difficulty, discrimination, point-biserial correlation against base)
- Reliability (Cronbach's alpha, SEM) computed from the unweighted base score
- IRT analysis (Test Information Function, ICC curves, item exposure)
- Swipe behaviour analysis (restricted to swipe input)
- Theta progression across items
- Engagement correlation (Pearson r between base and engagement scores)

Key design distinction: psychometric reliability requires item variances
and total-score variance to live in the same metric space (Cortina 1993;
Cronbach 1951). Weighting per-item contributions by a respondent-level
behavioural signal (fuzzy gesture decisiveness) violates that assumption,
so reliability and item analysis use the unweighted base score. The
engagement-weighted score is reported as a parallel behavioural overlay,
and its Pearson correlation with the base score is exposed as a direct
diagnostic of the marginal information added by the fuzzy layer.
"""

import math
from collections import defaultdict

import numpy as np
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.question import Question
from app.models.questionnaire import Questionnaire
from app.models.respondent_session import RespondentSession
from app.services.irt_service import (
    classify,
    fisher_information,
    probability_3pl,
    standard_error,
)

# Number of sessions processed per chunk for operations that require full data
_CHUNK_SIZE = 500


def compute_analytics(db: Session, questionnaire_id: str) -> dict:
    """Compute all analytics for a questionnaire."""
    questions = (
        db.query(Question)
        .filter(Question.questionnaire_id == questionnaire_id, Question.is_active.is_(True))
        .order_by(Question.order_index)
        .all()
    )

    completed_count = (
        db.query(func.count(RespondentSession.id))
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .scalar()
    )

    if not completed_count or not questions:
        return _empty_analytics()

    question_map = {q.id: q for q in questions}
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()

    # Režim analytiky podle administrace. θ se odhaduje jen u adaptivního testu;
    # IRT reliabilita dává smysl jen u adaptivního výběru striktní podmnožiny banky
    # (jinak Cronbachovo α na společné fixní formě). Cut-point dotazník je vždy IRT.
    is_adaptive = bool(questionnaire and questionnaire.is_adaptive)
    cut_points = questionnaire.cut_points if questionnaire else None
    n_active = len(questions)
    use_irt = is_adaptive and (
        bool(cut_points)
        or (questionnaire.max_questions is not None and questionnaire.max_questions < n_active)
    )
    # dk_scoring=missing → „Nevím" mimo obsahové skóre (α, point-biserial, base
    # score); behaviorální agregace DK počítají dál.
    exclude_dk = bool(questionnaire and questionnaire.dk_scoring == "missing")

    irt_analysis = _irt_analysis(questions)
    irt_analysis["item_exposure"] = _item_exposure(db, questionnaire_id, questions)

    descriptive = _descriptive_stats(db, questionnaire_id, question_map, exclude_dk)
    if descriptive and not is_adaptive:
        descriptive["theta"] = None  # sekvenční režim θ neodhaduje (samé nuly)

    reliability = (
        _irt_reliability(db, questionnaire_id, question_map, exclude_dk)
        if use_irt
        else _reliability(db, questionnaire_id, questions, question_map, exclude_dk)
    )

    return {
        "descriptive": descriptive,
        "score_distribution": _score_distribution(db, questionnaire_id, question_map, exclude_dk),
        "theta_distribution": _theta_distribution(db, questionnaire_id, exclude_dk) if is_adaptive else [],
        "item_analysis": _item_analysis(db, questionnaire_id, questions, question_map, exclude_dk),
        "reliability": reliability,
        "irt_analysis": irt_analysis,
        "swipe_behavior": _swipe_behavior(db, questionnaire_id),
        "theta_progression": _theta_progression(db, questionnaire_id, exclude_dk) if is_adaptive else [],
        "response_patterns": _response_patterns(db, questionnaire_id, questions),
        "completion_stats": _completion_stats(db, questionnaire_id),
        "engagement_correlation": _engagement_correlation(db, questionnaire_id, question_map, exclude_dk),
        "is_adaptive": is_adaptive,
        "mode": "irt" if use_irt else "classical",
        "classification": _classification(db, questionnaire_id, questionnaire, exclude_dk) if (cut_points and is_adaptive) else None,
    }


def _empty_analytics() -> dict:
    return {
        "descriptive": None,
        "score_distribution": [],
        "theta_distribution": [],
        "item_analysis": [],
        "reliability": None,
        "irt_analysis": None,
        "swipe_behavior": None,
        "theta_progression": [],
        "response_patterns": [],
        "completion_stats": None,
        "engagement_correlation": None,
        "is_adaptive": False,
        "mode": "classical",
        "classification": None,
    }


# --- Score primitives ---

def _is_dk_dominated(answers: list[Answer]) -> bool:
    """True když „Nevím" tvoří víc než polovinu odpovědí sezení.

    Při dk_scoring=missing nese takové sezení příliš málo obsahu pro skórování
    (vyloučí se z reliability a deskriptivní statistiky, stejně jako
    neevaluovatelné sezení). Behaviorální agregace DK počítají dál.
    """
    if not answers:
        return False
    dk = sum(1 for a in answers if a.response == "dk")
    return dk > len(answers) / 2


def _compute_base_score(answers: list[Answer], question_map: dict, exclude_dk: bool = False) -> float:
    """Sum of unweighted item contributions (yes/no/dk → score_yes/score_no/score_unknown).

    This is the psychometric content score: it enters Cronbach's alpha,
    point-biserial item discrimination, item analysis, and descriptive
    statistics. Reliability coefficients require item variances and total
    variance to live in the same metric space; weighting by a respondent-
    level behavioural signal violates that assumption (Cortina 1993;
    Cronbach 1951).

    With ``exclude_dk`` (dk_scoring=missing) DK answers are treated as not
    answered and dropped before scoring, so the variable-length sparse logic
    handles them exactly like unadministered items.
    """
    if exclude_dk:
        answers = [a for a in answers if a.response != "dk"]
    total = 0.0
    for a in answers:
        q = question_map.get(a.question_id)
        if not q:
            continue
        total += {"yes": q.score_yes, "no": q.score_no, "dk": q.score_unknown}.get(a.response, 0.0)
    return total


def _compute_engagement_score(answers: list[Answer], question_map: dict, exclude_dk: bool = False) -> float:
    """Sum of base contributions weighted by gesture decisiveness for swipe yes/no.

    For DK responses the weight is forced to 1.0, because DK contributes no
    content (score_unknown is typically 0), so weighting is irrelevant.
    For button input fuzzy_certainty is NULL by invariant; weight defaults
    to 1.0 (unweighted contribution). For swipe yes/no with a non-NULL
    fuzzy_certainty the weight is the certainty value in [0, 1].

    With ``exclude_dk`` (dk_scoring=missing) DK answers are dropped before
    weighting, consistent with the base score.
    """
    if exclude_dk:
        answers = [a for a in answers if a.response != "dk"]
    total = 0.0
    for a in answers:
        q = question_map.get(a.question_id)
        if not q:
            continue
        base = {"yes": q.score_yes, "no": q.score_no, "dk": q.score_unknown}.get(a.response, 0.0)
        if a.response == "dk":
            certainty = 1.0
        else:
            certainty = a.fuzzy_certainty if a.fuzzy_certainty is not None else 1.0
        total += base * certainty
    return total


# --- Session iterators ---

def _iter_completed_session_chunks(db: Session, questionnaire_id: str):
    """Yield chunks of completed RespondentSession objects."""
    offset = 0
    while True:
        chunk = (
            db.query(RespondentSession)
            .filter(
                RespondentSession.questionnaire_id == questionnaire_id,
                RespondentSession.is_completed.is_(True),
            )
            .order_by(RespondentSession.started_at)
            .limit(_CHUNK_SIZE)
            .offset(offset)
            .all()
        )
        if not chunk:
            break
        yield chunk
        if len(chunk) < _CHUNK_SIZE:
            break
        offset += _CHUNK_SIZE


def _iter_evaluable_session_chunks(db: Session, questionnaire_id: str):
    """Yield chunks of completed AND evaluable RespondentSession objects.

    `is_evaluable` is a Python property derived from `n_meaningful_responses`
    and `total_assigned`, both of which depend on the loaded `answers`
    relationship; it cannot be expressed in SQL without redefining the
    threshold rule on the SQL side and risking divergence. We chunk the
    completed sessions and filter in Python; the property remains the
    single source of truth.
    """
    for chunk in _iter_completed_session_chunks(db, questionnaire_id):
        evaluable = [s for s in chunk if s.is_evaluable]
        if evaluable:
            yield evaluable


def _load_answers_for_sessions(db: Session, session_ids: list[str]) -> list[Answer]:
    """Fetch all answers for a list of session IDs."""
    return (
        db.query(Answer)
        .filter(Answer.session_id.in_(session_ids))
        .order_by(Answer.answered_at)
        .all()
    )


def _evaluable_session_ids(db: Session, questionnaire_id: str) -> set[str]:
    """Set of session ids that are completed and evaluable. Used to filter
    item-level joins where a chunk iterator is impractical.

    The implementation materialises all evaluable session IDs into memory
    and passes them as an SQL IN clause. For the diploma-thesis scope (up
    to a few thousand sessions per questionnaire) this is bounded and fast;
    production deployment with tens of thousands of sessions per
    questionnaire would hit the database's IN-list limit (PostgreSQL ~32k,
    SQLite ~999 by default) and warrant a temp-table join.
    """
    ids: set[str] = set()
    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        ids.update(s.id for s in chunk)
    return ids


def _dk_dominated_ids(db: Session, questionnaire_id: str) -> set[str]:
    """Evaluable respondents whose answers are >50 % DK. Under dk_scoring=missing
    they are dropped from every evaluable-population view (descriptive, score and
    theta distributions, theta progression, reliability, classification) so the
    whole analytics population stays consistent."""
    dominated: set[str] = set()
    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)
        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)
        for s in chunk:
            if _is_dk_dominated(answers_by_session.get(s.id, [])):
                dominated.add(s.id)
    return dominated


# --- Descriptive Statistics ---

def _descriptive_stats(db: Session, questionnaire_id: str, question_map: dict, exclude_dk: bool = False) -> dict | None:
    """Compute descriptive statistics for base score, engagement score, and theta.

    Restricted to evaluable sessions. A respondent who answered DK to
    everything (or below the meaningful-response threshold) returns
    theta = 0 from the prior, and including such sessions in central
    tendency statistics misrepresents the population.

    Returns ``None`` when no evaluable sessions exist; callers (and the
    UI) treat that as an empty state.
    """
    base_scores: list[float] = []
    engagement_scores: list[float] = []
    thetas: list[float] = []

    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            ans = answers_by_session.get(s.id, [])
            if exclude_dk and _is_dk_dominated(ans):
                continue
            base_scores.append(_compute_base_score(ans, question_map, exclude_dk))
            engagement_scores.append(_compute_engagement_score(ans, question_map, exclude_dk))
            thetas.append(s.current_theta)

    if not base_scores:
        return None

    return {
        "n": len(base_scores),
        "score": _summary_stats(base_scores),
        "engagement_score": _summary_stats(engagement_scores),
        "theta": _summary_stats(thetas),
    }


def _summary_stats(values: list[float]) -> dict:
    arr = np.array(values)
    return {
        "mean": float(np.mean(arr)),
        "median": float(np.median(arr)),
        "std": float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "q1": float(np.percentile(arr, 25)),
        "q3": float(np.percentile(arr, 75)),
    }


# --- Score Distribution (Histogram) ---

def _score_distribution(db: Session, questionnaire_id: str, question_map: dict, exclude_dk: bool = False) -> list[dict]:
    """Build base-score histogram across evaluable sessions."""
    scores: list[float] = []

    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            ans = answers_by_session.get(s.id, [])
            if exclude_dk and _is_dk_dominated(ans):
                continue
            scores.append(_compute_base_score(ans, question_map, exclude_dk))

    if not scores:
        return []

    scores_arr = np.array(scores)
    n_bins = min(max(int(np.sqrt(len(scores))), 5), 20)
    counts, bin_edges = np.histogram(scores_arr, bins=n_bins)

    return [
        {
            "bin_start": float(bin_edges[i]),
            "bin_end": float(bin_edges[i + 1]),
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]


# --- Theta Distribution (Histogram) ---

def _theta_distribution(db: Session, questionnaire_id: str, exclude_dk: bool = False) -> list[dict]:
    """Build theta histogram across evaluable sessions (drops >50 % DK respondents
    under dk_scoring=missing, to match the descriptive population)."""
    dominated = _dk_dominated_ids(db, questionnaire_id) if exclude_dk else set()
    thetas: list[float] = []
    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        thetas.extend(s.current_theta for s in chunk if s.id not in dominated)

    if not thetas:
        return []

    thetas_arr = np.array(thetas)
    n_bins = min(max(int(np.sqrt(len(thetas))), 5), 15)
    counts, bin_edges = np.histogram(thetas_arr, bins=n_bins)

    return [
        {
            "bin_start": float(bin_edges[i]),
            "bin_end": float(bin_edges[i + 1]),
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]


# --- Item Analysis ---

def _item_analysis(db: Session, questionnaire_id: str, questions: list, question_map: dict, exclude_dk: bool = False) -> list[dict]:
    """Per-item statistics restricted to evaluable sessions.

    Counts and certainty averages join evaluable sessions only;
    point-biserial uses the unweighted base score (Cortina 1993).

    With ``exclude_dk`` (dk_scoring=missing) DK answers leave the content
    score, point-biserial and the empirical difficulty denominator; the raw
    yes/no/dk counts (incl. ``dk_pct``) stay informative.
    """
    evaluable_ids = _evaluable_session_ids(db, questionnaire_id)
    if not evaluable_ids:
        return []

    count_rows = (
        db.query(
            Answer.question_id,
            Answer.response,
            func.count(Answer.id).label("cnt"),
            func.avg(Answer.fuzzy_certainty).label("avg_certainty"),
            func.count(Answer.fuzzy_certainty).label("cert_cnt"),
        )
        .filter(Answer.session_id.in_(evaluable_ids))
        .group_by(Answer.question_id, Answer.response)
        .all()
    )

    q_counts: dict[str, dict] = defaultdict(lambda: {"yes": 0, "no": 0, "dk": 0, "certainty_sum": 0.0, "certainty_n": 0})
    for row in count_rows:
        qid, resp, cnt, avg_cert, cert_cnt = row.question_id, row.response, row.cnt, row.avg_certainty, row.cert_cnt
        q_counts[qid][resp] = cnt
        # COUNT(fuzzy_certainty) počítá jen non-NULL řádky; button odpovědi mají NULL
        if avg_cert is not None and cert_cnt > 0:
            q_counts[qid]["certainty_sum"] += avg_cert * cert_cnt
            q_counts[qid]["certainty_n"] += cert_cnt

    # Build session_scores map (base) by streaming evaluable chunks.
    session_scores: dict[str, float] = {}
    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            session_scores[s.id] = _compute_base_score(answers_by_session.get(s.id, []), question_map, exclude_dk)

    pb_rows = (
        db.query(
            Answer.question_id,
            Answer.session_id,
            Answer.response,
        )
        .filter(Answer.session_id.in_(evaluable_ids))
        .all()
    )

    answers_by_question: dict[str, list] = defaultdict(list)
    for row in pb_rows:
        answers_by_question[row.question_id].append(row)

    items = []
    for q in questions:
        counts = q_counts.get(q.id, {})
        yes_count = counts.get("yes", 0)
        no_count = counts.get("no", 0)
        unk_count = counts.get("dk", 0)
        n = yes_count + no_count + unk_count

        if n == 0:
            continue  # neadministrované položky (adaptivní výběr) nevypisujeme

        cert_n = counts.get("certainty_n", 0)
        mean_cert = counts["certainty_sum"] / cert_n if cert_n > 0 else 0.0
        # dk_scoring=missing: empirická obtížnost = yes / (yes+no), bez DK ve jmenovateli
        diff_denom = (yes_count + no_count) if exclude_dk else n
        difficulty_emp = yes_count / diff_denom if diff_denom else 0.0

        pb_corr = _point_biserial(q, answers_by_question.get(q.id, []), session_scores, exclude_dk)

        items.append({
            "question_id": q.id,
            "text": q.text,
            "order": q.order_index,
            "n_responses": n,
            "yes_pct": round(yes_count / n * 100, 1),
            "no_pct": round(no_count / n * 100, 1),
            "dk_pct": round(unk_count / n * 100, 1),
            "mean_certainty": round(mean_cert, 3),
            "difficulty_empirical": round(difficulty_emp, 3),
            "point_biserial": round(pb_corr, 3),
            "irt_difficulty": q.irt_difficulty,
            "irt_discrimination": q.irt_discrimination,
        })

    return items


def _empty_item(q: Question) -> dict:
    return {
        "question_id": q.id,
        "text": q.text,
        "order": q.order_index,
        "n_responses": 0,
        "yes_pct": 0, "no_pct": 0, "dk_pct": 0,
        "mean_certainty": 0,
        "difficulty_empirical": 0,
        "point_biserial": 0,
        "irt_difficulty": q.irt_difficulty,
        "irt_discrimination": q.irt_discrimination,
    }


def _point_biserial(question, q_answer_rows, session_scores: dict, exclude_dk: bool = False) -> float:
    """Point-biserial correlation between unweighted item score and base total.

    Item score is the unweighted yes/no/dk → score_yes/score_no/score_unknown
    contribution; total is the base score (no fuzzy weighting). Total is
    corrected for the item itself to avoid part-whole contamination.

    With ``exclude_dk`` (dk_scoring=missing) DK rows are dropped, so the
    correlation runs only over informative yes/no responses.
    """
    if exclude_dk:
        q_answer_rows = [r for r in q_answer_rows if r.response != "dk"]
    item_scores = []
    total_scores = []

    for row in q_answer_rows:
        base = {"yes": question.score_yes, "no": question.score_no, "dk": question.score_unknown}.get(row.response, 0.0)
        item_scores.append(base)
        total_scores.append(session_scores.get(row.session_id, 0.0))

    if len(item_scores) < 3:
        return 0.0

    item_arr = np.array(item_scores)
    total_arr = np.array(total_scores)

    corrected_total = total_arr - item_arr

    std_item = np.std(item_arr, ddof=1)
    std_total = np.std(corrected_total, ddof=1)
    if std_item == 0 or std_total == 0:
        return 0.0

    corr = np.corrcoef(item_arr, corrected_total)[0, 1]
    return float(corr) if not np.isnan(corr) else 0.0


# --- Reliability (Cronbach's Alpha) ---

def _reliability(db: Session, questionnaire_id: str, questions: list, question_map: dict, exclude_dk: bool = False) -> dict | None:
    """Cronbach's alpha and SEM computed from unweighted base scores across evaluable sessions.

    Item variances and total variance live in the same unweighted metric
    space; fuzzy gesture decisiveness is intentionally excluded so that
    α reflects internal consistency of the item content, not the
    behavioural signal (Cortina 1993; Cronbach 1951).

    With ``exclude_dk`` (dk_scoring=missing) DK cells are treated as missing
    (available-case): each item's variance uses only its answered non-DK
    cells, the row total sums the respondent's answered non-DK items, and
    DK-dominated sessions (>50 % DK) are dropped. For the default ``credit``
    every cell is present, so item counts equal the respondent count and the
    formula reduces exactly to the standard complete-data α.
    """
    if len(questions) < 2:
        return None

    # Restrict to administered items (answered by ≥1 evaluable respondent). For a
    # fixed-form test that is the common item set; unadministered bank items would
    # otherwise enter as structural zeros and distort α and the item count.
    answered_qids = {
        row[0]
        for row in db.query(Answer.question_id)
        .filter(Answer.session_id.in_(_evaluable_session_ids(db, questionnaire_id)))
        .distinct()
        .all()
    }
    q_ids = [q.id for q in questions if q.id in answered_qids]
    n_items = len(q_ids)
    if n_items < 2:
        return None

    row_totals: list[float] = []
    item_sum = np.zeros(n_items)
    item_sum_sq = np.zeros(n_items)
    item_n = np.zeros(n_items)  # platné buňky na položku (ne-DK při exclude_dk)
    n_rows = 0

    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            ans_list = answers_by_session.get(s.id, [])
            if exclude_dk and _is_dk_dominated(ans_list):
                continue
            ans_map = {a.question_id: a for a in ans_list}
            total = 0.0
            for j, qid in enumerate(q_ids):
                a = ans_map.get(qid)
                if a is None or (exclude_dk and a.response == "dk"):
                    # credit: chybějící buňka pevné formy = strukturální 0 (počítá se do n).
                    # missing: „Nevím"/neadministrované přeskoč (available-case).
                    if not exclude_dk:
                        item_n[j] += 1
                    continue
                q = question_map[qid]
                v = {"yes": q.score_yes, "no": q.score_no, "dk": q.score_unknown}.get(a.response, 0.0)
                item_sum[j] += v
                item_sum_sq[j] += v * v
                item_n[j] += 1
                total += v
            row_totals.append(total)
            n_rows += 1

    if n_rows < 3:
        return None

    # rozptyl po položkách z dostupných buněk; pro credit item_n == n_rows, takže
    # se vzorec redukuje přesně na klasické α. Položka s <2 platnými buňkami → 0.
    denom = np.where(item_n > 0, item_n, 1.0)
    item_variances = np.where(
        item_n > 1,
        (item_sum_sq - (item_sum ** 2) / denom) / np.where(item_n > 1, item_n - 1, 1.0),
        0.0,
    )

    total_scores_arr = np.array(row_totals)
    total_variance = float(np.var(total_scores_arr, ddof=1))

    if total_variance == 0:
        return {"method": "classical", "alpha": 0.0, "n_items": n_items, "n_respondents": n_rows, "sem": 0.0}

    alpha = (n_items / (n_items - 1)) * (1 - float(np.sum(item_variances)) / total_variance)

    sd_total = float(np.std(total_scores_arr, ddof=1))
    sem = sd_total * np.sqrt(1 - alpha) if alpha > 0 else sd_total

    return {
        "method": "classical",
        "alpha": round(float(alpha), 3),
        "n_items": n_items,
        "n_respondents": n_rows,
        "sem": round(float(sem), 3),
    }


def _irt_reliability(db: Session, questionnaire_id: str, question_map: dict, exclude_dk: bool = False) -> dict | None:
    """IRT-based reliability for adaptive tests (where Cronbach's α over the bank
    is invalid, because each respondent answers a different sparse subset).

    From the live θ estimate and its SE over the administered items:
      empirical reliability ρ = Var(θ̂) / (Var(θ̂) + mean(SE²))
      marginal reliability   = 1 − mean(SE²)   (θ scaled to SD≈1)
    SE is taken over the informative (non-DK) administered items at the final θ,
    the same convention as the live SEM stop-rule: DK is missing-at-random and
    contributes neither to θ nor to its SE.
    """
    thetas: list[float] = []
    se_sq: list[float] = []
    item_counts: list[int] = []

    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)
        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            ans = answers_by_session.get(s.id, [])
            if exclude_dk and _is_dk_dominated(ans):
                continue
            items = [
                question_map[a.question_id]
                for a in ans
                if a.question_id in question_map and a.response != "dk"
            ]
            if not items:
                continue
            se = standard_error(items, s.current_theta)
            if se == float("inf"):
                continue
            thetas.append(s.current_theta)
            se_sq.append(se * se)
            item_counts.append(len(items))

    if len(thetas) < 3:
        return None

    theta_arr = np.array(thetas)
    mean_se2 = float(np.mean(se_sq))
    var_theta = float(np.var(theta_arr, ddof=1)) if len(theta_arr) > 1 else 0.0
    denom = var_theta + mean_se2
    empirical = var_theta / denom if denom > 0 else 0.0
    marginal = max(0.0, 1.0 - mean_se2)

    return {
        "method": "irt",
        "reliability": round(empirical, 3),
        "empirical_reliability": round(empirical, 3),
        "marginal_reliability": round(marginal, 3),
        "mean_se": round(mean_se2 ** 0.5, 3),
        "alpha": None,
        "sem": None,
        "n_items": round(float(np.mean(item_counts))),
        "n_respondents": len(thetas),
    }


def _classification(db: Session, questionnaire_id: str, questionnaire, exclude_dk: bool = False) -> dict | None:
    """Distribuce respondentů do cut-point kategorií (screening). Zařazuje podle
    finálního θ přes sdílený classify(); reportuje počty a podíly na kategorii.
    Pod dk_scoring=missing vynechá respondenty s >50 % DK (konzistentní populace)."""
    cut_points = questionnaire.cut_points if questionnaire else None
    if not cut_points:
        return None
    labels = questionnaire.category_labels
    n_cats = len(cut_points) + 1
    counts = [0] * n_cats
    dominated = _dk_dominated_ids(db, questionnaire_id) if exclude_dk else set()

    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        for s in chunk:
            if s.id in dominated:
                continue
            res = classify(s.current_theta, cut_points, labels)
            if res is not None:
                counts[res[0]] += 1

    total = sum(counts)
    return {
        "n_respondents": total,
        "categories": [
            {
                "index": i,
                "label": (labels[i] if labels and i < len(labels) else f"Kategorie {i + 1}"),
                "count": counts[i],
                "pct": round(counts[i] / total * 100, 1) if total else 0.0,
            }
            for i in range(n_cats)
        ],
    }


# --- Engagement correlation ---

def _engagement_correlation(db: Session, questionnaire_id: str, question_map: dict, exclude_dk: bool = False) -> dict | None:
    """Pearson r between base_score and engagement_score across evaluable sessions.

    The two scores answer different questions. Their correlation across the
    population is a direct diagnostic of the marginal information added by
    the fuzzy gesture-decisiveness layer:
      r > 0.95           → engagement is a near-monotone function of base;
                           fuzzy serves mostly as a fast-swipe penalty.
      0.6 ≤ r ≤ 0.9      → the two scores carry distinct signal; fuzzy
                           contributes information not captured by content alone.
      r < 0.6            → divergence; investigate response-vs-gesture coherence.

    Requires ≥ 5 evaluable sessions; returns None below that threshold.
    Returns ``{"pearson_r": None, "n": N, "note": ...}`` when one of the
    score series has zero variance (e.g. all-button population, where
    engagement_score == base_score for every session).
    """
    base: list[float] = []
    eng: list[float] = []

    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            ans = answers_by_session.get(s.id, [])
            if exclude_dk and _is_dk_dominated(ans):
                continue
            base.append(_compute_base_score(ans, question_map, exclude_dk))
            eng.append(_compute_engagement_score(ans, question_map, exclude_dk))

    if len(base) < 5:
        return None

    base_arr = np.array(base)
    eng_arr = np.array(eng)
    if base_arr.std(ddof=1) == 0 or eng_arr.std(ddof=1) == 0:
        return {"pearson_r": None, "n": len(base), "note": "zero variance in one of the scores"}

    r = float(np.corrcoef(base_arr, eng_arr)[0, 1])
    return {"pearson_r": round(r, 4), "n": len(base)}


# --- IRT Analysis (TIF + ICC) ---

def _irt_analysis(questions: list) -> dict:
    """Compute Test Information Function, ICC curves, and SE curve.

    Pure function over the question bank; does not consult the database.
    Item exposure is computed separately and merged into this dict at
    `compute_analytics()` level.
    """
    theta_range = np.linspace(-4, 4, 81).tolist()

    tif = []
    for theta in theta_range:
        total_info = sum(
            fisher_information(theta, q.irt_discrimination, q.irt_difficulty, q.irt_guessing)
            for q in questions
        )
        tif.append(round(float(total_info), 4))

    icc_curves = []
    for q in questions:
        probs = []
        for theta in theta_range:
            p = probability_3pl(theta, q.irt_discrimination, q.irt_difficulty, q.irt_guessing)
            probs.append(round(float(p), 4))
        icc_curves.append({
            "question_id": q.id,
            "text": q.text,
            "order": q.order_index,
            "a": q.irt_discrimination,
            "b": q.irt_difficulty,
            "c": q.irt_guessing,
            "probabilities": probs,
        })

    se_curve = []
    for info in tif:
        se = 1.0 / math.sqrt(info) if info > 0 else 10.0
        se_curve.append(round(se, 4))

    return {
        "theta_range": [round(t, 2) for t in theta_range],
        "test_information": tif,
        "standard_error": se_curve,
        "icc_curves": icc_curves,
    }


def _item_exposure(db: Session, questionnaire_id: str, questions: list) -> list[dict]:
    """Selection count and rate per item across completed sessions.

    Counts every Answer row whose session is completed; gives a population-
    level view of which items the adaptive algorithm selected. Sessions
    need not be evaluable here; exposure is about the algorithm's
    selection behaviour, not whether the respondent's data is useful for
    psychometric statistics.
    """
    rows = (
        db.query(Answer.question_id, func.count(Answer.id).label("cnt"))
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .group_by(Answer.question_id)
        .all()
    )
    counts = {r.question_id: r.cnt for r in rows}
    n_sessions = (
        db.query(func.count(RespondentSession.id))
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .scalar()
    ) or 0

    exposure = []
    for q in questions:
        c = counts.get(q.id, 0)
        exposure.append({
            "question_id": q.id,
            "order": q.order_index,
            "count": int(c),
            "rate": round(c / n_sessions, 4) if n_sessions > 0 else 0.0,
        })
    return exposure


# --- Swipe Behavior Analysis ---

def _swipe_behavior(db: Session, questionnaire_id: str) -> dict:
    """Aggregate physical-gesture metrics restricted to swipe input.

    `input_method = 'swipe'` is enforced on every aggregation. Button rows
    have NULL swipe metrics by invariant and would dilute means; legacy
    rows predating the `input_method` column also have NULL and are
    excluded for the same reason.

    The aggregation deliberately does not filter on RespondentSession.is_completed:
    gesture metrics (distance, velocity, certainty) are valid evidence of
    physical input even when the session was abandoned mid-questionnaire,
    and excluding incomplete sessions would systematically underweight the
    fast-swipe / low-certainty tail (where dropouts are more likely).
    """
    overall_row = (
        db.query(
            func.count(Answer.id).label("total"),
            func.avg(Answer.swipe_distance).label("avg_dist"),
            func.avg(Answer.swipe_velocity).label("avg_vel"),
            func.avg(Answer.fuzzy_certainty).label("avg_cert"),
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            Answer.input_method == "swipe",
        )
        .one()
    )

    resp_rows = (
        db.query(
            Answer.response,
            func.count(Answer.id).label("cnt"),
            func.avg(Answer.swipe_distance).label("avg_dist"),
            func.avg(Answer.swipe_velocity).label("avg_vel"),
            func.avg(Answer.fuzzy_certainty).label("avg_cert"),
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            Answer.input_method == "swipe",
        )
        .group_by(Answer.response)
        .all()
    )

    std_row = (
        db.query(
            func.stddev_samp(Answer.swipe_distance).label("std_dist"),
            func.stddev_samp(Answer.swipe_velocity).label("std_vel"),
            func.stddev_samp(Answer.fuzzy_certainty).label("std_cert"),
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            Answer.input_method == "swipe",
        )
        .one()
    )

    def _f(v) -> float:
        return round(float(v), 3) if v is not None else 0.0

    response_stats = {}
    for resp_type in ["yes", "no", "dk"]:
        match = next((r for r in resp_rows if r.response == resp_type), None)
        response_stats[resp_type] = {
            "count": match.cnt if match else 0,
            "avg_distance": _f(match.avg_dist) if match else 0,
            "avg_velocity": _f(match.avg_vel) if match else 0,
            "avg_certainty": _f(match.avg_cert) if match else 0,
        }

    return {
        "total_answers": overall_row.total or 0,
        "overall": {
            "avg_distance": _f(overall_row.avg_dist),
            "avg_velocity": _f(overall_row.avg_vel),
            "avg_certainty": _f(overall_row.avg_cert),
            "std_distance": _f(std_row.std_dist),
            "std_velocity": _f(std_row.std_vel),
            "std_certainty": _f(std_row.std_cert),
        },
        "by_response": response_stats,
    }


# --- Theta Progression ---

def _theta_progression(db: Session, questionnaire_id: str, exclude_dk: bool = False) -> list[dict]:
    """Average theta value after each item across evaluable sessions (drops >50 % DK
    respondents under dk_scoring=missing, to match the descriptive population)."""
    dominated = _dk_dominated_ids(db, questionnaire_id) if exclude_dk else set()
    step_thetas: dict[int, list[float]] = defaultdict(list)

    for chunk in _iter_evaluable_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk if s.id not in dominated]
        if not session_ids:
            continue
        answer_rows = (
            db.query(Answer.session_id, Answer.theta_after, Answer.answered_at)
            .filter(Answer.session_id.in_(session_ids))
            .order_by(Answer.session_id, Answer.answered_at)
            .all()
        )

        current_session: str | None = None
        step_idx = 0
        for row in answer_rows:
            if row.session_id != current_session:
                current_session = row.session_id
                step_idx = 0
            if row.theta_after is not None:
                step_thetas[step_idx].append(row.theta_after)
            step_idx += 1

    progression = []
    for step in sorted(step_thetas.keys()):
        vals = np.array(step_thetas[step])
        progression.append({
            "step": step + 1,
            "mean_theta": round(float(np.mean(vals)), 3),
            "std_theta": round(float(np.std(vals, ddof=1)), 3) if len(vals) > 1 else 0.0,
            "min_theta": round(float(np.min(vals)), 3),
            "max_theta": round(float(np.max(vals)), 3),
            "n": len(vals),
        })

    return progression


# --- Response Patterns ---

def _response_patterns(db: Session, questionnaire_id: str, questions: list) -> list[dict]:
    """Response distribution for each question using DB-level aggregation.

    Not filtered by evaluability; patterns are about how items behave at
    the population level, including respondents who later turned out to
    be non-evaluable; that information is informative for item design.
    """
    rows = (
        db.query(
            Answer.question_id,
            Answer.response,
            func.count(Answer.id).label("cnt"),
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .group_by(Answer.question_id, Answer.response)
        .all()
    )

    counts_map: dict[str, dict[str, int]] = defaultdict(lambda: {"yes": 0, "no": 0, "dk": 0})
    for row in rows:
        counts_map[row.question_id][row.response] = row.cnt

    patterns = []
    for q in questions:
        c = counts_map.get(q.id, {"yes": 0, "no": 0, "dk": 0})
        total = c["yes"] + c["no"] + c["dk"]
        patterns.append({
            "question_id": q.id,
            "text": q.text,
            "order": q.order_index,
            "yes": c["yes"],
            "no": c["no"],
            "dk": c["dk"],
            "total": total,
        })

    return patterns


# --- Completion Stats ---

def _completion_stats(db: Session, questionnaire_id: str) -> dict:
    """Statistics about questionnaire completion using DB-level aggregation."""
    total: int = (
        db.query(func.count(RespondentSession.id))
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .scalar()
    ) or 0

    completed_count: int = (
        db.query(func.count(RespondentSession.id))
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .scalar()
    ) or 0

    incomplete_count = total - completed_count

    time_rows = (
        db.query(RespondentSession.started_at, RespondentSession.completed_at)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .all()
    )
    completion_times = [
        (r.completed_at - r.started_at).total_seconds()
        for r in time_rows
        if r.started_at and r.completed_at and (r.completed_at - r.started_at).total_seconds() > 0
    ]

    avg_time = float(np.mean(completion_times)) if completion_times else 0.0
    median_time = float(np.median(completion_times)) if completion_times else 0.0

    dropout_cnt_subq = (
        db.query(func.count(Answer.id).label("cnt"))
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(False),
        )
        .group_by(Answer.session_id)
        .subquery()
    )
    avg_dropout_row = db.query(func.avg(dropout_cnt_subq.c.cnt)).scalar()
    avg_dropout_step = round(float(avg_dropout_row), 1) if avg_dropout_row is not None else 0.0

    return {
        "total_sessions": total,
        "completed": completed_count,
        "incomplete": incomplete_count,
        "completion_rate": round(completed_count / total * 100, 1) if total > 0 else 0,
        "avg_completion_time_seconds": round(avg_time, 1),
        "median_completion_time_seconds": round(median_time, 1),
        "avg_dropout_step": avg_dropout_step,
    }

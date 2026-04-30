"""
Comprehensive analytics service for questionnaire results.

Provides statistical analysis for psychologists including:
- Descriptive statistics (mean, median, SD, min, max)
- Score distribution / histogram
- Item analysis (difficulty, discrimination, point-biserial correlation)
- Reliability (Cronbach's alpha)
- IRT analysis (Test Information Function, ICC curves)
- Swipe behavior analysis
- Theta progression across items
"""

import math
from collections import defaultdict

import numpy as np
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.question import Question
from app.models.respondent_session import RespondentSession
from app.services.irt_service import probability_3pl, fisher_information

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

    # Use a count query instead of loading all session objects up front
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

    result = {
        "descriptive": _descriptive_stats(db, questionnaire_id, question_map),
        "score_distribution": _score_distribution(db, questionnaire_id, question_map),
        "theta_distribution": _theta_distribution(db, questionnaire_id),
        "item_analysis": _item_analysis(db, questionnaire_id, questions, question_map),
        "reliability": _reliability(db, questionnaire_id, questions, question_map, completed_count),
        "irt_analysis": _irt_analysis(questions),
        "swipe_behavior": _swipe_behavior(db, questionnaire_id),
        "theta_progression": _theta_progression(db, questionnaire_id),
        "response_patterns": _response_patterns(db, questionnaire_id, questions),
        "completion_stats": _completion_stats(db, questionnaire_id),
    }

    return result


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
    }


# --- Descriptive Statistics ---

def _compute_score(answers: list[Answer], question_map: dict) -> float:
    """Compute total weighted score for a set of answers.

    DK responses are not weighted by fuzzy_certainty: DK contributes no
    content (score_unknown is typically 0), so weighting is irrelevant —
    using 1.0 keeps the score invariant w.r.t. how decisively the DK
    gesture was made (oponent.md 1.2).

    Yes/No responses use fuzzy_certainty when available (swipe input).
    For button input fuzzy_certainty is NULL → defaults to 1.0
    (unweighted contribution).
    """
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


def _iter_completed_session_chunks(db: Session, questionnaire_id: str):
    """Yield chunks of completed RespondentSession objects to avoid loading all at once."""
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


def _load_answers_for_sessions(db: Session, session_ids: list[str]) -> list[Answer]:
    """Fetch all answers for a list of session IDs."""
    return (
        db.query(Answer)
        .filter(Answer.session_id.in_(session_ids))
        .order_by(Answer.answered_at)
        .all()
    )


def _descriptive_stats(db: Session, questionnaire_id: str, question_map: dict) -> dict:
    """Compute descriptive statistics by streaming sessions in chunks."""
    scores = []
    thetas = []

    for chunk in _iter_completed_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            score = _compute_score(answers_by_session.get(s.id, []), question_map)
            scores.append(score)
            thetas.append(s.current_theta)

    if not scores:
        return {}

    scores_arr = np.array(scores)
    thetas_arr = np.array(thetas)

    return {
        "n": len(scores),
        "score": {
            "mean": float(np.mean(scores_arr)),
            "median": float(np.median(scores_arr)),
            "std": float(np.std(scores_arr, ddof=1)) if len(scores_arr) > 1 else 0.0,
            "min": float(np.min(scores_arr)),
            "max": float(np.max(scores_arr)),
            "q1": float(np.percentile(scores_arr, 25)),
            "q3": float(np.percentile(scores_arr, 75)),
        },
        "theta": {
            "mean": float(np.mean(thetas_arr)),
            "median": float(np.median(thetas_arr)),
            "std": float(np.std(thetas_arr, ddof=1)) if len(thetas_arr) > 1 else 0.0,
            "min": float(np.min(thetas_arr)),
            "max": float(np.max(thetas_arr)),
            "q1": float(np.percentile(thetas_arr, 25)),
            "q3": float(np.percentile(thetas_arr, 75)),
        },
    }


# --- Score Distribution (Histogram) ---

def _score_distribution(db: Session, questionnaire_id: str, question_map: dict) -> list[dict]:
    """Build score histogram by streaming sessions in chunks."""
    scores = []

    for chunk in _iter_completed_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            scores.append(_compute_score(answers_by_session.get(s.id, []), question_map))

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

def _theta_distribution(db: Session, questionnaire_id: str) -> list[dict]:
    """Build theta histogram using DB-level aggregation — no full load needed."""
    # Fetch only the theta column for completed sessions
    rows = (
        db.query(RespondentSession.current_theta)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .all()
    )
    thetas = [r[0] for r in rows]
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

def _item_analysis(db: Session, questionnaire_id: str, questions: list, question_map: dict) -> list[dict]:
    """Per-item statistics using DB-level aggregation for counts and chunked streaming for correlations."""

    # --- DB-level response counts and mean certainty per question ---
    count_rows = (
        db.query(
            Answer.question_id,
            Answer.response,
            func.count(Answer.id).label("cnt"),
            func.avg(Answer.fuzzy_certainty).label("avg_certainty"),
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .group_by(Answer.question_id, Answer.response)
        .all()
    )

    # Aggregate counts per question
    q_counts: dict[str, dict] = defaultdict(lambda: {"yes": 0, "no": 0, "dk": 0, "certainty_sum": 0.0, "certainty_n": 0})
    for row in count_rows:
        qid, resp, cnt, avg_cert = row.question_id, row.response, row.cnt, row.avg_certainty
        q_counts[qid][resp] = cnt
        if avg_cert is not None:
            q_counts[qid]["certainty_sum"] += avg_cert * cnt
            q_counts[qid]["certainty_n"] += cnt

    # --- Build session_scores map by streaming chunks ---
    session_scores: dict[str, float] = {}
    for chunk in _iter_completed_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            session_scores[s.id] = _compute_score(answers_by_session.get(s.id, []), question_map)

    # --- Fetch per-question answers for point-biserial (only columns needed) ---
    pb_rows = (
        db.query(
            Answer.question_id,
            Answer.session_id,
            Answer.response,
            Answer.fuzzy_certainty,
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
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
            items.append({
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
            })
            continue

        cert_n = counts.get("certainty_n", 0)
        mean_cert = counts["certainty_sum"] / cert_n if cert_n > 0 else 0.0
        difficulty_emp = yes_count / n

        pb_corr = _point_biserial(q, answers_by_question.get(q.id, []), session_scores)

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


def _point_biserial(question, q_answer_rows, session_scores: dict) -> float:
    """Compute point-biserial correlation between item score and total score."""
    item_scores = []
    total_scores = []

    for row in q_answer_rows:
        base = {"yes": question.score_yes, "no": question.score_no, "dk": question.score_unknown}.get(row.response, 0.0)
        certainty = row.fuzzy_certainty if row.fuzzy_certainty is not None else 1.0
        item_scores.append(base * certainty)
        total_scores.append(session_scores.get(row.session_id, 0.0))

    if len(item_scores) < 3:
        return 0.0

    item_arr = np.array(item_scores)
    total_arr = np.array(total_scores)

    # Corrected item-total: subtract item from total to avoid part-whole contamination
    corrected_total = total_arr - item_arr

    std_item = np.std(item_arr, ddof=1)
    std_total = np.std(corrected_total, ddof=1)
    if std_item == 0 or std_total == 0:
        return 0.0

    corr = np.corrcoef(item_arr, corrected_total)[0, 1]
    return float(corr) if not np.isnan(corr) else 0.0


# --- Reliability (Cronbach's Alpha) ---

def _reliability(db: Session, questionnaire_id: str, questions: list, question_map: dict, n_sessions: int) -> dict | None:
    """Compute Cronbach's alpha by streaming sessions in chunks to build the score matrix."""
    if n_sessions < 3 or len(questions) < 2:
        return None

    q_ids = [q.id for q in questions]
    n_items = len(q_ids)

    # Accumulate per-item scores across all sessions using chunked streaming.
    # We keep a running sum and sum-of-squares per item to compute variance
    # without holding the full matrix in memory, then do a final pass for
    # total-score variance (which requires all row sums).
    row_totals: list[float] = []
    item_sum = np.zeros(n_items)
    item_sum_sq = np.zeros(n_items)
    n_rows = 0

    for chunk in _iter_completed_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        answers = _load_answers_for_sessions(db, session_ids)

        answers_by_session: dict[str, list[Answer]] = defaultdict(list)
        for a in answers:
            answers_by_session[a.session_id].append(a)

        for s in chunk:
            ans_map = {a.question_id: a for a in answers_by_session.get(s.id, [])}
            row = np.zeros(n_items)
            for j, qid in enumerate(q_ids):
                a = ans_map.get(qid)
                if a:
                    q = question_map[qid]
                    base = {"yes": q.score_yes, "no": q.score_no, "dk": q.score_unknown}.get(a.response, 0.0)
                    certainty = a.fuzzy_certainty if a.fuzzy_certainty is not None else 1.0
                    row[j] = base * certainty
            item_sum += row
            item_sum_sq += row ** 2
            row_totals.append(float(np.sum(row)))
            n_rows += 1

    if n_rows < 3:
        return None

    # Welford-style population variance → convert to sample variance (ddof=1)
    item_variances = (item_sum_sq - (item_sum ** 2) / n_rows) / (n_rows - 1)

    total_scores_arr = np.array(row_totals)
    total_variance = float(np.var(total_scores_arr, ddof=1))

    if total_variance == 0:
        return {"alpha": 0.0, "n_items": n_items, "n_respondents": n_rows, "sem": 0.0}

    alpha = (n_items / (n_items - 1)) * (1 - float(np.sum(item_variances)) / total_variance)

    sd_total = float(np.std(total_scores_arr, ddof=1))
    sem = sd_total * np.sqrt(1 - alpha) if alpha > 0 else sd_total

    return {
        "alpha": round(float(alpha), 3),
        "n_items": n_items,
        "n_respondents": n_rows,
        "sem": round(float(sem), 3),
    }


# --- IRT Analysis (TIF + ICC) ---

def _irt_analysis(questions) -> dict:
    """Compute Test Information Function and Item Characteristic Curves."""
    theta_range = np.linspace(-4, 4, 81).tolist()

    # Test Information Function: sum of item Fisher informations
    tif = []
    for theta in theta_range:
        total_info = sum(
            fisher_information(theta, q.irt_discrimination, q.irt_difficulty, q.irt_guessing)
            for q in questions
        )
        tif.append(round(float(total_info), 4))

    # Item Characteristic Curves (for each item)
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

    # Standard Error of Measurement from TIF: SE = 1 / sqrt(I(theta))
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


# --- Swipe Behavior Analysis ---

def _swipe_behavior(db: Session, questionnaire_id: str) -> dict:
    """Analyze swipe gesture patterns using DB-level aggregation."""
    # Overall aggregates
    overall_row = (
        db.query(
            func.count(Answer.id).label("total"),
            func.avg(Answer.swipe_distance).label("avg_dist"),
            func.avg(Answer.swipe_velocity).label("avg_vel"),
            func.avg(Answer.fuzzy_certainty).label("avg_cert"),
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .one()
    )

    # Per-response aggregates
    resp_rows = (
        db.query(
            Answer.response,
            func.count(Answer.id).label("cnt"),
            func.avg(Answer.swipe_distance).label("avg_dist"),
            func.avg(Answer.swipe_velocity).label("avg_vel"),
            func.avg(Answer.fuzzy_certainty).label("avg_cert"),
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .group_by(Answer.response)
        .all()
    )

    # Standard deviations require a second pass (stddev_samp)
    std_row = (
        db.query(
            func.stddev_samp(Answer.swipe_distance).label("std_dist"),
            func.stddev_samp(Answer.swipe_velocity).label("std_vel"),
            func.stddev_samp(Answer.fuzzy_certainty).label("std_cert"),
        )
        .join(RespondentSession, Answer.session_id == RespondentSession.id)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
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

def _theta_progression(db: Session, questionnaire_id: str) -> list[dict]:
    """Average theta value after each item across all sessions, streamed in chunks."""
    # step_thetas[step_index] accumulates theta_after values across all sessions
    step_thetas: dict[int, list[float]] = defaultdict(list)

    for chunk in _iter_completed_session_chunks(db, questionnaire_id):
        session_ids = [s.id for s in chunk]
        # Fetch only the columns we need, ordered so we can assign step indices
        answer_rows = (
            db.query(Answer.session_id, Answer.theta_after, Answer.answered_at)
            .filter(Answer.session_id.in_(session_ids))
            .order_by(Answer.session_id, Answer.answered_at)
            .all()
        )

        # Group by session and assign step index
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
    """Response distribution for each question using DB-level aggregation."""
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

    # Build lookup: question_id → {response: count}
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
    # Total and completed counts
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

    # Completion times: fetch only the two timestamp columns for completed sessions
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

    # Average dropout step: count answers per incomplete session, then average those counts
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

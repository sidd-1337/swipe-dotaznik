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
from sqlalchemy.orm import Session, joinedload

from app.models.answer import Answer
from app.models.question import Question
from app.models.respondent_session import RespondentSession
from app.services.irt_service import probability_3pl, fisher_information


def compute_analytics(db: Session, questionnaire_id: str) -> dict:
    """Compute all analytics for a questionnaire."""
    questions = (
        db.query(Question)
        .filter(Question.questionnaire_id == questionnaire_id, Question.is_active.is_(True))
        .order_by(Question.order_index)
        .all()
    )

    sessions = (
        db.query(RespondentSession)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .all()
    )

    if not sessions or not questions:
        return _empty_analytics()

    # Load all answers for completed sessions
    session_ids = [s.id for s in sessions]
    answers = (
        db.query(Answer)
        .options(joinedload(Answer.question))
        .filter(Answer.session_id.in_(session_ids))
        .order_by(Answer.answered_at)
        .all()
    )

    # Organize data
    answers_by_session = defaultdict(list)
    answers_by_question = defaultdict(list)
    for a in answers:
        answers_by_session[a.session_id].append(a)
        answers_by_question[a.question_id].append(a)

    question_map = {q.id: q for q in questions}

    result = {
        "descriptive": _descriptive_stats(sessions, answers_by_session, question_map),
        "score_distribution": _score_distribution(sessions, answers_by_session, question_map),
        "theta_distribution": _theta_distribution(sessions),
        "item_analysis": _item_analysis(questions, answers_by_question, sessions, answers_by_session, question_map),
        "reliability": _reliability(sessions, answers_by_session, questions, question_map),
        "irt_analysis": _irt_analysis(questions),
        "swipe_behavior": _swipe_behavior(answers),
        "theta_progression": _theta_progression(sessions, answers_by_session),
        "response_patterns": _response_patterns(questions, answers_by_question),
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
    """Compute total weighted score for a set of answers."""
    total = 0.0
    for a in answers:
        q = question_map.get(a.question_id)
        if not q:
            continue
        base = {"yes": q.score_yes, "no": q.score_no, "unknown": q.score_unknown}.get(a.response, 0.0)
        certainty = a.fuzzy_certainty if a.fuzzy_certainty is not None else 1.0
        total += base * certainty
    return total


def _descriptive_stats(sessions, answers_by_session, question_map) -> dict:
    scores = []
    thetas = []
    for s in sessions:
        score = _compute_score(answers_by_session.get(s.id, []), question_map)
        scores.append(score)
        thetas.append(s.current_theta)

    scores_arr = np.array(scores)
    thetas_arr = np.array(thetas)

    return {
        "n": len(sessions),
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

def _score_distribution(sessions, answers_by_session, question_map) -> list[dict]:
    scores = []
    for s in sessions:
        score = _compute_score(answers_by_session.get(s.id, []), question_map)
        scores.append(score)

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

def _theta_distribution(sessions) -> list[dict]:
    thetas = [s.current_theta for s in sessions]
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

def _item_analysis(questions, answers_by_question, sessions, answers_by_session, question_map) -> list[dict]:
    """Per-item statistics: difficulty, discrimination, point-biserial correlation."""
    # Compute total scores for each session
    session_scores = {}
    for s in sessions:
        session_scores[s.id] = _compute_score(answers_by_session.get(s.id, []), question_map)

    total_scores_arr = np.array(list(session_scores.values()))

    items = []
    for q in questions:
        q_answers = answers_by_question.get(q.id, [])
        if not q_answers:
            items.append({
                "question_id": q.id,
                "text": q.text,
                "order": q.order_index,
                "n_responses": 0,
                "yes_pct": 0, "no_pct": 0, "unknown_pct": 0,
                "mean_certainty": 0,
                "difficulty_empirical": 0,
                "point_biserial": 0,
                "irt_difficulty": q.irt_difficulty,
                "irt_discrimination": q.irt_discrimination,
            })
            continue

        # Response frequencies
        yes_count = sum(1 for a in q_answers if a.response == "yes")
        no_count = sum(1 for a in q_answers if a.response == "no")
        unk_count = sum(1 for a in q_answers if a.response == "unknown")
        n = len(q_answers)

        # Mean certainty
        certainties = [a.fuzzy_certainty for a in q_answers if a.fuzzy_certainty is not None]
        mean_cert = float(np.mean(certainties)) if certainties else 0.0

        # Empirical difficulty = proportion answering "yes"
        difficulty_emp = yes_count / n if n > 0 else 0.0

        # Point-biserial correlation: correlate item score with total score
        pb_corr = _point_biserial(q, q_answers, session_scores)

        items.append({
            "question_id": q.id,
            "text": q.text,
            "order": q.order_index,
            "n_responses": n,
            "yes_pct": round(yes_count / n * 100, 1) if n > 0 else 0,
            "no_pct": round(no_count / n * 100, 1) if n > 0 else 0,
            "unknown_pct": round(unk_count / n * 100, 1) if n > 0 else 0,
            "mean_certainty": round(mean_cert, 3),
            "difficulty_empirical": round(difficulty_emp, 3),
            "point_biserial": round(pb_corr, 3),
            "irt_difficulty": q.irt_difficulty,
            "irt_discrimination": q.irt_discrimination,
        })

    return items


def _point_biserial(question, q_answers, session_scores) -> float:
    """Compute point-biserial correlation between item score and total score."""
    item_scores = []
    total_scores = []

    for a in q_answers:
        base = {"yes": question.score_yes, "no": question.score_no, "unknown": question.score_unknown}.get(a.response, 0.0)
        certainty = a.fuzzy_certainty if a.fuzzy_certainty is not None else 1.0
        item_scores.append(base * certainty)
        if a.session_id in session_scores:
            total_scores.append(session_scores[a.session_id])
        else:
            total_scores.append(0.0)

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

def _reliability(sessions, answers_by_session, questions, question_map) -> dict | None:
    """Compute Cronbach's alpha coefficient."""
    if len(sessions) < 3 or len(questions) < 2:
        return None

    # Build item score matrix (sessions x items)
    q_ids = [q.id for q in questions]
    n_items = len(q_ids)
    n_sessions = len(sessions)

    matrix = np.zeros((n_sessions, n_items))

    for i, s in enumerate(sessions):
        ans_map = {a.question_id: a for a in answers_by_session.get(s.id, [])}
        for j, qid in enumerate(q_ids):
            a = ans_map.get(qid)
            if a:
                q = question_map[qid]
                base = {"yes": q.score_yes, "no": q.score_no, "unknown": q.score_unknown}.get(a.response, 0.0)
                certainty = a.fuzzy_certainty if a.fuzzy_certainty is not None else 1.0
                matrix[i, j] = base * certainty

    # Cronbach's alpha = (k / (k-1)) * (1 - sum(item_variances) / total_variance)
    item_variances = np.var(matrix, axis=0, ddof=1)
    total_scores = np.sum(matrix, axis=1)
    total_variance = np.var(total_scores, ddof=1)

    if total_variance == 0:
        return {"alpha": 0.0, "n_items": n_items, "n_respondents": n_sessions, "sem": 0.0}

    alpha = (n_items / (n_items - 1)) * (1 - np.sum(item_variances) / total_variance)

    # Standard Error of Measurement
    sd_total = np.std(total_scores, ddof=1)
    sem = sd_total * np.sqrt(1 - alpha) if alpha > 0 else sd_total

    return {
        "alpha": round(float(alpha), 3),
        "n_items": n_items,
        "n_respondents": n_sessions,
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

def _swipe_behavior(answers) -> dict:
    """Analyze swipe gesture patterns."""
    distances = [a.swipe_distance for a in answers if a.swipe_distance is not None]
    velocities = [a.swipe_velocity for a in answers if a.swipe_velocity is not None]
    certainties = [a.fuzzy_certainty for a in answers if a.fuzzy_certainty is not None]

    # By response type
    by_response = defaultdict(lambda: {"distances": [], "velocities": [], "certainties": [], "count": 0})
    for a in answers:
        r = a.response
        by_response[r]["count"] += 1
        if a.swipe_distance is not None:
            by_response[r]["distances"].append(a.swipe_distance)
        if a.swipe_velocity is not None:
            by_response[r]["velocities"].append(a.swipe_velocity)
        if a.fuzzy_certainty is not None:
            by_response[r]["certainties"].append(a.fuzzy_certainty)

    response_stats = {}
    for resp_type in ["yes", "no", "unknown"]:
        d = by_response[resp_type]
        response_stats[resp_type] = {
            "count": d["count"],
            "avg_distance": round(float(np.mean(d["distances"])), 3) if d["distances"] else 0,
            "avg_velocity": round(float(np.mean(d["velocities"])), 3) if d["velocities"] else 0,
            "avg_certainty": round(float(np.mean(d["certainties"])), 3) if d["certainties"] else 0,
        }

    return {
        "total_answers": len(answers),
        "overall": {
            "avg_distance": round(float(np.mean(distances)), 3) if distances else 0,
            "avg_velocity": round(float(np.mean(velocities)), 3) if velocities else 0,
            "avg_certainty": round(float(np.mean(certainties)), 3) if certainties else 0,
            "std_distance": round(float(np.std(distances, ddof=1)), 3) if len(distances) > 1 else 0,
            "std_velocity": round(float(np.std(velocities, ddof=1)), 3) if len(velocities) > 1 else 0,
            "std_certainty": round(float(np.std(certainties, ddof=1)), 3) if len(certainties) > 1 else 0,
        },
        "by_response": response_stats,
    }


# --- Theta Progression ---

def _theta_progression(sessions, answers_by_session) -> list[dict]:
    """Average theta value after each item across all sessions."""
    # Collect theta_after by step number (0-indexed)
    step_thetas = defaultdict(list)
    for s in sessions:
        sorted_answers = sorted(answers_by_session.get(s.id, []), key=lambda a: a.answered_at)
        for idx, a in enumerate(sorted_answers):
            if a.theta_after is not None:
                step_thetas[idx].append(a.theta_after)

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

def _response_patterns(questions, answers_by_question) -> list[dict]:
    """Response distribution for each question."""
    patterns = []
    for q in questions:
        q_answers = answers_by_question.get(q.id, [])
        n = len(q_answers)
        if n == 0:
            patterns.append({
                "question_id": q.id,
                "text": q.text,
                "order": q.order_index,
                "yes": 0, "no": 0, "unknown": 0, "total": 0,
            })
            continue

        yes_c = sum(1 for a in q_answers if a.response == "yes")
        no_c = sum(1 for a in q_answers if a.response == "no")
        unk_c = sum(1 for a in q_answers if a.response == "unknown")

        patterns.append({
            "question_id": q.id,
            "text": q.text,
            "order": q.order_index,
            "yes": yes_c,
            "no": no_c,
            "unknown": unk_c,
            "total": n,
        })

    return patterns


# --- Completion Stats ---

def _completion_stats(db: Session, questionnaire_id: str) -> dict:
    """Statistics about questionnaire completion."""
    all_sessions = (
        db.query(RespondentSession)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .all()
    )

    total = len(all_sessions)
    completed = [s for s in all_sessions if s.is_completed]
    incomplete = [s for s in all_sessions if not s.is_completed]

    # Average completion time (in seconds)
    completion_times = []
    for s in completed:
        if s.started_at and s.completed_at:
            delta = (s.completed_at - s.started_at).total_seconds()
            if delta > 0:
                completion_times.append(delta)

    avg_time = float(np.mean(completion_times)) if completion_times else 0
    median_time = float(np.median(completion_times)) if completion_times else 0

    # Answers per incomplete session (to see where dropout happens)
    dropout_steps = []
    for s in incomplete:
        ans_count = db.query(Answer).filter(Answer.session_id == s.id).count()
        dropout_steps.append(ans_count)

    return {
        "total_sessions": total,
        "completed": len(completed),
        "incomplete": len(incomplete),
        "completion_rate": round(len(completed) / total * 100, 1) if total > 0 else 0,
        "avg_completion_time_seconds": round(avg_time, 1),
        "median_completion_time_seconds": round(median_time, 1),
        "avg_dropout_step": round(float(np.mean(dropout_steps)), 1) if dropout_steps else 0,
    }

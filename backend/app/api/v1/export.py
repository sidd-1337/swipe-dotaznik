from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database import get_db
from app.models.answer import Answer
from app.models.question import Question
from app.models.questionnaire import Questionnaire
from app.models.respondent_session import RespondentSession
from app.models.user import User
from app.services.analytics_service import (
    _compute_base_score,
    _compute_engagement_score,
    compute_analytics,
)
from app.services.export_service import generate_csv, generate_simple_csv

router = APIRouter(tags=["export"])


@router.get("/questionnaires/{questionnaire_id}/results")
def get_results(
    questionnaire_id: str,
    limit: int = Query(default=100, ge=1, le=1000, description="Number of sessions per page"),
    offset: int = Query(default=0, ge=0, description="Number of sessions to skip"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    if current_user.role != "admin" and q.owner_id != current_user.id:
        raise ForbiddenError()

    # Count total sessions without loading them all
    total_count: int = (
        db.query(func.count(RespondentSession.id))
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .scalar()
    ) or 0

    # Fetch only the requested page of sessions
    sessions = (
        db.query(RespondentSession)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .order_by(RespondentSession.started_at.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )

    # Fetch all answers for this page in a single query
    session_ids = [s.id for s in sessions]
    answers_by_session: dict[str, list] = {sid: [] for sid in session_ids}
    if session_ids:
        for a in (
            db.query(Answer)
            .filter(Answer.session_id.in_(session_ids))
            .options(joinedload(Answer.question))
            .order_by(Answer.answered_at)
            .all()
        ):
            answers_by_session[a.session_id].append(a)

    questions = (
        db.query(Question)
        .filter(Question.questionnaire_id == questionnaire_id)
        .all()
    )
    question_map = {q.id: q for q in questions}

    # Stejná politika skórování DK jako v compute_analytics: dk_scoring="missing"
    # vyřadí DK odpovědi ze skóre, aby /results a /analytics dávaly shodná čísla.
    exclude_dk = q.dk_scoring == "missing"

    results = []
    for session in sessions:
        answers = answers_by_session.get(session.id, [])
        results.append({
            "session_id": session.id,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
            "is_completed": session.is_completed,
            "is_simulated": session.is_simulated,
            "theta": session.current_theta,
            "base_score": _compute_base_score(answers, question_map, exclude_dk=exclude_dk),
            "engagement_score": _compute_engagement_score(answers, question_map, exclude_dk=exclude_dk),
            "is_evaluable": session.is_evaluable,
            "n_meaningful_responses": session.n_meaningful_responses,
            "total_assigned": session.total_assigned,
            "answers_count": len(answers),
            "answers": [
                {
                    "question_id": a.question_id,
                    "question_text": a.question.text,
                    "response": a.response,
                    "fuzzy_certainty": a.fuzzy_certainty,
                    "input_method": a.input_method,
                    "answered_at": a.answered_at.isoformat(),
                }
                for a in answers
            ],
        })

    page = offset // limit + 1

    return {
        "questionnaire_id": questionnaire_id,
        "title": q.title,
        "total_count": total_count,
        "page": page,
        "limit": limit,
        "sessions": results,
    }


@router.get("/questionnaires/{questionnaire_id}/results/summary")
def get_results_summary(
    questionnaire_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    if current_user.role != "admin" and q.owner_id != current_user.id:
        raise ForbiddenError()

    total_sessions = (
        db.query(RespondentSession)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .count()
    )
    completed_sessions = (
        db.query(RespondentSession)
        .filter(
            RespondentSession.questionnaire_id == questionnaire_id,
            RespondentSession.is_completed.is_(True),
        )
        .count()
    )
    total_answers = (
        db.query(Answer)
        .join(RespondentSession)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .count()
    )

    return {
        "total_sessions": total_sessions,
        "completed_sessions": completed_sessions,
        "completion_rate": completed_sessions / total_sessions if total_sessions > 0 else 0,
        "total_answers": total_answers,
    }


@router.get("/questionnaires/{questionnaire_id}/analytics")
def get_analytics(
    questionnaire_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    if current_user.role != "admin" and q.owner_id != current_user.id:
        raise ForbiddenError()

    return compute_analytics(db, questionnaire_id)


@router.get("/questionnaires/{questionnaire_id}/export/csv")
def export_csv(
    questionnaire_id: str,
    simple: bool = Query(default=False, description="Only item answers, no behavioural/metadata columns"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    if current_user.role != "admin" and q.owner_id != current_user.id:
        raise ForbiddenError()

    if simple:
        csv_content = generate_simple_csv(db, questionnaire_id)
        filename = f"responses_{questionnaire_id}.csv"
    else:
        csv_content = generate_csv(db, questionnaire_id)
        filename = f"results_{questionnaire_id}.csv"
    # UTF-8 BOM (utf-8-sig) + charset, aby Excel (CZ/Windows) četl diakritiku správně.
    csv_bytes = csv_content.encode("utf-8-sig")
    return StreamingResponse(
        iter([csv_bytes]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

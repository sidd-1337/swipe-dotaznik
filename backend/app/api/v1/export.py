from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database import get_db
from app.models.answer import Answer
from app.models.questionnaire import Questionnaire
from app.models.respondent_session import RespondentSession
from app.models.user import User
from app.services.analytics_service import compute_analytics
from app.services.export_service import generate_csv

router = APIRouter(tags=["export"])


@router.get("/questionnaires/{questionnaire_id}/results")
def get_results(
    questionnaire_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    if current_user.role != "admin" and q.owner_id != current_user.id:
        raise ForbiddenError()

    sessions = (
        db.query(RespondentSession)
        .filter(RespondentSession.questionnaire_id == questionnaire_id)
        .order_by(RespondentSession.started_at.desc())
        .all()
    )

    results = []
    for session in sessions:
        answers = (
            db.query(Answer)
            .filter(Answer.session_id == session.id)
            .order_by(Answer.answered_at)
            .all()
        )
        results.append({
            "session_id": session.id,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
            "is_completed": session.is_completed,
            "theta": session.current_theta,
            "answers_count": len(answers),
            "answers": [
                {
                    "question_id": a.question_id,
                    "question_text": a.question.text,
                    "response": a.response,
                    "fuzzy_certainty": a.fuzzy_certainty,
                    "answered_at": a.answered_at.isoformat(),
                }
                for a in answers
            ],
        })

    return {"questionnaire_id": questionnaire_id, "title": q.title, "sessions": results}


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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    if current_user.role != "admin" and q.owner_id != current_user.id:
        raise ForbiddenError()

    csv_content = generate_csv(db, questionnaire_id)
    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=results_{questionnaire_id}.csv"},
    )

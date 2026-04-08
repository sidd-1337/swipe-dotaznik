from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database import get_db
from app.models.question import Question
from app.models.questionnaire import Questionnaire
from app.models.user import User
from app.schemas.question import (
    QuestionCreate,
    QuestionResponse,
    QuestionUpdate,
    ReorderRequest,
)

router = APIRouter(tags=["questions"])


def _check_owner(q: Questionnaire, user: User):
    if user.role != "admin" and q.owner_id != user.id:
        raise ForbiddenError()


@router.get(
    "/questionnaires/{questionnaire_id}/questions",
    response_model=list[QuestionResponse],
)
def list_questions(
    questionnaire_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)
    return (
        db.query(Question)
        .filter(Question.questionnaire_id == questionnaire_id)
        .order_by(Question.order_index)
        .all()
    )


@router.post(
    "/questionnaires/{questionnaire_id}/questions",
    response_model=QuestionResponse,
    status_code=201,
)
def create_question(
    questionnaire_id: str,
    data: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)

    if data.order_index == 0:
        max_order = (
            db.query(Question.order_index)
            .filter(Question.questionnaire_id == questionnaire_id)
            .order_by(Question.order_index.desc())
            .first()
        )
        data.order_index = (max_order[0] + 1) if max_order else 1

    question = Question(questionnaire_id=questionnaire_id, **data.model_dump())
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@router.patch("/questions/{question_id}", response_model=QuestionResponse)
def update_question(
    question_id: str,
    data: QuestionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise NotFoundError("Question not found")
    q = db.query(Questionnaire).filter(Questionnaire.id == question.questionnaire_id).first()
    _check_owner(q, current_user)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(question, field, value)
    db.commit()
    db.refresh(question)
    return question


@router.delete("/questions/{question_id}", status_code=204)
def delete_question(
    question_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise NotFoundError("Question not found")
    q = db.query(Questionnaire).filter(Questionnaire.id == question.questionnaire_id).first()
    _check_owner(q, current_user)
    db.delete(question)
    db.commit()


@router.patch(
    "/questionnaires/{questionnaire_id}/questions/reorder",
    response_model=list[QuestionResponse],
)
def reorder_questions(
    questionnaire_id: str,
    data: ReorderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)
    for idx, qid in enumerate(data.question_ids):
        db.query(Question).filter(Question.id == qid).update({"order_index": idx + 1})
    db.commit()
    return (
        db.query(Question)
        .filter(Question.questionnaire_id == questionnaire_id)
        .order_by(Question.order_index)
        .all()
    )

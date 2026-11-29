from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.database import get_db
from app.models.answer import Answer
from app.models.question import Question
from app.models.questionnaire import Questionnaire
from app.models.user import User
from app.services.export_service import alias_conflict_in_questionnaire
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


def _normalize_params(model: str, a: float, c: float) -> tuple[float, float]:
    """Sladí IRT parametry s vybraným modelem: 1PL → a=1, c=0; 2PL → c=0;
    3PL → beze změny. Engine počítá s uloženými a/b/c, tohle jen drží konzistenci
    s volbou modelu (žádný guessing u 1PL/2PL, fixní diskriminace u 1PL)."""
    if model == "1PL":
        return 1.0, 0.0
    if model == "2PL":
        return a, 0.0
    return a, c


def _check_alias(db: Session, questionnaire_id: str, alias: str | None, own_id: str | None):
    """Alias nesmí kolidovat se sloupcem exportu jiné položky, pole ani pevným sloupcem."""
    clash = alias_conflict_in_questionnaire(db, questionnaire_id, "item", alias, own_id)
    if clash:
        raise ConflictError(f"Alias collides with export column '{clash}'")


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

    data.irt_discrimination, data.irt_guessing = _normalize_params(
        data.irt_model, data.irt_discrimination, data.irt_guessing
    )
    _check_alias(db, questionnaire_id, data.alias, None)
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
    updates = data.model_dump(exclude_unset=True)
    if updates.get("alias"):
        _check_alias(db, question.questionnaire_id, updates["alias"], question.id)
    for field, value in updates.items():
        # Všechny sloupce Question kromě aliasu jsou NOT NULL; explicitní null
        # v PATCH těle přeskočíme, jinak by přepsal sloupec a shodil commit na 500.
        # U aliasu explicitní null alias maže.
        if value is None and field != "alias":
            continue
        setattr(question, field, value)
    if question.irt_model not in ("1PL", "2PL", "3PL"):
        raise BadRequestError("irt_model musí být 1PL, 2PL nebo 3PL")
    question.irt_discrimination, question.irt_guessing = _normalize_params(
        question.irt_model, question.irt_discrimination, question.irt_guessing
    )
    db.commit()
    db.refresh(question)
    return question


@router.delete("/questions/{question_id}", status_code=204)
def delete_question(
    question_id: str,
    force: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise NotFoundError("Question not found")
    q = db.query(Questionnaire).filter(Questionnaire.id == question.questionnaire_id).first()
    _check_owner(q, current_user)
    # Smazání kaskádově odstraní i nasbírané odpovědi respondentů (FK ondelete
    # CASCADE) a retroaktivně změní skóre dokončených odpovědí. Bez force proto
    # vracíme 409 a klient si vyžádá explicitní potvrzení.
    if not force:
        answer_count = db.query(Answer).filter(Answer.question_id == question_id).count()
        if answer_count > 0:
            raise ConflictError(f"Question has {answer_count} collected answers")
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
        # Scope na questionnaire_id: bez něj by šlo přeuspořádat otázky cizího dotazníku.
        db.query(Question).filter(
            Question.id == qid,
            Question.questionnaire_id == questionnaire_id,
        ).update({"order_index": idx + 1})
    db.commit()
    return (
        db.query(Question)
        .filter(Question.questionnaire_id == questionnaire_id)
        .order_by(Question.order_index)
        .all()
    )

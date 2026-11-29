import secrets

from fastapi import APIRouter, Depends
from sqlalchemy import null
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database import get_db
from app.models.questionnaire import Questionnaire
from app.models.user import User
from app.schemas.questionnaire import (
    QuestionnaireCreate,
    QuestionnaireResponse,
    QuestionnaireUpdate,
)

router = APIRouter(prefix="/questionnaires", tags=["questionnaires"])


def _check_owner(questionnaire: Questionnaire, user: User):
    if user.role != "admin" and questionnaire.owner_id != user.id:
        raise ForbiddenError("You don't own this questionnaire")


def _to_response(q: Questionnaire) -> QuestionnaireResponse:
    return QuestionnaireResponse(
        id=q.id,
        owner_id=q.owner_id,
        title=q.title,
        description=q.description,
        is_active=q.is_active,
        is_adaptive=q.is_adaptive,
        max_questions=q.max_questions,
        se_stop_threshold=q.se_stop_threshold,
        allow_dk=q.allow_dk,
        dk_scoring=q.dk_scoring,
        cut_points=q.cut_points,
        category_labels=q.category_labels,
        ci_multiplier=q.ci_multiplier,
        share_token=q.share_token,
        question_count=len(q.questions),
        session_count=len(q.sessions),
        created_at=q.created_at,
        updated_at=q.updated_at,
    )


@router.get("", response_model=list[QuestionnaireResponse])
def list_questionnaires(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Questionnaire)
    if current_user.role != "admin":
        query = query.filter(Questionnaire.owner_id == current_user.id)
    questionnaires = query.order_by(Questionnaire.created_at.desc()).all()
    return [_to_response(q) for q in questionnaires]


@router.post("", response_model=QuestionnaireResponse, status_code=201)
def create_questionnaire(
    data: QuestionnaireCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = Questionnaire(
        owner_id=current_user.id,
        title=data.title,
        description=data.description,
        is_adaptive=data.is_adaptive,
        max_questions=data.max_questions,
        # Explicitní null (kritérium přesnosti vypnuto) se musí zapsat jako SQL
        # NULL: holé None by ORM při INSERTu vynechalo a sloupec by dostal
        # výchozí hodnotu 0.32.
        se_stop_threshold=(
            data.se_stop_threshold if data.se_stop_threshold is not None else null()
        ),
        allow_dk=data.allow_dk,
        dk_scoring=data.dk_scoring,
        cut_points=data.cut_points,
        category_labels=data.category_labels,
        ci_multiplier=data.ci_multiplier,
        share_token=secrets.token_urlsafe(16),
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return _to_response(q)


@router.get("/{questionnaire_id}", response_model=QuestionnaireResponse)
def get_questionnaire(
    questionnaire_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)
    return _to_response(q)


@router.patch("/{questionnaire_id}", response_model=QuestionnaireResponse)
def update_questionnaire(
    questionnaire_id: str,
    data: QuestionnaireUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)
    # Jen tato pole smí být nastavena na null; u ostatních (NOT NULL sloupce)
    # by explicitní null v PATCH těle shodil commit na 500, proto se přeskakuje.
    nullable = {"description", "max_questions", "se_stop_threshold", "cut_points", "category_labels"}
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is None and field not in nullable:
            continue
        setattr(q, field, value)
    db.commit()
    db.refresh(q)
    return _to_response(q)


@router.delete("/{questionnaire_id}", status_code=204)
def delete_questionnaire(
    questionnaire_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)
    db.delete(q)
    db.commit()


@router.post("/{questionnaire_id}/share-link")
def regenerate_share_link(
    questionnaire_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)
    q.share_token = secrets.token_urlsafe(16)
    db.commit()
    return {"share_token": q.share_token}

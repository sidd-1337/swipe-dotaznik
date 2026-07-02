from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database import get_db
from app.models.questionnaire import Questionnaire
from app.models.respondent_field import RespondentFormField
from app.models.user import User
from app.schemas.respondent import FormFieldCreate, FormFieldResponse, FormFieldUpdate

router = APIRouter(tags=["respondent-form"])


def _check_owner(q: Questionnaire, user: User):
    if user.role != "admin" and q.owner_id != user.id:
        raise ForbiddenError()


@router.get(
    "/questionnaires/{questionnaire_id}/form-fields",
    response_model=list[FormFieldResponse],
)
def list_form_fields(
    questionnaire_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)
    return (
        db.query(RespondentFormField)
        .filter(RespondentFormField.questionnaire_id == questionnaire_id)
        .order_by(RespondentFormField.order_index)
        .all()
    )


@router.post(
    "/questionnaires/{questionnaire_id}/form-fields",
    response_model=FormFieldResponse,
    status_code=201,
)
def create_form_field(
    questionnaire_id: str,
    data: FormFieldCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
    if not q:
        raise NotFoundError("Questionnaire not found")
    _check_owner(q, current_user)
    field = RespondentFormField(questionnaire_id=questionnaire_id, **data.model_dump())
    db.add(field)
    db.commit()
    db.refresh(field)
    return field


@router.patch("/form-fields/{field_id}", response_model=FormFieldResponse)
def update_form_field(
    field_id: str,
    data: FormFieldUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    field = db.query(RespondentFormField).filter(RespondentFormField.id == field_id).first()
    if not field:
        raise NotFoundError("Form field not found")
    q = db.query(Questionnaire).filter(Questionnaire.id == field.questionnaire_id).first()
    _check_owner(q, current_user)
    # Jen placeholder a options jsou nullable; explicitní null u ostatních polí
    # (NOT NULL sloupce) by shodil commit na 500, proto se přeskakuje.
    nullable = {"placeholder", "options"}
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is None and key not in nullable:
            continue
        setattr(field, key, value)
    db.commit()
    db.refresh(field)
    return field


@router.delete("/form-fields/{field_id}", status_code=204)
def delete_form_field(
    field_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    field = db.query(RespondentFormField).filter(RespondentFormField.id == field_id).first()
    if not field:
        raise NotFoundError("Form field not found")
    q = db.query(Questionnaire).filter(Questionnaire.id == field.questionnaire_id).first()
    _check_owner(q, current_user)
    db.delete(field)
    db.commit()

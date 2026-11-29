from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.alias import Alias

# Musí odpovídat nativnímu DB enumu field_type_enum (models/respondent_field.py).
FieldType = Literal["text", "textarea", "number", "email", "date", "dropdown", "radio", "checkbox"]


class FormFieldCreate(BaseModel):
    field_label: str
    field_type: FieldType = "text"
    placeholder: str | None = None
    is_required: bool = False
    options: dict | None = None
    order_index: int = 0
    alias: Alias = None


class FormFieldUpdate(BaseModel):
    field_label: str | None = None
    field_type: FieldType | None = None
    placeholder: str | None = None
    is_required: bool | None = None
    options: dict | None = None
    order_index: int | None = None
    alias: Alias = None


class FormFieldResponse(BaseModel):
    id: str
    questionnaire_id: str
    field_label: str
    field_type: str
    placeholder: str | None
    is_required: bool
    options: dict | None
    order_index: int
    alias: str | None = None

    model_config = {"from_attributes": True}


class RespondentInfoSubmit(BaseModel):
    fields: dict[str, str]


class StartSessionResponse(BaseModel):
    session_token: str
    questionnaire_title: str
    total_questions: int


class QuestionnairePublicInfo(BaseModel):
    title: str
    description: str | None
    form_fields: list[FormFieldResponse]
    allow_dk: bool = True


class NextQuestionResponse(BaseModel):
    question_id: str
    text: str
    question_number: int
    total_questions: int | None
    is_last: bool = False


class SessionStatusResponse(BaseModel):
    is_completed: bool
    answers_count: int
    n_meaningful_responses: int
    is_evaluable: bool
    started_at: datetime
    completed_at: datetime | None

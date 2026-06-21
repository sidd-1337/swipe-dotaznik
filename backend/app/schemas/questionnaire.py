from datetime import datetime

from pydantic import BaseModel


class QuestionnaireCreate(BaseModel):
    title: str
    description: str | None = None
    is_adaptive: bool = True
    max_questions: int | None = None
    allow_dk: bool = True
    cut_points: list[float] | None = None
    category_labels: list[str] | None = None
    ci_multiplier: float = 1.65


class QuestionnaireUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    is_active: bool | None = None
    is_adaptive: bool | None = None
    max_questions: int | None = None
    allow_dk: bool | None = None
    cut_points: list[float] | None = None
    category_labels: list[str] | None = None
    ci_multiplier: float | None = None


class QuestionnaireResponse(BaseModel):
    id: str
    owner_id: str
    title: str
    description: str | None
    is_active: bool
    is_adaptive: bool
    max_questions: int | None
    allow_dk: bool = True
    cut_points: list[float] | None = None
    category_labels: list[str] | None = None
    ci_multiplier: float = 1.65
    share_token: str | None
    question_count: int = 0
    session_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

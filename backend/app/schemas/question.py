from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.alias import Alias

IRTModel = Literal["1PL", "2PL", "3PL"]


class QuestionCreate(BaseModel):
    text: str
    order_index: int = 0
    score_yes: float = 1.0
    score_no: float = 0.0
    score_unknown: float = 0.5
    irt_model: IRTModel = "2PL"
    irt_difficulty: float = 0.0
    irt_discrimination: float = 1.0
    irt_guessing: float = 0.0
    alias: Alias = None


class QuestionUpdate(BaseModel):
    text: str | None = None
    order_index: int | None = None
    score_yes: float | None = None
    score_no: float | None = None
    score_unknown: float | None = None
    irt_model: IRTModel | None = None
    irt_difficulty: float | None = None
    irt_discrimination: float | None = None
    irt_guessing: float | None = None
    is_active: bool | None = None
    alias: Alias = None


class QuestionResponse(BaseModel):
    id: str
    questionnaire_id: str
    text: str
    order_index: int
    score_yes: float
    score_no: float
    score_unknown: float
    irt_model: str
    irt_difficulty: float
    irt_discrimination: float
    irt_guessing: float
    is_active: bool
    alias: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReorderRequest(BaseModel):
    question_ids: list[str]
